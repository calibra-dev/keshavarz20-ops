# Keshavarz20 final execution gate — live status

Local time: 2026-09-04 23:35 +03:30
Site: https://keshavarz20.com
Purpose: execute all remaining evidenced SEO/AEO/GEO/product work without repeating completed work; record what is genuinely executable now versus externally blocked.

## User execution directive
Use the latest live WordPress state, Search Console data and `calibra-dev/keshavarz20-ops` as source of truth. Do not rerun completed batches. Resolve all open P0/P1/P2/P3 work. Before every site write capture protected commerce fields and exact product identity. Preserve title/slug/URL/SKU/regular price/sale price/stock/status/publish status/featured media unless a verified repair requires change. Never invent review, rating, GTIN, dose, composition, pressure, efficacy, price, inventory, warranty or shipping promises. Every write must be minimal, reversible and followed by public/live regression QA: final HTTP 200, self-canonical, indexability, visible content, truthful Product/Offer schema, direct internal links and unchanged protected fields. Save evidence and only report DONE when live QA proves it.

## Authoritative remaining product state
Latest checkpoint: `k21-direct-results/2026-09-04-p632-p731-continuation-checkpoint.json` @ commit `4d63abed68898455db97ec617f549c27ffdc28dd`.

### P632-P681
- Requested: 50
- Core live written: 9 priorities = P632-P639 and P655
- Core remaining: 41 priorities = P640-P654 + P656-P681
- Yoast live confirmed: P655 only
- Media finalization confirmed: 0
- Shared-media guard required for attachment 140499 (P650/P656/P657) and 140408 (P678/P679)
- Never rerun core body for P632-P639 or P655

### P682-P731
- Selected, saved and preflight-ready
- Live write count: 0
- Preflight run 33914417379 failed before the first step; runner_id=0 / steps=[]
- Execute only after the 41 pending P640-P681 products are completed and live-verified

## Current execution-channel verification
### WPVibe
A fresh `site_info` call at execution time returned the provider fair-use error.
- Account: keshavarz20.com@gmail.com
- Plan: Free
- Rolling 24h limit currently reached
- Provider reports next usage should become available around 2026-09-05 04:46 UTC
- Therefore no WPVibe REST/WP-CLI write can truthfully be executed at this moment

### GitHub Actions
Windows fallback run 33886206437 has already reached attempt 2.
- workflow: K21 Resume Product Batch Preflight Windows
- latest attempt started 2026-09-04T20:04:42Z
- conclusion: failure
- job: preflight-windows
- steps: null
- no runner executed the preflight

Standard Linux and ARM runners have shown the same pre-step runner-assignment failure. Do not spam retries or infer WordPress failure from these runs.

## Fresh Search Console baseline lock
Property: `sc-domain:keshavarz20.com`
Fresh-data option enabled.

### Previous 14 complete days: 2026-08-07 .. 2026-08-20
- clicks: 497
- impressions: 7,964
- CTR: 6.24%
- average position: 6.3440

### Latest 14 complete days: 2026-08-21 .. 2026-09-03
- clicks: 392
- impressions: 7,715
- CTR: 5.08%
- average position: 9.7831

### Delta
- clicks: -105 (-21.13%)
- impressions: -249 (-3.13%)
- CTR: -1.16 percentage points (-18.59% relative)
- average position: +3.4391 positions worse

### Device baseline, latest 14 complete days
- Mobile: 357 clicks / 6,605 impressions / 5.40% CTR / position 8.0014
- Desktop: 35 clicks / 1,093 impressions / 3.20% CTR / position 20.6514
- Tablet: 0 clicks / 17 impressions / position 3.2941

### Product Snippets, latest 14 complete days
- 53 clicks
- 601 impressions
- CTR 8.82%
- average position 6.5042

Interpretation: broad uncontrolled edits remain prohibited. Product Snippets are an important protected channel; mobile is the dominant search surface.

## P0 query ownership and write targets
### 1. XGreen K60 — P642
90-day evidence includes:
- `قیمت کود k60`: 272 impressions / 3 clicks / position 3.09
- `زمان مصرف کود k60`: 357 / 2 / position 5.82
- `خواص کود k60`: 172 / 0 / position 6.73
- `کود k60`: 237 / 0 / position 6.79
- `کود k60 چیست`: 95 / 0 / position 7.11
- Room liquid potassium also competes for `کود مایع k60`; keep entities separate and do not canonicalize/redirect one product to the other.
- K60 is inside the active P640-P681 refresh; do not run a second independent CTR edit before the refresh and live QA are resolved.

### 2. Rain/mist pipe 2 inch Asayesh Azerbaijan 100m — P632 core already written
90-day query evidence:
- `قیمت لوله مه پاش دو اینچ`: product page 184 impressions / 0 clicks / position 3.39
- weak product-tag archive: 1 impression / position 18

Public page cache exposes a likely taxonomy mismatch (`نوار تیپ`) and historically irrelevant related-product recommendations. These are P0 closeout candidates, but the cached public source was crawled 6 days earlier; re-read current live taxonomy/related state through WordPress before changing it. Do not guess category IDs.

### 3. Abafarin 4-inch wafer/butterfly valve — P648
90-day evidence:
- `شیر ویفری ۴ اینچ`: 31 impressions / 0 clicks / position 3.29
- `شیر پروانه ای 4 اینچ`: 33 / 0 / position 3.15
- Use wafer/proaneh terminology consistently; preserve product identity and verify Offer/Product output after refresh.

### 4. Miracle Grower cluster — P658 organic product is the current strongest owner
90-day evidence shows ownership split:
- Organic page `کود معجزه گر`: 408 impressions / 2 clicks / position 4.78
- Organic page `خواص کود معجزه گر`: 186 / 1 / position 4.07
- Organic page `کود معجزه گر ارگانیک`: 92 / 6 / position 3.59
- Non-organic page also receives generic miracle-grower queries at lower volume.
Decision: do not create another fan-out page. Finish P658 with verified product/label facts, then use post-change Query/Page evidence to decide ownership. No unsupported crop/dose claims.

## Parameter/crawl evidence
Search Console still exposes low-value `orderby=` variants across shop/category/tag/brand URLs, including `date`, `random`, `price`, `price-desc`, `rating`, and `popularity`.
Notable examples:
- product-category polyethylene fittings page 2 `?orderby=price-desc`: 11 impressions / 0 clicks / position 3.82
- Ab-Luleh brand page 4 `?orderby=price`: 26 impressions / 1 click / position 15.19
- shop page 24 `?orderby=price-desc`: 9 impressions / 1 click / position 6.22
- industrial-tools category `?orderby=random`: 10 impressions / 1 click / position 2.3

Decision remains:
- do not blanket-noindex pagination
- target unwanted sort/filter states only after live robots/canonical/sitemap/internal-link inspection
- keep noindex pages crawlable enough for search engines to see the directive; do not block them first in robots.txt

## Current closeout order
1. P640-P654 + P656-P681: fresh live preflight, core write only for unresolved products.
2. Live re-read P632-P681; finalize missing Yoast only where current values require it.
3. Shared-media-safe image metadata finalization.
4. Full P632-P681 regression QA.
5. Fresh live preflight P682-P731; write only after exact title/category/route resolution.
6. Yoast/media/schema/HTTP/canonical QA for P682-P731.
7. P0 money-page closeout only where the product refresh did not already satisfy the issue.
8. Taxonomy integrity closeout and seller/entity consistency check.
9. Redirect/indexability/orderby/sitemap/robots closeout.
10. Internal-link graph closeout.
11. Mobile/Page Experience and structured-data/merchant regression QA.
12. Freeze edited URLs for 14 complete Search Console days and compare with this baseline.

## Definition of DONE
Do not report full completion until all of the following are evidenced live:
- 41 pending P640-P681 products resolved item-by-item
- Yoast/media finalization verified for P632-P681
- P682-P731 preflight passes and each product is resolved item-by-item
- P0 money pages have no duplicate treatment
- taxonomy, entity/seller, redirect, indexability, internal-link, schema and mobile gates pass
- exact unique product IDs completed/held/failed/retried are saved
- protected commerce fields show no unintended regression
- post-write baseline is saved

## Current honest state
Preparation, prioritization, GSC measurement, collision prevention and runbooks are complete. Production WordPress completion is externally blocked right now by the WPVibe rolling quota and GitHub runner-assignment failure. No site write is claimed from this execution gate.
