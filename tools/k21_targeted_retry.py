#!/usr/bin/env python3
import json, os, sys, shutil
from pathlib import Path
import k21_parallel_batch_refresh as parallel
import priority72_121_refresh_builder as builder


def main():
    if len(sys.argv) != 6:
        raise SystemExit('usage: k21_targeted_retry.py batch.json original_result_dir outdir target_csv final_summary_path')
    batch_path, original_dir, outdir, target_csv, final_path = sys.argv[1:]
    batch=json.load(open(batch_path,encoding='utf-8'))
    targets={int(x) for x in target_csv.split(',') if x.strip()}
    resolved,_=parallel.resolve_all(batch)
    selected=[x for x in resolved if int(x['priority']) in targets]
    if {int(x['priority']) for x in selected} != targets:
        raise RuntimeError(f'target mismatch: wanted={sorted(targets)} got={sorted(int(x["priority"]) for x in selected)}')
    Path(outdir).mkdir(parents=True,exist_ok=True)
    results=[]; errors=[]
    for item in selected:
        print(f'Targeted retry P{item["priority"]} id={item["id"]} {item["title"]}',flush=True)
        try:
            results.append(builder.process(item,resolved,outdir))
        except Exception as exc:
            errors.append({'priority':item['priority'],'id':item['id'],'title':item['title'],'url':item['url'],'error':str(exc)})
    retry={'ok':len(results)==len(selected) and not errors and all(x.get('validation_passed') for x in results),
           'requested':len(selected),'processed':len(results),'passed':sum(1 for x in results if x.get('validation_passed')),
           'target_priorities':sorted(targets),'errors':errors,'products':results}
    json.dump(retry,open(os.path.join(outdir,'summary.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    if not retry['ok']:
        print(json.dumps(retry,ensure_ascii=False,indent=2)); raise SystemExit(3)

    # Merge only validated retry outputs with the previously validated result set.
    all_products={}
    original_summary=os.path.join(original_dir,'summary.json')
    if os.path.exists(original_summary):
        prev=json.load(open(original_summary,encoding='utf-8'))
        for p in prev.get('products') or []:
            if p.get('validation_passed'): all_products[int(p['priority'])]=p
    for p in results:
        all_products[int(p['priority'])]=p
        src=os.path.join(outdir,f'{p["priority"]}-{p["id"]}.json')
        if os.path.exists(src): shutil.copy2(src,os.path.join(original_dir,os.path.basename(src)))
    products=[all_products[k] for k in sorted(all_products)]
    expected={int(x['priority']) for x in batch.get('products') or []}
    got=set(all_products)
    final={
      'ok':len(expected)==50 and got==expected and len(products)==50 and all(p.get('validation_passed') for p in products),
      'batch':os.path.basename(batch_path),'requested':len(expected),'processed':len(products),
      'passed':sum(1 for p in products if p.get('validation_passed')),
      'errors':[],'missing_priorities':sorted(expected-got),'unexpected_priorities':sorted(got-expected),
      'image_alt_ok':sum(1 for p in products if p.get('media',{}).get('ok')),
      'public_http_200':sum(1 for p in products if p.get('public_health',{}).get('http_200')),
      'public_indexable':sum(1 for p in products if p.get('public_health',{}).get('indexable_meta')),
      'public_canonical_ok':sum(1 for p in products if p.get('public_health',{}).get('canonical_ok')),
      'product_schema_detected':sum(1 for p in products if p.get('public_health',{}).get('product_schema')),
      'title_preserved':sum(1 for p in products if p.get('checks',{}).get('title_preserved')),
      'url_preserved':sum(1 for p in products if p.get('checks',{}).get('url_preserved')),
      'price_preserved':sum(1 for p in products if p.get('checks',{}).get('price_preserved')),
      'stock_preserved':sum(1 for p in products if p.get('checks',{}).get('stock_preserved')),
      'status_preserved':sum(1 for p in products if p.get('checks',{}).get('status_preserved')),
      'faq_8':sum(1 for p in products if p.get('checks',{}).get('faq_8')),
      'internal_links_ok':sum(1 for p in products if p.get('checks',{}).get('internal_links')),
      'yoast_title_ok':sum(1 for p in products if p.get('checks',{}).get('yoast_title')),
      'yoast_meta_ok':sum(1 for p in products if p.get('checks',{}).get('yoast_meta')),
      'focuskw_ok':sum(1 for p in products if p.get('checks',{}).get('focuskw')),
      'products':products
    }
    Path(os.path.dirname(final_path) or '.').mkdir(parents=True,exist_ok=True)
    json.dump(final,open(final_path,'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print(json.dumps({k:v for k,v in final.items() if k!='products'},ensure_ascii=False,indent=2))
    if not final['ok']: raise SystemExit(4)

if __name__=='__main__': main()
