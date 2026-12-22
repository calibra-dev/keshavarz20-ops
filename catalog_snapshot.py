"""Fresh, ordered catalog input gate. No scraping or previous-product reuse."""
import hashlib
import json
import re
from datetime import datetime
from urllib.parse import parse_qsl, urlsplit

HOST = "www.digikala.com"
PATH = "/search/category-consumable-parts/"
BRANDS = {4203,13669,4319,7439,2446,9543,15657,3928,5845,8840,3606,2980,2983,39128,13850,42964,51180,49902,6867,50905,3488,2717,11}


def validate_scope(url):
    p = urlsplit(url)
    if p.scheme != "https" or p.netloc != HOST or p.path != PATH or p.fragment:
        raise ValueError("Wrong category URL")
    items = parse_qsl(p.query, keep_blank_values=True, strict_parsing=True)
    if len(items) != len(BRANDS) or any(not re.fullmatch(r"brands\[\d+\]", k) or not re.fullmatch(r"\d+", v) for k,v in items):
        raise ValueError("Unexpected filter parameters")
    if len({k for k,v in items}) != len(BRANDS) or {int(v) for k,v in items} != BRANDS:
        raise ValueError("Brand scope mismatch")
    return p


def check_robots(text, url):
    """Conservative gate for the wildcard group of the published site policy.
    Unknown or ambiguous policy fails closed; not an authorization service.
    """
    p = validate_scope(url)
    groups = []
    agents, rules = [], []
    for line in text.splitlines():
        line = line.split("#",1)[0].strip()
        if ":" not in line:
            continue
        key,value = (v.strip() for v in line.split(":",1))
        key = key.lower()
        if key == "user-agent":
            if rules:
                groups.append((agents,rules))
                agents,rules = [],[]
            agents.append(value.lower())
        elif key in ("allow","disallow") and agents:
            rules.append((key,value))
    if agents:
        groups.append((agents,rules))
    wildcard = [rule for agents,rules in groups if "*" in agents for rule in rules]
    if not wildcard:
        return {"allowed":False,"reason":"No unambiguous wildcard policy","matched_rule":None}
    path = p.path + ("?" + p.query if p.query else "")
    matches = []
    for key,pattern in wildcard:
        if not pattern:
            continue
        tail = pattern.endswith("$")
        body = pattern[:-1] if tail else pattern
        regex = "^" + re.escape(body).replace(r"\*", ".*") + ("$" if tail else "")
        if re.search(regex,path):
            matches.append((len(body.replace("*","")),key == "allow",pattern,key))
    if not matches:
        return {"allowed":True,"reason":"No matching wildcard restriction; other source terms still apply","matched_rule":None}
    _,allowed,pattern,key = max(matches)
    return {"allowed":allowed,"reason":"Published wildcard policy","matched_rule":key+": "+pattern}


def validate_snapshot(data):
    """Validate consistency of a newly obtained, authorized complete listing.
    An observed count alone or an old partial sample does not qualify.
    """
    if not isinstance(data,dict):
        raise ValueError("Expected snapshot object")
    validate_scope(data["source_url"])
    stamp = datetime.fromisoformat(data["observed_at"].replace("Z","+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("Observation timestamp must include timezone")
    if data.get("complete") is not True:
        raise ValueError("Incomplete observation")
    count = data["observed_total"]
    rows = data["products"]
    if type(count) is not int or count < 1 or not isinstance(rows,list) or len(rows) != count:
        raise ValueError("Observed count does not match enumerated products")
    seen=set()
    for rank,row in enumerate(rows,1):
        if type(row.get("rank")) is not int or row["rank"] != rank:
            raise ValueError("Rank gap or reorder")
        pid = str(row["dkp"])
        if not re.fullmatch(r"[1-9]\d*",pid) or pid in seen:
            raise ValueError("Duplicate or invalid product ID")
        seen.add(pid)
        if not isinstance(row.get("title"),str) or not row["title"].strip():
            raise ValueError("Missing product title")
        link = urlsplit(row["url"])
        if link.scheme != "https" or link.netloc != HOST or not re.fullmatch(r"/product/dkp-"+pid+r"(?:/.*)?",link.path):
            raise ValueError("Product link does not match ID")
    canonical = json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    return {"status":"CONSISTENCY_PASS","count":count,"snapshot_sha256":hashlib.sha256(canonical).hexdigest(),
            "ranges":[[a,min(a+199,count)] for a in range(1,count+1,200)]}


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser()
    p.add_argument("snapshot")
    a=p.parse_args()
    print(json.dumps(validate_snapshot(json.loads(Path(a.snapshot).read_text(encoding="utf-8-sig"))),ensure_ascii=False,indent=2))
