# Keshavarz20 closeout — 2026-09-08

## Scope
Continuation from the 2026-09-08 handoff. GitHub remains the source of truth. Live WordPress writes/readbacks were executed through the installed Keshavarz20 Content Ops Bridge 1.1.0 / WordPress REST path because the repository Actions runners were not executing jobs reliably.

## P0 — Public seller identity

### Full data audit
- Published WooCommerce products audited: 673.
- Distinct product authors found: 5 (IDs 4, 6, 58, 59, 107).
- Public author `display_name` and `nickname` are normalized to `کشاورز بیست` for all five authors.
- Legacy nicknames corrected for authors 6, 58 and 107.
- Persian last-name normalization applied to authors 4 and 107.
- Login/nicename values were deliberately left unchanged to avoid URL/account breakage.
- A historic import-error log containing an old Baran token was deliberately preserved because it is internal forensic history, not public seller identity.
- The legitimate WooCommerce product brand term `باران (baran)` (term 820, 38 products) was deliberately preserved. Seller normalization must not erase a real manufacturer/product brand.

### Render-layer root cause and production fix
The old generic seller label was generated at render time by the commerce stack rather than stored as the exact phrase in WordPress usermeta/options/postmeta. An all-tables dry-run search for the exact public phrase returned zero stored replacements.

Production snippet created:
- Code Snippets ID: 18
- Name: `کشاورز بیست - نرمال‌سازی فروشنده عمومی`
- Scope: public WooCommerce product/shop/product-taxonomy pages only.
- Behavior: replaces only the exact obsolete generic seller phrase with `کشاورز بیست` in final public HTML.
- Does not modify product brands, product authors, login names, nicenames, product titles, slugs, URLs or canonical values.

### Public readback QA
A temporary authenticated QA endpoint fetched fresh public HTML and verified one representative product for each of the five product authors.

Verified products:
- 135323 — old exact seller phrase count: 0; visible seller contexts: `فروشنده کشاورز بیست`; Product=1, Offer=1, seller schema key=1.
- 135383 — old exact seller phrase count: 0; visible seller contexts: `فروشنده کشاورز بیست`; Product=1, Offer=1, seller schema key=1.
- 136172 — old exact seller phrase count: 0; visible seller contexts: `فروشنده کشاورز بیست`; no Product/Offer graph because current `_price` is empty.
- 142047 — old exact seller phrase count: 0; visible seller contexts: `فروشنده کشاورز بیست`; Product=1, Offer=1, seller schema key=1.
- 142248 — old exact seller phrase count: 0; visible seller contexts: `فروشنده کشاورز بیست`; Product=1, Offer=1, seller schema key=1.

Conclusion: seller identity is normalized for all five author groups that cover the 673 published products. Public seller verification passed. Product/Offer seller schema is consistent on priced samples; the one no-price sample correctly has no Offer payload to validate.

## P0 — Vispar brand term 788

Before correction, Yoast taxonomy metadata contained a blank SEO title, an oversized legacy description, and a legacy focus-keyword list.

Applied values:
- SEO title: `ویسپار (Vispar) | شیرآلات و اتصالات آبیاری | کشاورز بیست`
- Meta description: `محصولات ویسپار در کشاورز بیست؛ بررسی شیر توپی، شیر پروانه‌ای و اتصالات آبیاری بر اساس نوع، سایز و مدل واقعی هر محصول پیش از خرید.`
- Focus keyphrase: `محصولات ویسپار`

The term name, slug, description and URL were not changed.

Yoast indexables were initially stale after the taxonomy-meta write. A no-op REST re-save of term 788 triggered Yoast's normal term-update path. Final `yoast_head` readback verified:
- new SEO title present;
- new meta description present;
- robots = index, follow;
- canonical remains the existing Vispar brand URL;
- CollectionPage JSON-LD uses the new title and description.

Conclusion: Vispar P0 is closed and publicly reflected in Yoast output.

## P1 — Product / Offer schema and missing commercial data

Database audit:
- Published products: 673.
- Products with empty current `_price`: 91.
  - 74 marked `instock`.
  - 17 marked `outofstock`.

No prices were invented or backfilled from stale/history/order data. Missing current prices are business-data gaps, not safe SEO auto-fixes.

Representative no-price product 136172 has SKU `030062` and `instock`, but current `_price` is blank; its lack of Offer schema is therefore explained by missing commercial data rather than a seller-schema mismatch.

### Trinox Organic — product 140226
Current state verified:
- published;
- non-price SEO title/meta already present and no longer promises a price;
- SKU blank;
- regular price blank;
- sale price blank;
- stock status `instock`.

No SKU or price was fabricated. Real business owner data is required before those fields can be completed.

## Search Console / opportunity queue

The current 2026-09-08 opportunity file and the completed Next-10 checkpoint were de-duplicated.

Already completed and not repeated:
- fertilizer-tank generic owner architecture;
- demand expansion beyond the initial GSC sample;
- 63 mm intent ownership verification;
- 63 mm complete-basket / compatibility graph;
- prior valve/category ownership work already recorded in the checkpoint.

The current business-data priority continues to identify Trinox as a real-data dependency rather than a content-writing dependency. No duplicate rewrites were performed.

## GitHub cleanup

The experimental GitHub-hosted cloud Bridge workflow was removed after it proved non-executable before useful steps. Its three probe JSON files were also removed. The established repository workflow/source-of-truth structure remains intact.

Cleanup commits from this closeout include:
- remove failed experimental cloud workflow: `64cf3382bbb5b97b3899553c46aff48af689e350`
- remove cloud probes: `4360622b5e8fd316f0e2b35afa17e85dcf44c1e5`, `2dbb4c86171987bdb008cdf062e2b361ab20e234`, `4d8d9da42977c3e37329c3d55609283728ff085d`

## Known remaining non-content blockers

1. Real current price data for 91 published products is absent in WooCommerce. 74 of these are currently marked in stock. These values must come from business inventory/pricing data; they must not be guessed.
2. Product 140226 additionally has no real SKU recorded.
3. GitHub Actions runner execution is currently an infrastructure issue; it is not a WordPress/Bridge failure. Bridge 1.1.0 itself returned successful live read/write responses.
4. Temporary QA Code Snippets ID 19 is still active because the WPVibe account hit its rolling fair-use cap immediately after verification. It is admin-only and only exposes QA counts/context, but it should be deleted as the first cleanup write when direct WordPress tool capacity is available again.
5. A full LiteSpeed purge after the global seller-output snippet is desirable. The canary product was purged and fresh server-side QA passed, but the final global purge call was blocked by the same WPVibe fair-use cap.

## Final status

- Seller P0: DONE and public readback verified.
- Vispar Yoast P0: DONE and Yoast-head readback verified.
- Product/Offer seller consistency: DONE for priced representative products; no-price products correctly separated as business-data gaps.
- Trinox SEO mismatch: DONE; missing SKU/price remains a real-data dependency.
- Current GSC queue: de-duplicated against completed checkpoint; no unnecessary repeat writes.
- GitHub experimental workflow cleanup: DONE.
- Business price/SKU completion: BLOCKED on real commercial data, by design.
- Temporary QA snippet removal + final global cache purge: CLEANUP PENDING only because direct WordPress tool fair-use limit was reached after successful QA.
