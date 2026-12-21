import argparse, json, re, sys
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl, urlencode, urlunsplit
from urllib.request import Request, urlopen

def endpoint(url):
    p = urlsplit(url)
    if p.scheme != 'https' or p.hostname != 'www.digikala.com' or p.username or p.password or p.port:
        raise ValueError('Expected an HTTPS www.digikala.com category URL')
    m = re.fullmatch(r'/search/category-([a-z0-9-]+)/?', p.path)
    if not m:
        raise ValueError('Unsupported category URL')
    params = [(k,v) for k,v in parse_qsl(p.query) if k != 'page']
    ids = [v for k,v in params if re.fullmatch(r'brands\[\d*\]', k)]
    if any(not v.isdecimal() for v in ids):
        raise ValueError('Invalid brand ID')
    return urlunsplit(('https','api.digikala.com',f'/v1/categories/{m[1]}/search/',urlencode(params+[('page','1')]),'')), sorted(set(ids),key=int)

def count_response(payload, brands):
    if payload.get('status') not in (None,200):
        raise ValueError('Unsuccessful API response')
    data = payload['data']; pager = data['pager']
    count = pager['total_items']; pages = pager.get('total_pages')
    if type(count) is not int or count < 0:
        raise ValueError('Invalid total_items')
    if pages is not None and (type(pages) is not int or pages < 0):
        raise ValueError('Invalid total_pages')
    return {'status':'REPORTED_NOT_ENUMERATED','reported_total_items':count,'reported_total_pages':pages,'requested_brand_ids':brands,'brand_filter_application_verified':False,'bulk_extraction_started':False}

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('url'); parser.add_argument('--output',default='count-report.json'); args=parser.parse_args()
    result={'status':'BLOCKED','bulk_extraction_started':False}
    try:
        api, brands=endpoint(args.url); result.update(requested_brand_ids=brands, endpoint=api)
        req=Request(api,headers={'Accept':'application/json','User-Agent':'ProductCountEngine/0.1'})
        with urlopen(req,timeout=20) as response:
            if response.status != 200: raise ValueError(f'HTTP {response.status}')
            payload=json.load(response)
        result.update(count_response(payload,brands)); exitcode=0
    except Exception as exc:
        result.update(error=f'{type(exc).__name__}: {exc}'); exitcode=1
    Path(args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(result,ensure_ascii=False,indent=2)); return exitcode

if __name__=='__main__': sys.exit(main())
