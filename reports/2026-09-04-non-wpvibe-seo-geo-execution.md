# Keshavarz20 non-WPVibe SEO/GEO execution — 2026-09-04

## Scope
This runbook covers work that can be executed without WordPress/WPVibe writes: Google Search Console analysis, GEO/AI trend research, crawl/parameter analysis, priority scoring, monitoring, and implementation specs for later WordPress execution.

## 2026 platform signals to follow
- Google: SEO best practices remain the foundation for AI Overviews and AI Mode. No special GEO/AEO markup is required; useful unique content, crawlability, internal links, structured data aligned with visible content, and strong shopping/local/image/video signals are emphasized.
- Google Search Console: dedicated Generative AI visibility reports launched 2026-06-03 and were rolled out globally by 2026-08-31. AI Mode/AI Overview visibility is also reflected in overall performance totals.
- Bing: AI Performance in Bing Webmaster Tools reports total citations, cited pages, grounding queries, and visibility trends across Copilot/Bing AI surfaces.
- Bing/IndexNow: freshness matters for shopping and AI discovery; price, availability, newly published and updated pages should be surfaced quickly.
- Google spam policy: avoid scaled low-value AI content and separate pages for every fan-out query variation.

## Current Search Console evidence
### Merchant/Search appearance
- PRODUCT_SNIPPETS: 246 clicks / 3026 impressions / CTR 8.13% / avg position 6.57.
- Conclusion: Product/Merchant visibility is a major organic channel and should be protected before broad content expansion.

### Highest-priority CTR/relevance opportunities
These are based on existing rankings, not hypothetical search volume.

P0 — K60 XGreen product
- `قیمت کود k60`: 272 impressions / 3 clicks / position 3.09.
- `زمان مصرف کود k60`: 357 impressions / 2 clicks / position 5.82.
- `خواص کود k60`: 172 impressions / 0 clicks / position 6.73.
- `کود k60`: 237 impressions / 0 clicks / position 6.79.
- `کود k60 چیست`: 95 impressions / 0 clicks / position 7.11.
- `k60 کود`: 120 impressions / 1 click / position 4.47.
Decision: this is the strongest existing money-page opportunity. Do not create a separate page for every variant. Improve one canonical product/guide ownership model after post-change window and evidence review.

P0 — 2-inch rain/mist pipe product
- `قیمت لوله مه پاش دو اینچ`: 184 impressions / 0 clicks / position 3.39.
- Additional related queries also rank on page one.
Decision: high commercial intent + page-one visibility + zero CTR. Requires snippet/offer/product-data review before content expansion.

P0 — 4-inch wafer/butterfly valve product
- `شیر ویفری ۴ اینچ`: 31 impressions / 0 clicks / position 3.29.
- `شیر پروانه ای 4 اینچ`: 33 impressions / 0 clicks / position 3.15.
- `شیر پروانه ای ۴ اینچ`: 15 impressions / 0 clicks / position 3.07.
Decision: likely snippet/title/offer mismatch or SERP competition issue; preserve URL and inspect visible price/availability/title before any rewrite.

P0 — Miracle Grower XGreen product
- `کود معجزه گر`: 408 impressions / 2 clicks / position 4.78 in one data row plus additional zero-click variants.
- `خواص کود معجزه گر`: 186 impressions / 1 click / position about 4.07.
- `کود معجزه گر ایکس گرین`: 63 impressions / 1 click / position 4.81.
Decision: strong rank but weak CTR/query satisfaction. One product should own branded/commercial intent; informational sub-intents may need a supporting guide only if content cannot be cleanly answered on the product page.

P1 — 5-inch polyethylene/butterfly valve product
- `شیر 5 اینچ پلی اتیلن`: 95 impressions / 3 clicks / position 3.78.
- Multiple butterfly/polyethylene-valve variants have page-one visibility with weak CTR.

P1 — 4-inch polyethylene valve product
- `قیمت شیر فلکه ۴ اینچ پلی اتیلن`: 75 impressions / 1 click / position 7.88.
- `شیر پلی اتیلن ۴ اینچ`: 37 impressions / 0 clicks / position 5.76.

P1 — 200L fertilizer injection tank
- `قیمت تانک کود 200 لیتری`: 143 impressions / 13 clicks / position 3.56.
- This page already performs comparatively well; protect it and use as a benchmark for title/merchant/snippet quality.

P1 — rain pipe price guide
- `قیمت لوله بارانی ۶۳`: 84 impressions / 1 click / position 7.17.
- `قیمت لوله بارانی طرح ترک`: 35 impressions / 0 clicks / position 5.69.
Decision: informational-commercial guide has page-one visibility; improve intent coverage only after checking overlap with product/category URLs.

P1 — iron fertilizer mixing guide
- `ترکیب کود آهن و پتاس`: 272 impressions / 7 clicks / position 7.31 on the primary URL, with repeated fragment URLs (`#best-order`, `#compatibility-table`, etc.) also appearing in Search Console.
Decision: do not create duplicate pages. Keep one canonical guide and treat anchors as internal navigation, not separate content assets.

## Crawl / parameter leakage
Search Console shows parameterized URLs indexed/visible for:
- `orderby=date`
- `orderby=random`
- `orderby=price`
- `orderby=price-desc`
- `orderby=rating`
- `orderby=popularity`
- combinations such as paginated category/brand/shop URLs plus orderby.
Examples with meaningful visibility include:
- `/product_brand/.../page/4/?orderby=price` — 26 impressions / 1 click.
- `/product-category/.../page/2/?orderby=price-desc` — 11 impressions / 0 clicks / position 3.82.
- `/shop/page/24/?orderby=price-desc` — 9 impressions / 1 click.
- `/product-category/industrial-tools-and-equipment/?orderby=random` — 10 impressions / 1 click / position 2.3.

Engineering conclusion:
1. This is not yet a catastrophic crawl-waste problem, but Google is surfacing sorting variants.
2. Do not mass-noindex blindly.
3. Later implementation gate should verify canonical on each sorting variant, internal links generated by sorting UI, sitemap exclusion, and whether search-result URLs remain stable.
4. Preferred target state: sorted views remain user-functional but do not become independent SEO landing pages unless intentionally designed.

## GEO measurement
### Google
- Use the dedicated Search Generative AI report in Search Console when its data is available in the UI/API connector.
- Track AI impressions separately from normal blue-link CTR where possible.
- Do not interpret AI visibility as a reason to create fan-out pages.

### Bing
No installed connector/plugin was available for Bing Webmaster Tools in this environment.
When access becomes available, capture:
- Total citations
- Average cited pages
- Grounding queries
- Top cited URLs
- Citation trend
- IndexNow freshness coverage

## Merchant protection rules
- Product Snippets are already a strong channel; protect Product/Offer schema integrity.
- Return policy, shipping, price, availability and visible product content must agree.
- Avoid invented GTIN/MPN, ratings, return windows, shipping promises or prices.
- Merchant return policy should reflect the actual public policy, not a generic ecommerce assumption.

## Next WordPress implementation queue (when WPVibe writes are available)
Order of execution:
1. K60 XGreen product — inspect title/meta, visible above-fold summary, price/availability, product schema, intent split.
2. 2-inch rain/mist pipe — inspect snippet and merchant data before content changes.
3. 4-inch wafer/butterfly valve — inspect title nomenclature alignment (`ویفری`, `پروانه‌ای`, `4 اینچ`).
4. Miracle Grower XGreen — reconcile commercial vs informational queries without splitting into thin pages.
5. 4-inch/5-inch polyethylene valve cluster — query ownership and canonical SKU mapping.
6. Parameter/canonical audit on orderby + pagination combinations.
7. Validate Generative AI Search Console report and add KPI baseline.

## Monitoring gate
The existing `SEO Post-Change Gate` automation was updated to include:
- K60 XGreen
- Miracle Grower XGreen
- 2-inch rain/mist pipe
- 4-inch wafer/butterfly valve
- 4-inch and 5-inch polyethylene valves
- 200L fertilizer injection tank
- rain-pipe price guide
- iron-fertilizer mixing guide
- Product Snippets
- parameter/pagination leakage
- Generative AI report data when available

## Freeze rules
Until a clean 14-day post-change window is available:
- no broad category-title rewrites;
- no slug changes;
- no new duplicate intent pages;
- no blanket parameter noindex rules;
- no redirect changes on already consolidated winners;
- no synthetic FAQ pages for query variants.

## Success gates
- P0 money pages: measurable CTR lift without losing average position.
- Product Snippets: no regression in impressions/clicks and no schema-policy mismatch.
- Parameter URLs: reduced unintended visibility without harming canonical category/product pages.
- GEO: dedicated Google AI visibility baseline plus Bing citation baseline when access becomes available.
- Architecture: one dominant page per intent, no new cannibalization.
