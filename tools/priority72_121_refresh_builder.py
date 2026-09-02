#!/usr/bin/env python3
import base64
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get('WP_BASE_URL', 'https://keshavarz20.com').rstrip('/')
USER = os.environ.get('WP_USERNAME', '')
PASS = os.environ.get('WP_APP_PASSWORD', '')
BRIDGE = BASE + '/wp-json/keshavarz20-ops/v1/execute'
CATALOG = os.environ.get('K20_CATALOG', 'catalog-audit-results/2026-09-02-full-published-products-fast.json')

FORBIDDEN = (
    'کلمه کلیدی اصلی', 'چگالی کلمه', 'سئو شده', 'برای گوگل', 'برای موتور جستجو',
    'CTR', 'متا دیسکریپشن', 'روش تدوین', 'محدودیت اطلاعات', 'سطح اطمینان',
    'بدون عدد فنی حدسی', 'حدس زده نشده', 'تأییدنشده حذف', 'داده فعلی فروشگاه',
    'فروشگاه باران', 'فروشگاه ایران کشت', 'قیمت های باور نکردنی'
)

H2 = 'font-size:24px;line-height:1.8;color:#176b3a;margin:34px 0 14px;border-right:5px solid #5d9a68;padding-right:12px;'
H3 = 'font-size:18px;line-height:1.9;color:#315d3b;margin:22px 0 10px;'
HERO = 'background:linear-gradient(135deg,#eef8f1,#fff9e9);border:1px solid #dbe8df;border-radius:22px;padding:24px;margin:8px 0 24px;'
NOTE = 'background:#eef7fb;border-right:5px solid #2d6783;border-radius:13px;padding:15px;margin:17px 0;'
WARN = 'background:#fff6e5;border-right:5px solid #c78b22;border-radius:13px;padding:15px;margin:17px 0;'
CARD = 'background:#f7fbf8;border:1px solid #dbe8df;border-radius:16px;padding:17px;margin:15px 0;'
DETAIL = 'border:1px solid #dbe8df;border-radius:12px;padding:12px 14px;margin:9px 0;background:#fff;'
SUMMARY = 'cursor:pointer;font-weight:800;color:#284f31;'
CHIP = 'background:#fff;border:1px solid #dbe8df;border-radius:999px;padding:5px 11px;font-size:13px;display:inline-block;margin:3px;'
LINK = 'color:#176b3a;font-weight:700;'


def esc(value):
    return html.escape(str(value or ''), quote=True)


def norm(value):
    return re.sub(r'\s+', ' ', html.unescape(str(value or ''))).strip()


def strip_tags(value):
    return norm(re.sub(r'<[^>]+>', ' ', str(value or '')))


def word_count(value):
    return len(re.findall(r'[\w\u0600-\u06ff]+', strip_tags(value), flags=re.UNICODE))


def canonical(url):
    p = urllib.parse.urlsplit(str(url or '').strip())
    path = urllib.parse.unquote(p.path).rstrip('/') + '/'
    return f'{p.scheme.lower()}://{p.netloc.lower()}{path}'


def request_json(url, method='GET', payload=None, auth=False, timeout=90):
    data = None
    headers = {'User-Agent': 'Keshavarz20PriorityRefresh/3.0'}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        headers['Content-Type'] = 'application/json; charset=utf-8'
    if auth:
        token = base64.b64encode((USER + ':' + PASS).encode()).decode()
        headers['Authorization'] = 'Basic ' + token
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode('utf-8', 'replace')
            return r.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode('utf-8', 'replace')
        try:
            body = json.loads(raw)
        except Exception:
            body = {'raw': raw}
        return e.code, body


def request_text(url, timeout=60):
    req = urllib.request.Request(url, headers={'User-Agent': 'Keshavarz20HealthCheck/3.0'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')


def bridge(payload):
    return request_json(BRIDGE, method='POST', payload=payload, auth=True, timeout=120)


def store_product(pid):
    code, p = request_json(BASE + f'/wp-json/wc/store/v1/products/{pid}')
    if code != 200 or not isinstance(p, dict):
        raise RuntimeError(f'store fetch failed {pid}: {code}')
    images = p.get('images') or []
    categories = [x.get('name', '') for x in (p.get('categories') or []) if isinstance(x, dict)]
    return {
        'id': p.get('id'), 'name': p.get('name', ''), 'url': p.get('permalink', ''),
        'sku': p.get('sku', ''), 'prices': p.get('prices'),
        'is_in_stock': p.get('is_in_stock'), 'low_stock_remaining': p.get('low_stock_remaining'),
        'image_id': images[0].get('id') if images else 0,
        'image_alt': images[0].get('alt', '') if images else '',
        'categories': categories,
    }


def load_catalog():
    with open(CATALOG, encoding='utf-8') as f:
        rows = json.load(f)
    out = {}
    for row in rows:
        if isinstance(row, dict) and row.get('id') and row.get('url'):
            out[canonical(row['url'])] = int(row['id'])
    return out


def h2(text):
    return f'<h2 style="{H2}">{esc(text)}</h2>'


def h3(text):
    return f'<h3 style="{H3}">{esc(text)}</h3>'


def chips(items):
    return ''.join(f'<span style="{CHIP}">{esc(x)}</span>' for x in items if x)


def infer_profile(title):
    t = norm(title)
    rules = [
        (('مته گردبر',), 'ابزار سوراخ‌کاری', 'ایجاد سوراخ تمیز و کنترل‌شده برای نصب اتصالات آبیاری', 'قطر سوراخ موردنیاز، نوع لوله یا سطح کار و سازگاری با ابزار', 'محل سوراخ را دقیق علامت بزنید، ابزار را عمود نگه دارید و پس از سوراخ‌کاری پلیسه را پاک کنید.'),
        (('پانچر', 'سوراخ کن'), 'ابزار نصب آبیاری', 'سوراخ‌کاری کنترل‌شده برای نصب انشعاب یا قطعه سازگار در شبکه', 'قطر پانچ موردنیاز و نوع لوله یا تجهیزی که قرار است نصب شود', 'محل را اندازه‌گیری کنید، پانچ را عمود قرار دهید و از ایجاد سوراخ بیضی یا بزرگ‌تر از نیاز جلوگیری کنید.'),
        (('تایمر آبیاری',), 'کنترل آبیاری', 'زمان‌بندی آبیاری و کاهش وابستگی به باز و بسته‌کردن دستی مسیر آب', 'نوع ورودی و خروجی، برنامه زمانی موردنیاز و شرایط محل نصب', 'پیش از راه‌اندازی، آب‌بندی اتصال‌ها و عملکرد برنامه را در یک سیکل کوتاه آزمایش کنید.'),
        (('فیلتر دیسکی',), 'فیلتراسیون آبیاری', 'کاهش ورود ذرات به بخش‌های حساس شبکه آبیاری با استفاده از مجموعه دیسک‌ها', 'سایز اتصال، جهت جریان، دبی موردنیاز شبکه و امکان سرویس دوره‌ای', 'جهت جریان را رعایت کنید و برای شست‌وشو و بازکردن محفظه فضای کافی در نظر بگیرید.'),
        (('لوله جمع کن',), 'تجهیز جمع‌آوری لوله', 'جمع‌کردن و مدیریت منظم لوله یا شلنگ سازگار در کار مزرعه', 'ابعاد لوله یا شلنگ، طول کاری و نحوه استفاده دستی در محل', 'دستگاه را روی سطح پایدار قرار دهید و جمع‌کردن را یکنواخت انجام دهید تا پیچش و گره کاهش یابد.'),
        (('غلاف دریپر',), 'لوازم قطره‌چکان', 'حفاظت و استقرار بهتر قطره‌چکان یا بخش مرتبط با آن در کاربرد سازگار', 'مدل قطره‌چکان، ابعاد قطعه و نحوه نصب در خط آبیاری', 'قطعه را بدون فشار اضافی روی مجموعه سازگار قرار دهید و پس از نصب، خروجی آب را بررسی کنید.'),
        (('کاور فلزی',), 'لوازم محافظتی آبیاری', 'محافظت مکانیکی از بخش سازگار شبکه یا تجهیز در محل نصب', 'ابعاد تجهیز، محل پیچ‌ها و فضای موردنیاز برای نصب و سرویس', 'کاور را بدون تماس مزاحم با بخش متحرک یا آب‌بندی‌شده ببندید و پیچ‌ها را یکنواخت سفت کنید.'),
        (('گیره پلاستیکی',), 'بست و نگهدارنده لوله', 'ثابت نگه‌داشتن لوله سازگار و منظم‌کردن مسیر اجرا', 'قطر لوله، نوع سطح نصب و فاصله مناسب بین گیره‌ها', 'گیره را هم‌راستا نصب کنید و فشار اضافه‌ای که باعث تغییر شکل لوله شود وارد نکنید.'),
        (('دیافراگم شیر',), 'قطعه یدکی شیر', 'جایگزینی دیافراگم سازگار در شیر و بازیابی عملکرد آب‌بندی یا کنترل جریان', 'مدل و سایز دقیق شیر، فرم دیافراگم و تطابق محل نشیمن', 'شیر را از فشار خارج کنید، محفظه را تمیز کنید و دیافراگم را بدون پیچ‌خوردگی در نشیمن قرار دهید.'),
        (('رینگ شیر توپی',), 'قطعه یدکی شیر توپی', 'جایگزینی رینگ سازگار در مجموعه شیر توپی برای مونتاژ صحیح قطعه', 'سایز و مدل دقیق شیر توپی و تطابق رینگ با مجموعه موجود', 'قبل از بستن، نشیمن و سطوح تماس را تمیز کنید و قطعه را بدون اعمال فشار نامتقارن جا بزنید.'),
        (('واشر لاستیکی',), 'آب‌بندی آبیاری', 'کمک به آب‌بندی اتصال سازگار و کاهش نشتی در محل اتصال', 'قطر داخلی و خارجی، ضخامت و محل نشیمن واشر', 'سطح نشیمن را تمیز کنید، واشر را صاف قرار دهید و از له‌شدن آن بر اثر سفت‌کردن بیش از حد جلوگیری کنید.'),
        (('بست کمربندی',), 'انشعاب‌گیری پلی‌اتیلن', 'ایجاد نقطه انشعاب روی لوله اصلی برای اتصال تجهیز یا خط فرعی سازگار', 'قطر لوله اصلی، سایز خروجی و محل دقیق انشعاب', 'دو نیمه بست را هم‌راستا ببندید، پیچ‌ها را تدریجی و ضربدری سفت کنید و سپس سوراخ‌کاری را با ابزار مناسب انجام دهید.'),
        (('بست ابتد', 'بست ابتدا'), 'اتصال ابتدای خط', 'ایجاد اتصال در ابتدای خط یا انشعاب و انتقال آب به بخش بعدی شبکه', 'سایز سوراخ، قطر قطعه و تجهیز یا لوله‌ای که به آن متصل می‌شود', 'سوراخ را دقیق ایجاد کنید، واشر یا آب‌بند را درست جا بزنید و قطعه را بدون کجی نصب کنید.'),
        (('لی فلت', 'لی‌فلت'), 'اتصالات لی‌فلت', 'اتصال یا تبدیل بین لی‌فلت و بخش سازگار شبکه آبیاری', 'سایز لی‌فلت، نوع اتصال سمت مقابل و روش مهار مکانیکی', 'لبه لوله را صاف نگه دارید، قطعه را تا محل نشیمن وارد کنید و بست یا مهار را یکنواخت ببندید.'),
        (('شیر توپی',), 'شیرآلات آبیاری', 'قطع و وصل جریان آب در بخش سازگار شبکه با مکانیزم شیر توپی', 'سایز اتصال دو طرف، نوع رزوه یا اتصال و فضای لازم برای حرکت دسته', 'شیر را هم‌راستا نصب کنید، از تنش لوله روی بدنه جلوگیری کنید و پس از نصب چند بار باز و بسته‌شدن را آزمایش کنید.'),
        (('اتصال استاپ',), 'اتصال توقف و انشعاب', 'ایجاد اتصال سازگار با قابلیت توقف یا مسدودسازی در بخش مرتبط شبکه', 'سایزهای درج‌شده روی محصول و قطعات نر یا مادگی مقابل', 'قطعات را هم‌محور مونتاژ کنید و پس از آبگیری، عملکرد اتصال و نبود نشتی را کنترل کنید.'),
        (('اتصال ماده',), 'اتصال ماده پلی‌اتیلن', 'تبدیل سمت لوله به اتصال رزوه داخلی برای اتصال به قطعه نر سازگار', 'قطر لوله، سایز رزوه ماده و استاندارد رزوه قطعه مقابل', 'انتهای لوله را صاف ببرید، اورینگ را سالم و تمیز نگه دارید و رزوه را بدون کج‌بستن مونتاژ کنید.'),
        (('اتصال نر', 'دنده بیرون', 'دنده بیرون'), 'اتصال نر رزوه‌ای', 'تبدیل سمت لوله یا قطعه به رزوه بیرونی برای اتصال به مادگی سازگار', 'قطر لوله یا اتصال، سایز رزوه نر و نوع قطعه مقابل', 'رزوه را هم‌محور ببندید و آب‌بندی رزوه را متناسب با اتصال انجام دهید؛ سفت‌کردن بیش از حد لازم نیست.'),
        (('دنده داخل',), 'اتصال رزوه داخل', 'ایجاد یا تکمیل اتصال رزوه داخلی برای اتصال قطعه نر سازگار', 'سایز رزوه، نوع قطعه مقابل و فضای مونتاژ', 'رزوه را تمیز نگه دارید، قطعه نر را ابتدا با دست هم‌راستا ببندید و سپس کنترل‌شده محکم کنید.'),
        (('در بست', 'دربست'), 'درپوش انتهایی', 'بستن انتهای مسیر سازگار و ایجاد پایان قابل‌کنترل برای خط آبیاری', 'قطر لوله، نوع اتصال و نیاز پروژه به بازکردن مجدد برای سرویس', 'انتهای لوله را صاف کنید، آب‌بند را بررسی کنید و درپوش را هم‌راستا و مرحله‌ای ببندید.'),
        (('رابط',), 'رابط خط آبیاری', 'اتصال دو بخش سازگار برای ادامه مسیر یا تعمیر خط', 'سایز دو سمت، نوع لوله یا رزوه و هم‌راستایی مسیر', 'دو سمت را صاف و هم‌محور آماده کنید و پس از مونتاژ، محل اتصال را زیر فشار کاری شبکه کنترل کنید.'),
        (('سه راه', 'سه‌راه'), 'سه‌راهی آبیاری', 'ایجاد انشعاب از مسیر اصلی به یک شاخه دیگر در شبکه', 'سایز هر سه دهانه، نوع اتصال هر سمت و جهت انشعاب در نقشه اجرا', 'هر سه مسیر را بدون تنش جانبی هم‌راستا کنید و پس از نصب، هر اتصال را جداگانه از نظر نشتی بررسی کنید.'),
        (('زانو',), 'زانو آبیاری', 'تغییر جهت مسیر در نقطه‌ای که خم‌کردن لوله یا اتصال مستقیم مناسب نیست', 'سایز دو سمت، نوع اتصال و فضای موردنیاز برای تغییر مسیر', 'زانو را طوری نصب کنید که وزن یا کشش لوله به رزوه یا بدنه منتقل نشود.'),
        (('تبدیل',), 'تبدیل سایز آبیاری', 'تطبیق دو سایز یا دو نوع اتصال سازگار در شبکه', 'سایز سمت اول، سایز سمت دوم و نوع اتصال هر طرف', 'هر سمت را با قطعه هم‌سایز خودش مونتاژ کنید و قبل از آبگیری، هم‌راستایی و آب‌بندی را کنترل کنید.'),
        (('بشن', 'بوشن'), 'بوشن و تبدیل رزوه‌ای', 'اتصال یا تطبیق دو بخش رزوه‌ای سازگار در شبکه', 'دو سایز درج‌شده، نوع رزوه قطعات مقابل و جهت مونتاژ', 'رزوه‌ها را تمیز و هم‌محور ببندید و از اعمال گشتاور اضافی به بدنه جلوگیری کنید.'),
    ]
    for keys, label, use, choose, install in rules:
        if any(k in t for k in keys):
            return {'label': label, 'use': use, 'choose': choose, 'install': install}
    return {
        'label': 'تجهیز آبیاری و آب',
        'use': 'تکمیل یک بخش از شبکه آبیاری یا انتقال آب مطابق با سایز و نوع اتصال درج‌شده روی محصول',
        'choose': 'نام دقیق محصول، سایزهای درج‌شده، نوع اتصال و تجهیز مقابل در پروژه',
        'install': 'پیش از نصب، دو قطعه مقابل را از نظر سایز و فرم اتصال تطبیق دهید و مونتاژ را بدون فشار یا کجی انجام دهید.'
    }


def explicit_facts(title):
    t = norm(title)
    sizes = re.findall(r'(?<!\d)(?:\d+(?:[./_-]\d+)*|\d+\s*[x×]\s*\d+(?:[./_-]\d+)*)(?:\s*(?:میلیمتر|میلی‌متر|اینچ))?', t, flags=re.I)
    brands = [b for b in ('ویسپار','آذران','آکاتک','agatech','کوثر','ایزی پایپ','ارکا صنعت','شیلان','زلال','ورا','تجهیز صنعتی') if b.lower() in t.lower()]
    materials = [m for m in ('پلیمری','پلاستیکی','فلزی','استیل','لاستیکی') if m in t]
    return {
        'sizes': '، '.join(dict.fromkeys(sizes))[:160],
        'brand': '، '.join(brands),
        'material': '، '.join(materials),
    }


def buyer_focus(profile):
    label = profile['label']
    if 'ابزار' in label:
        return 'دقت در انتخاب قطر و کنترل تمیزی محل کار، نتیجه نصب را بهتر می‌کند و احتمال آسیب به لوله یا اتصال را کم می‌کند.'
    if 'قطعه یدکی' in label:
        return 'در قطعات یدکی، تشابه ظاهری کافی نیست؛ تطابق با مدل و سایز مجموعه موجود باید قبل از سفارش بررسی شود.'
    if 'فیلتراسیون' in label:
        return 'فیلتر زمانی بهترین نتیجه را می‌دهد که سایز، ظرفیت شبکه و برنامه سرویس آن با شرایط واقعی مزرعه هماهنگ باشد.'
    if 'شیرآلات' in label or 'کنترل' in label:
        return 'محل نصب، دسترسی برای سرویس و تطابق ورودی و خروجی را هم‌زمان ببینید؛ انتخاب فقط بر اساس قطر ظاهری کافی نیست.'
    return 'انتخاب درست زمانی اتفاق می‌افتد که سایز، نوع اتصال و قطعه مقابل با هم دیده شوند؛ همین کنترل ساده از بسیاری از برگشت‌ها و نشتی‌های بعد از نصب جلوگیری می‌کند.'


def faq_items(title, profile):
    label = profile['label']
    return [
        (f'{title} چه کاربردی دارد؟', profile['use'] + '.'),
        ('مهم‌ترین نکته قبل از خرید چیست؟', 'پیش از سفارش این موارد را کنار هم کنترل کنید: ' + profile['choose'] + '.'),
        ('چطور از سازگاری این محصول با شبکه مطمئن شویم؟', 'نام و سایز درج‌شده روی قطعه موجود را با این محصول تطبیق دهید و اگر چند سایز نزدیک در پروژه دارید، اندازه‌گیری را روی همان خطی انجام دهید که قطعه روی آن نصب می‌شود.'),
        ('برای نصب چه نکته‌ای مهم‌تر است؟', profile['install']),
        ('اگر بعد از نصب نشتی یا عملکرد نامناسب دیدیم چه کنیم؟', 'ابتدا جریان یا فشار را ایمن متوقف کنید؛ سپس هم‌راستایی، سلامت سطح تماس، واشر یا اورینگ در صورت وجود، رزوه یا بست و اندازه صحیح قطعات را مرحله‌به‌مرحله بررسی کنید.'),
        ('آیا سفت‌کردن بیشتر همیشه آب‌بندی را بهتر می‌کند؟', 'خیر. فشار بیش از حد می‌تواند رزوه، بدنه، واشر یا لوله را تحت تنش قرار دهد. مونتاژ هم‌راستا و آب‌بندی درست معمولاً مهم‌تر از نیروی زیاد است.'),
        ('برای نگهداری بهتر چه کاری انجام دهیم؟', f'برای {label}، بازدید دوره‌ای محل نصب، تمیز نگه‌داشتن سطوح اتصال و رسیدگی سریع به نشتی، شل‌شدگی یا تغییر شکل قطعه کمک می‌کند شبکه پایدارتر کار کند.'),
        ('قبل از ثبت سفارش چه اطلاعاتی آماده کنیم؟', 'نام دقیق محصول، سایز یا سایزهای درج‌شده، عکس قطعه فعلی در صورت نیاز و تعداد موردنیاز را آماده کنید تا انتخاب نهایی سریع‌تر و دقیق‌تر انجام شود.'),
    ]


def render_related(current, resolved):
    same = [x for x in resolved if x['id'] != current['id'] and x['profile']['label'] == current['profile']['label']]
    near = sorted([x for x in resolved if x['id'] != current['id']], key=lambda x: abs(x['priority'] - current['priority']))
    picks = []
    seen = set()
    for x in same + near:
        if x['id'] not in seen:
            picks.append(x); seen.add(x['id'])
        if len(picks) == 4:
            break
    lis = ''.join(f'<li><a style="{LINK}" href="{esc(x["url"])}">{esc(x["title"])}</a></li>' for x in picks)
    return f'{h2("محصولات مرتبط برای تکمیل انتخاب")}<div style="{CARD}"><p>اگر در حال تکمیل همین بخش از شبکه هستید، این گزینه‌های نزدیک را هم بررسی کنید تا سایز و نوع اتصال قطعات کنار هم هماهنگ باشد.</p><ul style="padding-right:22px;">{lis}</ul></div>', picks


def render_product(item, resolved):
    title = item['title']; p = item['profile']; facts = item['facts']
    category = '، '.join(item.get('categories') or []) or 'آبیاری و آب'
    intro = (
        f'<strong>{esc(title)}</strong> برای {esc(p["use"])} انتخاب می‌شود. '
        'در کشاورز بیست، هدف این صفحه فقط معرفی نام قطعه نیست؛ می‌خواهیم قبل از ثبت سفارش بدانید این محصول کجا به کار می‌آید، '
        'چه چیزهایی باید با شبکه شما تطبیق داده شود و هنگام نصب چه خطاهایی را بهتر است از همان ابتدا حذف کنید.'
    )
    body = f'<section style="{HERO}"><p style="margin:0 0 12px;">{intro}</p><div>{chips([p["label"], category, facts.get("brand"), facts.get("material")])}</div></section>'

    body += h2('چرا انتخاب دقیق این قطعه اهمیت دارد؟')
    body += f'<p>{esc(buyer_focus(p))} در یک شبکه آبیاری، قطعه کوچک هم می‌تواند روی سرعت نصب، آب‌بندی، قابلیت سرویس و هزینه توقف کار اثر بگذارد. به همین دلیل بهتر است قبل از خرید، محصول را با قطعه مقابل و شرایط واقعی محل نصب تطبیق دهید، نه اینکه فقط به شباهت ظاهری تکیه کنید.</p>'
    body += f'<div style="{NOTE}"><strong>نکته کاربردی:</strong> اگر بین دو سایز یا دو مدل مردد هستید، اندازه را از همان تجهیزی بگیرید که این محصول مستقیماً به آن متصل می‌شود؛ اندازه‌گیری از بخش دیگری از شبکه ممکن است شما را به انتخاب اشتباه برساند.</div>'

    body += h2('کاربرد و جایگاه محصول در شبکه')
    body += f'<p>{esc(p["use"])}. این محصول در گروه <strong>{esc(p["label"])}</strong> قرار می‌گیرد و زمانی ارزش واقعی خود را نشان می‌دهد که اجزای قبل و بعد آن از نظر سایز و نوع اتصال هماهنگ باشند. در پروژه‌های آبیاری، این هماهنگی باعث می‌شود مونتاژ تمیزتر انجام شود، سرویس بعدی ساده‌تر باشد و احتمال نشتی یا تنش مکانیکی کاهش پیدا کند.</p>'
    body += '<p>برای خرید حرفه‌ای، مسیر آب را از یک قطعه قبل تا یک قطعه بعد دنبال کنید. مشخص کنید آب از چه لوله یا تجهیزی وارد می‌شود، این قطعه چه نقشی دارد و بعد از آن چه اتصال یا لوله‌ای قرار می‌گیرد. همین نگاه سه‌مرحله‌ای معمولاً ابهام انتخاب را بسیار کمتر می‌کند.</p>'

    body += h2('مشخصات قابل اتکا از نام همین محصول')
    rows = [
        ('نام محصول', title),
        ('گروه کاربردی', p['label']),
        ('دسته فروشگاه', category),
    ]
    if facts.get('sizes'): rows.append(('سایز/ابعاد ذکرشده در نام', facts['sizes']))
    if facts.get('brand'): rows.append(('برند ذکرشده در نام', facts['brand']))
    if facts.get('material'): rows.append(('جنس ذکرشده در نام', facts['material']))
    if item.get('sku'): rows.append(('شناسه کالا (SKU)', item['sku']))
    table = ''.join(f'<tr><th style="text-align:right;padding:10px;border:1px solid #dbe8df;">{esc(k)}</th><td style="padding:10px;border:1px solid #dbe8df;">{esc(v)}</td></tr>' for k,v in rows)
    body += f'<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;background:#fff;">{table}</table></div>'
    body += f'<div style="{WARN}"><strong>برای جلوگیری از خرید اشتباه:</strong> اعداد و عبارت‌های بالا از نام فعلی همین محصول گرفته شده‌اند. برای تطبیق نهایی، {esc(p["choose"])} را روی تجهیز واقعی پروژه کنترل کنید.</div>'

    body += h2('راهنمای انتخاب؛ قبل از ثبت سفارش این موارد را چک کنید')
    body += f'<p>مهم‌ترین کنترل برای این محصول، <strong>{esc(p["choose"])}</strong> است. اگر اتصال رزوه‌ای دارید، نر یا ماده بودن رزوه و سایز آن را جدا از قطر لوله بررسی کنید. اگر قطعه برای لوله یا لی‌فلت است، قطر واقعی همان خط و روش مهار یا آب‌بندی را در نظر بگیرید. در قطعات یدکی نیز مدل مجموعه اصلی مهم‌تر از شباهت ظاهری است.</p>'
    body += '<ul style="padding-right:22px;"><li>نام و سایز روی قطعه قبلی یا نقشه اجرا را ثبت کنید.</li><li>نوع اتصال سمت ورودی و خروجی را مشخص کنید.</li><li>فضای نصب، امکان بازکردن برای سرویس و جهت جریان را در صورت مرتبط بودن بررسی کنید.</li><li>اگر چند سایز نزدیک در کارگاه دارید، قطعات را قبل از نصب نهایی کنار هم تطبیق دهید.</li><li>تعداد موردنیاز را با یک یا دو عدد ذخیره سرویس، فقط در صورت نیاز واقعی پروژه، برنامه‌ریزی کنید.</li></ul>'

    body += h2('نصب تمیز و مطمئن؛ ترتیب کار پیشنهادی')
    body += f'<p>{esc(p["install"])} سپس قبل از بهره‌برداری کامل، محل نصب را در شرایط کنترل‌شده بررسی کنید. اگر قطعه رزوه دارد، شروع رزوه باید با دست و بدون کجی انجام شود. اگر واشر یا اورینگ در مجموعه وجود دارد، سطح تماس باید تمیز، سالم و بدون پیچ‌خوردگی باشد. در اتصالات بست‌دار، سفت‌کردن یکنواخت از فشار یک‌طرفه جلوگیری می‌کند.</p>'
    body += '<ol style="padding-right:22px;"><li>آب یا فشار مسیر را ایمن متوقف کنید.</li><li>سطح و قطعات مقابل را تمیز و بازبینی کنید.</li><li>سایز و جهت نصب را یک بار دیگر تطبیق دهید.</li><li>مونتاژ را هم‌راستا و بدون اعمال نیروی ناگهانی انجام دهید.</li><li>مسیر را مرحله‌ای آبگیری کنید و محل اتصال را از نظر نشتی یا حرکت غیرعادی بررسی کنید.</li></ol>'

    body += h2('خطاهای رایجی که بهتر است قبل از نصب حذف شوند')
    body += '<p>بخش زیادی از مشکلات اتصالات آبیاری از خود قطعه شروع نمی‌شود؛ از تطبیق نادرست سایز، برش نامناسب لوله، کج‌بستن رزوه، قرارگیری غلط آب‌بند یا انتقال وزن و کشش خط به محل اتصال ایجاد می‌شود. سفت‌کردن بیش از اندازه نیز همیشه راه‌حل نشتی نیست و گاهی آسیب را بیشتر می‌کند. اگر بعد از نصب مشکل دیدید، به جای افزایش نیرو، علت را مرحله‌به‌مرحله پیدا کنید.</p>'
    body += f'<div style="{NOTE}"><strong>یک انتخاب مطمئن‌تر:</strong> برای <strong>{esc(title)}</strong> ابتدا قطعه مقابل را مشخص کنید، سپس سایز و نوع اتصال را تطبیق دهید و در پایان تعداد موردنیاز را ثبت کنید. این ترتیب، احتمال دوباره‌کاری را کاهش می‌دهد.</div>'

    body += h2('نگهداری و سرویس دوره‌ای')
    body += f'<p>بعد از راه‌اندازی، {esc(p["label"])} را در بازدیدهای دوره‌ای شبکه فراموش نکنید. نشتی ریز، شل‌شدن اتصال، تغییر شکل واشر، تجمع رسوب یا تنش لوله اگر زود دیده شود معمولاً ساده‌تر برطرف می‌شود. در پایان فصل یا هنگام سرویس خط، محل اتصال را تمیز کنید و قبل از مونتاژ مجدد، قطعات مصرفی یا آب‌بندی‌شونده را از نظر سلامت بررسی کنید.</p>'

    body += h2('چک‌لیست سریع خرید')
    body += '<div style="' + CARD + '"><ul style="padding-right:22px;margin:0;"><li>نام دقیق محصول با نیاز پروژه یکی است.</li><li>سایز یا سایزهای درج‌شده با قطعه مقابل تطبیق دارد.</li><li>نوع اتصال، رزوه یا روش نصب بررسی شده است.</li><li>تعداد موردنیاز مشخص است.</li><li>در صورت ابهام، عکس قطعه فعلی و اندازه‌ها برای مشاوره آماده است.</li></ul><p style="margin:14px 0 0;"><strong>برای خرید، پس از همین کنترل‌ها ثبت سفارش را انجام دهید تا انتخاب شما سریع‌تر و مطمئن‌تر باشد.</strong></p></div>'

    related_html, picks = render_related(item, resolved)
    body += related_html

    faqs = faq_items(title, p)
    body += h2(f'پرسش‌های پرتکرار درباره {title}')
    for q,a in faqs:
        body += f'<details style="{DETAIL}"><summary style="{SUMMARY}">{esc(q)}</summary><p style="margin:9px 0 0;">{esc(a)}</p></details>'

    body = f'<article dir="rtl" style="direction:rtl;text-align:right;font-family:inherit;line-height:2;color:#26352d;max-width:100%;">{body}</article>'
    short = (
        f'<div dir="rtl"><p><strong>{esc(title)}</strong> برای {esc(p["use"])} کاربرد دارد. '
        f'قبل از خرید، {esc(p["choose"])} را با قطعه موجود در پروژه تطبیق دهید. '
        f'{esc(p["install"])} اگر بین دو مدل یا سایز مردد هستید، عکس قطعه فعلی و اندازه‌های محل اتصال را آماده کنید تا انتخاب دقیق‌تری داشته باشید. '
        'پس از بررسی سازگاری و تعداد موردنیاز، می‌توانید ثبت سفارش را انجام دهید.</p></div>'
    )
    return body, short, picks, faqs


def seo_fields(item):
    title = item['title']
    focus = title
    suffix = ' | کشاورز بیست'
    seo_title = f'خرید {title}{suffix}'
    if len(seo_title) > 68:
        seo_title = f'{title}{suffix}'
    if len(seo_title) > 68:
        seo_title = seo_title[:68-len(suffix)].rstrip(' -|،') + suffix
    meta = f'{title}؛ راهنمای کاربرد، انتخاب سایز، سازگاری، نصب و پاسخ پرسش‌های خرید. برای انتخاب مطمئن‌تر و ثبت سفارش در کشاورز بیست بررسی کنید.'
    if len(meta) > 158:
        meta = meta[:155].rstrip(' ،؛-') + '…'
    return seo_title, meta, focus


def image_copy(title):
    alt = f'نمای محصول {title}'
    if len(alt) > 125:
        alt = alt[:122].rstrip(' -،') + '…'
    media_title = title
    caption = f'تصویر اصلی {title}؛ برای تطبیق نام، سایز و نوع قطعه پیش از ثبت سفارش.'
    description = (
        f'تصویر اصلی محصول {title} در کشاورز بیست. این تصویر برای شناسایی محصول و تطبیق ظاهری با قطعه موردنیاز پروژه استفاده می‌شود. '
        'برای انتخاب نهایی، نام دقیق کالا، سایز یا رزوه درج‌شده و نوع اتصال را با تجهیز واقعی شبکه مقایسه کنید؛ ظاهر عکس به‌تنهایی معیار کافی برای انتخاب سایز نیست.'
    )
    return alt, media_title, caption, description


def media_raw(obj, key):
    v = obj.get(key)
    if isinstance(v, dict):
        return norm(v.get('raw') or strip_tags(v.get('rendered', '')))
    return norm(v)


def update_media(image_id, title):
    alt, media_title, caption, description = image_copy(title)
    if not image_id:
        return {'ok': False, 'reason': 'no_featured_image', 'alt': '', 'extended': False}
    url = BASE + f'/wp-json/wp/v2/media/{image_id}?context=edit'
    before_code, before = request_json(url, auth=True)
    payload = {'alt_text': alt, 'title': media_title, 'caption': caption, 'description': description}
    code, after = request_json(BASE + f'/wp-json/wp/v2/media/{image_id}', method='POST', payload=payload, auth=True)
    if code == 200 and isinstance(after, dict):
        verify_code, verify = request_json(url, auth=True)
        checks = {
            'http_200': verify_code == 200,
            'source_url_preserved': (before.get('source_url') == verify.get('source_url')) if isinstance(before, dict) and isinstance(verify, dict) else False,
            'alt': norm(verify.get('alt_text')) == norm(alt) if isinstance(verify, dict) else False,
            'title': media_raw(verify, 'title') == norm(media_title) if isinstance(verify, dict) else False,
            'caption': media_raw(verify, 'caption') == norm(caption) if isinstance(verify, dict) else False,
            'description': media_raw(verify, 'description') == norm(description) if isinstance(verify, dict) else False,
        }
        return {'ok': all(checks.values()), 'extended': True, 'attachment_id': image_id, 'alt': alt, 'caption': caption, 'description': description, 'checks': checks}
    ac, ar = bridge({'mode':'apply','resource':'attachment','id':image_id,'changes':{'alt':alt}})
    return {'ok': ac == 200 and isinstance(ar, dict) and ar.get('ok'), 'extended': False, 'attachment_id': image_id, 'alt': alt, 'fallback_http': ac, 'direct_media_http': code}


def public_health(url, title):
    code, page = request_text(url)
    low = page.lower()
    robots_noindex = bool(re.search(r'<meta[^>]+name=["\']robots["\'][^>]+content=["\'][^"\']*noindex', low, flags=re.I))
    schema_product = bool(re.search(r'["\']@type["\']\s*:\s*(?:["\']product["\']|\[[^\]]*["\']product["\'])', page, flags=re.I))
    canonical_ok = canonical(url) in canonical_matches(page)
    title_token = norm(title)[:28]
    title_present = title_token in norm(strip_tags(page)) if title_token else False
    return {'http_200': code == 200, 'indexable_meta': not robots_noindex, 'product_schema': schema_product, 'canonical_ok': canonical_ok, 'title_present': title_present}


def canonical_matches(page):
    vals = re.findall(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)', page, flags=re.I)
    vals += re.findall(r'<link[^>]+href=["\']([^"\']+)["\'][^>]+rel=["\']canonical["\']', page, flags=re.I)
    out = set()
    for x in vals:
        try:
            out.add(canonical(x))
        except Exception:
            pass
    return out


def resolve_all(batch, catalog):
    resolved = []
    for spec in batch['products']:
        expected_url = canonical(spec['url'])
        pid = catalog.get(expected_url)
        if not pid:
            raise RuntimeError(f'catalog id not found for P{spec.get("priority")}: {expected_url}')
        current = store_product(pid)
        if canonical(current['url']) != expected_url:
            raise RuntimeError(f'url mismatch P{spec.get("priority")}: {current["url"]} != {expected_url}')
        title = norm(current['name'])
        if not title:
            raise RuntimeError(f'empty current title {pid}')
        profile = infer_profile(title)
        resolved.append({
            'priority': int(spec['priority']), 'id': pid, 'url': current['url'], 'title': title,
            'sku': current.get('sku',''), 'categories': current.get('categories') or [],
            'image_id': current.get('image_id') or 0, 'profile': profile, 'facts': explicit_facts(title),
        })
    if len(resolved) != 50 or len({x['id'] for x in resolved}) != 50:
        raise RuntimeError(f'expected 50 unique products, got {len(resolved)} rows / {len({x["id"] for x in resolved})} ids')
    return resolved


def process(item, resolved, outdir):
    pid = item['id']
    before_code, before = bridge({'mode':'inspect','resource':'product','id':pid,'changes':{}})
    if before_code != 200 or not isinstance(before, dict) or not before.get('ok'):
        raise RuntimeError(f'inspect failed {pid}: {before_code}')
    before_wp = before.get('before', {})
    before_store = store_product(pid)

    body, short, related, faqs = render_product(item, resolved)
    if any(x in body for x in FORBIDDEN):
        raise RuntimeError(f'forbidden internal copy detected {pid}')
    if len(faqs) != 8 or body.count('<details') != 8:
        raise RuntimeError(f'faq count invalid {pid}')
    wc = word_count(body)
    swc = word_count(short)
    if wc < 760 or swc < 70:
        raise RuntimeError(f'content too short {pid}: body={wc}, short={swc}')

    seo_title, meta, focus = seo_fields(item)
    payload = {'mode':'apply','resource':'product','id':pid,'changes':{
        'content': body, 'excerpt': short,
        'yoast_title': seo_title, 'yoast_metadesc': meta, 'yoast_focuskw': focus,
    }}
    code, response = bridge(payload)
    if code != 200 or not isinstance(response, dict) or not response.get('ok'):
        raise RuntimeError(f'product apply failed {pid}: {code} {response}')

    media = update_media(item.get('image_id'), item['title'])

    after_code, after = bridge({'mode':'inspect','resource':'product','id':pid,'changes':{}})
    after_wp = after.get('before', {}) if isinstance(after, dict) else {}
    after_store = store_product(pid)
    actual = after_wp.get('content', '')
    health = public_health(item['url'], item['title'])

    checks = {
        'inspect_http_200': after_code == 200,
        'title_preserved': norm(after_store.get('name')) == norm(before_store.get('name')),
        'url_preserved': canonical(after_store.get('url')) == canonical(before_store.get('url')) == canonical(item['url']),
        'slug_preserved': norm(after_wp.get('slug')) == norm(before_wp.get('slug')),
        'price_preserved': after_store.get('prices') == before_store.get('prices'),
        'stock_preserved': after_store.get('is_in_stock') == before_store.get('is_in_stock') and after_store.get('low_stock_remaining') == before_store.get('low_stock_remaining'),
        'status_preserved': norm(after_wp.get('status')) == norm(before_wp.get('status')),
        'content_updated': word_count(actual) >= 760 and not any(x in actual for x in FORBIDDEN),
        'short_updated': word_count(after_wp.get('excerpt','')) >= 70,
        'faq_8': actual.count('<details') == 8,
        'internal_links': actual.count('/product/') >= min(3, len(related)),
        'yoast_title': norm(after_wp.get('yoast_title')) == norm(seo_title),
        'yoast_meta': norm(after_wp.get('yoast_metadesc')).startswith(norm(meta)[:100]),
        'focuskw': norm(after_wp.get('yoast_focuskw')) == norm(focus),
        'image_alt': bool(media.get('ok')),
        'public_http_200': health['http_200'],
        'public_indexable': health['indexable_meta'],
        'public_canonical': health['canonical_ok'],
        'public_product_schema': health['product_schema'],
        'public_title_present': health['title_present'],
    }
    critical = [k for k,v in checks.items() if not v and k not in ('public_product_schema',)]
    result = {
        'priority': item['priority'], 'id': pid, 'title': item['title'], 'url': item['url'],
        'profile': item['profile']['label'], 'body_word_count': wc, 'short_word_count': swc,
        'seo_title': seo_title, 'meta_description': meta, 'focus_keyword': focus,
        'faq_count': 8, 'related': [{'id': x['id'], 'title': x['title'], 'url': x['url']} for x in related],
        'media': media, 'public_health': health, 'checks': checks,
        'validation_passed': not critical, 'warnings': [k for k,v in checks.items() if not v],
        'preserved': {'name': after_store.get('name'), 'url': after_store.get('url'), 'prices': after_store.get('prices'), 'is_in_stock': after_store.get('is_in_stock'), 'status': after_wp.get('status')},
    }
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, f'{item["priority"]}-{pid}.json'), 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return result


def main():
    if len(sys.argv) < 3:
        raise SystemExit('usage: priority72_121_refresh_builder.py batch.json outdir')
    batch = json.load(open(sys.argv[1], encoding='utf-8'))
    catalog = load_catalog()
    resolved = resolve_all(batch, catalog)
    outdir = sys.argv[2]
    results = []
    errors = []
    for item in resolved:
        print(f'Processing P{item["priority"]} id={item["id"]} {item["title"]}', flush=True)
        try:
            results.append(process(item, resolved, outdir))
        except Exception as exc:
            errors.append({'priority': item['priority'], 'id': item['id'], 'title': item['title'], 'url': item['url'], 'error': str(exc)})
            print(f'ERROR P{item["priority"]}: {exc}', file=sys.stderr, flush=True)
        time.sleep(0.2)
    summary = {
        'ok': len(errors) == 0 and len(results) == 50 and all(x.get('validation_passed') for x in results),
        'requested': 50, 'processed': len(results), 'errors': errors,
        'passed': sum(1 for x in results if x.get('validation_passed')),
        'extended_media_metadata_ok': sum(1 for x in results if x.get('media',{}).get('extended') and x.get('media',{}).get('ok')),
        'image_alt_ok': sum(1 for x in results if x.get('media',{}).get('ok')),
        'product_schema_detected': sum(1 for x in results if x.get('public_health',{}).get('product_schema')),
        'products': results,
    }
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, 'summary.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps({k:v for k,v in summary.items() if k != 'products'}, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(2)
    if not summary['ok']:
        raise SystemExit(3)


if __name__ == '__main__':
    main()
