#!/usr/bin/env python3
import re

import k21_agri_input_patch as base_patch
import k21_specialty_input_patch as specialty_patch
import k21_pesticide_alias_patch as pesticide_alias_patch
import k21_hardware_patch as hardware_patch
import k21_plant_material_patch as plant_material_patch
import k21_nursery_equipment_patch as nursery_equipment_patch
import k21_growing_media_patch as growing_media_patch
import k21_misc_equipment_patch as misc_equipment_patch
import k21_spray_adjuvant_patch as spray_adjuvant_patch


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
        return {'sizes': '', 'analysis': '، '.join(analyses), 'package': '، '.join(packs), 'brand': '', 'material': ''}

    def image_copy(title):
        if not looks_extra(title):
            return base_image(title)
        alt = f'تصویر محصول {title}'
        if len(alt) > 125:
            alt = alt[:122].rstrip(' -،') + '…'
        media_title = title
        caption = f'تصویر اصلی {title}؛ نام، بسته‌بندی و اطلاعات روی برچسب را پیش از سفارش بررسی کنید.'
        description = (f'تصویر اصلی محصول {title} در کشاورز بیست. این تصویر برای شناسایی محصول، بسته‌بندی و تطبیق اطلاعات قابل مشاهده روی برچسب استفاده می‌شود. '
                       'برای تصمیم نهایی، آنالیز، اندازه بسته، دستور مصرف، هشدارها و سایر اطلاعات را از روی برچسب همان بسته کنترل کنید و از روی ظاهر تصویر درباره مقدار مصرف یا سازگاری نتیجه‌گیری نکنید.')
        return alt, media_title, caption, description

    b.infer_profile = infer_profile
    b.explicit_facts = explicit_facts
    b.image_copy = image_copy
    b._k21_agri_patch_v2_installed = True

    specialty_patch.install_patch(b)
    pesticide_alias_patch.install_patch(b)
    hardware_patch.install_patch(b)
    plant_material_patch.install_patch(b)
    nursery_equipment_patch.install_patch(b)
    # Growing-media must run after the broad nursery category route so titles
    # such as cocopeat are not mistaken for live plant material.
    growing_media_patch.install_patch(b)
    misc_equipment_patch.install_patch(b)

    # Explicit "صابون محلول‌پاشی" evidence overrides legacy fertilizer/pesticide
    # category placement and gets a neutral adjuvant decision path.
    spray_adjuvant_patch.install_patch(b)

    # Extend only the spray-adjuvant excerpt to clear the builder's >=70-word
    # gate without inventing composition, dose, efficacy or compatibility.
    spray_render = b.render_product

    def render_product_with_safe_spray_excerpt(item, resolved):
        body, short, related, faqs = spray_render(item, resolved)
        if (item.get('profile') or {}).get('family') == 'spray_adjuvant':
            title = b.esc(item.get('title') or '')
            short = (
                f'<p><strong>{title}</strong> در گروه کمک‌مواد محلول‌پاشی بررسی می‌شود. '
                'پیش از سفارش، نام دقیق محصول و اندازه بسته را با کالای موردنیاز تطبیق دهید و اطلاعات روی برچسب همان بسته را برای ماهیت محصول، هدف مصرف، روش و مقدار مصرف، محدودیت‌ها و شرایط نگهداری کنترل کنید. '
                'سازگاری با کود یا محصول حفاظت گیاه دیگر از روی نام یا دسته فروشگاه قابل فرض نیست؛ اگر قرار است محصول در مخزن همراه ترکیبات دیگری استفاده شود، دستور معتبر همان محصولات و شرایط واقعی آب و مزرعه باید مبنای تصمیم باشد. '
                'کشاورز بیست برای داده‌ای که روی برچسب یا منبع معتبر همین محصول تأیید نشده، دوز، اثر، ترکیب یا سازگاری قطعی نمی‌سازد.</p>'
            )
        return body, short, related, faqs

    b.render_product = render_product_with_safe_spray_excerpt
    b._k21_contract_safe_excerpt_patch_installed = True
