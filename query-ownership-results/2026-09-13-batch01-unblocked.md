# Query Ownership Batch01 — verified unblock

Date: 2026-09-13
Site: https://keshavarz20.com
Scope: QO-01 / QO-02 / QO-03 only

## Safety / execution notes

- Existing self-hosted read-only run `34720104297` is still `queued`; it was not cancelled, rerun, or duplicated.
- The stuck Runner path was bypassed only for the required live reads/writes by using the connected WordPress route and the same `keshavarz20-ops/v2/execute` Bridge contract.
- No product price, stock, SKU, slug, status, category membership, tag membership, or draft status was changed.
- The earlier experimental Yoast primary-category meta on product `135323` was successfully rolled back before this batch.

## QO-01 — کمربند پلی‌اتیلن ۶۳

### Evidence

- Family category: term ID `752`, `کمربند انشعاب پلی اتیلن`, slug `polyethylene-saddle-clamp`, 30 products.
- Exact competing published products confirmed:
  - `140610` — 63 × 2 inch — SKU `11406320000-1`
  - `140595` — 63 × 1/2 inch — SKU `11406301200-1`
- Both products are members of category `752`.
- Legacy product tag `1777` = `قیمت کمربند پلی اتیلن 63` is present on both products; product-tag archives are globally noindex from the prior verified tag-governance stage.
- Category description already explains that “کمربند ۶۳” alone is ambiguous and requires both main-pipe diameter and outlet size.
- Search Console baseline, last 7 days including today: query `قیمت کمربند پلی اتیلن 63` was still surfacing product `140610` with 9 impressions, 0 clicks, average position 8.4444; the category was not yet the visible owner for that exact query.

### Minimal action applied

Only the Yoast title and meta description of category `752` were changed through the Bridge.

Before title:
`خرید کمربند انشعاب پلی‌اتیلن | کمربند لوله آبیاری | کشاورز بیست`

After title:
`خرید کمربند انشعاب پلی‌اتیلن | سایز ۶۳ و سایر سایزها | کشاورز بیست`

Before meta:
`خرید کمربند انشعاب پلی‌اتیلن برای گرفتن انشعاب از لوله اصلی آبیاری، مناسب باغ، مزرعه، گلخانه و سیستم‌های انتقال آب کشاورزی.`

After meta:
`خرید کمربند انشعاب پلی‌اتیلن ۶۳ و سایر سایزها؛ برای انتخاب درست، قطر لوله اصلی و سایز خروجی را جداگانه مشخص کنید.`

Focus keyphrase remained unchanged:
`خرید کمربند انشعاب پلی اتیلن`

### Verification

- Bridge apply returned `ok=true` with unchanged term ID, taxonomy, name, slug, parent, description, count, URL, and focus keyphrase.
- Bridge inspect readback returned the new title/meta.
- Yoast Indexable initially remained stale, proving this was not only a page-cache issue.
- A normal WordPress term update using the existing name was issued only to fire standard WordPress/Yoast update hooks; the client reported a non-JSON response, so the command was not retried.
- Readback proved that the hook did execute: Yoast Indexable for term `752` updated at `2026-09-12 22:21:35` and contained the new title/meta.
- Public HTML then rendered the new title/meta.
- Public robots remained `index, follow`.
- Canonical remained self-referential to the existing category URL.

Decision: `ACTION_APPLIED_AND_PUBLICLY_VERIFIED`

## QO-02 — قیمت محصولات سبز گل / XGreen

### Evidence

- Family category: term ID `846`, `ایکس گرین (XGreen)`, parent `802`, 76 products.
- Exact Search Console product candidate: product `140718`, `کود مایع سیلیکات ۷۰ ایکس گرین آمریکا 1 لیتری (Silicate XGreen)`, publish, SKU `K20-140718`, member of category `846`.
- Official Sabzgol XGreen catalog verifies the entity relationship: Sabzgol is the exclusive representative for XGreen products in Iran. Therefore the query containing `سبز گل` is not treated as an automatic entity mismatch.
- Category title: `خرید محصولات ایکس گرین XGreen | کود و نهاده کشاورزی | کشاورز بیست`.
- Category meta: `خرید و استعلام محصولات ایکس گرین XGreen برای تغذیه، تقویت رشد و مدیریت بهتر گیاه در باغ، مزرعه و گلخانه از کشاورز بیست.`
- Yoast category indexable is indexable and was updated recently at `2026-09-12 09:55:24`.
- Search Console last 7 days including today for `قیمت محصولات سبز گل`:
  - category `846`: 4 impressions, 0 clicks, avg position 5.5
  - product `140718`: 3 impressions, 0 clicks, avg position 4.0
- Legacy malformed multi-keyword product tags were observed on some older XGreen products; they are taxonomy-cleanup evidence, not part of this live Query Ownership write.

Decision: `WAIT_AND_MEASURE`
Reason: the category is already relevant, indexable, commercially appropriate, and was updated very recently. Another same-day rewrite would create churn without enough evidence.

## QO-03 — شیر پروانه‌ای پلیمری

### Evidence

- Family category: term ID `763`, `شیر پروانه‌ای پلیمری`, parent `757`, 6 products.
- Confirmed published family products:
  - `135337` — 3 inch / 90 mm — SKU `430300900`
  - `135339` — 4 inch / 110 mm — SKU `430301000`
  - `135341` — 5 inch / 125 mm — SKU `430301200`
  - `135343` — 6 inch / 160 mm — SKU `430301600`
- All four are members of category `763`.
- Category content already states the family intent, distinguishes butterfly valves from ball valves, lists the size family, and links the compatibility selector.
- Category title: `خرید شیر پروانه‌ای پلیمری | شیر کنترل جریان آبیاری | کشاورز بیست`.
- Category meta: `خرید شیر پروانه‌ای پلیمری برای کنترل جریان آب در مسیرهای اصلی و سیستم‌های آبیاری کشاورزی، باغ، مزرعه و گلخانه.`
- Category is indexable and self-canonical.
- Product pages are size-specific and link back into the category hierarchy.
- Yoast category indexable was updated at `2026-09-12 21:47:38`, only hours before this verification.
- Search Console last 7 days including today still showed only very small generic-query signals on a size-specific product (1 impression for `شیر پروانه ای پلیمری`, position 12; 1 impression for `قیمت شیر پروانه ای پلیمری`, position 4).

Decision: `WAIT_AND_MEASURE`
Reason: architecture and metadata are already correct and the category was updated only hours ago. Rewriting again now would be unsupported churn.

## Batch01 result

- QO-01: minimal ownership-strengthening action applied and publicly verified.
- QO-02: entity relationship verified; no write; measure after the recent category update.
- QO-03: family architecture verified; no write; measure after the very recent category update.
- No duplicate Runner job was created.
- Existing queued Runner run remains useful as independent read-only evidence if/when the self-hosted runner resumes.

## Next unfinished action

Start Query Ownership Batch02 from fresh Search Console commercial queries, excluding every cluster already completed or placed into a measurement window above. Prioritize queries with multiple competing indexable URLs, commercial intent, impressions, and average positions roughly 3–20. Do not reopen QO-01/QO-02/QO-03 until new post-change Search Console evidence exists.
