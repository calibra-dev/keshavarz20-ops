# Keshavarz20 SEO/AEO/GEO Growth Engineering — 2026-09-04

## Operating prompt
Act as a senior ecommerce SEO + technical SEO + AEO/GEO + WooCommerce information-architecture engineer for keshavarz20.com. Work evidence-first. Use current Google documentation, live Search Console data, actual WordPress content/schema, and authoritative agriculture sources. Never manufacture product specs, return windows, reviews, prices, guarantees, or AI-citation claims. Prefer small reversible changes and verify after every write. Preserve healthy URLs, category names/slugs, canonicals, images, redirects, and intentional noindex rules. Optimize for correct customer decisions first, then search/AI visibility.

### Execution gates
1. Freshness gate: current official documentation and current Search Console data.
2. Opportunity gate: prioritize high impressions, positions 3–15, low CTR, commercial relevance, or clear technical/schema defects.
3. Intent gate: one dominant page per intent; category=commercial generic, product=exact item/model, guide=informational problem.
4. Evidence gate: no technical or merchant claim without a source/site policy.
5. Change gate: minimal reversible edit only.
6. QA gate: indexability, canonical, schema/content consistency, internal links, spelling/RTL, and no redirect chains.
7. Freeze gate: after a meaningful change, wait for post-change Search Console data before rewriting again.

## 2026 trend findings applied
- Google AI features still depend on standard Search eligibility and fundamentals; no special AI-only markup is required.
- Unique, non-commodity content, strong internal links, crawlability, structured data matching visible content, and quality images/video are especially relevant for AI-search visibility.
- Search Console introduced Generative AI reporting in 2026; monitor when exposed by the connected connector/UI.
- Ecommerce merchant data remains a major opportunity: Product snippets, shipping and return-policy data should be accurate and consistent.
- Faceted-navigation crawl control remains important; do not create indexable low-value parameter combinations.
- Core Web Vitals remain relevant, but performance changes must be incremental and tested.

## Live evidence
Search Appearance, 2026-06-03 through 2026-09-03:
- PRODUCT_SNIPPETS: 246 clicks / 3,026 impressions / CTR 8.13% / avg position 6.57.
This makes merchant/product rich-result integrity a high-priority growth surface.

## Changes completed in this phase
### MerchantReturnPolicy
Existing Code Snippets item 13 was audited. Version 3 incorrectly modeled the site's 24-hour mismatch-reporting requirement as merchantReturnDays=1 and used a universal ExchangeRefund type. The visible policy is conditional and does not promise a blanket one-day return right.

Updated snippet 13 to v4.0:
- Organization now exposes a global MerchantReturnPolicy.
- The policy uses the real merchantReturnLink: https://keshavarz20.com/refund_returns/
- Removed invented/over-broad merchantReturnDays, return fees, universal refund/exchange type and method.
- Product Offer hooks reference the global policy by @id rather than defining conflicting product-specific policies.
- Live Yoast graph QA on product 141523 confirmed Organization.hasMerchantReturnPolicy with the real policy link, alongside the existing ShippingService.

### Sprinkler topical authority cluster
Supporting guide already published in the previous step:
- post 144232: /sprinkler-irrigation-selection-design-guide/

This phase added reverse links from real sprinkler product pages into that guide and kept links to the commercial sprinkler category:
- 141523 — Paya aluminum full-circle sprinkler
- 141515 — Vispar adjustable 3/4-inch sprinkler
- 141516 — Vispar adjustable 1-inch sprinkler
- 141517 — Vispar full-circle 3/4-inch sprinkler
- 141518 — Vispar full-circle 1-inch sprinkler

This creates a bidirectional topic graph: guide -> category/products and products -> guide/category, without changing product URLs or category URLs.

## Hold / do not touch
- XGreen title/meta: changed 2026-09-03; wait for mature post-change data.
- Nesha title/meta: do not rewrite yet; Atlantis taxonomy mismatch was already fixed and needs recrawl.
- Category 824 noindex helper v1.2.2: keep active.
- Ten evidence-backed redirects: keep unchanged.
- Healthy category copy/images/slugs/canonicals: no blanket rewrites.
- Do not manufacture FAQ schema or ratings.

## Next queue
1. Monitor post-change GSC for sprinkler category + guide + linked sprinkler products.
2. When WP REST quota is available, QA all five updated sprinkler products for canonical/indexability and confirm guide links rendered.
3. Build a Search Console opportunity matrix for positions 3–15 and high-impression commercial queries; prioritize existing pages over new content.
4. Audit product merchant completeness (brand/SKU/GTIN/MPN only where factual; shipping/return policy consistency).
5. Audit crawl budget/faceted parameters and internal redirect links; replace links to redirect sources with final URLs where evidence exists.
6. Monitor Generative AI reporting when the connector exposes the new Search Console dimensions; do not invent AI visibility metrics meanwhile.
7. Freeze each changed cluster long enough to obtain post-change data before further title/meta rewrites.

## Current blocker
WPVibe reached its rolling Free-plan daily fair-use limit after the successful writes above. Further WordPress QA/writes should resume when quota becomes available; Search Console, GitHub and web research remain usable.