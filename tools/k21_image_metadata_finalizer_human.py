#!/usr/bin/env python3
import html
import k21_image_metadata_finalizer as f

_base_norm=f.norm

def human_norm(value):
    return html.unescape(_base_norm(value))

# All helpers inside the imported module resolve `norm` dynamically from the
# module global, so this upgrades Store API titles and attachment metadata to
# human-readable Unicode without duplicating the stable finalizer logic.
f.norm=human_norm

if __name__=='__main__':
    f.main()
