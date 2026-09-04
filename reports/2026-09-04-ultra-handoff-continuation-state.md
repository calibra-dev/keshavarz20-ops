# Keshavarz20 ultra handoff continuation state — 2026-09-04

## Purpose
This file records the live continuation state after fully reading `keshavarz20-ultra-complete-handoff-2026-09-04-1614.zip` and reconciling it against newer GitHub and Search Console evidence. It is a coordination/evidence file only. It does not authorize or trigger WordPress writes.

## Latest-state precedence
Use live evidence newer than the handoff when it conflicts with the ZIP. Do not repeat completed Batch 15 or Batch 20 work.

## Confirmed closed work
- Product Discovery Batch 15: CLOSED / SUCCESS.
- Product Discovery Batch 20: CLOSED / SUCCESS.
- 37-article health/fix phase: CLOSED / HEALTHY per handoff evidence.

## Bridge snapshot recovery result
The handoff requested recovery of:
- request: `bridge-v2-ops/2026-09-04-product-discovery-current-products.json`
- expected result: `bridge-v2-results/2026-09-04-product-discovery-current-products.json`

Live GitHub verification:
- request exists and is read-only: `{"mode":"list","resource":"product","changes":{}}`.
- commit: `ca98e5daf4941b53784a38ca80d8687db5b9e0ca`.
- Actions run: `33837948535`.
- result: `conclusion=failure` before any workflow step.
- job had `steps=[]`, `runner_id=0` on `ubuntu-latest`.
- therefore no Bridge result file was produced; this was not a WordPress response failure.

ARM fallback was also checked:
- commit: `c29b6c044ba068d50f4cb46c0f3791ac0cf6eeae`.
- run: `33852795630`.
- `ubuntu-24.04-arm` job also failed before any step with `runner_id=0`.

## Newer parallel product-refresh state
A newer parallel stream superseded the handoff's assumption that P632-P681 had no execution evidence.

Checkpoint commit `e878eda397a73841b094091c8c623ae1fb5f2619` records:
- requested: 50 products (P632-P681)
- resolved live unique products: 50
- core written live: P632, P633, P634, P635, P636, P637, P638, P639, P655
- core written count: 9
- remaining: 41 products
- resume batch: `k21-batches/2026-09-04-p640-p654-p656-p681-41products-k21.json`
- execution was blocked by external execution limits, not marked complete.

Do not independently rerun or overwrite this active 41-product stream from another tab.

Important overlap with the older Cohort-A proposal:
- K60 XGreen is P642 in the active P632-P681 batch.
- `زانو پلی اتیلن یکسر ماده آبلوله 1 اینچ 32` is P656 in the same active batch.
- multiple valve/fitting CTR opportunities are also inside P640-P681.

Therefore the old 5-treatment proposal is not experimentally clean anymore and is DEFERRED until active refresh work is closed/stabilized.

## WPVibe state
A live read-only `site_info` attempt was blocked by WPVibe's rolling 24-hour fair-use cap. The connector reported that usage should become available around 2026-09-05 04:46 UTC. Do not treat this as a WordPress/site failure.

## Search Console baseline lock
Property: `sc-domain:keshavarz20.com`
Data source: live Search Console connector, fresh-data option enabled.

### Previous 14 days — 2026-08-07 through 2026-08-20
- clicks: 497
- impressions: 7,964
- CTR: 6.24%
- average position: 6.3440

### Latest 14 days — 2026-08-21 through 2026-09-03
- clicks: 388
- impressions: 7,677
- CTR: 5.05%
- average position: 9.8007

### Delta
- clicks: -109 (-21.93%)
- impressions: -287 (-3.60%)
- CTR: -1.19 percentage points (-19.07% relative)
- average position: +3.4567 positions worse

Interpretation: current data strengthens the case against broad uncontrolled edits. Ranking and CTR deterioration are material while multiple product-refresh streams are still in flight.

## K60 live evidence
Recent 14-day Search Console page/query evidence confirms the canonical K60 product as a strong opportunity, including:
- `زمان مصرف کود k60`: 102 impressions, 2 clicks, position 7.11
- `قیمت کود k60`: 41 impressions, 1 click, position 2.90
- `k60 کود`: 25 impressions, 0 clicks, position 4.92
- `خواص کود k60`: 53 impressions, 0 clicks, position 7.00
- `کود k60`: 56 impressions, 0 clicks, position 7.04
- `کود k60 پودری`: 40 impressions, 0 clicks, position 5.23
- Persian-digit variants also rank, including `کود کا ۶۰` at average position about 1.85 with zero clicks in this window.

However K60 is P642 in the active refresh stream. Do not apply a separate CTR treatment until refresh state and post-change baseline are clean.

## Legacy-spam audit status
Read-only searches found no direct current match in the public search index or repository for:
- `baran.keshavarz20.com`
- `فروشگاه ایران کشت`
- `فروشگاه باران`

Do NOT run a global replace/removal based only on the old anomalous Search Console query string. Page-level evidence and backup are required first.

## Controlled experiment decision
Status: BASELINE LOCKED / TREATMENT WRITE DEFERRED.

Reason:
1. the handoff's proposed treatment pages now overlap an active product-refresh batch;
2. WPVibe direct reads/writes are temporarily capped;
3. standard and ARM GitHub-hosted runners are not receiving jobs;
4. changing treatment pages now would mix refresh effects with CTR/content-treatment effects and invalidate the 5+5 comparison.

## Next safe execution gate
Before any Cohort-A WordPress write:
1. re-sync latest repo head and active P632-P681 completion evidence;
2. obtain fresh live WordPress snapshot for candidate pages;
3. verify publish/200/self-canonical/index-follow and exact product identity;
4. snapshot protected fields (price, sale price, stock, SKU, slug, taxonomy, schema, featured image, publication state);
5. reject pages changed in the measurement window unless both treatment/control cohorts share the same refresh state;
6. select 5 treatment + 5 matched controls from comparable product families/positions/impressions;
7. apply only permitted title/meta/opening-answer/decision-support/internal-link changes;
8. run public QA and diff;
9. measure on days 7, 14, and 28.

## Batch 15/20 measurement note
Their discovery changes are closed and should now move into measurement, not another write cycle. Exact Batch 20 target URLs must be recovered from live/report evidence and must never be guessed from priority ranges. Lock pre-effect Search Console data once the exact target list is available.

## Safety
No production WordPress write was performed as part of this continuation record. No protected field was changed. No failed Action run is being claimed as a successful site operation.
