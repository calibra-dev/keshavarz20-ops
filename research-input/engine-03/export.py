import json,re,io,hashlib,time,unicodedata,urllib.robotparser,urllib.request,urllib.error,os,sys,base64
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit,parse_qsl
from PIL import Image
from playwright.sync_api import sync_playwright
from pack_batches import image_filename,is_multipack,validate_details as strict_validate_details,validate_jpeg,strip_urls
from zipfile import ZipFile,ZIP_DEFLATED
ENGINE_ID="engine-03"
ENGINE_BRANCH="raiti-export-engine-03"
ENGINE_ROOT=Path("research-input/engine-03")
def validate_input(text):
    rows=text.splitlines()
    if not (1<=len(rows)<=10000):raise ValueError("Input must contain 1 to 10000 unique product IDs")
    if not all(re.fullmatch(r"[0-9]{1,18}",x) for x in rows):raise ValueError("One numeric ID per line is required")
    if len(rows)!=len(set(rows)):raise ValueError("Duplicate input ID; deduplicate the input explicitly")
    return rows

IS_SELFTEST=sys.argv[1:]==["selftest"]
# Synthetic identifiers never enter the live browser workflow.
ids=validate_input("\n".join(str(900000000000+i) for i in range(501))) if IS_SELFTEST else validate_input((ENGINE_ROOT/"ids.txt").read_text(encoding="utf-8-sig"))
input_sha=hashlib.sha256(("\n".join(ids)+"\n").encode()).hexdigest()
rank_by_id={pid:rank for rank,pid in enumerate(ids,1)}
TERMINAL={"PASS","EXCLUDED_COLLECTION_OR_MULTIPACK","EXCLUDED_DUPLICATE","EXCLUDED_SOURCE_NOT_FOUND"}
def norm(s):
    return re.sub(r"\s+"," ",unicodedata.normalize("NFKC",s or "").replace("\u200c"," ").replace("ي","ی").replace("ك","ک")).strip()
def clean_title(s):
    t=norm(s)
    t=re.sub(r"^[\u200e\u200f\u202a-\u202e\u2066-\u2069]+","",t)
    for prefix in ("خرید و قیمت ","ناموجود"):
        if t.startswith(prefix):t=t[len(prefix):].strip()
    return t
def key(s):
    return re.sub(r"[\s\u200e\u200f\u202a-\u202e\u2066-\u2069]","",norm(s)).translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩","01234567890123456789")).casefold()
def title_key(s):
    return key(clean_title(s))
regression_pairs=[["ناموجودمکمل روغن موتور لیکومولی مدل Motil ver حجم 300 میلی لیتر","خرید و قیمت مکمل روغن موتور لیکومولی مدل Motil ver حجم 300 میلی لیتر"],["ناموجودفیلتر روغن خودرو آترود کد 55 مناسب برای  پراید","خرید و قیمت فیلتر روغن خودرو آترود کد 55 مناسب برای  پراید"],["ناموجودروغن گیربکس کانادا لوبریفنت مدل 250 حجم 0.946 لیتر","خرید و قیمت روغن گیربکس کانادا لوبریفنت مدل 250 حجم 0.946 لیتر"],["ناموجودروغن موتور لوبریفنت کانادا مدل 25000 20W50 SL حجم 1 لیتر","خرید و قیمت روغن موتور لوبریفنت کانادا مدل 25000 20W50 SL حجم 1 لیتر"],["ناموجودانژکتور شوی لیکومولی مدل Injection Cleaner حجم 300 میلی لیتر","خرید و قیمت انژکتور شوی لیکومولی مدل Injection Cleaner حجم 300 میلی لیتر"],["ناموجود فیلتر روغن خودرو امان مدل AFL 01118 مناسب لیفان 520","خرید و قیمت  فیلتر روغن خودرو امان مدل AFL 01118 مناسب لیفان 520"]]
for original,alt in regression_pairs:
    assert title_key(original)==title_key(alt), (original,alt)
assert title_key("روغن موتور حجم ۱ لیتر")!=title_key("روغن موتور حجم ۴ لیتر")
assert title_key("روغن موتور 10W40")!=title_key("روغن موتور 20W50")
print("REGRESSION: six real title mismatches and two distinct-variant tests PASS",flush=True)
def excluded(title,rows):
    # A single retail bottle or box may contain many tablets, pads or wipes.
    # Exclude explicitly bundled retail products, not internal unit counts.
    t=norm(title).translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩","01234567890123456789"))
    if re.search(r"(?:^|\s)(?:مجموعه|پک|ست)(?:\s|$)",t):return True
    if re.search(r"(?:بسته|پک)\s*(?:ی|ای)?\s*(?:[2-9]\d*|1\d+)\s*(?:تایی|تکه|محصول|قوطی|بطری|بسته|تیوب)",t):return True
    if re.search(r"(?:بسته|پک)\s*(?:ی|ای)?\s*(?:دو|سه|چهار|پنج|شش|هفت|هشت|نه|ده)\s*(?:تایی|محصول|قوطی|بطری|بسته|تیوب)",t):return True
    for r in rows:
        if re.fullmatch(r"تعداد\s*(?:محصول|قوطی|بطری|تیوب|بسته)\s*(?:در\s*(?:پک|مجموعه))?",norm(r["name"])):
            m=re.search(r"\d+",norm(r["value"]).translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩","01234567890123456789")))
            if m and int(m.group())>=2:return True
    return False

assert not excluded("قرص مکمل مدل الف بسته 60 عددی",[])
assert not excluded("دستمال مرطوب 72 عددی",[{"name":"تعداد در بسته بندی","value":"72 عدد"}])
assert excluded("پک دو بطری شامپو",[])
assert excluded("مجموعه شامپو و نرم کننده",[])
assert excluded("شامپو بسته 3 بطری",[])
assert excluded("شامپو",[{"name":"تعداد بطری در پک","value":"2"}])
print("REGRESSION: six pharmacy pack and internal-count tests PASS",flush=True)

MISSING_SPECS="source_specifications_not_available_or_not_recovered"
SOURCE_INTRO="source_product_description"
def usable_description(value,title):
    if not isinstance(value,str):return ""
    value=norm(value)
    if len(value)<12 or len(value.split())<2 or title_key(value)==title_key(title):return ""
    if re.match(r"^(?:خرید و قیمت|خرید اینترنتی|قیمت و خرید)",value):return ""
    if value in ("معرفی محصول","توضیحات محصول","مشخصات محصول"):return ""
    return value

def validate_details(data):
    if data.get("specifications")!=[]:
        strict_validate_details(data)
        return
    if data.get("specifications_status")!=MISSING_SPECS or data.get("specification_row_count")!=0:
        raise ValueError("Empty specification table must be explicitly labeled")
    if data.get("introduction_status")!=SOURCE_INTRO or not usable_description(data.get("introduction"),data.get("name_fa","")):
        raise ValueError("A real product description is required when specifications are empty")

def identity_for(data):
    rows=[r for section in data["specifications"] for r in section["rows"]]
    if not rows:
        # Do not collapse different variants merely because their titles match.
        # A missing-table duplicate needs matching description AND image bytes.
        return (title_key(data["name_fa"]),("no_specifications",key(data["introduction"]),data["main_image_sha256"]))
    return (title_key(data["name_fa"]),tuple(sorted((key(r["name"]),key(r["value"])) for r in rows)))

def identity_encode(identity):
    return json.dumps(identity,ensure_ascii=False,separators=(",",":"))

def write_json(path,data):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    temp.replace(path)


MAX_BATCH=10000

def pending_ids(state):
    attempted=set(state["done"])|set(state["failed"])
    retried=set(state.get("retry_attempted",[]))
    # User-approved recovery: revisit prior missing-table errors first, once.
    failed=[pid for pid in ids if pid in state["failed"] and pid not in retried and state["failed"][pid].get("status")=="FAILED"]
    priority=[pid for pid in failed if re.search(r"specifications?|مشخصات",str(state["failed"][pid].get("error","")),re.I)]
    unseen=[pid for pid in ids if pid not in attempted]
    if priority or unseen:return priority+unseen
    return failed

def snapshot(page):
    return page.evaluate("""() => ({
        title: document.title || '',
        heading: Array.from(document.querySelectorAll('h1')).slice(0,3).map(e => (e.innerText||e.textContent||'').trim()).join(' | '),
        product_section: !!document.querySelector('div[class*="InfoSection__rightSection"]'),
        body: (document.body?.innerText||'').trim().slice(0,1400)
    })""")

def public_product_evidence(page,pid):
    # Inspect public, standard Product structured markup and the rendered DOM.
    # Never query private endpoints, change geography, or bypass access controls.
    raw=page.evaluate("""() => ({
        canonical: document.querySelector('link[rel="canonical"]')?.href || '',
        headings: [...document.querySelectorAll('h1,h2,[role="heading"]')].filter(e=>e.getClientRects().length).map(e=>(e.innerText||'').trim()).filter(Boolean).slice(0,40),
        structured: [...document.querySelectorAll('script[type="application/ld+json"]')].map(e=>e.textContent).filter(s=>s&&s.length<2000000).slice(0,30),
        links: [...document.querySelectorAll('a[href]')].filter(e=>e.getClientRects().length).map(e=>({href:e.href,text:(e.innerText||'').trim()})).slice(0,400),
        images: [...document.images].filter(e=>e.getClientRects().length).map(e=>({src:e.currentSrc||e.src,alt:e.alt,w:e.naturalWidth,h:e.naturalHeight,display:e.getBoundingClientRect().width})).slice(0,120),
        controls: [...document.querySelectorAll('input,button,[role="button"]')].filter(e=>e.getClientRects().length).map(e=>({label:(e.innerText||e.getAttribute('aria-label')||e.placeholder||'').trim().slice(0,100),tag:e.tagName})).filter(e=>e.label).slice(0,80)
    })""")
    def exact_link(value):
        try:
            u=urlsplit(str(value))
            return u.scheme=="https" and u.hostname=="www.digikala.com" and bool(re.search(r"(?:^|/)dkp-"+re.escape(pid)+r"(?:/|$)",u.path))
        except Exception:return False
    def exact_id(v):
        return bool(re.fullmatch(r"(?:dkp[- ]?)?"+re.escape(pid),str(v).strip(),re.I))
    def walk(v):
        if isinstance(v,list):
            for item in v:yield from walk(item)
        elif isinstance(v,dict):
            types=v.get("@type",[])
            if isinstance(types,str):types=[types]
            if "Product" in types:yield v
            for k in ("@graph","mainEntity","itemListElement","item"):
                if k in v:yield from walk(v[k])
    candidates=[]
    for data in raw.pop("structured"):
        try:
            for prod in walk(json.loads(data)):
                if any(exact_id(prod.get(k,"")) for k in ("productID","sku","identifier")) or any(exact_link(prod.get(k,"")) for k in ("url","@id")):
                    candidates.append(prod)
        except (ValueError,TypeError):continue
    raw["exact_links"]=[x for x in raw.pop("links") if exact_link(x["href"])]
    raw["exact_products"]=[{"name":p.get("name"),"sku":p.get("sku"),"productID":p.get("productID"),"url":p.get("url"),"additional_property_count":len(p.get("additionalProperty") or []) if isinstance(p.get("additionalProperty"),list) else int(bool(p.get("additionalProperty")))} for p in candidates]
    shape=snapshot(page)
    raw["document_title"]=shape["title"]
    raw["body_excerpt"]=shape["body"]
    # Never treat the page's general title, unrelated listing, or image as the requested SKU.
    return raw,candidates

def choose_public_product(evidence,candidates):
    matches=[]
    for prod in candidates:
        title=clean_title(str(prod.get("name") or ""))
        if not title:continue
        if not any(title_key(title)==title_key(h) for h in evidence.get("headings",[])):continue
        props=prod.get("additionalProperty") or []
        if isinstance(props,dict):props=[props]
        rows=[]
        for p in props:
            if not isinstance(p,dict):continue
            n=p.get("name");v=p.get("value")
            if isinstance(n,str) and isinstance(v,(str,int,float)) and n.strip() and str(v).strip():
                rows.append({"name":n.strip(),"value":str(v).strip()})
        description=usable_description(prod.get("description"),title)
        if not rows and not description:continue
        sources=prod.get("image") or []
        if not isinstance(sources,list):sources=[sources]
        urls=set()
        for im in sources:
            u=im if isinstance(im,str) else (im.get("url") or im.get("contentUrl") if isinstance(im,dict) else None)
            if isinstance(u,str) and urlsplit(u).scheme=="https":urls.add(u)
        # Compare image host/path only to allow ordinary CDN resizing query parameters.
        assets={(urlsplit(u).hostname,urlsplit(u).path) for u in urls}
        imgs=[im for im in evidence.get("images",[]) if (urlsplit(im["src"]).hostname,urlsplit(im["src"]).path) in assets and urlsplit(im["src"]).hostname=="dkstatics-public.digikala.com" and min(im["w"],im["h"],im["display"])>=150]
        if not imgs:continue
        # Multiple matching images must be explicitly disambiguated by the Product main image order.
        first=sources[0] if sources else None
        first=first if isinstance(first,str) else (first.get("url") or first.get("contentUrl") if isinstance(first,dict) else None)
        main=next((im for im in imgs if isinstance(first,str) and (urlsplit(im["src"]).hostname,urlsplit(im["src"]).path)==(urlsplit(first).hostname,urlsplit(first).path)),None)
        if main is None:continue
        brand=prod.get("brand")
        if isinstance(brand,dict):brand=brand.get("name")
        matches.append({"title":title,"sections":[{"title":"مشخصات اعلام‌شده در داده ساختاریافته محصول","rows":rows}] if rows else [],"description":description,"brands":[brand] if isinstance(brand,str) and brand.strip() else [],"main":main})
    if len(matches)==1:return matches[0]
    return None

assert choose_public_product({"headings":["محصول نمونه"],"images":[{"src":"https://dkstatics-public.digikala.com/a.jpg?size=400","w":400,"h":400,"display":200}]},[{"name":"محصول نمونه","additionalProperty":[{"name":"حجم","value":"30 ml"}],"image":"https://dkstatics-public.digikala.com/a.jpg"}]) is not None
assert choose_public_product({"headings":["هایپرمارکت دیجی کالا"],"images":[]},[{"name":"محصول نمونه","additionalProperty":[{"name":"حجم","value":"30 ml"}],"image":"https://dkstatics-public.digikala.com/a.jpg"}]) is None
print("REGRESSION: public alternative product identity and generic-home rejection PASS",flush=True)

def classify_shape(d):
    title=norm(d.get("title"))
    heading=norm(d.get("heading"))
    body=norm(d.get("body"))
    short=" ".join((title,heading,body[:500]))
    blocked=re.search(r"access denied|verify (?:that )?you are (?:a )?human|just a moment|request blocked|too many requests|security verification|checking your browser|دسترسی شما (?:مسدود|محدود)|درخواست‌های بیش از حد|ربات نیستید|تأیید امنیتی",short,re.I)
    if blocked and (not d.get("product_section") or not heading):
        return "BLOCKED",blocked.group()
    missing=re.search(r"کالای مورد نظر (?:شما )?(?:یافت|پیدا) نشد|محصول مورد نظر (?:شما )?(?:یافت|پیدا) نشد|صفحه (?:مورد نظر|درخواستی) (?:شما )?(?:یافت|پیدا) نشد|این کالا (?:حذف شده|دیگر وجود ندارد)|(?:^|\s)404(?:\s|$)|page not found|product not found",short,re.I)
    if missing and not d.get("product_section"):
        return "EXCLUDED_SOURCE_NOT_FOUND",missing.group()
    if heading and d.get("product_section"):
        return "PRODUCT",heading[:220]
    return "UNKNOWN","No confirmed product or explicit missing-page marker"

def load_robots():
    with urllib.request.urlopen("https://www.digikala.com/robots.txt",timeout=15) as f:
        robots=f.read(1024*1024).decode()
        assert f.status==200 and urlsplit(f.geturl()).hostname=="www.digikala.com","robots.txt unavailable or unexpected host"
    rp=urllib.robotparser.RobotFileParser();rp.parse(robots.splitlines())
    delay=max(3,rp.crawl_delay("*") or 0)
    rate=rp.request_rate("*")
    if rate and rate.requests:delay=max(delay,rate.seconds/rate.requests)
    return rp,delay

# Public storefront and product detail drawer adapter.
class ProductAccessDeferred(Exception):
    """An individual product needs a login or unavailable storefront; do not retry that route."""


def exact_product_url(url,pid):
    u=urlsplit(url)
    return u.scheme=="https" and u.hostname in ("www.digikala.com","digikala.com") and not u.username and not u.password and u.port in (None,443) and bool(re.search(r"(?:^|/)dkp-"+re.escape(pid)+r"(?:/|$)",u.path))

def permitted_url(url,rp):
    u=urlsplit(url)
    return u.scheme=="https" and u.hostname in ("www.digikala.com","digikala.com") and not u.username and not u.password and u.port in (None,443) and not re.search(r"/(?:login|register|account|checkout|cart|payment)(?:/|$)",u.path,re.I) and rp.can_fetch("*",url)

def install_navigation_guard(page,rp):
    # The ordinary rendered page may load its own resources. Only permitted
    # public top-level GET navigation is followed. SSO and account URLs are
    # not contacted by the extraction engine. Never change identity/location.
    trace={"events":[],"holds":[],"global_block":[]}
    def public_shape(url):
        u=urlsplit(url)
        return {"host":u.hostname,"path":u.path[:250],"query_keys":[k for k,v in parse_qsl(u.query,keep_blank_values=True)]}
    def guard(route):
        req=route.request
        if req.is_navigation_request() and req.frame==page.main_frame:
            u=urlsplit(req.url)
            shape=public_shape(req.url)
            if (u.scheme=="https" and u.hostname=="api.digikala.com" and u.path.rstrip("/") == "/v1/user/sso-redirect") or (u.hostname in ("www.digikala.com","digikala.com") and re.search(r"/(?:login|register|account|checkout|payment|cart)(?:/|$)",u.path,re.I)):
                trace["holds"].append({**shape,"reason":"public_product_requires_authentication_or_session_transfer"})
                route.abort()
                return
            if req.method!="GET" or not permitted_url(req.url,rp):
                trace["global_block"].append({**shape,"reason":"unapproved_or_robots_restricted_navigation"})
                route.abort()
                return
        route.continue_()
    def response(r):
        req=r.request
        if req.is_navigation_request() and req.frame==page.main_frame:
            shape=public_shape(r.url)
            trace["events"].append({**shape,"status":r.status})
            if r.status in (401,403,429,503):trace["global_block"].append({**shape,"reason":"explicit_http_access_restriction","status":r.status})
    page.route("**/*",guard)
    page.on("response",response)
    return trace

def check_nav_trace(trace,row):
    if trace is None:return
    row["navigation_trace"]={k:v[-12:] for k,v in trace.items()}
    if trace["global_block"]:raise PermissionError("Explicit source restriction or unapproved navigation")
    if trace["holds"]:raise ProductAccessDeferred("Public page redirects to a session/login path; no authentication attempted")

def checked_status(response,rp):
    if response is None:raise ValueError("Navigation returned no response")
    if response.status in (401,403,429,503):raise PermissionError(f"Source access restricted or unavailable: HTTP {response.status}")
    if not permitted_url(response.url,rp):raise PermissionError("Unapproved navigation destination")
    return response.status

DRAWER_DOM=r"""() => {
  const vis=e=>!!e&&!!e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'&&getComputedStyle(e).display!=='none';
  const txt=e=>(e?.innerText||'').trim().replace(/\s+/g,' ');
  const clean=s=>(s||'').replace(/\u200c/g,' ').trim();
  const marks=[...document.querySelectorAll('button,[role="button"],h1,h2,h3,div,span')].filter(e=>vis(e)&&clean(txt(e)||e.getAttribute('aria-label'))==='جزئیات محصول'&&![...e.children].some(c=>vis(c)&&clean(txt(c))==='جزئیات محصول'));
  const roots=[];
  for(const mark of marks){
    let e=mark;
    for(let i=0;e&&i<16;i++,e=e.parentElement){
      if(e===document.body||e===document.documentElement)break;
      const t=e.innerText||'';
      if(t.length>18000)break;
      if(!clean(t).includes('بازگشت به دیجی کالا'))continue;
      const images=[...e.querySelectorAll('img')].filter(vis).map(m=>({src:m.currentSrc||m.src,alt:m.alt||'',aria:m.parentElement?.getAttribute('aria-label')||'',w:m.naturalWidth,h:m.naturalHeight,display:m.getBoundingClientRect().width}));
      if(!images.some(m=>m.w>=150&&m.h>=150&&m.display>=80))continue;
      const lines=t.split(/\n+/).map(x=>x.trim()).filter(Boolean);
      if(lines.some(x=>['جستجوهای محبوب','قفسه های سوپرمارکتی','سوپرمارکت فعلاً در این آدرس فعال نیست'].includes(clean(x))))continue;
      const titles=[...e.querySelectorAll('h1,h2,h3,[role="heading"],[class*="title"],[class*="Title"],[class*="productName"],[class*="ProductName"]')].filter(vis).map(txt).filter(x=>x&&x.length<=260);
      const rows=[];
      for(const tr of e.querySelectorAll('tr')){
        const cells=[...tr.querySelectorAll('th,td')].filter(vis).map(txt).filter(Boolean);
        if(cells.length===2)rows.push({name:cells[0],value:cells[1]});
      }
      for(const dt of e.querySelectorAll('dt')){
        const dd=dt.nextElementSibling;
        if(vis(dt)&&dd?.tagName==='DD'&&vis(dd)&&txt(dt)&&txt(dd))rows.push({name:txt(dt),value:txt(dd)});
      }
      for(const el of e.querySelectorAll('[class*="SpecificationAttribute__valuesBox"],[class*="specificationRow"],[class*="SpecificationRow"]')){
        const cells=[...el.children].filter(vis).map(txt).filter(Boolean);
        if(cells.length>=2)rows.push({name:cells[0],value:cells.slice(1).join('\n')});
      }
      const descriptions=[...e.querySelectorAll('[itemprop="description"],[class*="ProductIntroduction__content"],[class*="ProductDescription__content"],[class*="productDescription"],[class*="ProductDescription"]')].filter(vis).map(txt).filter(Boolean);
      roots.push({lines,titles:[...new Set(titles)],images,rows,descriptions,classes:typeof e.className==='string'?e.className.slice(0,200):''});
      break;
    }
  }
  return roots;
}"""

def choose_drawer(panels):
    matches={}
    forbidden={"جزئیات محصول","بازگشت به دیجی کالا","ناموجود","افزودن به سبد","افزودن به سبد خرید","مشخصات","توضیحات","معرفی","هایپرمارکت دیجی کالا"}
    amount=r"\d+(?:[.,٫]\d+)?\s*(?:میلی\s*لیتر|لیتر|میلی\s*گرم|گرم|کیلو\s*گرم|عدد|تایی|متر|سانتی\s*متر|ml|mg|kg|g|l)"
    ascii_number=lambda x:x.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩","01234567890123456789"))
    for panel in panels:
        lines=[norm(x) for x in panel.get("lines",[]) if norm(x)]
        imgs=[]
        for im in panel.get("images",[]):
            u=urlsplit(im.get("src",""))
            if u.scheme=="https" and u.hostname=="dkstatics-public.digikala.com" and min(im.get("w",0),im.get("h",0))>=150 and im.get("display",0)>=80:
                imgs.append(im)
        distinct={(urlsplit(im["src"]).hostname,urlsplit(im["src"]).path) for im in imgs}
        if not distinct:continue
        by_title={}
        for im in imgs:
            for v in (im.get("alt",""),im.get("aria","")):
                name=clean_title(v)
                if len(name)>=8 and name not in forbidden and any(title_key(name)==title_key(line) for line in lines):
                    by_title.setdefault(title_key(name),{"title":name,"images":[]})["images"].append(im)
        if len(by_title)==1:
            choice=next(iter(by_title.values()))
            title=choice["title"];selected=choice["images"]
        elif not by_title and len(distinct)==1:
            candidates={title_key(t):clean_title(t) for t in panel.get("titles",[]) if len(clean_title(t))>=14 and clean_title(t) not in forbidden and any(title_key(t)==title_key(line) for line in lines)}
            # A unique isolated product panel can use its single semantic title.
            # If the site uses a plain span, accept only a unique full name with
            # explicit size that matches the separate visible amount line.
            if len(candidates)!=1:
                sizes={key(line) for line in lines if re.fullmatch(amount,ascii_number(line),re.I)}
                candidates={title_key(t):clean_title(t) for t in lines if len(t)>=20 and len(t)<=260 and t not in forbidden and any(key(m) in sizes for m in re.findall(amount,ascii_number(t),re.I))}
            if len(candidates)!=1:continue
            title=next(iter(candidates.values()));selected=imgs
        else:continue
        if len({(urlsplit(i["src"]).hostname,urlsplit(i["src"]).path) for i in selected})!=1:continue
        main=max(selected,key=lambda im:(im["w"]*im["h"],im["display"]))
        rows=[]
        def add(name,value):
            n,v=norm(name),norm(value)
            if n and v and n not in forbidden and n!=v and not any(key(r["name"])==key(n) and key(r["value"])==key(v) for r in rows):rows.append({"name":n,"value":v})
        for row in panel.get("rows",[]):add(row["name"],row["value"])
        for line in lines:
            if re.fullmatch(amount,ascii_number(line),re.I):add("مقدار درج‌شده در صفحه محصول",line)
        for measure in re.findall(amount,ascii_number(title),re.I):
            if not any(key(measure)==key(r["value"]) for r in rows):add("مقدار درج‌شده در عنوان کالا",measure)
        descs=[usable_description(x,title) for x in panel.get("descriptions",[])]
        description=max(descs,key=len,default="")
        if not panel.get("rows"):
            if not description:continue
            rows=[]
        numeric=[line for line in lines if re.fullmatch(r"[\d۰-۹٠-٩]{1,3}(?:[,٬][\d۰-۹٠-٩]{3})+",line)]
        price=numeric[0] if len(set(numeric))==1 else None
        availability="unavailable" if "ناموجود" in lines else ("listed_for_purchase" if any(line in ("افزودن به سبد","افزودن به سبد خرید") for line in lines) else "not_verified")
        result={"title":title,"sections":[{"title":"اطلاعات موجود در جزئیات محصول","rows":rows}] if rows else [],"description":description,"brands":[],"main":main,"source_layout":"public_product_drawer","spec_status":"source_visible_fields_limited_to_available_details","source_price_display":price,"availability":availability}
        matches[(title_key(title),urlsplit(main["src"]).path)]=result
    return next(iter(matches.values())) if len(matches)==1 else None

def region_unavailable(shape):
    return bool(re.search(r"سوپرمارکت\s+فعلا[ً]?\s+در این آدرس فعال نیست|نسخه جدید سوپرمارکت هنوز در این محدوده فعال نشده است",norm(shape["body"])))

def inspect_drawer(page,pid,rp,row):
    if not exact_product_url(page.url,pid):return None
    shape=snapshot(page)
    if region_unavailable(shape):
        row["page_diagnostic"]["storefront_unavailable_at_current_location"]=True
        return None
    # Wait for the rendered product image and details without changing location.
    deadline=time.monotonic()+10
    panels=[]
    while time.monotonic()<deadline:
        panels=page.evaluate(DRAWER_DOM)
        alt=choose_drawer(panels)
        if alt:
            row["page_diagnostic"]["drawer_panel_count"]=len(panels)
            return alt
        page.wait_for_timeout(1000)
    controls=page.get_by_role("button",name="جزئیات محصول",exact=True)
    if controls.count()==1 and controls.first.is_visible() and controls.first.is_enabled():
        controls.first.click(timeout=5000)
        page.wait_for_timeout(1800)
        if not permitted_url(page.url,rp):raise PermissionError("Unexpected destination after details click")
        if not exact_product_url(page.url,pid):return None
        shape=snapshot(page)
        if classify_shape(shape)[0]=="BLOCKED":raise PermissionError("Source challenge after details click")
        if region_unavailable(shape):return None
        panels=page.evaluate(DRAWER_DOM)
        alt=choose_drawer(panels)
        if alt:return alt
    row["page_diagnostic"]["drawer_panel_count"]=len(panels)
    row["page_diagnostic"]["drawer_samples"]=[{"lines":p.get("lines",[])[:22],"titles":p.get("titles",[])[:12],"images":[{k:i.get(k) for k in ("alt","aria","w","h","display")} for i in p.get("images",[])[:8]],"rows":p.get("rows",[])[:12],"classes":p.get("classes")} for p in panels[:3]]
    return None

sample_title="اسپری نرم کننده مو کودک مدل 001 فیروز حجم 300 میلی لیتر"
sample_img={"src":"https://dkstatics-public.digikala.com/sample.jpg","alt":sample_title,"aria":"","w":400,"h":400,"display":200}
sample_panel={"lines":["جزئیات محصول","بازگشت به دیجی‌کالا","شامپو و مراقبت مو",sample_title,"300 میلی‌لیتر","230,100","افزودن به سبد"],"titles":[sample_title],"images":[sample_img],"rows":[{"name":"نوع کالا","value":"نرم کننده"}]}
assert choose_drawer([{**sample_panel,"rows":[]}]) is None
assert choose_drawer([sample_panel])["title"]==sample_title
assert choose_drawer([sample_panel])["source_price_display"]=="230,100"
assert choose_drawer([{**sample_panel,"images":[]}]) is None
assert choose_drawer([{**sample_panel,"titles":[],"lines":["جزئیات محصول","بازگشت به دیجی‌کالا","230,100"]}]) is None
assert choose_drawer([sample_panel,{**sample_panel,"images":[{**sample_img,"src":"https://dkstatics-public.digikala.com/other.jpg"}]}]) is None
assert exact_product_url("https://www.digikala.com/product/dkp-98989/", "98989")
assert not exact_product_url("https://www.digikala.com/product/dkp-989890/", "98989")
assert not exact_product_url("https://digikala.com.evil.example/product/dkp-98989/", "98989")
print("REGRESSION: drawer exact product, source facts, wrong ID and ambiguity checks PASS",flush=True)

def navigate_product(page,pid,rp,row,trace=None):
    src="https://www.digikala.com/product/dkp-"+pid+"/"
    if not permitted_url(src,rp):raise PermissionError("Published product restriction")
    if trace is not None:
        for events in trace.values():events.clear()
    try:
        response=page.goto(src,wait_until="load",timeout=30000)
    except Exception:
        check_nav_trace(trace,row)
        raise
    check_nav_trace(trace,row)
    status=checked_status(response,rp)
    row["http_status"]=status
    if not permitted_url(page.url,rp):raise PermissionError("Unexpected or restricted product page")
    if status in (404,410) and exact_product_url(page.url,pid):
        row.update(status="EXCLUDED_SOURCE_NOT_FOUND",evidence=f"HTTP {status}");return None
    if status!=200:raise ValueError(f"Invalid HTTP response: {status}")
    def await_layout():
        try:page.wait_for_function("""() => (!!document.querySelector('h1') && !!document.querySelector('div[class*="InfoSection__rightSection"]')) || [...document.querySelectorAll('button,[role="button"]')].some(e=>e.getClientRects().length&&(e.innerText||'').trim()==='جزئیات محصول')""",timeout=25000)
        except Exception:pass
        page.wait_for_timeout(1000)
    for attempt in range(2):
        await_layout()
        check_nav_trace(trace,row)
        if not permitted_url(page.url,rp):raise PermissionError("Unexpected rendered destination")
        shape=snapshot(page)
        kind,evidence=classify_shape(shape)
        exact=exact_product_url(page.url,pid)
        row["page_diagnostic"]={"classification":kind,"evidence":evidence,"document_title":shape["title"][:200],"heading":shape["heading"][:220],"product_section":shape["product_section"],"exact_current_url":exact}
        if kind=="BLOCKED":raise PermissionError("Source challenge: "+evidence)
        if kind=="EXCLUDED_SOURCE_NOT_FOUND" and exact:
            row.update(status=kind,evidence=evidence);return None
        if kind=="PRODUCT" and exact:
            raw_title=page.locator("h1").first.inner_text(timeout=8000).strip()
            if not clean_title(raw_title):raise ValueError("Empty normalized product title")
            return raw_title
        doc,candidates=public_product_evidence(page,pid)
        alt=choose_public_product(doc,candidates)
        if alt:
            row["_alternate_product"]=alt
            row["page_diagnostic"]["classification"]="PRODUCT_PUBLIC_ALTERNATE"
            return alt["title"]
        if region_unavailable(shape):
            row["page_diagnostic"]["storefront_unavailable_at_current_location"]=True
            raise ProductAccessDeferred("Public storefront unavailable at the current location")
        alt=inspect_drawer(page,pid,rp,row)
        check_nav_trace(trace,row)
        if alt:
            row["_alternate_product"]=alt
            row["page_diagnostic"]["classification"]="PRODUCT_PUBLIC_DRAWER"
            return alt["title"]
        row["page_diagnostic"].update(exact_product_metadata=len(candidates),exact_product_links=len(doc["exact_links"]),public_layout={k:doc[k] for k in ("canonical","headings","exact_links","exact_products","controls","body_excerpt")})
        # Follow only an actually rendered, unique exact-DKP public link,
        # not an invented route, unrelated listing, or regional restriction.
        if attempt or region_unavailable(shape):break
        hrefs=page.evaluate("""() => [...document.querySelectorAll('a[href]')].filter(e=>e.getClientRects().length).map(e=>e.href).slice(0,1200)""")
        links=list(dict.fromkeys(u for u in hrefs if exact_product_url(u,pid) and permitted_url(u,rp) and u!=page.url))
        if len(links)!=1:break
        time.sleep(3)
        try:next_response=page.goto(links[0],wait_until="load",timeout=30000)
        except Exception:
            check_nav_trace(trace,row)
            raise
        check_nav_trace(trace,row)
        status=checked_status(next_response,rp)
        if status in (404,410) and exact_product_url(page.url,pid):
            row.update(status="EXCLUDED_SOURCE_NOT_FOUND",evidence=f"HTTP {status}");return None
        if status!=200:raise ValueError(f"Invalid exact-link HTTP response: {status}")
    check_nav_trace(trace,row)
    raise ValueError("No exact product details in the permitted public page")

def source_description(page,pid,title):
    # Only exact Product metadata or the visible product introduction section,
    # not recommendations, comments, store text, or SEO boilerplate.
    if not exact_product_url(page.url,pid):return ""
    candidates=page.evaluate(r"""() => {
      const vis=e=>!!e&&!!e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'&&getComputedStyle(e).display!=='none';
      const txt=e=>(e?.innerText||'').trim();
      const norm=s=>s.replace(/\u200c/g,' ').replace(/\s+/g,' ').trim();
      const heads=new Set(['معرفی','معرفی محصول','توضیحات محصول','نقد و بررسی']);
      const stop=new Set(['مشخصات','مشخصات محصول','دیدگاه ها','نظرات کاربران','پرسش و پاسخ','محصولات مشابه','کالاهای مشابه','نظرات','دیدگاه‌ها']);
      const out=[];
      const selectors='[itemprop="description"],[class*="ProductIntroduction__content"],[class*="ProductIntroduction__description"],[class*="ProductIntroduction__text"],[class*="ProductDescription__content"],[class*="ProductDescription__description"]';
      for(const e of document.querySelectorAll(selectors)){
        if(vis(e)&&!e.closest('[class*="Comment"],[class*="Recommendation"],[class*="SimilarProduct"]')){
          const t=txt(e);
          if(t&&!t.split('\n').some(x=>stop.has(norm(x))))out.push(t);
        }
      }
      for(const h of document.querySelectorAll('h2,h3,h4,[role="heading"],[class*="Introduction__title"],[class*="Introduction__heading"]')){
        if(!vis(h)||!heads.has(norm(txt(h))))continue;
        let e=h.parentElement;
        for(let n=0;e&&n<4&&e!==document.body;n++,e=e.parentElement){
          const t=txt(e);if(t.length>14000)break;
          if([...e.querySelectorAll('h2,h3,h4,[role="heading"]')].some(k=>k!==h&&vis(k)&&stop.has(norm(txt(k)))))break;
          const p=[...e.querySelectorAll('p')].filter(vis).map(txt).filter(Boolean);
          if(p.length){out.push(p.join('\n'));break;}
        }
      }
      return [...new Set(out)].slice(0,30);
    }""")
    vals=[usable_description(x,title) for x in candidates]
    if any(vals):return max(vals,key=len)
    _,products=public_product_evidence(page,pid)
    vals=[usable_description(p.get("description"),title) for p in products if title_key(str(p.get("name") or ""))==title_key(title)]
    return max(vals,key=len,default="")

def reveal_description(page,pid,title,rp,row,trace):
    desc=source_description(page,pid,title)
    if desc:return desc
    for role in ("tab","button"):
        for label in ("معرفی","معرفی محصول","توضیحات محصول"):
            ctl=page.get_by_role(role,name=label,exact=True)
            if ctl.count()==1 and ctl.first.is_visible() and ctl.first.is_enabled():
                ctl.first.click(timeout=5000)
                page.wait_for_timeout(800)
                check_nav_trace(trace,row)
                if not permitted_url(page.url,rp):raise PermissionError("Unexpected product description destination")
                if not exact_product_url(page.url,pid):raise ValueError("Product identity changed when opening description")
                if classify_shape(snapshot(page))[0]=="BLOCKED":raise PermissionError("Source challenge after description click")
                desc=source_description(page,pid,title)
                if desc:return desc
    return ""

def reveal_specs(page):
    selector='[class*="SpecificationBox__main"] [class*="SpecificationAttribute__valuesBox"]'
    if page.locator(selector).count():return
    # Only use a visible, exact specifications tab/button in the same page.
    for role in ("tab","button"):
        btn=page.get_by_role(role,name="مشخصات",exact=True).first
        if btn.count() and btn.is_visible():
            btn.click(timeout=5000)
            break
    try:page.locator(selector).first.wait_for(state="attached",timeout=12000)
    except Exception:pass

assert classify_shape({"title":"Access denied","heading":"","body":"Verify you are human","product_section":False})[0]=="BLOCKED"
assert classify_shape({"title":"404","heading":"","body":"صفحه مورد نظر یافت نشد","product_section":False})[0]=="EXCLUDED_SOURCE_NOT_FOUND"
assert classify_shape({"title":"Product","heading":"کرم صورت","body":"این کالا ناموجود است","product_section":True})[0]=="PRODUCT"
assert classify_shape({"title":"Digikala","heading":"","body":"","product_section":False})[0]=="UNKNOWN"
assert classify_shape({"title":"Product","heading":"کرم مدل 404","body":"","product_section":True})[0]=="PRODUCT"
print("REGRESSION: five source classification tests PASS",flush=True)

def validate_state(state):
    assert state.get("engine_id")==ENGINE_ID,"Checkpoint belongs to another engine"
    assert state["input_sha256"]==input_sha,"Input changed"
    done=state["done"]
    failed=state["failed"]
    assert isinstance(done,dict) and isinstance(failed,dict)
    assert not set(done)&set(failed)
    assert (set(done)|set(failed))<=set(ids)
    assert all(v in TERMINAL for v in done.values())
    assert all(v["status"] in ("FAILED","BLOCKED","DEFERRED_PUBLIC_ACCESS","DEFERRED_MISSING_DESCRIPTION") for v in failed.values())
    assert set(state.get("missing_spec_ids",[]))<={pid for pid,v in done.items() if v=="PASS"}
    assert len(state["seen"])==sum(v=="PASS" for v in done.values())
    assert set(state["seen"].values())=={pid for pid,v in done.items() if v=="PASS"}
    assert len(state["carry_ids"])==len(set(state["carry_ids"]))
    assert set(state["carry_ids"])<={pid for pid,v in done.items() if v=="PASS"}
    assert len(state["carry_ids"])<500
    assert state["delivered"]+len(state["carry_ids"])==len(state["seen"])
    assert state["delivered"]>=0
    assert len(state.get("retry_attempted",[]))==len(set(state.get("retry_attempted",[])))
    assert set(state.get("retry_attempted",[]))<=set(ids)
    assert not state["blocked"],"Previous access restriction; stop without retrying"

def output_more(value):
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8") as f:
        f.write("more="+("true" if value else "false")+"\n")

def initial_state():
    return {"engine_id":ENGINE_ID,"input_sha256":input_sha,"done":{},"failed":{},"seen":{},"blocked":False,"delivered":0,"carry_ids":[],"last_batch":0}

def verified_archive(path, expected_ids):
    expected_ids=list(expected_ids)
    with ZipFile(path) as z:
        expected={f"DKP-{pid}/{name}" for pid in expected_ids for name in ("main.jpg","product.json")}
        assert len(z.namelist())==len(expected) and set(z.namelist())==expected
        assert z.testzip() is None
        for pid in expected_ids:
            d=json.loads(z.read(f"DKP-{pid}/product.json"))
            assert d.get("engine_id")==ENGINE_ID and str(d["dkp"])==pid and d["rank"]==rank_by_id[pid]
            validate_details(d)
            raw=z.read(f"DKP-{pid}/main.jpg")
            validate_jpeg(raw)
            assert hashlib.sha256(raw).hexdigest()==d["main_image_sha256"]
            assert d["main_image_filename"]=="main.jpg"
            assert d["gallery_image_count"]==0 and d["main_image_count"]==1
            assert strip_urls(d)==d

def package_delivery(state,records,raw_path,previous,out,final=False):
    carry=state["carry_ids"]
    fresh=[r["dkp"] for r in records]
    assert not set(carry)&set(fresh)
    queue=carry+fresh
    readers={}
    opened=[]
    try:
        for archive,pids in ((previous/"carry.zip",carry),(raw_path,fresh)):
            if not pids:continue
            verified_archive(archive,pids)
            z=ZipFile(archive)
            opened.append(z)
            readers.update({pid:z for pid in pids})
        dest=out/"delivery"
        dest.mkdir(exist_ok=True)
        delivered=state["delivered"]
        packages=[]
        def pack(path,pids):
            with ZipFile(path,"w",compression=ZIP_DEFLATED,allowZip64=True) as z:
                for pid in pids:
                    for name in ("main.jpg","product.json"):
                        member=f"DKP-{pid}/{name}"
                        z.writestr(member,readers[pid].read(member))
            verified_archive(path,pids)
        while len(queue)>=500 or (final and queue):
            part=queue[:500]
            queue=queue[len(part):]
            name=f"Raayti-{ENGINE_ID}-products-{delivered+1:05d}-{delivered+len(part):05d}.zip"
            pack(dest/name,part)
            delivered+=len(part)
            packages.append({"filename":name,"products":len(part)})
        if queue:pack(out/"carry.zip",queue)
        state["delivered"]=delivered
        state["carry_ids"]=queue
        return packages
    finally:
        for z in opened:z.close()

class Progress:
    # Only the isolated branch in the user's private repository is written.
    # GitHub's job token is never sent to the product source.
    def __init__(self):
        self.token=os.environ.get("RAITI_PROGRESS_TOKEN")
        self.branch=ENGINE_BRANCH
        assert os.environ.get("GITHUB_REPOSITORY")=="calibra-dev/keshavarz20-ops"
        assert os.environ.get("GITHUB_REF_NAME")==self.branch
        assert self.token
        run=os.environ["GITHUB_RUN_ID"]
        assert re.fullmatch(r"\d+",run)
        self.path=str(ENGINE_ROOT/"progress"/(run+".json"))
        self.url="https://api.github.com/repos/calibra-dev/keshavarz20-ops/contents/"+self.path
        self.sha=None
        self.last=0
        self.headers={"Authorization":"Bearer "+self.token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"}
        try:
            with urllib.request.urlopen(urllib.request.Request(self.url+"?ref="+self.branch,headers=self.headers),timeout=15) as f:
                self.sha=json.load(f)["sha"]
        except urllib.error.HTTPError as e:
            if e.code!=404:raise
    def publish(self,payload,force=False):
        if not force and time.monotonic()-self.last<60:return
        payload.update(engine_id=ENGINE_ID,input_sha256=input_sha,total=len(ids),last_update_utc=datetime.now(timezone.utc).isoformat(),run_id=os.environ["GITHUB_RUN_ID"])
        encoded=json.dumps(payload,ensure_ascii=False,indent=2).encode()
        body={"message":"Raayti "+ENGINE_ID+" export progress batch "+str(payload.get("batch",0)),"content":base64.b64encode(encoded).decode(),"branch":self.branch}
        if self.sha:body["sha"]=self.sha
        request=urllib.request.Request(self.url,data=json.dumps(body).encode(),method="PUT",headers={**self.headers,"Content-Type":"application/json"})
        with urllib.request.urlopen(request,timeout=20) as f:
            self.sha=json.load(f)["content"]["sha"]
        self.last=time.monotonic()
        print("LIVE_PROGRESS "+json.dumps(payload,ensure_ascii=False),flush=True)

def summarize(state,batch,phase,rows=(),durable=None):
    statuses=dict(state["done"])
    statuses.update({pid:v["status"] for pid,v in state["failed"].items()})
    statuses.update({r["dkp"]:r["status"] for r in rows})
    counts=Counter(statuses.values())
    resolved=sum(counts[x] for x in TERMINAL)
    attempts=len(statuses)
    last=rows[-1] if rows else {}
    return {"batch":batch,"phase":phase,"checked_unique":attempts,"resolved":resolved,"successful":counts["PASS"],"excluded_multipack":counts["EXCLUDED_COLLECTION_OR_MULTIPACK"],"excluded_duplicate":counts["EXCLUDED_DUPLICATE"],"source_not_found":counts["EXCLUDED_SOURCE_NOT_FOUND"],"errors":counts["FAILED"]+counts["BLOCKED"],"deferred_public_access":counts["DEFERRED_PUBLIC_ACCESS"],"deferred_missing_description":counts["DEFERRED_MISSING_DESCRIPTION"],"successful_without_specifications":len(set(state.get("missing_spec_ids",[]))|{r["dkp"] for r in rows if r["status"]=="PASS" and r.get("specifications_status")==MISSING_SPECS}),"remaining_unchecked":len(ids)-attempts,"unresolved":len(ids)-resolved,"durable_successful":len(state["seen"]) if durable is None else durable,"delivery_products":state["delivered"],"current_dkp":last.get("dkp"),"current_title":last.get("title"),"current_brand":last.get("brand"),"current_status":last.get("status"),"retry_attempted":len(state.get("retry_attempted",[]))}

def run_bounded_canary():
    # A single ordinary public product navigation, never a load test.
    # No output delivery or mutation of the ongoing extraction checkpoint.
    assert os.environ.get("GITHUB_REPOSITORY")=="calibra-dev/keshavarz20-ops"
    pid=ids[0]
    row={"engine_id":ENGINE_ID,"dkp":pid,"status":"UNVERIFIED","explicit_navigations":0}
    out=Path("canary-"+ENGINE_ID+".json")
    try:
        rp,delay=load_robots()
        src="https://www.digikala.com/product/dkp-"+pid+"/"
        if not permitted_url(src,rp):raise PermissionError("Published product restriction")
        # Conservative spacing for this bounded diagnostic, not a bulk worker.
        time.sleep(max(15,delay))
        with sync_playwright() as p:
            browser=p.chromium.launch()
            ctx=browser.new_context(locale="fa-IR",viewport={"width":1280,"height":900})
            page=ctx.new_page()
            nav=install_navigation_guard(page,rp)
            try:
                row["explicit_navigations"]=1
                resp=page.goto(src,wait_until="domcontentloaded",timeout=30000)
                check_nav_trace(nav,row)
                row["http_status"]=checked_status(resp,rp)
                try:
                    page.wait_for_function("""() => !!document.querySelector('h1') && !!document.querySelector('div[class*="InfoSection__rightSection"]')""",timeout=12000)
                except Exception:pass
                check_nav_trace(nav,row)
                shape=snapshot(page)
                kind,evidence=classify_shape(shape)
                row.update(classification=kind,evidence=evidence,exact_product_url=exact_product_url(page.url,pid))
                if kind=="BLOCKED":raise PermissionError("Explicit source challenge")
                if not permitted_url(page.url,rp):raise PermissionError("Unexpected or restricted product page")
                if row["http_status"]==200 and kind=="PRODUCT" and row["exact_product_url"]:
                    row["title"]=clean_title(shape["heading"])
                    row["status"]="PUBLIC_PRODUCT_OK"
                else:
                    row["status"]="UNCONFIRMED_PRODUCT"
            except Exception:
                check_nav_trace(nav,row)
                raise
            finally:
                browser.close()
    except PermissionError as e:
        row.update(status="BLOCKED",error=str(e)[:250])
    except ProductAccessDeferred as e:
        row.update(status="DEFERRED_PUBLIC_ACCESS",error=str(e)[:250])
    except Exception as e:
        row.update(status="FAILED",error=str(e)[:250])
    finally:
        out.write_text(json.dumps(row,ensure_ascii=False,indent=2),encoding="utf-8")
        print("BOUNDED_CANARY "+json.dumps(row,ensure_ascii=False),flush=True)
    return 0 if row["status"]=="PUBLIC_PRODUCT_OK" else 1

if sys.argv[1:]==["canary"]:
    sys.exit(run_bounded_canary())

def read_launch():
    launch=json.loads((ENGINE_ROOT/"launch.json").read_text(encoding="utf-8"))
    assert launch.get("engine_id")==ENGINE_ID,"Launch belongs to another engine"
    assert launch.get("input_sha256")==input_sha,"Input hash does not match launch"
    assert launch.get("mode") in ("start","resume"),"Invalid launch mode"
    if launch["mode"]=="resume":
        assert re.fullmatch(r"[0-9]+",str(launch.get("run_id",""))),"Invalid previous run"
        assert re.fullmatch(ENGINE_ID+r"-checkpoint-[0-9]+",str(launch.get("artifact",""))),"Invalid checkpoint namespace"
    return launch

if sys.argv[1:]==["prepare"]:
    launch=read_launch()
    assert os.environ.get("GITHUB_REF_NAME")==ENGINE_BRANCH,"Wrong branch"
    assert os.environ.get("GITHUB_REPOSITORY")=="calibra-dev/keshavarz20-ops","Wrong repository"
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8") as output:
        output.write("mode="+launch["mode"]+"\n")
        output.write("run_id="+str(launch.get("run_id",""))+"\n")
        output.write("artifact="+str(launch.get("artifact",""))+"\n")
    print("INPUT_OK",ENGINE_ID,len(ids),input_sha,launch["mode"],flush=True)
    sys.exit(0)

if len(sys.argv)==3 and sys.argv[1]=="uploaded":
    state=json.loads(Path("batch-output/checkpoint.json").read_text(encoding="utf-8"))
    batch_number=state["last_batch"]
    assert state.get("engine_id")==ENGINE_ID
    report=json.loads(Path("batch-output/individual-report.json").read_text(encoding="utf-8"))
    payload=summarize(state,batch_number,"blocked" if state["blocked"] else ("finished" if report["all_resolved"] else ("stopped" if report.get("stop_reason") or not pending_ids(state) else "batch_uploaded")))
    payload["packages"]=report.get("delivery_packages",[])
    payload["stop_reason"]=report.get("stop_reason")
    Progress().publish(payload,force=True)
    sys.exit(0)

if len(sys.argv)==2 and sys.argv[1]=="selftest":
    validate_state(initial_state())
    assert [len(ids[i:i+500]) for i in range(0,len(ids),500)]==[500,1]
    for bad_input in ("","123\n123","not-an-id","123\n\n456"):
        try:validate_input(bad_input)
        except ValueError:pass
        else:raise AssertionError("Invalid input accepted")
    for bad_state in ({**initial_state(),"engine_id":"other-engine"},{**initial_state(),"input_sha256":"invalid"}):
        try:validate_state(bad_state)
        except AssertionError:pass
        else:raise AssertionError("Cross-engine or changed-input checkpoint accepted")
    print("SELFTEST input validation and cross-engine checkpoint isolation PASS",flush=True)
    fixture=initial_state();fixture["failed"]={ids[0]:{"status":"FAILED"}};fixture["done"]={ids[1]:"EXCLUDED_SOURCE_NOT_FOUND"}
    assert pending_ids(fixture)[0]==ids[2] and ids[0] not in pending_ids(fixture)
    fixture["done"]={pid:"EXCLUDED_SOURCE_NOT_FOUND" for pid in ids[1:]}
    assert pending_ids(fixture)==[ids[0]]
    fixture["retry_attempted"]=[ids[0]];assert not pending_ids(fixture)
    fixture["retry_attempted"]=[];fixture["failed"][ids[0]]={"status":"DEFERRED_PUBLIC_ACCESS"};assert not pending_ids(fixture)
    fixture=initial_state();fixture["failed"]={ids[8]:{"status":"FAILED","error":"No source specifications recovered"}}
    assert pending_ids(fixture)[0]==ids[8]
    fixture["retry_attempted"]=[ids[8]];assert ids[8] not in pending_ids(fixture)
    blank={"name_fa":"کالای نمونه","introduction":"توضیحات واقعی نمونه کالا از صفحه محصول","introduction_status":SOURCE_INTRO,"specifications":[],"specifications_status":MISSING_SPECS,"specification_row_count":0,"main_image_sha256":"a"*64}
    validate_details(blank)
    for bad in ({**blank,"introduction":""},{**blank,"introduction_status":"summary_of_source_specifications"},{**blank,"specification_row_count":1},{**blank,"introduction":"کالای نمونه"}):
        try:validate_details(bad)
        except ValueError:pass
        else:raise AssertionError("Invalid empty-table record accepted")
    assert identity_for(blank)!=identity_for({**blank,"main_image_sha256":"b"*64})
    assert identity_for(blank)==identity_for(dict(blank))
    print("SELFTEST missing-table acceptance, genuine description requirement, distinct variants and priority retry PASS",flush=True)
    assert title_key("کرم حجم 30 میلی لیتر")!=title_key("کرم حجم 50 میلی لیتر")
    # Test carry-over with synthetic JPEG and JSON, never as delivery data.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);prev=root/"prev";prev.mkdir();out=root/"out";out.mkdir()
        raw=root/"raw.zip";testids=ids[:501]
        buf=io.BytesIO();Image.new("RGB",(2,2),"white").save(buf,"JPEG");img=buf.getvalue()
        with ZipFile(raw,"w") as z:
            for pid in testids:
                d={"engine_id":ENGINE_ID,"rank":rank_by_id[pid],"dkp":pid,"name_fa":"fixture "+pid,"introduction":"fixture","introduction_status":"fixture","specifications":[{"rows":[{"name":"size","value":"fixture"}]}],"specifications_status":"fixture","specification_row_count":1,"main_image_sha256":hashlib.sha256(img).hexdigest(),"main_image_filename":"main.jpg","gallery_image_count":0,"main_image_count":1}
                if pid==testids[-1]:d.update(introduction="Verified sample product description for empty table",introduction_status=SOURCE_INTRO,specifications=[],specifications_status=MISSING_SPECS,specification_row_count=0)
                z.writestr(f"DKP-{pid}/product.json",json.dumps(d))
                z.writestr(f"DKP-{pid}/main.jpg",img)
        state=initial_state()
        packs=package_delivery(state,[{"dkp":pid} for pid in testids],raw,prev,out)
        assert [p["products"] for p in packs]==[500] and state["carry_ids"]==testids[-1:]
        assert state["delivered"]==500
        out2=root/"out2";out2.mkdir()
        packs=package_delivery(state,[],None,out,out2,final=True)
        assert [p["products"] for p in packs]==[1] and state["delivered"]==501 and not state["carry_ids"]
    print("SELFTEST input integrity, 500-product packing, carry and final remainder PASS",flush=True)
    sys.exit(0)

assert len(sys.argv)==3 and sys.argv[1]=="batch"
assert sys.argv[2]=="auto","Batch index is derived from the verified checkpoint"
assert os.environ.get("GITHUB_REF_NAME")==ENGINE_BRANCH
assert os.environ.get("GITHUB_REPOSITORY")=="calibra-dev/keshavarz20-ops"
launch=read_launch()
previous=Path("previous")
if (previous/"checkpoint.json").is_file():
    state=json.loads((previous/"checkpoint.json").read_text(encoding="utf-8"))
else:
    assert launch["mode"]=="start" and os.environ.get("RAITI_ALLOW_INITIAL")=="1","Missing checkpoint; refuse to restart"
    state=initial_state()
validate_state(state)
batch_number=state["last_batch"]+1
assert 1<=batch_number<=MAX_BATCH
if state["carry_ids"]:
    verified_archive(previous/"carry.zip",state["carry_ids"])
    with ZipFile(previous/"carry.zip") as archive:
        for pid in state["carry_ids"]:
            d=json.loads(archive.read(f"DKP-{pid}/product.json"))
            assert state["seen"][identity_encode(identity_for(d))]==pid
print("RESTORE",ENGINE_ID,"batch",batch_number,"successful",len(state["seen"]),"delivered",state["delivered"],"carry",len(state["carry_ids"]),flush=True)
state.setdefault("retry_attempted",[])
state.setdefault("missing_spec_ids",[])
batch_ids=pending_ids(state)[:500]
assert batch_ids,"No pending IDs; refuse empty extraction"
retry_ids={pid for pid in batch_ids if pid in state["failed"]}
observed_ids=[(rank_by_id[pid],pid) for pid in batch_ids]
deadline=time.monotonic()+145*60
seen=state["seen"].copy()
durable=len(seen)
failed_streak=0
source=Path("individual-products");source.mkdir()
out=Path("batch-output");out.mkdir()
report={"scope":ENGINE_ID+" user-supplied DKP IDs; live source pages only","engine_id":ENGINE_ID,"batch":batch_number,"requested":len(batch_ids),"input_sha256":input_sha,"rows":[]}
records=[]
progress=Progress()
progress.publish(summarize(state,batch_number,"starting"),force=True)

try:
    rp,delay=load_robots()
    with sync_playwright() as p:
        browser=p.chromium.launch()
        ctx=browser.new_context(locale="fa-IR",viewport={"width":1280,"height":900})
        page=ctx.new_page()
        nav=install_navigation_guard(page,rp)
        deferred_streak=0
        for rank,pid in observed_ids:
            if time.monotonic()>deadline:
                report["time_slice_complete"]=True;break
            if failed_streak>=5:
                report["stop_reason"]="five consecutive unexplained source failures";break
            if deferred_streak>=12:
                # Verify the ordinary storefront is still accessible before
                # proceeding to other product IDs. No login/SSO retries.
                if not seen:
                    report["stop_reason"]="No verified public control after twelve consecutive deferred products";break
                control={"dkp":state["carry_ids"][0] if state["carry_ids"] else next(iter(seen.values())),"status":"UNVERIFIED"}
                try:
                    check_title=navigate_product(page,control["dkp"],rp,control,nav)
                    if not check_title:raise ValueError("Known public control unavailable")
                    if not control.get("_alternate_product"):
                        reveal_specs(page)
                        if not page.locator('[class*="SpecificationBox__main"] [class*="SpecificationAttribute__valuesBox"]').count() and not source_description(page,control["dkp"],clean_title(check_title)):
                            raise ValueError("Known public control lacks both specifications and description")
                    control.pop("_alternate_product",None)
                    control["status"]="PUBLIC_CONTROL_OK"
                    report.setdefault("health_checks",[]).append(control)
                    deferred_streak=0
                    time.sleep(delay)
                except PermissionError as e:
                    control.update(status="BLOCKED",error=str(e))
                    report.setdefault("health_checks",[]).append(control)
                    report["stop_reason"]="Explicit source access restriction during health check"
                    report["global_health_block"]=True
                    break
                except Exception as e:
                    control.update(status="FAILED",error=str(e)[:250])
                    report.setdefault("health_checks",[]).append(control)
                    report["stop_reason"]="Public control failed after twelve consecutive product access holds"
                    break
            row={"rank":rank,"dkp":pid,"status":"UNVERIFIED"};report["rows"].append(row)
            src="https://www.digikala.com/product/dkp-"+pid+"/"
            images={}
            image_status={}
            def record(r):
                if r.request.resource_type=="image":
                    image_status[r.url]=r.status
                    if r.status==200:images[r.url]=r
            page.on("response",record)
            try:
                raw_title=navigate_product(page,pid,rp,row,nav)
                if raw_title is None:continue
                title=clean_title(raw_title)
                row.update(title=title,source_title=raw_title)
                if excluded(title,[]):row["status"]="EXCLUDED_COLLECTION_OR_MULTIPACK";continue
                alt=row.pop("_alternate_product",None)
                desc=usable_description(alt.get("description"),title) if alt else source_description(page,pid,title)
                if not alt:
                    reveal_specs(page)
                    check_nav_trace(nav,row)
                info=alt if alt else page.evaluate("""() => {
                  const clean=s=>(s||'').trim();
                  const norm=s=>clean(s).replace(/\\s+/g,' ');
                  const sections=[];
                  for(const box of document.querySelectorAll('[class*="SpecificationBox__main"]')){
                    const rows=[];
                    for(const el of box.querySelectorAll('[class*="SpecificationAttribute__valuesBox"]')){
                      const children=[...el.children].map(c=>clean(c.innerText||c.textContent)).filter(Boolean);
                      if(children.length>=2)rows.push({name:norm(children[0]),value:children.slice(1).join('\\n')});
                    }
                    if(rows.length)sections.push({title:norm(box.querySelector('[class*="SpecificationBox__title"]')?.innerText)||'مشخصات',rows});
                  }
                  const brands=[...new Set([...document.querySelectorAll('a[href*="/brand/"]')].map(e=>norm(e.innerText)).filter(Boolean))];
                  return {sections,brands};
                }""")
                specs=info["sections"]
                allrows=[r for s in specs for r in s["rows"]]
                if not allrows and not desc and not alt:desc=reveal_description(page,pid,title,rp,row,nav)
                if excluded(title,allrows):row["status"]="EXCLUDED_COLLECTION_OR_MULTIPACK";continue
                identity=identity_encode((title_key(title),tuple(sorted((key(r["name"]),key(r["value"])) for r in allrows)))) if allrows else None
                if identity is not None and identity in seen:
                    row.update(status="EXCLUDED_DUPLICATE",duplicate_of=seen[identity]);continue
                concise=[r for r in allrows if len(r["value"].split())<=12 and not re.search(r"سایر توضیحات|توضیحات",r["name"])]
                intro="این کالا با عنوان «"+title+"» عرضه شده است."
                if concise:intro+=" مشخصات اعلام‌شده شامل "+ "؛ ".join(r["name"]+": "+r["value"] for r in concise[:5])+" است."
                if desc:intro=desc
                data={"engine_id":ENGINE_ID,"rank":rank,"dkp":pid,"name_fa":title,"source_availability_status":alt.get("availability","not_verified") if alt else ("unavailable" if norm(raw_title).startswith("ناموجود") else "not_verified"),"brand":info["brands"][0] if len(info["brands"])==1 else None,
                      "introduction":intro if allrows or desc else "","introduction_status":SOURCE_INTRO if desc else "summary_of_source_specifications",
                      "specifications":specs,"specifications_status":(alt.get("spec_status","source_structured_properties_not_independently_verified") if alt else "source_table_not_independently_verified") if allrows else MISSING_SPECS,
                      "specification_row_count":len(allrows),"source_name":"دیجی‌کالا","source_layout":alt.get("source_layout","public_alternate") if alt else "standard",
                      "source_date_utc":datetime.now(timezone.utc).isoformat(),
                      "additional_description":[r["value"] for r in allrows if "توضیحات" in r["name"]],
                      "listing_rank_status":"user_supplied_id_order","model":next((r["value"] for r in allrows if norm(r["name"]) in ("مدل","کد مدل","مدل کالا","شماره مدل")),None)}
                if alt and alt.get("source_price_display"):data["source_price_display"]=alt["source_price_display"]
                if allrows or desc:validate_details(data)
                if alt:
                    main=alt["main"]
                    row["specification_row_count"]=len(allrows)
                    row["main_candidates"]=[{"title_match":True,"width":main["w"],"height":main["h"],"host":urlsplit(main["src"]).hostname,"evidence":"exact structured product and matching rendered primary image"}]
                else:
                    section=page.locator('div[class*="InfoSection__rightSection"]').first
                    section.wait_for(state="visible",timeout=12000)
                    section.scroll_into_view_if_needed(timeout=8000)
                    page.wait_for_function("""() => [...document.querySelectorAll('div[class*="InfoSection__rightSection"] img')].some(e=>e.complete&&e.naturalWidth>=150&&e.getBoundingClientRect().width>=150)""",timeout=15000)
                    main=None
                    row["specification_row_count"]=len(allrows)
                    row["main_candidates"]=[]
                    for i in range(section.locator("img").count()):
                        im=section.locator("img").nth(i)
                        m=im.evaluate("""e=>({alt:e.alt,aria:e.parentElement?.getAttribute('aria-label')||'',w:e.naturalWidth,h:e.naturalHeight,r:e.getBoundingClientRect().width,src:e.currentSrc||e.src})""")
                        u=urlsplit(m["src"])
                        if min(m["w"],m["h"],m["r"])>=150:
                            row["main_candidates"].append({"alt":m["alt"],"aria":m["aria"],"width":m["w"],"height":m["h"],"display_width":m["r"],"host":u.hostname,"title_match":title_key(m["alt"])==title_key(title) or title_key(m["aria"])==title_key(title)})
                        if u.scheme=="https" and u.hostname=="dkstatics-public.digikala.com" and min(m["w"],m["h"],m["r"])>=150 and (title_key(m["alt"])==title_key(title) or title_key(m["aria"])==title_key(title)):
                            main=m;break
                if not main:raise ValueError("Main image did not match title")
                if image_status.get(main["src"]) in (401,403,429,503):raise PermissionError(f"Main image source unavailable: HTTP {image_status[main['src']]}")
                asset=images.get(main["src"])
                raw=None
                if asset is not None:
                    try:raw=asset.body()
                    except Exception:pass
                if not raw:
                    response=ctx.request.get(main["src"],timeout=12000,max_redirects=0)
                    if response.status in (401,403,429,503):raise PermissionError(f"Image source restricted or unavailable: HTTP {response.status}")
                    if response.status!=200:raise ValueError(f"No matching image response: HTTP {response.status}")
                    raw=response.body()
                if len(raw)>25*1024*1024:raise ValueError("Image too large")
                with Image.open(io.BytesIO(raw)) as im:
                    im.load()
                    if im.format!="JPEG":
                        b=io.BytesIO();im.convert("RGB").save(b,format="JPEG",quality=95,subsampling=0);raw=b.getvalue()
                validate_jpeg(raw)
                data["main_image_sha256"]=hashlib.sha256(raw).hexdigest()
                if not allrows and not desc:
                    row.update(status="DEFERRED_MISSING_DESCRIPTION",error="Exact product and image verified; no source description or specifications recovered")
                    continue
                data=strip_urls(data)
                validate_details(data)
                identity=identity_encode(identity_for(data))
                if identity in seen:
                    row.update(status="EXCLUDED_DUPLICATE",duplicate_of=seen[identity]);continue
                folder=f"DKP-{pid}"
                dest=source/folder;dest.mkdir()
                (dest/"main.jpg").write_bytes(raw)
                data["main_image_sha256"]=hashlib.sha256(raw).hexdigest()
                data.update(main_image_count=1,gallery_image_count=0,main_image_filename="main.jpg")
                data=strip_urls(data)
                (dest/"product.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
                records.append({"dkp":pid,"folder":folder})
                seen[identity]=pid
                row.update(status="PASS",brand=data["brand"],source_layout=data["source_layout"],specifications_status=data["specifications_status"],specification_row_count=len(allrows),main_sha256=hashlib.sha256(raw).hexdigest())
            except ProductAccessDeferred as e:
                row.update(status="DEFERRED_PUBLIC_ACCESS",error=str(e))
            except PermissionError as e:
                row.update(status="BLOCKED",error=str(e));break
            except Exception as e:
                row.update(status="FAILED",error=str(e)[:250])
            finally:
                page.remove_listener("response",record)
                print(pid,row["status"],row.get("specification_row_count"),row.get("error"),flush=True)
                print(f"BATCH {batch_number} checked={len(report['rows'])}/{len(batch_ids)} successful={len(records)}",flush=True)
                failed_streak=failed_streak+1 if row["status"]=="FAILED" else 0
                deferred_streak=deferred_streak+1 if row["status"] in ("DEFERRED_PUBLIC_ACCESS","DEFERRED_MISSING_DESCRIPTION") else 0
                progress.publish(summarize(state,batch_number,"extracting",report["rows"],durable))
                time.sleep(delay)
        browser.close()
    report["successful"]=len(records)
    report["complete"]=len(report["rows"])==len(batch_ids) and all(r["status"] in TERMINAL for r in report["rows"])
    if records:
        suffix="COMPLETE" if report["complete"] else "PARTIAL"
        path=out/f"recovery-batch-{batch_number:02d}-{len(records)}-products-{suffix}.zip"
        with ZipFile(path,"w",compression=ZIP_DEFLATED,allowZip64=True) as z:
            for rec in records:
                folder=rec["folder"]
                for filename in ("main.jpg","product.json"):
                    z.write(source/folder/filename,folder+"/"+filename)
        with ZipFile(path) as z:
            expected={rec["folder"]+"/"+filename for rec in records for filename in ("main.jpg","product.json")}
            assert len(z.namelist())==len(expected) and set(z.namelist())==expected and z.testzip() is None
            for rec in records:
                d=json.loads(z.read(rec["folder"]+"/product.json"))
                assert str(d["dkp"])==rec["dkp"]
                validate_details(d)
                raw=z.read(rec["folder"]+"/main.jpg")
                validate_jpeg(raw)
                assert hashlib.sha256(raw).hexdigest()==d["main_image_sha256"]
        report["zip_file"]=path.name
except Exception as e:
    report["error"]=str(e)[:300]
finally:
    write_json(out/"individual-report.json",report)
    print(json.dumps(report,ensure_ascii=False,indent=2))
# Advance only when the actual product files have passed verification.
if "error" in report or (records and not report.get("zip_file")):
    progress.publish({**summarize(state,batch_number,"error",report["rows"],durable),"error":report.get("error","Missing verified ZIP")},force=True)
    raise SystemExit("Batch failed; previous verified checkpoint remains unchanged")
for row in report["rows"]:
    pid=row["dkp"]
    if pid in retry_ids and pid not in state["retry_attempted"]:state["retry_attempted"].append(pid)
    if row["status"]=="PASS" and row.get("specifications_status")==MISSING_SPECS and pid not in state["missing_spec_ids"]:state["missing_spec_ids"].append(pid)
    if row["status"] in TERMINAL:
        state["failed"].pop(pid,None)
        state["done"][pid]=row["status"]
    else:state["failed"][pid]={k:row[k] for k in ("status","error","http_status","page_diagnostic","navigation_trace") if k in row}
state["seen"]=seen
state["blocked"]=bool(report.get("global_health_block")) or any(row["status"]=="BLOCKED" for row in report["rows"])
state["last_batch"]=batch_number
fully_checked=len(report["rows"])==len(batch_ids)
final=not pending_ids(state) and (fully_checked or report.get("time_slice_complete")) and not state["blocked"] and not report.get("stop_reason")
report["delivery_packages"]=package_delivery(state,records,out/report["zip_file"] if records else None,previous,out,final=final)
report["all_resolved"]=len(state["done"])==len(ids) and not state["blocked"]
report["checked_unique"]=len(state["done"])+len(state["failed"])
report["successful_total"]=len(seen)
report["carry_products"]=len(state["carry_ids"])
if not state["blocked"]:validate_state(state)
write_json(out/"checkpoint.json",state)
write_json(out/"individual-report.json",report)
# The recovery archive duplicates already verified delivery/carry data.
if records:(out/report["zip_file"]).unlink()
report.pop("zip_file",None)
write_json(out/"individual-report.json",report)
output_more((fully_checked or (report.get("time_slice_complete") and bool(report["rows"]))) and not state["blocked"] and not report.get("stop_reason") and bool(pending_ids(state)) and batch_number<MAX_BATCH)
progress.publish({**summarize(state,batch_number,"packaged_pending_upload",durable=durable),"packages":report["delivery_packages"]},force=True)
print("CHECKPOINT "+json.dumps(summarize(state,batch_number,"packaged_pending_upload",durable=durable),ensure_ascii=False),flush=True)
