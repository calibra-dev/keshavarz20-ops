#!/usr/bin/env python3

SHARED_MEDIA_TITLES = {
    140499: 'زانو پلی‌اتیلن یکسر ماده',
    140408: 'مخزن تزریق کود (تانک کود)',
}


def install_patch(builder):
    original_update_media = builder.update_media

    def update_media(image_id, title):
        try:
            media_id = int(image_id or 0)
        except Exception:
            media_id = 0
        safe_title = SHARED_MEDIA_TITLES.get(media_id, title)
        result = original_update_media(image_id, safe_title)
        if isinstance(result, dict) and media_id in SHARED_MEDIA_TITLES:
            result['shared_media'] = True
            result['shared_media_safe_title'] = safe_title
        return result

    builder.update_media = update_media
    return {
        'installed': True,
        'shared_media_ids': sorted(SHARED_MEDIA_TITLES),
        'mode': 'generic-metadata-for-known-shared-attachments',
    }
