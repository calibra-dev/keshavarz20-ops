# K20 P0 execution summary — 2026-09-12

## Batch05 identity repairs
Live readback confirmed four defects before write.

- 141482: slug migrated from the incorrect 5-inch/125-mm identity to `بست-دو-کپه-2-1-2-اینچ-75-میلیمتر`; WordPress `_wp_old_slug` retains the old slug.
- 141471: slug migrated from the incorrect 6-inch/160-mm identity to `بست-هندلی-سایز-5-5-اینچ-150-میلیمتر`; `_wp_old_slug` retains the old slug.
- 141363: live product is the 5-L Hyper Hum XGreen item; a separate 1-L product exists. Slug migrated to unique `کود-هایپرهیوم-مایع-5-لیتری-ایکس-گرین-hyper-hum`; old 1-L slug and the temporary collision slug are preserved in `_wp_old_slug` history. Draft sibling products were not published.
- 141367: erroneous trailing `0` removed from post title, all confirmed long-content occurrences, short description, Yoast SEO title, meta description and focus keyphrase. Final product/SEO readback is clean.

Only the intended identity/content/SEO fields were written; no price, SKU, stock, taxonomy, image or publication-status write was issued by this repair sequence.

## Final100 reconciliation
Historical locked Final100 stable-ID scope remains authoritative; current pagination is not a valid identity source because catalog growth has shifted page boundaries.

Live exact-ID checks on the historical scope:
- 100/100 locked IDs exist.
- Historical locked 801–850 set: 50/50 remain draft, 0 non-draft.
- Historical 39 planned focus-keyphrase IDs: 39/39 present, empty focus = 0, comma-packed focus = 0; direct row readback showed corrected normalized focus keyphrases.
- A new pagination-based preflight reported only 3 planned IDs (`136684,136682,136679`), but those IDs are outside the historical locked Final100 scope and must not be written under Final100. This is scope drift, not remaining Final100 work.

## Canonical-host proof
Durable raw-header evidence: `evidence/k20-p0-host-proof-20260912.json`.

Observed:
- `http://keshavarz20.com/` -> 301 `https://keshavarz20.com/`
- `https://www.keshavarz20.com/` -> 301 `https://keshavarz20.com/`
- `https://keshavarz20.com/` -> 200
- `http://www.keshavarz20.com/` -> 301 `https://www.keshavarz20.com/` -> 301 `https://keshavarz20.com/`

Therefore one P0 host-normalization defect remains: HTTP+WWW has a two-hop redirect chain. The first hop is emitted by LiteSpeed/server layer and preserves `www`; the repository contains no matching host rewrite rule. Fix at the server/DirectAdmin/LiteSpeed or top-level `.htaccess` layer so both HTTP host variants redirect directly to `https://keshavarz20.com/` in one 301. Do not fake completion from the WordPress layer.
