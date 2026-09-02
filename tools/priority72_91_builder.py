#!/usr/bin/env python3
import base64
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

BASE=os.environ.get('WP_BASE_URL','https://keshavarz20.com').rstrip('/')
USER=os.environ.get('WP_USERNAME','')
PASS=os.environ.get('WP_APP_PASSWORD','')
BRIDGE=BASE+'/wp-json/keshavarz20-ops/v1/execute'

FORBIDDEN=(
    'روش تدوین','محدودیت اطلاعات','سطح اطمینان','بدون عدد فنی حدسی',
    'دوز حدسی','حدس زده نشده','حدس نزده','صداقت دوز','مبنای اعداد',
    'داده فعلی فروشگاه','اطلاعات فعلی ترکیب','منابع رسمی در دسترس',
    'نیازمند پشت برچسب','نیازمند پشت بسته','بدون کاتالوگ رسمی',
    'ثبت‌شده در فروشگاه','در عنوان فعلی سایز','بدون مشاهده مشخصات',
    'تأییدنشده حذف','اعداد قدیمی','کنترل صحت مشخصات','مشخصه قطعی این مدل در فروشگاه',
    'فروشگاه باران','فروشگاه ایران کشت','قیمت های باور نکردنی'
)

H2='font-size:24px;line-height:1.75;color:#176b3a;margin:34px 0 14px;border-right:5px solid #5d9a68;padding-right:12px;'
H3='font-size:18px;line-height:1.8;color:#315d3b;margin:22px 0 10px;'
HERO='background:linear-gradient(135deg,#eef8f1,#fff9e9);border:1px solid #dbe8df;border-radius:22px;padding:24px;margin:8px 0 24px;'
NOTE='background:#eef7fb;border-right:5px solid #2d6783;border-radius:13px;padding:15px;margin:17px 0;'
WARN='background:#fff6e5;border-right:5px solid #c78b22;border-radius:13px;padding:15px;margin:17px 0;'
RELATED='background:#f7fbf8;border:1px solid #dbe8df;border-radius:16px;padding:17px;'
DETAIL='border:1px solid #dbe8df;border-radius:12px;padding:12px 14px;margin:9px 0;background:#fff;'
SUMMARY='cursor:pointer;font-weight:800;color:#284f31;'
LINK='color:#176b3a;font-weight:700;'
CHIP='background:#fff;border:1px solid #dbe8df;border-radius:999px;padding:5px 11px;font-size:13px;display:inline-block;margin:3px;'


def esc(value):
    return html.escape(str(value or ''), quote=True)


def norm(value):
    return re.sub(r'\s+',' ',html.unescape(str(value or ''))).strip()


def get_json(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Keshavarz20PriorityBuilder/2.0'})
    with urllib.request.urlopen(req,timeout=45) as r:
        return json.loads(r.read().decode('utf-8'))


def bridge(payload):
    raw=json.dumps(payload,ensure_ascii=False).encode('utf-8')
    auth=base64.b64encode((USER+':'+PASS).encode()).decode()
    req=urllib.request.Request(BRIDGE,data=raw,method='POST',headers={
        'Content-Type':'application/json','Authorization':'Basic '+auth,
        'User-Agent':'Keshavarz20PriorityBuilder/2.0'})
    try:
        with urllib.request.urlopen(req,timeout=90) as r:
            return r.status,json.loads(r.read().decode('utf-8','replace'))
    except urllib.error.HTTPError as e:
        body=e.read().decode('utf-8','replace')
        try: obj=json.loads(body)
        except Exception: obj={'raw':body}
        return e.code,obj


def store_product(pid):
    p=get_json(BASE+f'/wp-json/wc/store/v1/products/{pid}')
    images=p.get('images') or []
    return {
        'id':p.get('id'),'name':p.get('name',''),'url':p.get('permalink',''),
        'sku':p.get('sku',''),'prices':p.get('prices'),
        'is_in_stock':p.get('is_in_stock'),'low_stock_remaining':p.get('low_stock_remaining'),
        'image_id':images[0].get('id') if images else 0,
        'image_alt':images[0].get('alt','') if images else '',
    }


def h2(text):
    return f'<h2 style="{H2}">{esc(text)}</h2>'


def h3(text):
    return f'<h3 style="{H3}">{esc(text)}</h3>'


def faq_html(items):
    if len(items)!=15:
        raise RuntimeError(f'FAQ count must be 15, got {len(items)}')
    out=[]
    for q,a in items:
        out.append(f'<details style="{DETAIL}"><summary style="{SUMMARY}">{esc(q)}</summary><p style="margin:9px 0 0;">{esc(a)}</p></details>')
    return ''.join(out)


def related_html(ids,current_id):
    cards=[]
    for pid in ids:
        if pid==current_id: continue
        try:
            p=store_product(pid)
            if p['url'] and p['name']:
                cards.append(p)
        except Exception:
            pass
    cards=cards[:4]
    lis=''.join(f'<li><a style="{LINK}" href="{esc(c["url"])}">{esc(c["name"])}</a></li>' for c in cards)
    return f'{h2("محصولات مرتبط برای تکمیل خرید")}<div style="{RELATED}"><p>برای تکمیل همین بخش از شبکه، این گزینه‌های مرتبط را هم بررسی کنید:</p><ul style="padding-right:22px;">{lis}</ul></div>',cards


def hero(title,intro,chips):
    chip_html=''.join(f'<span style="{CHIP}">{esc(x)}</span>' for x in chips if x)
    return f'<section style="{HERO}"><p style="margin:0 0 12px;"><strong>{esc(title)}</strong></p><p>{intro}</p><div>{chip_html}</div></section>'


def female_faq(spec):
    title=spec['display_title']; pipe=spec['pipe']; thread=spec.get('thread')
    thread_answer=f' رزوه این مدل {thread} اینچ است.' if thread else ' سایز رزوه را با قطعه نر مقابل تطبیق دهید.'
    return [
        (f'{title} چه کاربردی دارد؟',f'برای اتصال لوله پلی‌اتیلن {pipe} میلی‌متر به یک قطعه دارای رزوه نر استفاده می‌شود.'),
        ('در اتصال ماده کدام سمت رزوه دارد؟','سمت رزوه‌ای این اتصال داخلی یا ماده است و به رزوه نر قطعه مقابل بسته می‌شود.'),
        ('عدد میلی‌متر در نام محصول مربوط به چیست؟',f'عدد {pipe} میلی‌متر مربوط به قطر لوله پلی‌اتیلن است و با سایز رزوه یکی نیست.'),
        ('قبل از خرید چه دو اندازه‌ای را بررسی کنیم؟',f'قطر لوله {pipe} میلی‌متر و سایز رزوه قطعه نر مقابل را جداگانه بررسی کنید.'+thread_answer),
        ('سمت لوله چگونه نصب می‌شود؟','انتهای لوله صاف برش می‌خورد، اجزای اتصال در جای درست قرار می‌گیرند و مهره به‌صورت کنترل‌شده بسته می‌شود.'),
        ('سمت رزوه چگونه آب‌بندی می‌شود؟','رزوه نر مقابل باید تمیز و سالم باشد و آب‌بندی رزوه متناسب با نوع شبکه انجام شود.'),
        ('اگر بعد از نصب نشتی داشت چه کنیم؟','ابتدا مشخص کنید نشتی از سمت لوله است یا رزوه؛ سپس اورینگ، راستای لوله، آب‌بندی رزوه و نحوه بستن همان بخش را بررسی کنید.'),
        ('آیا سفت‌کردن زیاد رزوه بهتر است؟','خیر. نیروی بیش از حد می‌تواند به رزوه یا بدنه اتصال فشار وارد کند. مونتاژ صحیح و آب‌بندی مناسب مهم‌تر است.'),
        ('آیا برای اتصال شیر قابل استفاده است؟','اگر شیر رزوه نر سازگار داشته باشد و سایزها با شبکه هماهنگ باشند، اتصال ماده برای این نوع اتصال کاربرد دارد.'),
        ('آیا به آچار اتصال نیاز است؟','برای مهره فشاری، آچار متناسب می‌تواند کنترل بیشتری ایجاد کند؛ بستن باید مرحله‌ای و بدون فشار اضافی انجام شود.'),
        ('آیا اتصال پیچی قابل بازکردن است؟','بله. هنگام مونتاژ مجدد، اورینگ، مهره و رزوه‌ها را از نظر سلامت و تمیزی بررسی کنید.'),
        ('اگر انتهای لوله بیضی یا آسیب‌دیده باشد چه کنیم؟','بخش آسیب‌دیده را اصلاح یا برش دهید تا اتصال روی سطح سالم و هم‌راستا بسته شود.'),
        ('چه قطعاتی معمولاً کنار این محصول لازم می‌شود؟','لوله پلی‌اتیلن هم‌سایز، قطعه رزوه نر موردنظر و ابزار مناسب نصب از اقلام رایج مکمل هستند.'),
        ('آیا قطر لوله و سایز رزوه باید یک عدد باشند؟','خیر. قطر لوله و سایز رزوه دو مشخصه مستقل هستند و باید هر کدام با سمت مربوط به خود تطبیق داده شوند.'),
        ('قبل از ثبت سفارش نهایی چه چیزی را کنترل کنیم؟',f'قطر لوله {pipe} میلی‌متر، نوع رزوه ماده، سایز رزوه قطعه مقابل و تعداد موردنیاز پروژه را کنترل کنید.'),
    ]


def render_female(spec):
    title=spec['display_title']; pipe=spec['pipe']; thread=spec.get('thread'); brand=spec.get('brand','')
    thread_text=f' رزوه ماده این مدل {esc(thread)} اینچ است.' if thread else ''
    intro=f'برای اتصال لوله پلی‌اتیلن <strong>{esc(pipe)} میلی‌متر</strong> به یک قطعه رزوه نر استفاده می‌شود.{thread_text}'
    body=hero(title,intro,['اتصال ماده',f'{pipe} میلی‌متر',brand])
    body+=h2('این اتصال چه کاری در شبکه انجام می‌دهد?').replace('؟?','؟')
    body+=f'<p>اتصال ماده، سمت لوله پلی‌اتیلن را به یک خروجی رزوه داخلی تبدیل می‌کند تا بتوان آن را به شیر، اتصال یا تجهیز دارای رزوه نر متصل کرد. در انتخاب این قطعه، قطر لوله و سایز رزوه را جداگانه کنترل کنید.</p>'
    body+=h2('نکات مهم قبل از خرید')
    body+=f'<ul style="padding-right:22px;"><li>قطر خارجی لوله باید با <strong>{esc(pipe)} میلی‌متر</strong> هماهنگ باشد.</li><li>رزوه قطعه مقابل باید نر و هم‌سایز با سمت رزوه‌ای اتصال باشد.</li><li>اگر در پروژه چند سایز دارید، هر اتصال را با همان خط و تجهیز تطبیق دهید.</li><li>برای نصب، سلامت اورینگ و راستای لوله اهمیت دارد.</li></ul>'
    body+=h2('روش نصب و کنترل نشتی')
    body+='<ol style="padding-right:22px;"><li>انتهای لوله را صاف و تمیز آماده کنید.</li><li>اجزای فشاری و اورینگ را در جای صحیح قرار دهید.</li><li>لوله را هم‌راستا داخل اتصال قرار دهید و مهره را کنترل‌شده ببندید.</li><li>رزوه نر قطعه مقابل را آب‌بندی و بدون فشار اضافی متصل کنید.</li><li>پس از راه‌اندازی، هر دو سمت اتصال را از نظر نشتی بررسی کنید.</li></ol>'
    body+=f'<div style="{WARN}"><strong>نکته خرید:</strong> عدد میلی‌متر در نام این گروه مربوط به سمت لوله است؛ رزوه سمت تجهیز مشخصه جداگانه‌ای دارد.</div>'
    rel,cards=related_html(spec['related_ids'],spec['id']); body+=rel
    body+=h2(f'۱۵ سؤال مهم درباره {title}')+faq_html(female_faq(spec))
    excerpt=f'<div dir="rtl"><p><strong>{esc(title)}</strong> برای اتصال لوله پلی‌اتیلن {esc(pipe)} میلی‌متر به قطعه دارای رزوه نر است. قطر لوله و سایز رزوه را پیش از خرید جداگانه تطبیق دهید.</p></div>'
    return body,excerpt,cards


def male_faq(spec):
    title=spec['display_title']; pipe=spec['pipe']; thread=spec.get('thread')
    return [
        (f'{title} چه کاربردی دارد؟',f'برای اتصال لوله پلی‌اتیلن {pipe} میلی‌متر به یک قطعه دارای رزوه ماده استفاده می‌شود.'),
        ('در اتصال نر کدام سمت رزوه دارد؟','سمت رزوه‌ای اتصال بیرونی یا نر است و داخل قطعه دارای رزوه ماده بسته می‌شود.'),
        ('عدد میلی‌متر در نام محصول مربوط به چیست؟',f'عدد {pipe} میلی‌متر مربوط به قطر لوله پلی‌اتیلن است.'),
        ('قبل از خرید چه اندازه‌هایی را کنترل کنیم؟',f'قطر لوله {pipe} میلی‌متر و سایز رزوه ماده قطعه مقابل را جداگانه بررسی کنید.'+(f' رزوه این مدل {thread} اینچ است.' if thread else '')),
        ('سمت لوله چگونه مونتاژ می‌شود؟','لوله صاف برش می‌خورد، اجزای اتصال و اورینگ درست جا می‌گیرند و مهره به‌صورت کنترل‌شده بسته می‌شود.'),
        ('سمت رزوه چگونه بسته می‌شود؟','رزوه ماده مقابل باید تمیز و هم‌سایز باشد و اتصال بدون کج‌کردن رزوه بسته شود.'),
        ('اگر نشتی از سمت لوله باشد چه چیزی را بررسی کنیم؟','برش لوله، سلامت اورینگ، ورود کامل لوله و نحوه بستن مهره را بررسی کنید.'),
        ('اگر نشتی از سمت رزوه باشد چه کنیم؟','سازگاری رزوه، سلامت دنده‌ها و روش آب‌بندی رزوه را بررسی کنید و از سفت‌کردن بیش از حد خودداری کنید.'),
        ('آیا اتصال نر برای شیر ماده مناسب است؟','اگر سایز و نوع رزوه شیر با اتصال سازگار باشد، این نوع اتصال برای وصل‌کردن لوله به شیر رزوه ماده کاربرد دارد.'),
        ('آیا برای نصب به آچار نیاز است؟','آچار اتصال متناسب می‌تواند برای بستن کنترل‌شده مهره فشاری کمک‌کننده باشد.'),
        ('آیا می‌توان اتصال را باز و دوباره استفاده کرد؟','بله؛ هنگام نصب مجدد، اورینگ، مهره، رزوه و انتهای لوله را بررسی کنید.'),
        ('آیا رزوه و قطر لوله باید هم‌عدد باشند؟','خیر. قطر لوله و سایز رزوه دو مشخصه مستقل هستند.'),
        ('اگر لوله کج وارد اتصال شود چه می‌شود؟','هم‌راستا نبودن لوله می‌تواند مونتاژ و آب‌بندی را مختل کند؛ لوله باید بدون تنش جانبی وارد اتصال شود.'),
        ('محصولات مکمل اتصال نر چیست؟','لوله پلی‌اتیلن هم‌سایز، شیر یا تجهیز رزوه ماده و ابزار نصب از اقلام مکمل رایج هستند.'),
        ('قبل از سفارش نهایی چه چیزی را کنترل کنیم؟',f'قطر لوله {pipe} میلی‌متر، نوع رزوه نر، سایز رزوه قطعه مقابل و تعداد موردنیاز پروژه را کنترل کنید.'),
    ]


def render_male(spec):
    title=spec['display_title']; pipe=spec['pipe']; thread=spec.get('thread'); brand=spec.get('brand','')
    intro=f'برای اتصال لوله پلی‌اتیلن <strong>{esc(pipe)} میلی‌متر</strong> به شیر یا قطعه دارای رزوه ماده استفاده می‌شود.'+(f' رزوه این مدل <strong>{esc(thread)} اینچ</strong> است.' if thread else '')
    body=hero(title,intro,['اتصال نر',f'{pipe} میلی‌متر',brand])
    body+=h2('کاربرد اتصال نر پلی‌اتیلن')
    body+='<p>این اتصال، سمت لوله پلی‌اتیلن را به رزوه بیرونی تبدیل می‌کند تا خط به یک شیر، اتصال یا تجهیز رزوه ماده متصل شود. انتخاب صحیح یعنی قطر لوله و رزوه قطعه مقابل هر دو با پروژه هماهنگ باشند.</p>'
    body+=h2('چک‌لیست انتخاب و نصب')
    body+=f'<ul style="padding-right:22px;"><li>قطر لوله را با <strong>{esc(pipe)} میلی‌متر</strong> تطبیق دهید.</li><li>رزوه ماده قطعه مقابل را از نظر سایز و سالم‌بودن بررسی کنید.</li><li>لوله را صاف برش دهید و اورینگ را تمیز نگه دارید.</li><li>رزوه را بدون کج‌شدن شروع کنید و از فشار اضافی خودداری کنید.</li><li>پس از راه‌اندازی، سمت لوله و سمت رزوه را جداگانه کنترل کنید.</li></ul>'
    body+=f'<div style="{WARN}"><strong>اشتباه رایج:</strong> قطر میلی‌متری لوله و سایز اینچی رزوه را یک مشخصه در نظر نگیرید؛ این دو باید جداگانه با دو سمت اتصال تطبیق داده شوند.</div>'
    rel,cards=related_html(spec['related_ids'],spec['id']); body+=rel
    body+=h2(f'۱۵ سؤال مهم درباره {title}')+faq_html(male_faq(spec))
    excerpt=f'<div dir="rtl"><p><strong>{esc(title)}</strong> برای اتصال لوله پلی‌اتیلن {esc(pipe)} میلی‌متر به قطعه دارای رزوه ماده است. قطر لوله و سایز رزوه قطعه مقابل را پیش از خرید بررسی کنید.</p></div>'
    return body,excerpt,cards


def layflat_faq(spec):
    title=spec['display_title']
    return [
        (f'{title} چه کاری انجام می‌دهد؟','برای گرفتن انشعاب از لی‌فلت یا لوله نخدار و رساندن آب به نوار تیپ استفاده می‌شود.'),
        ('لی‌فلت و لوله نخدار در این کاربرد یک معنی دارند؟','در بازار آبیاری کشاورزی، لی‌فلت یا لوله نخدار برای شیلنگ تخت خط اصلی یا نیمه‌اصلی به‌کار می‌رود.'),
        ('این رابط در کجای سیستم نصب می‌شود؟','روی خط لی‌فلت نصب می‌شود و خروجی آن به نوار تیپ متصل می‌شود.'),
        ('قبل از نصب چه چیزی را بررسی کنیم؟','نوع لی‌فلت، نوع نوار تیپ، شیوه پانچ و کامل‌بودن قطعات آب‌بندی رابط را بررسی کنید.'),
        ('پانچ محل اتصال چرا مهم است؟','سوراخ نامناسب می‌تواند آب‌بندی را مختل کند؛ پانچ باید متناسب با رابط و بدون پارگی اضافی انجام شود.'),
        ('آیا رابط باید کاملاً هم‌راستا باشد؟','بله. هم‌راستایی خروجی با مسیر نوار تیپ، کشش اضافی روی اتصال را کاهش می‌دهد.'),
        ('اگر اطراف رابط نشتی داشت چه کنیم؟','محل پانچ، قرارگیری رابط و اجزای آب‌بندی را بررسی کنید و مطمئن شوید بدنه لی‌فلت آسیب ندیده است.'),
        ('اگر از سمت نوار تیپ نشتی باشد چه کنیم؟','نحوه ورود و قفل‌شدن تیپ در سمت خروجی رابط را بررسی کنید و بخش آسیب‌دیده نوار را اصلاح کنید.'),
        ('این محصول برای آبیاری ردیفی مناسب است؟','برای سیستم‌هایی که آب از لی‌فلت به خطوط نوار تیپ تقسیم می‌شود، این نوع رابط کاربرد مستقیم دارد.'),
        ('آیا برای هر ردیف یک رابط لازم است؟','تعداد رابط‌ها به تعداد خروجی‌های نوار تیپ در طراحی مزرعه بستگی دارد.'),
        ('آیا می‌توان رابط را جابه‌جا کرد؟','در تغییر آرایش شبکه باید محل قبلی روی لی‌فلت به‌درستی مسدود شود و محل جدید بدون آسیب ایجاد شود.'),
        ('چه ابزار مکملی لازم می‌شود؟','پانچر متناسب و در صورت طراحی پروژه، شیر انشعاب یا رابط‌های دیگر لی‌فلت از اقلام کاربردی هستند.'),
        ('رابط ساده و شیر انشعاب چه تفاوتی دارند؟','رابط ساده مسیر را متصل می‌کند؛ شیر انشعاب امکان قطع و وصل همان خط نوار تیپ را نیز فراهم می‌کند.'),
        ('قبل از راه‌اندازی چه تستی انجام دهیم؟','شبکه را مرحله‌ای آبگیری کنید و محل اتصال لی‌فلت و سمت نوار تیپ را از نظر نشتی و کشش بررسی کنید.'),
        ('قبل از خرید چه چیزهایی را کنترل کنیم؟','نوع لی‌فلت یا لوله نخدار، نوع نوار تیپ، تعداد ردیف‌ها، نوع پانچ و نیاز یا عدم نیاز به شیر انشعاب را مشخص کنید.'),
    ]


def render_layflat(spec):
    title=spec['display_title']
    intro='برای اتصال <strong>لی‌فلت یا لوله نخدار</strong> به <strong>نوار تیپ</strong> در سیستم آبیاری کشاورزی استفاده می‌شود و خروجی خط اصلی یا نیمه‌اصلی را به ردیف تیپ می‌رساند.'
    body=hero(title,intro,['لی‌فلت / لوله نخدار','نوار تیپ','فرات پلیمر'])
    body+=h2('کاربرد رابط لی‌فلت به تیپ')
    body+='<p>در مزارع دارای آبیاری نواری، لی‌فلت می‌تواند آب را در امتداد زمین منتقل کند و این رابط نقطه انشعاب هر خط نوار تیپ را ایجاد می‌کند. نصب درست رابط کمک می‌کند مسیر تیپ مرتب بماند و فشار مکانیکی اضافی به محل خروجی وارد نشود.</p>'
    body+=h2('نکات نصب در مزرعه')
    body+='<ol style="padding-right:22px;"><li>محل خروجی را با توجه به فاصله ردیف‌های کشت مشخص کنید.</li><li>لی‌فلت را با پانچر متناسب و بدون پارگی اضافی سوراخ کنید.</li><li>رابط را مطابق ساختار قطعه در محل پانچ جا بزنید.</li><li>نوار تیپ را بدون پیچ‌خوردگی به سمت خروجی متصل کنید.</li><li>پس از آبگیری، هر دو سمت اتصال را از نظر نشتی بررسی کنید.</li></ol>'
    body+=f'<div style="{NOTE}"><strong>برای خرید پروژه‌ای:</strong> تعداد ردیف‌های تیپ را بشمارید و پانچر، رابط‌ها و در صورت نیاز شیرهای انشعاب را یکجا محاسبه کنید تا اجرای مزرعه ناقص نماند.</div>'
    rel,cards=related_html(spec['related_ids'],spec['id']); body+=rel
    body+=h2(f'۱۵ سؤال مهم درباره {title}')+faq_html(layflat_faq(spec))
    excerpt=f'<div dir="rtl"><p><strong>{esc(title)}</strong> برای اتصال لی‌فلت یا لوله نخدار به نوار تیپ در آبیاری کشاورزی است. نوع پانچ، نحوه آب‌بندی و تعداد خروجی‌ها را پیش از خرید مشخص کنید.</p></div>'
    return body,excerpt,cards


def bushing_faq(spec):
    title=spec['display_title']; size=spec['size']
    return [
        (f'{title} چه کاربردی دارد؟',f'برای ایجاد اتصال رزوه‌ای در سایز {size} اینچ در شبکه‌های آب و آبیاری استفاده می‌شود.'),
        ('این محصول از چه خانواده‌ای است؟','این مدل در خانواده اتصالات رزوه‌ای U-PVC ویسپار قرار می‌گیرد.'),
        ('قبل از خرید چه چیزی را بررسی کنیم؟',f'سایز رزوه قطعات مقابل باید با {size} اینچ این بوشن هماهنگ باشد.'),
        ('آیا برای اتصال دو سایز متفاوت مناسب است؟','بوشن هم‌سایز برای اتصال رزوه‌ای هم‌سایز انتخاب می‌شود؛ برای تغییر سایز باید از تبدیل مناسب استفاده کنید.'),
        ('رزوه‌ها را قبل از نصب چگونه آماده کنیم؟','رزوه‌ها باید تمیز، سالم و بدون پلیسه یا آسیب باشند تا اتصال مستقیم و یکنواخت بسته شود.'),
        ('آیا آب‌بندی رزوه لازم است؟','روش آب‌بندی به نوع شبکه و قطعات مقابل بستگی دارد؛ از روش سازگار با اتصال رزوه‌ای U-PVC استفاده کنید.'),
        ('آیا باید بوشن را خیلی سفت کرد؟','خیر. بستن بیش از حد می‌تواند به اتصال پلیمری فشار وارد کند؛ اتصال را هم‌راستا و کنترل‌شده ببندید.'),
        ('اگر اتصال کج شروع شود چه کنیم؟','باز کنید و رزوه را از ابتدا هم‌راستا ببندید؛ ادامه دادن رزوه کج می‌تواند به دنده‌ها آسیب بزند.'),
        ('آیا این بوشن برای فضای باز قابل استفاده است؟','محل نصب، دما، نور و شرایط شبکه باید در طراحی سیستم در نظر گرفته شود؛ نصب باید مطابق شرایط همان پروژه باشد.'),
        ('آیا می‌توان آن را کنار قطعات فلزی استفاده کرد؟','اگر نوع و سایز رزوه سازگار باشد، اتصال رزوه‌ای می‌تواند با قطعه مقابل مناسب بسته شود؛ از واردکردن تنش اضافی جلوگیری کنید.'),
        ('چه زمانی تبدیل گلدانی لازم می‌شود؟','وقتی دو سمت مسیر رزوه‌ای هم‌سایز نیستند و باید بین دو سایز تبدیل انجام شود.'),
        ('برای بازکردن اتصال چه نکته‌ای مهم است؟','از ابزار مناسب و نیروی کنترل‌شده استفاده کنید تا بدنه و رزوه آسیب نبینند.'),
        ('چطور نشتی را بررسی کنیم؟','پس از راه‌اندازی، محل رزوه را زیر شرایط کاری شبکه بررسی کنید و در صورت نشتی آب‌بندی و هم‌راستایی را اصلاح کنید.'),
        ('محصولات مرتبط با این بوشن کدام‌اند؟','بوشن‌های سایز دیگر، تبدیل‌های گلدانی رزوه‌ای و سایر اتصالات U-PVC ویسپار از گزینه‌های مرتبط هستند.'),
        ('قبل از ثبت سفارش نهایی چه چیزی را کنترل کنیم؟',f'سایز {size} اینچ، نوع اتصال رزوه‌ای، تعداد موردنیاز و سازگاری با قطعات دو طرف را کنترل کنید.'),
    ]


def render_bushing(spec):
    title=spec['display_title']; size=spec['size']
    intro=f'یک <strong>بوشن رزوه‌ای U-PVC ویسپار</strong> در سایز <strong>{esc(size)} اینچ</strong> برای اتصال رزوه‌ای قطعات هم‌سایز در خطوط آب و آبیاری است.'
    body=hero(title,intro,['U-PVC','رزوه‌ای',f'{size} اینچ','ویسپار'])
    body+=h2('چه زمانی این بوشن را انتخاب کنیم؟')
    body+=f'<p>وقتی دو بخش رزوه‌ای شبکه باید در سایز {esc(size)} اینچ به هم متصل شوند و استفاده از اتصال پلیمری U-PVC مدنظر است، این بوشن یکی از گزینه‌های همان خانواده محسوب می‌شود.</p>'
    body+=h2('نکات نصب')
    body+='<ul style="padding-right:22px;"><li>رزوه‌های دو طرف را از نظر سایز و سلامت بررسی کنید.</li><li>اتصال را بدون کج‌شدن رزوه شروع کنید.</li><li>آب‌بندی رزوه را متناسب با کاربرد انجام دهید.</li><li>از سفت‌کردن بیش از حد قطعه پلیمری خودداری کنید.</li><li>پس از راه‌اندازی، محل اتصال را از نظر نشتی بررسی کنید.</li></ul>'
    rel,cards=related_html(spec['related_ids'],spec['id']); body+=rel
    body+=h2(f'۱۵ سؤال مهم درباره {title}')+faq_html(bushing_faq(spec))
    excerpt=f'<div dir="rtl"><p><strong>{esc(title)}</strong> بوشن رزوه‌ای U-PVC ویسپار در سایز {esc(size)} اینچ است. سایز رزوه، هم‌راستایی و روش آب‌بندی را پیش از نصب بررسی کنید.</p></div>'
    return body,excerpt,cards


def reducer_faq(spec):
    title=spec['display_title']; mm=spec['mm']; inch=spec['inch']
    return [
        (f'{title} چه کاربردی دارد؟',f'برای تغییر سایز در مسیر اتصالات رزوه‌ای U-PVC بین اندازه‌های درج‌شده روی این مدل، یعنی {mm} میلی‌متر / {inch} اینچ استفاده می‌شود.'),
        ('تبدیل گلدانی چه زمانی لازم می‌شود؟','وقتی دو بخش رزوه‌ای شبکه هم‌سایز نیستند و باید یک سایز به سایز دیگر تبدیل شود.'),
        ('قبل از خرید چه چیزی را بررسی کنیم؟',f'هر دو سایز {mm} میلی‌متر و معادل‌های درج‌شده {inch} اینچ را با قطعات دو طرف مسیر تطبیق دهید.'),
        ('این محصول در چه خانواده‌ای قرار دارد؟','این مدل از خانواده اتصالات رزوه‌ای U-PVC ویسپار است.'),
        ('آیا جهت نصب مهم است؟','جهت و آرایش نصب باید با شکل رزوه‌های دو قطعه مقابل هماهنگ باشد و اتصال بدون تنش بسته شود.'),
        ('رزوه‌ها قبل از نصب چه وضعیتی داشته باشند؟','تمیز، سالم و هم‌راستا باشند؛ رزوه آسیب‌دیده یا کج می‌تواند آب‌بندی را مختل کند.'),
        ('آیا سفت‌کردن زیاد اتصال بهتر است؟','خیر. نیروی بیش از حد به قطعه پلیمری یا رزوه فشار وارد می‌کند؛ بستن باید کنترل‌شده باشد.'),
        ('اگر بعد از نصب نشتی داشت چه کنیم؟','آب‌بندی رزوه، هم‌راستایی و سلامت دنده‌ها را بررسی کنید و از ادامه سفت‌کردن بی‌محابا خودداری کنید.'),
        ('آیا برای اتصال هم‌سایز مناسب است؟','برای اتصال هم‌سایز معمولاً بوشن هم‌سایز انتخاب می‌شود؛ این محصول برای تغییر سایز کاربرد دارد.'),
        ('چه قطعاتی با آن مرتبط هستند؟','بوشن‌های رزوه‌ای U-PVC، تبدیل‌های سایز دیگر و سایر اتصالات رزوه‌ای ویسپار از گزینه‌های مرتبط هستند.'),
        ('آیا در تعمیر شبکه کاربرد دارد؟','اگر تعمیر نیاز به تبدیل بین همین دو سایز داشته باشد، می‌تواند در بازسازی مسیر رزوه‌ای استفاده شود.'),
        ('چطور از آسیب رزوه جلوگیری کنیم؟','اتصال را با دست هم‌راستا شروع کنید و سپس با ابزار مناسب و نیروی کنترل‌شده ادامه دهید.'),
        ('آیا باید دو سایز را جداگانه کنترل کرد؟','بله. هر دو سمت تبدیل باید با قطعه مقابل خود مطابقت داشته باشند.'),
        ('بعد از نصب چه تستی انجام دهیم؟','شبکه را مرحله‌ای راه‌اندازی و محل اتصال را از نظر نشتی و تنش مکانیکی بررسی کنید.'),
        ('قبل از سفارش نهایی چه چیزی را کنترل کنیم؟',f'مدل دقیق {mm} میلی‌متر / {inch} اینچ، تعداد موردنیاز و سایز رزوه قطعات دو طرف را کنترل کنید.'),
    ]


def render_reducer(spec):
    title=spec['display_title']; mm=spec['mm']; inch=spec['inch']
    intro=f'برای <strong>تغییر سایز در اتصال رزوه‌ای U-PVC</strong> بین اندازه‌های درج‌شده روی این مدل، یعنی <strong>{esc(mm)} میلی‌متر</strong> و <strong>{esc(inch)} اینچ</strong> استفاده می‌شود.'
    body=hero(title,intro,['تبدیل گلدانی','U-PVC','ویسپار',mm+' میلی‌متر'])
    body+=h2('کاربرد تبدیل گلدانی رزوه‌ای')
    body+='<p>در بخشی از شبکه که دو اتصال رزوه‌ای هم‌سایز نیستند، تبدیل گلدانی امکان تغییر سایز را فراهم می‌کند. انتخاب درست زمانی انجام می‌شود که هر دو سمت تبدیل با قطعات قبل و بعد از آن مطابقت داشته باشند.</p>'
    body+=h2('نکات انتخاب و نصب')
    body+='<ol style="padding-right:22px;"><li>هر دو سایز تبدیل را با قطعات دو طرف مسیر تطبیق دهید.</li><li>رزوه‌ها را تمیز و سالم نگه دارید.</li><li>اتصال را هم‌راستا و بدون فشار جانبی ببندید.</li><li>آب‌بندی رزوه را متناسب با کاربرد انجام دهید.</li><li>بعد از راه‌اندازی، محل تبدیل را از نظر نشتی بررسی کنید.</li></ol>'
    rel,cards=related_html(spec['related_ids'],spec['id']); body+=rel
    body+=h2(f'۱۵ سؤال مهم درباره {title}')+faq_html(reducer_faq(spec))
    excerpt=f'<div dir="rtl"><p><strong>{esc(title)}</strong> تبدیل گلدانی رزوه‌ای U-PVC ویسپار برای تغییر سایز بین {esc(mm)} میلی‌متر / {esc(inch)} اینچ است. هر دو سمت را با قطعات پروژه تطبیق دهید.</p></div>'
    return body,excerpt,cards


def endcap_faq(spec):
    title=spec['display_title']; pipe=spec['pipe']
    return [
        (f'{title} چه کاربردی دارد؟',f'برای بستن انتهای لوله پلی‌اتیلن {pipe} میلی‌متر و پایان‌دادن به مسیر لوله استفاده می‌شود.'),
        ('درپوش پیچی چگونه روی لوله نصب می‌شود؟','انتهای لوله داخل اتصال قرار می‌گیرد و اجزای پیچی و آب‌بندی به‌صورت کنترل‌شده بسته می‌شوند.'),
        ('قبل از خرید چه سایزی را کنترل کنیم؟',f'قطر خارجی لوله باید با سایز {pipe} میلی‌متر این درپوش هماهنگ باشد.'),
        ('آیا انتهای لوله باید صاف باشد؟','بله. برش صاف و سالم‌بودن انتهای لوله به مونتاژ بهتر کمک می‌کند.'),
        ('اورینگ چه نقشی دارد؟','اورینگ بخشی از آب‌بندی اتصال پیچی است و باید تمیز، سالم و در جای درست قرار بگیرد.'),
        ('اگر درپوش نشتی داشت چه چیزی را بررسی کنیم؟','برش لوله، سلامت اورینگ، ورود کامل لوله و نحوه بستن مهره را بررسی کنید.'),
        ('آیا بستن خیلی محکم مشکل را حل می‌کند؟','همیشه نه. سفت‌کردن بیش از حد جای مونتاژ صحیح و اورینگ سالم را نمی‌گیرد.'),
        ('آیا درپوش قابل بازکردن است؟','بله، اتصال پیچی برای سرویس یا توسعه بعدی شبکه قابل بازشدن است؛ قطعات آب‌بندی هنگام بستن مجدد بررسی شوند.'),
        ('برای توسعه آینده شبکه مناسب است؟','اگر احتمال ادامه مسیر وجود دارد، درپوش پیچی امکان بازکردن انتهای خط برای تغییرات بعدی را فراهم می‌کند.'),
        ('قبل از دفن خط چه کاری انجام دهیم؟','شبکه را تحت شرایط کاری راه‌اندازی کنید و انتهای خط را از نظر نشتی بررسی کنید.'),
        ('آیا برای تخلیه و شست‌وشوی خط باز می‌شود؟','در صورت طراحی مناسب شبکه، بازکردن درپوش انتهایی می‌تواند برای دسترسی به انتهای مسیر مفید باشد.'),
        ('برای نصب به آچار نیاز است؟','در سایزهایی که بستن دستی کافی نیست، ابزار متناسب با مهره اتصال می‌تواند کمک کند؛ از فشار اضافی خودداری کنید.'),
        ('اگر لوله بیضی شده باشد چه کنیم؟','بخش تغییرشکل‌یافته را اصلاح یا برش دهید تا درپوش روی لوله سالم نصب شود.'),
        ('چه محصولات دیگری کنار درپوش استفاده می‌شوند؟','لوله پلی‌اتیلن هم‌سایز، رابط‌ها، زانوها و ابزار نصب از اقلام مرتبط یک شبکه پیچی هستند.'),
        ('قبل از ثبت سفارش نهایی چه چیزی را کنترل کنیم؟',f'قطر لوله {pipe} میلی‌متر، تعداد انتهای خطوط و تعداد درپوش موردنیاز را کنترل کنید.'),
    ]


def render_endcap(spec):
    title=spec['display_title']; pipe=spec['pipe']
    intro=f'برای <strong>بستن انتهای لوله پلی‌اتیلن {esc(pipe)} میلی‌متر</strong> در شبکه‌های انتقال آب و آبیاری استفاده می‌شود و اتصال آن از نوع پیچی است.'
    body=hero(title,intro,['درپوش انتهایی','پیچی',f'{pipe} میلی‌متر','پلی‌اتیلن'])
    body+=h2('کاربرد درپوش انتهایی پیچی')
    body+='<p>در انتهای لترال یا هر مسیر پلی‌اتیلن که باید مسدود شود، درپوش انتهایی پیچی مسیر را می‌بندد و در صورت نیاز به سرویس یا توسعه شبکه، امکان بازکردن دوباره اتصال را فراهم می‌کند.</p>'
    body+=h2('نصب صحیح')
    body+='<ol style="padding-right:22px;"><li>انتهای لوله را صاف و تمیز برش دهید.</li><li>اورینگ و اجزای داخلی را کنترل کنید.</li><li>لوله را هم‌راستا داخل درپوش قرار دهید.</li><li>مهره را کنترل‌شده ببندید.</li><li>پیش از دفن یا بهره‌برداری نهایی، محل اتصال را از نظر نشتی بررسی کنید.</li></ol>'
    rel,cards=related_html(spec['related_ids'],spec['id']); body+=rel
    body+=h2(f'۱۵ سؤال مهم درباره {title}')+faq_html(endcap_faq(spec))
    excerpt=f'<div dir="rtl"><p><strong>{esc(title)}</strong> برای بستن انتهای لوله پلی‌اتیلن {esc(pipe)} میلی‌متر است. برش صاف لوله، سلامت اورینگ و بستن کنترل‌شده برای نصب صحیح اهمیت دارد.</p></div>'
    return body,excerpt,cards


RENDERERS={
    'pe_female':render_female,
    'pe_male':render_male,
    'layflat_tape':render_layflat,
    'upvc_bushing':render_bushing,
    'upvc_reducer':render_reducer,
    'pe_endcap':render_endcap,
}


def seo(spec):
    focus=spec['focuskw']
    suffix=' | کشاورز بیست'
    candidates=[f'خرید {focus}{suffix}',f'{focus}{suffix}']
    title=next((x for x in candidates if len(x)<=70), candidates[-1])
    if len(title)>70:
        title=title[:70-len(suffix)].rstrip(' -|،')+suffix
    family=spec['family']
    if family=='pe_female': meta=f'{focus}؛ راهنمای انتخاب قطر لوله و رزوه ماده، نصب، آب‌بندی، محصولات مرتبط و ۱۵ پاسخ مهم خرید در کشاورز بیست.'
    elif family=='pe_male': meta=f'{focus}؛ راهنمای انتخاب قطر لوله و رزوه نر، نصب، آب‌بندی، محصولات مرتبط و ۱۵ پاسخ مهم خرید در کشاورز بیست.'
    elif family=='layflat_tape': meta=f'{focus}؛ برای اتصال لی‌فلت یا لوله نخدار به نوار تیپ، همراه راهنمای نصب، محصولات مکمل و ۱۵ پاسخ مهم خرید در کشاورز بیست.'
    elif family=='upvc_bushing': meta=f'{focus}؛ بوشن رزوه‌ای U-PVC ویسپار، راهنمای انتخاب سایز، نصب، آب‌بندی، محصولات مرتبط و ۱۵ پاسخ مهم در کشاورز بیست.'
    elif family=='upvc_reducer': meta=f'{focus}؛ تبدیل گلدانی رزوه‌ای U-PVC ویسپار برای تغییر سایز، راهنمای نصب، محصولات مرتبط و پاسخ سوالات خرید در کشاورز بیست.'
    else: meta=f'{focus}؛ درپوش انتهایی پیچی برای بستن لوله پلی‌اتیلن، همراه راهنمای نصب، محصولات مرتبط و ۱۵ پاسخ مهم خرید در کشاورز بیست.'
    return title,meta[:160],focus


def process(spec,outdir):
    pid=spec['id']
    before_code,before=bridge({'mode':'inspect','resource':'product','id':pid,'changes':{}})
    if before_code!=200 or not before.get('ok'):
        raise RuntimeError(f'inspect failed {pid}: {before_code}')
    before_wp=before.get('before',{})
    before_store=store_product(pid)
    body,excerpt,cards=RENDERERS[spec['family']](spec)
    body=f'<article dir="rtl" style="direction:rtl;text-align:right;font-family:inherit;line-height:2;color:#26352d;max-width:100%;">{body}</article>'
    bad=[x for x in FORBIDDEN if x in body]
    if bad: raise RuntimeError(f'forbidden public copy {pid}: {bad}')
    if body.count('<details')!=15: raise RuntimeError(f'faq count invalid {pid}')
    if not re.search(r'</details>\s*</article>\s*$',body): raise RuntimeError(f'FAQ not final {pid}')
    seo_title,meta,focus=seo(spec)
    payload={'mode':'apply','resource':'product','id':pid,'changes':{
        'content':body,'excerpt':excerpt,
        'yoast_title':seo_title,'yoast_metadesc':meta,'yoast_focuskw':focus}}
    code,res=bridge(payload)
    if code!=200 or not res.get('ok'):
        raise RuntimeError(f'apply failed {pid}: {code} {res}')
    alt_result={'skipped':True,'reason':'shared-or-prevalidated-image'}
    if spec.get('set_alt'):
        current=store_product(pid)
        image_id=current.get('image_id')
        if image_id:
            alt=spec.get('alt') or spec['display_title']
            ac,ar=bridge({'mode':'apply','resource':'attachment','id':image_id,'changes':{'alt':alt}})
            if ac!=200 or not ar.get('ok'):
                raise RuntimeError(f'alt failed {pid}: {ac}')
            alt_result={'skipped':False,'attachment_id':image_id,'alt':alt,'http_code':ac}
    after_code,after=bridge({'mode':'inspect','resource':'product','id':pid,'changes':{}})
    after_wp=after.get('before',{}) if isinstance(after,dict) else {}
    after_store=store_product(pid)
    actual=after_wp.get('content','')
    checks={
        'http_200':after_code==200,
        'seller_copy':not any(x in actual for x in FORBIDDEN),
        'content_updated':spec['display_title'].split('؛')[0] in html.unescape(actual),
        'excerpt_updated':bool(norm(after_wp.get('excerpt'))),
        'yoast_title':norm(after_wp.get('yoast_title'))==norm(seo_title),
        'yoast_meta':bool(norm(after_wp.get('yoast_metadesc'))) and norm(after_wp.get('yoast_metadesc')).startswith(norm(meta)[:105]),
        'focuskw':norm(after_wp.get('yoast_focuskw'))==norm(focus),
        'faq_15':actual.count('<details')==15,
        'faq_final':bool(re.search(r'</details>\s*</article>\s*$',actual)),
        'related_links':actual.count('/product/')>=min(3,len(cards)),
        'url_preserved':norm(after_wp.get('url'))==norm(before_wp.get('url')),
        'slug_preserved':norm(after_wp.get('slug'))==norm(before_wp.get('slug')),
        'price_preserved':after_store.get('prices')==before_store.get('prices'),
        'stock_preserved':after_store.get('is_in_stock')==before_store.get('is_in_stock') and after_store.get('low_stock_remaining')==before_store.get('low_stock_remaining'),
    }
    if not all(checks.values()):
        raise RuntimeError(f'validation failed {pid}: {checks}')
    result={
        'id':pid,'priority':spec.get('priority'),'title':spec['display_title'],'family':spec['family'],
        'checks':checks,'seo_title':seo_title,'meta':meta,'focuskw':focus,
        'faq_count':15,'related_products':[{'id':c['id'],'name':c['name'],'url':c['url']} for c in cards],
        'alt_result':alt_result,
        'preserved':{'url':after_wp.get('url'),'slug':after_wp.get('slug'),'prices':after_store.get('prices'),'is_in_stock':after_store.get('is_in_stock')}
    }
    os.makedirs(outdir,exist_ok=True)
    with open(os.path.join(outdir,f'{pid}.json'),'w',encoding='utf-8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
    return result


def main():
    if len(sys.argv)<3: raise SystemExit('usage: builder.py batch.json outdir')
    batch=json.load(open(sys.argv[1],encoding='utf-8'))
    outdir=sys.argv[2]
    results=[]
    for spec in batch['products']:
        print(f'Processing P{spec.get("priority")} {spec["id"]} {spec["display_title"]}',flush=True)
        results.append(process(spec,outdir))
        time.sleep(.25)
    os.makedirs(outdir,exist_ok=True)
    with open(os.path.join(outdir,'summary.json'),'w',encoding='utf-8') as f:
        json.dump({'ok':True,'count':len(results),'products':results},f,ensure_ascii=False,indent=2)
    print(json.dumps({'ok':True,'count':len(results)},ensure_ascii=False))

if __name__=='__main__':
    main()
