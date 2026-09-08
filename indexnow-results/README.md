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
