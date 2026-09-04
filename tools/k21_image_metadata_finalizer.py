#!/usr/bin/env python3
import base64
import json
import mimetypes
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict

BASE=os.environ.get('WP_BASE_URL','https://keshavarz20.com').rstrip('/')
USER=os.environ.get('WP_USERNAME','')
PASS=os.environ.get('WP_APP_PASSWORD','')
V1=BASE+'/wp-json/keshavarz20-ops/v1/execute'
V2=BASE+'/wp-json/keshavarz20-ops/v2/execute'


def norm(x):
    return re.sub(r'\s+',' ',str(x or '')).strip()

def auth_header():
    return 'Basic '+base64.b64encode((USER+':'+PASS).encode()).decode()

def req_json(url, method='GET', payload=None, auth=False, timeout=180):
    data=None; headers={'User-Agent':'K20-K21-Image-Finalizer/1.4'}
    if payload is not None:
        data=json.dumps(payload,ensure_ascii=False).encode('utf-8')
        headers['Content-Type']='application/json; charset=utf-8'
    if auth: headers['Authorization']=auth_header()
    r=urllib.request.Request(url,data=data,method=method,headers=headers)
    try:
        with urllib.request.urlopen(r,timeout=timeout) as h:
            raw=h.read().decode('utf-8','replace')
            return h.status,json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw=e.read().decode('utf-8','replace')
        try: body=json.loads(raw)
        except Exception: body={'raw':raw}
        return e.code,body

def iri_to_uri(url):
    p=urllib.parse.urlsplit(str(url or ''))
    path=urllib.parse.quote(urllib.parse.unquote(p.path),safe='/%:@-._~!$&\'()*+,;=')
    query=urllib.parse.quote(urllib.parse.unquote(p.query),safe='=&?/:;+,%@-._~')
    fragment=urllib.parse.quote(urllib.parse.unquote(p.fragment),safe='')
    return urllib.parse.urlunsplit((p.scheme,p.netloc,path,query,fragment))

def download(url, timeout=180):
    safe_url=iri_to_uri(url)
    r=urllib.request.Request(safe_url,headers={'User-Agent':'K20-K21-Image-Finalizer/1.4'})
    with urllib.request.urlopen(r,timeout=timeout) as h:
        data=h.read(12582913)
        if len(data)>12582912: raise RuntimeError('image exceeds 12 MiB')
        mime=(h.headers.get_content_type() or '').strip()
        return data,mime

def bridge_v1(payload): return req_json(V1,'POST',payload,True)
def bridge_v2(payload): return req_json(V2,'POST',payload,True)

def store_product(pid):
    c,p=req_json(BASE+f'/wp-json/wc/store/v1/products/{pid}')
    if c!=200 or not isinstance(p,dict): raise RuntimeError(f'Store API product {pid}: HTTP {c}')
    imgs=p.get('images') or []
    cats=[norm(x.get('name')) for x in (p.get('categories') or []) if isinstance(x,dict) and norm(x.get('name'))]
    return {
      'id':int(p.get('id') or pid),'name':norm(p.get('name')),'url':p.get('permalink',''),
      'prices':p.get('prices'),'is_in_stock':p.get('is_in_stock'),'low_stock_remaining':p.get('low_stock_remaining'),
      'image_id':int(imgs[0].get('id') or 0) if imgs else 0,
      'image_src':imgs[0].get('src','') if imgs else '',
      'image_alt':norm(imgs[0].get('alt','')) if imgs else '',
      'categories':cats,
    }

def catalog_image_usage():
    usage=defaultdict(list); page=1; total=0
    while True:
        url=BASE+f'/wp-json/wc/store/v1/products?per_page=100&page={page}'
        c,rows=req_json(url,timeout=180)
        if c not in (200,400): raise RuntimeError(f'catalog page {page}: HTTP {c}')
        if c==400 or not isinstance(rows,list) or not rows: break
        for p in rows:
            total+=1
            imgs=p.get('images') or []
            if imgs and imgs[0].get('id'):
                usage[int(imgs[0]['id'])].append(int(p.get('id') or 0))
        if len(rows)<100: break
        page+=1
        if page>100: raise RuntimeError('catalog pagination safety stop')
    return usage,total

def _canon_fa(value):
    return norm(value).lower().replace('ك','ک').replace('ي','ی').replace('ى','ی').replace('\u200c',' ')

def _image_context(title,categories=None):
    t=_canon_fa(title)
    cats=' '.join(_canon_fa(x) for x in (categories or []))
    nursery_equipment=any(x in t for x in ('سینی نشاء','سینی نشا','سيني نشاء','سيني نشا'))
    if nursery_equipment:
        return 'nursery_equipment'
    if 'بذر' in t or 'بذر' in cats or bool(re.search(r'(^|[\s\-_/])seed([\s\-_/]|$)',t)):
        return 'seed'
    pesticide_title=(
        'مانکوزب' in t or 'mancozeb' in t
        or bool(re.search(r'(^|[\s_/])سم([\s_/]|$)',t.replace('-',' ')))
        or bool(re.search(r'(?:^|\s)(?:حشره|علف|قارچ|کنه)\s*کش(?:\s|$)',t.replace('-',' ')))
    )
    if pesticide_title or 'سم های کشاورزی' in cats or 'سموم' in cats:
        return 'pesticide'
    growing_media=(
        any(x in t for x in ('پرلیت','کوکوپیت','کوکو پیت','cocopeat','coco peat'))
        or 'بستر کشت' in cats
    )
    if growing_media:
        return 'growing_media'
    if 'نشاء' in cats or 'نشا' in cats:
        return 'plant_material'
    agri_tokens=(
      'کود','نهاده','ایکس گرین','xgreen','بلونا','bellona','شنژن','shenzhen','room','روم',
      'هیومیک','آمینو','کلات','نیترات','فسفیت','فسفات','پتاسیم','جلبک','ریز مغذی','ریزمغذی',
      'میکرو','منیزیم','فروت ست','فروت‌ست','مگاهومات','بیوفارم','beau farm','گرومور','grow more',
      'فرتینوکس','صابون محلول پاشی'
    )
    if any(x in t for x in agri_tokens) or 'کود' in cats or 'نهاده' in cats:
        return 'agri_input'
    return 'equipment'

def image_copy(title,categories=None):
    title=norm(title)
    context=_image_context(title,categories)
    alt=f'تصویر محصول {title}'
    if len(alt)>125: alt=alt[:122].rstrip(' ،-')+'…'
    media_title=title
    if context=='seed':
        caption=f'تصویر اصلی {title} در کشاورز بیست؛ برای شناسایی بسته‌بندی و تطبیق نام، رقم یا تیپ در صورت درج و اطلاعات روی برچسب پیش از سفارش.'
        description=(
          f'تصویر اصلی محصول {title} در کشاورز بیست. این تصویر برای شناسایی بسته‌بندی و تطبیق اطلاعات قابل مشاهده روی همان محصول استفاده می‌شود. '
          'پیش از تصمیم نهایی، نام دقیق محصول و رقم یا تیپ در صورت درج، تولیدکننده، وزن یا تعداد بسته، وضعیت تیمار و اطلاعات رسمی همان بسته را بررسی کنید؛ درصد جوانه‌زنی، تاریخ، شرایط کاشت یا عملکرد از روی تصویر حدس زده نمی‌شود.'
        )
    elif context=='pesticide':
        caption=f'تصویر اصلی {title} در کشاورز بیست؛ برای شناسایی بسته‌بندی و تطبیق نام، ماده مؤثره یا فرمولاسیون در صورت درج و اطلاعات رسمی برچسب.'
        description=(
          f'تصویر اصلی محصول {title} در کشاورز بیست. از تصویر برای شناسایی محصول و تطبیق اطلاعات قابل مشاهده روی برچسب استفاده کنید. '
          'ماده مؤثره، غلظت، فرمولاسیون، موارد مصرف مجاز، مقدار و زمان مصرف، محدودیت‌ها و وضعیت ثبت فقط وقتی قابل اتکا هستند که روی برچسب رسمی همان محصول یا منبع معتبر جاری تأیید شده باشند؛ از روی ظاهر تصویر نسخه مصرف ساخته نمی‌شود.'
        )
    elif context=='growing_media':
        caption=f'تصویر اصلی {title} در کشاورز بیست؛ برای شناسایی نوع بستر، دانه‌بندی یا کیفیت درج‌شده و بسته‌بندی پیش از سفارش.'
        description=(
          f'تصویر اصلی محصول {title} در کشاورز بیست برای شناسایی بستر کشت و شکل عرضه. '
          'نوع ماده، دانه‌بندی یا کیفیت و وزن یا تعداد بسته را با سفارش تطبیق دهید؛ pH، شوری، حجم نهایی، وضعیت شست‌وشو یا آماده‌سازی و سایر ویژگی‌های فنی فقط با داده معتبر همان محصول قطعی هستند.'
        )
    elif context=='plant_material':
        caption=f'تصویر اصلی {title} در کشاورز بیست؛ برای شناسایی گیاه، شکل عرضه و تطبیق وضعیت ظاهری پیش از سفارش.'
        description=(
          f'تصویر اصلی محصول {title} در کشاورز بیست. این تصویر برای شناسایی گیاه و شکل عرضه و بررسی اولیه وضعیت ظاهری استفاده می‌شود. '
          'رقم، سن یا مرحله نشاء، فاصله کاشت، عملکرد و مقاومت‌ها فقط در صورت تأیید معتبر همان محصول قطعی هستند و از روی تصویر یا نام کوتاه محصول استنباط نمی‌شوند.'
        )
    elif context=='nursery_equipment':
        caption=f'تصویر اصلی {title} در کشاورز بیست؛ برای شناسایی سینی و تطبیق تعداد حفره و شکل واقعی محصول پیش از سفارش.'
        description=(
          f'تصویر اصلی محصول {title} در کشاورز بیست. تصویر برای شناسایی ظاهر سینی و تطبیق نام و تعداد حفره استفاده می‌شود. '
          'ابعاد سلول، جنس، ضخامت، دوام، حجم حفره و سایر مشخصات فقط در صورت درج یا تأیید معتبر همان کالا قطعی هستند و از ظاهر تصویر حدس زده نمی‌شوند.'
        )
    elif context=='agri_input':
        caption=f'تصویر اصلی {title} در کشاورز بیست؛ برای شناسایی بسته‌بندی و تطبیق نام و اطلاعات قابل مشاهده روی برچسب پیش از سفارش.'
        description=(
          f'تصویر اصلی محصول {title} در کشاورز بیست. این تصویر برای شناسایی محصول، بسته‌بندی و تطبیق اطلاعات قابل مشاهده روی برچسب استفاده می‌شود. '
          'برای تصمیم نهایی، نام دقیق محصول، اندازه بسته، آنالیز یا مشخصات درج‌شده، دستور مصرف و هشدارهای همان بسته را کنترل کنید؛ از روی ظاهر تصویر درباره مقدار مصرف، اختلاط یا اثر قطعی نتیجه‌گیری نکنید.'
        )
    else:
        caption=f'تصویر اصلی {title} در کشاورز بیست؛ برای شناسایی ظاهری و تطبیق نام، سایز، مدل یا نوع اتصال پیش از خرید.'
        description=(
          f'تصویر اصلی محصول {title} در کشاورز بیست. این تصویر برای شناسایی ظاهری کالا و مقایسه با قطعه یا تجهیز موردنیاز استفاده می‌شود. '
          'برای انتخاب نهایی، مشخصات درج‌شده روی همین محصول را با تجهیز واقعی پروژه تطبیق دهید؛ ظاهر تصویر به‌تنهایی معیار کافی برای تعیین سایز، رزوه، ظرفیت یا سایر مشخصات فنی نیست.'
        )
    return {'alt':alt,'title':media_title,'caption':caption,'description':description,'context':context}

def inspect_attachment(aid):
    c,r=bridge_v2({'mode':'inspect','resource':'attachment','id':int(aid),'changes':{}})
    if c!=200 or not isinstance(r,dict) or not r.get('ok'): raise RuntimeError(f'attachment inspect {aid}: HTTP {c} {r}')
    return r.get('before') or {}

def apply_attachment(aid,title,categories=None):
    desired=image_copy(title,categories)
    c,r=bridge_v2({'mode':'apply','resource':'attachment','id':int(aid),'changes':{k:desired[k] for k in ('alt','title','caption','description')}})
    if c!=200 or not isinstance(r,dict) or not r.get('ok'): raise RuntimeError(f'attachment apply {aid}: HTTP {c} {r}')
    desired['response']=r
    return desired

def create_attachment_from_existing(src,title,pid,priority,categories=None):
    data,mime=download(src)
    safe_path=urllib.parse.urlsplit(iri_to_uri(src)).path
    if not mime or mime=='application/octet-stream':
        mime=mimetypes.guess_type(safe_path)[0] or 'image/jpeg'
    ext=mimetypes.guess_extension(mime) or os.path.splitext(safe_path)[1] or '.jpg'
    if ext=='.jpe': ext='.jpg'
    desired=image_copy(title,categories)
    filename=f'k20-product-{pid}-p{priority}-featured{ext}'
    payload={'mode':'create','resource':'attachment','changes':{
      'filename':filename,'mime_type':mime,'data_base64':base64.b64encode(data).decode(),
      'alt':desired['alt'],'title':desired['title'],'caption':desired['caption'],'description':desired['description']
    }}
    c,r=bridge_v2(payload)
    if c<200 or c>=300 or not isinstance(r,dict) or not r.get('ok'): raise RuntimeError(f'attachment create P{priority}: HTTP {c} {r}')
    candidates=[]
    for obj in (r,r.get('after') if isinstance(r,dict) else None,r.get('created') if isinstance(r,dict) else None,r.get('attachment') if isinstance(r,dict) else None):
        if isinstance(obj,dict):
            for k in ('id','attachment_id','ID'):
                if obj.get(k): candidates.append(obj[k])
    if not candidates: raise RuntimeError(f'attachment create P{priority}: no id in response {r}')
    aid=int(candidates[0])
    desired.update({'filename':filename,'mime_type':mime,'bytes':len(data),'response':r})
    return aid,desired

def set_featured_media(pid,aid):
    c,r=bridge_v2({'mode':'apply','resource':'product','id':int(pid),'changes':{'featured_media':int(aid)}})
    if c!=200 or not isinstance(r,dict) or not r.get('ok'): raise RuntimeError(f'featured_media apply product {pid}: HTTP {c} {r}')
    return r

def metadata_matches(actual,desired):
    return all(norm(actual.get(k))==norm(desired.get(k)) for k in ('alt','title','caption','description'))

def load_targets(paths):
    targets=[]; seen=set()
    for path in paths:
        s=json.load(open(path,encoding='utf-8'))
        for p in s.get('products') or []:
            pid=int(p['id']); priority=int(p['priority'])
            if pid in seen: continue
            seen.add(pid)
            targets.append({'id':pid,'priority':priority,'title':norm(p.get('title')),'url':p.get('url','')})
    targets.sort(key=lambda x:x['priority'])
    return targets

def main():
    if len(sys.argv)<3: raise SystemExit('usage: k21_image_metadata_finalizer.py out.json summary1.json [summary2.json ...]')
    out=sys.argv[1]; targets=load_targets(sys.argv[2:])
    usage,catalog_count=catalog_image_usage()
    results=[]; errors=[]
    for t in targets:
        pid=t['id']; pr=t['priority']
        print(f'Image finalizer P{pr} product={pid} {t["title"]}',flush=True)
        try:
            before=store_product(pid)
            if not before['image_id'] or not before['image_src']: raise RuntimeError('product has no featured image')
            title=before['name'] or t['title']
            original_attachment=before['image_id']
            global_usage=usage.get(original_attachment,[])
            clone_required=len(global_usage)>1
            if clone_required:
                final_attachment,desired=create_attachment_from_existing(before['image_src'],title,pid,pr,before.get('categories'))
                set_featured_media(pid,final_attachment)
            else:
                final_attachment=original_attachment
                desired=apply_attachment(final_attachment,title,before.get('categories'))
            time.sleep(.15)
            after=store_product(pid)
            meta=inspect_attachment(final_attachment)
            checks={
              'featured_media_correct':after['image_id']==final_attachment,
              'metadata_complete':metadata_matches(meta,desired),
              'alt_visible_store_api':norm(after['image_alt'])==norm(desired['alt']),
              'title_preserved':norm(after['name'])==norm(before['name']),
              'url_preserved':after['url']==before['url'],
              'price_preserved':after['prices']==before['prices'],
              'stock_preserved':after['is_in_stock']==before['is_in_stock'] and after['low_stock_remaining']==before['low_stock_remaining'],
              'source_image_had_content':bool(before['image_src']),
            }
            ok=all(checks.values())
            results.append({'priority':pr,'id':pid,'title':title,'url':after['url'],'categories':before.get('categories',[]),
                            'image_context':desired.get('context'),'original_attachment':original_attachment,
                            'final_attachment':final_attachment,'original_global_usage_count':len(global_usage),'cloned_for_conflict':clone_required,
                            'metadata':{k:desired[k] for k in ('alt','title','caption','description')},'checks':checks,'ok':ok})
            if not ok: errors.append({'priority':pr,'id':pid,'error':'post-validation failed','checks':checks})
        except Exception as e:
            errors.append({'priority':pr,'id':pid,'title':t.get('title'),'error':str(e)})
        time.sleep(.15)
    summary={'ok':len(results)==len(targets) and not errors and all(x.get('ok') for x in results),'requested':len(targets),'processed':len(results),
             'passed':sum(1 for x in results if x.get('ok')),'errors':errors,'catalog_products_scanned':catalog_count,
             'cloned_for_shared_attachment':sum(1 for x in results if x.get('cloned_for_conflict')),
             'updated_in_place_unique_attachment':sum(1 for x in results if not x.get('cloned_for_conflict')),
             'full_metadata_verified':sum(1 for x in results if x.get('checks',{}).get('metadata_complete')),
             'stable_alt_verified':sum(1 for x in results if x.get('checks',{}).get('alt_visible_store_api')),
             'protected_fields_verified':sum(1 for x in results if all(x.get('checks',{}).get(k) for k in ('title_preserved','url_preserved','price_preserved','stock_preserved'))),
             'image_context_counts':{ctx:sum(1 for x in results if x.get('image_context')==ctx) for ctx in sorted({x.get('image_context') for x in results if x.get('image_context')})},
             'products':results}
    os.makedirs(os.path.dirname(out) or '.',exist_ok=True)
    json.dump(summary,open(out,'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print(json.dumps({k:v for k,v in summary.items() if k!='products'},ensure_ascii=False,indent=2))
    if not summary['ok']: raise SystemExit(3)

if __name__=='__main__': main()
