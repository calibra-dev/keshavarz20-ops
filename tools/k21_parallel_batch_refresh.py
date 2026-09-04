#!/usr/bin/env python3
import json
import os
import sys
import time
from pathlib import Path

# When this file is executed as `python3 tools/k21_parallel_batch_refresh.py`,
# Python places `tools/` itself on sys.path. Import sibling helpers directly.
import priority72_121_refresh_builder as b
import resolve_priority_product_catalog as r
import k21_agri_input_patch_v2 as agri_patch
import k21_search_console_seo_patch as seo_patch

# Keep the proven equipment builder unchanged while installing a dedicated
# agronomic-input content path for fertilizer / plant-nutrition products.
agri_patch.install_patch(b)

AUDIT = os.environ.get('K20_AUDIT', 'catalog-audit-results/2026-09-02-full-published-products-fast.json')


def _configure_seo(batch):
    """Load optional batch-scoped Search Console SEO overrides safely."""
    return seo_patch.install_for_batch(b, batch)


def _preflight_snapshot(batch):
    name = str(batch.get('batch') or '').strip()
    if not name:
        return None, None
    path = os.path.join('k21-preflight-results', name, 'summary.json')
    if not os.path.isfile(path):
        return None, None
    try:
        data = json.load(open(path, encoding='utf-8'))
    except Exception:
        return None, None
    expected = batch.get('products') or []
    rows = data.get('products') or []
    expected_count = len(expected)
    if (
        expected_count < 1
        or not data.get('ok')
        or data.get('errors')
        or len(rows) != expected_count
        or int(data.get('requested') or expected_count) != expected_count
        or int(data.get('resolved') or len(rows)) != expected_count
    ):
        return None, None
    by_priority = {
        int(x['priority']): x
        for x in rows
        if isinstance(x, dict) and x.get('priority') is not None
    }
    if len(by_priority) != expected_count:
        return None, None
    resolved = []
    seen = set()
    for spec in expected:
        pr = int(spec['priority'])
        snap = by_priority.get(pr)
        if not snap:
            return None, None
        expected_url = r.canonical(spec['url'])
        snapshot_url = r.canonical(snap.get('url'))
        if not expected_url or snapshot_url != expected_url:
            return None, None
        pid = int(snap.get('id') or 0)
        if not pid or pid in seen:
            return None, None
        seen.add(pid)
        title = b.norm(snap.get('title'))
        categories = snap.get('categories') or []
        if not title:
            return None, None
        resolved.append({
            'priority': pr,
            'id': pid,
            'url': snapshot_url,
            'title': title,
            'sku': '',
            'categories': categories,
            'image_id': 0,
            'profile': b.infer_profile(title, categories),
            'facts': b.explicit_facts(title),
            'resolver_source': 'preflight-snapshot',
        })
    seo_diag = _configure_seo(batch)
    return resolved, {
        'resolver_mode': 'preflight-snapshot',
        'snapshot_path': path,
        'snapshot_ok': True,
        'snapshot_rows': len(resolved),
        'expected_rows': expected_count,
        'seo_overrides': seo_diag,
    }


def _audit_live_resolve(batch):
    exact, by_slug, diag = r.build_audit_indexes(AUDIT)
    resolved = []
    seen = set()
    for spec in batch.get('products', []):
        expected = r.canonical(spec['url'])
        slug = r.product_slug(expected)
        pid = exact.get(expected) or by_slug.get(slug)
        source = 'audit'
        live = None
        if not pid:
            pid, live = r.live_store_lookup(expected)
            source = 'live-api'
        if not pid:
            raise RuntimeError(f'unresolved P{spec.get("priority")}: {expected}')
        if int(pid) in seen:
            raise RuntimeError(f'duplicate product id {pid}')
        seen.add(int(pid))
        current = b.store_product(int(pid))
        if b.canonical(current['url']) != b.canonical(expected):
            raise RuntimeError(f'url mismatch P{spec.get("priority")}: {current["url"]} != {expected}')
        title = b.norm(current['name'])
        if not title:
            raise RuntimeError(f'empty title for product {pid}')
        categories = current.get('categories') or []
        resolved.append({
            'priority': int(spec['priority']),
            'id': int(pid),
            'url': current['url'],
            'title': title,
            'sku': current.get('sku', ''),
            'categories': categories,
            'image_id': current.get('image_id') or 0,
            'profile': b.infer_profile(title, categories),
            'facts': b.explicit_facts(title),
            'resolver_source': source,
        })
    if len(resolved) != len(batch.get('products', [])):
        raise RuntimeError('resolution count mismatch')
    if len({x['id'] for x in resolved}) != len(resolved):
        raise RuntimeError('resolved IDs are not unique')
    diag['resolver_mode'] = 'audit-live'
    diag['seo_overrides'] = _configure_seo(batch)
    return resolved, diag


def resolve_all(batch):
    resolved, diag = _preflight_snapshot(batch)
    if resolved is not None:
        return resolved, diag
    return _audit_live_resolve(batch)


def hydrate_selected_live(selected, resolved):
    """Re-check only this chunk's products live before any write.

    The preflight snapshot supplies the current batch relationship graph. Each
    selected product is still fetched from the Store API immediately before
    processing so URL/title/category/image state is fresh and protected
    commerce fields are later snapshotted again inside b.process().
    """
    by_id = {int(x['id']): x for x in resolved}
    for item in selected:
        current = b.store_product(int(item['id']))
        if b.canonical(current.get('url')) != b.canonical(item.get('url')):
            raise RuntimeError(f'live URL changed before write P{item["priority"]}: {current.get("url")} != {item.get("url")}')
        title = b.norm(current.get('name'))
        if not title:
            raise RuntimeError(f'empty live title before write P{item["priority"]}')
        categories = current.get('categories') or []
        live_values = {
            'url': current.get('url'),
            'title': title,
            'sku': current.get('sku', ''),
            'categories': categories,
            'image_id': current.get('image_id') or 0,
            'profile': b.infer_profile(title, categories),
            'facts': b.explicit_facts(title),
            'resolver_source': 'preflight-snapshot+live-chunk-check',
        }
        item.update(live_values)
        if int(item['id']) in by_id:
            by_id[int(item['id'])].update(live_values)


def main():
    if len(sys.argv) != 5:
        raise SystemExit('usage: k21_parallel_batch_refresh.py batch.json outdir chunk_index chunk_count')
    batch_path, outdir, chunk_index, chunk_count = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    if chunk_index < 0 or chunk_count < 1 or chunk_index >= chunk_count:
        raise SystemExit('invalid chunk coordinates')
    batch = json.load(open(batch_path, encoding='utf-8'))
    products = batch.get('products', [])
    if not products:
        raise RuntimeError('empty product batch')
    priorities = [int(x['priority']) for x in products]
    if len(set(priorities)) != len(priorities):
        raise RuntimeError('duplicate priorities in batch')
    resolved, diag = resolve_all(batch)
    selected = [item for pos, item in enumerate(resolved) if pos % chunk_count == chunk_index]
    if not selected:
        raise RuntimeError(f'chunk {chunk_index} is empty')
    if diag.get('resolver_mode') == 'preflight-snapshot':
        hydrate_selected_live(selected, resolved)
        diag['live_chunk_rechecks'] = len(selected)

    Path(outdir).mkdir(parents=True, exist_ok=True)
    results = []
    errors = []
    for item in selected:
        print(f'K21 chunk={chunk_index}/{chunk_count} P{item["priority"]} id={item["id"]} {item["title"]}', flush=True)
        try:
            results.append(b.process(item, resolved, outdir))
        except Exception as exc:
            errors.append({
                'priority': item['priority'], 'id': item['id'], 'title': item['title'],
                'url': item['url'], 'error': str(exc)
            })
            print(f'ERROR P{item["priority"]}: {exc}', file=sys.stderr, flush=True)
        time.sleep(0.15)

    summary = {
        'ok': len(errors) == 0 and len(results) == len(selected) and all(x.get('validation_passed') for x in results),
        'batch': os.path.basename(batch_path),
        'batch_requested': len(products),
        'chunk_index': chunk_index,
        'chunk_count': chunk_count,
        'requested_in_chunk': len(selected),
        'processed': len(results),
        'passed': sum(1 for x in results if x.get('validation_passed')),
        'errors': errors,
        'image_alt_ok': sum(1 for x in results if x.get('media', {}).get('ok')),
        'extended_media_metadata_ok': sum(1 for x in results if x.get('media', {}).get('extended') and x.get('media', {}).get('ok')),
        'product_schema_detected': sum(1 for x in results if x.get('public_health', {}).get('product_schema')),
        'seo_overrides_applied': sorted(
            int(item['priority']) for item in selected if item.get('_seo_override_applied')
        ),
        'resolver_diagnostics': diag,
        'priorities': [x['priority'] for x in selected],
    }
    with open(os.path.join(outdir, 'chunk-summary.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if errors or not summary['ok']:
        raise SystemExit(3)


if __name__ == '__main__':
    main()
