# Request format

Inspection example:

```json
{
  "mode": "inspect",
  "resource": "product_category",
  "id": 1087,
  "changes": {}
}
```

Apply example:

```json
{
  "mode": "apply",
  "resource": "product_category",
  "id": 1087,
  "changes": {
    "description": "<p>...</p>",
    "yoast_title": "...",
    "yoast_metadesc": "...",
    "yoast_focuskw": "..."
  }
}
```

Supported resources and fields:

- `product_category`: `description`, `yoast_title`, `yoast_metadesc`, `yoast_focuskw`
- `product`: `content`, `excerpt`, `yoast_title`, `yoast_metadesc`, `yoast_focuskw`, `category_ids`
- `attachment`: `alt`

The bridge intentionally does not expose slug, canonical, robots, schema, price, stock, SKU, delete, plugin management, user management, or arbitrary code execution.
