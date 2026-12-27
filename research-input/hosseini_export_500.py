import json,re,io,hashlib,time,unicodedata,urllib.robotparser,urllib.request,urllib.error,os,sys,base64
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
from playwright.sync_api import sync_playwright
from pack_batches import image_filename,is_multipack,validate_details,validate_jpeg,strip_urls
from zipfile import ZipFile,ZIP_DEFLATED
ids=Path("research-input/Dr-Hosseini-6028-Product-IDs-PARTIAL.txt").read_text(encoding="utf-8").splitlines()
assert len(ids)==len(set(ids))==6028 and all(re.fullmatch(r"[0-9]+",x) for x in ids)
input_sha=hashlib.sha256(("\n".join(ids)+"\n").encode()).hexdigest()
rank_by_id={pid:rank for rank,pid in enumerate(ids,1)}
TERMINAL={"PASS","EXCLUDED_COLLECTION_OR_MULTIPACK","EXCLUDED_DUPLICATE"}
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

def identity_for(data):
    rows=[r for section in data["specifications"] for r in section["rows"]]
    return (title_key(data["name_fa"]),tuple(sorted((key(r["name"]),key(r["value"])) for r in rows)))

def identity_encode(identity):
    return json.dumps(identity,ensure_ascii=False,separators=(",",":"))

def write_json(path,data):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    temp.replace(path)


def validate_state(state):
    assert state["input_sha256"]==input_sha,"Input changed"
    done=state["done"]
    failed=state["failed"]
    assert isinstance(done,dict) and isinstance(failed,dict)
    assert not set(done)&set(failed)
    assert (set(done)|set(failed))<=set(ids)
    assert all(v in TERMINAL for v in done.values())
    assert all(v["status"] in ("FAILED","BLOCKED") for v in failed.values())
    assert len(state["seen"])==sum(v=="PASS" for v in done.values())
    assert set(state["seen"].values())=={pid for pid,v in done.items() if v=="PASS"}
    assert len(state["carry_ids"])==len(set(state["carry_ids"]))
    assert set(state["carry_ids"])<={pid for pid,v in done.items() if v=="PASS"}
    assert len(state["carry_ids"])<500
    assert state["delivered"]+len(state["carry_ids"])==len(state["seen"])
    assert state["delivered"]>=0
    assert not state["blocked"],"Previous access restriction; stop without retrying"

def output_more(value):
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8") as f:
        f.write("more="+("true" if value else "false")+"\n")

def initial_state():
    return {"input_sha256":input_sha,"done":{},"failed":{},"seen":{},"blocked":False,"delivered":0,"carry_ids":[],"last_batch":0}

def verified_archive(path, expected_ids):
    expected_ids=list(expected_ids)
    with ZipFile(path) as z:
        expected={f"DKP-{pid}/{name}" for pid in expected_ids for name in ("main.jpg","product.json")}
        assert len(z.namelist())==len(expected) and set(z.namelist())==expected
        assert z.testzip() is None
        for pid in expected_ids:
            d=json.loads(z.read(f"DKP-{pid}/product.json"))
            assert str(d["dkp"])==pid and d["rank"]==rank_by_id[pid]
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
            name=f"Dr-Hosseini-products-{delivered+1:05d}-{delivered+len(part):05d}.zip"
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
        self.token=os.environ.get("HOSSEINI_PROGRESS_TOKEN")
        self.branch="raiti-hosseini-6028-export-20261227"
        assert os.environ.get("GITHUB_REPOSITORY")=="calibra-dev/keshavarz20-ops"
        assert os.environ.get("GITHUB_REF_NAME")==self.branch
        assert self.token
        run=os.environ["GITHUB_RUN_ID"]
        assert re.fullmatch(r"\d+",run)
        self.path="research-input/progress/hosseini-"+run+".json"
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
        payload.update(total=len(ids),last_update_utc=datetime.now(timezone.utc).isoformat(),run_id=os.environ["GITHUB_RUN_ID"])
        encoded=json.dumps(payload,ensure_ascii=False,indent=2).encode()
        body={"message":"Hosseini export progress batch "+str(payload.get("batch",0)),"content":base64.b64encode(encoded).decode(),"branch":self.branch}
        if self.sha:body["sha"]=self.sha
        request=urllib.request.Request(self.url,data=json.dumps(body).encode(),method="PUT",headers={**self.headers,"Content-Type":"application/json"})
        with urllib.request.urlopen(request,timeout=20) as f:
            self.sha=json.load(f)["content"]["sha"]
        self.last=time.monotonic()
        print("LIVE_PROGRESS "+json.dumps(payload,ensure_ascii=False),flush=True)

def summarize(state,batch,phase,rows=(),durable=None):
    counts=Counter(state["done"].values())
    errors=len(state["failed"])
    for r in rows:
        counts[r["status"]]+=1
    resolved=sum(counts[x] for x in TERMINAL)
    attempts=resolved+errors+counts["FAILED"]+counts["BLOCKED"]
    last=rows[-1] if rows else {}
    return {"batch":batch,"phase":phase,"checked_unique":attempts,"resolved":resolved,"successful":counts["PASS"],"excluded_multipack":counts["EXCLUDED_COLLECTION_OR_MULTIPACK"],"excluded_duplicate":counts["EXCLUDED_DUPLICATE"],"errors":errors+counts["FAILED"]+counts["BLOCKED"],"remaining_unchecked":len(ids)-attempts,"unresolved":len(ids)-resolved,"durable_successful":len(state["seen"]) if durable is None else durable,"delivery_products":state["delivered"],"current_dkp":last.get("dkp"),"current_title":last.get("title"),"current_status":last.get("status")}

if len(sys.argv)==3 and sys.argv[1]=="uploaded":
    batch_number=int(sys.argv[2])
    state=json.loads(Path("batch-output/checkpoint.json").read_text(encoding="utf-8"))
    report=json.loads(Path("batch-output/individual-report.json").read_text(encoding="utf-8"))
    payload=summarize(state,batch_number,"blocked" if state["blocked"] else ("finished" if report["all_resolved"] else ("stopped" if report.get("stop_reason") or batch_number==13 else "batch_uploaded")))
    payload["packages"]=report.get("delivery_packages",[])
    payload["stop_reason"]=report.get("stop_reason")
    Progress().publish(payload,force=True)
    sys.exit(0)

if len(sys.argv)==2 and sys.argv[1]=="selftest":
    validate_state(initial_state())
    assert [len(ids[i:i+500]) for i in range(0,len(ids),500)]==[500]*12+[28]
    assert title_key("کرم حجم 30 میلی لیتر")!=title_key("کرم حجم 50 میلی لیتر")
    # Test carry-over with synthetic JPEG and JSON, never as delivery data.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);prev=root/"prev";prev.mkdir();out=root/"out";out.mkdir()
        raw=root/"raw.zip";testids=ids[:501]
        buf=io.BytesIO();Image.new("RGB",(2,2),"white").save(buf,"JPEG");img=buf.getvalue()
        with ZipFile(raw,"w") as z:
            for pid in testids:
                d={"rank":rank_by_id[pid],"dkp":pid,"name_fa":"fixture "+pid,"introduction":"fixture","introduction_status":"fixture","specifications":[{"rows":[{"name":"size","value":"fixture"}]}],"specifications_status":"fixture","specification_row_count":1,"main_image_sha256":hashlib.sha256(img).hexdigest(),"main_image_filename":"main.jpg","gallery_image_count":0,"main_image_count":1}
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
batch_number=int(sys.argv[2])
assert 1<=batch_number<=13
previous=Path("previous")
state=initial_state() if batch_number==1 else json.loads((previous/"checkpoint.json").read_text(encoding="utf-8"))
validate_state(state)
assert state["last_batch"]==batch_number-1
assert set(state["done"])|set(state["failed"])==set(ids[:500*(batch_number-1)])
batch_ids=ids[500*(batch_number-1):500*batch_number]
observed_ids=[(rank_by_id[pid],pid) for pid in batch_ids]
deadline=time.monotonic()+145*60
seen=state["seen"].copy()
durable=len(seen)
failed_streak=0
source=Path("individual-products");source.mkdir()
out=Path("batch-output");out.mkdir()
report={"scope":"Dr Hosseini user-supplied DKP IDs; live source pages only","batch":batch_number,"requested":len(batch_ids),"input_sha256":input_sha,"rows":[]}
records=[]
progress=Progress()
progress.publish(summarize(state,batch_number,"starting"),force=True)

try:
    with urllib.request.urlopen("https://www.digikala.com/robots.txt",timeout=15) as f:
        text=f.read(1024*1024).decode()
        assert f.status==200 and urlsplit(f.geturl()).hostname=="www.digikala.com","robots.txt unavailable or unexpected host"
    rp=urllib.robotparser.RobotFileParser();rp.parse(text.splitlines())
    delay=max(3,rp.crawl_delay("*") or 0)
    request_rate=rp.request_rate("*")
    if request_rate and request_rate.requests:delay=max(delay,request_rate.seconds/request_rate.requests)
    with sync_playwright() as p:
        browser=p.chromium.launch()
        ctx=browser.new_context(locale="fa-IR",viewport={"width":1280,"height":900})
        page=ctx.new_page()
        for rank,pid in observed_ids:
            if time.monotonic()>deadline or failed_streak>=5:
                report["stop_reason"]="time budget or five consecutive source failures";break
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
                if not rp.can_fetch("*",src):raise PermissionError("Published product restriction")
                response=page.goto(src,wait_until="load",timeout=30000)
                row["http_status"]=response.status if response else None
                if response and response.status in (401,403,429,503):raise PermissionError(f"Source access restricted or unavailable: HTTP {response.status}")
                if not response or response.status!=200:raise ValueError(f"Invalid HTTP response: {row['http_status']}")
                target=urlsplit(page.url)
                if target.hostname!="www.digikala.com" or target.query or not re.match(r"^/product/dkp-"+pid+r"(?:/|$)",target.path) or not rp.can_fetch("*",page.url):
                    raise PermissionError("Unexpected or restricted product page")
                raw_title=page.locator("h1").first.inner_text(timeout=12000).strip()
                title=clean_title(raw_title)
                if not title:raise ValueError("Empty normalized product title")
                row.update(title=title,source_title=raw_title)
                if excluded(title,[]):row["status"]="EXCLUDED_COLLECTION_OR_MULTIPACK";continue
                info=page.evaluate("""() => {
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
                if not allrows:raise ValueError("No source specifications recovered")
                facts={"specs":[[r["name"],r["value"]] for r in allrows]}
                if excluded(title,allrows):row["status"]="EXCLUDED_COLLECTION_OR_MULTIPACK";continue
                identity=identity_encode((title_key(title),tuple(sorted((key(r["name"]),key(r["value"])) for r in allrows))))
                if identity in seen:
                    row.update(status="EXCLUDED_DUPLICATE",duplicate_of=seen[identity]);continue
                concise=[r for r in allrows if len(r["value"].split())<=12 and not re.search(r"سایر توضیحات|توضیحات",r["name"])]
                intro="این کالا با عنوان «"+title+"» عرضه شده است."
                if concise:intro+=" مشخصات اعلام‌شده شامل "+ "؛ ".join(r["name"]+": "+r["value"] for r in concise[:5])+" است."
                data={"rank":rank,"dkp":pid,"name_fa":title,"source_availability_status":"unavailable" if norm(raw_title).startswith("ناموجود") else "not_verified","brand":info["brands"][0] if len(info["brands"])==1 else None,
                      "introduction":intro,"introduction_status":"summary_of_source_specifications",
                      "specifications":specs,"specifications_status":"source_table_not_independently_verified",
                      "specification_row_count":len(allrows),"source_name":"دیجی‌کالا",
                      "source_date_utc":datetime.now(timezone.utc).isoformat(),
                      "additional_description":[r["value"] for r in allrows if "توضیحات" in r["name"]],
                      "listing_rank_status":"user_supplied_id_order","model":next((r["value"] for r in allrows if norm(r["name"]) in ("مدل","کد مدل","مدل کالا","شماره مدل")),None)}
                validate_details(data)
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
                folder=f"DKP-{pid}"
                dest=source/folder;dest.mkdir()
                (dest/"main.jpg").write_bytes(raw)
                data["main_image_sha256"]=hashlib.sha256(raw).hexdigest()
                data.update(main_image_count=1,gallery_image_count=0,main_image_filename="main.jpg")
                data=strip_urls(data)
                (dest/"product.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
                records.append({"dkp":pid,"folder":folder})
                seen[identity]=pid
                row.update(status="PASS",brand=data["brand"],specification_row_count=len(allrows),main_sha256=hashlib.sha256(raw).hexdigest())
            except PermissionError as e:
                row.update(status="BLOCKED",error=str(e));break
            except Exception as e:
                row.update(status="FAILED",error=str(e)[:250])
            finally:
                page.remove_listener("response",record)
                print(pid,row["status"],row.get("specification_row_count"),row.get("error"),flush=True)
                print(f"BATCH {batch_number} checked={len(report['rows'])}/{len(batch_ids)} successful={len(records)}",flush=True)
                failed_streak=failed_streak+1 if row["status"]=="FAILED" else 0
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
    if row["status"] in TERMINAL:state["done"][pid]=row["status"]
    else:state["failed"][pid]={k:row[k] for k in ("status","error","http_status") if k in row}
state["seen"]=seen
state["blocked"]=any(row["status"]=="BLOCKED" for row in report["rows"])
state["last_batch"]=batch_number
fully_checked=len(report["rows"])==len(batch_ids)
final=batch_number==13 and fully_checked and not state["blocked"] and not report.get("stop_reason")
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
output_more(fully_checked and not state["blocked"] and not report.get("stop_reason") and batch_number<13)
progress.publish({**summarize(state,batch_number,"packaged_pending_upload",durable=durable),"packages":report["delivery_packages"]},force=True)
print("CHECKPOINT "+json.dumps(summarize(state,batch_number,"packaged_pending_upload",durable=durable),ensure_ascii=False),flush=True)
