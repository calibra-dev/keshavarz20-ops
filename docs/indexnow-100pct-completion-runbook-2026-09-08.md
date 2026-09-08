# keshavarz20.com — IndexNow / Bing / AI discoverability completion runbook

Status date: 2026-09-09
Owner: keshavarz20.com operations
Repository: calibra-dev/keshavarz20-ops

## Goal

Complete the Brave/Bing/IndexNow follow-up work with verifiable evidence, not just configuration changes. The task is considered 100% complete only when every applicable completion gate below has evidence.

## Already prepared and verified

- Brave Search URL submission list was prepared for the highest-priority keshavarz20.com pages.
- GitHub workflow `.github/workflows/keshavarz20-indexnow-bootstrap.yml` exists and is configured to use the proven self-hosted Windows/X64 runner.
- The workflow can install/activate the official Microsoft Bing IndexNow plugin through authenticated WordPress REST, enable automatic submission, obtain and verify the IndexNow key, parse Yoast/Core sitemaps, submit current public URLs in protocol-compliant batches, and write a machine-readable result to `indexnow-results/`.
- Bootstrap request files exist under `indexnow-ops/`.
- Hosted-runner experiments established that hosted jobs are currently failing before any workflow step is assigned (`runner_id=0`, `steps=[]`). This is an Actions runner-assignment problem, not an IndexNow script failure.
- The proven self-hosted runner is `keshavarz20-windows-runner` with labels `self-hosted`, `Windows`, `X64`; it last completed Bridge V2 work successfully on 2026-09-06.
- Live WordPress checks through WPVibe verified the official `IndexNow Plugin` v1.0.4 is installed and active.
- Live WordPress checks verified `AutoSubmissionEnabled = true`.
- The active IndexNow key was created/persisted and its public root key file returned matching content.
- `robots.txt` was reachable, did not globally block crawlers, explicitly allowed `OAI-SearchBot`, and declared `https://keshavarz20.com/sitemap_index.xml`.
- The Yoast sitemap index was reachable and listed post, page, product, news, category, product-category, and product-brand sitemaps.
- A real manual smoke submission succeeded; plugin stats showed `PassedSubmissionCount = 1` and `FailedSubmissionCount = 0` at that checkpoint.
- WPVibe account pairing was restored and the account UI subsequently showed one connected site and available quota, although the connector inside this chat has remained intermittent.
- A server-side fallback companion is staged at `wordpress/keshavarz20-indexnow-bootstrap/keshavarz20-indexnow-bootstrap.php`. It can complete the same sitemap bootstrap from WordPress itself when runner/WPVibe conditions require it. See `docs/indexnow-fallback-package-2026-09-09.md`.
- `indexnow-results/README.md` reserves the durable evidence directory and explicitly forbids fabricated success evidence.

## Current blockers / wait conditions

1. The current self-hosted runner must become online and pick up a queued IndexNow job, **or** the trusted WordPress administration path must remain available long enough to deploy/run the staged fallback companion.
2. GitHub-hosted Actions are currently failing before runner assignment, so they cannot be relied on as the fallback execution environment.
3. Bing Webmaster Tools account-level import/ownership views require a Bing/Microsoft authenticated session; GitHub alone cannot create or prove account ownership.

## Runs to inspect first when access returns

- `34227845632` — original self-hosted IndexNow run; still queued at the latest check.
- `34246846507` — current self-hosted IndexNow v3 run; still queued and preferred if it starts.
- Also inspect any newer workflow run whose name is `Keshavarz20 IndexNow Bootstrap`.

Do not create duplicate bootstrap runs while a valid self-hosted run is already queued or in progress unless the current run is irrecoverably failed/cancelled.

## Completion gates

### A. Runner / workflow execution

- [ ] A self-hosted Windows/X64 runner picks up the current IndexNow job, or the staged WordPress fallback companion executes successfully.
- [ ] The execution reaches real bootstrap logic (not runner-assignment failure).
- [ ] If the execution fails, collect the exact error, make the smallest safe fix, and rerun until successful.

### B. WordPress IndexNow configuration

- [x] Official Microsoft Bing `IndexNow Plugin` is installed.
- [x] Plugin is active.
- [x] Automatic submission is enabled.
- [x] No second conflicting IndexNow plugin was observed active at the verified checkpoint.
- [x] No secrets/passwords/API credentials are committed to the repository or intentionally printed into durable evidence.

### C. IndexNow key validation

- [x] Plugin provides a non-empty API key.
- [x] Public key location was reachable at `https://keshavarz20.com/<KEY>.txt` at the verified checkpoint.
- [x] Key file returned HTTP 200 at the verified checkpoint.
- [x] Key file body matched the active key at the verified checkpoint.
- [ ] Repeat the key-file verification after the final bootstrap and record it in durable evidence.

### D. Crawlability / sitemap validation

- [x] `https://keshavarz20.com/robots.txt` was publicly reachable at the verified checkpoint.
- [x] Robots rules did not globally block search crawlers.
- [x] Main Yoast sitemap source was reachable and valid XML at the verified checkpoint.
- [x] Yoast `sitemap_index.xml` was identified as the active sitemap index.
- [ ] Final sitemap discovery must yield a recorded nonzero same-host URL count.
- [x] Private/admin/account/checkout URLs were not added to the manual priority set.

### E. Existing URL bootstrap submission

- [ ] All discovered sitemap URLs are deduplicated.
- [ ] URLs are sent in IndexNow protocol-compliant batches (maximum 10,000 per request).
- [ ] Every batch returns HTTP 200 or 202.
- [ ] `submitted_urls` is greater than zero.
- [ ] `submitted_urls` matches the intended discovered/bootstrap set, or any difference is explicitly documented.

### F. Durable evidence

- [ ] A real final result JSON is written to `indexnow-results/` on `main`.
- [ ] Result has `ok: true`.
- [ ] Result records plugin state, automatic submission state, key verification, robots status, sitemap sources, discovered URL count, submitted URL count, and IndexNow HTTP response codes.
- [ ] The successful execution path is identified (GitHub run ID or WordPress fallback execution timestamp/evidence).

### G. Independent post-run verification

After a successful bootstrap, verify independently rather than trusting only the first execution output:

- [ ] Public key file still returns 200 and matches the active key.
- [ ] robots.txt still returns 200.
- [ ] sitemap index still returns valid XML.
- [ ] WordPress official IndexNow plugin remains active.
- [ ] automatic submission remains enabled.
- [ ] A recently updated or representative URL can be used as a smoke-test notification without unrelated content edits.
- [ ] Submission stats/history show no unexplained failure surge.

### H. Bing Webmaster Tools

When an authenticated Bing Webmaster Tools session is available:

- [ ] Confirm/import `keshavarz20.com` from Google Search Console if not already present.
- [ ] Confirm sitemap is listed and processed successfully.
- [ ] Confirm IndexNow reporting/URL submission data is visible when Bing has processed it.
- [ ] Inspect representative homepage/category/product/knowledge-center URLs for crawl/indexing signals.
- [ ] Record any Bing-specific crawl/indexing error and fix only the underlying technical issue, not by repeatedly resubmitting healthy URLs.

Note: IndexNow acceptance is not a guarantee of indexing or ranking. Success here means correct notification and crawlability, followed by Bing processing.

### I. Brave / AI-search follow-up

- [x] Keep the previously prepared priority URL list as the manual Brave Submit URL set.
- [x] Do not treat Brave Submit URL as a universal AI submission endpoint.
- [ ] Re-verify important pages remain crawlable, canonical, indexable, internally linked, and present in sitemap after final bootstrap.
- [ ] Recheck robots rules for accidental blocking of major search/AI crawlers before declaring the broader discoverability layer healthy.

## Preferred execution path

1. Inspect queued run `34246846507`.
2. If `keshavarz20-windows-runner` is online, let the queued workflow run and use its result.
3. If the runner remains offline but WordPress administration/WPVibe is stable, deploy/activate `wordpress/keshavarz20-indexnow-bootstrap/keshavarz20-indexnow-bootstrap.php` through the trusted WordPress path.
4. The companion schedules a one-shot bootstrap about 30 seconds after activation; alternatively call authenticated `POST /wp-json/keshavarz20-indexnow/v1/bootstrap` once.
5. Read authenticated `GET /wp-json/keshavarz20-indexnow/v1/status` and sanitized public `GET /wp-json/keshavarz20-indexnow/v1/health`.
6. Commit the real non-secret result to `indexnow-results/`.
7. Perform all independent post-run checks.
8. Continue Bing Webmaster Tools verification.

## Failure handling

- Runner offline: keep the current valid run queued; use the staged WordPress fallback only through the trusted administration path.
- GitHub-hosted runner failure with `runner_id=0`, `steps=[]`: treat as infrastructure/assignment failure; do not rewrite working IndexNow logic merely to chase that symptom.
- Missing GitHub WordPress secret: report only the missing secret name; never expose secret values.
- WordPress REST authentication denied: verify application-password capability/permissions through the existing access path; do not weaken WordPress authentication.
- Plugin installation denied: use the existing trusted WordPress administration path; do not download arbitrary plugin ZIPs from third-party sources.
- IndexNow key verification fails: verify plugin routing/permalinks/cache before generating unnecessary replacement keys.
- Sitemap fetch fails: identify whether the active SEO plugin owns the sitemap route, then fix the route/cache/rewrite issue and retest.
- IndexNow HTTP 403: validate host/key/keyLocation ownership; do not rotate blindly.
- IndexNow HTTP 422: inspect URL ownership/format and the discovered set before retrying.
- IndexNow HTTP 429: preserve evidence and retry later rather than aggressive loops; the one-request batch design intentionally minimizes rate-limit pressure.
- Any other non-200/202: preserve the response code/evidence, correct the cause, and retry once after the fix.

## Final report requirements

Do not declare 100% completion until the final report contains all of the following:

- successful execution identifier (workflow run ID or fallback execution timestamp/evidence);
- official plugin name/version/status;
- automatic submission = true;
- key-file verification = true and HTTP 200 (do not print the key value in the report);
- robots HTTP status;
- sitemap source(s);
- discovered URL count;
- submitted URL count;
- IndexNow response code(s) = 200/202;
- path to the durable `indexnow-results/*.json` evidence;
- Bing Webmaster Tools sitemap/IndexNow status if an authenticated Bing session is available;
- a short list of any residual items that depend on search-engine processing time rather than site configuration.

Until these gates pass, status must be reported as `live configuration verified / final full-sitemap bootstrap evidence pending`, not `100% complete`.
