# K21 — Seller / Brand Entity Unification

Date: 2026-09-07
Brand: کشاورز بیست / Keshavarz20
Primary route: GitHub -> Local Bridge V3 -> WordPress -> GitHub Results

## Execution prompt
Act as Senior Technical SEO + GEO/AEO + WordPress/WooCommerce Entity Engineer for Keshavarz20.

Source of truth:
- 2026-09-07 handoff and current K21 framework.
- Repo `calibra-dev/keshavarz20-ops`, branch `main`.
- Local Bridge V3 agent 3.0.6.
- WPVibe is not an operational dependency for this task.

Goal:
Find the current source that renders Seller/Store/Organization identity and safely unify only verified legacy public identities such as `فروشگاه اینترنتی باران` or spacing variants such as `کشاورز 20` to the canonical brand identity `کشاورز بیست` / `Keshavarz20`, while preserving legitimate manufacturer/brand/vendor entities where they are not the store seller.

Rules:
1. Diagnose before writing: identify whether seller output is sourced from product author, marketplace vendor mapping, WordPress user profile, WooCommerce/site option, theme template, plugin option, or schema filter.
2. Do not mass-edit 677 products when a central source exists.
3. Do not change product title, slug, canonical, price, stock, SKU, category, technical facts, reviews, or ratings.
4. Historical Git evidence/backups are immutable.
5. Do not merge or rename a user account until current product-to-user/vendor mapping is proven.
6. Existing healthy Organization/Product schema must not receive duplicate Product schema.
7. Every write must follow inspect -> backup -> minimal write -> read-back -> public QA -> rollback on mismatch.
8. Verify at least three representative products plus Shop after any central identity change.
9. Verify visible seller, Product/Offer seller identity, Organization/OnlineStore identity, canonical and indexability remain consistent.
10. If the current Bridge cannot read the seller source, do not guess. Record the exact capability gap and define the smallest allowlisted Bridge extension needed.

Acceptance criteria:
- Current legacy seller source is proven, not inferred.
- Canonical seller is `کشاورز بیست` where Keshavarz20 is actually the seller.
- Legitimate product manufacturer/brand identities remain unchanged.
- Zero unintended product-data changes.
- Public UI and structured data agree.
- Before/after/read-back evidence is committed to Git.

Fallback if blocked by Bridge scope:
Create a narrowly scoped `seller_identity` read capability first. It must expose only safe public identity and relation fields needed for diagnosis: user/vendor ID, public display name, store name, product->seller mapping, and current public seller label. It must not expose passwords, application passwords, private tokens, or unrelated user data. Add write capability only after current source mapping is proven.
