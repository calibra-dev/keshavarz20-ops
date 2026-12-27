"""Bounded diagnostic of official public product navigation; no credentials, no purchases."""
import json,re,time,urllib.request,urllib.robotparser
from pathlib import Path
from urllib.parse import urlsplit,parse_qsl,unquote
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
HOSTS={"www.digikala.com","digikala.com"}
pid="98989"
start="https://www.digikala.com/product/dkp-"+pid+"/"
out=Path("route-probe");out.mkdir(exist_ok=True)
def safe_url(url):
    u=urlsplit(url)
    # Only report the public path and numeric product-identifying parameters.
    return {"host":u.hostname,"path":u.path[:300],
            "query_keys":[k for k,v in parse_qsl(u.query,keep_blank_values=True)],
            "matching_id_parameters":[k for k,v in parse_qsl(u.query,keep_blank_values=True) if v in (pid,"dkp-"+pid)],
            "fragment_has_id":bool(re.search(r"(?<!\d)"+pid+r"(?!\d)",unquote(u.fragment)))}
with urllib.request.urlopen("https://www.digikala.com/robots.txt",timeout=15) as f:
    assert f.status==200 and urlsplit(f.geturl()).hostname=="www.digikala.com"
    robots=f.read(1024*1024).decode()
rp=urllib.robotparser.RobotFileParser();rp.parse(robots.splitlines())
def permitted(url):
    u=urlsplit(url)
    return u.scheme=="https" and u.hostname in HOSTS and not u.username and not u.password and u.port in (443,None) and rp.can_fetch("*",url) and not re.search(r"/(?:account|login|register|checkout|payment|cart)(?:/|$)",u.path,re.I)
assert permitted(start)
def save(trace):
    tmp=out/"trace.tmp"
    tmp.write_text(json.dumps(trace,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(out/"trace.json")

def run():
    events=[];blocks=[]
    trace={"input_dkp":pid,"initial":safe_url(start),"events":events,"blocked_navigation":blocks,"phase":"starting","errors":[]}
    save(trace)
    with sync_playwright() as p:
        browser=p.chromium.launch()
        ctx=browser.new_context(locale="fa-IR",viewport={"width":1280,"height":900})
        page=ctx.new_page()
        def guard(route):
            req=route.request
            if req.is_navigation_request() and req.frame==page.main_frame and not permitted(req.url):
                blocks.append(safe_url(req.url));route.abort()
            else:route.continue_()
        page.route("**/*",guard)
        def record(resp):
            req=resp.request
            if req.is_navigation_request() and req.frame==page.main_frame:
                events.append({"status":resp.status,"url":safe_url(resp.url)})
        page.on("response",record)
        page.on("framenavigated",lambda frame:events.append({"navigation":safe_url(frame.url)}) if frame==page.main_frame else None)
        try:
            res=page.goto(start,wait_until="load",timeout=30000)
            trace.update(phase="navigated",current=safe_url(page.url),response=safe_url(res.url) if res else None,http_status=res.status if res else None)
            save(trace)
            if not res or res.status in (401,403,429,503) or blocks or not permitted(page.url):
                trace["phase"]="access_or_navigation_hold"
                return trace
            if res.status!=200:
                trace["phase"]="non_success_http"
                return trace
            try:
                page.wait_for_function("""() => { const t=(document.body?.innerText||'').replace(/\u200c/g,' '); return t.includes('جزئیات محصول')||t.includes('در این آدرس فعال نیست')||!!document.querySelector('h1'); }""",timeout=25000)
                trace["layout_wait"]="ready"
            except PlaywrightTimeout:
                trace["layout_wait"]="timeout"
            page.wait_for_timeout(1200)
            if blocks or not permitted(page.url):
                trace["phase"]="navigation_hold"
                return trace
            text=page.locator("body").inner_text(timeout=5000)
            trace.update(current=safe_url(page.url),title=page.title()[:250],body_excerpt=text[:1800])
            save(trace)
            stop=bool(re.search(r"Access denied|verify you are human|too many requests|سوپرمارکت\s+فعلا[ً]?\s+در این آدرس فعال نیست|نسخه جدید سوپرمارکت هنوز در این محدوده فعال نشده است",text,re.I))
            trace.update(region_or_access_notice=stop,phase="source_notice" if stop else "layout_inspection")
            save(trace)
            if not stop:
                trace["drawer"]=page.evaluate(r"""() => {
                  const vis=e=>!!e&&!!e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden';
                  const tx=e=>(e?.innerText||'').trim();
                  const trim=s=>s.replace(/\u200c/g,' ').trim();
                  const leaf=[...document.querySelectorAll('button,[role=button],h1,h2,h3,div,span')].filter(e=>vis(e)&&trim(tx(e)||e.getAttribute('aria-label')||'')==='جزئیات محصول'&&![...e.children].some(c=>vis(c)&&trim(tx(c))==='جزئیات محصول')).slice(0,4);
                  const panels=[];
                  for(let m of leaf)for(let i=0;m&&i<12&&m!==document.body;i++,m=m.parentElement){
                    const t=tx(m);
                    if(t.length>16000)break;
                    const attrs=[...m.attributes].filter(a=>a.name==='id'||a.name==='role'||a.name==='class'||/data-(?:product|sku|dkp|item)/i.test(a.name)).map(a=>[a.name,a.value.slice(0,250)]);
                    const imgs=[...m.querySelectorAll('img')].filter(vis).map(e=>({alt:e.alt,aria:e.parentElement?.getAttribute('aria-label')||'',host:new URL(e.currentSrc||e.src,location.href).hostname,width:e.naturalWidth,height:e.naturalHeight,display:e.getBoundingClientRect().width})).slice(0,15);
                    panels.push({depth:i,tag:m.tagName,attrs,lines:t.split(/\n+/).map(x=>x.trim()).filter(Boolean).slice(0,22),images:imgs});
                  }
                  const selected=[...document.querySelectorAll('[data-product-id],[data-productid],[data-sku],[data-dkp],[itemprop="productID"],[itemprop="sku"]')].filter(vis).slice(0,40).map(e=>({tag:e.tagName,attrs:[...e.attributes].filter(a=>/^(data-(product-id|productid|sku|dkp)|itemprop|content)$/.test(a.name)).map(a=>[a.name,a.value.slice(0,100)])}));
                  return {panels,selected};
                }""")
                trace["phase"]="inspected"
            return trace
        except Exception as e:
            trace["errors"].append(type(e).__name__)
            trace["phase"]="diagnostic_exception"
            return trace
        finally:
            try:trace["current"]=safe_url(page.url)
            except Exception:pass
            save(trace)
            if not blocks and permitted(page.url):
                try:page.screenshot(path=str(out/"drawer.png"),full_page=False,timeout=10000)
                except Exception as e:trace["errors"].append("screenshot:"+type(e).__name__)
            save(trace)
            browser.close()
trace=run()
save(trace)
print("ROUTE_TRACE "+json.dumps(trace,ensure_ascii=False),flush=True)
if trace.get("phase")!="inspected" or trace.get("layout_wait")!="ready" or trace.get("errors"):raise SystemExit("Diagnostic evidence saved; product layout remains unverified")
