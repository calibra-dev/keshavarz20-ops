# K21 Seller + Vispar Bridge Extension — 2026-09-08

## Root cause in current ops capability
The installed Keshavarz20 Content Ops Bridge v1.0.0 exposes `post`, `page`, `product`, `attachment`, `post_category`, `post_tag`, `product_category`, `product_tag`, `nav_menu`, and `site_setting`. It does **not** expose `product_brand` or seller/user identity operations. A live probe against `product_brand` term 788 returned `k20_invalid_resource`.

## Prepared surgical extension
A local v1.1.0 package was built from the original 1.0.0 source and syntax/integrity tested. It adds only:
- `product_brand` through the existing controlled taxonomy handler;
- `seller_identity` full published-product author audit;
- `seller_identity` normalization restricted to the exact public seller name `کشاورز بیست`.

The extension explicitly does **not** change `user_login`, `user_nicename`, product brands, product slugs, or product authorship. It scans user identity metadata only for Baran/store-name remnants and uses serialization-safe replacements for the exact legacy phrases.

Local package SHA256: `bfd26f6fcef9a5202c7946874378c79e908f9a199333b05456918689681e730b`.

## Deployment rule
Do not deploy this extension blindly. First use direct WP-CLI/database read access after the WPVibe rolling cap resets to identify the exact seller source (`display_name`, first/last name, nickname, seller/store profile meta, or cache). If the existing user identity is already canonical and only page cache is stale, purge/rebuild cache instead of installing the extension.

## Acceptance criteria
1. Canary product 135323 renders seller `کشاورز بیست` and not `فروشگاه اینترنتی باران`.
2. Published-product audit shows only the canonical seller identity.
3. Real product/manufacturer brands remain unchanged.
4. Vispar term 788 Yoast title/meta no longer contains Baran and canonical/indexability are preserved.
