import json, re, sys, time, html, difflib
from pathlib import Path
from urllib.parse import quote, urljoin
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

ROOT = Path(__file__).resolve().parent
BASE = "https://www.digikala.com"
ROWS = json.loads((ROOT / "inventory.json").read_text(encoding="utf-8"))

def clean(s):
    s = re.sub(r"\[[^\]]*\]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

TRANSLATIONS = [
    ("creatine monohydrate", "کراتین مونوهیدرات"),
    ("whey protein isolate", "پروتئین وی ایزوله"),
    ("whey protein concentrate", "پروتئین وی کنسانتره"),
    ("whey protein", "پروتئین وی"),
    ("l-carnitine", "ال کارنیتین"),
    ("l-carnitin", "ال کارنیتین"),
    ("l-arginine", "ال آرژنین"),
    ("l-arginin", "ال آرژنین"),
    ("vitamin d3", "ویتامین D3"),
    ("vitamin c", "ویتامین C"),
    ("vitamin e", "ویتامین E"),
    ("vitamin b", "ویتامین B"),
    ("omega-3", "امگا 3"),
    ("zinc plus", "زینک پلاس"),
    ("magnesium", "منیزیم"),
    ("collagen", "کلاژن"),
    ("shampoo", "شامپو"),
    ("sunscreen", "ضد آفتاب"),
    ("moisturizing cream", "کرم مرطوب کننده"),
    ("toothbrush", "مسواک"),
    ("toothpaste", "خمیر دندان"),
    ("mouthwash", "دهانشویه"),
    ("pacifier", "پستانک"),
    ("nipple", "سرشیشه"),
    ("gainer", "گینر"),
    ("chocolate", "شکلات"),
    ("vanilla", "وانیل"),
    ("unflavoured", "بدون طعم"),
]

def queries(row):
    brand = clean(row["brand"])
    product = clean(row["product"])
    if "خوانا نیست" in brand or "نامشخص" in brand:
        brand = ""
    alias = re.search(r"\(([^)]*[\u0600-\u06ff][^)]*)\)", brand)
    latin = re.sub(r"\([^)]*\)", "", brand).strip()
    persian = alias.group(1).strip() if alias and len(alias.group(1)) < 45 else latin
    product = re.sub(r"\([^)]*(?:خوانا|تطبیق|ناخوانا|نامشخص)[^)]*\)", "", product)
    product = re.split(r"[؛;]|\s+\(برند|\s+\(نام", product)[0].strip()
    product = re.sub(r"(برند سازنده|نام دقیق|مدل دقیق|کاربری دقیق).*$", "", product).strip()
    # Long shelf descriptions are poor queries; preserve brand + first product/model phrase.
    lead = product.split("،")[0].strip()
    translated = lead
    for a,b in TRANSLATIONS:
        translated = re.sub(re.escape(a), b, translated, flags=re.I)
    options = [
        f"{persian} {translated}",
        f"{latin} {lead}",
        f"{persian} {product}",
    ]
    out = []
    for q in options:
        q = " ".join(q.strip().split())[:140]
        if q and q not in out:
            out.append(q)
    return out or [""]

def search_url(q):
    return BASE + "/search/?q=" + quote(q, safe="")

def norm(s):
    s = s.lower().replace("ي","ی").replace("ك","ک").translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
    return re.sub(r"[\W_]+", " ", s, flags=re.UNICODE).strip()

def title_score(title, q):
    a,b = norm(title), norm(q)
    x,y = set(a.split()), set(b.split())
    return round(100 * len(x & y) / max(1,len(y)), 1)

EXTRACT = """() => {
    const list=[];
    for (const a of document.querySelectorAll('a[href*="/product/dkp-"]')) {
        const h=a.querySelector('h2,h3,h4');
        const i=a.querySelector('img');
        const t=(h?.innerText || i?.alt || a.innerText || '').trim().replace(/\\s+/g,' ');
        if (!t || t.length<3) continue;
        list.push({href:a.href,title:t.slice(0,250),image:i?.currentSrc || i?.src || ''});
    }
    return list;
}"""

def visit(page,q):
    u=search_url(q)
    response=page.goto(u,wait_until="domcontentloaded",timeout=30000)
    if response and response.status in (403,429):
        return [],f"blocked_http_{response.status}",True
    try:
        page.wait_for_selector('a[href*="/product/dkp-"]',timeout=10000)
    except PWTimeout:
        pass
    body=page.locator("body").inner_text(timeout=5000)[:3500].lower()
    if any(v in body for v in ("access denied","verify you are human","attention required","too many requests","captcha")):
        return [],"blocked_or_challenge",True
    seen={}
    for c in page.evaluate(EXTRACT):
        m=re.search(r"/product/(dkp-\d+)(?:/|$)",c["href"])
        if not m or not c["href"].startswith(BASE+"/"):
            continue
        pid=m.group(1)
        if pid not in seen:
            img=c.get("image","")
            if not img.startswith("https://"):
                img=""
            seen[pid]={"id":pid,"url":urljoin(BASE,"/product/"+pid+"/"),"title":c["title"],"image":img,"text_overlap":title_score(c["title"],q)}
    return list(seen.values())[:6], "candidates_observed" if seen else "no_candidates_observed", False

def run_shard(shard,total):
    output=Path("pharmacy-out")
    output.mkdir(exist_ok=True)
    file=output/f"shard-{shard}.json"
    selected=[r for i,r in enumerate(ROWS) if i%total==shard]
    results=[]
    blocked=False
    errors=0
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        page=browser.new_page(locale="fa-IR")
        for r in selected:
            row=dict(r)
            qs=queries(row)
            row.update(query=qs[0],search_url=search_url(qs[0]),candidates=[],status="not_attempted")
            if blocked:
                row["status"]="not_attempted_after_block_or_errors"
            elif not qs[0]:
                row["status"]="insufficient_identification"
            else:
                try:
                    for q in qs[:2]:
                        found,status,stop=visit(page,q)
                        row.update(query=q,search_url=search_url(q),candidates=found,status=status)
                        if stop:
                            blocked=True
                        if found or stop:
                            break
                        time.sleep(1.0)
                    errors=0
                except Exception as e:
                    row["status"]="browser_error"
                    row["error"]=str(e)[:250]
                    errors+=1
                    if errors>=3:
                        blocked=True
                print(f"{r['id']} {row['status']} {len(row['candidates'])}",flush=True)
                time.sleep(0.7)
            results.append(row)
            file.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
        browser.close()
    print(f"Shard {shard}: {len(results)} rows, {sum(bool(r['candidates']) for r in results)} with observed candidates")

def merge():
    output=Path("pharmacy-combined")
    output.mkdir(exist_ok=True)
    found={}
    for f in Path("downloaded").rglob("shard-*.json"):
        for r in json.loads(f.read_text(encoding="utf-8")):
            found[r["id"]]=r
    data=[]
    for source in ROWS:
        r=found.get(source["id"],dict(source,status="not_attempted_missing_shard",candidates=[]))
        if not r.get("search_url"):
            q=queries(r)[0]
            r.update(query=q,search_url=search_url(q))
        data.append(r)
    (output/"results.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    n=sum(bool(r.get("candidates")) for r in data)
    links=set(c["url"] for r in data for c in r.get("candidates",[]))
    esc=lambda s:html.escape(str(s),quote=True)
    groups={}
    for r in data:
        groups.setdefault(r["category"],[]).append(r)
    out=['<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Pharmacy Digikala candidates</title><style>body{font-family:Tahoma,Arial,sans-serif;max-width:1180px;margin:24px auto;padding:0 12px;color:#182735;background:#f4f7fa}article,header{background:white;border:1px solid #dce5ed;border-radius:12px;padding:14px;margin:10px 0}a{color:#075ca1}small{color:#596b7d}img{width:64px;height:64px;object-fit:contain;vertical-align:middle;margin:5px}li{margin:8px 0}input{padding:10px;width:95%;border:1px solid #b5c5d5;border-radius:8px}h2{font-size:17px}</style>']
    out.append(f'<header><h1>فهرست تطبیق دیجی‌کالا</h1><p>648 ردیف؛ {n} ردیف دارای نتیجه مشاهده‌شده؛ {len(links)} لینک نامزد یکتا.</p><p>هیچ نامزدی بدون تطبیق دقیق تصویر، برند، مدل و دوز، محصول قطعی محسوب نمی‌شود. نتیجه جست‌وجو به معنی موجودی یا تأیید صفحه اختصاصی نیست.</p><input id="filter" placeholder="جست‌وجوی نام یا برند..."></header>')
    md=["# Pharmacy candidate lookup",f"Source rows: {len(data)}; rows with observed candidate links: {n}; unique candidate URLs: {len(links)}.","All links are candidates, not image-confirmed matches. Search links are fallbacks."]
    txt=["ID\tStatus\tBrand\tProduct\tSource photos\tSearch URL\tObserved candidate URL"]
    for cat,rs in groups.items():
        out.append(f'<section><h2>{esc(cat)} ({len(rs)})</h2>')
        md.append(f"\n## {cat} ({len(rs)})")
        for r in rs:
            out.append(f'<article><b>{esc(r["id"])} — {esc(r["brand"])} | {esc(r["product"])}</b><p><small>عکس مرجع: {esc(r["photos"])} | {esc(r["status"])}</small></p><a target="_blank" rel="noopener" href="{esc(r["search_url"])}">جست‌وجو در دیجی‌کالا</a>')
            cs=r.get("candidates",[])
            if cs:
                out.append('<ul>')
                for c in cs:
                    im=f'<img loading="lazy" src="{esc(c["image"])}" alt="">' if c.get("image") else ""
                    out.append(f'<li>{im}<a target="_blank" rel="noopener" href="{esc(c["url"])}">{esc(c["title"])}</a></li>')
                out.append('</ul>')
            out.append('</article>')
            label=(r["brand"]+" "+r["product"]).replace("[","(").replace("]",")").replace("|","/")
            direct=" · ".join(f"[{c['id']}]({c['url']})" for c in cs)
            md.append(f"- {r['id']} {label}: {direct or '—'} · [Search]({r['search_url']})")
            for c in cs or [{"url":""}]:
                txt.append("\t".join(str(v).replace("\t"," ").replace("\n"," ") for v in [r["id"],r["status"],r["brand"],r["product"],r["photos"],r["search_url"],c["url"]]))
        out.append('</section>')
    out.append('<script>document.getElementById("filter").addEventListener("input",e=>{let q=e.target.value.toLowerCase();document.querySelectorAll("article").forEach(a=>a.hidden=!a.textContent.toLowerCase().includes(q))});</script></html>')
    (output/"index.html").write_text("\n".join(out),encoding="utf-8")
    (output/"links.tsv").write_text("\n".join(txt),encoding="utf-8-sig")
    (output/"summary.md").write_text("\n".join(md),encoding="utf-8")
    print(f"TOTAL rows={len(data)} candidate_rows={n} unique_links={len(links)}")

if __name__=="__main__":
    assert len(ROWS)==648 and len({r["id"] for r in ROWS})==648
    if sys.argv[1]=="merge":
        merge()
    else:
        run_shard(int(sys.argv[1]),int(sys.argv[2]))
