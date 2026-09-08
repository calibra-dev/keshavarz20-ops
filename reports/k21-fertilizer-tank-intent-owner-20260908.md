# K21 Fertilizer Tank Intent Ownership — 2026-09-08

## GSC evidence (2026-08-12..2026-09-08)

- `قیمت تانک کود 100 لیتری` → 100 L product: 47 impressions, 4 clicks, CTR 8.51%, avg position 4.06.
- `قیمت تانک کود 200 لیتری` → 200 L product: 41 impressions, 5 clicks, CTR 12.2%, avg position 5.02.
- Generic `تانک کود` splits:
  - 200 L product: 11 impressions, 0 clicks, avg position 3.27.
  - 100 L product: 1 impression, 0 clicks, avg position 10.
- `تانک کود کشاورزی` splits 5 impressions on each exact product.
- Queries for 60 L and 90 L also surface existing 100/200 L pages. Do not infer or create 60/90 L inventory from those queries.

## Intent ownership decision

- Exact `100 لیتری` → product ID 140406.
- Exact `200 لیتری` → product ID 140407.
- Generic `تانک کود / تانک کود کشاورزی` → a useful comparison/selector layer, not either exact SKU.

## Safe comparison layer requirements

The generic owner must not guess which capacity is right for a farm. It should:

1. Present only the verified 100 L and 200 L products.
2. Ask/teach the buyer to confirm required tank capacity from the real project/system before ordering.
3. Link directly to both exact products.
4. Explain that capacity alone does not establish installation compatibility.
5. Require checking inlet/outlet, installation arrangement and any technical requirements from the exact product/system documentation before ordering.
6. Avoid publishing 60 L or 90 L options unless Keshavarz20 actually carries verified products.
7. Keep price and stock dynamic on the exact product pages; do not hard-code them into evergreen comparison copy.

## Do not do

- Do not retitle the 100 L product around generic `تانک کود`.
- Do not retitle the 200 L product around generic `تانک کود`.
- Do not create two generic landing pages.
- Do not add unverified pressure, flow, material, wall thickness, connection, or dosing claims.

## Live status

HOLD for WordPress write because WPVibe rolling cap is currently active and the Local Bridge is not consuming prior queues. No duplicate write request was queued.
