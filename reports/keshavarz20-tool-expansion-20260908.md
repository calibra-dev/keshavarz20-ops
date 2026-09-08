# Keshavarz20 Tool Expansion Sprint — 2026-09-08

## Scope
Continuation of the data-driven SEO/GEO sprint using the confirmed pattern:

Tool / Calculator -> Decision Guide -> Category Owner -> Exact SKU -> Complementary Items

No URLs, prices, SKUs, pressure ratings, flow ratings, micron values, fertilizer analyses, or product claims were fabricated.

## Fresh GSC evidence
Window: 2026-08-12 through 2026-09-08.

### Drip tape
- Query: ماشین حساب نوار تیپ
- Page: /drip-tape-length-fittings-calculator/
- Clicks: 124
- Impressions: 907
- CTR: 13.67%
- Average position: 2.6439

The commercial drip-tape category is still weak for generic purchase queries, so the existing calculator is used as the top-of-funnel decision tool and the category has been rebuilt as the commercial owner.

### Layflat / braided irrigation hose
- Generic visibility is still very low.
- Existing category: product_cat term 768 (لوله نخدار), 12 products.
- Existing supporting page: /asayesh-azarbaijan-layflat-pipe-price/ has limited impressions around position 14.5 for branded price-list intent.

### Filters
- No meaningful recent GSC rows were returned for generic filter queries in the same window.
- This is treated as an expansion opportunity, not as evidence to invent search demand.

## New published decision tools

### 1) Layflat length and fittings calculator
- Page ID: 144236
- URL: https://keshavarz20.com/layflat-length-fittings-calculator/
- Status: publish
- Purpose: estimate layflat route length, reserve length, roll count, joints between rolls, outlet count, and terminal count from user-provided project inputs.
- Explicitly does NOT calculate hydraulic sizing, pressure, flow, head loss, or exact connector model.
- Yoast meta description added.
- Initial inline-JS rendering issue caused by WordPress wpautop was corrected by using textContent output rather than injecting HTML inside JavaScript.
- DB readback marker: PASS.

### 2) Irrigation filter selector
- Page ID: 144238
- URL: https://keshavarz20.com/irrigation-filter-selector/
- Status: publish
- Inputs: water source, downstream device, known design flow, required filtration micron if documented, line connection size.
- Output: purchasing checklist only; no exact filter model is guessed.
- Yoast meta description added.
- DB readback marker: PASS.

## Category owner rewrites

### Drip tape category
- Term ID: 755
- Product count: 5
- Rewritten around: row length, row count, emitter spacing from product data, product flow, product pressure range, roll length, water quality, soil/crop context, main-line type.
- Added direct links to:
  - existing drip-tape calculator
  - irrigation filter selector
  - layflat calculator
  - installation checklist
- Removed generic one-size-fits-all crop/spacing prescriptions and replaced them with product/project verification logic.
- DB readback marker: PASS.

### Layflat / braided hose category
- Term ID: 768
- Product count: 12
- Rewritten around: route length, real flow/pressure, elevation, roll length, connection type, downstream use, water quality.
- Added direct links to the new layflat calculator, filter selector, drip-tape calculator, drip-tape category, and filtration category.
- Added explicit warning not to treat inch/mm equivalence or size choice as universal without checking the actual product and project.
- DB readback marker: PASS.

### Filter and filtration category
- Term ID: 825
- Product count: 6
- Rewritten around: source water, actual flow, required filtration grade, particle type, working pressure, head loss, cleaning method, and exact connection.
- Removed generic reasoning such as bigger nominal size automatically meaning a bigger project.
- Added direct links to the filter selector, drip-tape calculator, layflat calculator, drip tape, layflat, and polyethylene valve categories.
- DB readback marker: PASS.

## External market/technical research used only for decision-language discovery
Fresh current sources reviewed:
- SamanDrip drip-tape page: market language clusters around emitter spacing, thickness, operating pressure, flow, soil, filtration, roll length and installation.
- Tehran Azud filter pages: manufacturer/product data is structured by filter type, filtration grade, flow, connection and pressure, confirming that filter selection should not be based on nominal connection size alone.

No competitor numeric specification was copied into Keshavarz20 product data.

## QA / verification
Combined DB readback returned PASS for all five targets:
- layflat-tool: publish + script marker + Yoast meta description
- filter-tool: publish + script marker + Yoast meta description
- tape-category: decision-tool links present
- layflat-category: decision-tool links present
- filter-category: decision-tool links present

Object cache was flushed after all writes.

## Still intentionally held
1. Seller label regression: public/theme layer can still expose the old Baran seller label. Underlying user/taxonomy/organization data already points to کشاورز بیست. The final renderer appears tied to protected/encoded IranKala vendor logic. Do not alter user_login or vendor IDs blindly.
2. New tool indexing: pages were created today and are not expected to appear immediately in public search. Measure indexing and queries later in Search Console rather than treating immediate search absence as failure.
3. No redirects/canonicals/slugs were changed in this sprint.

## Next exact measurement loop
After Google has had time to crawl the new internal links and pages, compare:
- impressions/clicks/query diversity for the drip-tape commercial category
- first impressions for /layflat-length-fittings-calculator/
- first impressions for /irrigation-filter-selector/
- changes in generic layflat and filter category visibility
- assisted product/category clicks from the tools if analytics becomes available

If a new tool receives impressions but weak CTR or page-two positions, improve that existing page first rather than creating a near-duplicate page.
