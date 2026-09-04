# Keshavarz20 Category/Brand Taxonomy Integrity Runbook — 2026-09-04

## Execution prompt
Act as the senior technical SEO + WooCommerce taxonomy engineer for keshavarz20.com. Preserve healthy URLs, category names/slugs, parent images, canonicals, redirects and the active Category Noindex Helper v1.2.2. Use Search Console + live WordPress evidence. Never change a taxonomy assignment from title similarity alone when commercial intent or existing Google signals make the decision ambiguous. Apply only evidence-backed, reversible membership fixes; QA every write immediately.

## Gates
1. Inventory all product_cat and product_brand terms.
2. Compare known duplicate Brand→Category product sets.
3. Detect product membership anomalies and query/page mismatches.
4. Fix only high-confidence assignments.
5. Recheck counts/product sets.
6. Verify helper 1.2.2, ID824 guard, redirects and sitemap filters remain active.
7. Keep ambiguous same-intent archives in decision queue until fresh GSC evidence supports consolidation.
8. Freeze healthy category content/title/meta/canonical until post-change Search Console window is sufficient.

## Verified writes this run
- Product 141367: removed incorrect product_cat 793 (Nesha); retained cultivation-media/parent assignment.
- Product 143169: removed unsupported Bidar Roshd category 1045; retained general fertilizer category 802.
- Products 141803, 141726, 141363: added missing XGreen product_brand 807; titles and category membership already explicitly XGreen.

## Post-write QA
- XGreen: product_brand 807 count=76; product_cat 846 count=76.
- Bellona: brand 913 count=11; category 974 count=11.
- Bidar Roshd: brand 1044 count=4; category 1045 count=4.
- Beau Farm: brand 1023 count=4; category 1022 count=4.
- Shenzhen: brand 924 count=7; category 997 count=7.
- Nesha category 793 count=13 after removing Atlantis cocopeat mismatch.
- Helper endpoint reports version 1.2.2, active_guard=true, term 824 exists/count=0/children=[], Yoast robots filter registered, Yoast sitemap filter registered, taxonomy redirect action registered.

## Redirect state
Keep all evidence-backed redirects in helper 1.2.2. Recent GSC showed old layflat and old polymeric-ball-valve source paths absent in the 14-day window while current destinations had impressions, consistent with consolidation.

## Decision queue — DO NOT AUTO-REDIRECT
- Category 860 `لرد` and product_brand 861 `لرد (lord)` currently have identical 15-product sets. Historical GSC contains meaningful visibility for the brand archive, so do not redirect/noindex it without a page-vs-page fresh GSC comparison and a deliberate winner selection.
- Category 810 `روم` and product_brand 809 `کیمیا روم (kimiaroom)` have identical 25-product sets. Category 810 has strong historical category performance; product_brand 809 remains a distinct indexed archive. Treat as a cannibalization candidate, not an automatic duplicate, until query ownership is measured.

## Freeze rules
- No broad category rewrites.
- No slug/canonical changes.
- No parent image changes.
- ID 824 remains guarded noindex/out-of-sitemap while empty.
- Do not modify strong CTR pages such as Shenzhen/Rome without post-change evidence.
- Product Coverage backlog remains the product-tab responsibility.

## Next measurement
After sufficient post-2026-09-03 GSC data exists, compare pre/post windows for category pages, redirect destinations and same-intent Brand/Category pairs. Optimize CTR only for current canonical pages with commercial intent, meaningful impressions, position ~3–15 and persistently weak CTR.