#!/usr/bin/env python3


def install_patch(b):
    """Route live products explicitly categorized as nursery seedlings/plant material."""
    original_infer = b.infer_profile
    original_facts = b.explicit_facts
    original_render = b.render_product
    original_seo = b.seo_fields
    original_image = b.image_copy
    original_related = b.render_related
    original_faq = b.faq_items

    def canon(value):
        return b.norm(value).lower().replace('ك', 'ک').replace('ي', 'ی').replace('ى', 'ی')

    def looks_plant_material(title, categories=None):
        cats = ' '.join(canon(x) for x in (categories or []))
        return 'نشاء' in cats or 'نشا' in cats

    def infer_profile(title, categories=None):
        if looks_plant_material(title, categories):
            return {
                'family': 'plant_material',
                'label': 'نشاء و مواد کاشت',
                'use': 'انتقال گیاه زنده به محل کشت پس از تطبیق هویت گیاه، وضعیت نشاء، شرایط مزرعه و دستور نگهداری یا انتقال همان محصول',
                'choose': 'هویت دقیق گیاه و رقم در صورت درج، سن یا مرحله نشاء فقط اگر تأیید شده، سلامت ظاهری، وضعیت ریشه و بستر، اندازه ظرف یا سینی، شرایط حمل و زمان مناسب انتقال بر اساس منبع معتبر همان گیاه',
                'install': 'انتقال را با کمترین آسیب به ریشه و طبق دستور تولیدکننده یا توصیه فنی متناسب با گیاه، اقلیم و مزرعه انجام دهید؛ فاصله، عمق و برنامه آبیاری را از روی نام محصول حدس نزنید.'
            }
        return original_infer(title, categories)

    def explicit_facts(title):
        return original_facts(title)

    def faq_items(title, profile):
        if profile.get('family') != 'plant_material':
            return original_faq(title, profile)
        return [
            (f'قبل از خرید {title} مهم‌ترین کنترل چیست؟', 'هویت دقیق گیاه و در صورت وجود رقم، وضعیت واقعی نشاء و شرایط حمل را با نیاز کشت تطبیق دهید. نام کوتاه محصول به‌تنهایی برای تشخیص رقم یا مرحله رشد کافی نیست.'),
            ('از کجا بفهمم نشاء برای انتقال مناسب است؟', 'معیار انتقال به گونه، رقم، سن، رشد ریشه و شرایط مزرعه وابسته است. ظاهر عمومی به‌تنهایی کافی نیست و زمان انتقال باید از منبع معتبر یا تولیدکننده همان نشاء گرفته شود.'),
            ('فاصله کاشت این نشاء چقدر است؟', 'فاصله کاشت به گونه، رقم، سیستم کشت، هدف تولید و مدیریت مزرعه بستگی دارد. بدون شناسایی دقیق گیاه و توصیه فنی معتبر، عدد ثابت ارائه نمی‌شود.'),
            ('بعد از دریافت نشاء چه کاری انجام دهم؟', 'ابتدا وضعیت رطوبت بستر، سلامت ریشه و شرایط حمل را بررسی کنید و نشاء را مطابق توصیه معتبر همان گیاه به شرایط محل کشت عادت دهید. از شوک ناگهانی نور، دما یا کم‌آبی جلوگیری کنید.'),
            ('آیا می‌توان ویژگی رقم یا عملکرد را از نام محصول فهمید؟', 'خیر. عملکرد، مقاومت، عادت رشد و ویژگی‌های رقم فقط وقتی قابل اتکا هستند که رقم دقیق و منبع معتبر همان محصول مشخص باشد.'),
            ('برای حمل نشاء چه نکته‌ای مهم است؟', 'حفظ سلامت گیاه و ریشه، جلوگیری از گرما یا کم‌آبی شدید و کوتاه‌کردن زمان حمل مهم است؛ جزئیات باید با نوع گیاه و دستور تولیدکننده هماهنگ شود.'),
            ('اگر برگ‌ها پس از انتقال افت کردند چه کنم؟', 'ابتدا رطوبت بستر، آسیب ریشه، شدت نور، دما و شرایط انتقال را بررسی کنید. تشخیص علت باید بر اساس نشانه‌ها و شرایط واقعی باشد و از مصرف خودسرانه کود یا سم برای هر افتادگی پرهیز شود.'),
            ('قبل از سفارش از کشاورز بیست چه اطلاعاتی بخواهم؟', 'نام دقیق گیاه و رقم در صورت وجود، شکل عرضه، وضعیت فعلی نشاء و اطلاعات حمل یا نگهداری موجود را تطبیق دهید تا احتمال دریافت محصول نامناسب کمتر شود.'),
        ]

    def render_related(current, resolved):
        if (current.get('profile') or {}).get('family') != 'plant_material':
            return original_related(current, resolved)
        same = [x for x in resolved if x['id'] != current['id'] and (x.get('profile') or {}).get('family') == 'plant_material']
        same.sort(key=lambda x: abs(int(x['priority']) - int(current['priority'])))
        picks = same[:4]
        lis = ''.join(f'<li><a style="{b.LINK}" href="{b.esc(x["url"])}">{b.esc(x["title"])}</a></li>' for x in picks)
        return f'{b.h2("نشاءهای مرتبط برای مقایسه")}<div style="{b.CARD}"><p>اگر چند نشاء را مقایسه می‌کنید، هویت گیاه، رقم در صورت درج، شکل عرضه و شرایط انتقال را کنار هم ببینید؛ شباهت نام به معنی یکسان‌بودن نیاز کشت نیست.</p><ul style="padding-right:22px;">{lis}</ul></div>', picks

    def render_product(item, resolved):
        p = item.get('profile') or {}
        if p.get('family') != 'plant_material':
            return original_render(item, resolved)
        title = item['title']
        category = '، '.join(item.get('categories') or []) or 'نشاء و مواد کاشت'
        body = f'<section style="{b.HERO}"><p><strong>{b.esc(title)}</strong> در دسته نشاء و مواد کاشت قرار دارد. برای گیاه زنده، کیفیت تصمیم خرید فقط به نام محصول وابسته نیست؛ هویت دقیق گیاه، رقم در صورت درج، سلامت نشاء، ریشه و بستر، شرایط حمل و سازگاری زمان انتقال با مزرعه باید کنار هم بررسی شوند. کشاورز بیست ویژگی رقم، عملکرد، مقاومت، سن نشاء یا فاصله کاشت را بدون مدرک همان محصول حدس نمی‌زند.</p><div>{b.chips([p["label"], category])}</div></section>'
        body += b.h2('قبل از خرید، هویت و شکل عرضه را دقیق کنید')
        body += '<p>نام کوتاه یک گیاه ممکن است برای شناسایی گونه کافی باشد اما برای تعیین رقم، تیپ، سن نشاء یا برنامه کشت کافی نیست. اگر این داده‌ها روی صفحه یا برچسب عرضه مشخص نیستند، قبل از خرید آن‌ها را به‌عنوان مجهول نگه دارید و از نسبت‌دادن ویژگی‌های یک رقم دیگر به این محصول خودداری کنید.</p><p>شکل عرضه نیز مهم است: نشاء می‌تواند در سینی، گلدان یا بستر دیگری عرضه شود و شرایط حمل و انتقال آن با نوع بسته‌بندی تغییر کند. اطلاعات واقعی محصول تحویلی بر توضیح عمومی بازار اولویت دارد.</p>'
        body += b.h2('سلامت نشاء را چگونه بررسی کنیم؟')
        body += '<p>بررسی ظاهری باید روی یکنواختی عمومی، آسیب مکانیکی، وضعیت برگ‌ها، ریشه و بستر و نشانه‌های غیرعادی متمرکز باشد. با این حال یک عکس به‌تنهایی برای تأیید سلامت کامل یا نبود آفت و بیماری کافی نیست. اگر نشانه مشکوکی وجود دارد، تشخیص را قبل از انتقال گسترده روشن کنید.</p><p>ریشه و بستر در انتقال اهمیت ویژه دارند. نشاء ضعیف یا آسیب‌دیده ممکن است پس از انتقال استقرار خوبی نداشته باشد، اما علت ضعف باید از شرایط واقعی بررسی شود و به یک عامل واحد نسبت داده نشود.</p>'
        body += b.h2('زمان، فاصله و روش انتقال را از روی نام حدس نزنید')
        body += f'<p>{b.esc(p["install"])} نوع گیاه، رقم، دمای خاک و هوا، روش آبیاری، تراکم هدف و شرایط مزرعه می‌توانند بر زمان و روش انتقال اثر بگذارند. به همین دلیل عدد ثابت برای فاصله یا برنامه آبیاری بدون مشخصات دقیق کشت ارائه نمی‌شود.</p><div style="{b.NOTE}"><strong>روش دقیق‌تر:</strong> دستور تولیدکننده یا توصیه فنی معتبر همان گیاه و منطقه را با شرایط واقعی مزرعه تطبیق دهید و انتقال را در سطح محدود شروع کنید اگر درباره سازگاری شرایط تردید دارید.</div>'
        body += b.h2('حمل و سازگاری با محیط جدید')
        body += '<p>گیاه زنده در حمل به گرما، کم‌آبی، فشار مکانیکی و زمان طولانی حساس است. بسته باید طوری جابه‌جا شود که ریشه و اندام هوایی کمترین آسیب را ببینند. پس از دریافت نیز تغییر ناگهانی نور، دما یا رطوبت می‌تواند به نشاء فشار وارد کند؛ روش سازگارسازی باید با نوع گیاه و شرایط مقصد هماهنگ باشد.</p>'
        body += b.h2('چک‌لیست قبل از سفارش')
        body += f'<div style="{b.CARD}"><ul style="padding-right:22px;margin:0;"><li>نام دقیق گیاه و رقم در صورت وجود مشخص است.</li><li>شکل عرضه و تعداد یا اندازه واحد فروش روشن است.</li><li>وضعیت فعلی نشاء و شرایط حمل قابل بررسی است.</li><li>زمان انتقال با اقلیم و برنامه مزرعه هماهنگ شده است.</li><li>فاصله، عمق و آبیاری از منبع معتبر همان کشت تعیین می‌شوند.</li><li>هیچ ادعای عملکرد، مقاومت یا خواص گیاه از نام کوتاه محصول ساخته نشده است.</li></ul></div>'
        related_html, picks = render_related(item, resolved); body += related_html
        faqs = faq_items(title, p); body += b.h2('پرسش‌های پرتکرار')
        for q,a in faqs: body += f'<details style="{b.DETAIL}"><summary style="font-weight:800;cursor:pointer;">{b.esc(q)}</summary><p>{b.esc(a)}</p></details>'
        body += b.h2('جمع‌بندی کشاورز بیست')
        body += '<p>برای نشاء، خرید مطمئن با شناسایی درست گیاه و بررسی وضعیت واقعی محصول شروع می‌شود. رقم، سن، عملکرد، مقاومت و برنامه انتقال باید از اطلاعات معتبر همان محصول بیاید. اگر بخشی از این داده‌ها در دسترس نیست، کشاورز بیست آن را با حدس پر نمی‌کند.</p>'
        short = f'<p><strong>{b.esc(title)}</strong> به‌عنوان نشاء/ماده کاشت باید بر اساس هویت دقیق گیاه، وضعیت واقعی نشاء و شرایط انتقال انتخاب شود. ویژگی رقم، سن نشاء، عملکرد، مقاومت، فاصله کاشت یا برنامه آبیاری بدون مدرک همان محصول حدس زده نمی‌شود.</p><ul><li>نام و رقم در صورت وجود را تطبیق دهید.</li><li>سلامت ظاهری، ریشه و بستر را بررسی کنید.</li><li>شرایط حمل و زمان انتقال را با مزرعه هماهنگ کنید.</li><li>برنامه کاشت را از منبع معتبر همان گیاه بگیرید.</li></ul>'
        return body, short, picks, faqs

    def seo_fields(item):
        if (item.get('profile') or {}).get('family') != 'plant_material':
            return original_seo(item)
        title = b.norm(item['title'])
        seo_title = f'خرید {title} | راهنمای انتخاب و انتقال نشاء | کشاورز بیست'
        if len(seo_title) > 105: seo_title = f'{title} | کشاورز بیست'
        meta = f'{title}: راهنمای بررسی هویت گیاه، سلامت نشاء، شرایط حمل و نکات انتقال. رقم و برنامه کاشت را فقط از اطلاعات معتبر همان محصول تطبیق دهید.'
        if len(meta) > 170: meta = meta[:167].rstrip(' ،؛-') + '…'
        return seo_title, meta, title

    def image_copy(title):
        # This helper is called without categories/profile by the base runner.
        # Never stamp every later product as a seedling just because this patch is installed.
        # Apply seedling wording only when the title itself explicitly says نشاء/نشا;
        # category-only live plant products receive the safer inherited generic image copy
        # and are specialized later by the category-aware image finalizer.
        t = canon(title)
        if 'نشاء' not in t and 'نشا' not in t:
            return original_image(title)
        alt = f'تصویر نشاء {title}'
        if len(alt) > 125: alt = alt[:122].rstrip(' -،') + '…'
        caption = f'تصویر {title}؛ هویت گیاه و وضعیت واقعی نشاء را پیش از سفارش بررسی کنید.'
        description = f'تصویر محصول {title} در کشاورز بیست برای شناسایی گیاه و بررسی وضعیت ظاهری نشاء. رقم، سن، سلامت کامل، عملکرد و مقاومت فقط با اطلاعات معتبر همان محصول قابل تأیید هستند.'
        return alt, title, caption, description

    b.infer_profile = infer_profile
    b.explicit_facts = explicit_facts
    b.faq_items = faq_items
    b.render_related = render_related
    b.render_product = render_product
    b.seo_fields = seo_fields
    b.image_copy = image_copy
    b._k21_plant_material_patch_installed = True
