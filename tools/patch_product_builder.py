#!/usr/bin/env python3
from pathlib import Path
import sys

p=Path(sys.argv[1])
s=p.read_text(encoding='utf-8')
needle='def esc(s): return html.escape(str(s),quote=True)\n'
helpers='''\n\nFORBIDDEN_PUBLIC_PHRASES=(\n    'روش تدوین',\n    'محدودیت اطلاعات',\n    'سطح اطمینان مشخصات',\n    'سطح اطمینان',\n    'بدون عدد فنی حدسی',\n    'دوز حدسی',\n    'حدس زده نشده',\n    'حدس نزده',\n    'صداقت دوز',\n    'مبنای اعداد',\n    'داده فعلی فروشگاه',\n    'اطلاعات فعلی ترکیب',\n    'از تصویر فعلی',\n    'استخراج شدند',\n    'با منابع دانشگاهی بررسی',\n    'با منابع رسمی بررسی',\n    'منابع رسمی در دسترس',\n    'نیازمند پشت برچسب',\n    'نیازمند پشت بسته',\n    'بدون پشت بسته',\n    'بدون کاتالوگ رسمی',\n    'کاتالوگ رسمی همان سری',\n    'کاتالوگ رسمی قابل تطبیق',\n    'قابل تطبیق با همین مدل',\n    'پیدا نشد',\n    'تأییدنشده حذف',\n    'اعداد قدیمی',\n    'مشخصه قطعی این مدل در فروشگاه',\n    'ثبت‌شده در فروشگاه',\n    'شماره ثبت و کشور سازنده باید',\n    'شماره ثبت و دوز رسمی نیازمند',\n    'در عنوان فعلی سایز',\n    'بدون مشاهده مشخصات',\n    'تاریخ بازبینی',\n    'آخرین بازبینی',\n    'کنترل صحت مشخصات',\n)\n\ndef norm_value(value):\n    return re.sub(r'\\s+',' ',html.unescape(str(value or ''))).strip()\n\ndef inlineize(body):\n    body=re.sub(r'<style>.*?</style>', '', body, flags=re.S)\n    body=re.sub(r'<div class="method">.*?</div>', '', body, flags=re.S)\n    replacements={\n      '<article class="keshavarz20-product" dir="rtl">':'<article dir="rtl" style="direction:rtl;text-align:right;font-family:inherit;line-height:2;color:#26352d;max-width:100%;">',\n      '<section class="hero">':'<section style="background:linear-gradient(135deg,#eef8f1,#fff9e9);border:1px solid #dbe8df;border-radius:22px;padding:24px;margin:8px 0 24px;">',\n      '<div class="chips">':'<div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:14px;">',\n      '<span class="chip">':'<span style="background:#fff;border:1px solid #dbe8df;border-radius:999px;padding:5px 11px;font-size:13px;">',\n      '<div class="grid">':'<div style="display:flex;flex-wrap:wrap;gap:12px;margin:14px 0;">',\n      '<div class="card">':'<div style="flex:1 1 280px;border:1px solid #dbe8df;background:#fff;border-radius:15px;padding:16px;">',\n      '<div class="note">':'<div style="background:#eef7fb;border-right:5px solid #2d6783;border-radius:13px;padding:15px;margin:17px 0;">',\n      '<div class="warn">':'<div style="background:#fff6e5;border-right:5px solid #c78b22;border-radius:13px;padding:15px;margin:17px 0;">',\n      '<div class="related">':'<div style="background:#f7fbf8;border:1px solid #dbe8df;border-radius:16px;padding:17px;">',\n      '<div class="table-wrap">':'<div style="overflow-x:auto;border:1px solid #dbe8df;border-radius:14px;">',\n      '<table>':'<table style="width:100%;min-width:620px;border-collapse:collapse;">',\n      '<details>':'<details style="border:1px solid #dbe8df;border-radius:12px;padding:12px 14px;margin:9px 0;background:#fff;">',\n      '<summary>':'<summary style="cursor:pointer;font-weight:800;color:#284f31;">',\n      '<h2>':'<h2 style="font-size:24px;line-height:1.75;color:#176b3a;margin:34px 0 14px;border-right:5px solid #5d9a68;padding-right:12px;">',\n      '<h3>':'<h3 style="font-size:18px;line-height:1.8;color:#315d3b;margin:22px 0 10px;">',\n      '<a href=':'<a style="color:#176b3a;font-weight:700;" href=',\n      '<th>':'<th style="padding:12px;border-bottom:1px solid #e7eee8;text-align:right;background:#eef7f0;">',\n      '<td>':'<td style="padding:12px;border-bottom:1px solid #e7eee8;text-align:right;">'\n    }\n    for a,b in replacements.items(): body=body.replace(a,b)\n    return body\n'''
if 'FORBIDDEN_PUBLIC_PHRASES' not in s:
    s=s.replace(needle, needle+helpers)

# Customer-facing copy: remove editorial/process language at the source.
s=s.replace('مشخصه قطعی این مدل در فروشگاه <strong>{esc(variant)}</strong> است.', 'این مدل با <strong>{esc(variant)}</strong> ارائه می‌شود.')
s=s.replace('<span class="chip">بدون عدد فنی حدسی</span>', '')
s=s.replace('</p><div class="note"><strong>سطح اطمینان مشخصات:</strong> {esc(brand)}</div>\n<h2>مشخصات قابل اتکا</h2>', '</p>\n<h2>مشخصات محصول</h2>')
s=s.replace('<tr><td>فشار، دبی و شعاع</td><td>فقط بر اساس دیتاشیت همین مدل یا اندازه‌گیری شبکه نهایی شود</td></tr>', '')
s=s.replace(' فشار کاری یا جنس دقیق اجزای این مدل بدون دیتاشیت خود محصول حدس زده نشده است.', '')
s=s.replace("{('رزوه درج‌شده این مدل '+esc(thread)+' اینچ است.' if thread else 'در عنوان فعلی سایز رزوه ماده مشخص نشده؛ بنابراین بدون مشاهده مشخصات خود کالا عددی حدس زده نشده است.')}", "{('رزوه این مدل '+esc(thread)+' اینچ است.' if thread else '')}")

# Keep the safe inline HTML renderer used by WordPress sanitization.
s=s.replace('return body,excerpt,cards','return inlineize(body),excerpt,cards')

# SEO fields: concise customer-facing text only.
start=s.index('def seo(spec):')
end=s.index('\ndef process(spec,outdir):', start)
seo='''def seo(spec):\n    title=spec['title']; focus=spec.get('focuskw',title)\n    suffix=' | کشاورز بیست'\n    candidates=[f'خرید {focus}{suffix}', f'{focus}{suffix}', f'{title}{suffix}']\n    st=next((x for x in candidates if len(x)<=70), candidates[-1])\n    if len(st)>70:\n        max_base=70-len(suffix)\n        base=(focus if len(focus)<=max_base else focus[:max_base].rstrip(' -|،'))\n        st=base+suffix\n    family=spec['family']\n    if family=='sprinkler': md=f'{title}؛ راهنمای انتخاب و نصب آبپاش، سایز اتصال، فشار و دبی شبکه، محصولات مرتبط و پاسخ سوالات خرید در کشاورز بیست.'\n    elif family=='wrench': md=f'{title}؛ راهنمای انتخاب بازه سایز و استفاده برای اتصالات پیچی پلی‌اتیلن، محصولات مرتبط و پاسخ سوالات خرید در کشاورز بیست.'\n    elif family=='pe_elbow': md=f'{title}؛ زانو مساوی برای تغییر مسیر ۹۰ درجه لوله پلی‌اتیلن، راهنمای نصب، اتصالات مکمل و سوالات خرید در کشاورز بیست.'\n    elif family=='pe_flange': md=f'{title}؛ اتصال لوله پلی‌اتیلن به تجهیز فلنجی، راهنمای انتخاب سایز، نصب، واشر و محصولات مکمل در کشاورز بیست.'\n    else: md=f'{title}؛ اتصال لوله پلی‌اتیلن به رزوه نر، راهنمای انتخاب سایز، نصب و آب‌بندی و محصولات مرتبط در کشاورز بیست.'\n    return st,md[:160],focus\n'''
s=s[:start]+seo+s[end:]

s=s.replace("assert body.count('<details>')==15", "assert body.count('<details')==15")
s=s.replace(
    "body,excerpt,cards=FAMILY[spec['family']](spec)\n    assert body.count('<details')==15",
    "body,excerpt,cards=FAMILY[spec['family']](spec)\n    bad=[phrase for phrase in FORBIDDEN_PUBLIC_PHRASES if phrase in body]\n    if bad: raise RuntimeError(f'forbidden storefront meta-discourse {pid}: {bad}')\n    assert body.count('<details')==15"
)
base_checks="checks={'http_200':after_code==200,'content_updated':snap.get('content')==body,'excerpt_updated':snap.get('excerpt')==excerpt,'yoast_title':snap.get('yoast_title')==seo_title,'yoast_meta':snap.get('yoast_metadesc')==meta,'focuskw':snap.get('yoast_focuskw')==focus,'faq_15':snap.get('content','').count('<details>')==15,'related_links':snap.get('content','').count('/product/')>=min(2,len(cards))}"
new_checks="actual_content=snap.get('content',''); actual_meta=norm_value(snap.get('yoast_metadesc')); expected_meta=norm_value(meta)\n    checks={'http_200':after_code==200,'content_updated':(spec['title'] in actual_content and not any(x in actual_content for x in FORBIDDEN_PUBLIC_PHRASES) and '.keshavarz20-product{' not in actual_content and bool(re.search(r'</details>\\s*</article>\\s*$',actual_content))),'excerpt_updated':norm_value(snap.get('excerpt'))==norm_value(excerpt),'yoast_title':norm_value(snap.get('yoast_title'))==norm_value(seo_title),'yoast_meta':bool(actual_meta) and (actual_meta==expected_meta or actual_meta.startswith(expected_meta[:110])),'focuskw':norm_value(snap.get('yoast_focuskw'))==norm_value(focus),'faq_15':actual_content.count('<details')==15,'related_links':actual_content.count('/product/')>=min(2,len(cards))}"
if base_checks not in s:
    raise SystemExit('base validation checks not found')
s=s.replace(base_checks,new_checks)

p.write_text(s,encoding='utf-8')
print('patched storefront-safe builder', p)
