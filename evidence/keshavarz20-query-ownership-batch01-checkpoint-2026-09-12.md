# Keshavarz20 Query Ownership Batch01 — Execution Checkpoint

Date: 2026-09-12
Mode: read-only
Site: https://keshavarz20.com

## Execution state

Batch01 is active and bounded to QO-01, QO-02, and QO-03 from `query-ownership-requests/2026-09-12-batch01.json`.

No WordPress write, taxonomy mutation, redirect, noindex change, product edit, price/stock/SKU edit, or draft publication was performed in this checkpoint.

WPVibe was not used.

## Runner / Bridge gate

At this checkpoint GitHub Actions reports exactly 2 queued runs and no active consuming run. Both queued runs are older self-hosted Windows jobs unrelated to Batch01:

- 34698916828 — Keshavarz20 141363 Public Redirect Diagnosis 20260912 — queued
- 34690928272 — Keshavarz20 141363 Redirect Chain Diagnosis 20260912 — queued

Because the self-hosted runner is not consuming existing work, the manual read-only Query Ownership Bridge workflow was intentionally NOT dispatched. This avoids adding another unstarted job and avoids confusing `queued` with executed evidence.

## Repository snapshot check

The existing Batch10 workflow writes successful results to `k20-b10-readonly-results/<request>.json`, but that result directory is not present on `main` at this checkpoint. Therefore Batch01 decisions must not rely on a presumed Batch10 snapshot.

## QO-03 public evidence recovered without WPVibe

A live/public fetch succeeded for the candidate URL ending in `...ویسپ-2/` and identifies the page as:

- Title/H1: شیر پروانه‌ای پلیمری ویسپار ۴ اینچ با دسته فلزی (110 میلی‌متر)
- Brand shown publicly: ویسپار (vispar)
- Public category memberships include: اتصالات پلی اتیلن، پلی اتیلن پیچی، تجهیزات و لوازم کشاورزی، شیر پروانه‌ای پلیمری، شیرآلات پلی اتیلن، محصولات کشاورزی
- Public tag memberships include: تجهیزات آبیاری، شیر پروانه ای 110 میلی متر، شیر پروانه ای 4 اینچ، شیر پروانه ای ویسپار، شیر پلیمری، شیر ویفری

This confirms that the main high-impression generic-query product is a specific 4-inch / 110-mm SKU and is a member of the dedicated `شیر پروانه‌ای پلیمری` family category. Therefore it should not automatically become the permanent generic-family owner merely because it currently ranks above the category.

## Current conservative ownership decisions

### QO-01 — قیمت کمربند پلی اتیلن 63
Status: `BRIDGE_IDENTITY_REQUIRED`

Search Console already shows competing product URLs plus a legacy tag. Exact product IDs, current product-category memberships, and current tag memberships are still required before choosing the family owner. No exact SKU is promoted as owner yet because outlet-size intent is ambiguous.

### QO-02 — قیمت محصولات سبز گل
Status: `ENTITY_RELATIONSHIP_REQUIRED`

Search Console shows a strong XGreen category/product response for a query containing `سبز گل`, but the relationship between those names is not yet proven by WordPress/source evidence. No brand/entity rewrite is allowed until Bridge/source evidence resolves it.

### QO-03 — شیر پروانه‌ای پلیمری
Status: `CATEGORY_OWNER_CANDIDATE_CONFIRMED; WRITE_NOT_AUTHORIZED`

Evidence now supports the dedicated product category as the correct *type* of generic-family owner, while the 4-inch/110-mm product should remain a size-specific supporting page. Before any SEO/content/internal-link change, Bridge must still resolve stable WordPress IDs and inspect the current category/product SEO fields.

## Exact next Bridge read set when runner resumes

For each candidate URL or matched object, collect only read-only fields:

- stable WordPress ID
- object type
- title/name
- slug
- status
- permalink
- category IDs + category names/slugs
- tag IDs + tag names/slugs
- product brand/brand taxonomy where exposed
- Yoast title
- Yoast meta description
- Yoast focus keyphrase

Then generate an ownership matrix with one of: `OWNER`, `SUPPORT`, `LEGACY_NOINDEX`, `REVIEW`.

No live mutation is permitted until the read set is complete and the target/destination is unambiguous.
