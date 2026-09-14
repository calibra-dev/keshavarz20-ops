# P-CACHE-02 — Global No-Cache Setter Trace

Date: 2026-09-15 (Europe/Amsterdam project session; evidence collected 2026-09-14 UTC)
Site: https://keshavarz20.com

## Status

ROOT-CAUSE CANDIDATE ISOLATED / NO PRODUCTION CACHE OVERRIDE APPLIED / NOT CLOSED

## Baseline evidence

Source workflow: `Keshavarz20 P0 Cache TTFB Diagnosis`
Run: `34890784867`
Head SHA: `6eea6b1b7c845dc7623c763751d4e566176f0eee`
Artifact ID: `10366764775`
Artifact digest: `sha256:0391f615ef10613544f82324d9e708c934f80de5a63ced614897e1eb3be76d22`

Direct-origin clean-request median TTFB:

- Home: ~6.45 s — no LiteSpeed HIT, no Set-Cookie
- Shop control: ~0.21 s — LiteSpeed HIT
- Non-commerce page `/irrigation-pipe-size-selector/`: ~4.22 s — no LiteSpeed HIT, no Set-Cookie
- Product K60: ~4.44 s — no LiteSpeed HIT, Set-Cookie present
- XGreen category: ~4.47 s — no LiteSpeed HIT, no Set-Cookie
- Cart: ~3.08 s — correctly private/no-cache
- Checkout: ~5.44 s — correctly private/no-cache
- My Account: ~4.65 s — correctly private/no-cache/no-store

The exact `/shop/` control is cached only because active Code Snippet #8 (`K20 - LiteSpeed Shop Public Cache`) narrowly filters `litespeed_const_DONOTCACHEPAGE` to false for guest GET requests to the exact shop path. This proves that the LiteSpeed server page-cache engine is functioning and that bypassing the native no-cache constant changes the outcome.

## Ruled out / materially reduced

### LiteSpeed configuration exclusions

Live read-only option inspection shows:

- `litespeed.conf.cache = 1`
- public/front-page TTL = 604800
- URI/category/tag/cookie/query-string/user-agent/role cache exclusion lists are empty
- force-cache URI lists are empty
- guest mode is disabled
- LiteSpeed debug is currently disabled

This does not support a configuration-exclusion explanation for the global public-page bypass.

### Active Code Snippets

There are 23 active snippets. A direct query for active snippet source containing any of:

- `DONOTCACHEPAGE`
- `nocache_headers`
- `litespeed_control_set_nocache`
- `set_nocache_constants`
- `litespeed_const`

returns only snippet #8, which is the existing narrow Shop override. No active snippet was found that globally sets no-cache.

### Theme

A previous full theme-source scan across the active IranKala theme found no `DONOTCACHEPAGE`, LiteSpeed no-cache call, or `nocache_headers` source. This is retained as negative evidence and was not repeated.

### WooCommerce page cache helper as sole global cause

Exact WooCommerce 11.0.1 source shows `WC_Cache_Helper::prevent_caching()` sets no-cache only after checking the Cart, Checkout and My Account page IDs. Live IDs are Cart=10, Checkout=11, My Account=12, Shop=9 and Front Page=644, so there is no page-ID collision. WooCommerce remains relevant for intentionally dynamic pages but is not sufficient to explain Home + normal Page + Category.

## Highest-confidence current candidate: DIGITS

Live site facts:

- Active plugin: `DIGITS: WordPress Mobile Number Signup and Login` version 9.2.
- Update 9.2.1 is available, but no update has been applied as part of this performance diagnosis.
- DIGITS frontend assets (`digits-login-style`, `digits-style`, `digits-login-style-rtl`) are present on the non-commerce test page, so DIGITS is globally participating in the guest frontend request.
- `digits_optimizer_settings` currently has `enabled=0`; configured exceptions are `/checkout/`, `/my-account/`, `/my-account/edit-account`.
- Guest checkout phone verification = 0; billing phone verification = 0; WooCommerce billing phone enhancement = 1.
- No DIGITS-named option matching cache/nocache/no_cache exists.

External compatibility evidence current on 2026-09-15: WP Rocket's incompatibility knowledge base explicitly lists `DIGITS: WordPress Mobile Number Signup and Login` under plugins that set the native WordPress `DONOTCACHEPAGE` constant to TRUE. The vendor's current changelog also records repeated cache/session handling work, including better cache handling in forms and nonce/cache fixes in the 9.1 line.

This combination makes DIGITS the leading source of the global constant on this site. However, because the installed premium plugin PHP source is not available through the guarded GitHub gateway and the existing generic filesystem read route is broken, the exact DIGITS class/function/hook line has not been directly read from the installed 9.2 package.

## Why no production fix was applied yet

The guarded Keshavarz20 gateway deliberately exposes no plugin-management or arbitrary-code action. The site bridge health endpoint also reports `plugin_management=false` and `arbitrary_code=false`.

The following potentially causal tests are therefore intentionally NOT used:

- disabling DIGITS on production
- activating diagnostic PHP snippets #6 or #7
- adding a new runtime PHP tracer
- globally forcing `litespeed_const_DONOTCACHEPAGE` to false
- globally enabling Force Cache
- mass-deactivating plugins
- blindly updating LiteSpeed, WooCommerce or DIGITS

These would either cross the project's hard guard or could cache authentication/checkout state unsafely.

## Required next action

Use the owning plugin's documented cache/performance control, or obtain an exact source-level/maintainer-supported condition showing where DIGITS sets `DONOTCACHEPAGE`. The preferred remediation must stop the global cache veto only on cache-safe guest public pages while retaining no-cache behavior for authentication, Cart, Checkout, My Account, OTP/session, AJAX and stateful requests.

After ONE narrowly scoped remediation:

1. Purge LiteSpeed cache.
2. Re-run the same direct-origin matrix once.
3. Require MISS -> HIT behavior for Home, normal Page, Product and Category.
4. Require Cart/Checkout/My Account to remain private/no-cache.
5. Validate DIGITS login/OTP/modal and WooCommerce add-to-cart/AJAX/account flows.
6. Compare TTFB before/after and rollback immediately on any state leakage or auth breakage.

## Acceptance criteria

Do not mark CLOSED until all are true:

- Home guest public requests become cacheable and subsequent clean request is HIT.
- Normal non-commerce page becomes HIT.
- Product guest page becomes HIT without leaking per-user state.
- Category guest page becomes HIT.
- Shop remains HIT.
- Cart, Checkout and My Account remain private/no-cache.
- DIGITS login/OTP functionality works on cached public pages.
- WooCommerce cart/account/session flows remain correct.
- Direct-origin cached TTFB is preferably <500 ms for the tested public pages.
- Evidence is stored with run IDs/artifacts and rollback path.
