# Keshavarz20 — Authority & Internal-Link Reinforcement Runbook
Date: 2026-09-04
Scope: category SEO only; protect stable taxonomy/redirect/canonical architecture.

## Prompt
Act as Senior Technical SEO + Internal Link Architect for keshavarz20.com. Use live Search Console and WordPress evidence. Prioritize category money pages with impressions but weak rankings. Separate ranking problems from CTR problems. Do not rewrite healthy titles/meta or change URLs. Audit existing supporting content before creating or modifying anything. Add only contextually relevant links with descriptive Persian anchors. Every write must be minimal, reversible, and immediately QA'd.

## Gates
1. Priority scoring: impressions + position + commercial intent.
2. Existing-support audit: identify already published supporting articles and category links.
3. Gap detection: only create/support where a real topical gap exists.
4. Source quality: technical claims must use credible sources and avoid universal pressure/distance/dose claims.
5. Link insertion: supporting content -> final canonical money page; no legacy redirect targets.
6. QA: published, index/follow, self canonical, category link present, no accidental taxonomy/URL changes.
7. Freeze: measure in post-change GSC window before further snippet changes.

## Findings
- Drip tape: strong existing support cluster (multiple guides already published and category links present). No duplicate link work needed.
- Polyethylene pipe/fittings: strong existing support cluster. No duplicate work needed.
- Sprinkler irrigation: 50 impressions, avg position ~29.98 in 3-month category data; no supporting published post found via WordPress search. Real content-support gap.
- Seedling category: 84 impressions, 1 click, avg position ~11.76; no supporting published post found. Query/page mismatch for Atlantis cocopeat was separately fixed earlier.

## Action executed
Published supporting article ID 144232:
`/sprinkler-irrigation-selection-design-guide/`
Title: راهنمای انتخاب آبپاش کشاورزی و طراحی آبیاری بارانی؛ فشار، فاصله، باد و یکنواختی
Categories: راهنمای آبیاری و تجهیزات + مرکز دانش کشاورز بیست.
The article links directly to the final sprinkler-irrigation category and to selected current sprinkler products. Technical framing uses FAO guidance on pressure, overlap, wind, and application/infiltration considerations; no universal spacing/pressure claim was invented.

## QA
- Post status: publish
- robots: index, follow
- canonical: self-referencing
- category destination link: present
- source article content: rendered correctly in REST
- no category URL/title/meta/canonical changed

## Scope boundary
Further article production belongs to the dedicated article/content workflow. In this category-SEO workflow, additional content gaps are documented but should not be duplicated across tabs. The seedling support-content gap is therefore queued for the content workflow; category-side changes remain frozen pending fresh GSC data.
