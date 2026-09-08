# IndexNow evidence

This directory is reserved for durable, non-secret completion evidence for the keshavarz20.com IndexNow bootstrap.

A final result JSON must only be committed after a real bootstrap run. Do not fabricate or pre-populate a success result.

Required final fields include:

- `ok`
- `site`
- `official_plugin_active`
- `auto_submission`
- `api_key_present`
- `api_key_marked_valid`
- `key_file_http`
- `key_file_verified`
- `robots_http`
- `sitemap_index_http` or equivalent sitemap source status
- `sitemaps_seen`
- `sitemap_sources`
- `discovered_urls`
- `submitted_urls`
- batch HTTP codes
- `completed_utc`
- errors, if any

The IndexNow key itself and all WordPress/GitHub credentials must be omitted from committed evidence.

## Current evidence status

The directory is intentionally empty of result JSON until one of the two valid execution paths completes:

1. GitHub workflow run `34246846507` (preferred self-hosted Windows/X64 path), or
2. the staged WordPress fallback companion at `wordpress/keshavarz20-indexnow-bootstrap/keshavarz20-indexnow-bootstrap.php`.

A sanitized health payload from the fallback companion may be committed alongside the full non-secret result after execution, but neither file is a substitute for actual IndexNow HTTP 200/202 acceptance evidence.
