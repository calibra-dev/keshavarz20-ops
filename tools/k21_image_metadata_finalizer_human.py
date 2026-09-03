#!/usr/bin/env python3
import html
import os

import k21_image_metadata_finalizer as f

_base_norm=f.norm
_base_load_targets=f.load_targets
_base_image_copy=f.image_copy


def human_norm(value):
    return html.unescape(_base_norm(value))


def canon(value):
    return human_norm(value).lower().replace('ك','ک').replace('ي','ی').replace('ى','ی').replace('\u200c',' ')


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


def specialized_image_copy(title,categories=None):
    title=human_norm(title)
    t=canon(title)
    alt=f'تصویر محصول {title}'
    if len(alt)>125:
        alt=alt[:122].rstrip(' ،-')+'…'

    spray_tokens=('صابون محلول پاشی','صابون محلولپاشی','صابون محلول پاش')
    hardware_tokens=('پمپ','کف کش','موتور برق','موتور جوش','ست کنترل','درایور','پیچگوشتی','پیچ گوشتی','دریل','مته')

    if any(x in t for x in spray_tokens):
        return {
            'alt':alt,
            'title':title,
            'caption':f'تصویر اصلی {title} در کشاورز بیست؛ برای شناسایی بسته‌بندی و تطبیق نام و اطلاعات قابل مشاهده روی برچسب پیش از سفارش.',
            'description':(
                f'تصویر اصلی محصول {title} در کشاورز بیست. تصویر برای شناسایی محصول و تطبیق اطلاعات قابل مشاهده روی همان بسته استفاده می‌شود. '
                'ماهیت ترکیب، هدف مصرف، مقدار و روش مصرف، سازگاری با ترکیبات دیگر و هر محدودیت فقط در صورت تأیید روی برچسب همان محصول یا منبع معتبر قطعی است؛ از روی ظاهر تصویر درباره اثر، دوز یا اختلاط نتیجه‌گیری نمی‌شود.'
            ),
            'context':'spray_adjuvant',
        }

    if any(x in t for x in hardware_tokens):
        return {
            'alt':alt,
            'title':title,
            'caption':f'تصویر اصلی {title} در کشاورز بیست؛ برای شناسایی ظاهر، مدل و مشخصات درج‌شده روی خود محصول یا بسته‌بندی پیش از خرید.',
            'description':(
                f'تصویر اصلی محصول {title} در کشاورز بیست. این تصویر برای شناسایی ظاهری، تطبیق مدل و بررسی اطلاعات قابل مشاهده روی کالا یا بسته‌بندی استفاده می‌شود. '
                'توان، ولتاژ، جریان، هد، دبی، ظرفیت، ابعاد، اقلام همراه و سایر مشخصات فنی فقط در صورت درج یا تأیید معتبر همان مدل قطعی هستند و از روی ظاهر تصویر حدس زده نمی‌شوند.'
            ),
            'context':'hardware',
        }

    return _base_image_copy(title,categories)


# Imported helpers resolve these names dynamically from the module global.
# This keeps Persian human-readable, permits priority-filtered corrections and
# adds neutral metadata for hardware and spray-adjuvant products without
# reprocessing already-completed batches.
f.norm=human_norm
f.load_targets=filtered_load_targets
f.image_copy=specialized_image_copy

if __name__=='__main__':
    f.main()
