# K21 GSC50 Live Findings Addendum — 2026-09-08

This addendum records new live evidence discovered after `reports/k21-gsc50-intent-ownership-sprint-20260908.md`.

## 1. Seller entity regression — confirmed on public product HTML

Public page checked:
`شیر توپی تک‌ضرب دسته پلیمری ویسپار ۱ اینچ (۳۲ میلی‌متر)` / product ID 135323.

Observed public output:
- visible brand/site identity: کشاورز بیست
- visible seller label near buy box: `فروشگاه اینترنتی باران`
- seller detail section also renders `فروشگاه اینترنتی باران`
- shipping line says `ارسال توسط کشاورز بیست`

Database/WordPress readback:
- post_author = 59
- user 59 user_login = `baran`
- user 59 user_nicename = `baran`
- user 59 display_name = `کشاورز بیست`
- user 59 nickname = `کشاورز بیست`
- product_sup taxonomy for product 135323 = `کشاورز بیست`
- no usermeta/postmeta/options value containing `فروشگاه اینترنتی باران` was found in targeted DB checks.

Theme inspection:
- active IranKala theme was cloned to a WPVibe draft only; live theme was not published/changed.
- seller/vendor widget classes exist in theme (`IRK_Widget_Vendor_Info`, product vendor components), but relevant files are ionCube-protected.
- no readable theme source contains the literal `فروشگاه اینترنتی باران`.

Decision:
- This is a real entity/trust inconsistency and should be P0/P1 before scaled content work.
- Do not change user_login or product author blindly; these identifiers may be operational dependencies.
- Existing next-10 Bridge request for the 1-inch Vispar ownership audit already includes seller-regression inspection; do not duplicate it.
- Required acceptance after root-cause fix: all public seller labels, Organization/Product seller structured data, vendor detail block and shipping identity must consistently resolve to `کشاورز بیست` while preserving account/auth/order relationships.

## 2. Trinox Organic — snippet/business-data mismatch

Product ID 140226:
- Product: `کود مایع آلی پتاسیم ( ترینوکس آلی ) بنیز`
- status: publish
- stock_status: instock
- SKU: blank
- price: blank
- current Yoast title: `کود ترینوکس آلی پتاسیم بنیز | قیمت و خرید`
- current meta: `کود مایع پتاسیم ترینوکس آلی بنیز؛ برچسب، مشخصات ثبت‌شده و نکات انتخاب را پیش از خرید در کشاورز بیست بررسی کنید.`
- GSC query `ترینوکس آلی`: 23 impressions, 0 clicks, avg position ~8.65.

The content contains product-specific analysis/usage tables and aligns substantially with the Beniz manufacturer page, but the SEO title promises `قیمت` while no price currently exists in WooCommerce.

Decision:
- route SKU/price to Business Data queue; never fabricate.
- until a real price is present, test a non-price title rather than promising a price that is not shown.
- candidate only after Bridge execution/readback is healthy: `ترینوکس آلی بنیز؛ کود مایع آلی پتاسیمی | کشاورز بیست`.
- keep official manufacturer evidence as the source for technical tables; do not import third-party claims.

## 3. Fisher XGreen 20L — NO-OP on title/meta for now

Product ID 142029:
- Product: `کود ماهی مایع فیشر ایکس گرین ۲۰ لیتری (Fisher XGreen)`
- price present
- stock quantity 1 / instock
- current Yoast title: `کود ماهی فیشر ایکس گرین ۲۰ لیتری | قیمت و خرید`
- current meta: `خرید کود ماهی مایع فیشر ایکس گرین ۲۰ لیتری با آنالیز ۸-۵-۸؛ مناسب کودآبیاری و مصرف ریشه‌ای، همراه با روش مصرف و نکات اختلاط.`
- GSC query `ماهی فیشر`: 24 impressions, 0 clicks, avg position ~6.46.

The page already has a decision summary, verified-current-page analysis values, limitations, FAQ, irrigation notes and a clear product identity.

Decision:
- do not rewrite merely because CTR is 0 on a 24-impression sample.
- next lever should be authority/internal links/brand evidence/real media and query ownership, not another title rewrite.
- competitor claims/testimonials/dose tables must not be copied unless exact label evidence supports them.

## 4. API/agent-readiness P2 finding

WooCommerce REST product search intermittently emits PHP warnings:
`array_flip(): Can only flip string and integer values ... class-wc-rest-posts-controller.php line 512`

Requests still return data.

Decision:
- record as P2 API/agent-readiness regression.
- do not modify production during this SEO sprint.
- later reproduce on staging and isolate whether a custom REST field/filter returns non-scalar values to WooCommerce's fields filtering logic.

## 5. 30-orders/day reality model

Current fresh GSC window: 834 organic clicks over 28 days ~= 29.8 Google clicks/day.

Target: 30 completed orders/day.

Illustrative qualified-session requirements by conversion rate:
- 1% conversion -> 3,000 sessions/day -> 84,000 sessions/28d
- 2% -> 1,500/day -> 42,000/28d
- 3% -> 1,000/day -> 28,000/28d
- 5% -> 600/day -> 16,800/28d

Relative to the current 834 GSC clicks/28d, those levels are roughly 101x, 50x, 34x and 20x respectively if Google organic alone carried the entire target. Actual orders can also come from direct, repeat, social, referral and assisted channels.

Decision:
- `Harvest`: improve existing position-3-to-10 ownership/CTR/CRO.
- `Expansion`: grow the total query universe using decision-oriented hubs, product family selectors, compatibility data, calculators, problem/use-case content, original evidence, brand/entity authority and earned references.
- optimize toward qualified commercial sessions and complete-basket conversion, not raw traffic or rank alone.

## 6. Existing non-duplicate queue guardrail

The repository already contains a separate `keshavarz20-next10-sprint-20260908.md` with ten read-only Bridge diagnostic requests, including:
- Vispar polymer 1in ownership/seller audit
- 3in threaded iron flange
- welded elbow 110mm
- welded elbow 90mm
- metal hose tail 2in
- metal hose tail 1in
- Abluleh coupling 110mm
- iron check valve 4in
- iron check valve 5in
- PE saddle 63x63

No matching `k20-next10-20260908-*` files were found in the current `bridge-v3-results` directory listing at this checkpoint. Do not duplicate these requests.

## Final priority order

1. Seller entity public mismatch root cause/fix + readback.
2. Finish preserved Vispar 135349 apply/readback result chain; no duplicate request.
3. Saddle 63 family owner/selector (category 752) and exact 63x1/2 vs 63x2 routing.
4. Valve parent/family owner selectors (757/762/763) and 2in vs 2.5in routing.
5. Tank 100/200 family comparison/selector.
6. Miracle N Plus vs Organic Marvel differentiation/ownership.
7. Polys 20L entity signals; legacy slug migration remains HOLD.
8. PE elbow generic family owner vs exact sizes.
9. Trinox snippet/business-data mismatch.
10. Fisher title/meta NO-OP; authority/internal linking/media next.

No production WordPress write is claimed in this addendum.
