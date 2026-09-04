#!/usr/bin/env python3
"""Strict read-only K21 preflight for resume batches of any non-zero size.

This module intentionally reuses the proven classification and dry-render
contracts from k21_batch_preflight.py while removing only the historical
exactly-50 assumption. No WordPress write endpoint is called here.
"""
import json
import os
import sys
from pathlib import Path

import k21_batch_preflight as p
import k21_parallel_batch_refresh as runner


def main():
    if len(sys.argv) != 3:
        raise SystemExit('usage: k21_batch_preflight_resume.py batch.json out.json')
    batch_path, out_path = sys.argv[1:3]
    batch = json.load(open(batch_path, encoding='utf-8'))
    products = batch.get('products') or []
    expected_count = len(products)
    if expected_count < 1:
        raise RuntimeError('empty resume batch')
    if expected_count > 200:
        raise RuntimeError(f'resume batch safety limit exceeded: {expected_count}')

    priorities = [int(x['priority']) for x in products]
    if len(set(priorities)) != expected_count:
        raise RuntimeError('duplicate priorities in resume batch')

    resolved, diagnostics = runner._audit_live_resolve(batch)
    errors = []
    warnings = []
    rows = []
    counts = {
        'equipment': 0,
        'agri_input': 0,
        'seed_input': 0,
        'pesticide_input': 0,
        'plant_material': 0,
        'spray_adjuvant': 0,
        'growing_media': 0,
        'other': 0,
    }

    for item in resolved:
        title = item['title']
        t = p.norm(title)
        family = (item.get('profile') or {}).get('family') or ''
        categories = item.get('categories') or []
        is_seed = p.seed_like(title)
        is_pesticide = p.pesticide_like(title)
        is_spray_adjuvant = p.spray_adjuvant_like(title)
        is_growing_media = p.growing_media_like(title, categories)
        is_misc_equipment = p.misc_equipment_like(title)
        nursery_equipment_like = any(term in t for term in p.NURSERY_EQUIPMENT_TERMS)
        is_nursery = p.nursery_like(categories) and not nursery_equipment_like and not is_growing_media
        equipment_like = (
            any(term in t for term in p.EQUIPMENT_TITLE_TERMS)
            and not is_seed
            and not is_pesticide
            and not is_nursery
            and not is_spray_adjuvant
            and not is_growing_media
        )
        agri_like = (
            any(term in t for term in p.AGRI_TITLE_TERMS)
            and not is_seed
            and not is_pesticide
            and not is_nursery
            and not nursery_equipment_like
            and not is_spray_adjuvant
            and not is_growing_media
        )

        if family in (
            'agri_input', 'seed_input', 'pesticide_input', 'plant_material',
            'spray_adjuvant', 'growing_media'
        ):
            counts[family] += 1
        elif family in ('nursery_equipment', 'misc_equipment') or equipment_like:
            counts['equipment'] += 1
        else:
            counts['other'] += 1

        route_checks = [
            (is_seed and family != 'seed_input', 'seed_route_mismatch'),
            (is_pesticide and family != 'pesticide_input', 'pesticide_route_mismatch'),
            (is_spray_adjuvant and family != 'spray_adjuvant', 'spray_adjuvant_route_mismatch'),
            (is_growing_media and family != 'growing_media', 'growing_media_route_mismatch'),
            (is_nursery and family != 'plant_material', 'nursery_route_mismatch'),
            (nursery_equipment_like and family != 'nursery_equipment', 'nursery_equipment_route_mismatch'),
            (is_misc_equipment and family != 'misc_equipment', 'misc_equipment_route_mismatch'),
            (
                equipment_like and family in (
                    'agri_input', 'seed_input', 'pesticide_input', 'plant_material',
                    'spray_adjuvant', 'growing_media'
                ),
                'equipment_routed_as_agricultural_input',
            ),
            (agri_like and family != 'agri_input', 'fertilizer_route_mismatch'),
        ]
        for failed, kind in route_checks:
            if failed:
                errors.append({
                    'priority': item['priority'],
                    'id': item['id'],
                    'type': kind,
                    'title': title,
                    'family': family,
                    'categories': categories,
                })

        recognized = (
            is_seed or is_pesticide or is_spray_adjuvant or is_growing_media
            or is_nursery or nursery_equipment_like or is_misc_equipment
            or equipment_like or agri_like
        )
        if not recognized:
            warnings.append({
                'priority': item['priority'],
                'id': item['id'],
                'type': 'classification_relies_on_live_category_or_generic_title',
                'title': title,
                'family': family,
                'categories': categories,
            })

        render_problems, render_metrics = p.dry_render_contract(item, resolved)
        for problem in render_problems:
            errors.append({
                'priority': item['priority'],
                'id': item['id'],
                'title': title,
                'family': family,
                'categories': categories,
                **problem,
            })

        rows.append({
            'priority': item['priority'],
            'id': item['id'],
            'url': item['url'],
            'title': title,
            'categories': categories,
            'family': family,
            'profile': (item.get('profile') or {}).get('label'),
            'facts': item.get('facts') or {},
            'resolver_source': item.get('resolver_source'),
            'dry_render': render_metrics,
            'evidence': {
                'equipment_like': equipment_like,
                'agri_like': agri_like,
                'seed_like': is_seed,
                'pesticide_like': is_pesticide,
                'spray_adjuvant_like': is_spray_adjuvant,
                'growing_media_like': is_growing_media,
                'misc_equipment_like': is_misc_equipment,
                'nursery_like': is_nursery,
                'nursery_equipment_like': nursery_equipment_like,
            },
        })

    duplicate_ids = sorted({
        x['id'] for x in rows if sum(1 for y in rows if y['id'] == x['id']) > 1
    })
    if duplicate_ids:
        errors.append({'type': 'duplicate_product_ids', 'ids': duplicate_ids})

    expected_routes = batch.get('expected_routes') or {}
    route_counts_match = True
    if expected_routes:
        normalized_expected = {str(k): int(v) for k, v in expected_routes.items()}
        actual = {k: int(counts.get(k, 0)) for k in normalized_expected}
        if actual != normalized_expected:
            route_counts_match = False
            errors.append({
                'type': 'expected_route_counts_mismatch',
                'expected': normalized_expected,
                'actual': actual,
            })

    render_error_types = {
        'render_contract_invalid', 'render_content_too_short',
        'render_faq_contract_invalid', 'render_forbidden_phrase',
        'seo_contract_invalid', 'render_exception'
    }
    route_error_types = {
        'seed_route_mismatch', 'pesticide_route_mismatch',
        'spray_adjuvant_route_mismatch', 'growing_media_route_mismatch',
        'nursery_route_mismatch', 'nursery_equipment_route_mismatch',
        'misc_equipment_route_mismatch', 'equipment_routed_as_agricultural_input',
        'fertilizer_route_mismatch', 'expected_route_counts_mismatch'
    }
    result = {
        'ok': not errors and len(resolved) == expected_count and len(rows) == expected_count,
        'batch': os.path.basename(batch_path),
        'requested': expected_count,
        'resolved': len(resolved),
        'errors': errors,
        'warnings': warnings,
        'resolver_diagnostics': diagnostics,
        'route_counts': counts,
        'expected_routes': expected_routes,
        'route_counts_match': route_counts_match,
        'dry_render_ok': not any(e.get('type') in render_error_types for e in errors),
        'dry_render_checked': len(rows),
        'specialty_route_guard_ok': not any(e.get('type') in route_error_types for e in errors),
        'duplicate_product_ids': duplicate_ids,
        'products': rows,
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    json.dump(result, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(json.dumps({k: v for k, v in result.items() if k != 'products'}, ensure_ascii=False, indent=2))
    if not result['ok']:
        raise SystemExit(3)


if __name__ == '__main__':
    main()
