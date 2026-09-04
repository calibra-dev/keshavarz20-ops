#!/usr/bin/env python3
"""Apply optional, batch-scoped Search Console SEO overrides to K21.

The patch changes only the values returned by the builder's seo_fields(item).
It never changes the live product title, URL, slug, price, stock, status, SKU,
featured media, body renderer, or commerce data.
"""
import json
import os


def _norm(value):
    return ' '.join(str(value or '').split()).strip()


def _load_overrides(path):
    if not path:
        return {}
    if not os.path.isfile(path):
        raise RuntimeError(f'SEO override file not found: {path}')
    data = json.load(open(path, encoding='utf-8'))
    rows = data.get('overrides') or []
    out = {}
    for row in rows:
        if not isinstance(row, dict) or row.get('priority') is None:
            raise RuntimeError('invalid SEO override row')
        priority = int(row['priority'])
        if priority in out:
            raise RuntimeError(f'duplicate SEO override priority: {priority}')
        seo_title = _norm(row.get('seo_title'))
        meta = _norm(row.get('meta_description'))
        focus = _norm(row.get('focus_keyphrase'))
        if not seo_title or not meta or not focus:
            raise RuntimeError(f'incomplete SEO override P{priority}')
        if len(seo_title) > 90:
            raise RuntimeError(f'SEO override title too long P{priority}: {len(seo_title)}')
        if len(meta) > 180:
            raise RuntimeError(f'SEO override meta too long P{priority}: {len(meta)}')
        out[priority] = dict(row)
    return out


def install_for_batch(builder, batch):
    """Install/update a single idempotent wrapper for the current batch."""
    path = _norm((batch or {}).get('seo_override_path'))
    overrides = _load_overrides(path) if path else {}

    if not hasattr(builder, '_k21_base_seo_fields'):
        builder._k21_base_seo_fields = builder.seo_fields

        def wrapped_seo_fields(item):
            default_title, default_meta, default_focus = builder._k21_base_seo_fields(item)
            row = getattr(builder, '_k21_active_seo_overrides', {}).get(int(item.get('priority') or -1))
            if not row:
                item.pop('_seo_override_applied', None)
                return default_title, default_meta, default_focus

            expected_product_id = int(row.get('product_id') or 0)
            actual_product_id = int(item.get('id') or 0)
            if expected_product_id and expected_product_id != actual_product_id:
                raise RuntimeError(
                    f'SEO override product mismatch P{item.get("priority")}: '
                    f'expected id={expected_product_id}, actual id={actual_product_id}'
                )

            seo_title = _norm(row.get('seo_title'))
            meta = _norm(row.get('meta_description'))
            focus = _norm(row.get('focus_keyphrase'))
            item['_seo_override_applied'] = {
                'priority': int(item['priority']),
                'source': getattr(builder, '_k21_active_seo_override_path', ''),
                'focus_keyphrase': focus,
            }
            return seo_title, meta, focus

        builder.seo_fields = wrapped_seo_fields

    builder._k21_active_seo_overrides = overrides
    builder._k21_active_seo_override_path = path
    return {
        'path': path,
        'loaded': len(overrides),
        'priorities': sorted(overrides),
    }
