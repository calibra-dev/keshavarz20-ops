# P-CWV-01 — Mobile Performance / Core Web Vitals Execution Report

Date: 2026-09-14
Site: https://keshavarz20.com
Method: Mobile Lighthouse 12.2.1, three runs per reference page, median used. Self-hosted runner traffic is behind `127.0.0.1:10808`, so curl timing is treated as runner-observed and not a clean origin-only measurement.

## Baseline

| Page | Perf | FCP | LCP | CLS | TBT | Speed Index | LH server response | Transfer/byte weight |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Home | 24 | 4411 ms | 10890 ms | 0.128 | 2084 ms | 16576 ms | 6127 ms median | 2930241 bytes median / ~3033 KiB diagnostic |
| Product K60 XGreen | 36 | 2294 ms | 7956 ms | 0.212 | 705 ms | 11597 ms | 4734 ms | 1367049 bytes |
| Category XGreen | 67 | 2357 ms | 2654 ms | 0.069 | 650 ms | 11030 ms | 4664 ms | 1057029 bytes |

### Stable diagnostics

Home:
- Root document diagnostic around 6.65 s in representative run.
- Modern image format potential savings ~1624 KiB.
- Main-thread work ~12.8 s.
- JS bootup ~3.1 s.
- Unused JS ~72 KiB; unused CSS ~36 KiB.
- ~3.0 MiB total page weight.
- WordPress page audit separately observed extremely high rendered image count and large HTML payload; homepage Elementor data contains many product-slider widgets.

Product K60:
- Root document diagnostic ~4.73 s.
- Modern-image potential savings ~435 KiB.
- Responsive-image potential savings ~50 KiB.
- Main-thread work ~7.1 s.
- JS bootup ~1.9 s.
- Unused JS ~71 KiB; unused CSS ~70 KiB.
- Primary product image was already eager, `fetchpriority=high`, explicit 600x600, and had srcset.
- WooCommerce gallery parent was emitted with inline `opacity:0` and waited for gallery JS before becoming visible.

Category XGreen:
- LCP is comparatively close to the good threshold, but server response and TBT/main-thread work remain expensive.

## Cache-layer evidence

Three anonymous header probes per reference page returned HTTP 200 and `server: LiteSpeed`, but no `x-litespeed-cache`, `x-cache-handler`, or `age` evidence was observed in the captured final headers. Runner timing is proxy-confounded, but the absence of a visible HIT signal plus Lighthouse root-document diagnostics means cache-path/origin response remains a P0 investigation.

WordPress configuration readback:
- LiteSpeed Cache active.
- Cache Enabler installed but inactive.
- LiteSpeed page cache option enabled.
- CSS minify/async and HTML minify enabled.
- Media lazy-load enabled.
- WebP option enabled, but Lighthouse still reports substantial modern-image savings.
- JS defer is currently disabled.
- UCSS/guest optimization not proven active.
- `WP_CACHE` is true.

## Applied change #1 — Product gallery opacity gate

Exact scope: single-product gallery only.

Added to current custom CSS:

```css
body.single-product .woocommerce-product-gallery {
    opacity: 1 !important;
}
```

Reason: the LCP image itself was already correctly prioritized, but its parent gallery was hidden with inline `opacity:0` while gallery JavaScript initialized.

Safety/readback:
- Existing CSS was read first.
- One scoped CSS rule was appended.
- LiteSpeed/Elementor cache was purged.
- The marker `P-CWV-01` was independently read back from the custom CSS post.
- Product HTML still shows the intended primary image as eager/high-priority with explicit dimensions/srcset.
- Cart renders, empty checkout resolves safely to cart, and My Account login renders after the CSS-only change.

## Verified after-state — Product K60

Three fresh Lighthouse runs after the CSS change:

| Metric | Before median | After median | Delta |
|---|---:|---:|---:|
| Performance | 36 | 59 | +23 points |
| FCP | 2294 ms | 2289 ms | essentially unchanged |
| LCP | 7956 ms | 2819 ms | -5137 ms / ~64.6% faster |
| CLS | 0.212 | 0.210 | still failing / essentially unchanged |
| TBT | 705 ms | 632 ms | -73 ms |
| Speed Index | 11597 ms | 11596 ms | unchanged |
| Lighthouse server response | 4734 ms | 4491 ms | still severe |

Decision: KEEP the gallery-opacity fix. The LCP improvement is large and reproducible enough to exceed normal Lighthouse run-to-run noise, while FCP/Speed Index did not show a corresponding artificial shift.

## CLS trace root cause

A dedicated Lighthouse trace was captured after the LCP fix.

The dominant layout-shift event contributed ~0.210269 CLS by itself. Trace invalidation tracking shows a broad `Fonts changed` relayout across the header, breadcrumb, product container, gallery, and content. The breadcrumb/product block moves downward by about 25–26 px during the font relayout.

The trace also records a style mutation on the main product container from the Theia Sticky Sidebar execution path (inside the combined LiteSpeed JS bundle), so sticky-sidebar initialization participates in the above-the-fold relayout context. The dominant causal signal, however, is the late webfont change.

Current font-related configuration:
- Elementor `font_display = swap`.
- LiteSpeed `css_font_display = 1`.
- Above-the-fold IranYekan regular and bold WOFF files are requested during the page load.

Do not blindly switch font-display globally. The safe next experiment is to preload the exact above-the-fold IranYekan regular/bold fonts or otherwise make their metrics available before first layout, then repeat the same three-run test and roll back if LCP regresses.

## Root-cause priority

### P0 — Server/cache path
- Root document remains ~4.5–6.6 s in Lighthouse diagnostics across templates.
- No visible LiteSpeed HIT marker in anonymous header probe.
- Must resolve/verify cache serving at host/server layer before enabling broad JS/UCSS changes.

### P1 — Homepage payload and images
- Median LCP ~10.9 s, TBT ~2.08 s, main-thread ~12.8 s.
- ~3 MiB page weight.
- Modern-image opportunity ~1.6 MiB.
- Homepage contains many product-slider widgets and a very high image/card count.

### P1 — Product CLS/fonts
- LCP improved from ~8.0 s to ~2.8 s.
- CLS remains ~0.21 and is trace-proven to be dominated by late font relayout; sticky sidebar is a secondary relayout participant.

### P2 — Product/category JS/CSS/image waste
- ~70 KiB unused CSS and ~70 KiB unused JS on product/category samples.
- Product still has ~435 KiB modern-image opportunity.
- Global JS defer/UCSS is intentionally not enabled yet because cache path and above-the-fold stability must be fixed first.

## Intentionally not changed

- Prices, inventory, SKU, product identity, taxonomy, URLs.
- Global JS defer/delay.
- UCSS/Guest Mode.
- Theme/plugin activation state.
- Cache plugin activation state.
- Product images/media URLs.
- Homepage product-slider counts.

## Next unfinished action

P0: determine why anonymous public requests do not expose a LiteSpeed cache HIT and why root-document response remains multi-second. Verify host/server LiteSpeed cache eligibility, bypass rules/cookies/vary conditions and cache storage/HIT behavior. Only after this is resolved should the next global frontend optimization be attempted.
