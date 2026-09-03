#!/usr/bin/env python3
import html
import os
import k21_image_metadata_finalizer as f

_base_norm=f.norm
_base_load_targets=f.load_targets

def human_norm(value):
    return html.unescape(_base_norm(value))

def filtered_load_targets(paths):
    targets=_base_load_targets(paths)
    raw=(os.environ.get('K21_PRIORITY_FILTER') or '').strip()
    if not raw:
        return targets
    allowed={int(x.strip()) for x in raw.split(',') if x.strip()}
    filtered=[x for x in targets if int(x.get('priority') or 0) in allowed]
    missing=sorted(allowed-{int(x.get('priority') or 0) for x in filtered})
    if missing:
        raise RuntimeError(f'priority filter targets missing: {missing}')
    return filtered

# Imported helpers resolve `norm` and `load_targets` dynamically from the module
# global, so this keeps Unicode human-readable and allows corrective finalizers
# to touch only explicitly requested priorities instead of reprocessing a batch.
f.norm=human_norm
f.load_targets=filtered_load_targets

if __name__=='__main__':
    f.main()
