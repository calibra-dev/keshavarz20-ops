# Keshavarz20 — staged 100-product taxonomy package

Status: **STAGED / NO LIVE WORDPRESS WRITES YET**

This package preserves two independent scopes requested by the owner:

- Batch03: product positions **101–150**
- Batch08: product positions **351–400**

Total: **100 products**.

## Hard write boundary
Only these product fields may ever be changed by this package:

- `category_ids`
- `tag_ids`
- `yoast_focuskw`

The following are protected and must remain byte-for-byte / value-for-value stable through each write/readback cycle where applicable: product ID, title, slug, status, URL, featured image, SKU, regular price, sale price, stock state, stock-management flag and stock quantity. Content, excerpt, gallery, technical attributes/specifications and generic product refresh are outside scope.

## Why exact product IDs are not frozen yet
GitHub-hosted Actions was unable to allocate a runner during the last attempt (`runner_id=0`, empty `runner_name`, no steps executed). Because canonical product position can drift, exact 101–150 and 351–400 IDs must be frozen only from a successful live, read-only audit after runtime access returns. Old snapshots may be used as supporting context but never as the write authority.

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

Master manifest: `staged-deployments/2026-09-08-products-101-150-and-351-400.json`

## Resume procedure when access returns
1. Verify WordPress Bridge health with repository Secrets.
2. Run **audit only** for Batch03; persist evidence and freeze exactly 50 live IDs.
3. Run **audit only** for Batch08; persist evidence and freeze exactly 50 live IDs.
4. Confirm pagination/order guards and abort if positions moved unexpectedly.
5. Read current categories, tags, Yoast focus keyword and referenced term definitions for all 100 products.
6. Review taxonomy + search intent product by product. Populate the two exact 50-row plans, including baseline `expected` values.
7. Reject any row that asks to change a field outside the three allowed keys.
8. Apply Batch03. Immediately inspect every changed product and verify protected fields did not move.
9. Apply Batch08 with the same readback rule.
10. Require every row to finish `PASS_UPDATED` or `PASS_NO_OP`; otherwise stop and investigate.
11. Run protected commerce checksum and final QA. Minimum target: **97/100 per batch**.
12. Store final evidence in GitHub. Package is complete only after **100/100 verified readbacks**.

## Safety rule
Do not replace this bounded flow with a generic “refresh all product fields” workflow. No bulk content/image/product rewrite is authorized by this package.
