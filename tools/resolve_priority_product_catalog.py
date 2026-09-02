#!/usr/bin/env python3
import json
import os
import re
import sys
import urllib.parse
import urllib.request

BASE = os.environ.get('WP_BASE_URL', 'https://keshavarz20.com').rstrip('/')
AUDIT = os.environ.get('K20_AUDIT', 'catalog-audit-results/2026-09-02-full-published-products-fast.json')


def canonical(url):
    p = urllib.parse.urlsplit(str(url or '').strip())
    if not p.netloc:
        return ''
    path = urllib.parse.unquote(p.path).rstrip('/') + '/'
    return f'{p.scheme.lower()}://{p.netloc.lower()}{path}'


def product_slug(url):
    try:
        return urllib.parse.unquote(urllib.parse.urlsplit(str(url)).path.rstrip('/').split('/')[-1]).strip()
    except Exception:
        return ''


def int_id(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int) and value > 0:
        return value
    if isinstance(value, str) and value.isdigit() and int(value) > 0:
        return int(value)
    return None


def get_json(url):
    req = urllib.request.Request(url, headers={'User-Agent':'Keshavarz20CatalogResolver/2.0'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode('utf-8'))


def candidate_id(d):
    for key in ('id', 'ID', 'product_id', 'post_id', 'wp_id'):
        pid = int_id(d.get(key))
        if pid:
            return pid
    return None


def candidate_urls(d):
    vals = []
    for key, value in d.items():
        if not isinstance(value, str):
            continue
        kl = str(key).lower()
        if '/product/' in value or kl in ('url','permalink','link','product_url','canonical','canonical_url'):
            c = canonical(value)
            if c and '/product/' in urllib.parse.urlsplit(c).path:
                vals.append(c)
    return vals


def candidate_slugs(d):
    vals = []
    for key in ('slug','product_slug','post_name'):
        value = d.get(key)
        if isinstance(value, str) and value.strip():
            vals.append(urllib.parse.unquote(value).strip().strip('/'))
    for u in candidate_urls(d):
        s = product_slug(u)
        if s:
            vals.append(s)
    return vals


def walk(obj):
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from walk(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from walk(value)


def build_audit_indexes(path):
    exact = {}
    by_slug = {}
    diagnostics = {'objects':0, 'objects_with_id':0, 'url_pairs':0, 'slug_pairs':0}
    if not os.path.exists(path):
        diagnostics['missing_audit'] = path
        return exact, by_slug, diagnostics
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    for d in walk(data):
        diagnostics['objects'] += 1
        pid = candidate_id(d)
        if not pid:
            continue
        diagnostics['objects_with_id'] += 1
        for url in candidate_urls(d):
            exact[url] = pid
            diagnostics['url_pairs'] += 1
        for slug in candidate_slugs(d):
            by_slug[slug] = pid
            diagnostics['slug_pairs'] += 1
    return exact, by_slug, diagnostics


def live_store_lookup(expected):
    slug = product_slug(expected)
    endpoints = [
        BASE + '/wp-json/wc/store/v1/products?slug=' + urllib.parse.quote(slug, safe=''),
        BASE + '/wp-json/wp/v2/product?slug=' + urllib.parse.quote(slug, safe='') + '&per_page=10',
    ]
    for endpoint in endpoints:
        try:
            data = get_json(endpoint)
        except Exception:
            continue
        if isinstance(data, dict):
            data = [data]
        if not isinstance(data, list):
            continue
        for p in data:
            if not isinstance(p, dict):
                continue
            pid = candidate_id(p)
            urls = candidate_urls(p)
            if pid and (expected in urls or slug in candidate_slugs(p)):
                return pid, p
    return None, None


def main():
    if len(sys.argv) != 3:
        raise SystemExit('usage: resolve_priority_product_catalog.py batch.json output.json')
    batch = json.load(open(sys.argv[1], encoding='utf-8'))
    exact, by_slug, diag = build_audit_indexes(AUDIT)
    print('audit-index ' + json.dumps(diag, ensure_ascii=False), flush=True)

    rows = []
    seen = set()
    unresolved = []
    for spec in batch.get('products', []):
        priority = spec.get('priority')
        expected = canonical(spec['url'])
        slug = product_slug(expected)
        pid = exact.get(expected) or by_slug.get(slug)
        source = 'audit'
        live = None
        if not pid:
            pid, live = live_store_lookup(expected)
            source = 'live-api'
        if not pid:
            unresolved.append({'priority':priority,'url':expected,'slug':slug})
            print(f'UNRESOLVED P{priority}: {expected}', flush=True)
            continue
        if pid in seen:
            raise RuntimeError(f'duplicate resolved product id {pid} at P{priority}')
        seen.add(pid)
        row = {'id':int(pid),'url':expected,'priority':priority,'name':(live or {}).get('name',''),'source':source}
        rows.append(row)
        print(f'P{priority} -> {pid} [{source}] {expected}', flush=True)

    if unresolved:
        raise RuntimeError('unresolved products: ' + json.dumps(unresolved, ensure_ascii=False))
    if len(rows) != 50 or len(seen) != 50:
        raise RuntimeError(f'expected exactly 50 unique products, got {len(rows)} rows / {len(seen)} ids')
    with open(sys.argv[2], 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    print(json.dumps({'ok':True,'count':len(rows),'audit':diag}, ensure_ascii=False))


if __name__ == '__main__':
    main()
