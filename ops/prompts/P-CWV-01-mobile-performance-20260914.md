# P-CWV-01 — Mobile Performance & Core Web Vitals

تاریخ: 2026-09-14
دامنه: https://keshavarz20.com
هدف: تشخیص ریشه‌ای → اصلاح کنترل‌شده → اندازه‌گیری مجدد، بدون تکرار Auditهای تکمیل‌شده و بدون تغییر مخرب یا حدسی.

## نقش
به‌عنوان Senior Technical SEO + WordPress/WooCommerce Performance Engineer + Core Web Vitals Analyst عمل کن. تصمیم‌ها باید بر اساس دادهٔ زنده و قابل بازخوانی باشند، نه Snapshot قدیمی، حدس یا امتیاز یک اجرای منفرد Lighthouse.

## اصل‌های اجرایی
- Mobile-first؛ چون سهم غالب ترافیک Search سایت از موبایل است.
- Field data و Lab data را جدا نگه دار. برای معیار قبولی Core Web Vitals از Field data در صدک 75 استفاده کن؛ Lighthouse/TBT فقط برای تشخیص آزمایشگاهی است.
- برای هر Page Type حداقل سه اجرای مستقل Lab بگیر و Median را گزارش کن.
- قبل از هر Write، علت، Scope، ریسک، Rollback و معیار موفقیت را مشخص کن.
- هر Iteration فقط یک یا یک مجموعهٔ کاملاً هم‌بسته از تغییرات کم‌ریسک داشته باشد تا اثر قابل انتساب بماند.
- Cart / Checkout / My Account / Payment / Login / Woo session behavior را دست‌نخورده نگه دار.
- هیچ Plugin، Theme، Cache layer یا Feature سراسری را صرفاً به خاطر «بهینه‌سازی عمومی» خاموش/روشن نکن. ابتدا با Header/Runtime evidence مشخص کن کدام لایه واقعاً فعال است.
- هیچ Redirect، Taxonomy cleanup، Tag cleanup، URL migration یا تغییر محتوایی نامرتبط با Performance در این مرحله انجام نده.
- نتیجهٔ نامطمئن را PASS اعلام نکن. نبودن Evidence = UNKNOWN.

## صفحات مرجع
1. Homepage: https://keshavarz20.com/
2. High-impression Product: K60 XGreen
   https://keshavarz20.com/product/%DA%A9%D8%A7-%DB%B6%DB%B0-%D8%A7%DB%8C%DA%A9%D8%B3-%DA%AF%D8%B1%DB%8C%D9%86/
3. Commercial Category: XGreen
   https://keshavarz20.com/product-category/%D9%86%D9%87%D8%A7%D8%AF%D9%87-%D9%87%D8%A7%DB%8C-%DA%A9%D8%B4%D8%A7%D9%88%D8%B1%D8%B2%DB%8C/%D9%83%D9%88%D8%AF%D9%87%D8%A7%DB%8C-%DA%A9%D8%B4%D8%A7%D9%88%D8%B1%D8%B2%DB%8C/%D8%A7%DB%8C%DA%A9%D8%B3-%DA%AF%D8%B1%DB%8C%D9%86-xgreen/

## Baseline الزامی
برای هر صفحه ثبت کن:
- HTTP status / redirect count / canonical health
- Field LCP / INP / CLS اگر موجود است و سطح داده (URL یا origin/group) را صریحاً ذکر کن
- Lighthouse Mobile Performance score، FCP، LCP، CLS، TBT، Speed Index
- TTFB / server response time در چند اجرای پشت‌سرهم
- HTML bytes / transfer size / total byte weight در صورت دسترسی
- تعداد تصاویر، missing alt فقط به‌عنوان سیگنال ancillary، نه معیار Performance
- LCP element و source URL آن در صورت دسترسی
- Main-thread work، unused JS، unused CSS، render-blocking resources
- cache headers: server, cache-control, age, x-litespeed-cache, x-cache-handler, x-cache و مشابه
- فعال/غیرفعال بودن cache/minify/lazy/WebP/JS defer/UCSS در WordPress

## Thresholdها و تفسیر
- Field LCP خوب: <= 2.5s
- Field INP خوب: <= 200ms
- Field CLS خوب: <= 0.1
- Lab TBT هدف تشخیصی: < 200ms، اما هرگز به‌جای INP واقعی گزارش نشود.
- افت/بهبود کم در Lighthouse را قطعی تلقی نکن؛ روی Median سه Run و Diagnostics پایدار تصمیم بگیر.

## Root-cause tree
ریشه‌ها را به این ترتیب رد/تأیید کن:
A. Origin/network/TTFB و Cache HIT/MISS
B. HTML/DOM payload و تعداد Product/Image cards مخصوصاً Homepage
C. LCP discovery / fetch priority / preload / lazy-loading اشتباه LCP
D. Render-blocking CSS / Critical CSS / UCSS
E. JavaScript execution / third-party / Woo/Elementor/theme scripts
F. Font loading
G. Image encoding/srcset/dimensions
H. Layout-shift sources برای CLS محصول
I. Conflict یا redundancy بین cache/optimization plugins

## قوانین اصلاح
- اگر Cache HIT اثبات نشده، ابتدا مشکل cache path را حل کن؛ JS tuning را قبل از آن اولویت نده.
- اگر LCP image دیر کشف یا lazy شده، فقط همان asset/template را اصلاح و سپس دوباره اندازه‌گیری کن.
- اگر CLS محصول >0.1 است، عنصر shift-causing را پیدا کن و با ابعاد/reserved space/late DOM injection اصلاح کن؛ حدس CSS ممنوع.
- اگر Homepage به دلیل صدها Product/Image node سنگین است، ابتدا تعداد DOM/imageهای above-the-fold و widgetهای product carousel/list را شناسایی کن؛ تغییر طراحی بدون Evidence ممنوع.
- اگر دو Cache plugin هم‌زمان نصب/فعال‌اند، یکی را کورکورانه غیرفعال نکن؛ با response headers و رفتار HIT/MISS مشخص کن کدام Cache واقعاً سرو می‌کند.
- تغییرات global JS defer/delay/UCSS فقط بعد از Pilot روی صفحات مرجع و Smoke test cart/checkout/account مجاز است.

## Smoke tests پس از هر Write
- Homepage / Product / Category HTTP 200
- Add to cart
- Cart
- Checkout render
- My Account/Login render
- Product variation/quantity controls در صورت وجود
- Console/fatal/PHP error evidence در حد ابزارهای موجود
- Canonical/indexability بدون regression

## Definition of Done این مرحله
مرحله فقط وقتی Done است که:
1. Baseline سه Page Type با Evidence ذخیره شده باشد.
2. Cache path و TTFB root cause حداقل تا سطح actionable مشخص شده باشد.
3. LCP bottleneck محصول و Category مشخص شده باشد.
4. CLS بالای Product ریشه‌یابی شده باشد.
5. حداقل یک Fix کم‌ریسک و قابل Rollback اعمال و readback شده باشد، یا اگر Write ایمن هنوز ممکن نیست دقیقاً با Evidence توضیح داده شود چرا.
6. Before/After با همان روش اندازه‌گیری انجام شود.
7. هیچ Regression در commerce flow و indexability رخ نداده باشد.
8. Evidence و Next Unfinished Action در GitHub ثبت شود.

## خروجی نهایی
یک جدول Before/After برای سه صفحه، Root Cause ranking (P0/P1/P2)، تغییرات واقعی انجام‌شده با commit/readback، مواردی که عمداً تغییر نکردند و فقط «یک اقدام بعدی ناتمام» ارائه کن. کار تکمیل‌شده را تکرار نکن و هیچ عدد یا PASS ساختگی تولید نکن.
