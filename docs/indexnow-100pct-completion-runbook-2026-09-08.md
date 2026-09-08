# keshavarz20.com — IndexNow / Bing / AI discoverability completion runbook

Status date: 2026-09-08
Owner: keshavarz20.com operations
Repository: calibra-dev/keshavarz20-ops

## Goal

Complete the Brave/Bing/IndexNow follow-up work with verifiable evidence, not just configuration changes. The task is considered 100% complete only when every applicable completion gate below has evidence.

## Already prepared

- Brave Search URL submission list was prepared for the highest-priority keshavarz20.com pages.
- GitHub workflow `.github/workflows/keshavarz20-indexnow-bootstrap.yml` exists and is configured to use the proven self-hosted Windows/X64 runner.
- The workflow can install/activate the official Microsoft Bing IndexNow plugin through authenticated WordPress REST, enable automatic submission, obtain and verify the IndexNow key, parse Yoast/Core sitemaps, submit current public URLs in protocol-compliant batches, and write a machine-readable result to `indexnow-results/`.
- Bootstrap request files exist under `indexnow-ops/`.
- Hosted-runner experiments established that the hosted job failed before any step was assigned; this is not evidence of an IndexNow script failure.

## Current blockers / wait conditions

1. Self-hosted runner must become online and pick up a queued IndexNow job.
2. WPVibe is temporarily blocked by its rolling fair-use limit. Retry after the limit window reopens.
3. Bing Webmaster Tools account-level import/ownership views require a Bing/Microsoft authenticated session; GitHub alone cannot create or prove account ownership.

## Runs to inspect first when access returns

- `34227845632` — original self-hosted IndexNow run.
- `34246846507` — current self-hosted IndexNow v3 run; this is the preferred run if it starts.
- Also inspect any newer workflow run whose name is `Keshavarz20 IndexNow Bootstrap`.

Do not create duplicate bootstrap runs while a valid self-hosted run is already queued or in progress unless the current run is irrecoverably failed/cancelled.

## Completion gates

### A. Runner / workflow execution

- [ ] A self-hosted Windows/X64 runner picks up the current IndexNow job.
- [ ] The job reaches actual workflow steps (not runner-assignment failure).
- [ ] If the job fails, collect the exact step/log error, make the smallest safe fix, merge it, and rerun until successful.

### B. WordPress IndexNow configuration

- [ ] Official Microsoft Bing `IndexNow` WordPress plugin is installed.
- [ ] Plugin is active.
- [ ] Automatic submission is enabled.
- [ ] No second conflicting IndexNow plugin is active.
- [ ] No secrets/passwords/API credentials are committed to the repository or printed in logs.

### C. IndexNow key validation

- [ ] Plugin provides a non-empty API key.
- [ ] Public key location is reachable at `https://keshavarz20.com/<KEY>.txt`.
- [ ] Key file returns HTTP 200.
- [ ] Key file body exactly matches the active key.

### D. Crawlability / sitemap validation

- [ ] `https://keshavarz20.com/robots.txt` is publicly reachable.
- [ ] Robots rules do not globally block search crawlers.
- [ ] Main sitemap source is reachable and valid XML.
- [ ] Yoast `sitemap_index.xml` and/or WordPress `wp-sitemap.xml` are inspected as applicable.
- [ ] Sitemap discovery yields at least one same-host public URL.
- [ ] Private/admin/account/checkout/noindex URLs are not intentionally added to the manual priority set.

### E. Existing URL bootstrap submission

- [ ] All discovered sitemap URLs are deduplicated.
- [ ] URLs are sent in IndexNow protocol-compliant batches (maximum 10,000 per request).
- [ ] Every batch returns HTTP 200 or 202.
- [ ] `submitted_urls` is greater than zero.
- [ ] `submitted_urls` matches the intended discovered/bootstrap set, or any difference is explicitly documented.

### F. Durable evidence

- [ ] `indexnow-results/<request-name>.json` is written to `main`.
- [ ] Result has `ok: true`.
- [ ] Result records plugin state, automatic submission state, key verification, robots status, sitemap sources, discovered URL count, submitted URL count, and IndexNow HTTP response codes.
- [ ] Final GitHub workflow conclusion is `success`.

### G. Independent post-run verification

After a successful workflow, verify independently rather than trusting only the workflow output:

- [ ] Public key file still returns 200 and the expected key.
- [ ] robots.txt still returns 200.
- [ ] sitemap index still returns valid XML.
- [ ] WordPress plugin remains active.
- [ ] automatic submission remains enabled.
- [ ] A recently updated URL can be used as a smoke-test submission/event without changing unrelated site content.

### H. Bing Webmaster Tools

When an authenticated Bing Webmaster Tools session is available:

- [ ] Confirm/import `keshavarz20.com` from Google Search Console if not already present.
- [ ] Confirm sitemap is listed and processed successfully.
- [ ] Confirm IndexNow reporting/URL submission data is visible when Bing has processed it.
- [ ] Inspect representative homepage/category/product/knowledge-center URLs for crawl/indexing signals.
- [ ] Record any Bing-specific crawl/indexing error and fix only the underlying technical issue, not by repeatedly resubmitting healthy URLs.

Note: IndexNow acceptance is not a guarantee of indexing or ranking. Success here means correct notification and crawlability, followed by Bing processing.

### I. Brave / AI-search follow-up

- [ ] Keep the previously prepared priority URL list as the manual Brave Submit URL set.
- [ ] Do not treat Brave Submit URL as a universal AI submission endpoint.
- [ ] Verify important pages remain crawlable, canonical, indexable, internally linked, and present in sitemap.
- [ ] Recheck robots rules for accidental blocking of major search/AI crawlers before declaring the broader discoverability layer healthy.

## WPVibe retry plan

When WPVibe access returns, perform a bounded live audit:

1. Get site metadata and active plugin list.
2. Confirm `blog_public = 1` and the permalink structure remains healthy.
3. Detect the active SEO plugin and confirm sitemap behavior.
4. Check robots.txt and the appropriate sitemap endpoint live.
5. Confirm the official IndexNow plugin and state from WordPress itself.
6. Compare WordPress state with `indexnow-results` to catch stale/cached or partial configuration.

Do not perform unrelated bulk content edits as part of this runbook.

## Failure handling

- Runner offline: keep the current valid run queued and wait for runner availability.
- Missing GitHub WordPress secret: report only the missing secret name; never expose secret values.
- WordPress REST authentication denied: verify application-password capability/permissions through the existing access path; do not weaken WordPress authentication.
- Plugin installation denied: use the existing trusted WordPress administration path after access returns; do not download arbitrary plugin ZIPs from third-party sources.
- IndexNow key verification fails: verify plugin routing/permalinks/cache before generating unnecessary replacement keys.
- Sitemap fetch fails: identify whether the active SEO plugin owns the sitemap route, then fix the route/cache/rewrite issue and retest.
- IndexNow returns non-200/202: preserve response code/evidence, validate payload host/key/keyLocation/URL ownership, correct the cause, and retry once after the fix.

## Final report requirements

Do not declare 100% completion until the final report contains all of the following:

- successful workflow run ID and conclusion;
- plugin name/version/status;
- automatic submission = true;
- key-file verification = true and HTTP 200 (do not print the secret/key value unless operationally necessary);
- robots HTTP status;
- sitemap source(s);
- discovered URL count;
- submitted URL count;
- IndexNow response code(s) = 200/202;
- path to the durable `indexnow-results/*.json` evidence;
- Bing Webmaster Tools sitemap/IndexNow status if an authenticated Bing session is available;
- a short list of any residual items that depend on search-engine processing time rather than site configuration.

Until these gates pass, status must be reported as `prepared / waiting on access`, not `100% complete`.
