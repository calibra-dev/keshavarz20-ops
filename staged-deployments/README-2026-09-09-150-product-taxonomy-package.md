# Keshavarz20 — staged 150-product taxonomy package

Status: **STAGED / NO LIVE WORDPRESS WRITES YET**

This package preserves three independent scopes requested by the owner:

- Batch03: product positions **101–150**
- Batch08: product positions **351–400**
- Batch12: product positions **551–600**

Total: **150 products**.

## Hard write boundary
Only these product fields may ever be changed by this package:

- `category_ids`
- `tag_ids`
- `yoast_focuskw`

The following are protected and must remain value-for-value stable through each write/readback cycle where applicable: product ID, title, slug, status, URL, featured image, SKU, regular price, sale price, stock state, stock-management flag and stock quantity. Content, excerpt, gallery, technical attributes/specifications and generic product refresh are outside scope.

## Why exact product IDs are not frozen yet
Canonical product position can drift. Exact IDs for positions 101–150, 351–400 and 551–600 must therefore be frozen only from a successful live, read-only audit immediately before plan finalization. Old snapshots are supporting context only and are never the write authority.

## Prepared assets

### Batch03 — 101–150
- Runner: `tools/k21_batch03_direct_taxonomy.py`
- Workflow: `.github/workflows/k21-batch03-direct-taxonomy.yml`
- Audit request: `k21-b03-direct-requests/2026-09-08-b03-101-150-audit-v1.json`
- Plan template: `k21-b03-direct-plans/2026-09-08-b03-101-150-plan-template.json`

### Batch08 — 351–400
- Runner: `tools/k21_batch08_direct_taxonomy.py`
- Workflow: `.github/workflows/k21-batch08-direct-taxonomy.yml`
- Audit request: `k21-b08-direct-requests/2026-09-08-b08-351-400-audit-v1.json`
- Plan template: `k21-b08-direct-plans/2026-09-08-b08-351-400-plan-template.json`

### Batch12 — 551–600
- Runner: `tools/k21_batch12_direct_taxonomy.py`
- Workflow: `.github/workflows/k21-batch12-direct-taxonomy.yml`
- Audit request: `k21-b12-direct-requests/2026-09-09-b12-551-600-audit-v1.json`
- Plan template: `k21-b12-direct-plans/2026-09-09-b12-551-600-plan-template.json`
- Resolver rule: canonical page 6 with `per_page=100`, items 51–100 only
- Optional order guard: live positions 501–550

Master manifest: `staged-deployments/2026-09-09-products-101-150-351-400-551-600.json`

## Resume procedure when access returns
1. Verify WordPress Bridge health with repository Secrets.
2. Run **audit only** for Batch03; persist evidence and freeze exactly 50 live IDs.
3. Run **audit only** for Batch08; persist evidence and freeze exactly 50 live IDs.
4. Run **audit only** for Batch12; persist evidence and freeze exactly 50 live IDs.
5. Confirm pagination/order guards and abort if the canonical positions have moved unexpectedly.
6. Read current categories, tags, Yoast focus keyword and referenced term definitions for all 150 products.
7. Review taxonomy + search intent product by product. Populate the three exact 50-row plans, including baseline `expected` values.
8. Reject any row that asks to change a field outside the three allowed keys.
9. Apply Batch03 and immediately inspect every product after a write.
10. Apply Batch08 with the same readback rule.
11. Apply Batch12 with the same readback rule.
12. Require every row to finish `PASS_UPDATED` or `PASS_NO_OP`; otherwise stop and investigate.
13. Run protected commerce checksum and final QA. Minimum target: **97/100 per batch**.
14. Store final evidence in GitHub. Package is complete only after **150/150 verified readbacks**.

## Safety rule
Do not replace this bounded flow with a generic “refresh all product fields” workflow. No bulk content/image/product rewrite is authorized by this package.
