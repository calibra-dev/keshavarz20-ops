# keshavarz20.com — IndexNow fallback completion package

Status date: 2026-09-09

This package exists so the IndexNow bootstrap can be finished even if the GitHub self-hosted runner remains offline or WPVibe is intermittently unavailable.

## What was built

A small companion plugin is staged at:

`wordpress/keshavarz20-indexnow-bootstrap/keshavarz20-indexnow-bootstrap.php`

It does **not** replace or fork the official Microsoft/Bing IndexNow plugin. It reads the official plugin's already-generated key and enabled state, validates the public key file, validates robots and the Yoast sitemap, recursively discovers same-host sitemap URLs, submits them to the protocol endpoint in batches of at most 10,000, and stores an auditable result in WordPress.

The official plugin remains responsible for automatic future create/update/delete notifications.

## Safety properties

- No WordPress credentials or GitHub credentials are embedded.
- The IndexNow key is not written to the stored result or the public health endpoint.
- The bootstrap POST route requires a WordPress administrator capability.
- The full status route requires a WordPress administrator capability.
- The public health route exposes only booleans, counts, HTTP codes, and timestamps.
- Only same-host URLs discovered from sitemap XML are added to the bootstrap set.
- The IndexNow request size is capped at 10,000 URLs per request.
- Only HTTP 200 or 202 is treated as successful protocol acceptance.
- The package does not edit product/page/article content.
- The package does not alter canonical, noindex, robots, permalink or sitemap settings.

## Routes after activation

- `POST /wp-json/keshavarz20-indexnow/v1/bootstrap` — admin-only, execute bootstrap immediately.
- `GET /wp-json/keshavarz20-indexnow/v1/status` — admin-only, full stored result without the IndexNow key.
- `GET /wp-json/keshavarz20-indexnow/v1/health` — public sanitized health/evidence summary.

Activation also schedules a one-time WordPress cron bootstrap after approximately 30 seconds, so a separate POST is not required if cron is functioning.

## Expected success contract

The stored result must show all of the following before it is accepted as final evidence:

- `ok: true`
- `official_plugin_active: true`
- `auto_submission: true`
- `api_key_present: true`
- `api_key_marked_valid: true`
- `key_file_http: 200`
- `key_file_verified: true`
- `robots_http: 200`
- sitemap index HTTP in 2xx range
- `discovered_urls > 0`
- `submitted_urls === discovered_urls`
- every batch `http_code` is `200` or `202`
- no errors

## Preferred execution order when live access is available

1. Re-check the official `IndexNow Plugin` is active and automatic submission is enabled.
2. If the existing GitHub run `34246846507` has started, let it finish first and inspect its result instead of duplicating the bootstrap.
3. If the runner is still offline, deploy/activate this companion plugin through the trusted WordPress administration path.
4. Wait for the one-shot cron or call the admin bootstrap route once.
5. Read the admin status route and the sanitized health route.
6. Commit the sanitized/full non-secret evidence to `indexnow-results/` on `main`.
7. Perform the independent post-run checks required by the main runbook.
8. Continue with authenticated Bing Webmaster Tools verification.

## Failure handling

- HTTP 403: re-check the active key and public key file; do not rotate the key blindly.
- HTTP 422: inspect the discovered URL set and host ownership; do not repeatedly retry the same invalid batch.
- HTTP 429: preserve the evidence and retry later rather than looping aggressively. The one-request batch strategy intentionally minimizes shared-host rate-limit pressure.
- Sitemap HTTP failure: fix the sitemap route/cache/rewrite issue first.
- `discovered_urls = 0`: do not submit manual guesses; inspect the sitemap sources.
- WordPress cron does not run: call the authenticated bootstrap route once.

## Rollback / cleanup

After final evidence is committed and Bing verification is complete, the companion plugin can be deactivated and removed. The official Microsoft/Bing IndexNow plugin should remain active because it handles automatic future URL updates.

Removing the companion plugin does not remove or rotate the official IndexNow key and does not disable the official plugin's automatic submission setting.
