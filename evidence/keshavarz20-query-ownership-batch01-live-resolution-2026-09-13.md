# Keshavarz20 Query Ownership Batch01 — Live Resolution

Date: 2026-09-13
Site: https://keshavarz20.com
Mode: evidence-first, minimal-write

## Runner state

Existing Bridge run `34720104297` remains queued on the self-hosted Windows runner. No duplicate run was created. The main workflow was restored to `workflow_dispatch` only in commit `c2d3235fbe5e43df14bbf2578ed8fcdcca3e6ffe` so future request/evidence commits do not create accidental queued jobs.

## Evidence path used while Runner is unavailable

- current Google Search Console last-28-day query/page evidence;
- existing GitHub request/workflow evidence;
- narrowly scoped read-only WordPress SQL via WPVibe only after GitHub/public routes could not resolve stable IDs;
- one server-side content patch for the single evidence-backed internal-link correction;
- no product/taxonomy/commerce writes.

## QO-01 — کمربند پلی اتیلن 63

### Stable live IDs

- Product `140610` — `کمربند انشعاب پلی‌اتیلن 63 × 2 اینچ` — publish
- Product `140595` — `کمربند پلی‌اتیلن ۶۳ × ۱/۲ اینچ | انشعاب لوله ۲۰ میلی‌متر` — publish
- Family category `752` — `کمربند انشعاب پلی اتیلن` — slug `polyethylene-saddle-clamp` — 30 products

Both candidate products are current members of category 752.

### Current owner evidence

Category 752 already contains a dedicated visible section for common 63-mm-line saddle variants, links to multiple 63 variants, and explicitly warns that the phrase `کمربند ۶۳` does not identify a unique model because both main-pipe diameter and outlet size are required.

Current category SEO state:

- Yoast title: `خرید کمربند انشعاب پلی‌اتیلن | کمربند لوله آبیاری | کشاورز بیست`
- focus keyword: `خرید کمربند انشعاب پلی اتیلن`
- incoming link count in Yoast indexable evidence: 5

### Decision

`NO_WRITE / AMBIGUOUS_SIZE_FAMILY_QUERY`

Do not choose either exact SKU as the generic owner of `کمربند پلی اتیلن 63`. Both product titles are already specific to outlet size. Do not strengthen the historical tag; product-tag archives are already globally noindex.

No live change was made for QO-01.

## QO-02 — قیمت محصولات سبز گل / XGreen

### Stable live IDs

- Product `140718` — `کود مایع سیلیکات ۷۰ ایکس گرین آمریکا 1 لیتری (Silicate XGreen)` — publish
- Family category `846` — `ایکس گرین (XGreen)` — 76 products

Product 140718 is a current member of category 846.

The product's current taxonomy also contains a noindex product-tag value that explicitly includes `سبز گل` / `sabzgol` together with XGreen terms. This is useful corroborating site evidence, not sufficient authority by itself to rename the visible entity.

Fresh Search Console evidence shows the XGreen category already receives clicks for `قیمت محصولات سبز گل`, while the individual Silicate product can rank higher but has no clicks for that query. Search Console also records the query `شرکت سبز گل ایکس گرین` on the XGreen category.

Current category SEO state:

- Yoast title: `خرید محصولات ایکس گرین XGreen | کود و نهاده کشاورزی | کشاورز بیست`
- focus keyword: `خرید محصولات ایکس گرین`
- incoming link count: 2

### Decision

`OWNER_OK / ENTITY_RELATION_NOT_PRIMARY-SOURCE-VERIFIED / NO_WRITE`

Keep category 846 as the commercial family owner. Do not rename XGreen/Sabz Gol fields or visible brand wording until a primary manufacturer/importer source or equivalent first-party evidence confirms the exact relationship.

No live change was made for QO-02.

## QO-03 — شیر پروانه‌ای پلیمری

### Stable live IDs

- Product `135339` — 4-inch / 110-mm Vispar butterfly valve — publish
- Product `135341` — 5-inch / 125-mm Vispar butterfly valve — publish
- Additional published family products observed: `135337` (3-inch/90-mm), `135343` (6-inch/160-mm)
- Family category `763` — `شیر پروانه‌ای پلیمری` — 6 products

The inspected products are current members of category 763.

### Search ownership evidence

Recent GSC still shows size-specific products outranking the category for generic commercial queries. The category does appear for the correctly spaced `شیر پروانه‌ای پلیمری`, but at materially weaker average position than a size-specific product.

Category 763 itself is not thin:

- Yoast title: `خرید شیر پروانه‌ای پلیمری | شیر کنترل جریان آبیاری | کشاورز بیست`
- focus keyword: `خرید شیر پروانه‌ای پلیمری`
- visible family copy explains the product family and separate sizes
- incoming link count: 6

Therefore rewriting the category again would be repetitive and unjustified. The remaining issue is ownership/internal-link signal.

### Link evidence

Published page `144239` — `راهنمای سازگاری و سبد اتصالات آبیاری | کمربند، شیر و لی‌فلت` — contained visible explanatory text mentioning butterfly-vs-ball valve selection but did not link that visible mention to category 763.

A different occurrence of the phrase inside JavaScript/product data was deliberately not touched.

### Minimal live change applied

In page 144239 visible `post_content`, exactly one occurrence was changed from:

`شیر توپی و پروانه‌ای`

to:

`شیر توپی و <a href="https://keshavarz20.com/product-category/agricultural-equipment-supplies/polyethylene-fittings/compression-polyethylene-fittings/polyethylene-valves/polymeric-butterfly-valve/">شیر پروانه‌ای پلیمری</a>`

Server-side content edit reported `replaced: 1` and success. Readback found exactly one occurrence of `polymeric-butterfly-valve` at the intended visible explanatory location.

No product URL, title, price, stock, SKU, category membership, tag membership, JavaScript data, taxonomy term, or commerce setting was changed.

### Rollback

If rollback becomes necessary, replace the exact inserted HTML anchor above with the original literal text `شیر توپی و پروانه‌ای` in post 144239 `post_content`.

### Decision

`CANNIBALIZATION_CONFIRMED / CATEGORY_OWNER / MINIMAL_INTERNAL_LINK_FIX_APPLIED`

Do not immediately rewrite product titles: they are already size/model-specific. Do not force canonicals from products to the category. Re-evaluate Search Console after enough post-change data accumulates.

## Batch01 final state

- QO-01: COMPLETE — no write justified
- QO-02: COMPLETE — no write justified; entity verification remains a research note, not a blocker to owner selection
- QO-03: COMPLETE for current minimal action — category owner selected and one evidence-backed internal-link signal added
- WordPress commerce fields changed: none
- Taxonomy writes: none
- WPVibe full inventory: not used
- Existing queued Bridge run: preserved, not duplicated

## Next unfinished action

Start Query Ownership Batch02 from fresh Search Console commercial opportunities. Exclude all Batch01 clusters and every previously closed cluster. Prioritize queries with meaningful impressions, positions roughly 3–15, low CTR, and more than one materially competing URL. Perform read-only evidence collection first; no live write until owner, stable IDs, current state, acceptance test, and rollback are known.
