# K21 Next-10 Execution Checkpoint — 2026-09-08

## Self-prompt used

> از وضعیت تأییدشده فعلی کشاورز بیست، دقیقاً ۱۰ اقدام غیرتکراری و پُراثر K21 را انجام بده. ابتدا نتایج Bridge قبلی را مصرف کن و هیچ Queue تکراری نساز. اولویت با P0 Seller/Entity، Meta stale ویسپار، Cannibalization و Intent Ownership، Business Data صفحاتی که GSC Impression دارند، Internal Link به Owner صحیح، Expansion تقاضای خارج از GSC و CRO مبتنی بر Compatibility است. برای هر اقدام: baseline → decision → apply فقط اگر مسیر امن write وجود دارد → readback → status Done/Hold/Blocked. هیچ مشخصات/قیمت/SKU ساختگی، تغییر slug/canonical/noindex بی‌مدرک، یا Rewrite صفحه سالم انجام نده. در پایان نتیجه واقعی، قبل/بعد، blocker و checkpoint GitHub بده.

## 10 actions and actual outcomes

### 1) Bridge result audit — DONE
- Recursive repo tree checked for prior `next5` and `next10` result paths.
- No matching result files were present.
- Decision: Local Bridge is still not consuming the preserved queues.
- No duplicate queue was created.

### 2) Seller mismatch scope audit — DONE
Public evidence shows this is not a one-product issue:
- Product 135323 visibly shows seller `فروشگاه اینترنتی باران` while shipping says `ارسال توسط کشاورز بیست`.
- Ball-valve category contains 25 products and repeatedly renders `فروشگاه اینترنتی باران` on product cards.
- Saddle category contains 34 products and repeatedly renders the same seller label.
- Conclusion: seller mismatch is category-wide / vendor-presentation-wide, not a local SKU content problem.

### 3) Seller root-cause narrowing — DONE
- Searched the operations repo for `فروشگاه اینترنتی باران`, `فروشگاه باران`, and `baran`: no literal matches.
- Public category filters also expose a distinct product brand `باران (baran)` with products, but unrelated Vispar and Abafarin product cards still show seller `فروشگاه اینترنتی باران`.
- Therefore product brand taxonomy is not sufficient to explain the seller label.
- Combined with previous DB evidence (author user 59 has login/nicename `baran` but display_name/nickname `کشاورز بیست`), the safest current hypothesis is a vendor/theme presentation layer reading legacy vendor identity rather than canonical display_name/product supplier identity.
- Do NOT rename `user_login`, change post_author, or merge the `باران` product brand blindly.
- Required fix path: identify the vendor display-name source/filter/API and override/migrate only the public vendor identity after canary readback.

### 4) Vispar term 788 stale Yoast meta — BLOCKED LIVE, SPEC DONE
- WPVibe retry still returns rolling 24-hour fair-use cap.
- Verified from official Yoast source that the safe term-scoped API is:
  `WPSEO_Taxonomy_Meta::set_values( $term_id, $taxonomy, array $meta_values )`.
- Created exact safe fix spec:
  `reports/k21-vispar-term788-yoast-fix-spec-20260908.md`
- No global `wpseo_taxonomy_meta` overwrite performed.
- No false Done claim: live Yoast indexable 3829 still requires the term-scoped write + supported reindex + public readback.

### 5) GSC-visible Business Data priority — DONE
Created:
`data/k21-gsc-business-data-priority-20260908.csv`

Verified priority:
- Product 140226, Trinox Organic.
- GSC current analysis window: 31 impressions, 1 click, avg position ~8.45 across `کود ترینوکس الی` and `ترینوکس آلی`.
- Product data previously verified: price missing, SKU missing.
- SEO mismatch: old title promises `قیمت` while real Woo price is blank.
- Action: Business owner must supply real SKU/price. Until then, next safe SEO write must remove price-promise language; never invent values.

### 6) Seller / Schema / Entity consistency QA — PARTIAL, SCHEMA READBACK BLOCKED
Confirmed visible entity contradiction:
- Seller: `فروشگاه اینترنتی باران`.
- Shipping/site/footer: `کشاورز بیست`.
- Public text parser does not expose the Product/Offer JSON-LD seller field.
- WPVibe is capped, so structured seller readback could not be re-run.
- Severity remains P0/P1 because visible commerce identity is contradictory.
- Do not claim structured seller is clean until Product/Offer JSON-LD is read back.

### 7) Demand expansion beyond current GSC — DONE
Created:
`data/k21-irrigation-demand-expansion-20260908.csv`

Includes:
- generic and exact saddle-63 language;
- Vispar ball/butterfly family language;
- 63 mm / 2-inch valve synonyms;
- competitor variant ladders marked as market demand, not as Keshavarz20 inventory;
- explicit inventory-gap checks for competitor sizes that are not verified in Keshavarz20.

Competitor gap confirmed:
- competitors are strong at wide size/variant ladders;
- Keshavarz20 should win on selector, compatibility, connection type, exact-SKU ownership, and complete-basket logic rather than copying large price tables.

### 8) 63 mm internal ownership verification — DONE / NO-OP
- Live ball-valve category visibly contains the correct Vispar 2-inch / 63 mm product as a distinct product from the 2.5-inch / 75 mm product.
- Previous live selector/category readbacks already linked exact 63 mm owner paths.
- Therefore no new title rewrite was justified today.
- GSC historical window can still show old 75 mm misrouting for `شیر ۲ اینچ پلی اتیلن`; measure after recrawl rather than churn the page again.

### 9) 63 mm complete-basket compatibility graph — DONE
Created:
`data/k21-compatibility-map-63mm-20260908.json`

The graph records verified IDs/SKUs for:
- 63 mm saddles with 1/2, 3/4, 1 inch, 2 inch and same-size 63 outlets;
- Vispar 2-inch / 63 mm ball valves with polymeric and metal handles;
- confirmed Abafarin 63 mm valve connection variants;
- 2-inch / 63 mm metal hose-tail;
- owner category IDs and explicit prohibited inferences.

Important rule encoded: same nominal size does not prove direct connection compatibility.

### 10) Fertilizer tank intent ownership — DONE SPEC / LIVE WRITE HOLD
Created:
`reports/k21-fertilizer-tank-intent-owner-20260908.md`

Current GSC evidence:
- 100 L exact price query: 47 impressions, 4 clicks, CTR 8.51%, avg position 4.06.
- 200 L exact price query: 41 impressions, 5 clicks, CTR 12.2%, avg position 5.02.
- Generic `تانک کود` and `تانک کود کشاورزی` split between the two exact products.

Decision:
- exact 100 L → product 140406;
- exact 200 L → product 140407;
- generic tank intent → one useful comparison/selector layer;
- do not create or claim 60/90 L inventory merely because those queries appear.

Live WordPress creation is HOLD while WPVibe is capped and Bridge remains stale.

## Files / commits created in this execution

- `data/k21-compatibility-map-63mm-20260908.json` — commit `8cccca058f8f96166a9a0f0859209a2beecdcfc5`
- `data/k21-gsc-business-data-priority-20260908.csv` — commit `5b0a07326c9edff21a81e5ee81852745727ce5d0`
- `data/k21-irrigation-demand-expansion-20260908.csv` — commit `9c8aa0fd294f493bbcf3d19a4d4a9b5ecf1f946b`
- `reports/k21-vispar-term788-yoast-fix-spec-20260908.md` — commit `9ac37cc1facc8f2c6c61587ea45f32a05c1fede8`
- `reports/k21-fertilizer-tank-intent-owner-20260908.md` — commit `0cb9d2de9d609574237845b72212a9c269d56096`

## Next dependencies

1. When a safe WordPress write path is available, fix Vispar term 788 Yoast meta first and read back indexable/public head.
2. Then solve vendor seller identity with one canary product/category before broad application.
3. Only after seller/entity consistency is clean, publish the generic fertilizer-tank comparison layer.
4. Continue harvesting GSC position 3–10 opportunities without rewriting healthy exact-size pages.
