#!/usr/bin/env python3
import re

import k21_agri_input_patch as base_patch
import k21_specialty_input_patch as specialty_patch
import k21_pesticide_alias_patch as pesticide_alias_patch
import k21_hardware_patch as hardware_patch


def install_patch(b):
    """Install base agronomic safety rules plus robust Persian/Arabic routing."""
    base_patch.install_patch(b)
    base_infer = b.infer_profile
    base_facts = b.explicit_facts
    base_image = b.image_copy

    extra_tokens = (
        'کلات', 'نیترات', 'فسفیت', 'پتاسیم', 'جلبک', 'ریز مغذی', 'ریزمغذی',
        'منیزیم', 'میکرو', 'فرتینوکس', 'فوسکا', 'ترینوکس', 'رومینو',
        'گرومور', 'grow more', 'بیوفارم', 'beau farm', 'میکرونوا', 'صابون پتاسیم'
    )

    def canon(value):
        return b.norm(value).lower().replace('ك', 'ک').replace('ي', 'ی').replace('ى', 'ی')

    def looks_extra(title, categories=None):
        hay = canon(title) + ' ' + ' '.join(canon(x) for x in (categories or []))
        return any(token in hay for token in extra_tokens) or 'کود' in hay or 'نهاده' in hay

    def safe_profile(title):
        t = canon(title)
        if 'هیومیک' in t:
            label = 'نهاده مدیریت خاک و تغذیه گیاهی'
        elif 'آمینو' in t or 'فروت ست' in t or 'فروت‌ست' in t:
            label = 'نهاده تغذیه گیاهی'
        elif 'اسید' in t:
            label = 'نهاده تخصصی کشاورزی'
        else:
            label = 'کود و تغذیه گیاهی'
        return {
            'family': 'agri_input',
            'label': label,
            'use': 'بررسی و تکمیل برنامه تغذیه یا مدیریت کشت، فقط پس از تطبیق برچسب رسمی محصول با نیاز واقعی مزرعه',
            'choose': 'برچسب و آنالیز درج‌شده روی بسته، محصول و مرحله رشد، هدف مصرف، روش مصرف مجاز، کیفیت آب و نتایج آزمون خاک یا بافت گیاه در صورت دسترس',
            'install': 'مقدار و روش مصرف را از برچسب همان بسته و توصیه فنی متناسب با مزرعه بگیرید و از دوز یا اختلاط حدسی خودداری کنید.'
        }

    def infer_profile(title, categories=None):
        profile = base_infer(title, categories)
        if profile.get('family') == 'agri_input':
            return profile
        if looks_extra(title, categories):
            return safe_profile(title)
        return profile

    def explicit_facts(title):
        facts = base_facts(title)
        if not looks_extra(title):
            return facts
        t = b.norm(title)
        analyses = []
        for pat in (
            r'(?<!\d)(\d{1,3}\s*[-–]\s*\d{1,3}\s*[-–]\s*\d{1,3})(?!\d)',
            r'(?<!\d)(\d{1,3}\s*[-–]\s*\d{1,3})(?!\d)',
        ):
            for match in re.findall(pat, t):
                value = re.sub(r'\s+', '', match).replace('–', '-')
                if value not in analyses:
                    analyses.append(value)
        packs = []
        for match in re.findall(r'(?<!\d)(\d+(?:[./]\d+)?)\s*(لیتری|لیتر|کیلویی|کیلوگرم|کیلو گرم|گرمی|گرم)', t):
            value = f'{match[0]} {match[1]}'
            if value not in packs:
                packs.append(value)
        return {
            'sizes': '',
            'analysis': '، '.join(analyses),
            'package': '، '.join(packs),
            'brand': '',
            'material': '',
        }

    def image_copy(title):
        if not looks_extra(title):
            return base_image(title)
        alt = f'تصویر محصول {title}'
        if len(alt) > 125:
            alt = alt[:122].rstrip(' -،') + '…'
        media_title = title
        caption = f'تصویر اصلی {title}؛ نام، بسته‌بندی و اطلاعات روی برچسب را پیش از سفارش بررسی کنید.'
        description = (
            f'تصویر اصلی محصول {title} در کشاورز بیست. این تصویر برای شناسایی محصول، بسته‌بندی و تطبیق اطلاعات قابل مشاهده روی برچسب استفاده می‌شود. '
            'برای تصمیم نهایی، آنالیز، اندازه بسته، دستور مصرف، هشدارها و سایر اطلاعات را از روی برچسب همان بسته کنترل کنید و از روی ظاهر تصویر درباره مقدار مصرف یا سازگاری نتیجه‌گیری نکنید.'
        )
        return alt, media_title, caption, description

    b.infer_profile = infer_profile
    b.explicit_facts = explicit_facts
    b.image_copy = image_copy
    b._k21_agri_patch_v2_installed = True

    # Explicit seed/pesticide title evidence wins over generic category-driven
    # fertilizer routing. Irrigation equipment such as bubblers therefore stays
    # on the equipment path even when a source cluster/category is misleading.
    specialty_patch.install_patch(b)

    # Recognize explicit pesticide class names that omit the literal word "سم"
    # (for example "علف‌کش ...") without inventing any crop/dose/registration facts.
    pesticide_alias_patch.install_patch(b)

    # Finally install title-evidence routes for pumps, pump controls, power equipment
    # and tool kits so they never inherit irrigation-specific generic copy.
    hardware_patch.install_patch(b)
