#!/usr/bin/env python3
import re


def install_patch(b):
    """Keep explicit nursery equipment (for example seedling trays) out of the live-plant route."""
    original_infer = b.infer_profile
    original_render = b.render_product
    original_seo = b.seo_fields
    original_image = b.image_copy
    original_related = b.render_related
    original_faq = b.faq_items

    def canon(value):
        return b.norm(value).lower().replace('ك', 'ک').replace('ي', 'ی').replace('ى', 'ی').replace('\u200c', ' ')

    def looks_nursery_equipment(title):
        t = canon(title)
        return any(token in t for token in ('سینی نشاء', 'سینی نشا', 'سيني نشاء', 'سيني نشا'))

    def infer_profile(title, categories=None):
        if looks_nursery_equipment(title):
            return {
                'family': 'nursery_equipment',
                'label': 'تجهیزات تولید نشاء',
                'use': 'مدیریت منظم بستر و محل استقرار اولیه بذر یا گیاهچه در فرایند تولید نشاء، با توجه به تعداد حفره و مشخصات واقعی همان سینی',
                'choose': 'تعداد حفره درج‌شده، ابعاد واقعی سینی و حفره در صورت تأیید، شکل زهکش، استحکام موردنیاز، نوع بستر، روش جابه‌جایی و سازگاری با خط تولید یا فضای گلخانه',
                'install': 'سینی را روی سطح پایدار و قابل زهکشی قرار دهید، حفره‌ها را بدون فشردگی نامناسب بستر آماده کنید و روش آبیاری و جابه‌جایی را با نوع گیاه و بستر واقعی هماهنگ کنید.'
            }
        return original_infer(title, categories)

    def hole_facts(title):
        t = canon(title)
        holes = ''
        package = ''
        m = re.search(r'(?<!\d)(\d{2,4})\s*حفره', t)
        if m:
            holes = m.group(1) + ' حفره'
        m = re.search(r'بسته\s*(\d+)\s*(?:عددی|عدد)?', t)
        if m:
            package = m.group(1) + ' عدد'
        return holes, package

    def faq_items(title, profile):
        if profile.get('family') != 'nursery_equipment':
            return original_faq(title, profile)
        return [
            (f'{title} چه کاربردی دارد؟', 'برای استقرار منظم بستر و گیاهچه در مرحله تولید نشاء استفاده می‌شود. تعداد حفره و مشخصات واقعی سینی باید با نوع کشت و روش مدیریت گلخانه تطبیق داده شود.'),
            ('تعداد حفره چه اثری در انتخاب دارد؟', 'تعداد حفره یکی از مشخصات اصلی است، اما به‌تنهایی کافی نیست؛ حجم واقعی هر حفره، ابعاد سینی، نوع گیاه، مدت ماندگاری نشاء در سینی و روش آبیاری نیز مهم‌اند.'),
            ('آیا می‌توان اندازه حفره را از تعداد حفره حدس زد؟', 'خیر. دو سینی با تعداد حفره مشابه می‌توانند ابعاد و حجم سلول متفاوتی داشته باشند. اگر این مشخصات روی محصول درج نشده، باید جداگانه تأیید شوند.'),
            ('برای زهکشی چه چیزی را بررسی کنیم؟', 'وجود و شکل سوراخ‌های زهکش باید با بستر و برنامه آبیاری سازگار باشد تا آب اضافی امکان خروج داشته باشد؛ کیفیت زهکش را فقط از نام محصول نمی‌توان قطعی دانست.'),
            ('برای جابه‌جایی سینی چه نکته‌ای مهم است؟', 'سینی را از نقاطی بگیرید که کمترین خم‌شدگی ایجاد شود و از جابه‌جایی خشن، به‌خصوص پس از آبیاری و سنگین‌شدن بستر، جلوگیری کنید.'),
            ('آیا این سینی برای هر نوع بذر مناسب است؟', 'خیر. انتخاب سینی باید با اندازه بذر، سرعت رشد ریشه، مدت پرورش نشاء و حجم موردنیاز هر گیاهچه تطبیق داده شود.'),
            ('قبل از استفاده مجدد چه کاری لازم است؟', 'سینی باید از بقایای بستر و ریشه پاک شود و روش شست‌وشو یا ضدعفونی متناسب با جنس واقعی سینی و پروتکل بهداشتی مجموعه انجام شود؛ ماده یا غلظت مشخص بدون منبع همان محصول توصیه نمی‌شود.'),
            ('قبل از سفارش چه مشخصاتی را تأیید کنیم؟', 'تعداد حفره، تعداد سینی در بسته در صورت درج، ابعاد سینی و سلول در صورت نیاز، وضعیت پانچ یا زهکش و سازگاری با تجهیزات موجود گلخانه را تأیید کنید.'),
        ]

    def render_related(current, resolved):
        if (current.get('profile') or {}).get('family') != 'nursery_equipment':
            return original_related(current, resolved)
        same = [x for x in resolved if x['id'] != current['id'] and (x.get('profile') or {}).get('family') == 'nursery_equipment']
        near = sorted([x for x in resolved if x['id'] != current['id']], key=lambda x: abs(int(x['priority']) - int(current['priority'])))
        picks = []
        seen = set()
        for x in same + near:
            if x['id'] not in seen:
                picks.append(x); seen.add(x['id'])
            if len(picks) == 4:
                break
        lis = ''.join(f'<li><a style="{b.LINK}" href="{b.esc(x["url"])}">{b.esc(x["title"])}</a></li>' for x in picks)
        return f'{b.h2("محصولات مرتبط برای تکمیل فرایند نشاء")}<div style="{b.CARD}"><p>برای مقایسه، تعداد حفره، شکل عرضه و نقش هر محصول در تولید یا انتقال نشاء را کنار هم بررسی کنید.</p><ul style="padding-right:22px;">{lis}</ul></div>', picks

    def render_product(item, resolved):
        p = item.get('profile') or {}
        if p.get('family') != 'nursery_equipment':
            return original_render(item, resolved)
        title = item['title']
        categories = '، '.join(item.get('categories') or []) or 'تجهیزات تولید نشاء'
        holes, package = hole_facts(title)
        chips = [p['label'], categories, holes, package]
        body = f'<section style="{b.HERO}"><p><strong>{b.esc(title)}</strong> یک تجهیز برای مدیریت مرحله تولید نشاء است. انتخاب حرفه‌ای سینی فقط با شمردن حفره‌ها تمام نمی‌شود؛ اندازه و حجم واقعی سلول، زهکش، نوع بستر، مدت نگهداری گیاهچه و روش جابه‌جایی باید با برنامه کشت هماهنگ باشند. کشاورز بیست مشخصاتی را که روی نام یا داده معتبر همین محصول وجود ندارد حدس نمی‌زند.</p><div>{b.chips(chips)}</div></section>'
        body += b.h2('مشخصات قابل اتکا از همین محصول')
        rows = [('نام محصول', title), ('گروه کاربردی', p['label']), ('دسته فروشگاه', categories)]
        if holes: rows.append(('تعداد حفره درج‌شده در نام', holes))
        if package: rows.append(('تعداد درج‌شده برای بسته', package))
        table = ''.join(f'<tr><th style="text-align:right;padding:10px;border:1px solid #dbe8df;">{b.esc(k)}</th><td style="padding:10px;border:1px solid #dbe8df;">{b.esc(v)}</td></tr>' for k,v in rows)
        body += f'<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;background:#fff;">{table}</table></div>'
        body += f'<div style="{b.WARN}"><strong>نکته:</strong> تعداد حفره با حجم سلول یکی نیست. اگر ابعاد سلول یا سینی برای شما حیاتی است، آن را از مشخصات واقعی کالا تأیید کنید و از روی تعداد حفره تخمین نزنید.</div>'
        body += b.h2('چطور سینی مناسب را انتخاب کنیم؟')
        body += '<p>انتخاب به نوع گیاه، اندازه بذر، سرعت رشد ریشه، مدت زمانی که گیاهچه در سینی می‌ماند و روش آبیاری وابسته است. سینی پرتراکم می‌تواند برای بعضی برنامه‌های تولید مناسب باشد و برای برنامه‌ای دیگر محدودیت ایجاد کند؛ بنابراین هیچ تعداد حفره‌ای به‌صورت عمومی «بهترین» نیست.</p><p>اگر سینی باید با میز، ترولی، دستگاه بذرکار یا تجهیزات دیگر هماهنگ شود، ابعاد بیرونی و هندسه واقعی آن نیز باید کنترل شود. این اطلاعات را فقط وقتی قطعی بدانید که در مشخصات همان محصول تأیید شده باشد.</p>'
        body += b.h2('بستر، زهکشی و آبیاری')
        body += '<p>بستر باید متناسب با گیاه و سیستم تولید انتخاب شود و داخل حفره‌ها یکنواخت قرار گیرد؛ فشردگی بیش از حد می‌تواند رفتار آب و هوا را تغییر دهد. زهکش مناسب نیز برای خروج آب اضافی اهمیت دارد. تعداد، قطر یا عملکرد دقیق سوراخ‌ها از روی نام محصول قابل استنباط نیست و در صورت اهمیت باید روی کالای واقعی بررسی شود.</p>'
        body += b.h2('جابه‌جایی و دوام در کار روزانه')
        body += '<p>سینی پر از بستر و آب وزن بیشتری دارد و هنگام جابه‌جایی ممکن است خم شود. سینی را از نقاط مناسب نگه دارید، از کشیدن روی سطوح زبر یا فشار نقطه‌ای خودداری کنید و قبل از استفاده صنعتی، تناسب آن را با روش حمل و چیدمان مجموعه بررسی کنید.</p>'
        body += b.h2('بهداشت و استفاده مجدد')
        body += '<p>اگر سینی برای استفاده مجدد در نظر گرفته می‌شود، پاک‌کردن بقایای ریشه و بستر و اجرای پروتکل بهداشتی مجموعه اهمیت دارد. نوع ماده شوینده یا ضدعفونی‌کننده باید با جنس واقعی سینی و دستور معتبر سازگار باشد؛ جنس پلیمر یا مقاومت شیمیایی از روی ظاهر یا نام کوتاه کالا فرض نمی‌شود.</p>'
        body += b.h2('چک‌لیست قبل از سفارش')
        body += '<div style="' + b.CARD + '"><ul style="padding-right:22px;margin:0;"><li>تعداد حفره را با برنامه تولید تطبیق دهید.</li><li>در صورت نیاز، ابعاد بیرونی و حجم سلول را جداگانه تأیید کنید.</li><li>وضعیت پانچ یا زهکش را بررسی کنید.</li><li>تعداد واقعی سینی در بسته را با نام و اطلاعات فروش تطبیق دهید.</li><li>سازگاری با میز، ترولی یا تجهیزات بذرکاری موجود را کنترل کنید.</li><li>برای استفاده مجدد، روش شست‌وشو و دوام موردنیاز مجموعه را در نظر بگیرید.</li></ul></div>'
        related_html, related = render_related(item, resolved)
        body += related_html
        body += b.h2('پرسش‌های متداول')
        for q,a in faq_items(title, p):
            body += f'<details style="{b.FAQ}"><summary style="font-weight:700;cursor:pointer;">{b.esc(q)}</summary><p style="margin:10px 0 0;">{b.esc(a)}</p></details>'
        body += b.h2('جمع‌بندی کشاورز بیست')
        body += '<p>برای سینی نشاء، تعداد حفره نقطه شروع مقایسه است، نه پایان آن. ابعاد واقعی، زهکش، نوع بستر، روش آبیاری و نحوه جابه‌جایی تعیین می‌کنند یک سینی در فرایند شما چقدر کاربردی باشد. مشخصات تأییدنشده را حدس نزنید و قبل از سفارش، مواردی را که روی خط تولید یا کیفیت نشاء اثر مستقیم دارند قطعی کنید.</p>'
        short = f'<p><strong>{b.esc(title)}</strong> برای مدیریت منظم مرحله تولید نشاء است. پیش از خرید، تعداد حفره، ابعاد واقعی در صورت نیاز، وضعیت زهکش، تعداد بسته و سازگاری با فرایند تولید خود را بررسی کنید.</p>'
        return body, short, related

    def seo_fields(title, profile):
        if profile.get('family') != 'nursery_equipment':
            return original_seo(title, profile)
        key = title
        seo_title = f'خرید {title} | راهنمای انتخاب سینی نشاء | کشاورز بیست'
        if len(seo_title) > 68:
            seo_title = f'خرید {title} | کشاورز بیست'
        meta = f'{title}؛ راهنمای بررسی تعداد حفره، زهکش، ابعاد موردنیاز، بستر و نکات جابه‌جایی برای انتخاب دقیق‌تر تجهیزات تولید نشاء.'
        if len(meta) > 165:
            meta = meta[:162].rstrip(' ،؛') + '…'
        return seo_title, meta, key

    def image_copy(title):
        if not looks_nursery_equipment(title):
            return original_image(title)
        alt = f'تصویر محصول {title}'
        if len(alt) > 125:
            alt = alt[:122].rstrip(' -،') + '…'
        caption = f'تصویر اصلی {title}؛ تعداد حفره و شکل واقعی سینی را پیش از سفارش بررسی کنید.'
        description = f'تصویر اصلی محصول {title} در کشاورز بیست. تصویر برای شناسایی ظاهر سینی و تطبیق نام و تعداد حفره استفاده می‌شود. ابعاد سلول، جنس، ضخامت، دوام و سایر مشخصات فقط در صورت درج یا تأیید معتبر همان کالا قطعی هستند.'
        return alt, title, caption, description

    b.infer_profile = infer_profile
    b.render_product = render_product
    b.seo_fields = seo_fields
    b.image_copy = image_copy
    b.render_related = render_related
    b.faq_items = faq_items
    b._k21_nursery_equipment_patch_installed = True
