# Keshavarz20 P0 Completion Prompt — 2026-09-12

Mission: close only unresolved P0 SEO/GEO/AEO defects with evidence-first, read-before-write execution. Never repeat verified work.

## Evidence precedence
1. Live WooCommerce/WordPress readback
2. Public HTTP/HTML
3. Durable GitHub evidence
4. Runner logs
5. Latest handoff

## Completion rule
Evidence -> diagnosis -> minimum delta -> readback -> public validation -> protected-field comparison. Commit/queue/run-start/preflight alone are never completion.

## Protected fields
Do not change SKU, regular/sale price, stock status/quantity, manage_stock, status, categories, tags, images, or unrelated content unless the task explicitly proves that exact field is wrong.

## Batch05
Stable IDs: 141482, 141471, 141363, 141367.
- 141482: identity is 2.1/2 inch / 75 mm; old slug incorrectly encoded 5 inch / 125 mm. Migrate slug, retain old-slug redirect, verify new identity and commerce unchanged.
- 141471: identity is 5.5 inch / 150 mm; old slug incorrectly encoded 6 inch / 160 mm. Migrate slug, retain old-slug redirect, verify protected fields.
- 141363: live product is Hyper Hum XGreen 5 L; a separate 1 L product exists, so migrate the 5 L slug to a unique non-colliding slug and retain old-slug redirect. Do not merge variants or publish drafts.
- 141367: remove the erroneous terminal `0` from title, long/short content and Yoast title/meta/focus only where it is the confirmed identity typo. Do not touch slug or commerce.

Acceptance: all four identities internally consistent; WordPress old-slug history preserved where slug changed; 48 publish / 2 draft Batch05 status invariant; commerce invariant.

## Canonical host proof
Test http://keshavarz20.com, http://www.keshavarz20.com, https://www.keshavarz20.com, https://keshavarz20.com. Target only https://keshavarz20.com/. Need direct 301 for alternates, 200 final, no chain/loop, canonical/sitemap/internal links aligned. If external probe is unavailable, mark UNVERIFIED rather than claiming pass.

## Final100
Locked stable IDs from durable preflight `bridge-v3-results/final100-501-550-801-850/preflight-34679558406.json`. First reconcile read-only. The historical 39 planned changes were focus-keyphrase-only and category change count was zero. For every planned ID compare current focus keyphrase to desired exact normalized live title. Classify ALREADY_CORRECT / STILL_PENDING / UNEXPECTED_DRIFT. Write only STILL_PENDING. Preserve 50 drafts in 801–850 and every protected commerce/identity field. Complete only when all 100 are accounted for and no pending change remains.

## Reporting
Report VERIFIED_COMPLETE, PARTIAL, BLOCKED, HOLD, NEXT only. Never fabricate percentages or evidence.