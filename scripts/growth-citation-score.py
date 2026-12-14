"""Score verified query captures; never infer live AI performance from missing data."""
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit
import argparse
import json
from datetime import datetime

ALLOWED_MODES = {"consumer_search", "api_search", "manual_observation"}
HOSTS = {"exoticalloycn.com","www.exoticalloycn.com"}

def metric(n, d):
    return {"numerator":n,"denominator":d,"value":n/d if d else None}

def host(url):
    value=urlsplit(url)
    return value.hostname if value.scheme in {"http","https"} and not value.username and not value.password else None

def evaluate(questions, observations):
    ids={r["id"]:r for r in questions}
    if not ids or len(ids)!=len(questions):
        raise ValueError("missing or duplicate question IDs")
    groups=defaultdict(list)
    seen=set()
    invalid=Counter()
    for row in observations:
        identification=row["observation_id"]
        if not isinstance(identification,str) or not identification or identification in seen:
            raise ValueError("missing or duplicate observation ID")
        seen.add(identification)
        meta=ids[row["query_id"]]
        key=(row["platform"],row["mode"],row["locale"])
        if not key[0] or key[1] not in ALLOWED_MODES or row["locale"]!=meta["lang"]:
            raise ValueError("invalid platform stratum")
        if row["capture_status"]!="VERIFIED_SEARCH_RESPONSE":
            invalid[key]+=1
            continue
        if not row.get("timestamp") or not row.get("original_answer_ref") or not row.get("search_environment"):
            raise ValueError("verified capture requires timestamp, original answer and environment")
        parsed=datetime.fromisoformat(row["timestamp"].replace("Z","+00:00"))
        if parsed.utcoffset() is None:
            raise ValueError("verified timestamp must include its offset")
        if type(row.get("reviewed_recommendation")) not in (bool,type(None)):
            raise ValueError("recommendation must be reviewer-confirmed or null")
        groups[key].append(row)
    reports=[]
    for key in sorted(groups.keys()|invalid.keys()):
        rows=groups[key]
        platform,mode,locale=key
        d=len(rows)
        recommendations=[r["reviewed_recommendation"] for r in rows if r["reviewed_recommendation"] is not None]
        reports.append({
            "platform":platform,"mode":mode,"locale":locale,"valid_observations":d,"unusable_observations":invalid[key],
            "query_coverage":metric(len({r["query_id"] for r in rows}),sum(q["lang"]==locale for q in questions)),
            "reviewed_brand_mention":metric(sum(r.get("reviewed_brand_mention") is True for r in rows),sum(type(r.get("reviewed_brand_mention")) is bool for r in rows)),
            "direct_website_citation":metric(sum(any(host(u) in HOSTS for u in r.get("citations",[])) for r in rows),d),
            "reviewed_supplier_recommendation":metric(sum(recommendations),len(recommendations)),
            "recommendation_pending_review":d-len(recommendations)
        })
    return {"status":"MEASURED_SAMPLE" if any(groups.values()) else "NOT TESTED","strata":reports,
            "planned_questions":len(ids),"verified_responses":sum(map(len,groups.values()))}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("question_file",type=Path)
    p.add_argument("observation_file",type=Path,nargs="?")
    args=p.parse_args()
    questions=json.loads(args.question_file.read_text(encoding="utf-8"))["questions"]
    observations=json.loads(args.observation_file.read_text(encoding="utf-8")) if args.observation_file else []
    print(json.dumps(evaluate(questions,observations),ensure_ascii=False,indent=2))
