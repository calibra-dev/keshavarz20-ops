# Keshavarz20 Next-10 SEO Sprint — 2026-09-08

## Scope and guardrails

Primary execution path: GitHub Local Bridge v3. WPVibe is not used in this sprint.

This sprint intentionally avoids all already-pending `k21-sprint-next5-*` requests. Every new Bridge request is read-only (`mode=search`, `confirm=false`). No WordPress title, meta, content, slug, price, SKU, stock, tag, canonical or redirect mutation is authorized by these ten requests.

Fresh opportunity window: 2026-08-11 through 2026-09-07, Search Console property `sc-domain:keshavarz20.com`.

## 1 — Vispar polymer-handle 1-inch ball valve ownership audit

GSC: 0 clicks / 130 impressions / CTR 0% / avg position 4.51.

Exact execution prompt:

> صفحه محصول «شیر توپی تک‌ضرب دسته پلیمری ویسپار ۱ اینچ» را با GitHub Local Bridge فقط در حالت Search/Inspect پیدا کن. ابتدا هویت محصول، WordPress ID، عنوان زنده، slug، URL، برند و سایز ثبت‌شده را تثبیت کن. Queryهای واقعی GSC را به همین صفحه Map کن. Query عمومی «شیر ویسپار» بین چند صفحه ویسپار مشترک است؛ مالک Intent را قبل از هر Title/Meta change تعیین کن و از بهینه‌سازی صفحه حول Query عمومی بدون مالکیت روشن خودداری کن. قیمت، SKU، موجودی و مشخصات فنی را فقط اگر در داده فعلی وجود دارند گزارش کن و هیچ مقدار جدیدی نساز. همچنین نام فروشنده نمایش‌داده‌شده را ثبت کن تا Regression احتمالی Seller Entity بررسی شود. در این مرحله هیچ فیلدی را تغییر نده. اگر Cannibalization یا چند Match وجود داشت HOLD کن. confirm=false.

Bridge request: `bridge-v3-queue/k20-next10-20260908-search-vispar1-polymer.json`
Commit: `a81685459f826656e02a321c721e027b4ffd2dc5`

Public-page evidence: page currently renders H1 `شیر توپی تک‌ضرب دسته پلیمری ویسپار ۱ اینچ (۳۲ میلی‌متر)` and still displays seller name `فروشگاه اینترنتی باران`; this is new regression evidence and must be verified by Bridge before any seller-related rewrite.

Status: QUEUED / Bridge result not yet present.

## 2 — 3-inch threaded iron flange CTR diagnostic

GSC: 0 clicks / 74 impressions / CTR 0% / avg position 4.16.

Exact execution prompt:

> محصول «فلنج دنده‌ای آهنی ۳ اینچ» را با GitHub Local Bridge فقط Search/Inspect کن. WordPress ID، عنوان، slug، URL، وضعیت انتشار و مشخصات موجود را تثبیت کن. Query-to-page mix واقعی GSC را بررسی کن و مشخص کن آیا مشکل اصلی CTR، Intent mismatch، عنوان مبهم یا Cannibalization است. هیچ فشار، جنس، استاندارد، ابعاد یا سازگاری جدیدی حدس نزن. Title/Meta/Content/Slug/Price/SKU/Stock را تغییر نده. اگر Intent روشن بود فقط پیشنهاد جراحی بعدی را ثبت کن؛ Write در این Task ممنوع است. confirm=false.

Bridge request: `bridge-v3-queue/k20-next10-20260908-search-flange3-iron.json`
Commit: `a1f74bacf218faba9eb360922af5dd79679c085e`
Status: QUEUED / Bridge result not yet present.

## 3 — 4-inch / 110 mm welded 90-degree elbow diagnostic

GSC: 0 clicks / 76 impressions / CTR 0% / avg position 6.46.

Exact execution prompt:

> محصول «زانو جوشی ۹۰ درجه ۴ اینچ / ۱۱۰ میلی‌متر» را فقط Search/Inspect کن. هویت، ID، عنوان، slug، URL و داده فنی موجود را تثبیت کن. Queryهای GSC را با صفحه تطبیق بده و بررسی کن کاربر با عبارت ۴ اینچ، ۱۱۰ میلی‌متر، زانو ۹۰ درجه یا زانو جوشی وارد می‌شود. هیچ ویژگی یا سازگاری تازه نساز. ابتدا تشخیص بده مشکل CTR است یا Intent/صفحه رقیب داخلی. هیچ Write انجام نده. confirm=false.

Bridge request: `bridge-v3-queue/k20-next10-20260908-search-welded-elbow110.json`
Commit: `de3ff1c897caee0df0944aaeb09d46939bcb9417`
Status: QUEUED / Bridge result not yet present.

## 4 — 3-inch / 90 mm welded 90-degree elbow diagnostic

GSC: 2 clicks / 124 impressions / CTR 1.61% / avg position 3.86.

Exact execution prompt:

> محصول «زانو جوشی ۹۰ درجه ۳ اینچ / ۹۰ میلی‌متر» را فقط Search/Inspect کن. ID و هویت محصول را تثبیت کن و Query-to-page mapping را استخراج کن. چون رتبه میانگین نزدیک ۴ ولی CTR حدود ۱.۶٪ است، قبل از هر تغییر بررسی کن آیا Title/Snippet پاسخ روشن به سایز و نوع اتصال می‌دهد یا نه. محصول ۴ اینچ/۱۱۰ را با این صفحه قاطی نکن. هیچ فیلدی را تغییر نده و هیچ مشخصه‌ای حدس نزن. confirm=false.

Bridge request: `bridge-v3-queue/k20-next10-20260908-search-welded-elbow90.json`
Commit: `6ec7de2537e30e5281d0d9dbeb4448910aadc1ab`
Status: QUEUED / Bridge result not yet present.

## 5 — Metal hose tail 2-inch CTR diagnostic

GSC: 5 clicks / 129 impressions / CTR 3.88% / avg position 4.36.

Exact execution prompt:

> محصول «سرشلنگ فلزی ۲ اینچ» را فقط Search/Inspect کن. ID، عنوان، URL، slug، دسته، مشخصات و Queryهای واقعی GSC را تثبیت کن. بررسی کن Intent کاربر خرید سرشلنگ، اتصال لوله/شلنگ یا سایز ۲ اینچ است و آیا صفحه دیگری همان Intent را می‌گیرد. جنس، رزوه، فشار یا کاربردی که در صفحه موجود نیست اضافه نکن. هیچ Write انجام نده؛ فقط تشخیص و پیشنهاد بعدی ثبت شود. confirm=false.

Bridge request: `bridge-v3-queue/k20-next10-20260908-search-metal-hose-tail2.json`
Commit: `50ba02d2c5dcd977d94ddf5a06ed66553834579c`
Status: QUEUED / Bridge result not yet present.

## 6 — Metal hose tail 1-inch CTR diagnostic

GSC: 9 clicks / 185 impressions / CTR 4.86% / avg position 4.12.

Exact execution prompt:

> محصول «سرشلنگ فلزی ۱ اینچ» را فقط Search/Inspect کن. هویت و ID را تثبیت کن، Queryهای GSC را به همین URL Map کن و آن را با سرشلنگ ۲ اینچ جدا نگه دار. بررسی کن آیا Snippet فعلی به اندازه کافی سایز و نیت خرید را روشن می‌کند. هرگونه فشار، آلیاژ، استاندارد یا مشخصه ناموجود ممنوع است. هیچ Title/Meta/Content/Slug یا داده تجاری را تغییر نده. confirm=false.

Bridge request: `bridge-v3-queue/k20-next10-20260908-search-metal-hose-tail1.json`
Commit: `7a6ec5636dd95ff65e31261755b8a13bfce1346a`
Status: QUEUED / Bridge result not yet present.

## 7 — Abluleh 110 mm equal coupling diagnostic

GSC: 3 clicks / 131 impressions / CTR 2.29% / avg position 7.39.

Exact execution prompt:

> محصول «رابط مساوی ۱۱۰ میلی‌متر آبلوله» را فقط Search/Inspect کن. ID، برند، سایز، عنوان، URL و slug را از داده زنده تثبیت کن. Queryهای GSC را استخراج کن و بررسی کن آیا Intent روی «رابط ۱۱۰»، «رابط مساوی» یا برند آبلوله متمرکز است. از ساخت SKU، فشار، جنس یا سازگاری خودداری کن. Cannibalization با سایر رابط‌های ۱۱۰ را بررسی کن. در این مرحله هیچ Write انجام نده. confirm=false.

Bridge request: `bridge-v3-queue/k20-next10-20260908-search-abluleh-coupling110.json`
Commit: `46b99628a250f23b7a1acc90d00d546678b86827`
Status: QUEUED / Bridge result not yet present.

## 8 — Iron check valve 4-inch diagnostic

GSC: 3 clicks / 99 impressions / CTR 3.03% / avg position 6.80.

Exact execution prompt:

> محصول «سوپاپ آهنی ۴ اینچ» را فقط Search/Inspect کن. هویت، ID، عنوان، slug، URL و مشخصات فعلی را ثبت کن. Queryهای GSC را به همین صفحه Map کن و Intent «سوپاپ»، «شیر یکطرفه» یا عبارت‌های سایزی را بدون فرض از داده واقعی مشخص کن. صفحه ۵ اینچ را جدا نگه دار. هیچ مشخصه فنی یا داده تجاری جدید نساز و هیچ Write نکن. confirm=false.

Bridge request: `bridge-v3-queue/k20-next10-20260908-search-iron-check-valve4.json`
Commit: `0736d9238e106ae9d5894fd3010be1601268cec5`
Status: QUEUED / Bridge result not yet present.

## 9 — Iron check valve 5-inch diagnostic

GSC: 2 clicks / 84 impressions / CTR 2.38% / avg position 6.60.

Exact execution prompt:

> محصول «سوپاپ آهنی ۵ اینچ» را فقط Search/Inspect کن. ID، عنوان، slug، URL، دسته و داده موجود را تثبیت کن. Query-to-page mapping را استخراج و با مدل ۴ اینچ تفکیک کن. اگر Queryها عبارت «شیر یکطرفه» دارند فقط در صورت شواهد واقعی آن را در پیشنهاد بعدی لحاظ کن. فشار، جنس، استاندارد و سازگاری را حدس نزن. هیچ Write انجام نده. confirm=false.

Bridge request: `bridge-v3-queue/k20-next10-20260908-search-iron-check-valve5.json`
Commit: `92fe10d67357d7f68bf451487f05c9e799dfc1e9`
Status: QUEUED / Bridge result not yet present.

## 10 — PE saddle 63x63 mm diagnostic

GSC: 4 clicks / 124 impressions / CTR 3.23% / avg position 9.69.

Exact execution prompt:

> محصول «کمربند پلی‌اتیلن ۶۳×۶۳ میلی‌متر» را فقط Search/Inspect کن. هویت و ID را تثبیت کن و مطمئن شو این محصول با Request قبلی «کمربند ۲۰×۶۳» اشتباه نشود؛ این‌ها دو Intent/محصول متفاوت‌اند. Queryهای GSC را Map کن، عنوان/URL/slug و مشخصات موجود را ثبت کن و Cannibalization سایزی را بررسی کن. هیچ مشخصه، فشار، رزوه، برند، قیمت یا SKU نساز. هیچ Write انجام نده. confirm=false.

Bridge request: `bridge-v3-queue/k20-next10-20260908-search-pe-saddle63x63.json`
Commit: `e2662ea1c4dff0664f8e35e38270456d6742115f`
Status: QUEUED / Bridge result not yet present.

## Execution result

All ten new GitHub queue files were created successfully on `main`.

A direct listing/search of `bridge-v3-results` after queue creation found no file with prefix `k20-next10-20260908`. Recent Git history also shows only the ten queue commits and no subsequent Local Bridge result commit. Therefore the Local Bridge agent is still not consuming the queue at this checkpoint.

No WordPress mutation is claimed for this sprint. No WPVibe call was used. No already-pending next-five request was duplicated.

## New regression evidence discovered during execution

The public page for the Vispar polymer-handle 1-inch ball valve is reachable and currently displays seller name `فروشگاه اینترنتی باران` while prior sprint state had Seller Entity Unification marked DONE/PASS. Treat this as regression evidence requiring Bridge/source verification, not as permission to repeat the previous seller write blindly.

## Next acceptance gate

For each of the ten tasks, the next gate is a matching file in `bridge-v3-results` with a successful search/inspect response. Only after identity and query ownership are verified may a separate minimal apply request be considered. Any apply must be followed by read-back before it can be reported as completed.
