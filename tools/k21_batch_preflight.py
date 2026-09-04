#!/usr/bin/env python3
import json
import os
import re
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
    'چهارراه آهنی', 'چهار راه آهنی', 'تبدیل آهنی', 'تبدیل دنده', 'مغزی', 'چپقی', 'کورکن', 'کپ رزوه',
    'بابلر', 'قطره چکان', 'قطره‌چکان', 'دریپر', 'دريپر', 'آبپاش', 'فیلتر', 'اتصال', 'انشعاب', 'بست',
    'سر شیلنگ', 'سر شيلنگ', 'سرشلنگ', 'رایزر', 'رايزر', 'درپوش', 'سوپاپ',
    'پمپ', 'موتور برق', 'موتور جوش', 'ست کنترل', 'درایور', 'پیچگوشتی', 'پیچ گوشتی',
    'دریل', 'مته', 'ابزار', 'سینی نشاء', 'سینی نشا', 'سيني نشاء', 'سيني نشا',
    'واشر', 'پانچر', 'پیچ و مهره', 'کپسول زیرسطحی', 'کپسول زیر سطحی'
)
NURSERY_EQUIPMENT_TERMS = ('سینی نشاء', 'سینی نشا', 'سيني نشاء', 'سيني نشا')
GROWING_MEDIA_TERMS = ('پرلیت', 'کوکوپیت', 'کوکو پیت', 'cocopeat', 'coco peat')


def norm(x):
    return (runner.b.norm(x).lower().replace('ك', 'ک').replace('ي', 'ی').replace('ى', 'ی').replace('\u200c', ' '))


def seed_like(title):
    t = norm(title)
    return 'بذر' in t or bool(re.search(r'(^|[\s\-_/])seed([\s\-_/]|$)', t))


def pesticide_like(title):
    t = norm(title).replace('-', ' ')
    if 'مانکوزب' in t or 'mancozeb' in t:
        return True
    if bool(re.search(r'(^|[\s_/])سم([\s_/]|$)', t)):
        return True
    return bool(re.search(r'(?:^|\s)(?:حشره|علف|قارچ|کنه)\s*کش(?:\s|$)', t))


def spray_adjuvant_like(title):
    t = norm(title)
    return 'صابون محلول پاشی' in t or 'صابون محلولپاشی' in t or 'صابون محلول پاش' in t


def growing_media_like(title, categories=None):
    t = norm(title)
    cats = ' '.join(norm(x) for x in (categories or []))
    return any(term in t for term in GROWING_MEDIA_TERMS) or 'بستر کشت' in cats


def misc_equipment_like(title):
    t = norm(title)
    return (
        'واشر' in t or 'پیچ و مهره' in t or 'پانچر' in t
        or 'کپسول زیرسطحی' in t or 'کپسول زیر سطحی' in t
    )


def nursery_like(categories):
    cats = ' '.join(norm(x) for x in (categories or []))
    return 'نشاء' in cats or 'نشا' in cats


def dry_render_contract(item, resolved):
    """Render content and SEO in memory only; never call apply/write endpoints."""
    problems = []
    metrics = {}
    try:
        rendered = runner.b.render_product(item, resolved)
        if not isinstance(rendered, tuple) or len(rendered) != 4:
            return [{'type': 'render_contract_invalid', 'detail': f'expected 4-tuple, got {type(rendered).__name__}/{len(rendered) if isinstance(rendered, tuple) else "n/a"}'}], metrics
        body, short, related, faqs = rendered
        body_words = runner.b.word_count(body)
        short_words = runner.b.word_count(short)
        metrics.update({
            'body_word_count': body_words,
            'short_word_count': short_words,
            'faq_count': len(faqs) if isinstance(faqs, list) else -1,
            'details_count': str(body).count('<details'),
            'related_count': len(related) if isinstance(related, list) else -1,
        })
        if body_words < 760 or short_words < 70:
            problems.append({'type': 'render_content_too_short', 'body_words': body_words, 'short_words': short_words})
        if not isinstance(faqs, list) or len(faqs) != 8 or str(body).count('<details') != 8:
            problems.append({'type': 'render_faq_contract_invalid', 'faq_count': metrics['faq_count'], 'details_count': metrics['details_count']})
        visible = runner.b.strip_tags(str(body) + ' ' + str(short))
        hits = [token for token in runner.b.FORBIDDEN if token and token in visible]
        if hits:
            problems.append({'type': 'render_forbidden_phrase', 'hits': hits})
        seo = runner.b.seo_fields(item)
        if not isinstance(seo, tuple) or len(seo) != 3 or not all(runner.b.norm(x) for x in seo):
            problems.append({'type': 'seo_contract_invalid'})
        else:
            metrics['seo_title_len'] = len(str(seo[0]))
            metrics['meta_len'] = len(str(seo[1]))
            metrics['focus_len'] = len(str(seo[2]))
    except Exception as exc:
        problems.append({'type': 'render_exception', 'detail': str(exc)})
    return problems, metrics


def main():
    if len(sys.argv) != 3:
        raise SystemExit('usage: k21_batch_preflight.py batch.json out.json')
    batch_path, out_path = sys.argv[1:3]
    batch = json.load(open(batch_path, encoding='utf-8'))
    products = batch.get('products') or []
    if len(products) != 50:
        raise RuntimeError(f'expected exactly 50 products, got {len(products)}')

    resolved, diagnostics = runner._audit_live_resolve(batch)
    errors = []
    warnings = []
    rows = []
    counts = {
        'equipment': 0, 'agri_input': 0, 'seed_input': 0, 'pesticide_input': 0,
        'plant_material': 0, 'spray_adjuvant': 0, 'growing_media': 0, 'other': 0
    }

    for item in resolved:
        title = item['title']
        t = norm(title)
        family = (item.get('profile') or {}).get('family') or ''
        categories = item.get('categories') or []
        is_seed = seed_like(title)
        is_pesticide = pesticide_like(title)
        is_spray_adjuvant = spray_adjuvant_like(title)
        is_growing_media = growing_media_like(title, categories)
        is_misc_equipment = misc_equipment_like(title)
        nursery_equipment_like = any(term in t for term in NURSERY_EQUIPMENT_TERMS)
        is_nursery = nursery_like(categories) and not nursery_equipment_like and not is_growing_media
        equipment_like = (
            any(term in t for term in EQUIPMENT_TITLE_TERMS)
            and not is_seed and not is_pesticide and not is_nursery
            and not is_spray_adjuvant and not is_growing_media
        )
        agri_like = (
            any(term in t for term in AGRI_TITLE_TERMS)
            and not is_seed and not is_pesticide and not is_nursery
            and not nursery_equipment_like and not is_spray_adjuvant and not is_growing_media
        )

        if family in ('agri_input', 'seed_input', 'pesticide_input', 'plant_material', 'spray_adjuvant', 'growing_media'):
            counts[family] += 1
        elif family in ('nursery_equipment', 'misc_equipment') or equipment_like:
            counts['equipment'] += 1
        else:
            counts['other'] += 1

        if is_seed and family != 'seed_input':
            errors.append({'priority': item['priority'], 'id': item['id'], 'type': 'seed_route_mismatch', 'title': title, 'family': family, 'categories': categories})
        if is_pesticide and family != 'pesticide_input':
            errors.append({'priority': item['priority'], 'id': item['id'], 'type': 'pesticide_route_mismatch', 'title': title, 'family': family, 'categories': categories})
        if is_spray_adjuvant and family != 'spray_adjuvant':
            errors.append({'priority': item['priority'], 'id': item['id'], 'type': 'spray_adjuvant_route_mismatch', 'title': title, 'family': family, 'categories': categories})
        if is_growing_media and family != 'growing_media':
            errors.append({'priority': item['priority'], 'id': item['id'], 'type': 'growing_media_route_mismatch', 'title': title, 'family': family, 'categories': categories})
        if is_nursery and family != 'plant_material':
            errors.append({'priority': item['priority'], 'id': item['id'], 'type': 'nursery_route_mismatch', 'title': title, 'family': family, 'categories': categories})
        if nursery_equipment_like and family != 'nursery_equipment':
            errors.append({'priority': item['priority'], 'id': item['id'], 'type': 'nursery_equipment_route_mismatch', 'title': title, 'family': family, 'categories': categories})
        if is_misc_equipment and family != 'misc_equipment':
            errors.append({'priority': item['priority'], 'id': item['id'], 'type': 'misc_equipment_route_mismatch', 'title': title, 'family': family, 'categories': categories})
        if equipment_like and family in ('agri_input', 'seed_input', 'pesticide_input', 'plant_material', 'spray_adjuvant', 'growing_media'):
            errors.append({'priority': item['priority'], 'id': item['id'], 'type': 'equipment_routed_as_agricultural_input', 'title': title, 'family': family, 'categories': categories})
        if agri_like and family != 'agri_input':
            errors.append({'priority': item['priority'], 'id': item['id'], 'type': 'fertilizer_route_mismatch', 'title': title, 'family': family, 'categories': categories})

        recognized = (
            is_seed or is_pesticide or is_spray_adjuvant or is_growing_media or is_nursery
            or nursery_equipment_like or is_misc_equipment or equipment_like or agri_like
        )
        if not recognized:
            warnings.append({'priority': item['priority'], 'id': item['id'], 'type': 'classification_relies_on_live_category_or_generic_title', 'title': title, 'family': family, 'categories': categories})

        render_problems, render_metrics = dry_render_contract(item, resolved)
        for problem in render_problems:
            errors.append({
                'priority': item['priority'], 'id': item['id'], 'title': title,
                'family': family, 'categories': categories, **problem
            })

        rows.append({
            'priority': item['priority'], 'id': item['id'], 'url': item['url'], 'title': title,
            'categories': categories, 'family': family, 'profile': (item.get('profile') or {}).get('label'),
            'facts': item.get('facts') or {}, 'resolver_source': item.get('resolver_source'),
            'dry_render': render_metrics,
            'evidence': {
                'equipment_like': equipment_like, 'agri_like': agri_like, 'seed_like': is_seed,
                'pesticide_like': is_pesticide, 'spray_adjuvant_like': is_spray_adjuvant,
                'growing_media_like': is_growing_media, 'misc_equipment_like': is_misc_equipment,
                'nursery_like': is_nursery, 'nursery_equipment_like': nursery_equipment_like
            },
        })

    duplicate_ids = sorted({x['id'] for x in rows if sum(1 for y in rows if y['id'] == x['id']) > 1})
    if duplicate_ids:
        errors.append({'type': 'duplicate_product_ids', 'ids': duplicate_ids})

    expected_routes = batch.get('expected_routes') or {}
    route_counts_match = True
    if expected_routes:
        normalized_expected = {str(k): int(v) for k, v in expected_routes.items()}
        actual = {k: int(counts.get(k, 0)) for k in normalized_expected}
        if actual != normalized_expected:
            route_counts_match = False
            errors.append({'type': 'expected_route_counts_mismatch', 'expected': normalized_expected, 'actual': actual})

    render_error_types = {'render_contract_invalid', 'render_content_too_short', 'render_faq_contract_invalid', 'render_forbidden_phrase', 'seo_contract_invalid', 'render_exception'}
    result = {
        'ok': not errors and len(resolved) == 50,
        'batch': os.path.basename(batch_path), 'requested': len(products), 'resolved': len(resolved),
        'errors': errors, 'warnings': warnings, 'resolver_diagnostics': diagnostics,
        'route_counts': counts, 'expected_routes': expected_routes, 'route_counts_match': route_counts_match,
        'dry_render_ok': not any(e.get('type') in render_error_types for e in errors),
        'dry_render_checked': len(rows),
        'specialty_route_guard_ok': not any(e.get('type') in (
            'seed_route_mismatch', 'pesticide_route_mismatch', 'spray_adjuvant_route_mismatch',
            'growing_media_route_mismatch', 'nursery_route_mismatch', 'nursery_equipment_route_mismatch',
            'misc_equipment_route_mismatch', 'equipment_routed_as_agricultural_input',
            'fertilizer_route_mismatch', 'expected_route_counts_mismatch') for e in errors),
        'duplicate_product_ids': duplicate_ids, 'products': rows,
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    json.dump(result, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(json.dumps({k:v for k,v in result.items() if k != 'products'}, ensure_ascii=False, indent=2))
    if not result['ok']:
        raise SystemExit(3)

if __name__ == '__main__':
    main()
