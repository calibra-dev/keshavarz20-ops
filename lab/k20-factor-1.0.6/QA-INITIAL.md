# K20 Factor 1.0.6 — Git/Lab QA

Date: 2026-10-19
Artifact SHA-256: `5a64a8bec6c663e39762f728a9adad45bb91aedf71bb02818a564cea3bf76322`
QA branch: `lab/k20-factor-1.0.6-qa-20261019`
Verdict: **NOT READY FOR COMMERCIAL SALE**

## Executed
- ZIP integrity: PASS
- PHP syntax: 22/22 PASS
- JavaScript syntax: 4/4 PASS
- Version/header/readme/POT consistency: PASS
- REST permission-callback static audit: PASS
- Crypto/tamper smoke: PASS
- Customer privacy smoke: FAIL (admin/staff PII exposure)
- Mark-paid fault injection: FAIL (partial state persists)
- Draft reminder smoke: FAIL (draft can send reminder)
- UTF-8 length fallback smoke without mbstring: FAIL
- Persian-digit phone normalization smoke: FAIL
- Huge finite price smoke: FAIL

## Confirmed defects
1. HIGH — Customer lookup uses unrestricted WordPress users and can expose staff/admin contact/address/national-ID data.
2. HIGH — “Save without delivery” draft can later send SMS reminder and payment link.
3. HIGH — Manual mark-paid saves transaction/meta before payment_complete(); exception leaves inconsistent partial state.
4. HIGH — UTF-8 text length falls back to byte strlen() when mbstring is missing.
5. HIGH — Persian/Arabic-Indic phone digits are stripped instead of normalized to ASCII.
6. HIGH — Finite but commercially impossible prices/quantities (e.g. 1e100) are accepted.
7. MEDIUM — Public rate limiter is non-atomic and token-global.
8. MEDIUM — Variable-product search checks only first 8 variations for partial matches.
9. MEDIUM — Server-side i18n incomplete; many PHP-originated Persian runtime strings are not in WP translation calls.
10. MEDIUM/LOW — 9–10px text and honeypot semantics need real accessibility verification.
11. MEDIUM — No separate reproducible source CI/test bundle proving WP/Woo/HPOS/QIT matrices.
12. LOW/MEDIUM — Commercial packaging needs LICENSE/COPYING and independent product/vendor metadata.

## Not run
Docker/MySQL/MariaDB were unavailable in the execution lab, so these are NOT PASS:
- real WordPress activation matrix
- WordPress 6.7–7.1
- PHP 8.3 exact runtime
- WooCommerce 8.2–11.x
- HPOS vs legacy live CRUD
- dbDelta/migrations
- Action Scheduler/WP-Cron
- real payment gateway callback/race
- real SMS/WhatsApp/webhook/email providers
- stock concurrency
- live Playwright/axe browser suite
- WordPress Plugin Check
- WooCommerce QIT
- multi-host/load/marketplace certification

## Git evidence boundary
The branch is isolated and main was not modified. The exact binary ZIP could not be fully uploaded through the text-oriented GitHub connector during this run; incomplete staging chunks were deleted. Therefore this report does not claim GitHub Actions executed the exact ZIP.
