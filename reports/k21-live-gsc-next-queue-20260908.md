# K21 Live GSC Next Queue — 2026-09-08

## Operating guardrail

This checkpoint records only NEW evidence and decisions. It must not reapply completed work or duplicate existing Bridge queue files.

- Seller entity unification: DONE/PASS. Do not repeat.
- K60 product title optimization: already changed and verified before this sprint. Do not reapply.
- Bridge v3 write acceptance: DONE/PASS. Do not rerun.
- Existing `k21-sprint-next5-*` requests: already queued. Do not duplicate.
- WPVibe remains emergency-only while Git/Local Bridge is the selected primary path.

## Fresh GSC window

Window: 2026-08-11 through 2026-09-07, property `sc-domain:keshavarz20.com`.

### Existing queued/known opportunities

1. Drip-tape calculator
   - 157 clicks / 1,156 impressions / CTR 13.58% / avg position 3.08.
   - Strong source candidate for useful irrigation internal links.
   - Source discovery is already queued; do not queue again.

2. Vispar 2-inch metal-handle ball valve
   - 33 clicks / 731 impressions / CTR 4.51% / avg position 6.34.
   - Minimal Yoast-title change is already queued, followed by read-back.
   - Do not reapply or create a second title request.

3. K60 XGreen
   - 28 clicks / 1,218 impressions / CTR 2.30% / avg position 5.65.
   - Existing title change was already verified before this sprint.
   - Current action: measurement/HOLD, not another title rewrite.

4. PE one-female elbow 32 mm
   - 4 clicks / 384 impressions / CTR 1.04% / avg position 3.95.
   - Existing Bridge search request is pending. Do not duplicate.

5. PE saddle 20x63
   - 3 clicks / 213 impressions / CTR 1.41% / avg position 3.47.
   - Existing Bridge search request is pending. Do not duplicate.

6. Mist/rain pipe product
   - 2 clicks / 293 impressions / CTR 0.68% / avg position 8.39.
   - Existing Bridge search request is pending. Do not duplicate.

## NEW opportunities not yet queued for write

### A. Vispar polymer-handle 1-inch ball valve

- Page-level: 0 clicks / 130 impressions / CTR 0% / avg position 4.51.
- Query-level evidence for `شیر ویسپار` on this page: 54 impressions / 0 clicks / avg position 2.37.
- The same broad query is also shared by other Vispar valve pages.
- Decision: HOLD for query-to-page ownership/cannibalization review. Do not rewrite the title around the broad query yet.

### B. 3-inch threaded iron flange

- Page-level: 0 clicks / 74 impressions / CTR 0% / avg position 4.16.
- Decision: next diagnostic candidate after current Bridge queue clears. Inspect product identity + query mix before any title/meta write.

### C. 4-inch / 110 mm welded 90-degree elbow

- Page-level: 0 clicks / 76 impressions / CTR 0% / avg position 6.46.
- Decision: next diagnostic candidate after current Bridge queue clears. Inspect product identity + query mix before any write.

## Product Tag segmentation evidence

Existing Bridge inventory confirms many one-product tags with empty descriptions, including examples such as `(MAGICIN)`, `10-50-10`, `48-32-4062`, `Alloy Steel`, `Alloy Steel Bit Set`, `Arrange XGreen`, `Bit Set 100 Piece`, `Bit Set 60 Piece`, and `Bit Set 74 Piece`.

These are **candidates**, not automatic noindex decisions.

Current rules remain:
- KEEP = independent demand + useful product set + distinct intent.
- MERGE = duplicate/near-duplicate intent better owned by category/brand/product/another tag.
- NOINDEX = no meaningful demand + insufficient unique value + no necessary navigation role, only after cannibalization check.
- Blanket product-tag noindex is prohibited.

Current GSC also shows low-volume K60 tag URLs (`خواص کود k60`, `کود-k60`) with only 1 impression each in the fresh window and poor positions. This is not enough evidence to KEEP them as independent search landing pages; wait for the pending K60-tag Bridge result before deciding MERGE/NOINDEX.

## Bridge state

The latest Git history contains no new Local Bridge result commit after the last successful processing period. The current sprint requests remain queued without matching result files.

`tools/recover-k20-local-bridge.ps1` already exists and is intentionally safe: it only checks/restarts the Windows Scheduled Task and prints status/log tail; it does not write WordPress content.

Until the local agent resumes:
- do not duplicate queue requests;
- continue evidence analysis only;
- do not fall back to WPVibe solely because the agent is stale;
- no WordPress write should be reported as completed without a Bridge result + read-back.

## Fresh P0 host evidence — 2026-09-08

Search Console was queried again for fresh protocol/page evidence.

- Window `2026-08-28` through `2026-09-08`, filter `protocol=http`: **0 rows**.
- Wider window `2026-08-20` through `2026-09-08` shows only three HTTP rows, all for `http://www.keshavarz20.com/`:
  - 2026-08-20: 2 impressions.
  - 2026-08-23: 3 impressions.
  - 2026-08-27: 1 impression.
- Window `2026-08-28` through `2026-09-08`, page contains `https://www.keshavarz20.com/`: **0 rows**.

Interpretation: the remaining Search Console signal currently looks more like historical residue than proof of an active canonical-host defect.

Direct live-header verification was attempted from the current execution environment, but the site could not be resolved/fetched reliably from that environment. Therefore server redirect rules remain **HOLD / NO-OP** until a trustworthy direct header test proves a chain, loop, or wrong destination.

P0 acceptance criteria remain unchanged: each old host/protocol variant must resolve by one direct 301 to `https://keshavarz20.com/`, with no chain/loop, and canonical/sitemap/internal links must emit the canonical host.

## Fresh Bridge result existence check — 2026-09-08

Direct repository reads were performed for the highest-priority pending results:

- `bridge-v3-results/k21-sprint-next5-20260907-apply-vispar135349-title.json` -> not present.
- `bridge-v3-results/k21-sprint-next5-20260907-readback-vispar135349.json` -> not present.
- `bridge-v3-results/k21-sprint-next5-20260907-search-drip-calculator-post.json` -> not present.

Decision: do not requeue these requests and do not claim the Vispar WordPress title write or internal-link source discovery as completed. The next WordPress mutation remains blocked on Local Bridge consumption and required read-back.
