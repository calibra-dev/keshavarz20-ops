#!/usr/bin/env python3
import json, os, sys, html, base64, urllib.request, urllib.error, re, time

BASE=os.environ.get('WP_BASE_URL','https://keshavarz20.com').rstrip('/')
USER=os.environ.get('WP_USERNAME','')
PASS=os.environ.get('WP_APP_PASSWORD','')
BRIDGE=BASE+'/wp-json/keshavarz20-ops/v1/execute'
GUIDE=BASE+'/category/knowledge-center/irrigation-equipment-guide/'
TODAY='۱۱ شهریور ۱۴۰۵'

CSS='''<style>.keshavarz20-product{direction:rtl;text-align:right;font-family:inherit;line-height:2;color:#26352d;--g:#176b3a;--l:#dbe8df;--s:#f7fbf8;--b:#2d6783;--o:#c78b22}.keshavarz20-product *{box-sizing:border-box}.keshavarz20-product h2{font-size:24px;color:var(--g);margin:34px 0 14px;border-right:5px solid #5d9a68;padding-right:12px}.keshavarz20-product h3{font-size:18px;color:#315d3b;margin:22px 0 10px}.keshavarz20-product p{margin:0 0 14px}.keshavarz20-product .hero{background:linear-gradient(135deg,#eef8f1,#fff9e9);border:1px solid var(--l);border-radius:22px;padding:24px;margin:8px 0 24px}.keshavarz20-product .chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}.keshavarz20-product .chip{background:#fff;border:1px solid var(--l);border-radius:999px;padding:5px 11px;font-size:13px}.keshavarz20-product .grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:14px 0}.keshavarz20-product .card{border:1px solid var(--l);background:#fff;border-radius:15px;padding:16px}.keshavarz20-product .note{background:#eef7fb;border-right:5px solid var(--b);border-radius:13px;padding:15px;margin:17px 0}.keshavarz20-product .warn{background:#fff6e5;border-right:5px solid var(--o);border-radius:13px;padding:15px;margin:17px 0}.keshavarz20-product ul,.keshavarz20-product ol{padding-right:22px}.keshavarz20-product li{margin:5px 0}.keshavarz20-product details{border:1px solid var(--l);border-radius:12px;padding:12px 14px;margin:9px 0;background:#fff}.keshavarz20-product summary{cursor:pointer;font-weight:800;color:#284f31}.keshavarz20-product details p{margin:9px 0 0}.keshavarz20-product a{color:#176b3a;font-weight:700}.keshavarz20-product .related{background:var(--s);border:1px solid var(--l);border-radius:16px;padding:17px}.keshavarz20-product .method{font-size:13px;color:#5d6961;background:#f4f7f5;border-radius:12px;padding:13px 15px;margin-top:22px}.keshavarz20-product .table-wrap{overflow-x:auto;border:1px solid var(--l);border-radius:14px}.keshavarz20-product table{width:100%;min-width:620px;border-collapse:collapse}.keshavarz20-product th,.keshavarz20-product td{padding:12px;border-bottom:1px solid #e7eee8;text-align:right}.keshavarz20-product th{background:#eef7f0}@media(max-width:760px){.keshavarz20-product .grid{grid-template-columns:1fr}.keshavarz20-product h2{font-size:21px}.keshavarz20-product .hero{padding:18px}}</style>'''

def get_json(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Keshavarz20Ops/1.0'})
    with urllib.request.urlopen(req,timeout=30) as r:
        return json.loads(r.read().decode('utf-8'))

def bridge(payload):
    raw=json.dumps(payload,ensure_ascii=False).encode('utf-8')
    auth=base64.b64encode((USER+':'+PASS).encode()).decode()
    req=urllib.request.Request(BRIDGE,data=raw,method='POST',headers={'Content-Type':'application/json','Authorization':'Basic '+auth,'User-Agent':'Keshavarz20Ops/1.0'})
    try:
        with urllib.request.urlopen(req,timeout=90) as r:
            body=r.read().decode('utf-8','replace')
            return r.status,json.loads(body)
    except urllib.error.HTTPError as e:
        body=e.read().decode('utf-8','replace')
        try: obj=json.loads(body)
        except: obj={'raw':body}
        return e.code,obj

def esc(s): return html.escape(str(s),quote=True)

def term_link(term_id):
    try: return get_json(BASE+f'/wp-json/wp/v2/product_cat/{term_id}')['link']
    except Exception: return BASE+'/shop/'

def product_card(pid):
    p=get_json(BASE+f'/wp-json/wc/store/v1/products/{pid}')
    return {'id':pid,'name':p['name'],'url':p['permalink'],'image_id':(p.get('images') or [{}])[0].get('id')}

def related_html(ids):
    out=[]; cards=[]
    for pid in ids:
        try:
            c=product_card(pid); cards.append(c)
            out.append(f'<li><a href="{esc(c["url"])}">{esc(c["name"])}</a></li>')
        except Exception as e:
            pass
    return ''.join(out),cards

def details(qas):
    assert len(qas)==15
    return ''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q,a in qas)

def common_related(spec):
    rel,cards=related_html(spec.get('related_ids',[]))
    cat=term_link(spec['category_id'])
    return f'''<h2>لینک‌های مرتبط برای انتخاب کامل‌تر</h2><div class="related"><p>برای دیدن گزینه‌های بیشتر، <a href="{esc(cat)}">دسته مرتبط این محصول</a> و <a href="{esc(GUIDE)}">راهنماهای آبیاری و تجهیزات کشاورز بیست</a> را بررسی کنید.</p><h3>محصولات پیشنهادی مرتبط</h3><ul>{rel}</ul></div>''',cards

def sprinkler(spec):
    title=spec['title']; mode=spec['mode']; variant=spec['variant']; vispar=spec.get('vispar',False)
    area='بخش‌های میانی زمین که به پوشش پیرامونی نیاز دارند' if mode=='تمام‌دور' else 'حاشیه‌ها، گوشه‌ها و نقاطی که باید مرز پاشش کنترل شود'
    brand=('ویسپار نام تجاری شرکت پایا بسپار آریا است. منبع رسمی ویسپار برای برخی مدل‌های آبپاش اطلاعات اختصاصی منتشر می‌کند، اما مشخصات یک مدل به مدل دیگر تعمیم داده نشده است.' if vispar else 'عنوان «پایا» از داده فعلی همین محصول گرفته شده است. کاتالوگ رسمی قابل تطبیق با همین مدل برای اعداد فشار، دبی و شعاع پیدا نشد؛ بنابراین اعداد قدیمیِ تأییدنشده حذف شده‌اند.')
    qas=[
    (f'{title} بیشتر برای کجای زمین مناسب است؟',f'به‌دلیل عملکرد {mode}، این مدل بیشتر برای {area} قابل بررسی است. جانمایی نهایی به فشار، دبی، باد و آرایش شبکه بستگی دارد.'),
    ('آیا سایز ورودی به‌تنهایی برای انتخاب کافی است؟','خیر. سایز اتصال فقط سازگاری مکانیکی را نشان می‌دهد؛ دبی، فشار، نازل و فاصله نصب نیز باید با شبکه هماهنگ باشند.'),
    ('فشار کم چه اثری دارد؟','می‌تواند برد، خردشدن قطرات و یکنواختی پاشش را تغییر دهد. فشار مناسب باید برای همین مدل تعیین یا در مزرعه اندازه‌گیری شود.'),
    ('فشار زیاد چه مشکلی ایجاد می‌کند؟','فشار بیش از محدوده مناسب می‌تواند الگوی پاشش و استهلاک قطعات را نامطلوب کند. تنظیم فشار باید بر اساس مشخصات مدل و تست شبکه باشد.'),
    ('فاصله بین آبپاش‌ها چطور تعیین می‌شود؟','با برد واقعی در فشار کاری، باد و مقدار همپوشانی. قرار دادن فاصله مساوی با شعاع اسمی، بدون بررسی همپوشانی، روش قابل اتکایی نیست.'),
    ('آیا برای منطقه بادخیز مناسب است؟','ممکن است قابل استفاده باشد، اما باد روی یکنواختی اثر مستقیم دارد. در زمین بادخیز معمولاً زمان آبیاری و فاصله نصب باید محافظه‌کارانه‌تر انتخاب شود.'),
    ('برای نصب چه اقلامی لازم است؟','بسته به شبکه، رایزر یا پایه، اتصال متناسب، شیر کنترل و لوله انتقال لازم است. کیفیت آب نیز تعیین می‌کند فیلتراسیون چه اهمیتی دارد.'),
    ('آیا فیلتر لازم است؟','اگر آب شن، رسوب یا ذرات معلق دارد، فیلتر مناسب می‌تواند ریسک گرفتگی نازل و اختلال در پاشش را کاهش دهد.'),
    ('چرا آبپاش نمی‌چرخد یا درست تنظیم نمی‌شود؟','کمبود فشار، گرفتگی نازل، فرسودگی واشر یا اشکال مکانیزم چرخش از علت‌های رایج است. بررسی از فشار و تمیزی نازل شروع شود.'),
    ('برای بازکردن گرفتگی نازل از سیم استفاده کنیم؟','خیر؛ جسم سخت می‌تواند دهانه نازل را خراش دهد یا قطر آن را تغییر دهد. تمیزکاری با روش غیرآسیب‌زا انجام شود.'),
    ('تمام‌دور و تنظیمی چه تفاوتی دارند؟','تمام‌دور اطراف نقطه نصب را پوشش می‌دهد؛ تنظیمی برای کنترل محدوده در لبه‌ها و گوشه‌ها مناسب‌تر است.'),
    ('آیا آبپاش هم‌سایز را می‌توان بدون محاسبه جایگزین کرد؟','خیر. دو آبپاش با رزوه مشابه ممکن است دبی و نیاز فشاری متفاوت داشته باشند و تعویض بدون محاسبه توازن شبکه را به‌هم بزند.'),
    ('برای سفارش چند آبپاش چه اطلاعاتی بدهیم؟','ابعاد زمین، فشار و دبی منبع، قطر لوله، تعداد آبپاش هم‌زمان، نوع کشت، شرایط باد و فاصله مدنظر را اعلام کنید.'),
    ('چه زمانی مدل تنظیمی را به تمام‌دور ترجیح دهیم؟','وقتی آب نباید از مرز زمین، کنار جاده یا ساختمان خارج شود و لازم است زاویه پاشش محدود شود.'),
    ('قبل از ثبت سفارش چه چیزی را کنترل کنیم؟',f'نام دقیق محصول، {variant}، حالت {mode}، نوع اتصال و اقلام نصب را کنترل کنید. قیمت و موجودی همان لحظه در صفحه خرید ملاک است.')]
    rel,cards=common_related(spec)
    body=f'''<article class="keshavarz20-product" dir="rtl">{CSS}<section class="hero"><strong>راهنمای انتخاب آبپاش برای مزرعه و باغ</strong><p><strong>{esc(title)}</strong> یک آبپاش {('پلیمری برند ویسپار' if vispar else 'آلومینیومی')} با عملکرد <strong>{esc(mode)}</strong> است. مشخصه قطعی این مدل در فروشگاه <strong>{esc(variant)}</strong> است. انتخاب درست باید از فشار و دبی واقعی خط، نوع نازل، فاصله، باد و ارتفاع نصب شروع شود.</p><div class="chips"><span class="chip">{esc(mode)}</span><span class="chip">{esc(variant)}</span><span class="chip">آبیاری بارانی</span><span class="chip">بدون عدد فنی حدسی</span></div></section>
<h2>خلاصه تصمیم خرید</h2><p>این مدل زمانی مناسب‌تر است که محل نصب شما با کاربرد {esc(mode)} هم‌خوان باشد. برای {esc(area)} قابل بررسی است؛ اما تعداد آبپاش‌های هم‌زمان و فاصله نهایی بدون دانستن فشار و دبی واقعی شبکه نباید قطعی شود.</p><div class="note"><strong>سطح اطمینان مشخصات:</strong> {esc(brand)}</div>
<h2>مشخصات قابل اتکا</h2><div class="table-wrap"><table><tr><th>مشخصه</th><th>وضعیت</th></tr><tr><td>نام محصول</td><td>{esc(title)}</td></tr><tr><td>نوع پاشش</td><td>{esc(mode)}</td></tr><tr><td>مشخصه مدل</td><td>{esc(variant)}</td></tr><tr><td>کاربرد</td><td>بررسی برای سیستم‌های آبیاری بارانی در صورت تطابق هیدرولیکی</td></tr><tr><td>فشار، دبی و شعاع</td><td>فقط بر اساس دیتاشیت همین مدل یا اندازه‌گیری شبکه نهایی شود</td></tr></table></div>
<h2>چک‌لیست انتخاب قبل از خرید</h2><ul><li>فشار را در محل آبپاش، نه فقط کنار پمپ، بررسی کنید.</li><li>دبی منبع را با مجموع مصرف آبپاش‌های هم‌زمان تطبیق دهید.</li><li>سایز و نوع رایزر و رزوه/اتصال را کنترل کنید.</li><li>در زمین بادخیز، همپوشانی و زمان آبیاری را جدی بگیرید.</li><li>اگر آب ذرات معلق دارد، فیلتراسیون را قبل از نازل بررسی کنید.</li></ul>
<h2>نصب و راه‌اندازی بدون دوباره‌کاری</h2><ol><li>خط را قبل از نصب نهایی شست‌وشو دهید.</li><li>آب‌بندی اتصال را بدون فشار مکانیکی نامتعارف انجام دهید.</li><li>سیستم را مرحله‌ای تحت فشار قرار دهید.</li><li>چرخش یا تنظیم زاویه، نشتی و شکل پاشش را در چند نقطه بررسی کنید.</li><li>فاصله نهایی را پس از دیدن همپوشانی واقعی آبپاش‌های مجاور تثبیت کنید.</li></ol><div class="warn"><strong>اشتباه رایج:</strong> انتخاب آبپاش فقط از روی «برد» یا سایز رزوه. سازگاری هیدرولیکی مهم‌تر از مشابه‌بودن ظاهر یا اتصال است.</div>{rel}
<h2>۱۵ سؤال مهم درباره {esc(title)}</h2>{details(qas)}<div class="method"><strong>روش تدوین:</strong> داده فعلی فروشگاه، ساختار دسته آبیاری بارانی، منابع رسمی در دسترس ویسپار و منابع تخصصی آبیاری بررسی شد. مشخصات عددی که به همین مدل قابل تطبیق نبودند حذف شدند. تاریخ بازبینی: {TODAY}.</div></article>'''
    excerpt=f'<div dir="rtl"><p><strong>{esc(title)}</strong>؛ آبپاش {esc(mode)} با {esc(variant)}. قبل از خرید، فشار و دبی واقعی خط، رایزر، فاصله نصب و شرایط باد را با طراحی شبکه تطبیق دهید.</p></div>'
    return body,excerpt,cards

def wrench(spec):
    title=spec['title']; rng=spec['range']
    qas=[
    ('این آچار برای چه کاری است؟','برای گرفتن و باز یا بسته‌کردن مهره اتصالات پیچی پلی‌اتیلن در بازه درج‌شده محصول استفاده می‌شود.'),
    ('بازه سایز این مدل چیست؟',f'بازه ثبت‌شده برای این مدل {rng} است؛ قبل از خرید قطر اتصال واقعی خود را کنترل کنید.'),
    ('آیا برای خود لوله پلی‌اتیلن هم استفاده می‌شود؟','هدف اصلی گرفتن مهره و بدنه اتصال است. واردکردن فشار نامناسب به خود لوله می‌تواند به سطح یا شکل آن آسیب بزند.'),
    ('چرا آچار مخصوص اتصال بهتر از ابزار نامتناسب است؟','فک و فرم مناسب‌تر می‌تواند گرفتن مهره را کنترل‌شده‌تر کند و ریسک لغزش یا آسیب سطح اتصال را کاهش دهد.'),
    ('آیا می‌توان مهره را هرچقدر محکم کرد؟','خیر. سفت‌کردن بیش از حد می‌تواند به رزوه، مهره یا اجزای آب‌بندی فشار اضافی وارد کند. هدف رسیدن به آب‌بندی صحیح است، نه بیشترین گشتاور.'),
    ('قبل از سفت‌کردن اتصال چه چیزی بررسی شود؟','تمیزی انتهای لوله، ترتیب صحیح قطعات، نشستن اورینگ و هم‌راستایی لوله با اتصال بررسی شود.'),
    ('اگر اتصال نشتی داشت اول آچار را بیشتر سفت کنیم؟','نه لزوماً. ابتدا اورینگ، نشستن لوله، ترک یا آسیب مهره و هم‌محوری بررسی شود؛ سفت‌کردن کورکورانه ممکن است مشکل را بیشتر کند.'),
    ('آیا یک آچار برای همه سایزها کافی است؟','خیر. هر مدل دامنه کارگیر مشخصی دارد و برای سایز خارج از محدوده باید ابزار متناسب استفاده شود.'),
    ('برای اتصالات زانو و سه‌راه هم کاربرد دارد؟','اگر مهره اتصال داخل محدوده کارگیر آچار باشد، برای باز و بسته‌کردن بسیاری از اتصالات پیچی مانند زانو، رابط و سه‌راه قابل استفاده است.'),
    ('برای اتصال فلنج‌دار هم استفاده می‌شود؟','برای بخش مهره فشاری اتصال، در صورت تطابق سایز کارگیر، قابل استفاده است؛ پیچ‌های فلنج ابزار مناسب خود را می‌خواهند.'),
    ('چطور عمر ابزار را بیشتر کنیم؟','بعد از کار گل و رطوبت را پاک کنید، ابزار را خشک نگه دارید و از آن به‌عنوان چکش یا اهرم خارج از کاربرد طراحی‌شده استفاده نکنید.'),
    ('آیا برای بازکردن اتصال قدیمی مناسب است؟','قابل بررسی است؛ اما اتصال فرسوده یا شکننده باید با فشار تدریجی باز شود تا مهره یا بدنه نشکند.'),
    ('کدام مدل آچار را انتخاب کنم؟',f'اگر قطر مهره‌های شما داخل {rng} است این مدل را بررسی کنید؛ برای قطرهای خارج از این بازه مدل دیگر لازم است.'),
    ('در نصب جدید چه زمانی از آچار استفاده کنیم؟','پس از جاگذاری صحیح تمام اجزای اتصال و بستن اولیه با دست، برای تکمیل سفت‌کردن کنترل‌شده از ابزار مناسب استفاده می‌شود.'),
    ('قبل از خرید چه چیزی را اندازه بگیریم؟','سایز واقعی اتصالات موجود در پروژه و بزرگ‌ترین و کوچک‌ترین مهره‌ای که قرار است باز و بسته شود را مشخص کنید.')]
    rel,cards=common_related(spec)
    body=f'''<article class="keshavarz20-product" dir="rtl">{CSS}<section class="hero"><strong>ابزار نصب اتصالات پلی‌اتیلن</strong><p><strong>{esc(title)}</strong> برای باز و بسته‌کردن کنترل‌شده مهره اتصالات پیچی پلی‌اتیلن در بازه <strong>{esc(rng)}</strong> استفاده می‌شود. ارزش این ابزار زمانی مشخص می‌شود که به‌جای فشار نامتناسب با انبردست یا آچار لوله‌گیر، مهره اتصال با ابزار متناسب گرفته شود.</p><div class="chips"><span class="chip">{esc(rng)}</span><span class="chip">اتصالات پیچی پلی‌اتیلن</span><span class="chip">نصب و تعمیر</span></div></section>
<h2>این آچار برای چه کسی مناسب است؟</h2><p>برای نصاب آبیاری، تعمیرکار شبکه پلی‌اتیلن و کشاورزی که مرتب با اتصالات پیچی سروکار دارد. پیش از سفارش، بازه سایز روی عنوان محصول را با مهره اتصالات پروژه تطبیق دهید.</p>
<h2>روش استفاده بدون آسیب به اتصال</h2><ol><li>اتصال را تمیز و هم‌راستا کنید.</li><li>اورینگ و اجزای داخلی را در جای صحیح بنشانید.</li><li>مهره را ابتدا با دست ببندید.</li><li>آچار را روی سطح مناسب مهره قرار دهید و نیرو را تدریجی وارد کنید.</li><li>پس از راه‌اندازی، نشتی را بررسی کنید؛ سفت‌کردن بیشتر تنها راه رفع نشتی نیست.</li></ol><div class="warn"><strong>نکته:</strong> گشتاور بیش از نیاز می‌تواند به مهره، رزوه یا آب‌بندی آسیب بزند. ابزار مناسب جای مونتاژ صحیح اتصال را نمی‌گیرد.</div>{rel}
<h2>۱۵ سؤال مهم درباره {esc(title)}</h2>{details(qas)}<div class="method"><strong>روش تدوین:</strong> کاربرد ابزار با منابع تخصصی اتصالات پلی‌اتیلن و نمونه‌های بازار تطبیق داده شد؛ جنس یا ظرفیت مکانیکی این مدل بدون مدرک سازنده ادعا نشده است. تاریخ بازبینی: {TODAY}.</div></article>'''
    excerpt=f'<div dir="rtl"><p><strong>{esc(title)}</strong> برای باز و بسته‌کردن مهره اتصالات پیچی پلی‌اتیلن در بازه {esc(rng)} است. قبل از خرید، سایز واقعی اتصالات پروژه را با دامنه کارگیر ابزار تطبیق دهید.</p></div>'
    return body,excerpt,cards

def pe_elbow(spec):
    title=spec['title']; size=spec['size']; inch=spec['inch']
    qas=[
    ('زانو مساوی پلی‌اتیلن چه کاری انجام می‌دهد؟','دو لوله هم‌سایز را به یکدیگر متصل می‌کند و مسیر لوله‌کشی را حدود ۹۰ درجه تغییر می‌دهد.'),
    ('چرا به آن «مساوی» می‌گویند؟',f'چون دو سمت اتصال برای لوله با قطر یکسان، در این محصول {size} میلی‌متر، در نظر گرفته شده‌اند.'),
    ('سایز این محصول چیست؟',f'سایز درج‌شده {size} میلی‌متر است'+(f' که در عنوان فروشگاه معادل {inch} اینچ آمده است.' if inch else '.')),
    ('آیا برای لوله با سایز دیگر مناسب است؟','خیر. زانو مساوی باید با قطر خارجی لوله سازگار باشد؛ برای دو سایز متفاوت باید اتصال تبدیلی متناسب انتخاب شود.'),
    ('آیا برای تغییر مسیر با خم‌کردن خود لوله بهتر است یا زانو؟','وقتی شعاع خم مجاز لوله اجازه تغییر مسیر موردنظر را نمی‌دهد یا مسیر باید جمع‌وجور باشد، زانو راه‌حل قابل بررسی است. تعداد زانوها نیز باید در محاسبات افت فشار دیده شود.'),
    ('قبل از بستن مهره چه چیزی مهم است؟','برش صاف لوله، تمیزی سطح، ترتیب درست قطعات، سالم‌بودن اورینگ و ورود کافی لوله به اتصال اهمیت دارد.'),
    ('نشتی بعد از نصب از چه چیزهایی می‌تواند باشد؟','اورینگ جابه‌جا یا آسیب‌دیده، کثیفی، برش بد لوله، ورود ناکافی لوله، ترک مهره یا سفت‌کردن نامناسب از علت‌های رایج‌اند.'),
    ('آیا نوار تفلون روی قسمت فشاری لازم است؟','خیر؛ آب‌بندی بخش فشاری با اجزای خود اتصال انجام می‌شود. تفلون مربوط به اتصال رزوه‌ای است و در زانوی مساوی دو سر فشاری کاربرد اصلی ندارد.'),
    ('برای سفت‌کردن چه ابزاری استفاده کنیم؟','در سایزهای بزرگ‌تر استفاده از آچار مخصوص اتصالات پلی‌اتیلن می‌تواند گرفتن مهره را کنترل‌شده‌تر کند. از ابزار آسیب‌زننده به سطح مهره پرهیز شود.'),
    ('آیا می‌شود اتصال را دوباره باز و بسته کرد؟','اتصالات پیچی اصولاً قابلیت بازشدن دارند، اما قبل از نصب مجدد باید اورینگ، مهره و قطعات داخلی از نظر فرسودگی یا آسیب بررسی شوند.'),
    ('این اتصال برای آبیاری مناسب است؟','برای شبکه‌های انتقال آب و آبیاری با لوله پلی‌اتیلن قابل بررسی است؛ کلاس فشار کل سیستم باید با طراحی پروژه هماهنگ باشد.'),
    ('وجود زانو روی افت فشار اثر دارد؟','هر تغییر مسیر افت موضعی ایجاد می‌کند. در شبکه‌های حساس یا طولانی، تعداد زانوها در محاسبات هیدرولیکی لحاظ شود.'),
    ('اگر لوله کمی بیضی شده باشد چه کنیم؟','ابتدا سر لوله اصلاح و برش تمیز انجام شود. مجبورکردن لوله تغییرشکل‌یافته داخل اتصال می‌تواند آب‌بندی را ضعیف کند.'),
    ('محصول مکمل این زانو چیست؟','لوله پلی‌اتیلن هم‌سایز، آچار اتصال متناسب، رابط یا سه‌راه موردنیاز مسیر و شیر کنترل از اقلامی هستند که بسته به پروژه بررسی می‌شوند.'),
    ('قبل از سفارش چه چیزی را کنترل کنیم؟',f'قطر خارجی لوله را با {size} میلی‌متر تطبیق دهید، مسیر ۹۰ درجه را تأیید کنید و تعداد اتصالات و ابزار نصب موردنیاز را یکجا محاسبه کنید.')]
    rel,cards=common_related(spec)
    body=f'''<article class="keshavarz20-product" dir="rtl">{CSS}<section class="hero"><strong>اتصال تغییر مسیر در شبکه پلی‌اتیلن</strong><p><strong>{esc(title)}</strong> برای اتصال دو لوله پلی‌اتیلن هم‌سایز و ایجاد تغییر مسیر ۹۰ درجه استفاده می‌شود. سایز قطعی این صفحه <strong>{esc(size)} میلی‌متر</strong>{(' / '+esc(inch)+' اینچ' if inch else '')} است. فشار کاری یا جنس دقیق اجزای این مدل بدون دیتاشیت خود محصول حدس زده نشده است.</p><div class="chips"><span class="chip">زانو مساوی</span><span class="chip">{esc(size)} میلی‌متر</span><span class="chip">تغییر مسیر ۹۰ درجه</span><span class="chip">اتصال پیچی پلی‌اتیلن</span></div></section>
<h2>خلاصه انتخاب</h2><p>اگر دو لوله هم‌قطر دارید و مسیر باید با زاویه ۹۰ درجه تغییر کند، این سایز قابل بررسی است. اگر دو لوله قطر متفاوت دارند یا یک سمت باید رزوه‌ای باشد، به‌جای زانو مساوی باید نوع تبدیلی، نر یا ماده مناسب انتخاب شود.</p>
<h2>نصب مرحله‌به‌مرحله</h2><ol><li>لوله را عمود و تمیز برش دهید.</li><li>مهره و اجزای داخلی را با ترتیب صحیح روی لوله قرار دهید.</li><li>اورینگ را تمیز و سالم نگه دارید.</li><li>لوله را تا محل لازم داخل بدنه اتصال ببرید.</li><li>مهره را ابتدا با دست و سپس در صورت نیاز با آچار مناسب، کنترل‌شده سفت کنید.</li><li>شبکه را تحت فشار قرار دهید و نشتی را بررسی کنید.</li></ol><div class="warn"><strong>اشتباه رایج:</strong> رفع هر نشتی با سفت‌کردن بیشتر. اگر اورینگ درست ننشسته یا لوله کج وارد شده باشد، فشار بیشتر روی مهره راه‌حل اصولی نیست.</div>{rel}
<h2>۱۵ سؤال مهم درباره {esc(title)}</h2>{details(qas)}<div class="method"><strong>روش تدوین:</strong> عملکرد زانو مساوی با منابع تخصصی اتصالات پیچی پلی‌اتیلن تطبیق داده شد. سایز از خود محصول گرفته شده و فشار، متریال دقیق و استانداردهایی که برای همین مدل مدرک نداشتند درج نشدند. تاریخ بازبینی: {TODAY}.</div></article>'''
    excerpt=f'<div dir="rtl"><p><strong>{esc(title)}</strong> برای اتصال دو لوله پلی‌اتیلن {esc(size)} میلی‌متری و تغییر مسیر ۹۰ درجه است. برش صاف لوله، سلامت اورینگ و سفت‌کردن کنترل‌شده برای آب‌بندی صحیح اهمیت دارند.</p></div>'
    return body,excerpt,cards

def pe_flange(spec):
    title=spec['title']; pipe=spec['pipe']; flange=spec['flange']
    qas=[
    ('اتصال فلنج‌دار پلی‌اتیلن چه کاری انجام می‌دهد؟','انتهای خط پلی‌اتیلن را برای اتصال به یک مجموعه فلنجی، شیر یا تجهیز دارای فلنج آماده می‌کند.'),
    ('سایز این مدل چیست؟',f'سمت لوله {pipe} میلی‌متر و سایز فلنج/اتصال درج‌شده {flange} اینچ است.'),
    ('آیا فقط هم‌قطر بودن لوله کافی است؟','خیر. علاوه بر قطر لوله، الگوی فلنج، سایز اسمی، واشر و پیچ‌ومهره باید با تجهیز مقابل سازگار باشند.'),
    ('واشر چه نقشی دارد؟','آب‌بندی بین دو سطح فلنج معمولاً به واشر مناسب وابسته است؛ قطر و وضعیت واشر باید با فلنج تطبیق داشته باشد.'),
    ('پیچ‌ها را یک‌طرفه سفت کنیم؟','بهتر است پیچ‌های فلنج به‌صورت متقارن و مرحله‌ای سفت شوند تا فشار روی واشر یکنواخت‌تر توزیع شود.'),
    ('آیا نوار تفلون بین دو فلنج لازم است؟','خیر؛ آب‌بندی سطح فلنج با واشر و مونتاژ صحیح انجام می‌شود. تفلون برای رزوه‌هاست، نه سطح جفت‌شونده فلنج.'),
    ('چرا ممکن است اتصال فلنجی نشتی بدهد؟','واشر نامناسب یا جابه‌جا، سفت‌شدن نامتقارن پیچ‌ها، ناهم‌راستایی لوله و فلنج یا آسیب سطح اتصال از علت‌های رایج‌اند.'),
    ('آیا می‌توان لوله را با زور به فلنج هم‌راستا کرد؟','خیر. ایجاد تنش دائمی در لوله یا اتصال می‌تواند آب‌بندی را مختل کند؛ هم‌محوری باید قبل از بستن نهایی اصلاح شود.'),
    ('برای نصب به چه ابزارهایی نیاز است؟','آچار اتصال متناسب برای بخش پیچی، ابزار پیچ‌ومهره فلنج و وسایل برش و آماده‌سازی لوله بسته به پروژه لازم می‌شوند.'),
    ('آیا برای اتصال به شیر مناسب است؟','اگر شیر یا تجهیز مقابل فلنج سازگار داشته باشد، این نوع اتصال برای چنین انتقالی قابل بررسی است.'),
    ('سمت پلی‌اتیلن چگونه آب‌بندی می‌شود؟','در اتصال پیچی، آب‌بندی سمت لوله به مونتاژ صحیح اجزای فشاری و اورینگ وابسته است.'),
    ('قبل از راه‌اندازی چه تستی انجام شود؟','پس از مونتاژ، شبکه مرحله‌ای تحت فشار قرار گیرد و هم بخش پیچی و هم سطح فلنج از نظر نشتی بررسی شود.'),
    ('اگر فلنج مقابل استاندارد متفاوتی داشت چه کنیم؟','قبل از خرید باید ابعاد و الگوی سوراخ‌ها تطبیق داده شود؛ مشابه بودن سایز اسمی به‌تنهایی تضمین سازگاری نیست.'),
    ('چه محصولات مکملی نیاز می‌شود؟','واشر مناسب، پیچ‌ومهره، شیر یا فلنج مقابل، لوله پلی‌اتیلن هم‌سایز و آچار اتصال از اقلام معمول پروژه‌اند.'),
    ('قبل از سفارش چه چیزی را کنترل کنیم؟',f'قطر لوله {pipe} میلی‌متر، سایز {flange} اینچ، نوع فلنج مقابل، واشر و پیچ‌ومهره را قبل از نهایی‌کردن سفارش کنترل کنید.')]
    rel,cards=common_related(spec)
    body=f'''<article class="keshavarz20-product" dir="rtl">{CSS}<section class="hero"><strong>اتصال خط پلی‌اتیلن به تجهیز فلنجی</strong><p><strong>{esc(title)}</strong> برای تبدیل انتهای لوله پلی‌اتیلن <strong>{esc(pipe)} میلی‌متر</strong> به اتصال فلنجی <strong>{esc(flange)} اینچ</strong> استفاده می‌شود. نکته اصلی خرید، تطبیق هم‌زمان سمت لوله و فلنج مقابل است.</p><div class="chips"><span class="chip">{esc(pipe)} میلی‌متر</span><span class="chip">{esc(flange)} اینچ</span><span class="chip">اتصال فلنج‌دار</span></div></section>
<h2>قبل از خرید چه چیزی را تطبیق دهیم؟</h2><ul><li>قطر خارجی لوله پلی‌اتیلن.</li><li>سایز و الگوی فلنج تجهیز مقابل.</li><li>واشر مناسب و سالم.</li><li>سایز و طول پیچ‌ومهره.</li><li>هم‌محوری لوله و تجهیز قبل از سفت‌کردن.</li></ul>
<h2>نصب اصولی</h2><p>سمت لوله را مانند یک اتصال پیچی سالم مونتاژ کنید. در سمت فلنج، واشر را مرکز قرار دهید و پیچ‌ها را مرحله‌ای و متقارن سفت کنید. از کشیدن لوله برای جبران ناهم‌راستایی استفاده نکنید.</p><div class="warn"><strong>ریسک اصلی:</strong> فلنج هم‌نام اما ناسازگار از نظر الگوی سوراخ یا ابعاد. قبل از سفارش پروژه‌ای، مشخصات تجهیز مقابل را همراه داشته باشید.</div>{rel}
<h2>۱۵ سؤال مهم درباره {esc(title)}</h2>{details(qas)}<div class="method"><strong>روش تدوین:</strong> سایز محصول با داده فروشگاه و کاربرد نصب با منابع فنی اتصالات فلنج‌دار پلی‌اتیلن تطبیق داده شد. فشار و استاندارد دقیق مدل بدون مدرک رسمی درج نشده است. تاریخ بازبینی: {TODAY}.</div></article>'''
    excerpt=f'<div dir="rtl"><p><strong>{esc(title)}</strong> برای اتصال لوله پلی‌اتیلن {esc(pipe)} میلی‌متر به مجموعه فلنجی {esc(flange)} اینچ است. سازگاری فلنج مقابل، واشر و پیچ‌ومهره را قبل از سفارش بررسی کنید.</p></div>'
    return body,excerpt,cards

def pe_female(spec):
    title=spec['title']; pipe=spec['pipe']; thread=spec.get('thread')
    thread_text=f'{thread} اینچ' if thread else 'سایز رزوه ماده باید از خود کالا/مشخصات سفارش کنترل شود'
    qas=[
    ('اتصال ماده پلی‌اتیلن چه کاری انجام می‌دهد؟','یک سمت به لوله پلی‌اتیلن متصل می‌شود و سمت رزوه ماده برای اتصال به قطعه دارای رزوه نر به‌کار می‌رود.'),
    ('سایز سمت لوله این مدل چیست؟',f'قطر سمت لوله در این محصول {pipe} میلی‌متر است.'),
    ('سایز رزوه ماده چند است؟',f'{thread_text}. قبل از سفارش، رزوه تجهیز مقابل را دقیق تطبیق دهید.'),
    ('آیا می‌توان آن را به هر رزوه نری بست؟','خیر. قطر و نوع رزوه باید سازگار باشد؛ مشابه بودن ظاهری برای آب‌بندی کافی نیست.'),
    ('تفلون کجا استفاده می‌شود؟','در صورت نیاز و مطابق نوع رزوه، روی بخش رزوه‌ای استفاده می‌شود. روی بخش فشاری پلی‌اتیلن، آب‌بندی با اجزای خود اتصال و اورینگ انجام می‌شود.'),
    ('سمت لوله چگونه نصب می‌شود؟','لوله صاف بریده می‌شود، اجزای اتصال با ترتیب درست قرار می‌گیرند، اورینگ سالم می‌ماند و مهره پس از ورود صحیح لوله بسته می‌شود.'),
    ('چرا اتصال ماده نشتی می‌دهد؟','نشتی می‌تواند از سمت فشاری یا رزوه‌ای باشد. محل دقیق نشتی را پیدا کنید؛ اورینگ، رزوه، آب‌بندی و ترک بدنه جداگانه بررسی شوند.'),
    ('آیا سفت‌کردن زیاد رزوه بهتر است؟','خیر. گشتاور بیش از حد می‌تواند به رزوه یا بدنه پلیمری تنش وارد کند. آب‌بندی صحیح مهم‌تر از بیشترین نیرو است.'),
    ('برای اتصال شیر مناسب است؟','اگر شیر رزوه نر با سایز و نوع رزوه سازگار داشته باشد، اتصال ماده برای این کار قابل بررسی است.'),
    ('برای گیج یا تجهیز رزوه‌ای هم می‌شود استفاده کرد؟','در صورت تطابق رزوه و شرایط کاری شبکه، از نظر نوع اتصال قابل بررسی است؛ وزن و تنش تجهیز نیز باید در نصب مدیریت شود.'),
    ('آیا به آچار مخصوص نیاز دارد؟','برای مهره فشاری، آچار اتصال متناسب می‌تواند مفید باشد. در بخش رزوه‌ای از ابزار مناسب و فشار کنترل‌شده استفاده شود.'),
    ('اگر لوله و رزوه هم‌سایز اسمی باشند کافی است؟','خیر؛ واحد میلی‌متر سمت لوله و اینچ سمت رزوه دو مشخصه جدا هستند و هر دو باید کنترل شوند.'),
    ('آیا این اتصال قابل بازکردن است؟','اتصال پیچی قابل بازشدن است؛ اما پیش از استفاده مجدد، اورینگ، مهره و رزوه از نظر آسیب بررسی شوند.'),
    ('محصولات مکمل کدام‌اند؟','لوله پلی‌اتیلن هم‌سایز، آچار اتصال، شیر یا تجهیز رزوه نر و در صورت نیاز مواد آب‌بندی رزوه از اقلام مرتبط‌اند.'),
    ('قبل از سفارش چه اطلاعاتی داشته باشیم؟',f'قطر لوله {pipe} میلی‌متر و مشخصات دقیق رزوه نر تجهیز مقابل را یادداشت کنید'+(f'؛ برای این مدل رزوه درج‌شده {thread} اینچ است.' if thread else '.'))]
    rel,cards=common_related(spec)
    body=f'''<article class="keshavarz20-product" dir="rtl">{CSS}<section class="hero"><strong>تبدیل لوله پلی‌اتیلن به رزوه ماده</strong><p><strong>{esc(title)}</strong> برای اتصال لوله پلی‌اتیلن با قطر <strong>{esc(pipe)} میلی‌متر</strong> به یک قطعه رزوه نر استفاده می‌شود. {('رزوه درج‌شده این مدل '+esc(thread)+' اینچ است.' if thread else 'در عنوان فعلی سایز رزوه ماده مشخص نشده؛ بنابراین بدون مشاهده مشخصات خود کالا عددی حدس زده نشده است.')}</p><div class="chips"><span class="chip">{esc(pipe)} میلی‌متر</span><span class="chip">رزوه ماده</span><span class="chip">اتصال پیچی</span></div></section>
<h2>دو سایز را با هم اشتباه نگیرید</h2><p>در اتصال ماده، قطر لوله با میلی‌متر و رزوه سمت تجهیز معمولاً با اینچ بیان می‌شود. انتخاب درست یعنی هر دو سمت هم‌زمان با پروژه شما سازگار باشند.</p>
<h2>نصب و کنترل نشتی</h2><ol><li>سمت لوله را صاف و تمیز آماده کنید.</li><li>اورینگ و قطعات فشاری را صحیح جا بزنید.</li><li>رزوه نر مقابل را تمیز و از نظر نوع/سایز کنترل کنید.</li><li>آب‌بندی رزوه را متناسب با کاربرد انجام دهید.</li><li>پس از راه‌اندازی، مشخص کنید نشتی از سمت فشاری است یا رزوه‌ای و همان بخش را اصلاح کنید.</li></ol><div class="warn"><strong>اشتباه رایج:</strong> فرض‌کردن اینکه «۲۵ میلی‌متر» یا «۹۰ میلی‌متر» سایز رزوه هم هست. این عدد مربوط به سمت لوله است؛ رزوه یک مشخصه جداگانه دارد.</div>{rel}
<h2>۱۵ سؤال مهم درباره {esc(title)}</h2>{details(qas)}<div class="method"><strong>روش تدوین:</strong> کاربرد اتصال ماده با منابع تخصصی اتصالات پیچی پلی‌اتیلن تطبیق داده شد. سایزهای موجود از عنوان خود محصول گرفته شده‌اند و رزوه نامشخص حدس زده نشده است. تاریخ بازبینی: {TODAY}.</div></article>'''
    excerpt=f'<div dir="rtl"><p><strong>{esc(title)}</strong> برای اتصال لوله پلی‌اتیلن {esc(pipe)} میلی‌متر به قطعه رزوه نر است. قطر لوله و سایز رزوه ماده دو مشخصه جدا هستند و باید پیش از خرید هم‌زمان کنترل شوند.</p></div>'
    return body,excerpt,cards

FAMILY={'sprinkler':sprinkler,'wrench':wrench,'pe_elbow':pe_elbow,'pe_flange':pe_flange,'pe_female':pe_female}

def seo(spec):
    title=spec['title']; focus=spec.get('focuskw',title)
    st=f'خرید {focus} | راهنمای انتخاب | کشاورز بیست'
    if len(st)>70: st=f'{focus} | خرید و راهنمای انتخاب | کشاورز بیست'
    if len(st)>70: st=st[:67]+'...'
    family=spec['family']
    if family=='sprinkler': md=f'{title}؛ راهنمای انتخاب، نصب، فشار و دبی شبکه، محصولات مکمل و ۱۵ پاسخ مهم خرید در کشاورز بیست.'
    elif family=='wrench': md=f'{title}؛ راهنمای انتخاب بازه سایز، استفاده صحیح برای اتصالات پلی‌اتیلن، محصولات مرتبط و ۱۵ پاسخ کاربردی در کشاورز بیست.'
    elif family=='pe_elbow': md=f'{title}؛ کاربرد زانو ۹۰ درجه، نصب و آب‌بندی، ابزار و اتصالات مکمل و ۱۵ پاسخ مهم خرید در کشاورز بیست.'
    elif family=='pe_flange': md=f'{title}؛ راهنمای تطبیق لوله و فلنج، واشر و نصب صحیح، محصولات مکمل و ۱۵ پاسخ مهم خرید در کشاورز بیست.'
    else: md=f'{title}؛ راهنمای تطبیق لوله و رزوه ماده، نصب و آب‌بندی، محصولات مکمل و ۱۵ پاسخ مهم خرید در کشاورز بیست.'
    return st[:70],md[:165],focus

def process(spec,outdir):
    pid=spec['id']
    before_code,before=bridge({'mode':'inspect','resource':'product','id':pid,'changes':{}})
    if before_code!=200 or not before.get('ok'): raise RuntimeError(f'inspect failed {pid}: {before_code} {before}')
    body,excerpt,cards=FAMILY[spec['family']](spec)
    assert body.count('<details>')==15
    assert 'فروشگاه باران' not in body and 'ایران کشت' not in body
    assert 'قیمت های باور نکردنی' not in body
    seo_title,meta,focus=seo(spec)
    payload={'mode':'apply','resource':'product','id':pid,'changes':{'content':body,'excerpt':excerpt,'yoast_title':seo_title,'yoast_metadesc':meta,'yoast_focuskw':focus}}
    code,res=bridge(payload)
    if code!=200 or not res.get('ok'): raise RuntimeError(f'apply failed {pid}: {code} {res}')
    store=product_card(pid)
    alt_result=None
    if store.get('image_id'):
        alt=f'{title_for_alt(spec)}؛ تصویر محصول'
        ac,ar=bridge({'mode':'apply','resource':'attachment','id':store['image_id'],'changes':{'alt':alt}})
        alt_result={'http_code':ac,'response':ar,'attachment_id':store['image_id'],'alt':alt}
        if ac!=200 or not ar.get('ok'): raise RuntimeError(f'alt failed {pid}: {ac} {ar}')
    after_code,after=bridge({'mode':'inspect','resource':'product','id':pid,'changes':{}})
    snap=after.get('before',{}) if isinstance(after,dict) else {}
    checks={'http_200':after_code==200,'content_updated':snap.get('content')==body,'excerpt_updated':snap.get('excerpt')==excerpt,'yoast_title':snap.get('yoast_title')==seo_title,'yoast_meta':snap.get('yoast_metadesc')==meta,'focuskw':snap.get('yoast_focuskw')==focus,'faq_15':snap.get('content','').count('<details>')==15,'related_links':snap.get('content','').count('/product/')>=min(2,len(cards))}
    if not all(checks.values()): raise RuntimeError(f'validation failed {pid}: {checks}')
    result={'id':pid,'title':spec['title'],'family':spec['family'],'before_summary':{'content_chars':len(before.get('before',{}).get('content','')),'excerpt_chars':len(before.get('before',{}).get('excerpt','')),'yoast_title':before.get('before',{}).get('yoast_title',''),'yoast_metadesc_chars':len(before.get('before',{}).get('yoast_metadesc',''))},'after_summary':{'content_chars':len(body),'excerpt_chars':len(excerpt),'yoast_title':seo_title,'yoast_metadesc':meta,'focuskw':focus,'faq_count':15,'related_count':len(cards)},'checks':checks,'alt_result':alt_result,'preserved_by_bridge':['url','slug','price','regular_price','sale_price','stock','stock_status','canonical','robots','schema','sku']}
    os.makedirs(outdir,exist_ok=True)
    with open(os.path.join(outdir,f'{pid}.json'),'w',encoding='utf-8') as f: json.dump(result,f,ensure_ascii=False,indent=2)
    return result

def title_for_alt(spec): return spec['title']

def main():
    path=sys.argv[1]; outdir=sys.argv[2] if len(sys.argv)>2 else 'batch-results'
    batch=json.load(open(path,encoding='utf-8'))
    results=[]
    for spec in batch['products']:
        print(f'Processing {spec["id"]} {spec["title"]}',flush=True)
        results.append(process(spec,outdir))
        time.sleep(0.3)
    with open(os.path.join(outdir,'summary.json'),'w',encoding='utf-8') as f: json.dump({'count':len(results),'ok':True,'products':results},f,ensure_ascii=False,indent=2)
    print(json.dumps({'ok':True,'count':len(results)},ensure_ascii=False))
if __name__=='__main__': main()
