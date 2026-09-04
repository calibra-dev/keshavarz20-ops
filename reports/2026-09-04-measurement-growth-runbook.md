# Keshavarz20 Measurement & Growth Runbook — 2026-09-04

## Operating prompt
Act as the senior Technical SEO, Search Console analyst, WooCommerce taxonomy engineer, and growth operator for keshavarz20.com. Work only from verified live WordPress data, Search Console evidence, and current site state. Do not re-edit healthy categories, URLs, titles, meta descriptions, canonicals, redirects, images, or taxonomies unless a measurable gate is passed. Separate ranking problems from CTR problems, and separate taxonomy mismatch from content mismatch. Every write must be minimal, reversible, and immediately QA'd. Ambiguous cases go to a Decision Queue, not directly to production.

## Phase A — Measurement baseline
1. Confirm latest complete Search Console date.
2. Freeze post-change decisions until at least 14 complete days after the 2026-09-03/04 changes are available.
3. Keep pre-change baseline separate from post-change baseline.

PASS: date windows are clean and comparable.
FAIL: mixed windows or incomplete post-change data.

## Phase B — Query ownership
For each commercial intent, assign one preferred owner URL. Compare page-level clicks, impressions, CTR, average position, product-set overlap, indexability, canonical, and internal-link role.

Known decision state on 2026-09-04:
- XGreen: category is the consolidated owner; product-brand source is redirected.
- Bellona: category owner; 11/11 overlap.
- Bidar Roshd: category owner; 4/4 overlap after removing product 143169 from wrong category.
- Beau Farm: category owner; 4/4 overlap.
- Shenzhen: category owner; 7/7 overlap.
- Lord: HOLD. Product-brand archive is currently the Google winner; about 18 clicks / 126 impressions / avg position ~6 over the 3-month baseline, while the category has no meaningful visible Search Console signal.
- Room: category is current winner; 7 clicks / 50 impressions / CTR ~14% / avg position ~6.9 in 3-month baseline. Product-brand archive is a consolidation candidate, but wait for a clean post-change window before any new redirect.

## Phase C — Internal-link authority
For weak ranking pages (not CTR pages), inspect parent links, breadcrumb, related products, supporting articles, direct links to final URL, and redirect-chain leakage. Prioritize:
- sprinkler irrigation
- drip tape
- polyethylene fittings
- threaded hose
- seedling category

Do not change meta descriptions on pages ranking roughly 20–60 just to chase CTR.

## Phase D — CTR quick wins
Eligibility gate:
- meaningful impressions,
- average position approximately 3–15,
- commercial intent,
- low CTR relative to peers,
- no title/meta change in the previous observation window,
- no unresolved canonical/redirect/indexability issue.

XGreen remains a watch candidate, not an immediate re-edit, because its title/meta changed on 2026-09-03.

## Phase E — Redirect & indexability verification
Require old URL -> single 301 -> final 200 -> self canonical. Maintain category 824 guarded noindex behavior and sitemap exclusion. Do not override the helper while it reports active_guard=true and registered robots/sitemap filters.

## Phase F — Post-change decision gate
When Search Console contains at least 14 complete days from 2026-09-04 onward, compare:
- pre-change 14d vs post-change 14d,
- clicks,
- impressions,
- CTR,
- avg position,
- query->page ownership,
- old-source vs new-destination visibility.

Only then decide whether to:
- consolidate Room brand -> category,
- preserve Lord brand as winner or redesign the duplicate category role,
- re-test XGreen snippet,
- strengthen internal links for ranking pages,
- leave successful pages frozen.

## Current verified state
- Latest Search Console date available during this run: 2026-09-03.
- Category architecture remains frozen except for evidence-backed taxonomy fixes.
- Corrected product/category mismatch: CoCoPeat Atlantis removed from Seedling category.
- Corrected product/category mismatch: product 143169 removed from Bidar Roshd category and retained in general fertilizers.
- Corrected missing XGreen brand taxonomy on products 141803, 141726, 141363.
- XGreen count now 76 brand / 76 category.
- Bellona 11/11, Bidar Roshd 4/4, Beau Farm 4/4, Shenzhen 7/7.
- Helper v1.2.2 active_guard=true; category 824 count=0; robots and sitemap filters registered.

## Stop rules
Do not make a new redirect, canonical change, slug change, noindex change, or repeated title/meta rewrite when the evidence gate is incomplete. Record the case and wait for the next clean measurement window.
