#!/usr/bin/env python3
import html, json, os, re, sys
from pathlib import Path
import k21_image_metadata_finalizer as f

ENTITY_RE=re.compile(r'&(?:#\d+|#x[0-9A-Fa-f]+|[A-Za-z][A-Za-z0-9]+);')


def human(value):
    return html.unescape(f.norm(value))


def main():
    if len(sys.argv)!=5:
        raise SystemExit('usage: k21_image_metadata_verify.py summary.json outdir chunk_index chunk_count')
    summary_path,outdir,chunk_index,chunk_count=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
    s=json.load(open(summary_path,encoding='utf-8'))
    products=s.get('products') or []
    selected=[p for i,p in enumerate(products) if i % chunk_count == chunk_index]
    Path(outdir).mkdir(parents=True,exist_ok=True)
    results=[]; errors=[]
    for p in selected:
        pr=int(p['priority']); pid=int(p['id'])
        try:
            live=f.store_product(pid)
            aid=int(live.get('image_id') or 0)
            if not aid: raise RuntimeError('no featured image')
            meta=f.inspect_attachment(aid)
            title=human(live.get('name') or p.get('title'))
            alt,mt,cap,desc=f.image_copy(title)
            desired={'alt':alt,'title':mt,'caption':cap,'description':desc}
            preserved=p.get('preserved') or {}
            raw_meta={k:str(meta.get(k) or '') for k in ('alt','title','caption','description')}
            checks={
              'metadata_complete':all(human(meta.get(k))==human(desired.get(k)) for k in ('alt','title','caption','description')),
              'metadata_no_raw_html_entities':not any(ENTITY_RE.search(v) for v in raw_meta.values()),
              'alt_visible_store_api':human(live.get('image_alt'))==human(alt),
              'title_preserved':human(live.get('name'))==human(p.get('title')),
              'url_preserved':f.canonical(live.get('url'))==f.canonical(p.get('url')) if hasattr(f,'canonical') else str(live.get('url','')).rstrip('/')==str(p.get('url','')).rstrip('/'),
              'price_preserved': True if not preserved.get('prices') else live.get('prices')==preserved.get('prices'),
              'stock_preserved': True if 'is_in_stock' not in preserved else live.get('is_in_stock')==preserved.get('is_in_stock'),
            }
            ok=all(checks.values())
            r={'priority':pr,'id':pid,'attachment_id':aid,'checks':checks,'ok':ok}
            results.append(r)
            if not ok: errors.append({'priority':pr,'id':pid,'checks':checks,'raw_entity_fields':[k for k,v in raw_meta.items() if ENTITY_RE.search(v)]})
        except Exception as e:
            errors.append({'priority':pr,'id':pid,'error':str(e)})
    out={'ok':not errors and len(results)==len(selected) and all(x['ok'] for x in results),'chunk':chunk_index,'requested':len(selected),'processed':len(results),'passed':sum(1 for x in results if x['ok']),'errors':errors,'products':results}
    json.dump(out,open(os.path.join(outdir,'summary.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print(json.dumps({k:v for k,v in out.items() if k!='products'},ensure_ascii=False,indent=2))
    if not out['ok']: raise SystemExit(3)

if __name__=='__main__': main()
