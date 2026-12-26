"""NestAPI-only sequential pharmacy catalog lookup. No image downloads or stock filter."""
import collections, json, os, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROWS=json.loads((HERE/"input.json").read_text(encoding="utf-8"))
assert len(ROWS)==3382 and len({r["row"] for r in ROWS})==3382
OUT=Path("nest-output"); OUT.mkdir(exist_ok=True)
URL="https://open.nestapi.ir/apis-1/search-digikala"
BATCH=100
LIMIT=20
DELAY=3
DIGITS=str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩يك","01234567890123456789یک")
ALIASES={
"eurho vital":"یوروویتال","eurhovital":"یوروویتال","eviderm":"اویدرم",
"cinere":"سینره","hydroderm":"هیدرودرم","lafarrerr":"لافارر",
"lafarrer":"لافارر","seagull":"سی گل","ardene":"آردن",
"scalpia":"اسکالپیا","fulica":"فولیکا","dermalift":"درمالیفت",
"proderma":"پرودرما","health aid":"هلث اید","healthaid":"هلث اید",
"tablet":"قرص","tablets":"قرص","tab":"قرص","capsule":"کپسول","capsules":"کپسول",
"cream":"کرم","gel":"ژل","shampoo":"شامپو","syrup":"شربت",
"solution":"محلول","lotion":"لوسیون","spray":"اسپری","drops":"قطره",
"toothpaste":"خمیر دندان","toothbrush":"مسواک","soft":"نرم",
"medium":"متوسط","hard":"سخت","sensitive":"حساس","classic":"کلاسیک",
"plus":"پلاس","max":"مکس","fresh":"فرش","super":"سوپر",
"mg":"میلی گرم","ml":"میلی لیتر","gram":"گرم","vitamin":"ویتامین",
"zinc":"زینک","magnesium":"منیزیم","collagen":"کلاژن","omega":"امگا",
"palm inx":"پالمینکس","palminex":"پالمینکس","palminx":"پالمینکس"
}
FILL=set("محصول مدل برند حجم وزن تعداد بسته عدد میلی لیتر گرم میلیگرم میلیلیتر مناسب مخصوص برای با از و در انواع مصرف روزانه پوست مو موی صورت بدن سر کننده تقویت مراقبت بهداشتی product model brand volume weight size pack count pcs ml mg g for with and of".split())
TYPE=set("کرم ژل شامپو شربت قرص کپسول پودر اسپری محلول قطره مسواک خمیر دندان دهانشویه لوسیون تونیک سرم فوم".split())
VARIANT=set("پلاس مکس سوپر قوی نرم متوسط سخت حساس کلاسیک فرش کودک بزرگسال بانوان آقایان چرب خشک رنگی بیرنگ رنگ شده".split())
ID_KEYS=("product_id","productId","dkp","dkp_id","id")
TITLE_KEYS=("title_fa","title_en","title","name_fa","name_en","name","product_title","titleFa","titleEn","english_title","persian_title")
WRAPPERS=("products","items","results","list","records","data","product","result")
BARCODE_KEYS={"gtin","gtin13","gtin14","ean","ean13","barcode","barcodes"}
class Stop(Exception):pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
OPENER=urllib.request.build_opener(NoRedirect)
REQUESTS=0

def clean(s):
    s=unicodedata.normalize("NFKC",str(s)).translate(DIGITS).lower().replace("\u200c"," ").replace("\u200f","")
    s=re.sub(r"[\u064b-\u065f\u0670]","",s)
    s=re.sub(r"(?<=\d)(?=[a-z\u0600-\u06ff])|(?<=[a-z\u0600-\u06ff])(?=\d)"," ",s)
    return " ".join(re.sub(r"[^\w.]+"," ",s,flags=re.UNICODE).split())
def translated(s):
    s=clean(s)
    for a,b in sorted(ALIASES.items(),key=lambda x:-len(x[0])):
        s=re.sub(r"(?<!\w)"+re.escape(a)+r"(?!\w)",b,s)
    return clean(s)
def words(s):return set(clean(s).replace("."," ").split())
def numbers(s):return set(re.findall(r"\d+(?:\.\d+)?",clean(s)))
def strong(source,title):
    for a in {clean(source),translated(source)}:
        for b in {clean(title),translated(title)}:
            x,y=words(a),words(b)
            if not x or not y or not numbers(a)<=numbers(b):continue
            if (x&VARIANT)!=(y&VARIANT):continue
            if x&TYPE and not (x&TYPE)<=y:continue
            # At least two identifying tokens, or a full exact name of sufficient specificity.
            ident={t for t in x-FILL-TYPE if not t.isdigit() and len(t)>=2}
            if len(ident)<2 and not (len(ident)==1 and (numbers(a) or x&TYPE)):continue
            if x==y:return True
            if not (x-FILL)<=y:continue
            extras={t for t in y-x-FILL-TYPE if not t.isdigit()}
            if not extras:return True
    return False
def numeric_id(x):
    if isinstance(x,bool):return None
    if isinstance(x,int):return str(x) if x>0 else None
    if isinstance(x,str):
        m=re.fullmatch(r"(?:dkp-)?([1-9]\d*)",x.strip(),re.I)
        if m:return m.group(1)
    return None
def url_id(s):
    if not isinstance(s,str):return None
    try:
        p=urllib.parse.urlparse(s)
        if p.hostname not in ("digikala.com","www.digikala.com") or p.scheme not in ("http","https"):return None
        m=re.match(r"/product/dkp-(\d+)(?:/|$)",p.path,re.I)
        return m.group(1) if m else None
    except ValueError:return None
def get_id(obj):
    urls={x for k in ("url","link","product_url","product_link","permalink") if (x:=url_id(obj.get(k)))}
    ids={x for k in ID_KEYS if (x:=numeric_id(obj.get(k)))}
    if len(urls)>1 or len(ids)>1:return None
    if urls and ids and urls!=ids:return None
    return next(iter(urls or ids),None)
def titles(obj):
    ts=[]
    for k in TITLE_KEYS:
        v=obj.get(k)
        if isinstance(v,str) and v.strip():ts.append(v.strip()[:500])
    brand=obj.get("brand")
    if isinstance(brand,dict):brand=brand.get("title_fa") or brand.get("title") or brand.get("name")
    if isinstance(brand,str) and brand.strip():
        ts += [brand+" "+t for t in ts[:] if clean(brand) not in clean(t)]
    return list(dict.fromkeys(ts))
def product_objects(data,depth=0):
    if depth>5:return []
    if isinstance(data,list):
        return [v for x in data for v in product_objects(x,depth+1)]
    if not isinstance(data,dict):return []
    if get_id(data) and titles(data):return [data]
    return [v for key in WRAPPERS if key in data for v in product_objects(data[key],depth+1)]
def walks(obj,keys,depth=0):
    if depth>6:return []
    vals=[]
    if isinstance(obj,dict):
        for k,v in obj.items():
            if k.lower() in keys:vals.append(v)
            elif k.lower() not in ("related","recommendations","similar","suggestions","comments","variants","sellers"):
                vals+=walks(v,keys,depth+1)
    elif isinstance(obj,list):
        for v in obj[:50]:vals+=walks(v,keys,depth+1)
    return vals
def barcodes(o):
    values=walks(o,BARCODE_KEYS)
    return {str(x).translate(DIGITS) for v in values for x in (v if isinstance(v,list) else [v]) if re.fullmatch(r"\d{8,14}",str(x).translate(DIGITS))}
def identity(row,o):
    gtin=row.get("barcode","")
    known=barcodes(o)
    if gtin and known:return "exact_gtin" if gtin in known else ""
    return "exact_normalized_name" if any(strong(row["name"],t) for t in titles(o)) else ""
def shape(obj,depth=0):
    if depth>=3:return type(obj).__name__
    if isinstance(obj,dict):return {str(k):shape(v,depth+1) for k,v in list(obj.items())[:30]}
    if isinstance(obj,list):return [shape(obj[0],depth+1)] if obj else []
    return type(obj).__name__
def call(params):
    global REQUESTS
    time.sleep(DELAY)
    REQUESTS+=1
    req=urllib.request.Request(URL+"?"+urllib.parse.urlencode(params),headers={"Accept":"application/json","User-Agent":"RaitiCatalogLookup/1.0"})
    try:
        with OPENER.open(req,timeout=25) as r:
            raw=r.read(8_000_001)
            status=r.status
    except urllib.error.HTTPError as e:
        status=e.code
        if status in (401,403,429):
            raise Stop("HTTP_"+str(status)+"_access_or_rate_limit; retry_after="+str(e.headers.get("Retry-After","not specified")))
        raw=e.read(200_001)
    except (OSError,ValueError) as e:
        raise Stop("network_error:"+type(e).__name__+":"+str(e)[:150])
    if len(raw)>8_000_000:raise Stop("response_too_large")
    try:o=json.loads(raw)
    except Exception:raise Stop("non_json_http_"+str(status))
    if not isinstance(o,dict):raise Stop("unexpected_response_root")
    if o.get("success") is not True:
        error=o.get("error") or {}
        code=error.get("code","unknown") if isinstance(error,dict) else "unknown"
        if code in ("NO_RESULTS","PRODUCT_NOT_FOUND"):return None
        raise Stop("api_error_http_"+str(status)+":"+str(code))
    if status!=200 or "data" not in o:raise Stop("unexpected_success_response")
    return o["data"]
def search(name,limit=LIMIT):
    data=call({"q":name,"sort":"relevance","in_stock":"false","page":1,"limit":limit})
    if data is None:return [],None
    ps=product_objects(data)
    if not ps:
        # Empty lists are accepted only in recognized result containers.
        empty=isinstance(data,list) and not data
        empty=empty or isinstance(data,dict) and any(k in data and data[k]==[] for k in WRAPPERS)
        if not empty:raise Stop("unrecognized_product_schema:"+json.dumps(shape(data),ensure_ascii=False)[:1000])
    unique={get_id(p):p for p in ps}
    return list(unique.values()),data
def match_results(row,found):
    record={"row":row["row"],"name":row["name"],"status":"no_result","result_count":len(found),"candidates":[]}
    if not found:return record
    candidates=[]
    for p in found:
        match=identity(row,p)
        pid=get_id(p)
        if match and pid:
            candidates.append({"id":pid,"identity":match})
    record["candidates"]=list({c["id"]:c for c in candidates}.values())
    exact=[c for c in record["candidates"] if c["identity"]=="exact_gtin"]
    if len(exact)==1:
        record.update(status="confirmed",id=exact[0]["id"])
    elif len(record["candidates"])==1:
        record.update(status="confirmed",id=record["candidates"][0]["id"])
    elif record["candidates"]:
        record["status"]="ambiguous_match"
    else:
        record["status"]="no_exact_match_in_results"
    return record
def selftest():
    assert strong("2080 Medium Classic","2080 Medium Classic Toothbrush")
    assert not strong("2080 Medium Classic","2080 Soft Classic Toothbrush")
    assert strong("اویدرم شامپو پالمینکس","شامپو اویدرم مدل پالمینکس حجم 250 میلی لیتر")
    assert not strong("اویدرم شامپو پالمینکس","شامپو اویدرم پالمینکس پلاس")
    assert not strong("Example Brand 100 mg","Example Brand 200 mg")
    assert get_id({"id":123,"url":"https://www.digikala.com/product/dkp-123/"})=="123"
    assert get_id({"id":123,"url":"https://www.digikala.com/product/dkp-124/"}) is None
    assert len({r["row"] for r in ROWS})==3382
    assert sum(len(ROWS[i:i+BATCH]) for i in range(0,len(ROWS),BATCH))==3382
    row={"row":2,"name":"2080 Medium Classic","barcode":""}
    product={"id":123,"title_en":"2080 Medium Classic Toothbrush","url":"https://www.digikala.com/product/dkp-123/","is_available":False}
    assert match_results(row,[product])["id"]=="123"
    assert match_results(row,[{"id":124,"title_en":"2080 Soft Classic Toothbrush"}])["status"]=="no_exact_match_in_results"
    assert match_results(row,[])["status"]=="no_result"
    assert match_results(row,[product,{**product,"id":124,"url":"https://www.digikala.com/product/dkp-124/"}])["status"]=="ambiguous_match"
    print("SELFTEST PASS: ID-only lookup; no detail calls; stock ignored",flush=True)
def preflight():
    selftest()
    (OUT/"preflight.json").write_text(json.dumps({"status":"passed","requests":0,"mode":"search_only"}),encoding="utf8")
    return 0
def lookup(row):
    found,_=search(row["name"])
    return match_results(row,found)
def batch(i):
    selected=ROWS[i*BATCH:(i+1)*BATCH]
    assert selected
    target=OUT/f"batch-{i:02d}.jsonl"
    reason=""
    deadline=time.monotonic()+80*60
    with target.open("w",encoding="utf8") as f:
        for row in selected:
            if time.monotonic()>deadline:reason="batch_time_limit";break
            try:r=lookup(row)
            except Stop as e:
                reason=str(e)
                r={"row":row["row"],"name":row["name"],"status":"blocked","reason":reason}
            f.write(json.dumps(r,ensure_ascii=False)+"\n");f.flush()
            print("ROW",row["row"],r["status"],r.get("id",""),"requests",REQUESTS,flush=True)
            if reason:break
    if reason:
        (OUT/f"blocked-{i:02d}.json").write_text(json.dumps({"reason":reason,"requests":REQUESTS},ensure_ascii=False),encoding="utf8")
        return 3
    return 0
def merge():
    out=Path("nest-merged");out.mkdir(exist_ok=True)
    by={}
    for path in Path("downloaded").rglob("batch-*.jsonl"):
        for l in path.read_text(encoding="utf8").splitlines():
            if not l.strip():continue
            r=json.loads(l)
            if r["row"] in by:raise ValueError("duplicate source row")
            by[r["row"]]=r
    if not set(by)<=set(r["row"] for r in ROWS):raise ValueError("unknown source row")
    allrows=[by.get(r["row"],{"row":r["row"],"name":r["name"],"status":"not_attempted"}) for r in ROWS]
    counts=collections.Counter(r["status"] for r in allrows)
    ids=sorted({r["id"] for r in allrows if r["status"]=="confirmed"},key=int)
    full=len(by)==len(ROWS) and not counts["blocked"]
    name="Product-IDs.txt" if full else "Product-IDs-PARTIAL.txt"
    (out/name).write_text("".join(x+"\n" for x in ids),encoding="utf8")
    (out/"row-audit.json").write_text(json.dumps(allrows,ensure_ascii=False,indent=2),encoding="utf8")
    blockers=[]
    for p in Path("downloaded").rglob("blocked-*.json"):blockers.append(json.loads(p.read_text(encoding="utf8")))
    for p in Path("downloaded").rglob("preflight.json"):
        v=json.loads(p.read_text(encoding="utf8"))
        if v["status"]!="passed":blockers.append(v)
    summary={"source_rows":len(ROWS),"attempted_rows":len(by),"all_rows_searched":full,"confirmed_source_rows":counts["confirmed"],"confirmed_unique_ids":len(ids),"status_counts":dict(counts),"blockers":blockers,"source":"NestAPI search-digikala; no stock filter; identity matched using search results only; IDs only; no detail requests or asset downloads","limitation":"One relevance-ranked page per name; ambiguous matches excluded; no result is not proof of absence."}
    (out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf8")
    print("SUMMARY",json.dumps(summary,ensure_ascii=False),flush=True)
if __name__=="__main__":
    cmd=sys.argv[1]
    if cmd=="selftest":selftest()
    elif cmd=="preflight":sys.exit(preflight())
    elif cmd=="merge":merge()
    else:sys.exit(batch(int(cmd)))
