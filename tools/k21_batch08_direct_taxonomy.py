#!/usr/bin/env python3
import base64
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

ALLOWED_CHANGES = {'category_ids', 'tag_ids', 'yoast_focuskw'}
PROTECTED_FIELDS = [
    'id', 'title', 'slug', 'status', 'url', 'featured_media', 'sku',
    'regular_price', 'sale_price', 'stock_status', 'manage_stock', 'stock_quantity'
]
SCOPE = 'products 351-400 only'


def load_json(path):
    return json.loads(pathlib.Path(path).read_text(encoding='utf-8'))


def write_json(path, data):
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def make_client():
    base = (os.environ.get('WP_BASE_URL') or '').rstrip('/')
    user = os.environ.get('WP_USERNAME') or ''
    app = os.environ.get('WP_APP_PASSWORD') or ''
    if not base or not user or not app:
        raise RuntimeError('WordPress Actions secrets are missing.')
    endpoint = base + '/wp-json/keshavarz20-ops/v2/execute'
    health = base + '/wp-json/keshavarz20-ops/v2/health'
    auth = base64.b64encode((user + ':' + app).encode('utf-8')).decode('ascii')
    headers = {
        'Authorization': 'Basic ' + auth,
        'Content-Type': 'application/json; charset=utf-8',
        'Accept': 'application/json',
        'User-Agent': 'k21-batch08-direct-taxonomy/1.0',
    }

    def request_json(url, method='GET', payload=None, timeout=180):
        data = None
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read().decode('utf-8')
                return json.loads(body)
        except urllib.error.HTTPError as exc:
            body = exc.read().decode('utf-8', errors='replace')
            raise RuntimeError(f'HTTP {exc.code}: {body[:2000]}') from exc

    def bridge(payload):
        return request_json(endpoint, 'POST', payload)

    return request_json, bridge, health


def bridge_list(bridge, page, per_page=100):
    r = bridge({
        'mode': 'list', 'resource': 'product',
        'query': {'status': 'any', 'per_page': int(per_page), 'page': int(page)},
        'changes': {}, 'confirm': False,
    })
    if not r.get('ok'):
        raise RuntimeError(f'Product list failed for page {page}: {r}')
    return r


def resolve_scope_ids(request, bridge):
    # Bridge ordering is intentionally not overridden: Batch positions follow the
    # live canonical product listing used by the other K21 batches.
    page4 = bridge_list(bridge, 4, 100)
    items = page4.get('items') or []
    if len(items) < 100:
        raise RuntimeError(f'Cannot resolve positions 351-400 safely: page4={len(items)}')

    first_half = [int(x['id']) for x in items[:50]]
    ids = [int(x['id']) for x in items[50:100]]
    if len(ids) != 50 or len(set(ids)) != 50:
        raise RuntimeError('Resolved Batch08 does not contain exactly 50 unique IDs.')

    guard = [int(x) for x in (request.get('guard_previous_ids') or [])]
    if guard and first_half != guard:
        raise RuntimeError('Ordering guard failed: live positions 301-350 no longer match the locked Batch07 IDs.')

    explicit = [int(x) for x in (request.get('ids') or [])]
    action = str(request.get('action', 'audit'))
    if action == 'apply' and not explicit:
        raise RuntimeError('Apply requires the 50 exact IDs frozen by a successful Batch08 audit.')
    if explicit and explicit != ids:
        raise RuntimeError('Explicit Batch08 IDs do not match live positions 351-400.')

    return ids, {
        'total': page4.get('total'),
        'total_pages': page4.get('total_pages'),
        'previous_guard_verified': bool(guard),
        'previous_ids': first_half,
        'resolved_ids': ids,
    }


def inspect_product(bridge, pid):
    r = bridge({'mode': 'inspect', 'resource': 'product', 'id': int(pid), 'changes': {}, 'query': {}, 'confirm': False})
    if not r.get('ok') or 'before' not in r:
        raise RuntimeError(f'Product inspect failed for {pid}: {r}')
    return r['before']


def inspect_term(bridge, resource, tid):
    r = bridge({'mode': 'inspect', 'resource': resource, 'id': int(tid), 'changes': {}, 'query': {}, 'confirm': False})
    if not r.get('ok') or 'before' not in r:
        raise RuntimeError(f'Term inspect failed for {resource}/{tid}: {r}')
    return r['before']


def audit(request, bridge, health_data):
    ids, resolution = resolve_scope_ids(request, bridge)
    products = []
    errors = []
    for pid in ids:
        try:
            products.append(inspect_product(bridge, pid))
        except Exception as exc:
            errors.append({'id': pid, 'type': 'inspect_failed', 'message': str(exc)})
        time.sleep(0.03)

    cat_ids = sorted({int(x) for p in products for x in (p.get('category_ids') or [])})
    tag_ids = sorted({int(x) for p in products for x in (p.get('tag_ids') or [])})
    categories = {}
    tags = {}
    for tid in cat_ids:
        try:
            categories[str(tid)] = inspect_term(bridge, 'product_category', tid)
        except Exception as exc:
            errors.append({'id': tid, 'type': 'category_term_inspect_failed', 'message': str(exc)})
    for tid in tag_ids:
        try:
            tags[str(tid)] = inspect_term(bridge, 'product_tag', tid)
        except Exception as exc:
            errors.append({'id': tid, 'type': 'tag_term_inspect_failed', 'message': str(exc)})

    return {
        'ok': len(products) == 50 and not errors,
        'action': 'audit',
        'scope': SCOPE,
        'request': request,
        'health': health_data,
        'resolution': resolution,
        'requested': len(ids),
        'products': products,
        'terms': {'product_category': categories, 'product_tag': tags},
        'errors': errors,
    }


def compare_declared(after, changes):
    mismatch = {}
    for key, expected in changes.items():
        actual = after.get(key)
        if key in ('category_ids', 'tag_ids'):
            a = sorted(int(x) for x in (actual or []))
            e = sorted(int(x) for x in (expected or []))
            if a != e:
                mismatch[key] = {'expected': expected, 'actual': actual}
        elif actual != expected:
            mismatch[key] = {'expected': expected, 'actual': actual}
    return mismatch


def apply(request, bridge, health_data):
    ids, resolution = resolve_scope_ids(request, bridge)
    plan_path = request.get('plan_path')
    if not plan_path:
        raise RuntimeError('plan_path is required for apply.')
    plan = load_json(plan_path)
    rows = plan.get('products') or []
    if len(rows) != 50:
        raise RuntimeError(f'Apply plan must contain exactly 50 rows; got {len(rows)}.')
    plan_ids = [int(x['id']) for x in rows]
    if len(set(plan_ids)) != 50 or plan_ids != ids:
        raise RuntimeError('Apply plan IDs do not exactly match the frozen live Batch08 positions 351-400 in order.')

    out = []
    errors = []
    for row in rows:
        pid = int(row['id'])
        changes = row.get('changes') or {}
        unknown = set(changes) - ALLOWED_CHANGES
        if unknown:
            errors.append({'id': pid, 'type': 'forbidden_change_keys', 'keys': sorted(unknown)})
            out.append({'id': pid, 'status': 'FAIL_FORBIDDEN', 'changes': changes})
            continue
        try:
            before = inspect_product(bridge, pid)
            expected = row.get('expected') or {}
            baseline_mismatch = {
                k: {'expected': v, 'actual': before.get(k)}
                for k, v in expected.items() if before.get(k) != v
            }
            if baseline_mismatch:
                errors.append({'id': pid, 'type': 'baseline_mismatch', 'fields': baseline_mismatch})
                out.append({'id': pid, 'status': 'FAIL_BASELINE', 'before': before, 'changes': changes})
                continue

            if not changes:
                out.append({'id': pid, 'status': 'PASS_NO_OP', 'before': before, 'after': before, 'changes': {}})
                continue

            applied = bridge({'mode': 'apply', 'resource': 'product', 'id': pid, 'changes': changes, 'query': {}, 'confirm': True})
            if not applied.get('ok'):
                errors.append({'id': pid, 'type': 'apply_failed', 'response': applied})
                out.append({'id': pid, 'status': 'FAIL_APPLY', 'before': before, 'changes': changes})
                continue

            after = inspect_product(bridge, pid)
            protected_changes = {
                k: {'before': before.get(k), 'after': after.get(k)}
                for k in PROTECTED_FIELDS if before.get(k) != after.get(k)
            }
            declared_mismatch = compare_declared(after, changes)
            if protected_changes or declared_mismatch:
                errors.append({
                    'id': pid, 'type': 'readback_mismatch',
                    'protected': protected_changes, 'declared': declared_mismatch,
                })
                status = 'FAIL_READBACK'
            else:
                status = 'PASS_UPDATED'
            out.append({'id': pid, 'status': status, 'before': before, 'after': after, 'changes': changes})
        except Exception as exc:
            errors.append({'id': pid, 'type': 'exception', 'message': str(exc)})
            out.append({'id': pid, 'status': 'FAIL_EXCEPTION', 'changes': changes})
        time.sleep(0.03)

    ok = len(out) == 50 and not errors and all(x.get('status') in ('PASS_UPDATED', 'PASS_NO_OP') for x in out)
    return {
        'ok': ok,
        'action': 'apply',
        'scope': SCOPE,
        'request': request,
        'health': health_data,
        'resolution': resolution,
        'requested': len(ids),
        'products': out,
        'errors': errors,
    }


def main():
    if len(sys.argv) != 3:
        raise SystemExit('usage: k21_batch08_direct_taxonomy.py request.json result.json')
    request_path, result_path = sys.argv[1:]
    request = load_json(request_path)
    request_json, bridge, health_url = make_client()
    health_data = request_json(health_url, 'GET', None, 120)
    if not health_data.get('ok'):
        raise RuntimeError(f'Bridge health failed: {health_data}')
    action = request.get('action', 'audit')
    if action == 'audit':
        result = audit(request, bridge, health_data)
    elif action == 'apply':
        result = apply(request, bridge, health_data)
    else:
        raise RuntimeError(f'Unsupported action: {action}')
    write_json(result_path, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('products', 'terms')}, ensure_ascii=False, indent=2))
    if not result.get('ok'):
        raise SystemExit(3)


if __name__ == '__main__':
    main()
