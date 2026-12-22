import json,re,io,hashlib,time,unicodedata,urllib.robotparser,urllib.request,os,sys
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
from playwright.sync_api import sync_playwright
from pack_batches import image_filename,is_multipack,validate_details,validate_jpeg,strip_urls
from zipfile import ZipFile,ZIP_DEFLATED
ids=Path("research-input/TIAMOIL-1826-DKP.txt").read_text(encoding="utf-8").splitlines()
assert len(ids)==len(set(ids))==1826 and all(re.fullmatch(r"[0-9]+",x) for x in ids)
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
    t=norm(title).translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩","01234567890123456789"))
    if re.search(r"(?:^|\s)(?:مجموعه|پک|کیت|ست)(?:\s|$)",t) or any(int(n)>=2 for n in re.findall(r"(?:بسته|پک)\s*(?:ی|ای)?\s*(\d+)\s*(?:عدد|تایی|تکه)",t)):return True
    if is_multipack({"title":title,"source_page_facts_unverified":{"specs":[[r["name"],r["value"]] for r in rows]}}):return True
    for r in rows:
        if re.search(r"تعداد\s*(?:در\s*)?(?:بسته\s*بندی|بسته|پک|قطعه|تکه)",norm(r["name"])):
            m=re.search(r"\d+",norm(r["value"]).translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩","01234567890123456789")))
            if m and int(m.group())>=2:return True
    return False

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
    assert state["input_sha256"]==input_sha,"Input changed; refuse unsafe resume"
    assert isinstance(state["done"],dict) and set(state["done"])<=set(ids)
    assert all(v in TERMINAL for v in state["done"].values())
    assert isinstance(state["seen"],dict)
    assert set(state["seen"].values())=={pid for pid,status in state["done"].items() if status=="PASS"}
    assert not state.get("blocked"),"Previous run encountered source access restriction; resolve authorization before any further extraction"

def output_more(value):
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8") as f:
        f.write("more="+("true" if value else "false")+"\n")

def seed_from_original(previous):
    report_path=previous/"individual-report.json"
    old=json.loads(report_path.read_text(encoding="utf-8"))
    assert old["requested"]==len(ids)
    rows=old["rows"]
    assert len({str(r["dkp"]) for r in rows})==len(rows)
    assert all(str(r["dkp"]) in rank_by_id and r["rank"]==rank_by_id[str(r["dkp"])] for r in rows)
    assert not any(r["status"]=="BLOCKED" for r in rows),"Source access restriction in original run"
    passed={str(r["dkp"]):r for r in rows if r["status"]=="PASS"}
    seen={}
    saved=set()
    zips=list(previous.rglob("*.zip"))
    for archive in zips:
        with ZipFile(archive) as z:
            assert z.testzip() is None
            expected=set()
            for name in z.namelist():
                m=re.fullmatch(r"DKP-(\d+)/product\.json",name)
                if not m:continue
                pid=m.group(1)
                assert pid in passed and pid not in saved
                image_name="DKP-"+pid+"/main.jpg"
                expected.update((name,image_name))
                d=json.loads(z.read(name))
                assert str(d["dkp"])==pid
                validate_details(d)
                raw=z.read(image_name)
                validate_jpeg(raw)
                assert hashlib.sha256(raw).hexdigest()==d["main_image_sha256"]==passed[pid]["main_sha256"]
                ident=identity_encode(identity_for(d))
                assert ident not in seen,"Duplicate identity in existing validated archive; resolve before resume"
                seen[ident]=pid
                saved.add(pid)
            assert len(z.namelist())==len(expected) and set(z.namelist())==expected
    assert saved==set(passed),"Prior report lists successful products without verified ZIP files"
    done={}
    for r in rows:
        pid=str(r["dkp"])
        status=r["status"]
        if status=="PASS" or status=="EXCLUDED_COLLECTION_OR_MULTIPACK":
            done[pid]=status
        elif status=="EXCLUDED_DUPLICATE" and str(r.get("duplicate_of")) in saved:
            done[pid]=status
    return {"input_sha256":input_sha,"done":done,"seen":seen,"blocked":False}

if len(sys.argv)>1 and sys.argv[1]=="prepare":
    previous=Path("previous")
    if (previous/"checkpoint.json").is_file():
        state=json.loads((previous/"checkpoint.json").read_text(encoding="utf-8"))
    else:
        state=seed_from_original(previous)
    validate_state(state)
    state["pending"]=[pid for pid in ids if pid not in state["done"]]
    write_json("prepared/checkpoint.json",state)
    output_more(bool(state["pending"]))
    print(f"RESUME verified completed={len(state['done'])} remaining={len(state['pending'])} successful={sum(v=='PASS' for v in state['done'].values())}",flush=True)
    sys.exit(0)

assert len(sys.argv)==3 and sys.argv[1]=="batch"
batch_number=int(sys.argv[2])
assert 1<=batch_number<=10
state=json.loads(Path("previous/checkpoint.json").read_text(encoding="utf-8"))
validate_state(state)
assert len(state["pending"])==len(set(state["pending"])) and set(state["pending"])<=set(ids)-set(state["done"])
batch_ids=state["pending"][:200]
assert 1<=len(batch_ids)<=200
observed_ids=[(rank_by_id[pid],pid) for pid in batch_ids]
deadline=time.monotonic()+55*60
seen=state["seen"]
failed_streak=0
source=Path("individual-products");source.mkdir()
out=Path("batch-output");out.mkdir()
report={"scope":"verified resume of user-supplied DKP IDs; live source pages only","batch":batch_number,"requested":len(batch_ids),"input_sha256":input_sha,"rows":[]}
records=[]

try:
    with urllib.request.urlopen("https://www.digikala.com/robots.txt",timeout=15) as f:
        text=f.read().decode()
    rp=urllib.robotparser.RobotFileParser();rp.parse(text.splitlines())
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
                row.update(status="PASS",specification_row_count=len(allrows),main_sha256=hashlib.sha256(raw).hexdigest())
            except PermissionError as e:
                row.update(status="BLOCKED",error=str(e));break
            except Exception as e:
                row.update(status="FAILED",error=str(e)[:250])
            finally:
                page.remove_listener("response",record)
                print(pid,row["status"],row.get("specification_row_count"),row.get("error"),flush=True)
                print(f"BATCH {batch_number} checked={len(report['rows'])}/{len(batch_ids)} successful={len(records)}",flush=True)
                failed_streak=failed_streak+1 if row["status"]=="FAILED" else 0
                time.sleep(3)
        browser.close()
    report["successful"]=len(records)
    report["complete"]=len(report["rows"])==len(batch_ids) and all(r["status"] in TERMINAL for r in report["rows"])
    if records:
        suffix="COMPLETE" if report["complete"] else "PARTIAL"
        path=out/f"TIAMOIL-batch-{batch_number:02d}-{len(records)}-products-{suffix}.zip"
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
# Never commit PASS progress until its actual ZIP has been verified.
if "error" in report or (records and not report.get("zip_file")):
    raise SystemExit("Batch could not produce a verified checkpoint; previous checkpoint remains unchanged")
for row in report["rows"]:
    if row["status"] in TERMINAL:
        state["done"][row["dkp"]]=row["status"]
state["blocked"]=any(row["status"]=="BLOCKED" for row in report["rows"])
state["pending"]=[pid for pid in ids if pid not in state["done"]]
state["last_batch"]=batch_number
state["last_batch_complete"]=report.get("complete",False)
if not state["blocked"]:
    validate_state(state)
write_json(out/"checkpoint.json",state)
output_more(bool(state["pending"]) and len(report["rows"])==len(batch_ids) and not report.get("stop_reason") and not state["blocked"])
print(f"CHECKPOINT completed={len(state['done'])}/{len(ids)} remaining={len(state['pending'])} batch_successful={len(records)}",flush=True)

