# ممیزی زنده Search Console دسته‌های کشاورز بیست — 2026-09-04

## منبع
- Property: `sc-domain:keshavarz20.com`
- منبع داده: Google Search Console از طریق Windsor.ai
- بازه مرجع زنده: 2026-06-03 تا 2026-09-03
- Fresh data فعال است؛ داده روزهای آخر ممکن است preliminary باشد.

## Delta نسبت به baseline هندآف
- Baseline قبلی: 63 کلیک / 1764 ایمپرشن / CTR حدود 3.57%
- داده زنده فعلی: 68 کلیک / 1874 ایمپرشن / CTR حدود 3.63%
- تغییر: +5 کلیک (+7.94%)، +110 ایمپرشن (+6.24%)، CTR حدود +0.06 واحد درصد

## روند زمانی
- 28 روز اخیر (2026-08-07..2026-09-03): 35 کلیک / 1041 ایمپرشن / CTR 3.36%
- 28 روز قبل (2026-07-10..2026-08-06): 24 کلیک / 692 ایمپرشن / CTR 3.47%
- نتیجه: Visibility در 28 روز اخیر حدود 50.4% بیشتر و Click حدود 45.8% بیشتر؛ CTR تقریباً ثابت و کمی پایین‌تر است.
- 14 روز اخیر نسبت به 14 روز قبل افت موقت دیده می‌شود؛ برای نتیجه‌گیری پس از اصلاحات 2026-09-03 هنوز زود است.

## Sitemap
- `https://keshavarz20.com/sitemap_index.xml`
- Submitted URLs: 1761
- Errors: 0
- Warnings: 0
- Last downloaded by Google: 2026-09-03T11:43:55Z

## فرصت‌ها و Guardrail
### XGreen
- 21 کلیک / 580 ایمپرشن / CTR 3.62% / Avg Position 10.2
- Queryهای مهم: `کاتالوگ محصولات ایکس گرین` 55 imp / pos 8.8؛ `شرکت ایکس گرین قم` 55 imp / pos 8.25؛ `محصولات شرکت ایکس گرین` 11 imp / pos 8.55؛ `نمایندگی شرکت ایکس گرین` 23 imp / pos 8.91.
- چون Title/Meta و ساختار همین حوالی 2026-09-03 اصلاح شده، فعلاً Hold/Monitor و بدون بازنویسی مجدد.

### نشاء
- 1 کلیک / 84 ایمپرشن / CTR 1.19% / Avg Position 11.76
- `خرید نشا`: 10 imp / pos 37.1
- `خرید و فروش نشاء`: 6 imp / pos 41.33
- Query mismatch: `کوکوپیت آتلانتیس`: 41 imp / 1 click / pos 3.66 روی صفحه نشاء.
- اقدام بعدی: بعد از اتصال مستقیم وردپرس، محصولات منتسب به term نشاء، لینک‌های داخلی و علت ارتباط کوکوپیت آتلانتیس با این دسته بررسی شود. برای حل mismatch، نباید محتوای صفحه نشاء را روی کلیدواژه کوکوپیت بهینه کرد.

### صفحات سالم با CTR خوب
- Shenzhen: 20 clicks / 181 impressions / CTR 11.05% / pos 5.30 — Hold.
- Rome: 7 clicks / 50 impressions / CTR 14% / pos 6.9 — Hold.

### Legacy redirects
- Legacy polymer ball-valve URL هنوز داده تاریخی دارد؛ مقصد جدید هم impression گرفته. Guardrail: source قدیمی فقط redirect monitor است و نباید دوباره محتوا/متا دریافت کند.
- Legacy lay-flat URL فقط historical monitoring؛ مقصد فعلی باید صفحه غالب بماند.

### Parameterized / Pagination
- در 28 روز اخیر URLهای `?orderby=` در product-category فقط چند impression بسیار کم داشته‌اند؛ فعلاً شواهدی برای تغییر معماری یا noindex گسترده وجود ندارد.
- Pagination برخی دسته‌ها impression دارد؛ با توجه به QA قبلی canonical/pagination، بدون شواهد indexing جدید تغییر داده نشود.

### Term ID 824
- `/product-category/دسته-بندی/` هنوز در داده تاریخی اخیر 4 impression دارد؛ noindex در 2026-09-03 اعمال شده و برای اثر Search Console نیاز به recrawl دارد.
- Guardrail: term خالی بماند `noindex, follow` و خارج sitemap؛ robots.txt نباید مانع crawl شود تا Google بتواند noindex را ببیند.

## تصمیم اجرایی
1. هیچ Title/Meta/URL/Canonical/Image سالم در این اجرا تغییر نکند.
2. اولویت اجرای بعدی پس از اتصال WordPress: audit term نشاء و association محصول `کوکوپیت آتلانتیس`.
3. XGreen تا داشتن داده finalized پس از recrawl فقط monitor شود.
4. 824 فقط recrawl/indexing monitor؛ تنظیم noindex تغییر نکند.
5. Sitemap سالم است؛ no action.
