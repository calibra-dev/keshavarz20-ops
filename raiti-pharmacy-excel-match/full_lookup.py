"""Full inventory audit. Discovery via explicitly approved search API, verification via Chromium."""
import collections, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request, html
from pathlib import Path
from playwright.sync_api import sync_playwright
import sequential_lookup as seq
from catalog_verify import INPUT, BASE, norm, variant
OUT=Path("full-output"); OUT.mkdir(exist_ok=True)
BATCH=100
N=len(INPUT)
assert N==3382 and len({r["row"] for r in INPUT})==3382
KEY=os.environ.get("BRAVE_SEARCH_API_KEY","")
APPROVED=os.environ.get("RAITI_BRAVE_APPROVED","")=="true"
SEARCH_ENDPOINT="https://api.search.brave.com/res/v1/web/search"
UA="RaitiCatalogVerifier/1.0"
class AccessStop(Exception):pass

def allowed_product_path(text,path="/product/dkp-1234/"):
    # Robots groups, wildcard and terminal anchor, longest matching rule, Allow wins ties.
    groups=[]; agents=[]; rules=[]
    for raw in text.splitlines():
        line=raw.split("#",1)[0].strip()
        if ":" not in line:continue
        field,value=(s.strip() for s in line.split(":",1));field=field.lower()
        if field=="user-agent":
            if rules:groups.append((agents,rules));agents=[];rules=[]
            agents.append(value.lower())
        elif field in ("allow","disallow") and agents and value:
            rules.append((field,value))
    if agents:groups.append((agents,rules))
    matches=[(max((len(a) if a!="*" else 0 for a in aa if a=="*" or a in UA.lower()),default=-1),rr) for aa,rr in groups]
    specificity=max((x[0] for x in matches),default=-1)
    candidates=[]
    for specificity2,rr in matches:
        if specificity<0 or specificity2!=specificity:continue
        for field,pattern in rr:
            anchor=pattern.endswith("$")
            raw=pattern[:-1] if anchor else pattern
            expr="^"+re.escape(raw).replace(r"\*",".*")+("$" if anchor else "")
            if re.search(expr,path):candidates.append((len(raw.replace("*","")),field=="allow"))
    return not candidates or max(candidates)[1]

def verify_robots():
    req=urllib.request.Request(BASE+"/robots.txt",headers={"User-Agent":UA})
    try:
        with urllib.request.urlopen(req,timeout=20) as r:
            if r.status!=200:raise AccessStop("robots_http_"+str(r.status))
            text=r.read(1_000_001).decode("utf8")
        if len(text)>1_000_000 or "user-agent" not in text.lower():raise AccessStop("robots_unreadable")
        if not allowed_product_path(text):raise AccessStop("product_path_disallowed")
    except AccessStop:raise
    except Exception as e:raise AccessStop("robots_unavailable:"+type(e).__name__)
    return text

def make_queries(row):
    # At most two calls per inventory row; prioritize an exact validated GTIN if available.
    name=row["name"].strip()
    q=[name]
    alt=row.get("barcode") or variant(name)
    if alt and norm(alt)!=norm(name):q.append(alt)
    return q[:2]

def discover(q):
    if not KEY or not APPROVED:raise AccessStop("approved_search_api_not_configured")
    params=urllib.parse.urlencode({"q":q+" site:digikala.com/product/","country":"ALL","count":20})
    req=urllib.request.Request(SEARCH_ENDPOINT+"?"+params,headers={"X-Subscription-Token":KEY,"Accept":"application/json","User-Agent":UA})
    time.sleep(2)
    try:
        with urllib.request.urlopen(req,timeout=25) as r:
            data=json.loads(r.read(4_000_000))
    except urllib.error.HTTPError as e:
        if e.code in (401,402,403,429):raise AccessStop("search_provider_http_"+str(e.code))
        raise RuntimeError("search_provider_http_"+str(e.code))
    result={}
    for v in data.get("web",{}).get("results",[]):
        pid=seq.product_id(v.get("url",""))
        if pid:result.setdefault(pid,{"id":pid,"search_title":html.unescape(re.sub(r"<[^>]*>","",v.get("title","")))})
    return list(result.values())

def inspect(page,pid,robots):
    path="/product/dkp-"+pid+"/"
    if not allowed_product_path(robots,path):raise AccessStop("individual_product_path_disallowed")
    try:
        if not seq.open_page(page,BASE+path):return {"status":"page_http_error"}
    except seq.StopAccess as e:raise AccessStop(str(e))
    try:page.locator("h1").first.wait_for(timeout=7000)
    except Exception:pass
    d=page.evaluate(seq.PAGE_JS)
    if seq.BLOCK.search(d["body_start"]):raise AccessStop("product_challenge")
    canonical=d.get("canonical") or page.url
    valid=seq.product_id(canonical)==pid and seq.product_id(page.url)==pid
    images=[u for u in d["images"] if isinstance(u,str) and re.search(r"^https://(?:[^/]+\.)?(?:digikala\.com|digikalacdn\.com)/",u) and not re.search(r"logo|placeholder|default",u,re.I)]
    desc=(d["description"] if len(d["description"].strip())>=55 else d["intro"]).strip()
    # Do not use unrelated English text from recommendations as identity evidence.
    return {"status":"registered" if valid and d["h1"] and images and len(desc)>=55 else "incomplete_page","title":d["h1"],"titles":d["product_titles"],"gtins":d["gtins"],"image_present":bool(images),"description_present":len(desc)>=55,"valid_id":valid,"url":BASE+path}

def lookup(page,row,cache,robots):
    result={"row":row["row"],"name":row["name"],"queries":[],"candidates":[],"status":"unresolved"}
    seen=set()
    for q in make_queries(row):
        cs=discover(q)
        result["queries"].append({"query":q,"observed":len(cs)})
        cs=sorted(cs,key=lambda x:seq.rank(row["name"],x["search_title"]),reverse=True)
        for c in cs[:4]:
            pid=c["id"]
            if pid in seen:continue
            seen.add(pid)
            if pid not in cache:cache[pid]=inspect(page,pid,robots)
            p=cache[pid]; gtins=p.get("gtins",[]); barcode=row.get("barcode","")
            conflict=bool(barcode and gtins and barcode not in gtins)
            verified=p["status"]=="registered" and not conflict and (bool(barcode and barcode in gtins) or any(seq.strong_name(row["name"],t) for t in p.get("titles",[])))
            evidence="exact_gtin" if verified and barcode and barcode in gtins else ("strong_name_match" if verified else "")
            result["candidates"].append({"id":pid,"title":p.get("title",c["search_title"]),"status":p["status"],"match":evidence,"confirmed":verified,"barcode_conflict":conflict,"image_present":p.get("image_present",False),"description_present":p.get("description_present",False)})
            if verified:
                result["status"]="confirmed";return result
    if any(c["status"]=="registered" for c in result["candidates"]):result["status"]="needs_identity_review"
    elif result["candidates"]:result["status"]="unverified_candidates"
    else:result["status"]="no_index_result"
    return result

def batch(index):
    rows=INPUT[index*BATCH:(index+1)*BATCH]
    assert rows
    target=OUT/f"batch-{index:02d}.jsonl"
    blocked=""; errors=0; deadline=time.monotonic()+325*60
    try:
        robots=verify_robots()
    except AccessStop as e:
        (OUT/f"blocked-{index:02d}.json").write_text(json.dumps({"reason":str(e),"attempted":0}),encoding="utf8");return 3
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        context=browser.new_context(locale="fa-IR",user_agent=UA)
        page=context.new_page();cache={}
        with target.open("w",encoding="utf8") as f:
            for row in rows:
                if time.monotonic()>deadline:blocked="batch_time_budget";break
                try:record=lookup(page,row,cache,robots);errors=0
                except AccessStop as e:
                    blocked=str(e);record={"row":row["row"],"name":row["name"],"status":"access_blocked","candidates":[],"error":blocked}
                except Exception as e:
                    errors+=1;record={"row":row["row"],"name":row["name"],"status":"browser_or_search_error","candidates":[],"error":type(e).__name__}
                    if errors>=3:blocked="three_consecutive_errors"
                f.write(json.dumps(record,ensure_ascii=False)+"\n");f.flush()
                print("ROW",row["row"],record["status"],"IDS",",".join(c["id"] for c in record["candidates"] if c.get("confirmed")),flush=True)
                if blocked:break
        context.close();browser.close()
    if blocked:
        (OUT/f"blocked-{index:02d}.json").write_text(json.dumps({"reason":blocked}),encoding="utf8");print("STOP",blocked,flush=True);return 3
    return 0

def merge():
    root=Path("full-merged");root.mkdir(exist_ok=True)
    by_row={}
    for f in Path("downloaded").rglob("batch-*.jsonl"):
        for l in f.read_text(encoding="utf8").splitlines():
            if not l.strip():continue
            r=json.loads(l)
            if r["row"] in by_row:raise ValueError("duplicate source row")
            by_row[r["row"]]=r
    if not set(by_row)<=set(r["row"] for r in INPUT):raise ValueError("unexpected source row")
    rows=[by_row.get(r["row"],{"row":r["row"],"name":r["name"],"status":"not_attempted","candidates":[]}) for r in INPUT]
    confirmed={c["id"] for r in rows for c in r["candidates"] if c.get("confirmed") and c.get("image_present") and c.get("description_present") and c.get("match") in ("exact_gtin","strong_name_match")}
    counts=collections.Counter(r["status"] for r in rows)
    # No index result is not proof of absence from the actual catalog.
    fully_searched=len(by_row)==N and not any(counts[s] for s in ("access_blocked","browser_or_search_error","not_attempted"))
    resolved=fully_searched and counts["confirmed"]==N
    blocks=[]
    for f in Path("downloaded").rglob("blocked-*.json"):
        blocks.append(json.loads(f.read_text(encoding="utf8")))
    for f in Path("downloaded").rglob("preflight.json"):
        blocks.append(json.loads(f.read_text(encoding="utf8")))
    output_name="confirmed-ids.txt" if fully_searched else "partial-confirmed-ids.txt"
    (root/output_name).write_text("".join(p+"\n" for p in sorted(confirmed,key=int)),encoding="utf8")
    (root/"rows.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf8")
    (root/"unresolved-rows.tsv").write_text("".join(str(r["row"])+"\t"+r["status"]+"\t"+r["name"].replace("\t"," ")+"\n" for r in rows if r["status"]!="confirmed"),encoding="utf8")
    summary={"source_rows":N,"attempted_rows":len(by_row),"confirmed_rows":counts["confirmed"],"confirmed_unique_ids":len(confirmed),"all_rows_searched":fully_searched,"all_rows_exactly_matched":resolved,"status_counts":dict(counts),"blockers":blocks,"method":"approved search index + sequential Chromium verification; no sitemap; no availability filter","limitations":"No index result does not prove a product is absent. Only exact identity matches with image and description are exported."}
    (root/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf8")
    print("SUMMARY",json.dumps(summary,ensure_ascii=False),flush=True)

def selftest():
    robots="User-agent: *\nDisallow: *?*\nDisallow: /product/private\nAllow: /product/dkp-"
    assert allowed_product_path(robots,"/product/dkp-123/")
    assert not allowed_product_path(robots,"/search/?q=abc")
    assert not allowed_product_path(robots,"/product/private")
    assert len(make_queries({"name":"A","barcode":"1234567890123"}))==2
    assert len(make_queries({"name":"A","barcode":""}))<=2
    assert sum(len(INPUT[i:i+BATCH]) for i in range(0,N,BATCH))==N
    seq.selftest()
    print("FULL SELFTEST PASS",flush=True)

if __name__=="__main__":
    if sys.argv[1]=="selftest":selftest()
    elif sys.argv[1]=="merge":merge()
    elif sys.argv[1]=="preflight":
        selftest()
        if not KEY or not APPROVED:
            (OUT/"preflight.json").write_text(json.dumps({"reason":"approved_search_api_not_configured","requires":"BRAVE_SEARCH_API_KEY secret and RAITI_BRAVE_APPROVED=true variable","max_requests":6764}),encoding="utf8")
            print("BLOCKED: No approved search API configured; no external paid request made",flush=True)
            raise SystemExit(3)
        try:verify_robots()
        except AccessStop as e:
            (OUT/"preflight.json").write_text(json.dumps({"reason":str(e)}),encoding="utf8");raise SystemExit(3)
        (OUT/"preflight.json").write_text(json.dumps({"status":"passed","max_requests":6764}),encoding="utf8")
    else:raise SystemExit(batch(int(sys.argv[1])))
