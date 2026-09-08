# کشاورز بیست — Sprint 10 اجرای Intent Ownership + Market Expansion

Date: 2026-09-08
Site: https://keshavarz20.com/
GSC window used: 2026-08-11..2026-09-07

## Operating rule

این Sprint عمداً ۱۰ Prompt را به «۱۰ بازنویسی Title» تبدیل نکرد. واحد تصمیم:

`Query -> Intent -> Owner Page -> Cannibalization -> Evidence -> Minimal Change -> Readback`

قواعد:
- هیچ قیمت، SKU، فشار، مقدار مصرف، استاندارد یا سازگاری حدسی وارد نشد.
- URL سالم بدون Redirect/Index evidence تغییر نکرد.
- Query عمومی به Hub/Category، Query نوع/سایز به Family Hub و Query مدل دقیق به SKU هدایت می‌شود.
- Write فقط جایی انجام شد که هویت صفحه و داده محصول تثبیت بود.
- Seller Source که هنوز قابل اثبات نیست به‌جای Patch کور HOLD شد.

---

# نتیجه ۱۰ کار

## 1) Seller Entity — DIAGNOSTIC COMPLETE / WRITE HOLD

### داده تأییدشده WordPress
- user 59: display_name = «کشاورز بیست»
- user 59: nickname = «کشاورز بیست»
- user_login / user_nicename هنوز `baran` است.
- taxonomy `product_sup` term 875 = «کشاورز بیست» و 568 محصول دارد.
- Organization/Website schema در Yoast = «فروشگاه اینترنتی کشاورز بیست».
- DB exact-search برای عبارت «فروشگاه اینترنتی باران» در posts/postmeta/usermeta/options/termmeta نتیجه‌ای نداد.
- Vendor widget قالب IranKala در فایل `widgets/vendor-info.php` ionCube protected است؛ منبع نهایی label از کد قابل خواندن نیست.

### Evidence عمومی
نسخه crawl‌شده صفحه محصول 135323 هنوز Buy Box و جزئیات فروشنده را «فروشگاه اینترنتی باران» نشان می‌دهد، درحالی‌که همان صفحه «ارسال توسط کشاورز بیست» دارد.

### تصمیم
- `user_login` یا `user_nicename` کور تغییر داده نشد؛ این کار می‌تواند ورود، URL یا وابستگی Theme را خراب کند.
- Data Entity پایه درست است؛ منشأ نمایش قدیمی در لایه Vendor/Theme باقی مانده و باید با Source قابل‌ویرایش/نسخه بدون ionCube یا تنظیم Vendor Profile حل شود.
- این تنها Task این Sprint است که Source-level mutation آن عمداً HOLD است.

## 2) خانواده کمربند 63 — APPLIED + READBACK PASS

Category owner: term 752 `کمربند انشعاب پلی اتیلن`.

محصولات واقعی 63 تثبیت شدند، از جمله:
- 140595: 63 × 1/2 in
- 135058: 63 × 3/4 in
- 135060: 63 × 1 in
- 140610: 63 × 2 in
- 135201: 63 × 63 mm

تغییر اعمال‌شده روی Category 752:
- توضیح روشن «قطر لوله اصلی» در برابر «سایز خروجی».
- جدول Selector برای خانواده 63.
- لینک مستقیم به SKUهای 63×1/2، 63×3/4، 63×1، 63×2 و 63×63.
- بلوک «این مدل را نخرید اگر...» برای پیشگیری از خرید اشتباه.
- لینک به اتصالات پلی‌اتیلن و شیرآلات به‌عنوان اقلام بعدی مسیر.

Readback DB marker: `PASS-saddle`.

Owner policy:
- `کمربند 63 / کمربند لوله 63 / کمربند پلی اتیلن 63` -> Category 752
- `63×X` -> exact SKU

## 3) معماری شیرآلات پلی‌اتیلن — APPLIED + READBACK PASS

Owner layers:
- 757 `شیرآلات پلی اتیلن` = generic valve intent
- 762 `شیر توپی پلیمری` = ball-valve family intent
- 763 `شیر پروانه‌ای پلیمری` = butterfly family intent
- Brand + type + size + handle = exact SKU

### Category 757
تغییر اعمال شد:
- انتخاب نوع شیر قبل از سایز.
- لینک واضح به 762 و 763.
- توضیح mm/inch به‌عنوان راهنمای تشخیص، نه Claim برای همه محصولات.
- هشدار: 2.5in/75 جای 2in/63 نیست.

Readback: `PASS-valves`.

### Category 762
تغییر اعمال شد:
- لینک مستقیم به Vispar 1in/32 polymer.
- Vispar 2in/63 polymer.
- Vispar 2in/63 metal.
- Vispar 2.5in/75 polymer.
- توضیح تفاوت 2in و 2.5in.
- توضیح وجود variant دسته پلیمری/فلزی بدون ادعای عملکرد حدسی.

Readback: `PASS-ball`.

### Category 763
تغییر اعمال شد:
- خانواده Vispar 3in/90، 4in/110، 5in/125، 6in/160 لینک شدند.
- Generic `شیر پروانه ای ویسپار` به Family context منتقل شد.
- هشدار اینکه شیر توپی 4in و پروانه‌ای 4in محصول یکسان نیستند.

Readback: `PASS-butterfly`.

## 4) Routing شیر 2in / 2.5in — APPLIED + READBACK PASS

Known GSC routing issue:
- Query `شیر ۲ اینچ پلی اتیلن` صفحه 135331 (2.5in/75) را around position 4 نمایش داده بود.
- Exact correct polymer 2in page = 135329.
- Metal 2in page = 135349 و کار قبلی Title آن قبلاً queue شده بود؛ duplicate Title write انجام نشد.

### Product 135331 — 2.5in / 75mm
Short description تغییر کرد:
- هویت 2.5in/75 دوباره در بالا تثبیت شد.
- متن صریح: «این مدل ۲ اینچ نیست».
- Link به 135329 با anchor «مدل ۲ اینچ / ۶۳ میلی‌متر».

Readback: `PASS-2.5-routing`.

### Product 135329 — 2in / 63mm
Short description تغییر کرد:
- هویت 2in/63 تثبیت شد.
- توضیح جلوگیری از اشتباه با 2.5in.
- link به Category 762.

Readback: `PASS-2-routing`.

## 5) تانک کود 100/200 — APPLIED + READBACK PASS

Live data used:
- 140406 = 100L, SKU 170010003, in stock, registered inlet/outlet 3/4in, sheet 3mm.
- 140407 = 200L, SKU 170010004, in stock, registered inlet/outlet 1in, sheet 3mm.

Applied:
- دو SKU به‌صورت دوطرفه به هم لینک شدند.
- Compare block روی هر دو صفحه اضافه شد.
- انتخاب صرفاً بر اساس ظرفیت منع شد؛ اتصال ثبت‌شده و شرایط واقعی نصب نیز باید تطبیق داده شود.

Readback:
- 140406 `PASS-tank100`
- 140407 `PASS-tank200`

Owner policy:
- exact 100L/200L query -> exact SKU
- generic `تانک کود / مخزن تزریق کود` -> comparison/family context, نه تولید صفحه thin جدید.

## 6) خانواده «معجزه‌گر» — APPLIED + READBACK PASS

Entities:
- 140725 = N Plus, in stock.
- 140854 = Organic Marvel, out of stock, no price.

GSC نشان داده بود Queryهای generic `خواص`, `چیست`, `طریقه استفاده`, `ترکیبات` بین این دو entity پخش می‌شوند.

Applied to both short descriptions:
- بلوک «کدام معجزه‌گر را می‌خواهید؟».
- Cross-link between N Plus and Organic Marvel.
- هشدار صریح که ترکیبات/دوز/خواص یک variant به دیگری منتقل نمی‌شود.
- Organic Marvel availability state حفظ شد و هیچ price/dose ساخته نشد.

Readback:
- 140725 `PASS-miracle-nplus`
- 140854 `PASS-miracle-organic`

Competitor gap:
برخی صفحات بازار ادعاهای بسیار گسترده برای «معجزه‌گر» بدون تفکیک variant ارائه می‌کنند. مزیت کشاورز بیست باید Variant disambiguation + Label evidence باشد، نه ادعای بزرگ‌تر.

## 7) Polys XGreen 20L — ENTITY APPLIED / URL HOLD

Product 140841 identity:
`محلول پلی‌اس ایکس گرین ۲۰ لیتری؛ گوگرد چندظرفیتی (Polys XGreen)`

Legacy permalink هنوز شامل `کلسیم-کراپ-ایکس-گرین` است.

Yoast indexable:
- indexable = yes
- no custom canonical override
- current title = `خرید محلول پلی اس ایکس گرین ۲۰ لیتری | کشاورز بیست`
- current description describes Polys 20L.

GSC current page queries include Polys / گوگرد مایع terms و همین old URL هنوز Search visibility دارد.

Decision:
- URL migration HOLD؛ بدون backlink/index/redirect proof تغییر نمی‌کند.
- Title/Meta مناسب است؛ rewrite صرفاً برای تغییر انجام نشد.
- Hub XGreen term 846 تغییر کرد و لینک مستقیم با identity کامل `محلول پلی‌اس ایکس گرین ۲۰ لیتری (Polys XGreen)` به old URL اضافه شد.
- Category متن صریح دارد که هویت محصول را از نام/محتوا بررسی کند، نه نامک قدیمی URL.

این کار Entity signal را بدون شکستن URL تقویت می‌کند.

## 8) Trinox Organic — APPLIED + READBACK PASS

Product 140226:
- Product identity: `کود مایع آلی پتاسیم (ترینوکس آلی) بنیز`.
- Stock state = in stock.
- Price = blank.
- SKU = blank.
- old Yoast title وعده `قیمت و خرید` می‌داد.

Applied Yoast title:
`ترینوکس آلی بنیز؛ کود مایع آلی پتاسیمی | کشاورز بیست`

Reason:
بدون Price، Snippet نباید Promise «قیمت» بدهد.

Readback exact PASS.
Cache after Yoast write: LiteSpeed + Elementor CSS + object cache were automatically purged by WPVibe.

Official manufacturer material for Trinox was used only to confirm identity/context; no market price was copied into Keshavarz20.

## 9) زانو پلی‌اتیلن — APPLIED + READBACK PASS

Category owner discovered:
- term 745 = `زانو پلی اتیلن پیچی`, count 14.

Actual products include:
- one-female 32mm/1in
- one-female 63mm/2in
- equal 32mm
- equal 63mm
- one-male 63mm
- other sizes.

Applied Category 745:
- Selector `type -> size -> exact SKU`.
- explicit distinction: مساوی vs یکسر ماده vs یکسر نر.
- links to 32 and 63 examples.
- warning that `زانو مساوی 63` and `زانو یکسر ماده 2in` are not interchangeable.

Readback: `PASS-elbow`.

Owner policy:
- generic `زانو پلی اتیلن` -> category 745
- type + size -> exact SKU.

## 10) Market Expansion beyond GSC — RESEARCH COMPLETE / BACKLOG BUILT

Important boundary:
GSC only sees queries where Keshavarz20 already received an impression. External SERP language below is an Expansion source, not proof of exact search volume. No phrase is labeled «بیشترین سرچ» without a true volume source such as Keyword Planner/Bing keyword research.

### External competitor patterns observed

1. **Vispar/PE fittings competitors**
   - Strong: dense size tables and product range.
   - Weak: limited project-level chooser, wrong-size prevention and full-basket compatibility.
   - Keshavarz20 advantage: family selector + exact SKU identity + complementary-parts graph.

2. **Drip tape competitors**
   - Strong: spacing, thickness, flow, pressure, roll length, crop/soil guides.
   - Weak: data often mixed across brands/models; calculators and exact inventory connection are inconsistent.
   - Keshavarz20 advantage: existing calculator is already an organic winner; connect it to verified product data and buying path.

3. **Layflat/threaded hose competitors**
   - Strong: sizes, pressure language, accessories.
   - Weak: selection often product-list-first rather than project-first.
   - Keshavarz20 advantage: pipe type × diameter × working requirement × outlet count × fittings bundle.

4. **Irrigation filter competitors/manufacturers**
   - Strong: disk/screen, micron, connection, flow tables.
   - Weak: end-user explanation of water source -> filtration choice -> downstream drip/tape requirement varies.
   - Keshavarz20 advantage: filter selector based on verified product specs and water/system inputs.

5. **Fertigation tanks**
   - Strong: capacities/connections shown as variants.
   - Weak: little project decision layer in many stores.
   - Keshavarz20 advantage: 100-vs-200 comparison using only own registered product data.

6. **Fertilizers**
   - Competitor weakness: broad performance claims can outrun label evidence.
   - Keshavarz20 advantage: exact variant, label/data provenance, limitations, honest availability and compatibility questions.

### GSC expansion evidence

#### Drip tape
`ماشین حساب نوار تیپ` -> 124 clicks / 907 impressions / CTR 13.67% / avg position 2.64.
Commercial tape category itself is weak for generic terms (`نوار تیپ`, `خرید نوار تیپ`, `قیمت نوار تیپ آبیاری`).

Decision: replicate Tool -> Decision Guide -> Category -> SKU architecture.

#### Threaded hose / layflat
Fresh GSC for `لوله نخدار` is low-volume and positions are around page 2-3; `لی فلت` returned no rows in this window.

Decision: Expansion opportunity rather than current Harvest opportunity.

#### Filter
No relevant fresh query rows at position <=30 for `فیلتر` in this window.

Decision: current Search demand capture is weak; build only from actual inventory/spec coverage, not generic content farming.

---

# Top 20 next expansion opportunities

Priority labels are operational, not guaranteed ranking scores.

1. **P0 — Seller entity source fix**: remove remaining public `باران` label only when source is editable/proven.
2. **P1 — Drip Tape Commercial Hub**: connect winning calculator to tape category and verified stocked models.
3. **P1 — Drip Tape Selector**: crop/row spacing/soil/row length -> recommended product criteria; product-specific numbers only from verified model data.
4. **P1 — Tape fittings bundle builder**: tape length -> header/valves/connectors/end pieces quantity.
5. **P1 — PE Valve selector**: size -> ball/butterfly -> connection -> handle -> exact SKU; architecture now seeded in 757/762/763.
6. **P1 — PE saddle selector**: main pipe -> outlet -> exact SKU; architecture now seeded in 752.
7. **P1 — PE elbow selector**: equal/female/male -> mm/inch -> exact SKU; architecture now seeded in 745.
8. **P1 — Layflat/threaded-hose calculator**: field length + line count + diameter + outlets -> pipe/fittings checklist.
9. **P1 — Layflat compatibility graph**: hose -> hose tail -> clamp -> outlet -> tape/rain pipe -> end closure.
10. **P1 — Filter selector**: water source + required flow + filtration grade + connection -> exact verified filter family.
11. **P1 — 63mm decision hub**: explain 63mm/2in across valves, elbows, saddles without merging different connection types.
12. **P1 — XGreen entity directory**: exact product name/variant/availability; no cross-product dosage claims.
13. **P1 — Polys label/evidence strengthening**: obtain official current label/catalog evidence before any claim expansion or URL migration.
14. **P1 — Trinox business-data fix**: confirm actual price/SKU or keep price promise absent; product SEO title already corrected.
15. **P1 — Business data queue**: missing price/SKU on in-stock money pages before `قیمت/خرید` snippet promises.
16. **P2 — Tank family decision guide**: generic tank intent -> 100 vs 200 and connection/installation checks; SKU cross-links already applied.
17. **P2 — Miracle family comparison**: generic `چیست/خواص/ترکیبات` -> variant-disambiguation content using label evidence; SKU cross-links already applied.
18. **P2 — Product-tag cleanup for tape/valve synonyms**: duplicate low-value tag landing pages must be MERGE/NOINDEX only after GSC/cannibalization check; never blanket noindex.
19. **P2 — Internal authority from calculator/knowledge pages**: contextual links to matching commercial owners, not exact-match sitewide stuffing.
20. **P2 — Evidence assets**: real label photos, size diagrams, compatibility tables, installation photos and product-family comparison images for AI/Search citation value.

---

# Competitor gap -> Keshavarz20 strength

The positioning for this system is:

**«ارزان‌تر نیستیم؛ اشتباه کمتر می‌فروشیم.»**

Translate this into page behavior:
1. Tell the buyer what information is required before purchase.
2. Explain what nearby product they may confuse it with.
3. Show exact sibling models.
4. Show complementary parts needed to finish the installation/use case.
5. Use real product data and label/source evidence.
6. If a value is unknown, say it is unknown rather than fabricating it.
7. Let price become one decision variable, not the page’s whole value proposition.

---

# Write/readback inventory this sprint

### Category writes
- 752 saddle owner — PASS
- 757 PE valve owner — PASS
- 762 polymer ball-valve owner — PASS
- 763 polymer butterfly owner — PASS
- 745 PE elbow owner — PASS
- 846 XGreen entity hub / Polys link — applied

### Product writes
- 135331 2.5in routing — PASS
- 135329 2in routing — PASS
- 140406 tank 100 compare — PASS
- 140407 tank 200 compare — PASS
- 140725 Miracle N Plus disambiguation — PASS
- 140854 Organic Marvel disambiguation — PASS

### SEO metadata
- 140226 Trinox Yoast title — PASS exact readback

### No-op/HOLD by design
- 140841 Polys slug migration — HOLD; old URL still has search visibility and current identity/title/meta are relevant.
- Seller public label source — HOLD mutation; exact WordPress identity data is correct but protected Theme Vendor source is not safely editable/proven.
- 135349 Vispar metal-handle 2in title — no duplicate write; prior queue exists.
- K60 title — do not reapply.

---

# Measurement protocol

Do not judge this sprint by same-day rankings.

Track after recrawl:
- query-to-page routing for `شیر ۲ اینچ پلی اتیلن`;
- generic vs exact ownership in saddle/valve/elbow families;
- CTR and position of owner categories;
- Trinox snippet promise accuracy;
- crawl/index state of Polys old URL;
- conversion: product view -> add-to-cart / quotation / WhatsApp where analytics data is available.

For Category/selector architecture, compare 14/28-day periods only after sufficient impressions.

---

# Sprint verdict

- 9/10 tasks reached a safe executable/decision-complete state.
- 1/10 (Seller visual label) reached source diagnosis but not safe mutation because the remaining renderer is inside protected vendor-theme logic and public crawl evidence may be cached.
- No risky URL migration, no fabricated technical data, no duplicate queued work.
- Next highest-leverage build: Drip Tape commercial hub + calculator-to-commerce graph, followed by Layflat and Filter selectors.