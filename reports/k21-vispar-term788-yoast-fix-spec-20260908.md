# K21 Vispar term 788 — targeted Yoast stale-meta fix

Date: 2026-09-08
Status: BLOCKED from live execution only by WPVibe rolling fair-use cap; implementation path verified against Yoast source.

## Scope

Only taxonomy `product_brand`, term ID `788` (`ویسپار (Vispar)`).

Do not overwrite the entire `wpseo_taxonomy_meta` option. Do not change slug, canonical, robots, term ID, product assignments, or URLs.

## Verified current problem

- Visible term description has already been cleaned and no longer contains `فروشگاه باران`.
- Yoast taxonomy meta / indexable ID 3829 still contains the legacy keyword-stuffed description and `فروشگاه باران`.
- Current public title remains `ویسپار (vispar) - کشاورز بیست`.
- The legacy Yoast focus keyword is a long keyword-stuffed list.

## Verified Yoast API

Yoast's `WPSEO_Taxonomy_Meta::set_values()` signature is:

```php
WPSEO_Taxonomy_Meta::set_values( $term_id, $taxonomy, array $meta_values );
```

So the safe write is term-scoped, not a global option replacement.

## Desired values

```php
WPSEO_Taxonomy_Meta::set_values(
    788,
    'product_brand',
    [
        'wpseo_title'   => 'ویسپار (Vispar) | شیرآلات و اتصالات آبیاری | کشاورز بیست',
        'wpseo_desc'    => 'محصولات ویسپار در کشاورز بیست؛ بررسی شیر توپی، شیر پروانه‌ای و اتصالات آبیاری بر اساس نوع، سایز و مدل واقعی هر محصول پیش از خرید.',
        'wpseo_focuskw' => 'محصولات ویسپار',
        'wpseo_keywordsynonyms' => '["شیر ویسپار","شیر توپی ویسپار","شیر پروانه‌ای ویسپار","اتصالات ویسپار"]'
    ]
);
```

Do not set canonical or robots in this operation; preserve their existing values.

## Reindex / readback acceptance

After the term-scoped meta write:

1. Run Yoast's supported indexation/reindex path from the Local Bridge / WP-CLI environment.
2. Purge relevant page/object cache.
3. Read public brand URL and Yoast output.
4. PASS only if:
   - title contains `ویسپار (Vispar)` and `کشاورز بیست`;
   - meta description contains no `فروشگاه باران`;
   - meta description contains no legacy keyword-stuffed list;
   - canonical stays the existing Vispar brand URL;
   - robots remain index/follow;
   - visible term description remains unchanged;
   - no other taxonomy term is modified.

## Rollback snapshot

The pre-fix taxonomy meta snapshot was captured in the previous live sprint. Restore only term 788 values if rollback is required; never restore/replace the full taxonomy option.

## Why this is P1

GSC shows `شیر ویسپار` with 53 impressions, 0 clicks, and average position ~2.36 in the current analysis window. Brand-family intent should be served by the Vispar brand/family layer rather than stale metadata or one small SKU.
