#!/usr/bin/env python3
import json
import sys
import urllib.parse
import urllib.request

BASE = 'https://keshavarz20.com'


def canonical(url):
    p = urllib.parse.urlsplit(str(url or '').strip())
    path = urllib.parse.unquote(p.path).rstrip('/') + '/'
    return f'{p.scheme.lower()}://{p.netloc.lower()}{path}'


def get_json(url):
    req = urllib.request.Request(url, headers={'User-Agent':'Keshavarz20LiveCatalogResolver/1.0'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode('utf-8'))


def main():
    if len(sys.argv) != 3:
        raise SystemExit('usage: resolve_priority_product_catalog.py batch.json output.json')
    batch = json.load(open(sys.argv[1], encoding='utf-8'))
    rows = []
    seen = set()
    for spec in batch.get('products', []):
        expected = canonical(spec['url'])
        slug = urllib.parse.unquote(urllib.parse.urlsplit(spec['url']).path.rstrip('/').split('/')[-1])
        endpoint = BASE + '/wp-json/wc/store/v1/products?slug=' + urllib.parse.quote(slug, safe='')
        data = get_json(endpoint)
        matches = [p for p in data if canonical(p.get('permalink','')) == expected]
        if len(matches) != 1:
            raise RuntimeError(f'P{spec.get("priority")} live slug resolution expected 1 exact match, got {len(matches)}: {expected}')
        p = matches[0]
        pid = int(p['id'])
        if pid in seen:
            raise RuntimeError(f'duplicate live product id {pid} at P{spec.get("priority")}')
        seen.add(pid)
        rows.append({'id':pid,'url':p['permalink'],'priority':spec.get('priority'),'name':p.get('name','')})
        print(f'P{spec.get("priority")} -> {pid} {p.get("name","")}', flush=True)
    if len(rows) != 50:
        raise RuntimeError(f'expected exactly 50 live products, got {len(rows)}')
    with open(sys.argv[2], 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    print(json.dumps({'ok':True,'count':len(rows)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
