#!/usr/bin/env python3
import re


def install_patch(b):
    """Route explicit pesticide-class titles and known Mancozeb titles to pesticide_input.

    This runs after k21_specialty_input_patch. It does not infer crop, pest, dose,
    registration or safety claims. Mancozeb is recognized only as a pesticide/fungicide
    identity; page copy still requires the actual product label for use directions.
    """
    original_infer = b.infer_profile
    original_facts = b.explicit_facts
    original_image = b.image_copy

    def canon(value):
        return (b.norm(value).lower().replace('ك', 'ک').replace('ي', 'ی').replace('ى', 'ی')
                .replace('\u200c', ' ').replace('-', ' '))

    def looks_pesticide_class(title):
        t = canon(title)
        if 'مانکوزب' in t or 'mancozeb' in t:
            return True
        return bool(re.search(r'(?:^|\s)(?:حشره|علف|قارچ|کنه)\s*کش(?:\s|$)', t))

    def infer_profile(title, categories=None):
        profile = original_infer(title, categories)
        if profile.get('family') == 'pesticide_input' or not looks_pesticide_class(title):
            return profile
        return {
            'family': 'pesticide_input',
            'label': 'محصول حفاظت گیاه',
            'use': 'بررسی یک محصول حفاظت گیاه فقط پس از تطبیق برچسب رسمی، ثبت یا مجوز جاری، ماده مؤثره و فرمولاسیون، محصول هدف و آفت یا بیماری هدف',
            'choose': 'برچسب رسمی همان بسته، ماده مؤثره و غلظت درج‌شده، فرمولاسیون، موارد مصرف مجاز، محدودیت‌ها، فاصله برداشت و ورود مجدد در صورت درج، و وضعیت ثبت یا مجوز جاری',
            'install': 'دوز، زمان، روش مصرف، تجهیزات حفاظت فردی و هر محدودیت را فقط از برچسب رسمی همان محصول و دستور فنی معتبر بگیرید؛ از نسخه عمومی یا حدسی استفاده نکنید.',
        }

    def explicit_facts(title):
        if not looks_pesticide_class(title):
            return original_facts(title)
        t = b.norm(title)
        forms = []
        for token in re.findall(r'(?<![A-Za-z])(SC|EC|WP|WG|SL|OD|CS|EW|FS|GR|SP)(?![A-Za-z])', t, flags=re.I):
            token = token.upper()
            if token not in forms:
                forms.append(token)
        percents = []
        for value in re.findall(r'(?<!\d)(\d+(?:[./]\d+)?)\s*(?:درصد|٪|%)', t):
            if value not in percents:
                percents.append(value)
        packs = []
        for match in re.findall(r'(?<!\d)(\d+(?:[./]\d+)?)\s*(لیتری|لیتر|میلی\s*لیتر|میلی‌لیتر|سی\s*سی|سی‌سی|کیلویی|کیلوگرم|کیلو\s*گرم|گرمی|گرم)', t, flags=re.I):
            value = f'{match[0]} {match[1]}'
            if value not in packs:
                packs.append(value)
        return {
            'sizes': '', 'analysis': '', 'package': '، '.join(packs), 'brand': '', 'material': '',
            'formulation': '، '.join(forms),
            'percent': '، '.join(f'{x} درصد' for x in percents),
        }

    def image_copy(title):
        if not looks_pesticide_class(title):
            return original_image(title)
        alt = f'تصویر محصول {title}'
        if len(alt) > 125:
            alt = alt[:122].rstrip(' -،') + '…'
        caption = f'تصویر اصلی {title}؛ برچسب رسمی، ماده مؤثره، فرمولاسیون و محدودیت‌های مصرف را پیش از سفارش بررسی کنید.'
        description = (
            f'تصویر اصلی {title} در کشاورز بیست برای شناسایی محصول و تطبیق برچسب. '
            'دوز، موارد مصرف، فاصله برداشت، اختلاط، ثبت و تجهیزات حفاظت فردی فقط باید از برچسب و منابع معتبر همان محصول تعیین شوند.'
        )
        return alt, title, caption, description

    b.infer_profile = infer_profile
    b.explicit_facts = explicit_facts
    b.image_copy = image_copy
    b._k21_pesticide_alias_patch_installed = True
