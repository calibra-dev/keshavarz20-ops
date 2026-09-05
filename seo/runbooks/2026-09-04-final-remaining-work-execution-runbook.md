# Keshavarz20 Final Remaining-Work Execution Runbook

Date: 2026-09-04
Updated: 2026-09-05 10:30 Asia/Tehran
Scope: finish all currently evidenced remaining SEO/AEO/GEO/product work without repeating completed work.

## Current execution status — 2026-09-05
- User-side WordPress WPVibe plugin is active and the site UI reports: Site Connected / connected and ready.
- ChatGPT Plugin UI also reports WPVibe connected and exposes read/write actions including REST API and Run WP CLI.
- In the current chat tool session, however, the WPVibe execution channel became disabled after a connection-state error; therefore no new live WordPress writes can be truthfully claimed from this session after that disable event.
- The scheduled `Finish Keshavarz20 SEO` automation did run at 2026-09-05 08:20 Asia/Tehran, but it did not produce evidence of successful WordPress writes. Do not mark remaining products complete based on that run alone.
- The `SEO Post-Change Gate` condition-watch remains enabled and last ran on 2026-09-05.
- GitHub remains authoritative for durable checkpoints and Search Console evidence.
- Latest durable GitHub state before this update includes commit `cd186c6cc9bfe4776cc21bec8f31a2be66497829` (final live execution gate + refreshed GSC baseline).

### Exact remaining product queues at this checkpoint
1. Phase 1 resume queue: 41 products — P640-P654 and P656-P681. Preserve already completed P632-P639 and P655.
2. Phase 2 authoritative queue: P682-P699 = 18 products.
3. P700 remains HOLD unless a meaningful authoritative source exists.
4. Later P700-P731 GSC selection/evidence exists in GitHub, but execution must be deduplicated against the final authoritative queue and live state before any write.

### P0 pages embedded in the remaining work
- P642 K60 XGreen.
- P648 Abafarin 4-inch wafer/butterfly valve.
- P658 Miracle Grower XGreen.
- 2-inch rain/mist pipe product remains a separate P0 closeout if not already satisfied by a completed refresh.

### Execution rule after WPVibe tool availability returns
Resume from live preflight; do not replay the entire queue blindly. For each target, resolve exact live product ID/URL and verify whether it was already completed by a direct write/retry after this checkpoint. Only incomplete items may be written. After each write: re-read live state, verify protected fields, 200/indexability/canonical/schema/internal links/media metadata, and persist result to GitHub.

## Master execution prompt
Act as Senior Ecommerce SEO Engineer + WooCommerce Taxonomy Engineer + Search Console Analyst + AEO/GEO Strategist for keshavarz20.com. Use live WordPress state, current Search Console evidence, existing keshavarz20-ops runbooks/results, and authoritative product sources. Do not infer or fabricate technical specifications, dose, composition, efficacy, price, stock, GTIN, brand, return rights, or agronomic claims. Preserve live product title/slug/URL/SKU/price/stock/publish status unless a specific evidence-backed fix is required. Every write must be minimal, reversible, and followed by a live re-read and regression QA. Do not re-edit healthy categories, redirects, canonical rules, or completed batches without new evidence. Deduplicate by live product ID and URL before any write.

## Gate 0 — Safety / preflight
1. Read live product/category state before write.
2. Confirm route taxonomy and protected fields.
3. Check whether target was already completed by a later direct-write or retry.
4. Check GSC override file where available.
5. Shared media: clone before product-specific metadata edits.
6. If evidence conflicts, HOLD item instead of guessing.

PASS = exact product resolved + route valid + protected fields captured + no duplicate completed write.

## Phase 1 — Finish remaining P640-P681 queue
Authoritative batch: `k21-batches/2026-09-04-p640-p654-p656-p681-41products-k21.json`
Expected total: 41 products = 24 equipment + 16 agricultural inputs + 1 pesticide.
Preserve completed P632-P639 and P655.
Use `k21-search-console-evidence/2026-09-04-p640-p681-tier-a-yoast-overrides.json` for only evidence-backed Tier-A overrides.

For each product:
- unique buyer-first long description
- concise useful short description
- scannable specifications using only verified facts
- use cases + limitations
- 2-5 relevant internal links
- related/complementary products only when genuinely relevant
- FAQ only from known facts
- Yoast title/meta only when evidence or missing-field gate passes
- featured image ALT/title/caption/description; protect shared media
- preserve URL/slug/SKU/price/stock/status
- post-write live re-read + 200/indexability/canonical/schema smoke QA

Special P0 within this batch:
- P642 K60 XGreen: separate identity/formulation from Room liquid potassium; mobile SERP/CTR intent; no unsupported formula/dose claims.
- P648 Abafarin 4-inch wafer/butterfly valve: clarify wafer/proaneh terminology and 4-inch intent; verify Offer/Product output.
- P658 Miracle Grower XGreen: answer generic/properties/use intent only with authoritative evidence; no unsupported crop/dose claims.

Special mismatch guard:
- P656: keep mismatch guard internal; buyer-facing copy must stay clean.

## Phase 2 — Finish authoritative P682-P699 queue
Authoritative batch: `k21-batches/2026-09-04-p682-p699-toplinked-18products-k21.json`
Expected total: 18 agricultural-input products.
Requirements:
- fresh live preflight
- exact current title/facts outrank legacy slug wording
- preserve title/slug/SKU/price/stock/status/image unless evidence-backed fix
- specialty-aware agronomic copy; never invent composition/dose/efficacy
- complete image metadata with shared-media protection
- live regression QA after each batch

P700 remains HOLD until a meaningful authoritative priority source exists.

## Phase 3 — P0 money-page fixes not already satisfied by product refresh
1. 2-inch rain/mist pipe product: verify/remove taxonomy mismatch (especially unrelated drip-tape membership if still present); evaluate threaded-pipe membership by actual product type; keep one buyer-intent owner; replace irrelevant related products with installation-relevant items when supported; mobile-first offer/snippet clarity.
2. K60: only if Phase 1 did not already satisfy identity/CTR/merchant requirements.
3. Miracle Grower: only if Phase 1 did not already satisfy query-intent requirements.
4. 4-inch Abafarin wafer valve: only if Phase 1 did not already satisfy terminology/offer requirements.

No duplicate edits.

## Phase 4 — Taxonomy integrity closeout
- Re-scan product_cat + product_brand mismatches after all product writes.
- Preserve confirmed parity: XGreen 76/76, Bellona 11/11, Bidar Roshd 4/4, Biofarm 4/4, Shenzhen 7/7 unless live catalog legitimately changed.
- Confirm Cocopit Atlantis is not in Seedling category.
- Confirm 34-52-0 Chinese fertilizer is not in Bidar Roshd brand category unless new authoritative evidence exists.
- Lord: HOLD consolidation while brand archive remains Google winner.
- Room/Kimia Room: consolidate only after post-change Query/Page gate confirms category winner.

## Phase 5 — Redirect / indexability / crawl closeout
- Keep existing v1.2.2 redirect/noindex helper unless regression is proven.
- Verify old URLs -> one-hop 301 -> final 200 -> self-canonical.
- Confirm category 824 remains intentionally excluded/noindex and absent from sitemap as designed.
- Do not blanket-noindex pagination.
- Audit sort/orderby/filter URL leakage; act only on low-value duplicate facets, not useful crawl paths.
- Check sitemap, robots, canonical, 404/redirect chains.

## Phase 6 — Internal-link graph closeout
- Complete Home/Shop -> commercial Hub discovery where missing.
- Parent -> child and guide -> category/product links must point directly to final URLs, not redirects.
- Strengthen weak/orphan money pages with natural contextual links.
- Do not add repetitive exact-match anchors sitewide.

## Phase 7 — Mobile/Page Experience QA
For Home, Shop, key category, K60, Miracle Grower, 2-inch rain pipe, 4-inch wafer valve:
- mobile viewport rendering
- above-the-fold product identity + price/availability clarity
- CLS/LCP/INP symptoms and oversized media
- broken layout/CSS/JS errors visible to users
- do not make risky theme-wide changes without reproducible evidence.

## Phase 8 — Structured data / merchant QA
- Product/Offer output matches visible page facts.
- MerchantReturnPolicy stays evidence-aligned to the real policy page; no fabricated return window/free return/exchange promise.
- shipping/availability/price must match live WooCommerce.
- no fake AggregateRating/reviews.

## Phase 9 — Full regression QA
Sample every modified route plus high-value pages:
- HTTP 200 final destination
- indexability
- self-canonical
- schema smoke test
- internal links resolve directly
- media ALT metadata exists where targeted
- product protected fields unchanged
- no accidental draft/private status

## Phase 10 — Measurement / freeze
- Capture current GSC baseline by page/query/device/search appearance.
- After writes, freeze edited URLs for 14 complete days unless severe regression appears.
- Compare clean 14-day post-change vs previous 14-day baseline.
- Measure clicks, impressions, CTR, position, Product Snippets, mobile CTR, query ownership, redirect-source visibility, destination visibility, parameter leakage, Generative AI data when available.

## Evidence and save requirements
- Save every batch request, result, retry, QA and final summary in GitHub.
- Final summary must report unique product IDs completed, held, failed/retried, and untouched.
- Never infer completion from priority number alone; deduplicate by live product ID/URL.
- Final site state, not workflow intent, is authoritative.

## Definition of DONE
DONE only when:
1. P640-P681 queue is resolved item-by-item.
2. P682-P699 queue is resolved item-by-item.
3. P700 is explicitly HOLD or sourced.
4. P0 pages are resolved without duplicate edits.
5. taxonomy/redirect/indexability/internal-link/schema/mobile regression gates pass.
6. exact unique product completion count is recorded.
7. post-write baseline is saved and 14-day measurement watch is active.
