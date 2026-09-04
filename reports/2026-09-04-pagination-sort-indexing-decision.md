# Keshavarz20 pagination vs sort/filter indexing decision — 2026-09-04

## Decision
Do NOT blanket-noindex WooCommerce pagination pages and do NOT canonicalize every `/page/N/` to page 1.

Google's current ecommerce pagination guidance says:
- paginated pages are separate URLs;
- each indexable pagination page should have its own self-referencing canonical;
- sequential crawlable links should remain available;
- alternate sort/filter URLs should not become independently indexed SEO landing pages.

## Live Search Console evidence
Sorting variants are visible in Google, including:
- `/product-category/.../page/2/?orderby=price-desc` — 11 impressions, avg position 3.82, 0 clicks.
- `/product_brand/.../page/4/?orderby=price` — 26 impressions, 1 click.
- `/shop/page/24/?orderby=price-desc` — 9 impressions, 1 click.
- `/product-category/industrial-tools-and-equipment/?orderby=random` — 10 impressions, 1 click, avg position 2.3.
- multiple `orderby=date`, `orderby=random`, `orderby=price`, `orderby=price-desc`, `orderby=rating`, `orderby=popularity` variants are present.

Shop pagination itself also has low-quality visibility:
- `/shop/page/25/` — 46 impressions at avg position ~8.17 for a malformed/low-quality brand-like query string.
- `/shop/page/2/`, `/shop/page/28/`, `/shop/page/3/`, `/shop/page/6/` show the same unusual query pattern at smaller volume.

## Engineering interpretation
1. Pagination is a crawl/discovery mechanism and should remain crawlable unless a separate evidence-backed architecture decision is made.
2. Sort-order variants are duplicate list states and should not compete as independent landing pages.
3. The weird shop pagination query is a symptom to inspect, not enough evidence to noindex all pagination.
4. The next WordPress implementation should target sort/filter variants first.

## Implementation gate when WordPress writes become available
For `orderby` and equivalent alternate-sort URLs:
1. Inspect rendered robots meta and canonical on live variants.
2. Confirm variants are excluded from sitemap.
3. Confirm sorting controls are not producing unnecessary crawlable links sitewide; if they are, decide whether the UX needs crawlable hrefs.
4. Preferred SEO state: noindex for unwanted sort/filter variants while keeping them crawlable enough for Google to see the directive; do not block the same URLs in robots.txt before noindex is processed.
5. Keep pagination `/page/N/` self-canonical and crawlable unless evidence shows a different issue.
6. Re-check Search Console after recrawl for declining `orderby` visibility and stable canonical category/product performance.

## Rollback
Any sort/filter indexing control must be implemented as a small independent rule that can be disabled without changing category slugs, product URLs, or pagination structure.
