# Keshavarz20 Query-to-Page Ownership — Master Execution Prompt

Date: 2026-09-12
Site: https://keshavarz20.com
Repository: calibra-dev/keshavarz20-ops
Mode: evidence-first, minimal-write, no-repeat

## Mission

Continue the live SEO/GEO/AEO operating plan from the current verified state. Build an evidence-backed Query-to-Page Ownership map, detect real cannibalization, and apply only minimal corrections that improve page-role clarity without damaging healthy URLs, commerce data, taxonomy membership, drafts, or existing rankings.

The objective is not to make every query rank on one arbitrary page. The objective is to make the intended page type unambiguous when search intent and site architecture justify it:

- generic commercial / family intent -> category or dedicated commercial landing page;
- exact model / size / brand / SKU intent -> product;
- informational / comparison / how-to intent -> article or guide;
- calculation intent -> calculator/tool;
- missing real product or missing source data -> GAP, never fabricate a product/specification.

## Authoritative execution order

Use tools in this order unless the earlier layer cannot answer the question:

1. Google Search Console live query/page evidence via the connected Search Console connector.
2. Existing GitHub evidence, snapshots, workflows and result JSON files.
3. Self-hosted Windows Runner + the existing WordPress Bridge endpoint `/wp-json/keshavarz20-ops/v2/execute` for read-only live WordPress snapshots.
4. Public HTTP/readback validation when available.
5. WPVibe only as a last-resort live WordPress path when Bridge/Runner cannot provide the required read or safe write.

WPVibe must not be consumed for information already available through GitHub, Search Console, Bridge, or public readback.

## Evidence hierarchy

Live readback > current public response > current WordPress state > newest GitHub evidence > older snapshot > handoff > memory.

Queued/requested/committed does not equal completed. A write is complete only after readback and, when applicable, public validation.

## Do not repeat

The following work is already verified or sufficiently diagnosed and must not be restarted without new evidence:

- IndexNow existing scope: 1,816 discovered / 1,816 accepted HTTP 200.
- Internal-link QA: 37 articles, 193 unique links, 0 broken, 0 redirects, 0 bad links.
- Product-tag global indexing policy: current product-tag archives inherit Yoast `noindex, follow`.
- Product-tag inventory: 1,207 terms; 315 zero-use; 639 one-product; 187 with 2-4 products; 66 with 5+ products.
- 21 normalized duplicate tag groups already identified.
- `لوله نخدار`: commercial/general owner direction already established as category; same-name tag noindex.
- `نوار تیپ`: general commercial intent belongs to category; calculator intent remains on calculator.
- `شیر توپی پلیمری`: category and 1-inch product already inspected; do not repeat the failed primary-category experiment.
- `لوله پلی‌اتیلن ۹۰ میلی‌متر ۱۶ اتمسفر`: no matching product exists in any checked status; this is a real catalogue/landing gap. Do not optimize the 8-atm product as if it were 16-atm.

## Known outstanding non-query blocker

Canonical host normalization is still externally blocked at server/host layer: `http://www.keshavarz20.com/...` has a two-hop redirect. Do not fake this in WordPress. Keep it open as an external P0 blocker, but do not block independent read-only query ownership work.

## Current WPVibe rollback note

One controlled Yoast primary-category test was made on product ID 135323 and showed no observable Breadcrumb/Schema benefit. The rollback approval is separate and pending. Do not propagate the experiment to other products.

## Query Ownership decision procedure

For each query cluster:

1. Pull current Search Console evidence for query + ranking pages, using at least the last 90 days and a recent window when freshness matters.
2. List every materially competing URL and its page type.
3. Resolve stable WordPress IDs from existing GitHub snapshots first; use Bridge read-only inventory only when IDs/current term membership are missing.
4. Inspect the intended owner and competitors for title, slug, status, categories/tags, Yoast title/meta, and current taxonomy membership.
5. Determine intent before proposing a change.
6. Mark one of:
   - OWNER_OK
   - CANNIBALIZATION_CONFIRMED
   - WEAK_ARCHITECTURE_SIGNAL
   - ENTITY_MISMATCH_REVIEW
   - MISSING_PRODUCT_GAP
   - HISTORICAL_NOINDEX_TAG
   - INSUFFICIENT_EVIDENCE
7. Draft the smallest action that can solve the conflict.
8. Never write until the action has an explicit acceptance test and rollback path.
9. After any live write, perform WordPress readback and public validation.
10. Save evidence to GitHub before moving to the next cluster.

## Allowed minimal actions after evidence

Possible actions, chosen only when justified:

- improve category title/meta/H1 to own a generic commercial family query;
- make a product title/meta more specific to its real size/model/brand when it is overly generic;
- add/update contextual internal links so supporting pages point to the intended owner;
- remove misleading internal anchor emphasis from a non-owner page;
- consolidate only true duplicates after membership snapshot + redirect plan;
- preserve a useful informational page when its intent is distinct from the commercial owner.

Not allowed without a separate evidence-backed migration plan:

- changing healthy slugs/URLs;
- deleting or merging taxonomy terms live;
- publishing drafts;
- changing price, stock, SKU, checkout, shipping, tax, orders or customer data;
- inventing a missing product, pressure class, brand, compatibility or technical specification;
- forcing canonicals across pages with materially different intent;
- mass noindex operations (product tags are already noindex globally).

## Runner / Bridge policy

The query-ownership Bridge workflow must be read-only and `workflow_dispatch` only. It must not auto-run on commits while the self-hosted Runner is unhealthy or old jobs are still queued.

Use the already verified Bridge contract:

- endpoint: `/wp-json/keshavarz20-ops/v2/execute`
- `mode=list`, `resource=product`, `confirm=false`
- `mode=inspect`, `resource=product|product_category|product_tag`, `confirm=false`
- Basic Auth from the same GitHub secrets used by existing read-only workflows.

The workflow may commit a result JSON back to GitHub; it must never write to WordPress.

## Runner gate

Before dispatching Batch01:

- check queued/in-progress runs;
- confirm the self-hosted runner is actually consuming jobs;
- do not enqueue a new run merely to prove it is still offline;
- never cancel the two old queued jobs without explicit instruction.

## Batch01 — active new scope

### QO-01 — `قیمت کمربند پلی اتیلن 63`

Search Console evidence already observed:

- product `.../کمربند-انشعاب-پلی-اتیلن-63-x-63-2/`: 46 impressions, 1 click, avg position ~9.33;
- product `.../کمربند-انشعاب-پلی-اتیلن-20-x-63-آبلوله/`: 24 impressions, 0 clicks, avg position 10.0;
- legacy product-tag `.../product-tag/قیمت-کمربند-پلی-اتیلن-63/`: 9 impressions, 0 clicks, avg position 10.0.

Status: CANNIBALIZATION_CANDIDATE. The query does not specify outlet size, so do not prematurely choose one exact SKU. Resolve family/category membership through Bridge before deciding the owner.

### QO-02 — `قیمت محصولات سبز گل`

Current Search Console evidence:

- category URL under the XGreen path: 41 impressions, 4 clicks, avg position ~7.07;
- product `سیلیکات ۷۰ ایکس گرین`: 15 impressions, 0 clicks, avg position ~3.73.

Status: ENTITY_MISMATCH_REVIEW. The query says `سبز گل` while the surfaced pages identify XGreen. Do not rewrite anything until Bridge evidence confirms taxonomy/brand/entity relationships.

### QO-03 — `شیر پروانه ای پلیمری` / `قیمت شیر پروانه ای پلیمری`

Current Search Console evidence:

- family category `/polymeric-butterfly-valve/`: only 1 impression for the generic query, avg position 50;
- one size-specific product: 35 impressions for `شیر پروانه ای پلیمری`, avg position ~9.03; 46 impressions for the price query, avg position ~8.37;
- another size-specific product has smaller visibility.

Status: CANNIBALIZATION_CANDIDATE / WEAK_CATEGORY_SIGNAL. Expected owner type for the generic family query is the category unless Bridge/live evidence disproves this.

## Excluded from Batch01

Do not spend Runner/Bridge calls re-auditing:

- شیر توپی پلیمری;
- لوله نخدار;
- نوار تیپ;
- آبیاری قطره‌ای same-name tag;
- لوله پلی‌اتیلن 90mm / 16atm gap;
- global product-tag noindex.

## Batch01 Bridge read goals

For only the active candidates:

- resolve stable product IDs from candidate URLs/titles;
- inspect matched products;
- collect full current category IDs and tag IDs;
- inspect all category terms used by matched products;
- inspect relevant product tags only for historical/context evidence;
- capture current Yoast title/meta and statuses;
- make no WordPress changes.

## Acceptance criteria for Batch01 read stage

Batch01 READ stage is complete only when:

- each candidate product URL is resolved to a stable ID or explicitly NOT_FOUND;
- current category membership is captured from live WordPress;
- likely family category is identified by stable term ID;
- GSC evidence and WordPress evidence can be joined without guessing;
- each cluster receives a decision and confidence level;
- no live WordPress write occurred.

## Write gate after Batch01

A live correction is allowed only if all are true:

1. intended owner is known;
2. competing pages are known;
3. current content/meta/term state is read back;
4. the change is minimal and reversible;
5. no commerce field is touched;
6. acceptance test is defined;
7. rollback value is captured.

## Output format after each cluster

- Status: COMPLETE / PARTIAL / BLOCKED
- Query cluster
- Current competing URLs
- Intended owner + stable ID
- Evidence
- Minimal action
- What was deliberately not changed
- Readback/public verification
- Next unfinished action only

## Immediate next action

Do not use WPVibe. Prepare Batch01 request + read-only Bridge workflow in GitHub. Do not dispatch it until the self-hosted Runner is observed consuming jobs. Continue Search Console analysis in parallel without repeating already closed clusters.
