#!/usr/bin/env python3
import json
import os
import sys
from pathlib import Path

import k21_parallel_batch_refresh as runner

AGRI_TITLE_TERMS = (
    'کود', 'هیومیک', 'آمینو', 'آمینوتاپ', 'نیترات', 'فسفیت', 'فسفر', 'پتاسیم',
    'کلات', 'جلبک', 'فروت ست', 'فروت‌ست', 'xgreen', 'ایکس گرین', 'bellona',
    'بلونا', 'shenzhen', 'شنژن', 'room', 'گرومور', 'grow more', 'بیوفارم',
    'beau farm', 'ترینوکس', 'میکرونوا', 'فرتینوکس', 'فوسکا', 'مگاهومات'
)
EQUIPMENT_TITLE_TERMS = (
    'فلنج', 'فلنچ', 'لوله', 'شیر', 'کمربند', 'سوپاپ', 'سر شلنگی', 'سرشلنگی',
    'چهارراه آهنی', 'چهار راه آهنی', 'تبدیل آهنی', 'مغزی', 'چپقی', 'کورکن', 'کپ رزوه'
)

def norm(x):
    return runner.b.norm(x).lower()


def main():
    if len(sys.argv) != 3:
        raise SystemExit('usage: k21_batch_preflight.py batch.json out.json')
    batch_path, out_path = sys.argv[1:3]
    batch = json.load(open(batch_path, encoding='utf-8'))
    products = batch.get('products') or []
    if len(products) != 50:
        raise RuntimeError(f'expected exactly 50 products, got {len(products)}')

    resolved, diagnostics = runner.resolve_all(batch)
    errors = []
    warnings = []
    rows = []
    for item in resolved:
        title = item['title']
        t = norm(title)
        family = (item.get('profile') or {}).get('family') or ''
        categories = item.get('categories') or []
        equipment_like = any(term in t for term in EQUIPMENT_TITLE_TERMS)
        agri_like = any(term in t for term in AGRI_TITLE_TERMS)

        if equipment_like and family == 'agri_input':
            errors.append({
                'priority': item['priority'], 'id': item['id'], 'type': 'equipment_routed_as_agri',
                'title': title, 'categories': categories,
            })
        if agri_like and family != 'agri_input':
            errors.append({
                'priority': item['priority'], 'id': item['id'], 'type': 'agri_routed_as_equipment',
                'title': title, 'categories': categories,
            })
        if not equipment_like and not agri_like:
            warnings.append({
                'priority': item['priority'], 'id': item['id'], 'type': 'classification_relies_on_live_category_or_generic_title',
                'title': title, 'family': family, 'categories': categories,
            })

        rows.append({
            'priority': item['priority'], 'id': item['id'], 'url': item['url'], 'title': title,
            'categories': categories, 'family': family, 'profile': (item.get('profile') or {}).get('label'),
            'facts': item.get('facts') or {}, 'resolver_source': item.get('resolver_source'),
        })

    result = {
        'ok': not errors and len(resolved) == 50,
        'batch': os.path.basename(batch_path),
        'requested': len(products), 'resolved': len(resolved),
        'errors': errors, 'warnings': warnings, 'resolver_diagnostics': diagnostics,
        'products': rows,
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    json.dump(result, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(json.dumps({k:v for k,v in result.items() if k != 'products'}, ensure_ascii=False, indent=2))
    if not result['ok']:
        raise SystemExit(3)

if __name__ == '__main__':
    main()
