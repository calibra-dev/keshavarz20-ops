# Keshavarz20 Query Ownership Batch02

Date: 2026-09-13
Mode: evidence-first, no-repeat

## QO-04 — K60

Fresh Search Console evidence shows two distinct products can surface for K60-related queries:

- Product `140856`: `کود پودری پتاسیم محلول K60 ایکس گرین ۱ کیلوگرمی (K60 XGreen)` — published.
- Product `141003`: `کود مایع پتاسیم 1 لیتری اولترا کا 60 روم هلند (Ultra K60 Room)` — published.

The XGreen product owns the broader/powder/brand-style K60 query family and currently receives the bulk of K60 visibility, including `قیمت کود k60`, `کود k60`, `کود k60 پودری`, `زمان مصرف کود k60`, and related informational queries.

The ROOM product is a genuinely different liquid K60 product and currently performs better for the specific query `کود مایع k60`.

A separate XGreen 12-pack product `141850` exists as Draft and remains untouched. Product `140790` is NK60, a different formulation/name, and is not to be conflated with K60.

### Decision

`LEGITIMATE_INTENT_SPLIT / NO_WRITE`

Do not redirect, canonicalize, merge, or rename either live product merely because both contain K60. Keep XGreen K60 and Ultra K60 ROOM distinct. Product titles and Yoast titles are already sufficiently specific to brand/form and package.

## QO-05 — اتفون

Fresh Search Console shows the existing Ethephon article performs strongly for informational and some commercial-language queries, including `اتفون`, `سم اتفون`, application questions, and `قیمت سم اتفون`.

A live all-status product search across product title, content, excerpt, tags and term names returned zero products containing `اتفون`.

### Decision

`MISSING_PRODUCT_OR_CATALOGUE_GAP / NO_WRITE`

Do not invent a product, price, stock state, brand, concentration, or SKU. Do not convert the article into a pseudo-product page. If the business actually sells Ethephon, the next step requires a real source product/package/label/price record before creating a commercial page.

## Commercial-price duplicate check

A fresh Search Console scan of price-intent queries with at least 5 impressions found no new material multi-URL commercial conflict beyond already-closed scopes such as:

- کمربند پلی اتیلن 63 (Batch01)
- شیر پروانه‌ای پلیمری (Batch01)
- لوله پلی اتیلن 90 mm / 16 atm missing-product gap (previously established)

Exact product price queries for fertilizer tanks, K60, valve sizes and other products currently map to plausible product owners and were not modified.

## Batch02 final state

- QO-04: COMPLETE — legitimate product split, no write
- QO-05: COMPLETE — catalogue gap, no fabricated product
- WordPress writes: none
- Drafts published: none
- Commerce fields changed: none

## Next unfinished action

Move to Product Data Integrity / Missing Price-SKU Source Backlog. First reuse existing GitHub snapshots/evidence; do not start a redundant full-site scan if a current consolidated audit already exists. If coverage is incomplete, prepare one read-only aggregate scan through Runner/Bridge and use WPVibe only for narrowly scoped gaps while the self-hosted runner remains unavailable.
