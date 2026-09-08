# K21 Seller / Vispar / Fertilizer Tank Live Checkpoint — 2026-09-08

## Scope
User requested completion of:
1. Vispar `product_brand` term 788 stale Yoast metadata.
2. Global seller normalization: every published product must publicly show seller `کشاورز بیست` only.
3. Publish a generic fertilizer-tank intent owner after seller cleanup.
4. Audit all published products for seller identity.

## 1) Full published-product seller-author audit — DONE
Direct WordPress DB read before WPVibe cap re-closed returned **673 published products** distributed across exactly 5 authors:
- author 59: 377 products
- author 6: 231 products
- author 107: 39 products
- author 58: 24 products
- author 4: 2 products

All five WordPress users already have `display_name = کشاورز بیست`.
User identity snapshot:
- ID 4: login/nicename `roosta`, display `کشاورز بیست`
- ID 6: login/nicename `reza`, display `کشاورز بیست`
- ID 58: login/nicename `irankesht`, display `کشاورز بیست`
- ID 59: login/nicename `baran`, display `کشاورز بیست`
- ID 107: login `Ebrahimi.M`, nicename `ebrahimi-m`, display `کشاورز بیست`

First/last names are already normalized to variants of `کشاورز بیست`. Nicknames are mixed (`کشاورز بیست`, `keshavarz20`, `irankesht`, `Ebrahimi.M`).

A targeted usermeta value search across all five authors found no `باران` value on author 59. A targeted options search found `باران` only inside `wpseo_taxonomy_meta`, confirming the stale Vispar Yoast issue but not explaining the public seller card.

Conclusion: do NOT change product authors, `user_login`, `user_nicename`, or real product brands. The remaining seller mismatch is in the IranKala/vendor presentation identity or a legacy vendor profile/cache layer.

## 2) Public seller contradiction — STILL CONFIRMED FROM CRAWLED PUBLIC PAGE
Known canary product 135323 publicly shows:
- Seller: `فروشگاه اینترنتی باران`
- Shipping: `ارسال توسط کشاورز بیست`
- Site/Organization identity: `کشاورز بیست`

This contradiction is the P0 seller issue. Public crawl is older than the DB audit, so final live acceptance requires a fresh render after the vendor-layer fix/cache purge.

## 3) Content Ops capability gap and safe extension — PREPARED, NOT DEPLOYED
Current live Keshavarz20 Content Ops Bridge v1.0.0 supports posts/pages/products/categories/tags/media/menu/site settings but not `product_brand` or user/vendor identity. A live probe for term 788 through `product_brand` returned `k20_invalid_resource`.

A surgical local v1.1.0 extension was built and verified. It adds only:
- controlled `product_brand` support;
- a read-only full seller-author audit;
- a restricted seller-identity normalization to exact public name `کشاورز بیست`.

It explicitly does not alter login, nicename, product author, product slug, or product brands.
Local ZIP SHA256: `bfd26f6fcef9a5202c7946874378c79e908f9a199333b05456918689681e730b`.

It is intentionally NOT declared live because there is no safe plugin-deploy action in the currently installed Bridge and WPVibe fair-use closed again before deployment.

## 4) Vispar term 788 — VISIBLE HUB CLEAN, YOAST STALE META LIVE FIX STILL BLOCKED
Desired exact Yoast values remain:
- title: `ویسپار (Vispar) | شیرآلات و اتصالات آبیاری | کشاورز بیست`
- description: `محصولات ویسپار در کشاورز بیست؛ بررسی شیر توپی، شیر پروانه‌ای و اتصالات آبیاری بر اساس نوع، سایز و مدل واقعی هر محصول پیش از خرید.`
- focus keyword: `محصولات ویسپار`

Do not change canonical/noindex/slug.
The visible brand description was already cleaned in the prior sprint. The remaining stale Yoast taxonomy/indexable record still needs a term-scoped write/reindex. Current Bridge v1.0.0 cannot address `product_brand`; WPVibe closed again before the write.

## 5) Generic fertilizer-tank owner — LIVE DONE
Before publishing, a fresh Bridge readback verified the two exact SKU owners:

### Product 140406 — 100 L
- SKU: `170010003`
- published/in stock
- registered capacity: 100 L
- registered sheet thickness: 3 mm
- registered inlet/outlet: 3/4 inch

### Product 140407 — 200 L
- SKU: `170010004`
- published/in stock
- registered capacity: 200 L
- registered sheet thickness: 3 mm
- registered inlet/outlet: 1 inch

No existing generic tank owner page existed.

Published new page:
- ID: **144241**
- title: `تانک کود؛ راهنمای انتخاب مخزن تزریق کود ۱۰۰ و ۲۰۰ لیتری`
- URL: `https://keshavarz20.com/راهنمای-انتخاب-تانک-کود/`
- Yoast title: `تانک کود ۱۰۰ و ۲۰۰ لیتری؛ راهنمای انتخاب | کشاورز بیست`
- focus keyword: `تانک کود`
- status: `publish`

Readback PASS.

Both exact product excerpts were then updated to link back to the generic owner:
- 140406 apply HTTP 200 / after readback present
- 140407 apply HTTP 200 / after readback present

This implements the intended ownership model:
- generic `تانک کود` -> decision/comparison owner 144241
- exact `تانک کود 100 لیتری` -> product 140406
- exact `تانک کود 200 لیتری` -> product 140407

No 60/90 L inventory, pressure rating, or dynamic price was fabricated.

## Remaining exact live actions
1. Identify the exact IranKala/vendor source that converts legacy author identity into public seller cards.
2. Canary fix product 135323 so public seller becomes `کشاورز بیست` without changing manufacturer brand or product author.
3. Fresh public readback; then apply same vendor identity normalization across all five product-author identities and purge cache.
4. Audit all 673 published products by author/source and verify no seller label other than `کشاورز بیست` remains.
5. Apply term-scoped Yoast fix to `product_brand` term 788, rebuild its Yoast indexable, and verify public head/indexability.

## Current blocker
WPVibe opened briefly and allowed the full 673-product author audit, then the rolling fair-use window closed again and reported the next availability around 2026-09-08 08:56 UTC. The GitHub Local Bridge remains live, but current Content Ops v1.0.0 intentionally does not expose user/vendor or product_brand mutations.

No false Done claim is made for Seller or term 788 until fresh live readbacks pass.
