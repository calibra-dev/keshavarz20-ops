# Keshavarz20 P0 Mobile SERP + Merchant Diagnostics

Date: 2026-09-04
Scope: non-WordPress-write analysis only

## Executive finding
The highest-value P0 opportunities are predominantly mobile SERP problems, not ranking problems. Several commercial queries already rank around positions 2-6 while CTR remains near zero. Production priority therefore shifts toward mobile title/snippet clarity, Offer visibility, merchant completeness, entity differentiation, and above-the-fold answer/price intent alignment.

## Execution prompt
Act as Senior Ecommerce SEO Engineer + Search Console Analyst + AEO/GEO Strategist + Merchant Search Architect for keshavarz20.com. Use live Search Console data first, then current official Google/Bing/OpenAI documentation and official manufacturer/product evidence. Treat competitors only as market-language/SERP-gap evidence. For every query define exactly one intended owner URL. Do not redirect/canonicalize distinct products merely because they share keywords. Do not invent price, availability, analysis, dosage, pressure, performance, GTIN, return window, warranty, or manufacturer claims. Every production change must be minimal, reversible, single-variable where practical, immediately QA'd, then frozen for a clean measurement window.

## P0-1 K60 XGreen
### Evidence
- price query: 272 impressions, 3 clicks, CTR 1.10%, avg position 3.09
- usage-time query: 357 impressions, 2 clicks, CTR 0.56%, avg position 5.82
- generic K60: 237 impressions, 0 clicks, avg position 6.79
- properties: 172 impressions, 0 clicks, avg position 6.73
- what-is: 95 impressions, 0 clicks, avg position 7.11
- liquid K60: XGreen product 48 impressions @ 4.23; Room potassium-liquid product 93 impressions @ 3.81

### Diagnosis
1. Strong rank but weak click capture.
2. Mixed informational/commercial intent on a product URL.
3. Limited product-snippet visibility for the query cluster.
4. Real internal query overlap with Room potassium-liquid product for 'liquid K60'; this is an entity-differentiation problem, not a redirect problem.

### Production gate
Before editing, verify from package label/official manufacturer evidence:
- physical form (liquid/powder/etc.);
- guaranteed analysis;
- package size;
- brand/manufacturer;
- use instructions and restrictions;
- current price/availability from WooCommerce.

### Planned production changes
- Preserve URL and canonical.
- Make mobile title lead with exact entity + brand + commercial modifier only if supported by live page.
- Above fold: compact identity block: what it is, form, verified analysis, pack size, price/availability.
- Add concise visible answers for 'what is', 'when to use', 'properties' only from label/official evidence.
- Ensure Product/Offer has accurate price, availability, brand, SKU/GTIN/MPN only when real, shipping and global return-policy reference.
- Distinguish Room potassium-liquid product explicitly by formulation/brand/form; no cross-canonical.

### Pass condition after clean window
- Primary commercial-query CTR improves materially without average-position collapse.
- Generic/informational queries remain owned by the intended page or supporting guide.
- No new cannibalization growth with Room.

## P0-2 2-inch rain/mist pipe
### Evidence
- 'price 2-inch mist pipe': 184 impressions, 0 clicks, avg position 3.39
- mobile: 183 impressions, 0 clicks, avg position 3.36
- '2-inch mist pipe': 14 impressions, 0 clicks, avg position 2.14
- brand-specific mist query: 18 impressions, 0 clicks, avg position 4.0
- weak tag pages exist but rank roughly 60-80 and are not the owner.
- Product Snippet appearances exist for parts of mist-pipe cluster but still show zero clicks.

### Diagnosis
This is the cleanest CTR quick win: Google already places the product in the top results, overwhelmingly on mobile, but the result does not win the click.

### Planned production changes
- Product remains purchase/price owner; rain-pipe guide remains comparison/information owner; tags must not be strengthened.
- Mobile title should naturally cover market synonyms: rain pipe / mist pipe / 2 inch / 63 mm only if technically identical for this product.
- Above fold: price/availability + exact roll length/diameter/brand only if verified.
- Add one short decision block explaining what buyer must verify before purchase (connector compatibility, actual dimensions, pressure/use limits only from source evidence).
- Audit main image readability in SERP/Google Images; no decorative text that obscures product.
- Merchant Offer completeness is P0 because Product Snippet impressions already exist with zero clicks.

### Pass condition
CTR uplift at stable rank; no migration of commercial query to tags or guide.

## P0-3 Miracle Grower XGreen
### Evidence
- generic product query: 408 impressions, 2 clicks, CTR 0.49%, avg position 4.78
- properties query: 186 impressions, 1 click, CTR 0.54%, avg position 4.07
- organic-name query: 92 impressions, 6 clicks, CTR 6.52%, avg position 3.59
- price organic query: 22 impressions, 3 clicks, avg position 1.41
- usage query: 21 impressions, 0 clicks, avg position 6.29
- pistachio-specific query: 47 impressions, 0 clicks, avg position 1.51

### Diagnosis
The entity is already strong, but broad informational variants underperform. There is also risk of unsafe overclaiming because market pages disagree on composition, dosage, and crop claims.

### Planned production changes
- Do not add crop, dosage, analysis, or performance claims without official/label evidence.
- Separate product identity from explanatory answers.
- Add concise 'what it is / verified composition / how label says to use / limitations' blocks.
- If crop-specific claims such as pistachio are not explicitly supported, do not optimize the product toward them merely because Search Console shows impressions.
- Ensure merchant data stays consistent with visible product data.

### Pass condition
Higher CTR for generic and properties queries without unsafe claim expansion or loss of price-query performance.

## P0-4 4-inch wafer/butterfly valve
### Evidence
- Persian-digit query: 15 impressions, 0 clicks, avg position 3.07
- Latin-digit query: 33 impressions, 0 clicks, avg position 3.15
- mobile Latin-digit: 15 impressions, 0 clicks, avg position 2.07
- desktop Latin-digit: 18 impressions, 0 clicks, avg position 4.06
- competing internal Vispar product appears weakly around position 16.5 for the same generic term.

### Diagnosis
Clear owner exists: Abafarin wafer valve page. Main issue is likely terminology/entity/offer presentation rather than ranking.

### Planned production changes
- Preserve distinct Vispar and Abafarin product URLs; no redirect/canonical between products.
- Use both accurate market terms 'wafer' and 'butterfly' naturally if both describe the product.
- Above fold: exact size, material/body/handle/connection standard only when verified.
- Price/availability and Merchant Offer must be prominent and consistent.
- Main image should make valve form factor obvious on mobile.

### Pass condition
Click acquisition begins on position 2-4 mobile queries without cannibalization growth.

## Global Merchant/AEO/GEO gates
- Google 2026 guidance: generative-AI visibility is still grounded in Search indexing/ranking; do not create fake GEO schema.
- Measure Generative AI report when connector exposes it; track page/device/date visibility.
- Product pages eligible for merchant listings must be directly purchasable and single-product focused.
- Organization return policy is preferred for the standard store policy; product Offer should only override when truly different.
- Structured data must match visible price, availability, shipping, return policy, brand and identifiers.
- OAI-SearchBot/Bingbot/Googlebot access must be verified from real robots/CDN configuration before making crawler claims.

## Crawl-efficiency queue
Do not blanket-noindex pagination. Keep pagination separate from sorting/filter parameters. Sorting URLs observed in Search Console include orderby=date/random/price/price-desc/rating/popularity. Treat them as crawl/indexation cleanup candidates, but only implement after canonical/robots behavior is verified on live frontend.

## Freeze rules
Until production access is available:
- no URL/slug/canonical changes;
- no redirect between distinct products;
- no new tag pages;
- no fabricated merchant/product fields;
- no crop/dose/technical claims from competitors;
- no repeated title/meta changes before a clean measurement window.

## Production order
1. K60 identity + merchant + cannibalization clarification
2. 2-inch mist/rain pipe mobile CTR + merchant
3. Miracle Grower evidence-aligned answer blocks
4. 4-inch wafer/butterfly valve terminology + offer clarity
5. parameter/sort cleanup only after frontend verification
6. 14-day clean post-change measurement

## QA
Target score >=96/100. Blockers: fabricated technical data, unsafe dosage, false price/availability, wrong canonical/redirect, unsupported return promise, visible internal token, or unverified product identity.