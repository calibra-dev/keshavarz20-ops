# Keshavarz20 Compatibility + Vispar Brand Sprint — 2026-09-08

## Scope
Continue the Tool/Calculator → Decision Guide → Category Owner → SKU → Complementary Items model without repeating prior completed work.

## GSC evidence used
Window: 2026-08-12 through 2026-09-08.

Key signals:
- `شیر ویسپار`: 0 clicks / 53 impressions / CTR 0 / avg position 2.3585 — currently landing on one 1-inch Vispar ball-valve SKU, which is too narrow for the broad brand intent.
- `شیر توپی پلیمری ویسپار`: 0 / 6 / pos 2.33.
- `شیر توپی ویسپار`: split between multiple SKUs, including 1-inch and 2.5-inch pages.
- `قیمت شیر پروانه ای ویسپار`: 1 / 13 / pos 4 on the 5-inch/125mm butterfly valve.
- Saddle-family generic 63 queries remain split across distinct outlet-size SKUs.

## Live writes completed

### 1. New compatibility / shopping selector — DONE
Page ID: 144239
URL: https://keshavarz20.com/irrigation-fittings-compatibility-selector/
Title: راهنمای سازگاری و سبد اتصالات آبیاری | کمربند، شیر و لی‌فلت

The tool maps:
- line type: polyethylene vs layflat
- main size: 63 / 75 / 90 / 110 mm
- task: branch / valve / hose / layflat-to-tape / layflat end
- outlet size or valve type where relevant

It returns only explicitly mapped live WooCommerce products. It does not store or fabricate prices, pressure, flow, material, or compatibility claims.

A malformed encoded URL token `%d8%af8` was detected in the page body. A dry-run showed exactly one occurrence. It was fixed surgically using the WPVibe content-edit endpoint. Final SQL readback: malformed token = 0 (PASS).

Custom Yoast post meta description was written successfully and cache was auto-purged.

### 2. Category 752 — Saddle clamp — DONE
Rewritten around main-pipe diameter × outlet size and linked directly to the compatibility selector.
Specific 63mm-family examples were retained as separate intents; generic `کمربند 63` is not forced onto one outlet-size SKU.
Readback selector-link: PASS.

### 3. Category 757 — Polyethylene/polymeric valves — DONE
Rewritten as the generic valve-family owner.
Links to compatibility selector, ball-valve family, butterfly-valve family.
Explicitly states that the market phrase `شیر پلی‌اتیلن` is not automatically a material claim about a specific SKU.
Readback: PASS.

### 4. Category 762 — Polymeric ball valves — DONE
Rewritten to separate size and handle type and to point generic Vispar/ball-valve users to the selector and Vispar brand hub.
Key routing: 63/2-inch, 75/2.5-inch, 90/3-inch, 110/4-inch remain distinct.
Readback selector-link: PASS.

### 5. Category 763 — Polymeric butterfly valves — DONE
Rewritten as an independent family from ball valves.
Current live Vispar products in this family include 90/3-inch, 110/4-inch, 125/5-inch and 160/6-inch SKUs.
Linked to selector and Vispar brand hub.
Readback: PASS.

### 6. Category 764 — Hose barbs and connectors — DONE
Connected to the compatibility selector for 63 / 75 / 90 / 110mm hose-barb selection.
Makes clear that same nominal size alone does not prove final connection compatibility.
Readback selector-link: PASS.

### 7. Category 768 — Layflat / reinforced hose — DONE
Connected to both layflat calculator and compatibility selector.
Maps the full basket concept: route length, roll count, branch connection, tape connection, hose barb, end closure and filtration.
Readback: PASS.

### 8. Vispar product_brand 788 visible entity hub — DONE
Term name normalized to `ویسپار (Vispar)` without changing slug.
Visible description rewritten from old keyword-stuffed historical copy to a concise decision hub supported by current Vispar public/official channel statements and current WooCommerce inventory.
Direct links added to:
- compatibility selector
- ball-valve family
- butterfly-valve family
- parent valve family

`فروشگاه باران` was removed from the visible term description.
SQL visible-description readback: PASS.

## External research used
Vispar's current public official channel identifies Vispar / Paya Baspar Arya as an irrigation-equipment producer and references pipes, fittings and UPVC/polymeric valves. Competitor pages were used only to understand market language and range presentation; competitor technical claims were not copied into Keshavarz20 product data.

## Final database QA
- Page 144239 malformed URL marker: PASS (zero occurrences).
- Category 752 selector link: PASS.
- Category 757 selector link: PASS.
- Category 762 selector link: PASS.
- Category 763 selector link: PASS.
- Category 764 selector link: PASS.
- Category 768 selector link: PASS.
- product_brand 788 visible description contains no `فروشگاه باران`: PASS.

## Remaining blocker — NOT DONE
Yoast taxonomy metadata for product_brand term 788 is stale even after the visible term description was cleaned.

Current Yoast indexable:
- object type: term
- subtype: product_brand
- object_id: 788
- indexable id: 3829
- stale description still contains `فروشگاه باران` and historical keyword stuffing.

Rollback snapshot of `wpseo_taxonomy_meta > product_brand > 788` was captured before attempting any repair.

Direct `option patch update wpseo_taxonomy_meta ...` was previously rejected by Yoast/pre_update_option and must NOT be retried.
Yoast Abilities API exposes no writable taxonomy-meta ability.
`eval` is blocked by WPVibe and must NOT be retried.

Planned safe repair is one-time and term-scoped:
1. Use `WPSEO_Taxonomy_Meta::get_term_meta()` to load the full existing metadata array.
2. Replace only `wpseo_title`, `wpseo_desc`, `wpseo_focuskw`, `wpseo_keywordsynonyms` for term 788.
3. Save with `WPSEO_Taxonomy_Meta::set_values()` using the complete preserved array.
4. Rebuild/delete-and-recreate only term 788's stale indexable, then verify frontend Yoast head.
5. Deactivate/delete the one-time repair snippet after successful readback.

The attempted creation of this one-time repair snippet did NOT execute because the WPVibe account hit its rolling fair-use limit before the request ran. Therefore the Yoast meta repair must remain explicitly NOT DONE.

## Proposed target Yoast values (not yet written)
Title:
`خرید محصولات ویسپار Vispar | شیرآلات و اتصالات آبیاری | کشاورز بیست`

Description:
`خرید و بررسی محصولات ویسپار Vispar در کشاورز بیست؛ شیر توپی و پروانه‌ای، اتصالات و تجهیزات آبیاری را بر اساس نوع محصول، سایز و مشخصات همان مدل مقایسه کنید.`

Focus keyphrase:
`محصولات ویسپار`

## Next exact action
When authenticated WordPress write capacity is available, execute only the scoped Yoast term-788 repair above, trigger/read the Vispar public page, confirm its title/meta no longer contains `فروشگاه باران`, then proceed to the next GSC ownership cluster. Do not repeat the compatibility page or category rewrites in this report.