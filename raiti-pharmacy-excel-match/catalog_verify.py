import collections, gzip, json, re, time, unicodedata, urllib.request, urllib.error, urllib.parse, xml.etree.ElementTree as ET
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent
OUT=Path("raiti-pharmacy-result"); OUT.mkdir(exist_ok=True)
INPUT=json.loads((ROOT/"input.json").read_text(encoding="utf8"))
assert len(INPUT)==3382 and len({r["row"] for r in INPUT})==3382 and len({r["name"] for r in INPUT})==3381
BASE="https://www.digikala.com"
AGENT="RaitiCatalogVerifier/1.0"
STATE={"source_rows":len(INPUT),"sitemap_documents":0,"sitemap_product_urls":0,"sitemap_named_urls":0,"sitemap_complete":False,"sitemap_errors":[],"prior_index_count":0,"product_pages_attempted":0,"product_pages_verified":0,"access_blocked":False}
START=time.monotonic()
TRANS=str.maketrans("يك٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹","یک01234567890123456789")
ALIASES={"tablet":"قرص","tablets":"قرص","capsule":"کپسول","capsules":"کپسول","cream":"کرم","gel":"ژل","shampoo":"شامپو","syrup":"شربت","spray":"اسپری","solution":"محلول","drops":"قطره","drop":"قطره","lotion":"لوسیون","toothbrush":"مسواک","toothpaste":"خمیر دندان","mouthwash":"دهانشویه","soft":"نرم","medium":"متوسط","sunscreen":"ضد آفتاب","vitamin":"ویتامین","zinc":"زینک","magnesium":"منیزیم","collagen":"کلاژن","omega":"امگا","eurhovital":"یوروویتال","dana":"دانا","healthaid":"هلث اید","health aid":"هلث اید","aburaihan":"ابوریحان","abidi":"عبیدی","eviderm":"اویدرم","scalpia":"اسکالپیا","hydroderm":"هیدرودرم","proderma":"پرودرما","cinere":"سینره","serita":"سریتا","seagull":"سی گل","my":"مای","ardene":"آردن","fulica":"فولیکا","dermalift":"درمالیفت","lafarrerr":"لافارر","sun safe":"سان سیف","mg":"میلی گرم","ml":"میلی لیتر","gram":"گرم"}
STOP={"مدل","محصول","مناسب","برای","با","از","و","در","the","for","with","of","model"}
GENERIC={"قرص","کپسول","کرم","ژل","شامپو","شربت","قطره","اسپری","محلول","گرم","میلی","لیتر","عدد","بسته","وزن","حجم","رنگ","نوع","پوست","مو","tablet","capsule","cream","gel","shampoo","mg","ml","g","pcs","ویتامین","vitamin","مسواک","خمیر","دندان","پودر","مکمل"}
def norm(s):
    s=unicodedata.normalize("NFKC",str(s)).translate(TRANS).lower().replace("\u200c"," ")
    s=re.sub(r"[\u064b-\u065f\u0670]","",s)
    s=re.sub(r"(?<=\d)(?=[a-z\u0600-\u06ff])|(?<=[a-z\u0600-\u06ff])(?=\d)"," ",s)
    return " ".join(re.sub(r"[^\w]+"," ",s).split())
def variant(s):
    for a,b in sorted(ALIASES.items(),key=lambda p:-len(p[0])):
        s=re.sub(r"\b"+re.escape(a)+r"\b",b,s,flags=re.I)
    return norm(s)
def tokens(s):return set(norm(s).split())-STOP
def nums(s):return set(re.findall(r"\d+(?:[.,]\d+)?",norm(s)))
def exact(s,t):
    return tokens(s)==tokens(t) and len(tokens(s)-GENERIC)>=2
def quality(q,t):
    a,b=tokens(q),tokens(t)
    if not a or not b: return 0
    if nums(q) and not nums(q)<=nums(t):return 0
    informative={x for x in a-GENERIC if len(x)>1 and not x.isdigit()}
    if not informative or not informative<=b:return 0
    cover=len(a&b)/len(a); precision=len(a&b)/len(b)
    if cover<0.80:return 0
    if len(informative)<2 and not (cover==1 and nums(q)):return 0
    return 0.8*cover+0.2*precision
VAR={r["row"]:list(dict.fromkeys([norm(r["name"]),variant(r["name"])])) for r in INPUT}
freq=collections.Counter(w for vs in VAR.values() for q in vs for w in tokens(q)-GENERIC)
POST=collections.defaultdict(set)
for row,vs in VAR.items():
    for q in vs:
        a=[x for x in tokens(q)-GENERIC if len(x)>1 and not x.isdigit()]
        if a:
            POST[min(a,key=lambda x:(freq[x],-len(x)))].add(row)
CAND=collections.defaultdict(dict)
ROWS={r["row"]:r for r in INPUT}
def add(pid,title,src):
    if not re.fullmatch(r"\d+",str(pid)):return
    rows=set()
    for w in tokens(title):rows.update(POST.get(w,()))
    for row in rows:
        q=max(quality(v,title) for v in VAR[row])
        if q<=0:continue
        old=CAND[row].get(pid)
        if old is None or q>old["score"]:
            CAND[row][pid]={"id":pid,"index_title":title[:500],"index_source":src,"score":round(q,5)}
        if len(CAND[row])>6:
            worst=min(CAND[row],key=lambda p:CAND[row][p]["score"])
            del CAND[row][worst]
def save_state():
    (OUT/"progress.json").write_text(json.dumps(STATE,ensure_ascii=False,indent=2),encoding="utf8")
def fetch_xml(url):
    u=urllib.parse.urlparse(url)
    if u.scheme!="https" or u.hostname!="www.digikala.com" or u.query or not re.search(r"sitemap",u.path,re.I):
        raise ValueError("unexpected_sitemap_url")
    time.sleep(1.5)
    req=urllib.request.Request(url,headers={"User-Agent":AGENT,"Accept":"application/xml,text/xml,*/*"})
    with urllib.request.urlopen(req,timeout=30) as resp:
        data=resp.read(64_000_001)
    if len(data)>64_000_000:raise ValueError("sitemap_too_large")
    if data[:2]==b"\x1f\x8b":data=gzip.decompress(data)
    if len(data)>180_000_000:raise ValueError("xml_too_large")
    return ET.fromstring(data)
def scan_index():
    queue=collections.deque([BASE+"/sitemap.xml"])
    seen=set()
    while queue and len(seen)<1000 and time.monotonic()-START<5400 and not STATE["access_blocked"]:
        url=queue.popleft()
        if url in seen:continue
        seen.add(url)
        try:
            root=fetch_xml(url); STATE["sitemap_documents"]+=1
        except Exception as e:
            STATE["sitemap_errors"].append({"url":url,"error":str(e)[:300]})
            if isinstance(e,urllib.error.HTTPError) and e.code in (403,429):STATE["access_blocked"]=True
            elif url==BASE+"/sitemap.xml":break
            continue
        tag=root.tag.split("}")[-1]
        if tag=="sitemapindex":
            subs=[x.text.strip() for x in root.findall(".//{*}loc") if x.text]
            selected=[s for s in subs if re.search(r"product|dkp",s,re.I) and not re.search(r"review|comment|dkpi",s,re.I)]
            if not selected:
                selected=[s for s in subs if not re.search(r"/mag/|blog|brand|category|review|comment|dkpi",s,re.I)]
            queue.extend(selected)
            print("SITEMAP_INDEX",url,"children",len(subs),"product_like",len(selected),flush=True)
        elif tag=="urlset":
            for loc in root.findall("./{*}url/{*}loc"):
                if not loc.text:continue
                u=urllib.parse.urlparse(loc.text)
                if u.hostname!="www.digikala.com":continue
                m=re.match(r"/product/dkp-(\d+)(?:/([^/]+))?",urllib.parse.unquote(u.path))
                if not m:continue
                STATE["sitemap_product_urls"]+=1
                if not m.group(2):continue
                STATE["sitemap_named_urls"]+=1
                add(m.group(1),m.group(2).replace("-"," "),"official_sitemap")
            print("SITEMAP_SCAN",STATE["sitemap_documents"],STATE["sitemap_product_urls"],STATE["sitemap_named_urls"],flush=True)
            if STATE["sitemap_product_urls"]>=5000 and STATE["sitemap_named_urls"]==0:
                STATE["sitemap_errors"].append({"error":"product_sitemap_contains_no_product_names"})
                break
        else:
            STATE["sitemap_errors"].append({"url":url,"error":"not_a_sitemap_document"})
        save_state()
    STATE["sitemap_complete"]=not queue and not STATE["sitemap_errors"] and not STATE["access_blocked"] and STATE["sitemap_named_urls"]>0
def prior_index():
    f=Path("prior-index/results.json")
    if not f.exists():return
    raw=json.loads(f.read_text(encoding="utf8"))
    entries={c["id"].replace("dkp-",""):c["title"] for r in raw for c in r.get("candidates",[]) if c.get("id") and c.get("title")}
    STATE["prior_index_count"]=len(entries)
    for pid,title in entries.items():add(pid,title,"previous_chromium_index")
PAGE_JS=r"""() => {
 const scripts=[...document.querySelectorAll('script[type="application/ld+json"]')];
 let p=[];
 const visit=(x)=>{if(!x||typeof x!=='object')return;if(Array.isArray(x)){x.forEach(visit);return;}
 if((Array.isArray(x['@type'])?x['@type'].includes('Product'):x['@type']==='Product'))p.push(x);
 if(x['@graph'])visit(x['@graph']); if(x.mainEntity)visit(x.mainEntity);};
 scripts.forEach(s=>{try{visit(JSON.parse(s.textContent))}catch(e){}});
 const prod=p[0]||{};
 const h=document.querySelector('h1')?.innerText||'';
 const productTitles=[h,prod.name,prod.alternateName];
 let english=[...document.querySelectorAll('main span,main div,main p')].filter(e=>e.childElementCount===0).map(e=>e.innerText||'').filter(t=>t.length>8&&t.length<250&&/[A-Za-z]{3}/.test(t)&&!/[آ-ی]{2}/.test(t)).slice(0,25);
 let desc=typeof prod.description==='string'?prod.description:'';
 let section='';
 for(const e of document.querySelectorAll('main h2,main h3,main h4,article h2,article h3')){if(e.textContent.trim()==='معرفی'){const t=e.parentElement?.innerText||'';if(t.length>section.length)section=t.slice(0,1600);}}
 const img=[prod.image].flat().filter(Boolean).map(x=>typeof x==='string'?x:x.url||x.contentUrl||'');
 if(!img.length){const m=document.querySelector('meta[property="og:image"]');if(m)img.push(m.content);}
 const gtin=['gtin','gtin8','gtin12','gtin13','gtin14'].map(k=>prod[k]).filter(Boolean).map(String);
 return {h1:h,product_titles:productTitles.filter(Boolean),english_titles:english,
 description:desc.slice(0,1800),intro:section,images:img.slice(0,5),gtins:gtin,structured:!!p.length,
 canonical:document.querySelector('link[rel="canonical"]')?.href||'', body_start:(document.body?.innerText||'').slice(0,1600)};
}"""
def check_pages():
    ids=collections.Counter(pid for cs in CAND.values() for pid in cs)
    cache={}
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        context=browser.new_context(locale="fa-IR",user_agent=AGENT)
        page=context.new_page()
        for pid,_ in ids.most_common():
            if STATE["access_blocked"] or time.monotonic()-START>10000:break
            url=BASE+"/product/dkp-"+pid+"/"
            STATE["product_pages_attempted"]+=1
            try:
                resp=page.goto(url,wait_until="domcontentloaded",timeout=25000)
                if resp and resp.status in (403,429):
                    STATE["access_blocked"]=True
                    cache[pid]={"status":"access_blocked","http":resp.status};break
                if not resp or resp.status!=200:
                    cache[pid]={"status":"http_error","http":resp.status if resp else None};continue
                try:page.locator("h1").first.wait_for(timeout=7000)
                except Exception:pass
                data=page.evaluate(PAGE_JS)
                if re.search(r"access denied|verify you are human|captcha|too many requests",data["body_start"],re.I):
                    STATE["access_blocked"]=True;cache[pid]={"status":"access_challenge"};break
                canonical=data["canonical"] or page.url
                valid_id=bool(re.search(r"/product/dkp-"+pid+r"(?:/|$)",canonical))
                # Require a product-specific heading, genuine hosted product image, and product intro.
                image=next((u for u in data["images"] if isinstance(u,str) and re.search(r"^https://(?:[^/]+\.)?(?:digikala\.com|digikalacdn\.com)/",u) and not re.search(r"logo|placeholder|default",u,re.I)),"")
                desc=(data["description"] if len(data["description"].strip())>=55 else data["intro"]).strip()
                data.update(status="page_verified" if valid_id and data["h1"] and image and len(desc)>=55 else "incomplete_page",image=image,description_excerpt=desc[:350],url=url)
                cache[pid]=data
                STATE["product_pages_verified"]+=data["status"]=="page_verified"
                print("PAGE",pid,data["status"],flush=True)
            except Exception as e:cache[pid]={"status":"browser_error","error":str(e)[:250]}
            finally:
                time.sleep(1.5)
                (OUT/"page_evidence.json").write_text(json.dumps(cache,ensure_ascii=False),encoding="utf8")
                save_state()
        context.close();browser.close()
    return cache
def export(cache):
    confirmed=set(); pending=set(); rows=[]
    for r in INPUT:
        row=r["row"]; cs=[]
        for pid,c in sorted(CAND[row].items(),key=lambda x:-x[1]["score"]):
            p=cache.get(pid,{})
            status=p.get("status","not_page_checked")
            evidence=""; verified=False
            if status=="page_verified":
                if r["barcode"] and r["barcode"] in p.get("gtins",[]):
                    verified=True;evidence="exact_gtin"
                elif any(exact(q,t) for q in VAR[row] for t in p.get("product_titles",[])):
                    gtins=p.get("gtins",[])
                    if not (r["barcode"] and gtins and r["barcode"] not in gtins):
                        verified=True;evidence="exact_normalized_product_title"
                if verified:confirmed.add(pid)
                else:pending.add(pid)
            cs.append(dict(c,page_status=status,match_evidence=evidence,confirmed=verified,page_title=p.get("h1",""),url=BASE+"/product/dkp-"+pid+"/",image=p.get("image",""),description_excerpt=p.get("description_excerpt","")))
        status="confirmed" if any(c["confirmed"] for c in cs) else ("review_registered_candidate" if any(c["page_status"]=="page_verified" for c in cs) else ("unverified_candidate" if cs else "no_candidate_in_accessible_index"))
        rows.append({"row":row,"name":r["name"],"status":status,"candidates":cs})
    STATE.update(confirmed_source_rows=sum(r["status"]=="confirmed" for r in rows),confirmed_unique_ids=len(confirmed),registered_review_ids=len(pending-confirmed),rows_with_candidates=sum(bool(r["candidates"]) for r in rows),status_counts=dict(collections.Counter(r["status"] for r in rows)))
    (OUT/"confirmed-ids.txt").write_text("".join(x+"\n" for x in sorted(confirmed,key=int)),encoding="utf8")
    (OUT/"registered-review-ids.txt").write_text("".join(x+"\n" for x in sorted(pending-confirmed,key=int)),encoding="utf8")
    (OUT/"rows.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf8")
    save_state()
    print("SUMMARY",json.dumps(STATE,ensure_ascii=False),flush=True)
if __name__=="__main__":
    prior_index()
    # Verify known candidate pages first, then process the allowed public sitemap.
    # If access is rejected, do not circumvent it.
    save_state()
    scan_index()
    export({})
    if not STATE["access_blocked"]:
        cache=check_pages()
        export(cache)
    else:export({})
