# Query Ownership Batch04 — Ethephon / اتفون product gap

Date: 2026-09-13
Site: https://keshavarz20.com

## Evidence

Search Console 90d and 28d show article `142587` as the clear owner for educational queries around `اتفون` / `اتفن`.

Examples, 90d:
- `اتفون`: 370 impressions, 20 clicks, avg position 2.2973
- `سم اتفون برای گوجه فرنگی`: 158 impressions, 12 clicks, avg position 1.4873
- `قیمت سم اتفون`: 110 impressions, 2 clicks, avg position 2.8909
- `قیمت اتفون`: 18 impressions, 0 clicks, avg position 6.1111
- `قیمت اتفن`: 2 impressions, 0 clicks, avg position 9.5

Fresh 28d examples:
- `اتفون`: 170 impressions, 13 clicks, avg position 2.5294
- `سم اتفون`: 21 impressions, 8 clicks, avg position 2.3333
- `قیمت سم اتفون`: 65 impressions, 1 click, avg position 3.1846
- `قیمت اتفون`: 13 impressions, 0 clicks, avg position 5.8462

## Product inventory check

WooCommerce product search returned no products for:
- `اتفون`
- `اتفن`

A direct product-table/content search also returned zero product rows matching:
- اتفون
- اتفن
- اترل
- ethephon

Therefore there is no real purchasable product page that can safely own the price-intent query.

## Current article

Post ID `142587`
Visible title:
`اتفون چیست؟ کاربرد، زمان مصرف، عوارض و مصرف در گوجه‌فرنگی`

SEO title:
`اتفون چیست؟ طریقه مصرف در گوجه‌فرنگی، زمان مصرف و عوارض`

SEO description:
`اتفون چیست و چه کاربردی دارد؟ بررسی مصرف اتفون در گوجه‌فرنگی، زمان استفاده، عوارض، خطرات، نکات ایمنی و تفاوت اتفون با اتیلن.`

Public REST confirms:
- publish
- index/follow
- self-canonical
- Article/WebPage schema

## Decision

`PRODUCT_GAP_NO_WRITE`

Do not turn the educational article into a fake sales page and do not invent a product/price. If a verified Ethephon product is later added to WooCommerce, create/optimize the exact product page and then re-evaluate ownership of `قیمت اتفون` / `قیمت سم اتفون` while preserving the article for informational intent.

No live write was performed in this batch.

## Next unfinished action

Proceed to Product Data Integrity: quantify published products missing SKU, price and stock-source data using aggregate live WordPress evidence before opening per-product remediation work.