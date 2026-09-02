# Keshavarz20 Full Content Ops

This directory is the controlled request queue for the v2 WordPress bridge.

Endpoint: `POST /wp-json/keshavarz20-ops/v2/execute`

Supported public-site resources:

- `post`: list, inspect, create, apply; title/content/excerpt/status/slug/categories/tags/featured image/Yoast fields
- `page`: list, inspect, create, apply; title/content/excerpt/status/slug/featured image/Yoast fields
- `product`: list, inspect, apply; content/SEO/categories/tags/featured image/price/sale price/stock/SKU
- `attachment`: list, inspect, create, apply; JPEG/PNG/WebP upload plus ALT/title/caption/description
- `post_category`, `post_tag`, `product_category`, `product_tag`: list, inspect, create, apply including Yoast fields
- `nav_menu`: list, inspect, create, apply menu name and upsert items
- `site_setting`: inspect/apply safe presentation settings only

Example — inspect a post:

```json
{
  "mode": "inspect",
  "resource": "post",
  "id": 123,
  "changes": {}
}
```

Example — create a draft article:

```json
{
  "mode": "create",
  "resource": "post",
  "changes": {
    "title": "...",
    "content": "<p>...</p>",
    "excerpt": "...",
    "status": "draft",
    "categories": [1],
    "tags": [],
    "featured_media": 0,
    "yoast_title": "...",
    "yoast_metadesc": "...",
    "yoast_focuskw": "..."
  }
}
```

Example — upload an image:

```json
{
  "mode": "create",
  "resource": "attachment",
  "changes": {
    "filename": "example.webp",
    "mime_type": "image/webp",
    "data_base64": "...",
    "alt": "...",
    "title": "..."
  }
}
```

Security boundaries remain intentional: no permanent delete, no user/password/application-password management, no plugin/theme management, no arbitrary code execution, and no direct secret access. Every operation is written back to `full-ops-results/` for auditability.
