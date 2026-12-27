"""Sequential brand census using the existing NestAPI search transport. IDs only."""
import json,re,sys,time,unicodedata,os
from pathlib import Path
import nestapi_lookup as n
from brand_progress import Reporter, GitHubSink, ReportingError

BRANDS=json.loads((Path(__file__).parent/"photo_brands.json").read_text())
OUT=Path("brand-output");OUT.mkdir(exist_ok=True)
LIMIT=20
MAX_PAGES=100
AMBIGUOUS={"مای","my","medical","مدیکال","select","سلکت","prime","پرایم","mint","مینت","clear","کلیر","bath","بس","deet","دیت","resource","ریسورس","emotion","ایموشن","dy","nitro","نیترو","police","پلیس","lord","لرد","saj"}
def norm(x):
    return " ".join(re.sub(r"[^\w]+"," ",unicodedata.normalize("NFKD",str(x)).translate(n.DIGITS).lower().replace("\u0640","").replace("\u200c"," ")).split())
def compact(x):
    return norm(x).replace(" ","")
def brandmatch(b,p):
    aliases=[b["brand"]]+b["aliases"]
    explicit=p.get("brand")
    if isinstance(explicit,dict):explicit=explicit.get("title_fa") or explicit.get("title") or explicit.get("name")
    if isinstance(explicit,str) and explicit.strip():
        return "explicit_brand" if compact(explicit) in {compact(a) for a in aliases} else ""
    for t in n.titles(p):
        for a in aliases:
            aa=norm(a)
            if not aa or aa in AMBIGUOUS:continue
            if re.search(r"(?<!\w)"+re.escape(aa)+r"(?!\w)",norm(t)):
                return "title_brand"
    return ""
def query_page(q,page):
    raw=n.call({"q":q,"sort":"relevance","in_stock":"false","page":page,"limit":LIMIT})
    if raw is None:return []
    ps=n.product_objects(raw)
    if not ps and not (isinstance(raw,list) and not raw or isinstance(raw,dict) and any(raw.get(k)==[] for k in n.WRAPPERS)):
        raise n.Stop("unrecognized_product_schema")
    return ps
def selftest():
    assert len(BRANDS)==152 and len({b["brand"] for b in BRANDS})==152
    b={"brand":"سینره","aliases":["Cinere"]}
    assert brandmatch(b,{"title_fa":"شامپو سینره مدل الف"})=="title_brand"
    assert not brandmatch(b,{"title_fa":"شامپو سینره","brand":"دیگر"})
    assert not brandmatch({"brand":"مای","aliases":["MY"]},{"title_fa":"شامپو مای"})
    assert n.get_id({"id":123,"url":"https://www.digikala.com/product/dkp-123/"})=="123"
    print("SELFTEST PASS",flush=True)
def run(reporter):
    selftest()
    start=int(os.environ.get("BRAND_START","1"))
    if not 1<=start<=len(BRANDS):raise ValueError("invalid start brand")
    records=[];ids=set();blocked=""
    pending=list(range(start-1,len(BRANDS)))
    if start==135:
        prior=Path(os.environ["PRIOR_BRAND_OUTPUT"])
        audit=json.loads((prior/"brand-audit.json").read_text(encoding="utf-8"))
        seed=(prior/"Product-IDs-PARTIAL.txt").read_text(encoding="utf-8").splitlines()
        assert len(audit)==135 and [r["brand"] for r in audit]==[b["brand"] for b in BRANDS[:135]]
        assert audit[63]["status"]=="skipped_after_prior_block" and audit[134]["status"]=="blocked"
        assert len(seed)==11777 and len(set(seed))==11777 and all(re.fullmatch(r"[1-9][0-9]*",x) for x in seed)
        assert set(seed)=={x for r in audit for x in r["ids"]}
        records=[r for j,r in enumerate(audit,1) if j not in (64,135)]
        assert len(records)==133 and all(r["status"]=="searched" for r in records)
        ids=set(seed)
        reporter.prior_finished_indices={j for j in range(1,135) if j!=64}
        for j,r in enumerate(audit,1):
            if j in reporter.prior_finished_indices:reporter.complete_brand(j,r,0)
        reporter.seed_ids=len(ids)
        reporter.ids.update(ids)
        pending=list(range(134,len(BRANDS)))+[63]
        (OUT/"brand-audit.json").write_text(json.dumps(records,ensure_ascii=False,indent=2))
        (OUT/"Product-IDs-PARTIAL.txt").write_text("".join(x+"\n" for x in sorted(ids,key=int)))
        print("RESUME_VERIFIED",start,"prior_unique_ids",len(ids),"pending",len(pending),flush=True)
    elif start!=1:
        prior=Path(os.environ["PRIOR_BRAND_OUTPUT"])
        records=json.loads((prior/"brand-audit.json").read_text(encoding="utf-8"))
        assert start==65 and len(records)==64, "unexpected prior checkpoint"
        assert [r["brand"] for r in records]==[b["brand"] for b in BRANDS[:64]], "prior brand order mismatch"
        assert records[63]["status"]=="blocked", "expected blocked brand 64"
        assert all(r["status"]!="blocked" for r in records[:63])
        seed=(prior/"Product-IDs-PARTIAL.txt").read_text(encoding="utf-8").splitlines()
        assert len(seed)==6028 and len(set(seed))==6028 and all(re.fullmatch(r"[1-9][0-9]*",x) for x in seed), "invalid prior ID set"
        assert set(seed)=={x for r in records for x in r["ids"]}, "prior audit ID mismatch"
        ids=set(seed)
        for j,r in enumerate(records[:63],1):
            reporter.complete_brand(j,r,0)
        # Brand 64 was blocked. Preserve the audit record but never mark it finished.
        records[63]["status"]="skipped_after_prior_block"
        reporter.skipped_brands=[64]
        reporter.seed_ids=len(ids)
        reporter.ids.update(ids)
        (OUT/"brand-audit.json").write_text(json.dumps(records,ensure_ascii=False,indent=2))
        (OUT/"Product-IDs-PARTIAL.txt").write_text("".join(x+"\n" for x in sorted(ids,key=int)))
        print("RESUME_VERIFIED",start,"prior_unique_ids",len(ids),"skipped",64,flush=True)
    reporter.start()
    deadline=time.monotonic()+320*60
    for i in pending:
        b=BRANDS[i]
        r={"brand":b["brand"],"queries":[],"ids":[],"status":"searched"}
        found=set(audit[i]["ids"]) if start==135 and i in (63,134) else set()
        # Persian plus primary English spelling; additional variants only when distinct.
        queries=list(dict.fromkeys([b["brand"]]+b["aliases"]))
        try:
            reporter.observe(index=i+1,brand=b['brand'],requests=n.REQUESTS)
            for q in queries:
                if time.monotonic()>deadline:raise n.Stop("time_budget")
                seen_pages=set();qr={"query":q,"pages":0,"results":0,"stop":""}
                r["queries"].append(qr)
                for page in range(1,MAX_PAGES+1):
                    if time.monotonic()>deadline:raise n.Stop("time_budget")
                    reporter.observe(index=i+1,brand=b['brand'],query=q,page=page,requests=n.REQUESTS)
                    ps=query_page(q,page)
                    signature=tuple(sorted({n.get_id(p) for p in ps if n.get_id(p)}))
                    qr["pages"]+=1;qr["results"]+=len(ps)
                    reporter.observe(index=i+1,brand=b['brand'],query=q,page=page,requests=n.REQUESTS,page_done=True)
                    if not ps:qr["stop"]="empty_page";break
                    if signature in seen_pages:qr["stop"]="repeated_page";r["status"]="pagination_unverified";break
                    seen_pages.add(signature)
                    for p in ps:
                        pid=n.get_id(p)
                        if pid and n.url_id(p.get("url"))==pid and brandmatch(b,p):found.add(pid)
                    reporter.observe(index=i+1,brand=b['brand'],query=q,page=page,requests=n.REQUESTS,new_ids=found)
                    if len(ps)<LIMIT:qr["stop"]="short_page";break
                else:
                    qr["stop"]="page_cap";r["status"]="page_cap_reached"
        except (n.Stop, ReportingError) as e:
            blocked=str(e);r["status"]="blocked";r["reason"]=blocked
        r["ids"]=sorted(found,key=int);ids.update(found);records.append(r)
        if start==135:
            order={b["brand"]:j for j,b in enumerate(BRANDS)}
            records.sort(key=lambda rec:order[rec["brand"]])
        (OUT/"brand-audit.json").write_text(json.dumps(records,ensure_ascii=False,indent=2))
        (OUT/"Product-IDs-PARTIAL.txt").write_text("".join(x+"\n" for x in sorted(ids,key=int)))
        print("BRAND",i+1,b["brand"],r["status"],"ids",len(found),"total",len(ids),"requests",n.REQUESTS,flush=True)
        reporter.complete_brand(i+1,r,n.REQUESTS)
        if blocked:break
    full=len(records)==len(BRANDS) and {r["brand"] for r in records}=={b["brand"] for b in BRANDS} and all(r["status"]=="searched" for r in records)
    summary={"brands":len(BRANDS),"processed":sum(r["status"] not in ("blocked","skipped_after_prior_block") for r in records),"skipped_brands":[64] if start==65 else [],"unique_ids":len(ids),"all_query_pages_exhausted":full,"blocked":blocked,"requests":n.REQUESTS,"limitations":"Brand inferred from explicit field or distinctive title tokens. Ambiguous names without explicit brand excluded. Keyword search does not establish complete catalog coverage. No stock filter, no detail or image downloads."}
    (OUT/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2))
    if full:(OUT/"Product-IDs-PARTIAL.txt").rename(OUT/"Product-IDs.txt")
    print("SUMMARY",json.dumps(summary,ensure_ascii=False),flush=True)
    reporter.finish('blocked' if blocked else ('queries_finished' if full else 'incomplete'),blocked)
    return 3 if blocked else 0
def smoke():
    import tempfile
    original_brands,original_query,original_out,original_limit=BRANDS[:],query_page,OUT,LIMIT
    # Exercise genuine engine code with deterministic synthetic responses; zero provider requests.
    test_brand={"brand":"FixtureBrand","aliases":[]}
    def fake(q,page):
        assert q=="FixtureBrand" and page==1
        time.sleep(2)
        return [{"id":123456789,"title_en":"FixtureBrand sample","url":"https://www.digikala.com/product/dkp-123456789/"}]
    reporter=Reporter(1,OUT,GitHubSink(),interval=1,mode="smoke_test")
    reporter.start()
    reporter.observe(index=1,brand=test_brand["brand"],query="FixtureBrand",page=1)
    products=fake("FixtureBrand",1)
    ids=[n.get_id(p) for p in products if brandmatch(test_brand,p) and n.url_id(p.get("url"))==n.get_id(p)]
    reporter.observe(index=1,brand=test_brand["brand"],query="FixtureBrand",page=1,new_ids=ids,page_done=True)
    reporter.complete_brand(1,{"brand":test_brand["brand"],"status":"searched","ids":ids},0)
    reporter.finish("smoke_passed")
    snap=json.loads((OUT/"progress.json").read_text())
    assert snap["unique_ids"]==1 and snap["finished_brands"]==1 and snap["requests"]==0 and snap["sequence"]>=3
    print("LIVE_SMOKE_PASS",flush=True)
if __name__=="__main__":
    if "--smoke" in sys.argv:
        smoke()
    else:
        sys.exit(run(Reporter(len(BRANDS),OUT,GitHubSink())))
