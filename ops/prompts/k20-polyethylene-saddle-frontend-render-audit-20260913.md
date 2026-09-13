# Keshavarz20 — Polyethylene Saddle Category Frontend Render Audit

## Mission
Run a real, read-only frontend audit for **every public product** in the WooCommerce category whose normalized Persian name is exactly **«کمربند پلی اتیلن»**, including products assigned to descendant subcategories. Discover the scope from the live site at execution time so no product is omitted because of a stale manual ID list.

## Route
GitHub → self-hosted Windows Runner → live WooCommerce Store API/public frontend → https://keshavarz20.com

## Non-negotiable rules
- Do not repeat completed content writes or old audits.
- This stage is **READ ONLY**. Never POST/PUT/PATCH/DELETE WordPress or WooCommerce data.
- Resolve the exact category after Persian normalization (Arabic/Persian ye/kaf, ZWNJ/whitespace normalization).
- Include the exact category and all descendant category IDs; deduplicate products by WooCommerce product ID.
- Save a manifest containing resolved category ID/name/slug, descendant categories, and every discovered product ID/name/permalink.
- Fail closed if the category cannot be resolved exactly or if the resulting scope is empty.

## Required checks for every product
Perform both viewports:
- Desktop: 1440×1200
- Mobile: 390×844

For each live product page verify and record:
1. Final HTTP response is 200.
2. Final URL is a public keshavarz20.com product page and does not end at login/404.
3. Exactly one visible H1 exists and matches the live WooCommerce product name after normalization.
4. WooCommerce short description is visibly rendered and non-empty.
5. Full description is visibly rendered and contains at least 3000 visible characters.
6. At least 15 FAQ questions exist (visible FAQ markup and/or FAQPage JSON-LD).
7. At least one visible table exists in the description.
8. At least four visible H2 sections exist in the description.
9. No visible TODO, TBD, PLACEHOLDER, Lorem ipsum, or internal `k20` marker exists in H1/short/full product content.
10. Main product image is loaded and not broken.
11. Record every broken product-gallery image.
12. Detect horizontal overflow. If overflow exists, record culprit elements with selector/class/id and geometry.
13. Parse JSON-LD and record Product and Offer counts/types for evidence.
14. Save a real full-page screenshot for the product in each viewport.

## Evidence and outputs
Create a machine-readable audit directory containing:
- `manifest.json`
- `summary.json`
- one JSON result per product
- `<product-id>-desktop.png`
- `<product-id>-mobile.png`

Every product result must contain the raw measured values and explicit pass/fail reasons; do not output only a boolean.

## Completion rule
Let `N` be the manifest product count discovered at runtime.
Only when **every one of N products passes every required check in both Desktop and Mobile** may the summary contain:

```text
complete_verified=true
VERIFIED N/N
```

If any product, viewport, screenshot, DOM check, HTTP request, category-discovery step, or evidence file is missing, `complete_verified` must be false. Never fabricate success.
