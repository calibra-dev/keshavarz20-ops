# Keshavarz20 — staged 250-product taxonomy package

Status: **STAGED / NO LIVE WORDPRESS WRITES YET**

Prepared scopes:

- Batch03: product positions **101–150**
- Batch08: product positions **351–400**
- Batch12: product positions **551–600**
- Batch14: product positions **651–700**
- Batch18: product positions **851–900**

Total: **250 products**.

## Hard write boundary
Only these product fields may ever be changed by this package:

- `category_ids`
- `tag_ids`
- `yoast_focuskw`

Protected through write/readback: ID, title, slug, status, URL, featured image, SKU, regular price, sale price, stock state, stock-management flag and stock quantity. Product content, excerpt, gallery, technical attributes/specifications and generic product refresh are outside scope.

## Batch18 — 851–900 prepared assets
- Runner: `tools/k21_batch18_direct_taxonomy.py`
- Workflow: `.github/workflows/k21-batch18-direct-taxonomy.yml`
- Audit request: `k21-b18-direct-requests/2026-09-09-b18-851-900-audit-v1.json`
- Plan template: `k21-b18-direct-plans/2026-09-09-b18-851-900-plan-template.json`
- Resolver: canonical page 9 with `per_page=100`, items 51–100
- Optional ordering guard: live positions 801–850

Exact IDs are deliberately not guessed. They must be frozen from a successful live read-only audit immediately before final plan generation.

## Resume procedure when access returns
1. Verify WordPress Bridge health and repository Secrets.
2. Run read-only audits for Batch03, Batch08, Batch12, Batch14 and Batch18.
3. Persist evidence and freeze exactly 50 current live IDs per batch.
4. Verify ordering guards and abort if canonical positions drifted.
5. Read current categories, tags, Yoast focus keyword and referenced term definitions for all 250 products.
6. Review taxonomy and search intent product by product; use Search Console/fresh evidence where applicable and never fabricate technical facts.
7. Populate five exact 50-row plans with current baseline `expected` values.
8. Reject any row containing a write outside `category_ids`, `tag_ids`, or `yoast_focuskw`.
9. Apply each batch independently; immediately inspect every changed product.
10. Require each product to finish `PASS_UPDATED` or `PASS_NO_OP`.
11. Run protected commerce/URL checksum after every batch.
12. Require QA of at least **97/100 per batch** and store final evidence in GitHub.
13. Package is complete only when **250/250 products** pass readback and no protected field changed.

Master manifest: `staged-deployments/2026-09-09-products-101-150-351-400-551-600-651-700-851-900.json`

## Safety rule
Do not replace this bounded flow with a generic product refresh. No content, image, URL, SKU, price, stock or technical-specification rewrite is authorized by this package.
