"""Read-only Tongjun website baseline, no external-link following or form submission."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
import json
from pathlib import Path
import socket
import ssl
from time import monotonic
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener
import xml.etree.ElementTree as ET

ORIGIN = "https://exoticalloycn.com"
CANDIDATE = "http://127.0.0.1:8767"
ROUTES = ("", "about", "heavy-plate", "nickel-alloys", "precision-strip", "quality", "rfq")
LANG = {"zh": "zh-CN", "ko": "ko", "ja": "ja", "de": "de"}
MARKETS = ("CN", "US", "DE", "GB", "JP", "KR", "VN", "IN", "SG", "AE", "SA")
SIZE_LIMIT = 2_000_000

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title_parts = []
        self.in_title = False
        self.lang = None
        self.meta = {}
        self.canonicals = []
        self.alternates = {}
        self.duplicate_alternate = []
        self.headings = []
        self.images_missing_alt = 0
        self.schema_blocks = 0
        self.schema_invalid = 0
        self.in_json = False
        self.json_parts = []
        self.links = set()
    def handle_starttag(self, tag, attributes):
        a = dict(attributes)
        if tag == "title":
            self.in_title = True
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "meta":
            key = a.get("name", a.get("property"))
            if key:
                self.meta[key] = a.get("content")
        if tag == "link" and a.get("href"):
            if a.get("rel") == "canonical":
                self.canonicals.append(a["href"])
            if a.get("rel") == "alternate" and a.get("hreflang"):
                key = a["hreflang"]
                if key in self.alternates:
                    self.duplicate_alternate.append(key)
                self.alternates[key] = a["href"]
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.headings.append(tag)
        if tag == "img" and "alt" not in a:
            self.images_missing_alt += 1
        if tag == "a" and a.get("href", "").startswith("/") and not a["href"].startswith("//"):
            self.links.add(urlsplit(a["href"]).path)
        if tag == "script" and a.get("type") == "application/ld+json":
            self.in_json = True
            self.json_parts = []
            self.schema_blocks += 1
    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "script" and self.in_json:
            self.in_json = False
            try:
                json.loads("".join(self.json_parts))
            except ValueError:
                self.schema_invalid += 1
    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
        if self.in_json:
            self.json_parts.append(data)

def get(url, parse_page=False):
    start = monotonic()
    row = {"url": url, "status": None, "error": None}
    try:
        try:
            response = build_opener(NoRedirect()).open(url, timeout=8)
        except HTTPError as err:
            response = err
        with response:
            row["status"] = response.code
            row["response_headers_ms"] = round((monotonic() - start) * 1000)
            row["location"] = response.headers.get("Location")
            data = response.read(SIZE_LIMIT + 1)
            if len(data) > SIZE_LIMIT:
                raise ValueError("payload above configured limit")
            row["bytes"] = len(data)
            body = data.decode("utf-8", "replace")
        if parse_page and row["status"] == 200:
            p = Page()
            p.feed(body)
            row["page"] = {"lang": p.lang,"title": "".join(p.title_parts).strip(),
                           "description": p.meta.get("description"), "headings": p.headings,
                           "open_graph_title": p.meta.get("og:title"), "open_graph_description": p.meta.get("og:description"),
                           "canonicals": p.canonicals,"alternates": p.alternates,
                           "duplicate_alternates": p.duplicate_alternate,
                           "images_missing_alt": p.images_missing_alt,"schema_blocks": p.schema_blocks,
                           "invalid_schema_blocks": p.schema_invalid,"internal_links": sorted(p.links)}
        return row, body
    except (OSError, ValueError) as error:
        row["error"] = str(error)[:250]
        return row, ""

def tls(host):
    try:
        with socket.create_connection((host, 443), 6) as raw:
            peer = raw.getpeername()[0]
            with ssl.create_default_context().wrap_socket(raw, server_hostname=host) as conn:
                return {"host":host,"status":"PASS","negotiated":conn.version(),
                        "peer":peer,"not_after":conn.getpeercert().get("notAfter")}
    except OSError as e:
        return {"host":host,"status":"FAIL","error":str(e)[:250]}

def sitemap(origin, name):
    row, body = get(origin + "/" + name)
    paths = []
    if row["status"] == 200 and not row["error"]:
        try:
            root = ET.fromstring(body)
            row["root"] = root.tag.split("}")[-1]
            paths = [x.text for x in root.findall("./{*}url/{*}loc") if x.text]
        except ET.ParseError as e:
            row["error"] = str(e)
    row["entry_count"] = len(paths)
    row["unique_entry_count"] = len(set(paths))
    return row, paths

def run(mode):
    origin = ORIGIN if mode == "production" else CANDIDATE
    canonical = ORIGIN if mode == "production" else "https://www.exoticalloycn.com"
    rob, txt = get(origin + "/robots.txt")
    rob["sitemaps"] = [line.split(":", 1)[1].strip() for line in txt.splitlines() if line.lower().startswith("sitemap:")]
    main, old = sitemap(origin, "sitemap.xml")
    local, translated = sitemap(origin, "sitemap-languages.xml")
    rel, reltext = get(origin + "/.well-known/release.json")
    if rel["status"] == 200:
        try:
            obj = json.loads(reltext)
            rel["identity"] = {key:obj.get(key) for key in ("source_commit","site_release","static_overlay","canonical_origin")}
        except ValueError:
            rel["error"] = "release metadata is not JSON"
    targets = {"/"+r for r in ROUTES}
    if mode == "candidate":
        targets |= {"/"+l+"/"+r for l in LANG for r in ROUTES}
    targets |= {urlsplit(link).path for link in old+translated if urlsplit(link).scheme=="https"
                and urlsplit(link).netloc==urlsplit(canonical).netloc}
    targets = sorted(targets)
    if len(targets) > 110:
        raise ValueError("scope exceeds V1 baseline cap")
    with ThreadPoolExecutor(max_workers=6) as ex:
        pages = [r for r,_ in ex.map(lambda path:get(origin+path,True), targets)]
    issues = []
    seen = {}
    for path, row in zip(targets,pages,strict=True):
        p = row.get("page")
        def flag(key, detail=None):
            issues.append({"path":path,"check":key,"detail":detail})
        if not p:
            flag("unreadable", row["status"] or row["error"])
            continue
        if not p["title"] or not p["description"]:
            flag("metadata")
        if p["headings"].count("h1") != 1:
            flag("h1-count",p["headings"].count("h1"))
        if p["images_missing_alt"]:
            flag("missing-alt-attribute",p["images_missing_alt"])
        if p["invalid_schema_blocks"]:
            flag("invalid-jsonld")
        if p["canonicals"] != [canonical+path]:
            flag("canonical-review",p["canonicals"])
        prefix = path.strip("/").split("/")[0]
        if prefix in LANG:
            route = path.split("/",2)[-1]
            expected = {"en":canonical+"/"+route,"x-default":canonical+"/"+route}
            expected.update({v:canonical+"/"+k+"/"+route for k,v in LANG.items()})
            if p["lang"] != LANG[prefix] or p["alternates"] != expected or p["duplicate_alternates"]:
                flag("locale-alternates")
        if p["title"]:
            seen.setdefault(p["title"],[]).append(path)
    for title, paths in seen.items():
        if len(paths)>1:
            issues.append({"check":"duplicate-title-review","paths":paths,"detail":title})
    return {"observed_at_utc":datetime.now(timezone.utc).isoformat(), "mode":mode, "origin":origin,
            "sample_origin":"one execution node; not a regional vantage point",
            "market_coverage":{m:"NOT TESTED" for m in MARKETS},
            "robots":rob,"sitemaps":[main,local],"release":rel,
            "www_https":get("https://www.exoticalloycn.com/")[0] if mode=="production" else None,
            "tls":[tls(host) for host in ("exoticalloycn.com","www.exoticalloycn.com")] if mode=="production" else [],
            "summary":{"urls_checked":len(pages),"http_200":sum(r["status"]==200 for r in pages),"review_items":len(issues)},
            "not_tested":["search-engine index coverage","Core Web Vitals and mobile visuals","AI brand citations","RFQ write and CRM","failure recovery"],
            "issues":issues,"pages":pages}

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--mode",choices=("production","candidate"),required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    result=run(args.mode)
    args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(result["summary"]))

