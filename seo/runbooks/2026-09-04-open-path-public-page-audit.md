# Keshavarz20 open-path public-page audit — 2026-09-04

## Context
WPVibe writes remain blocked by the rolling daily fair-use limit until approximately 2026-09-05 04:46 UTC. Search Console, public web inspection and GitHub remain available.

## P0 public-page findings

### Rain/mist pipe 2 inch — confirmed public-page issues
URL: https://keshavarz20.com/product/%D9%84%D9%88%D9%84%D9%87-%D8%A8%D8%A7%D8%B1%D8%A7%D9%86%DB%8C-%D9%85%D9%87-%D9%BE%D8%A7%D8%B4-%D8%A2%D8%B3%D8%A7%DB%8C%D8%B4-%D8%A2%D8%B0%D8%B1%D8%A8%D8%A7%DB%8C%D8%AC%D8%A7%D9%86-%DB%B1%DB%B0%DB%B0/

Search Console baseline:
- `قیمت لوله مه پاش دو اینچ`: 184 impressions, 0 clicks, avg position ~3.39
- mobile: 183 impressions, 0 clicks, avg position ~3.36
- `لوله مه پاش ۲ اینچ`: 14 impressions, 0 clicks, avg position ~2.14

Public page confirms:
- H1 is relevant and includes product + 2 inch + brand + 100m.
- Visible price/in-stock/add-to-cart are present above the fold.
- Product has brand taxonomy `آسایش آذربایجان`.
- Product is assigned to `تجهیزات و لوازم کشاورزی`, `لوله نخدار`, `لوله و نوار آبیاری`, and `نوار تیپ`.
- The `نوار تیپ` assignment is a likely taxonomy mismatch because this product is explicitly presented as a rain/mist pipe, not drip tape.
- The page itself says it is not the same as ordinary threaded hose, yet it is assigned to the threaded-hose category. This taxonomy membership must be verified before removal; likely the product should live under the rain/sprinkler/irrigation-pipe hierarchy instead.
- Suggested-product block is largely irrelevant/random (fertilizers, unrelated pump/control products, random fittings), weakening conversion and internal-link relevance.
- Existing content covers use case and general buying checks but does not directly answer the high-value exact intent `قیمت لوله مه پاش دو اینچ` in a concise decision block.
- Multiple thin tag archives exist for exact/near-exact variants such as `لوله مه پاش ۲ اینچ`, `لوله مه پاش`, `قیمت لوله بارانی`, etc. Search Console shows these tag pages are weak and the product is the clear winner. Do not strengthen tag archives.

### K60 XGreen
Search Console confirms the XGreen K60 product is the dominant owner for generic/price/what-is/time/properties queries, but Room potassium-liquid also ranks strongly for `کود مایع k60`.
Decision: no redirect/canonical between products. Differentiate entity/formulation. Official XGreen catalog confirms K60 is a solid high-potassium XGreen product and provides the authoritative product identity; technical claims and rates must be sourced from official catalog/label, not competitors.

### Miracle Grower XGreen
Product is clear query owner. CTR issue is especially mobile. Do not add crop-specific performance/dose claims from marketplace pages without label/official support.

### Abafarin wafer/butterfly valve 4 inch
Abafarin page is clear winner for 4-inch query variants. Public manufacturer/price-list material supports identity as a 4-inch polymer wafer valve with metal handle/shaft/core and reinforced polymer body; use only current official/owned evidence for final production claims. Vispar product remains a separate entity and must not be canonicalized or redirected.

## Production queue when WPVibe reopens
1. Rain/mist pipe 2 inch — taxonomy integrity check first. Remove only proven-wrong `نوار تیپ` and possibly `لوله نخدار` memberships after confirming the intended parent category IDs. Preserve URL/title/price/stock.
2. Replace random related products with verified compatible installation items + rain/sprinkler category/guide links.
3. Add a mobile-first visible answer block: what it is, 2-inch/size-50, 100m roll, brand, price/availability dynamic from WooCommerce, and factors to verify before purchase. Do not invent pressure/flow/spacing.
4. K60 — identity/label audit, entity differentiation vs Room, Product/Merchant completeness, title/meta only if current snippet fails the post-change gate.
5. Miracle Grower — label-backed properties/usage answer block; avoid unsupported crop-specific claims.
6. Abafarin 4-inch valve — terminology/offer clarification and verified technical summary.

## QA gates
- No URL/slug/canonical change unless a separate canonical gate proves need.
- No fabricated price, availability, dose, pressure, flow, warranty, or material.
- Product taxonomy changes are single-variable and immediately re-read after write.
- Related-product changes must improve topical relevance and not create redirect links.
- After production, freeze title/meta for 14 complete Search Console days unless a blocker is discovered.
- Re-measure mobile CTR, Product Snippets, query ownership, add-to-cart/revenue if available.
