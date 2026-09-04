# کشاورز بیست — P0 Money Page SEO/AEO/GEO Execution Blueprint

تاریخ بررسی: 2026-09-04

## پرامپت اجرایی

به‌عنوان Senior Ecommerce SEO Engineer + Search Console Analyst + AEO/GEO Strategist + Merchant Search Architect برای keshavarz20.com عمل کن. اولویت را بر داده واقعی Search Console، مستندات رسمی Google/Bing/OpenAI، سپس منابع رسمی سازنده و فقط در آخر رقبا برای زبان بازار بگذار. هیچ URL، canonical، slug، قیمت، موجودی، ویژگی فنی، مقدار مصرف یا ادعای محصول را حدس نزن. صفحات موجود را قبل از ساخت صفحه جدید تقویت کن. هر intent باید یک owner غالب داشته باشد. Cannibalization را با Query→Page mapping ثابت کن؛ redirect/canonical/noindex فقط بعد از شواهد کافی. برای صفحات تجاری، Product/Merchant markup، Offer، price, availability, shippingDetails, return policy و brand/SKU/GTIN/MPN در صورت وجود واقعی را QA کن. برای GEO، محتوای غیرکالایی، پاسخ مستقیم، منبع، تصویر/ویدیو واقعی، تاریخ بازبینی و HTML تمیز را تقویت کن. هر تغییر باید کوچک، قابل برگشت و با baseline و post-change window سنجیده شود.

## Gate 0 — Freeze

تا وقتی WPVibe write باز نشده: هیچ تغییر Production روی WordPress انجام نشود. فقط تحلیل، مشخصات اجرا، Search Console measurement، research و monitoring انجام شود.

## Gate 1 — P0 Priority Pages

### 1) K60 ایکس‌گرین
Owner فعلی: صفحه محصول K60 ایکس‌گرین.

Search Console baseline:
- «قیمت کود k60»: 272 impressions, 3 clicks, CTR 1.10%, position 3.09
- «زمان مصرف کود k60»: 357 impressions, 2 clicks, CTR 0.56%, position 5.82
- «کود k60»: 237 impressions, 0 clicks, position 6.79
- «خواص کود k60»: 172 impressions, 0 clicks, position 6.73
- «کود k60 چیست»: 95 impressions, 0 clicks, position 7.11
- «کود k60 پودری»: 132 impressions, 1 click, position 5.73

Cannibalization: محصول «کود پتاسیم مایع Room» برای «کود مایع k60» 93 impressions / position 3.81 و برای چند K60 دیگر نیز ظاهر می‌شود. این conflict باید با product identity و formulation واقعی حل شود، نه با redirect کور.

Primary-source research: کاتالوگ XGreen/Sabzgol، K60 را به‌عنوان ترکیب تخصصی پتاسیم با درصد بالای پتاسیم معرفی می‌کند؛ هر عدد/فرمول/شماره ثبت فقط پس از تطبیق با صفحه/برچسب فعلی محصول وارد شود.

Execution spec وقتی write باز شد:
1. Title/H1 باید intent تجاری دقیق K60 + XGreen را روشن کند و ادعای تاییدنشده نداشته باشد.
2. بالای صفحه یک answer block کوتاه برای «K60 چیست؟» و یک decision block برای خرید/کاربرد قرار گیرد.
3. بخش‌های «خواص/کارکرد»، «زمان مصرف» و «روش مصرف» فقط با برچسب/کاتالوگ رسمی و بدون دوز حدسی تکمیل شود.
4. Variant/identity مایع Room از K60 XGreen متمایز شود؛ اگر دو محصول متفاوت‌اند، متن و internal links باید differentiation روشن ایجاد کند.
5. Product/Merchant schema با price/availability واقعی و brand صحیح QA شود.
6. Tagهای کم‌ارزش K60 owner نشوند؛ owner اصلی محصول باقی بماند.

Pass gate: post-change 14d نشان دهد CTR روی Queryهای position 3–8 بهتر شده بدون افت معنی‌دار position و بدون انتقال owner به صفحه نامرتبط.

### 2) کود معجزه‌گر ایکس‌گرین
Owner فعلی: صفحه محصول معجزه‌گر ایکس‌گرین.

Search Console baseline:
- «کود معجزه گر»: 408 impressions, 2 clicks, CTR 0.49%, position 4.78
- «خواص کود معجزه گر»: 186 impressions, 1 click, CTR 0.54%, position 4.07
- «کود معجزه گر ارگانیک»: 92 impressions, 6 clicks, CTR 6.52%, position 3.59
- «کود معجزه گر ایکس گرین»: 63 impressions, 1 click, position 4.81
- «خرید کود معجزه گر»: 20 impressions, 1 click, position 6.2
- «طریقه استفاده از کود معجزه گر»: 21 impressions, 0 clicks, position 6.29

Observation: Queryهای عمومی/اطلاعاتی CTR ضعیف دارند، اما query «ارگانیک» CTR بالاتری دارد. نباید واژه «ارگانیک» را فقط برای CTR تقویت کرد مگر هویت رسمی محصول آن را تایید کند.

Competitor research نشان می‌دهد بازار ادعاهای متعدد و بعضاً متناقض درباره درصد نیتروژن، آهسته‌رهش، کلر، دوز و کاربرد ارائه می‌کند. این ادعاها بدون منبع رسمی نباید وارد کشاورز بیست شوند.

Execution spec:
1. Snippet باید نام دقیق محصول + XGreen + نوع/بسته‌بندی تاییدشده را شفاف کند.
2. پاسخ مستقیم «معجزه‌گر چیست؟» در بالای صفحه.
3. «خواص» را از ادعاهای تاییدشده جدا کن؛ از واژه‌های قطعی/معجزه‌آسا اجتناب شود.
4. طریقه/زمان مصرف فقط از کاتالوگ/برچسب رسمی.
5. Product schema و Offer QA؛ aggregateRating فقط با review واقعی.
6. Tagهای خرید/قیمت که rank ضعیف دارند owner نشوند.

Pass gate: CTR Queryهای اصلی در post-change 14d رشد کند و owner محصول حفظ شود.

### 3) لوله بارانی/مه‌پاش ۲ اینچ
Owner فعلی: محصول لوله بارانی مه‌پاش آسایش آذربایجان (2 inch/63 market intent).

Search Console baseline:
- «قیمت لوله مه پاش دو اینچ»: 184 impressions, 0 clicks, position 3.39
- «لوله مه پاش ۲ اینچ»: 14 impressions, 0 clicks, position 2.14
- «مه پاش آسایش آذربایجان»: 18 impressions, 0 clicks, position 4.0
- «قیمت لوله مه پاش کشاورزی»: 11 impressions, 0 clicks, position 13.09

Secondary entities: چند product-tag مرتبط با «لوله مه‌پاش» وجود دارد اما در position 60–80 هستند؛ owner اصلی محصول است. Guide «rain-pipe-price-guide» برای «لوله مه پاش ۶۳» حدود position 8.58 و برای «قیمت لوله مه پاش ۶۳» حدود 9.11 دارد و باید نقش informational/comparison را نگه دارد، نه جایگزین product owner شود.

Competitor language: بازار «لوله بارانی»، «مه پاش»، «۲ اینچ»، «۶۳» و رول 100m را به‌صورت رایج استفاده می‌کند؛ هیچ فشار/برد/دبی از رقبا بدون دیتاشیت خود محصول کپی نشود.

Execution spec:
1. Title/H1 باید «لوله بارانی مه‌پاش ۲ اینچ (۶۳)» را در صورت تطبیق واقعی با محصول صریح کند.
2. قیمت/موجودی واقعی نزدیک CTA و Offer schema.
3. Answer block: تفاوت نام‌های «لوله بارانی / مه‌پاش / ۲ اینچ / ۶۳» برای جلوگیری از ابهام بازار.
4. لینک دوطرفه محصول ↔ راهنمای قیمت لوله بارانی؛ anchorهای متفاوت و طبیعی.
5. Tag pages نباید به عنوان owner اصلی تقویت شوند.
6. FAQ فقط حول سایز، متراژ، سازگاری اتصال، فشار/فاصله در صورت وجود دیتاشیت واقعی.

Pass gate: CTR برای «قیمت لوله مه پاش دو اینچ» از صفر خارج شود بدون افت رتبه فعلی و بدون انتقال owner به Tag.

### 4) شیر ویفری/پروانه‌ای ۴ اینچ آبافرین
Owner فعلی: صفحه محصول آبافرین.

Search Console baseline:
- «شیر پروانه ای 4 اینچ»: 33 impressions, 0 clicks, position 3.15
- «شیر پروانه ای ۴ اینچ»: 15 impressions, 0 clicks, position 3.07
- «قیمت شیر پروانه ای ۴ اینچ»: 11 impressions, 0 clicks, position 8.0

Cannibalization: محصول ویسپار 4 اینچ برای query «شیر پروانه ای ۴ اینچ» فقط 4 impressions / position 16.5 دارد؛ owner آبافرین روشن است. نباید redirect شود چون برند/محصول متفاوت است؛ differentiation لازم است.

Execution spec:
1. Title/H1: «شیر ویفری پروانه‌ای آبافرین ۴ اینچ» با پوشش طبیعی مترادف «شیر پروانه‌ای ۴ اینچ».
2. در summary، تفاوت «ویفری» و «پروانه‌ای» روشن شود بدون ادعای فشار/متریال تاییدنشده.
3. قیمت/موجودی واقعی + Offer schema.
4. لینک به دسته شیرهای پلیمری/اتصالات مرتبط و محصول ویسپار فقط به‌عنوان مقایسه برند، نه duplicate.
5. FAQ: کاربرد، اتصال/فلنج، تفاوت برند/مدل و اقلام نصب فقط با داده تاییدشده.

Pass gate: CTR Queryهای position≈3 از صفر خارج شود و owner آبافرین حفظ شود.

## Gate 2 — Merchant/Search Appearance

Baseline مهم سایت: Product Snippets یکی از قوی‌ترین appearanceهای ارگانیک سایت است. هر P0 باید Product/Offer صحیح، price, availability, shippingDetails و return policy منطبق با واقعیت داشته باشد. MerchantReturnPolicy نباید return window یا free-return ساختگی تولید کند.

## Gate 3 — AEO/GEO 2026

Google generative AI reports از 2026-08-31 برای همه سایت‌ها rollout شده‌اند؛ پس در اولین دسترسی به آن view باید P0 URLها از نظر impressions در AI features مانیتور شوند. Google اعلام می‌کند SEO fundamentals همچنان مبناست؛ تمرکز بر non-commodity content، shopping data، تصویر/ویدیو و محتوای قابل استناد باشد. Bing AI Performance نیز Total Citations, cited pages و grounding queries را در صورت اتصال اندازه‌گیری کند. OAI-SearchBot نباید برای صفحات عمومی ارزشمند مسدود باشد اگر هدف دیده‌شدن در ChatGPT Search است.

## Gate 4 — Crawl Hygiene

Sort/filter URLs مثل orderby=price/date/random/rating/popularity نباید به landingهای SEO مستقل تبدیل شوند. Pagination را کور noindex نکن؛ صفحات سری pagination باید طبق معماری Search خودشان بررسی شوند. Tagهای thin که فقط ownerهای اصلی را تضعیف می‌کنند وارد consolidation decision queue شوند، اما بدون audit فنی noindex/redirect نشوند.

## Gate 5 — Measurement

Pre-change baseline: 2026-06-03 تا 2026-09-03 برای discovery؛ برای تصمیم نهایی از 14d pre vs 14d post استفاده شود. KPIها: clicks, impressions, CTR, avg position, query owner, Product Snippets, AI visibility, parameter leakage.

## ترتیب اجرای Production بعد از بازشدن write

1. K60 identity/cannibalization audit + minimal snippet/content correction.
2. Rain/mist pipe 2-inch CTR correction.
3. Miracle Grower answer/snippet correction with source verification.
4. 4-inch wafer valve snippet/differentiation correction.
5. Merchant schema QA روی هر چهار URL.
6. Internal-link owner reinforcement.
7. Freeze 14 days.
8. Post-change comparison; rollback هر تغییری که owner/position را بدتر کند.

## No-Go

- تغییر URL/slug سالم.
- افزودن دوز/فشار/برد/آنالیز از رقبا بدون منبع رسمی.
- ساخت review/rating.
- تغییر چند متغیر همزمان بدون baseline.
- redirect محصول متفاوت فقط برای رفع cannibalization.
- ساخت صفحات keyword-thin جدید.
