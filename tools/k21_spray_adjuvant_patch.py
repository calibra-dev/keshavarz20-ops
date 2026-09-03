#!/usr/bin/env python3


def install_patch(b):
    """Route explicit spray-soap / spray-adjuvant products conservatively."""
    original_infer = b.infer_profile
    original_render = b.render_product
    original_seo = b.seo_fields
    original_image = b.image_copy
    original_related = b.render_related
    original_faq = b.faq_items

    def canon(value):
        return (
            b.norm(value)
            .lower()
            .replace('ك', 'ک')
            .replace('ي', 'ی')
            .replace('ى', 'ی')
            .replace('\u200c', ' ')
        )

    def looks_adjuvant(title):
        t = canon(title)
        return (
            'صابون محلول پاشی' in t
            or 'صابون محلولپاشی' in t
            or 'صابون محلول پاش' in t
        )

    def infer_profile(title, categories=None):
        if looks_adjuvant(title):
            return {
                'family': 'spray_adjuvant',
                'label': 'کمک‌ماده محلول‌پاشی',
                'use': 'بررسی یک کمک‌ماده یا صابون محلول‌پاشی برای استفاده در برنامه محلول‌پاشی، فقط پس از تطبیق برچسب همان محصول با هدف مصرف و ترکیبات همراه',
                'choose': 'نام و نوع دقیق محصول، ترکیبات یا ماهیت درج‌شده روی برچسب، هدف مصرف مجاز، مقدار مصرف، محدودیت‌ها، کیفیت آب و سازگاری اعلام‌شده با ترکیبات همراه',
                'install': 'مقدار، ترتیب اختلاط و شرایط مصرف را فقط از برچسب رسمی همان محصول و توصیه فنی معتبر بگیرید و پیش از اختلاط گسترده، سازگاری را مطابق دستور معتبر همان ترکیب بررسی کنید.',
            }
        return original_infer(title, categories)

    def faq_items(title, profile):
        if profile.get('family') != 'spray_adjuvant':
            return original_faq(title, profile)
        return [
            (
                f'{title} در چه گروهی قرار می‌گیرد؟',
                'در این صفحه به‌عنوان کمک‌ماده یا صابون محلول‌پاشی بررسی می‌شود. صرف قرارگرفتن یک کالا در دسته قدیمی سم یا کود، برای تعیین ماهیت فنی آن کافی نیست و برچسب همان محصول مرجع اصلی است.',
            ),
            (
                'آیا این محصول حشره‌کش یا قارچ‌کش است؟',
                'از نام محصول به‌تنهایی چنین نتیجه‌ای نمی‌گیریم. اگر روی برچسب رسمی همان محصول کارکرد یا ثبت مشخصی درج شده باشد باید همان اطلاعات معتبر بررسی شود؛ بدون آن، ادعای آفت‌کشی یا بیماری‌کشی ساخته نمی‌شود.',
            ),
            (
                'آیا می‌توان آن را با هر کود یا سم مخلوط کرد؟',
                'خیر. سازگاری عمومی قابل فرض نیست. ترکیبات همراه، کیفیت آب، pH، فرمولاسیون و دستور برچسب می‌توانند روی سازگاری اثر بگذارند. فقط به دستور معتبر همان ترکیب اتکا کنید.',
            ),
            (
                'مقدار مصرف چقدر است؟',
                'مقدار مصرف باید از برچسب همان بسته یا توصیه فنی معتبر برای کاربرد مشخص گرفته شود. عدد عمومی یا حدسی در این صفحه ارائه نمی‌شود.',
            ),
            (
                'کیفیت آب در محلول‌پاشی مهم است؟',
                'بله، ویژگی‌های آب می‌تواند رفتار محلول را تغییر دهد؛ اما اصلاح آب یا مقدار هر افزودنی باید براساس داده واقعی آب و دستور معتبر محصول انجام شود.',
            ),
            (
                'برای ترتیب اختلاط چه کنیم؟',
                'ترتیب اختلاط را از برچسب محصولات و دستور معتبر برنامه محلول‌پاشی بگیرید. ترتیب یکسان برای همه فرمولاسیون‌ها قابل توصیه نیست.',
            ),
            (
                'آیا قبل از مصرف گسترده تست سازگاری لازم است؟',
                'اگر دستور معتبر محصول یا ترکیب چنین بررسی‌ای را توصیه می‌کند، آن را طبق همان روش انجام دهید. نتیجه یک تست محدود نیز جایگزین رعایت برچسب و محدودیت‌های رسمی نیست.',
            ),
            (
                'قبل از سفارش چه اطلاعاتی را کنترل کنیم؟',
                'نام دقیق محصول، حجم یا وزن بسته، ترکیبات یا ماهیت درج‌شده، هدف مصرف، دستور مصرف، محدودیت‌ها و محصولاتی که قرار است همراه آن استفاده شوند را مشخص کنید.',
            ),
        ]

    def render_related(current, resolved):
        if (current.get('profile') or {}).get('family') != 'spray_adjuvant':
            return original_related(current, resolved)
        same = [
            x for x in resolved
            if x['id'] != current['id']
            and (x.get('profile') or {}).get('family') == 'spray_adjuvant'
        ]
        near = sorted(
            [x for x in resolved if x['id'] != current['id']],
            key=lambda x: abs(int(x['priority']) - int(current['priority'])),
        )
        picks = []
        seen = set()
        for x in same + near:
            if x['id'] not in seen:
                picks.append(x)
                seen.add(x['id'])
            if len(picks) == 4:
                break
        lis = ''.join(
            f'<li><a style="{b.LINK}" href="{b.esc(x["url"])}">{b.esc(x["title"])}</a></li>'
            for x in picks
        )
        html = (
            f'{b.h2("محصولات مرتبط برای مقایسه")}'
            f'<div style="{b.CARD}"><p>قبل از انتخاب، نوع محصول، اطلاعات برچسب و نقش آن در برنامه محلول‌پاشی را مقایسه کنید و کالاهای متفاوت را فقط به دلیل شباهت نام جایگزین هم ندانید.</p>'
            f'<ul style="padding-right:22px;">{lis}</ul></div>'
        )
        return html, picks

    def render_product(item, resolved):
        p = item.get('profile') or {}
        if p.get('family') != 'spray_adjuvant':
            return original_render(item, resolved)

        title = item['title']
        category = '، '.join(item.get('categories') or []) or 'محصولات کشاورزی'
        facts = item.get('facts') or {}
        intro = (
            f'<strong>{b.esc(title)}</strong> در این صفحه به‌عنوان یک <strong>کمک‌ماده محلول‌پاشی</strong> بررسی می‌شود. '
            'هدف، کمک به انتخاب آگاهانه براساس برچسب واقعی محصول است؛ نه ساختن ادعای عمومی درباره کنترل آفت، بیماری، تغذیه، مقدار مصرف یا اختلاط. '
            'اگر دسته‌بندی قدیمی فروشگاه با ماهیت واقعی محصول اختلاف داشته باشد، برچسب و اطلاعات معتبر همان کالا بر دسته قدیمی اولویت دارد.'
        )
        body = (
            f'<section style="{b.HERO}"><p style="margin:0 0 12px;">{intro}</p>'
            f'<div>{b.chips([p["label"], category, facts.get("package")])}</div></section>'
        )
        body += b.h2('این محصول را بر چه اساسی بررسی کنیم؟')
        body += '<p>اول نام دقیق و بسته‌بندی را با کالای موردنظر تطبیق دهید. سپس روی برچسب همان محصول دنبال ماهیت ترکیب، هدف مصرف، مقدار و روش مصرف، محدودیت‌ها و دستور اختلاط بگردید. واژه «صابون محلول‌پاشی» به‌تنهایی برای نتیجه‌گیری درباره ماده مؤثره، اثر حشره‌کشی، قارچ‌کشی یا نقش تغذیه‌ای کافی نیست.</p>'
        body += f'<div style="{b.WARN}"><strong>مرز اطلاعات:</strong> قرارگرفتن محصول در یک دسته فروشگاه، جای برچسب رسمی و مشخصات واقعی همان محصول را نمی‌گیرد. هیچ دوز، ترکیب، کارایی یا سازگاری‌ای که در داده معتبر محصول تأیید نشده باشد در این صفحه قطعی اعلام نمی‌شود.</div>'
        body += b.h2('مشخصات قابل اتکا از داده فعلی')
        rows = [
            ('نام محصول', title),
            ('گروه تصمیم‌گیری', p['label']),
            ('دسته فعلی فروشگاه', category),
        ]
        if facts.get('package'):
            rows.append(('اندازه بسته استخراج‌شده از نام', facts['package']))
        if item.get('sku'):
            rows.append(('شناسه کالا (SKU)', item['sku']))
        table = ''.join(
            f'<tr><th style="text-align:right;padding:10px;border:1px solid #dbe8df;">{b.esc(k)}</th>'
            f'<td style="padding:10px;border:1px solid #dbe8df;">{b.esc(v)}</td></tr>'
            for k, v in rows
        )
        body += f'<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;background:#fff;">{table}</table></div>'
        body += b.h2('راهنمای انتخاب پیش از سفارش')
        body += '<p>پیش از خرید مشخص کنید این محصول قرار است چه نقشی در برنامه محلول‌پاشی داشته باشد و قرار است همراه چه ترکیباتی استفاده شود. اگر نقش محصول، ترکیب یا محدودیت‌های آن از روی اطلاعات موجود روشن نیست، قبل از مصرف باید برچسب همان بسته یا منبع معتبر تولیدکننده بررسی شود. در محصولاتی که با مواد دیگر مخلوط می‌شوند، کیفیت آب و فرمولاسیون ترکیبات همراه نیز می‌تواند مهم باشد.</p>'
        body += b.h2('اختلاط و مصرف؛ چرا نسخه عمومی نمی‌دهیم؟')
        body += '<p>ترتیب اختلاط و مقدار مصرف به محصول و برنامه واقعی وابسته است. توصیه یک عدد یا ترتیب ثابت برای همه کودها، سموم و کمک‌مواد می‌تواند نادرست باشد. دستور همان برچسب، محدودیت‌های محصول هدف و توصیه فنی معتبر باید مبنا قرار گیرد.</p>'
        body += b.h2('چه زمانی این محصول را بدون بررسی بیشتر انتخاب نکنیم؟')
        body += f'<div style="{b.CARD}"><ul style="padding-right:22px;margin:0;"><li>وقتی ماهیت و هدف مصرف روی برچسب برای شما روشن نیست.</li><li>وقتی قرار است با چند ترکیب دیگر مخلوط شود و سازگاری تأیید نشده است.</li><li>وقتی مقدار یا روش مصرف فقط از توصیه شفاهی نامعتبر آمده است.</li><li>وقتی شرایط مزرعه یا کیفیت آب با برنامه قبلی متفاوت است.</li><li>وقتی دسته فروشگاه تنها دلیل شما برای فرض «سم» یا «کود» بودن محصول است.</li></ul></div>'
        related_html, related = render_related(item, resolved)
        body += related_html
        body += b.h2('پرسش‌های متداول')
        faqs = faq_items(title, p)
        for q, a in faqs:
            body += (
                f'<details style="{b.DETAIL}"><summary style="font-weight:700;cursor:pointer;">{b.esc(q)}</summary>'
                f'<p style="margin:10px 0 0;">{b.esc(a)}</p></details>'
            )
        body += b.h2('جمع‌بندی کشاورز بیست')
        body += '<p>در کمک‌مواد محلول‌پاشی، انتخاب درست از شناخت دقیق محصول و برچسب آن شروع می‌شود. کشاورز بیست برای پرکردن جای خالی داده، دوز، اثر، اختلاط یا طبقه‌بندی فنی را حدس نمی‌زند. اگر اطلاعات فنی همان بسته برای تصمیم شما حیاتی است، آن را قبل از مصرف قطعی کنید.</p>'
        short = (
            f'<p><strong>{b.esc(title)}</strong> یک گزینه در گروه کمک‌مواد محلول‌پاشی است. '
            'پیش از خرید، نام و اندازه بسته، ماهیت و هدف درج‌شده روی برچسب، دستور مصرف، محدودیت‌ها و سازگاری با ترکیبات همراه را بررسی کنید.</p>'
        )
        return body, short, related, faqs

    def seo_fields(item):
        profile = item.get('profile') or {}
        if profile.get('family') != 'spray_adjuvant':
            return original_seo(item)
        title = b.norm(item['title'])
        key = title
        seo_title = f'خرید {title} | راهنمای بررسی محلول‌پاشی | کشاورز بیست'
        if len(seo_title) > 68:
            seo_title = f'خرید {title} | کشاورز بیست'
        meta = f'{title}؛ راهنمای بررسی برچسب، نقش محصول در محلول‌پاشی، محدودیت‌های اختلاط و نکات انتخاب بدون دوز یا ادعای فنی حدسی.'
        if len(meta) > 165:
            meta = meta[:162].rstrip(' ،؛') + '…'
        return seo_title, meta, key

    def image_copy(title):
        if not looks_adjuvant(title):
            return original_image(title)
        alt = f'تصویر محصول {title}'
        if len(alt) > 125:
            alt = alt[:122].rstrip(' -،') + '…'
        caption = f'تصویر اصلی {title} در کشاورز بیست؛ برای شناسایی بسته‌بندی و تطبیق اطلاعات برچسب پیش از سفارش.'
        description = (
            f'تصویر اصلی محصول {title} در کشاورز بیست. تصویر برای شناسایی محصول و تطبیق اطلاعات قابل مشاهده روی برچسب استفاده می‌شود. '
            'ماهیت ترکیب، هدف مصرف، مقدار مصرف، سازگاری و محدودیت‌ها فقط در صورت تأیید روی برچسب همان محصول یا منبع معتبر قطعی هستند و از روی ظاهر تصویر استنباط نمی‌شوند.'
        )
        return alt, title, caption, description

    b.infer_profile = infer_profile
    b.render_product = render_product
    b.seo_fields = seo_fields
    b.image_copy = image_copy
    b.render_related = render_related
    b.faq_items = faq_items
    b._k21_spray_adjuvant_patch_installed = True
