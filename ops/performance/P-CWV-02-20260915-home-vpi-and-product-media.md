# P-CWV-02 — Home sub-5s fix and product-media blocker

Date: 2026-09-15
Site: https://keshavarz20.com
Status: FIX APPLIED — PRODUCT MEDIA OPTIMIZATION IN PROGRESS

## Scope

Continue from P0.2/P-CWV-01 without repeating completed cache/theme audits. This report records the live A/B result for Home VPI and the newly isolated product-media LCP blocker.

## Global cache state retained

- DIGITS optimizer remains enabled.
- Public cache-safe Home/Page/Category/Shop cache correctly after warmup.
- Cart/Checkout/My Account remain private/no-cache where appropriate.
- LiteSpeed ESI was previously A/B tested for Product Recently Viewed and rolled back because Product still set `woocommerce_recently_viewed` and remained uncached.

## Home slider trace

Home hero attachment: `142897` (`polyetilenetesal.keshavarz20.jpg`)

Parent slider CPT: `142754`, position `1`.

Published slider CPT order:

1. `142754` position 1 — current hero `142897`
2. `107` position 2 — current image `141158` (`keshavarz20-4.jpg`)
3. `112` position 3 — current image `141157` (`keshavarz20-3.jpg`)
4. `111` position 4 — current image `142177` (`فلایژن1.jpg`)

The theme preloader setting exists, but an active header CSS rule already enforces `#pre-loader{display:none!important}`, so the DOM preloader is not the active Home LCP blocker.

## Home VPI A/B

Before A/B:

- Hero was already excluded from LiteSpeed lazy load.
- Home Owl pre-init CSS already allowed the first slide to paint before `.owl-loaded`.
- LiteSpeed VPI was ON and injected a full-image `<link rel="preload" ... href="...polyetilenetesal.keshavarz20.jpg">` while the image itself used responsive `srcset`.

Change:

- `litespeed.conf.media-vpi: 1 -> 0`
- Hero lazy-load exclusion retained.
- Owl pre-init CSS retained.
- Cache auto-purged by the settings write.

Fresh mobile lab results after VPI OFF:

| Run | Performance | LCP | CLS | TBT | FCP | Payload |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 60 | 4.4s | 0.249 | 150ms | 1.7s | 3.027MB |
| 2 | 67 | 4.4s | 0.297 | 90ms | 2.0s | 3.027MB |
| 3 | 77 | 4.4s | 0.030 | 230ms | 2.0s | 3.027MB |

Decision: **KEEP VPI OFF** for the current Home configuration. Three independent refreshed runs produced the same 4.4s LCP, moving Home below the 5s project threshold.

## Representative public templates after Home fix

| Template | URL / sample | Mobile LCP |
|---|---|---:|
| Home | `/` | 4.4s x3 |
| Shop | `/shop/` | 3.8s |
| Normal page | `/irrigation-pipe-size-selector/` | 3.3s |
| Product K60 | product sample | 4.0s |
| XGreen category | term 846 | 3.4s |

These representative samples pass, but this is **not** a full-catalog PASS.

## New product-media blocker

### Product 144249

Name: `لوله مه پاش بارانی موج 2 اینچ 100 متری`
URL: `/product/moj-rain-misting-hose-2-inch-100m/`

Fresh mobile audit:

- Performance: 65
- **LCP: 7.7s (FAIL)**
- CLS: 0.005
- TBT: 60ms
- FCP: 2.0s
- Payload: 3.694MB

Primary image attachment `144276`:

- Full: 1254x1254 PNG, **1,889,319 bytes**
- 1024x1024 PNG: 1,358,676 bytes
- 768x768 PNG: 812,099 bytes
- WooCommerce single 600x600 PNG: **515,528 bytes**

Live gallery HTML already has the correct LCP mechanics:

- `loading="eager"`
- `fetchpriority="high"`
- explicit 600x600 dimensions
- responsive `srcset`
- product-gallery opacity is globally overridden by the retained P-CWV-01 CSS

Conclusion: do not add another preload/fetchpriority fix. The dominant issue is media byte weight/format.

### Product 144248

Name: `لوله نخدار آبیاری موج 4.5 اینچ`
URL: `/product/loole-nakhdar-moj-4-5-inch/`

Primary image attachment `144275`:

- Full: 1254x1254 PNG, **1,879,817 bytes**
- 1024x1024 PNG: 1,364,007 bytes
- 768x768 PNG: 807,407 bytes
- WooCommerce single 600x600 PNG: **509,439 bytes**

Fresh mobile audit:

- Performance: 55
- **LCP: 8.0s (FAIL)**
- CLS: 0.074
- TBT: 370ms
- FCP: 2.0s
- Payload: 3.660MB

This confirms a cohort-level media pipeline problem, not a single-product anomaly.

## LiteSpeed Image Optimization state

Live settings before remediation:

- `litespeed.conf.img_optm-auto` = OFF
- `litespeed.conf.img_optm-ori` = ON
- `litespeed.conf.img_optm-rm_bkup` = OFF
- `litespeed.conf.img_optm-webp` = 1 (WebP)
- quality = 82
- skipped sizes = none

The Image Optimization summary showed a prior/partial queue, but attachment `144276` had **no row** in `wp_litespeed_img_optming`, proving it had not been queued for optimization.

Applied safe preventive fix:

- `litespeed.conf.img_optm-auto: OFF -> ON`
- Readback confirmed `1`.
- Cache auto-purged by the option write.

Official LiteSpeed cron hooks are present with 15-minute recurrence:

- `litespeed_task_imgoptm_req`
- `litespeed_task_imgoptm_pull`

After enabling Auto Request, the current product cohort was not immediately queued because the request cron had not reached its next scheduled run yet.

A manual run of `litespeed_task_imgoptm_req` was requested through WPVibe, but it is paused behind WPVibe's explicit browser approval guard. It has **not executed** at the time of this report.

## Safety / non-actions

- No global force-cache rule added.
- No Cart/Checkout/Account cache enabled.
- No arbitrary PHP tracer/snippet created.
- No plugin/theme disabled.
- No product images regenerated or visually altered.
- No raw SQL mutation used.
- No LiteSpeed callback endpoint was forged or called manually.
- Existing product appearance remains untouched.

## Current next action

1. Run the official `litespeed_task_imgoptm_req`/LiteSpeed Image Optimization request through the approved plugin path.
2. Let the official pull flow retrieve optimized variants.
3. Verify WebP exists/serves for attachments 144276 and 144275.
4. Re-run the two failed product audits.
5. Expand sampling to additional recent products and legacy products.
6. Only after the product cohort passes, perform controlled populated-cart Checkout validation; do not force-cache Checkout.

## Acceptance target

- Home mobile LCP <5s: **PASS (4.4s x3)**
- Shop/Page/Category representative samples <5s: **PASS**
- Legacy/known Product K60 <5s: **PASS (4.0s)**
- Recent PNG-heavy Product cohort <5s: **FAIL / remediation in progress**
- Commerce safety: retained
- Populated Checkout full validation: pending

Final status: **FIX APPLIED — PRODUCT MEDIA OPTIMIZATION IN PROGRESS**
