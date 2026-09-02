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

required = {fam: direct_spec_keys(fn) for fam, fn in family_map.items()}
print('Builder family schema:')
for fam in sorted(required):
    print(f'  {fam}: {sorted(required[fam])}')

errors = []
for batch_name in sys.argv[2:]:
    batch_path = Path(batch_name)
    data = json.loads(batch_path.read_text(encoding='utf-8'))
    for i, spec in enumerate(data.get('products', []), 1):
        fam = spec.get('family')
        if fam not in required:
            errors.append(f'{batch_path}: product #{i} id={spec.get("id")} unknown family={fam!r}')
            continue
        missing = sorted(k for k in required[fam] if k not in spec)
        if missing:
            errors.append(f'{batch_path}: product #{i} id={spec.get("id")} family={fam} missing={missing}')

if errors:
    print('\nPRECHECK FAILED:')
    print('\n'.join('  - ' + e for e in errors))
    raise SystemExit(2)
print('\nPRECHECK OK')
