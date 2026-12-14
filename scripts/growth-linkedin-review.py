"""Build a LinkedIn review record; deliberately no network or publishing client."""
import argparse
import hashlib
import json
from pathlib import Path
import re

MAX_TEXT=3000
ACCOUNT={"organization":"organization","member":"person"}
HASH=re.compile(r"[0-9a-f]{64}")

def create_review(data):
    if set(data)-{"account_type","author","text","source_urls","asset"}:
        raise ValueError("unexpected input field")
    account=data.get("account_type")
    role=ACCOUNT.get(account)
    author=data.get("author")
    if not role or not isinstance(author,str) or not re.fullmatch(r"urn:li:"+role+r":[a-zA-Z0-9_-]{1,128}",author):
        raise ValueError("author doesn't match declared account type")
    text=data.get("text")
    if not isinstance(text,str) or not 1<=len(text.strip())<=MAX_TEXT or len(text)>MAX_TEXT:
        raise ValueError("invalid content length")
    from urllib.parse import urlsplit
    urls=data.get("source_urls",[])
    if not isinstance(urls,list) or not 1<=len(urls)<=10:
        raise ValueError("one to ten first-party sources required")
    for url in urls:
        if not isinstance(url,str) or len(url)>1000:
            raise ValueError("invalid evidence URL")
        p=urlsplit(url)
        if p.scheme!="https" or p.hostname not in {"exoticalloycn.com","www.exoticalloycn.com"} or p.username or p.password or p.query or p.fragment:
            raise ValueError("use an exact clean first-party evidence URL")
    asset=data.get("asset")
    if asset is not None:
        allowed={"sha256","mime","size_bytes","page_count"}
        if not isinstance(asset,dict) or set(asset)-allowed or not HASH.fullmatch(str(asset.get("sha256",""))):
            raise ValueError("invalid review asset descriptor")
        mime=asset.get("mime")
        n=asset.get("size_bytes")
        if type(n) is not int or n<1:
            raise ValueError("invalid size")
        if mime=="application/pdf":
            count=asset.get("page_count")
            if n>100_000_000 or type(count) is not int or not 1<=count<=300:
                raise ValueError("PDF descriptor outside review limits")
        elif mime not in {"image/jpeg","image/png"} or n>20_000_000 or "page_count" in asset:
            raise ValueError("image outside local review policy")
    basis={"account_type":account,"author":author,"text":text,"source_urls":urls,"asset":asset}
    draft_hash=hashlib.sha256(json.dumps(basis,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")).hexdigest()
    return {"status":"APPROVAL_REQUIRED","execute":False,"publication_api_ready":False,
            "platform_permissions_verified":False,"asset_bytes_verified":False,"draft_sha256":draft_hash,"draft":basis}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("draft",type=Path)
    a=p.parse_args()
    print(json.dumps(create_review(json.loads(a.draft.read_text(encoding="utf-8"))),ensure_ascii=False,indent=2))

