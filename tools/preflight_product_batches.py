#!/usr/bin/env python3
import ast
import json
import sys
from pathlib import Path

if len(sys.argv) < 3:
    raise SystemExit('usage: preflight_product_batches.py BUILDER.py BATCH.json [BATCH.json ...]')

builder_path = Path(sys.argv[1])
src = builder_path.read_text(encoding='utf-8')
tree = ast.parse(src)

func_nodes = {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
family_map = {}
for node in tree.body:
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == 'FAMILY' and isinstance(node.value, ast.Dict):
                for k, v in zip(node.value.keys, node.value.values):
                    if isinstance(k, ast.Constant) and isinstance(k.value, str) and isinstance(v, ast.Name):
                        family_map[k.value] = v.id

def direct_spec_keys(fn_name):
    node = func_nodes.get(fn_name)
    if not node:
        return set()
    keys = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id == 'spec':
            sl = n.slice
            if isinstance(sl, ast.Constant) and isinstance(sl.value, str):
                keys.add(sl.value)
    return keys

def called_local_functions(fn_name):
    node = func_nodes.get(fn_name)
    if not node:
        return set()
    names = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in func_nodes:
            names.add(n.func.id)
    return names

def recursive_spec_keys(fn_name, seen=None):
    if seen is None:
        seen = set()
    if fn_name in seen:
        return set()
    seen.add(fn_name)
    keys = set(direct_spec_keys(fn_name))
    for callee in called_local_functions(fn_name):
        keys.update(recursive_spec_keys(callee, seen))
    return keys

# Keys referenced directly by process() are required for every product.
common_required = direct_spec_keys('process')
required = {
    fam: common_required | recursive_spec_keys(fn)
    for fam, fn in family_map.items()
}

print('Builder common schema:', sorted(common_required))
print('Builder family schema including helper dependencies:')
for fam in sorted(required):
    print(f'  {fam}: {sorted(required[fam])}')

errors = []
for batch_name in sys.argv[2:]:
    batch_path = Path(batch_name)
    data = json.loads(batch_path.read_text(encoding='utf-8'))
    products = data.get('products', [])
    if not isinstance(products, list) or not products:
        errors.append(f'{batch_path}: products must be a non-empty list')
        continue
    seen_ids = set()
    for i, spec in enumerate(products, 1):
        if not isinstance(spec, dict):
            errors.append(f'{batch_path}: product #{i} is not an object')
            continue
        pid = spec.get('id')
        if pid in seen_ids:
            errors.append(f'{batch_path}: duplicate product id={pid}')
        seen_ids.add(pid)
        fam = spec.get('family')
        if fam not in required:
            errors.append(f'{batch_path}: product #{i} id={pid} unknown family={fam!r}')
            continue
        missing = sorted(k for k in required[fam] if k not in spec)
        if missing:
            errors.append(f'{batch_path}: product #{i} id={pid} family={fam} missing={missing}')

if errors:
    print('\nPRECHECK FAILED:')
    print('\n'.join('  - ' + e for e in errors))
    raise SystemExit(2)
print('\nPRECHECK OK')
