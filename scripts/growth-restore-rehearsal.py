"""Isolated release rollback exercise. No production path, network, or credentials.

Input: two already-built website directories. Clones both into a new directory
under the Python system temp directory. Starts a loopback-only web server.
Outputs evidence for this exercise, not for Tencent/Nginx production restore.
"""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import tarfile
import tempfile
from threading import Thread
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener
from datetime import datetime, timezone

ROUTES = {"index.html":"/","assets/site.js":"/assets/site.js","rfq.html":"/rfq",
          ".well-known/release.json":"/.well-known/release.json","sitemap.xml":"/sitemap.xml"}
BASE_SHA="652ac28f6ef36dad5821694a76f6ca401ee1bb5b"

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()

def manifest(root):
    data={}
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError(f"Release contains a symlink or special entry: {path.relative_to(root)}")
        if path.is_file():
            data[path.relative_to(root).as_posix()]=sha(path)
    if set(ROUTES)-data.keys():
        raise ValueError("Missing required release files")
    return data

def require(passed, message):
    if not passed:
        raise ValueError(message)

def activate(root, target):
    require(target.is_dir() and target.parent==root, "Refusing an external activation target")
    tmp=root/"current-next"
    require(not tmp.exists() and not tmp.is_symlink(), "Temporary link already exists")
    tmp.symlink_to(target.name, target_is_directory=True)
    os.replace(tmp,root/"current")

def run(baseline, candidate):
    b, c = manifest(baseline), manifest(candidate)
    meta=json.loads((baseline/".well-known/release.json").read_text(encoding="utf-8"))
    other=json.loads((candidate/".well-known/release.json").read_text(encoding="utf-8"))
    require(meta.get("source_commit")==BASE_SHA and "static_overlay" not in meta,
            "Input baseline must be the non-localized R15.26 release artifact")
    require(other.get("source_commit")==BASE_SHA and other.get("static_overlay")=="R15.26-i18n.1",
            "Input candidate must be the overlay for the same baseline artifact")
    require("ja/index.html" in c and b != c, "Overlay is missing or identical to baseline")
    require(c["assets/site.js"]==b["assets/site.js"],"RFQ browser logic differs between artifacts")
    with tempfile.TemporaryDirectory(prefix="tj-growth-restore-") as tmp:
        root=Path(tmp)
        active=root/"current"
        a, z, restored = (root/f for f in ("original","candidate","restored"))
        shutil.copytree(baseline,a)
        shutil.copytree(candidate,z)
        archive=root/"backup.tar"
        with tarfile.open(archive,"w") as tf:
            tf.add(a,arcname="restored")
        archive_sha=sha(archive)
        class ProbeHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                rel={url:path for path,url in ROUTES.items()}.get(self.path)
                if not rel or not (active/rel).is_file():
                    self.send_error(404)
                    return
                data=(active/rel).read_bytes()
                self.send_response(200)
                self.send_header("Content-Length",str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            def log_message(self,*args):
                pass
        with ThreadingHTTPServer(("127.0.0.1",0),ProbeHandler) as server:
            thread=Thread(target=server.serve_forever,daemon=True)
            thread.start()
            def read():
                opener=build_opener(ProxyHandler({}))
                result={}
                for rel,url in ROUTES.items():
                    try:
                        with opener.open(f"http://127.0.0.1:{server.server_port}"+url,timeout=3) as r:
                            result[rel]=[r.status,hashlib.sha256(r.read()).hexdigest()]
                    except HTTPError as error:
                        with error:
                            result[rel]=[error.code,None]
                return result
            def expected(data):
                return {p:[200,data[p]] for p in ROUTES}
            try:
                activate(root,a)
                before=read()
                require(before==expected(b), "Baseline probes do not match expected SHA256")
                activate(root,z)
                after=read()
                require(after==expected(c), "Candidate probes do not match expected SHA256")
                # Deliberate failure injection in only the disposable candidate copy.
                (z/"assets/site.js").unlink()
                failed=read()
                require(failed["assets/site.js"]==[404,None], "Expected disposable probe failure missing")
                activate(root,a)
                rolled_back=read()
                require(rolled_back==before, "Pointer rollback did not restore the baseline probes")
                require(sha(archive)==archive_sha, "Backup archive changed before restore")
                with tarfile.open(archive) as tf:
                    tf.extractall(root,filter="data")
                require(manifest(restored)==b, "Restore disagrees with baseline manifest")
                activate(root,restored)
                recovery=read()
                require(recovery==before, "Restored copy does not serve original bytes")
                return {"status":"PASS","scope":"isolated loopback exercise; production recovery NOT TESTED",
                        "checked_at_utc":datetime.now(timezone.utc).isoformat(),
                        "backup_archive_ephemeral_sha256":archive_sha,
                        "baseline_files":len(b),"candidate_files":len(c),
                        "source_commit":BASE_SHA,"loaded_overlay":other["static_overlay"],
                        "checks":{"baseline_http":before,"candidate_http":after,
                                  "candidate_failure_injected":failed,"pointer_rollback":rolled_back,
                                  "restored_archive_http":recovery,"full_archive_same_manifest":True}}
            finally:
                server.shutdown()
                thread.join(timeout=4)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--baseline",type=Path,required=True)
    parser.add_argument("--candidate",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    result=run(args.baseline.resolve(strict=True),args.candidate.resolve(strict=True))
    args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(result["status"],result["baseline_files"],result["candidate_files"])

