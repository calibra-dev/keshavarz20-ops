"""Sequential, single-worker product lookup. No sitemap, no concurrency or access-control bypass."""
import collections, json, os, re, sys, time
from pathlib import Path
from urllib.parse import quote, urlparse
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
from catalog_verify import INPUT, VAR, norm, variant, tokens, nums, PAGE_JS, BASE

ROOT=Path("sequential-output")
ROOT.mkdir(exist_ok=True)
N=len(INPUT)
BATCH=100
assert N==3382
assert len({r["row"] for r in INPUT})==3382
PAUSE=2.0
LIMIT=4
EXTRACT=r"""() => {
 const rows=[];
 for(const a of document.querySelectorAll('a[href*="/product/dkp-"]')){
  const h=a.querySelector('h2,h3,h4'), im=a.querySelector('img');
  const title=(h?.innerText||im?.alt||a.innerText||'').trim().replace(/\s+/g,' ');
  if(title.length>=3)rows.push({url:a.href,title:title.slice(0,350)});
 }
 return rows;
}"""
EMPTY=re.compile(r"نتیجه.?ای یافت نشد|کالایی یافت نشد|محصولی یافت نشد|کالایی با این مشخصات|نتیجه.?ای برای جستجو|هیچ کالایی|no results found",re.I)
BLOCK=re.compile(r"access denied|verify you are human|captcha|too many requests|attention required|checking your browser",re.I)
EXTRA=set("محصول مدل برند حجم وزن بسته عدد تعداد میلی لیتر میلیگرم میلی‌گرم گرم کرم ژل شامپو شربت قرص کپسول پودر اسپری محلول قطره مسواک خمیر دندان دهانشویه لوسیون tablet tablets capsule capsules cream gel shampoo syrup powder spray solution drop drops toothbrush toothpaste mouthwash lotion product brand model pack pieces pcs".split())
TYPES=set("کرم ژل شامپو شربت قرص کپسول پودر اسپری محلول قطره مسواک خمیر دندان دهانشویه لوسیون".split())
DISTINCT=set("نرم متوسط سخت soft medium hard sensitive classic max fresh super junior adult kids کودک بزرگسال".split())
def product_id(url):
    try:
        p=urlparse(url)
        if p.hostname!="www.digikala.com" or p.scheme!="https":return None
        m=re.match(r"/product/dkp-(\d+)(?:/|$)",p.path)
        return m.group(1) if m else None
    except Exception:return None
def strong_name(source,title):
    for q in set([norm(source),variant(source)]):
        for t in set([norm(title),variant(title)]):
            a,b=tokens(q),tokens(t)
            if not a or not b:continue
            if nums(q)!=nums(t):continue
            if a&DISTINCT != b&DISTINCT:continue
            if a&TYPES and not (a&TYPES <= b&TYPES):continue
            informative={x for x in a-EXTRA if len(x)>=2}
            if len(informative)<2:continue
            if a==b:return True
            if a<=b and b-a<=EXTRA:return True
    return False
def rank(source,title):
    ans=0.
    for q in set([norm(source),variant(source)]):
        for t in set([norm(title),variant(title)]):
            a,b=tokens(q),tokens(t)
            if not a or not b:continue
            if nums(q) and not nums(q)<=nums(t):continue
            info=(a-EXTRA)
            hits=info&b
            if not hits:continue
            score=.7*len(hits)/max(1,len(info))+.3*len(a&b)/len(a)
            if strong_name(q,t):score+=1.
            ans=max(ans,score)
    return ans
class StopAccess(Exception):pass
def open_page(page,url):
    time.sleep(PAUSE)
    r=page.goto(url,wait_until="domcontentloaded",timeout=30000)
    if r and r.status in (401,403,429):raise StopAccess("HTTP "+str(r.status))
    if r and r.status>=500:raise RuntimeError("HTTP "+str(r.status))
    if not r or r.status!=200:return False
    start=page.locator("body").inner_text(timeout=8000)[:2500]
    if BLOCK.search(start):raise StopAccess("access challenge")
    return True
def search(page,q):
    url=BASE+"/search/?q="+quote(q,safe="")
    if not open_page(page,url):return [],"search_http_error"
    try:page.wait_for_selector('a[href*="/product/dkp-"]',timeout=8000)
    except PWTimeout:pass
    body=page.locator("body").inner_text(timeout=8000)[:5000]
    if BLOCK.search(body):raise StopAccess("search challenge")
    out={}
    for c in page.evaluate(EXTRACT):
        pid=product_id(c["url"])
        if pid and pid not in out:out[pid]={"id":pid,"search_title":c["title"]}
    return list(out.values())[:20],("observed" if out else ("explicit_no_results" if EMPTY.search(body) else "search_inconclusive"))
def inspect(page,pid):
    url=BASE+"/product/dkp-"+pid+"/"
    if not open_page(page,url):return {"status":"page_http_error"}
    try:page.locator("h1").first.wait_for(timeout=7000)
    except PWTimeout:pass
    d=page.evaluate(PAGE_JS)
    if BLOCK.search(d["body_start"]):raise StopAccess("product challenge")
    canonical=d.get("canonical") or page.url
    valid_id=product_id(canonical)==pid and product_id(page.url)==pid
    im=any(isinstance(u,str) and re.search(r"^https://(?:[^/]+\.)?(?:digikala\.com|digikalacdn\.com)/",u) and not re.search(r"logo|placeholder|default",u,re.I) for u in d["images"])
    intro=bool(len(d["description"].strip())>=55 or len(d["intro"].strip())>=55)
    return {"status":"registered" if valid_id and d["h1"] and im and intro else "incomplete_page","title":d["h1"],"titles":d["product_titles"]+d["english_titles"],"gtins":d["gtins"],"image_present":im,"description_present":intro,"valid_id":valid_id}
def row_lookup(page,r,cache):
    result={"row":r["row"],"name":r["name"],"queries":[],"candidates":[],"status":"unresolved"}
    source=r["name"]
    # One row at a time; original name first. Use one alternate only if needed.
    alt=variant(source)
    qs=[source]
    if alt and alt!=norm(source):qs.append(alt)
    elif r.get("barcode"):qs.append(r["barcode"])
    seen=set()
    for q in qs:
        candidates,state=search(page,q)
        result["queries"].append({"query":q,"status":state,"observed":len(candidates)})
        scored=sorted(candidates,key=lambda x:rank(source,x["search_title"]),reverse=True)
        for c in scored:
            pid=c["id"]
            if pid in seen:continue
            score=rank(source,c["search_title"])
            if len(seen)>=LIMIT:break
            if score<.35 and len(seen)>=2:continue
            seen.add(pid)
            if pid not in cache:cache[pid]=inspect(page,pid)
            p=cache[pid]
            gtins=p.get("gtins",[])
            barcode=r.get("barcode","")
            conflict=bool(barcode and gtins and barcode not in gtins)
            verified=p["status"]=="registered" and not conflict and (bool(barcode and barcode in gtins) or any(strong_name(source,t) for t in p.get("titles",[])))
            evidence="exact_gtin" if verified and barcode and barcode in gtins else ("strong_name_match" if verified else "")
            result["candidates"].append({"id":pid,"title":p.get("title",c["search_title"]),"status":p["status"],"match":evidence,"confirmed":verified,"barcode_conflict":conflict,"image_present":p.get("image_present",False),"description_present":p.get("description_present",False)})
            if verified:
                result["status"]="confirmed"
                return result
        if len(seen)>=LIMIT:break
    if any(c["status"]=="registered" for c in result["candidates"]):
        result["status"]="review"
    elif result["queries"] and all(q["status"]=="explicit_no_results" for q in result["queries"]):
        result["status"]="no_result_observed"
    elif result["candidates"]:result["status"]="unverified_candidates"
    else:result["status"]="search_inconclusive"
    return result
def run_batch(batch):
    start=batch*BATCH
    selected=INPUT[start:start+BATCH]
    assert selected
    target=ROOT/f"batch-{batch:02d}.jsonl"
    deadline=time.monotonic()+3300
    cache={}
    errors=0
    blocked=""
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        context=browser.new_context(locale="fa-IR")
        page=context.new_page()
        with target.open("w",encoding="utf-8") as f:
            for r in selected:
                if time.monotonic()>deadline:
                    blocked="batch_time_budget";break
                try:
                    record=row_lookup(page,r,cache);errors=0
                except StopAccess as e:
                    record={"row":r["row"],"name":r["name"],"status":"access_blocked","error":str(e),"candidates":[]}
                    blocked=str(e)
                except Exception as e:
                    errors+=1
                    record={"row":r["row"],"name":r["name"],"status":"browser_error","error":str(e)[:250],"candidates":[]}
                    if errors>=3:blocked="three_consecutive_browser_errors"
                f.write(json.dumps(record,ensure_ascii=False)+"\n");f.flush()
                print("ROW",r["row"],record["status"],"CONFIRMED_IDS",",".join(c["id"] for c in record["candidates"] if c.get("confirmed")),flush=True)
                if blocked:break
        context.close();browser.close()
    if blocked:
        print("STOP",blocked,flush=True)
        return 3
    return 0
def merge():
    root=Path("sequential-merged");root.mkdir(exist_ok=True)
    by_row={}
    for f in Path("downloaded").rglob("batch-*.jsonl"):
        for l in f.read_text(encoding="utf-8").splitlines():
            if l.strip():
                r=json.loads(l)
                if r["row"] in by_row:raise ValueError("duplicate row in batches")
                by_row[r["row"]]=r
    if not set(by_row)<=set(r["row"] for r in INPUT):raise ValueError("unknown source row")
    rows=[by_row.get(r["row"],{"row":r["row"],"name":r["name"],"status":"not_attempted","candidates":[]}) for r in INPUT]
    confirmed={c["id"] for r in rows for c in r["candidates"] if c.get("confirmed")}
    review={c["id"] for r in rows for c in r["candidates"] if c.get("status")=="registered"}-confirmed
    counts=collections.Counter(r["status"] for r in rows)
    complete=not any(counts[s] for s in ("not_attempted","access_blocked","browser_error","search_inconclusive","unverified_candidates"))
    name="confirmed-ids.txt" if complete else "partial-confirmed-ids.txt"
    (root/name).write_text("".join(p+"\n" for p in sorted(confirmed,key=int)),encoding="utf8")
    (root/"review-ids.txt").write_text("".join(p+"\n" for p in sorted(review,key=int)),encoding="utf8")
    (root/"rows.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf8")
    summary={"source_rows":N,"attempted_rows":len(by_row),"confirmed_rows":counts["confirmed"],"confirmed_unique_ids":len(confirmed),"review_unique_ids":len(review),"complete":complete,"status_counts":dict(counts),"method":"sequential Chromium name search; registered product-page image and description required; no availability filter"}
    (root/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf8")
    print("SUMMARY",json.dumps(summary,ensure_ascii=False),flush=True)
def selftest():
    assert product_id(BASE+"/product/dkp-1234/")== "1234"
    assert product_id("https://example.com/product/dkp-1234/") is None
    assert strong_name("2080 Medium Classic","2080 Medium Classic Toothbrush")
    assert not strong_name("2080 Medium Classic","2080 Soft Classic Toothbrush")
    assert not strong_name("Example Brand 100 mg","Example Brand 200 mg")
    assert not strong_name("Example Brand","Example Brand 100")
    print("SELFTEST PASS",flush=True)
if __name__=="__main__":
    if sys.argv[1]=="merge":merge()
    elif sys.argv[1]=="selftest":selftest()
    else:sys.exit(run_batch(int(sys.argv[1])))
