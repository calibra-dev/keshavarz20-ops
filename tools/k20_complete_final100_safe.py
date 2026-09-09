#!/usr/bin/env python3
import base64, json, os, re, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone

LOCKED_TOTAL = 1064
TARGET_START = 951
TARGET_END = 1050
EXPECTED_B05 = [
    141523,141515,141516,141517,141518,141513,141505,141504,141503,141502,
    141506,141479,141480,141481,141482,141483,141471,141470,141469,141468,
    141467,141466,141448,141453,141452,141451,141455,141454,141444,141442,
    141367,141363,141356,141351,141298,141222,141221,141220,141218,141217,
    141216,141201,141202,141199,141197,141198,141196,141188,135383,141128,
]
PROTECTED = [
    'id','title','slug','status','url','featured_media','sku','regular_price',
    'sale_price','stock_status','manage_stock','stock_quantity'
]
BAD_TAG_EXACT = {
    'خرید','قیمت','کشاورزی','فروشگاه','محصولات کشاورزی','فروشگاه کشاورزی',
    'کشاورز بیست','کشاورزی بیست','فروشگاه ایران کشت'
}
LEGACY_TOKENS = [
    'فروشگاه ایران کشت','کشاورزی بیست','انواع بذر،انواع سم،انواع کود',
    'انواع بذر,انواع سم,انواع کود'
]

def now(): return datetime.now(timezone.utc).isoformat()
def norm(v):
    s = '' if v is None else str(v)
    s = s.replace('ي','ی').replace('ك','ک')
    return re.sub(r'\s+',' ',s).strip()
def commas(s): return len(re.findall(r'[,،]', s or ''))
def legacy(s): return bool(s) and any(x in s for x in LEGACY_TOKENS)
def same_ids(a,b): return sorted(int(x) for x in (a or [])) == sorted(int(x) for x in (b or []))

def http_json(url, method='GET', headers=None, payload=None, timeout=180):
    hdr = dict(headers or {})
    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        hdr.setdefault('Content-Type','application/json; charset=utf-8')
    req = urllib.request.Request(url, method=method, headers=hdr, data=data)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode('utf-8')
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode('utf-8', errors='replace')
        raise RuntimeError(f'HTTP {exc.code} {method} {url}: {body[:2500]}') from exc

class Bridge:
    def __init__(self):
        base = os.environ['WP_BASE_URL'].rstrip('/')
        pair = f"{os.environ['WP_USERNAME']}:{os.environ['WP_APP_PASSWORD']}"
        auth = base64.b64encode(pair.encode()).decode()
        self.url = base + '/wp-json/keshavarz20-ops/v2/execute'
        self.headers = {'Authorization':f'Basic {auth}','Accept':'application/json','User-Agent':'k20-final100-safe/1.0'}
    def call(self,p):
        r=http_json(self.url,'POST',self.headers,p)
        if not r.get('ok'): raise RuntimeError(f"bridge failed {p.get('mode')}/{p.get('resource')}: {r}")
        return r
    def list(self,page,per=100):
        return self.call({'mode':'list','resource':'product','query':{'status':'any','per_page':per,'page':page},'changes':{},'confirm':False})
    def inspect(self,res,rid):
        r=self.call({'mode':'inspect','resource':res,'id':int(rid),'query':{},'changes':{},'confirm':False})
        if 'before' not in r: raise RuntimeError(f'missing before {res}/{rid}')
        return r['before']
    def apply(self,pid,changes):
        return self.call({'mode':'apply','resource':'product','id':int(pid),'query':{},'changes':changes,'confirm':True})

class GH:
    def __init__(self):
        self.repo=os.environ['GITHUB_REPOSITORY']; self.token=os.environ['GITHUB_TOKEN']
        self.h={'Authorization':f'Bearer {self.token}','Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'k20-final100-safe/1.0'}
    def put(self,path,obj,msg):
        qp='/'.join(urllib.parse.quote(x,safe='') for x in path.split('/'))
        url=f'https://api.github.com/repos/{self.repo}/contents/{qp}'
        sha=None
        try: sha=http_json(url+'?ref=main',headers=self.h).get('sha')
        except RuntimeError as e:
            if 'HTTP 404' not in str(e): raise
        text=json.dumps(obj,ensure_ascii=False,indent=2)
        p={'message':msg,'content':base64.b64encode(text.encode()).decode(),'branch':'main'}
        if sha: p['sha']=sha
        http_json(url,'PUT',self.h,p,120)

def bad_tag_name(name):
    n=norm(name)
    if not n or len(n)>80 or commas(n)>=2 or legacy(n): return True
    return n in BAD_TAG_EXACT

def build_changes(before, bridge, cache):
    title=norm(before.get('title'))
    if not title: raise RuntimeError('empty product title')
    changes={}; reasons=[]; removed=[]
    focus=norm(before.get('yoast_focuskw'))
    if (not focus) or legacy(focus) or commas(focus)>1 or len(focus)>110:
        changes['yoast_focuskw']=title
        reasons.append('replace_legacy_or_spam_focuskw_with_exact_live_title')
    old=[int(x) for x in (before.get('tag_ids') or [])]
    new=[]
    for tid in old:
        if tid not in cache:
            try: cache[tid]=bridge.inspect('product_tag',tid)
            except Exception as exc: cache[tid]={'_error':str(exc),'id':tid,'name':''}
        term=cache[tid]
        if term.get('_error'):
            new.append(tid)  # fail safe: never delete an uninspected tag
        elif bad_tag_name(term.get('name')):
            removed.append({'id':tid,'name':term.get('name')})
        else: new.append(tid)
    if not same_ids(old,new):
        changes['tag_ids']=new
        reasons.append('remove_only_proven_generic_or_legacy_tags')
    return changes,reasons,removed

def verify_protected(before,after):
    bad=[]
    for k in PROTECTED:
        if before.get(k)!=after.get(k): bad.append(k)
    return bad

def main():
    for k in ['WP_BASE_URL','WP_USERNAME','WP_APP_PASSWORD','GITHUB_REPOSITORY','GITHUB_TOKEN']:
        if not os.environ.get(k): raise RuntimeError('missing '+k)
    b=Bridge(); gh=GH()
    all_items=[]; page=1; total=None; pages=None
    while True:
        r=b.list(page,100)
        if total is None:
            total=int(r.get('total') or 0); pages=int(r.get('total_pages') or 0)
        elif int(r.get('total') or 0)!=total: raise RuntimeError('universe changed during listing')
        all_items.extend(r.get('items') or [])
        if page>=pages: break
        page+=1
    if len(all_items)!=total: raise RuntimeError(f'universe mismatch {len(all_items)} != {total}')
    delta=total-LOCKED_TOTAL
    if delta<0 or delta>30: raise RuntimeError(f'unexpected universe delta {delta}')
    locked=all_items[delta:delta+LOCKED_TOTAL]
    if len(locked)!=LOCKED_TOTAL: raise RuntimeError('cannot reconstruct locked universe')
    if [int(x['id']) for x in locked[200:250]]!=EXPECTED_B05:
        raise RuntimeError('locked-universe guard mismatch; fail closed')
    targets=locked[TARGET_START-1:TARGET_END]
    if len(targets)!=100 or len({int(x['id']) for x in targets})!=100: raise RuntimeError('target resolution failed')

    rows=[]; errors=[]; tag_cache={}; stats={'updated':0,'no_op':0,'focuskw_updated':0,'tag_relations_updated':0,'tags_removed':0,'published':0,'draft':0,'other_status':0}
    for pos,item in enumerate(targets,start=TARGET_START):
        pid=int(item['id']); row={'original_position':pos,'id':pid,'started_utc':now()}
        try:
            before=b.inspect('product',pid); row['title']=norm(before.get('title')); row['status']=before.get('status')
            if before.get('status')=='publish': stats['published']+=1
            elif before.get('status')=='draft': stats['draft']+=1
            else: stats['other_status']+=1
            changes,reasons,removed=build_changes(before,b,tag_cache)
            row['reasons']=reasons; row['removed_tags']=removed; row['changed_fields']=list(changes.keys())
            if changes:
                b.apply(pid,changes)
                after=b.inspect('product',pid)
                drift=verify_protected(before,after)
                if drift: raise RuntimeError('protected field drift: '+','.join(drift))
                if 'yoast_focuskw' in changes and norm(after.get('yoast_focuskw'))!=norm(changes['yoast_focuskw']): raise RuntimeError('focuskw readback mismatch')
                if 'tag_ids' in changes and not same_ids(after.get('tag_ids'),changes['tag_ids']): raise RuntimeError('tag readback mismatch')
                row['result']='PASS_UPDATED'; stats['updated']+=1
                if 'yoast_focuskw' in changes: stats['focuskw_updated']+=1
                if 'tag_ids' in changes: stats['tag_relations_updated']+=1; stats['tags_removed']+=len(removed)
            else:
                after=b.inspect('product',pid)
                drift=verify_protected(before,after)
                if drift: raise RuntimeError('protected field changed during no-op: '+','.join(drift))
                row['result']='PASS_NO_OP'; stats['no_op']+=1
            row['before_checksum']={k:before.get(k) for k in PROTECTED}
            row['after_checksum']={k:after.get(k) for k in PROTECTED}
            row['final_focuskw']=after.get('yoast_focuskw'); row['final_tag_ids']=after.get('tag_ids') or []
            row['finished_utc']=now()
        except Exception as exc:
            row['result']='FAIL'; row['error']=str(exc); errors.append({'position':pos,'id':pid,'error':str(exc)})
        rows.append(row)

    passed=sum(1 for r in rows if r.get('result') in ('PASS_UPDATED','PASS_NO_OP'))
    result={
        'ok': passed==100 and not errors,
        'scope':'locked original products 951-1050 only',
        'locked_universe_total':LOCKED_TOTAL,'live_universe_total':total,'drift':delta,
        'live_positions':f'{TARGET_START+delta}-{TARGET_END+delta}',
        'product_count':100,'passed':passed,'failed':len(errors),'stats':stats,
        'rules':{
            'writes_allowed':['yoast_focuskw','tag_ids'],
            'focuskw_source':'exact live product title only when existing value is empty/legacy/spam',
            'tag_policy':'remove only inspected generic/legacy/spam tags; never create or guess tags',
            'categories':'preserved; no unproven taxonomy move',
            'brand':'preserved; no brand inference/write',
            'protected_fields':PROTECTED,
            'readback_after_every_write':True
        },
        'errors':errors,'rows':rows,'finished_utc':now()
    }
    gh.put('k20-final100-results/2026-09-09-final100-safe-completion.json',result,'seo: record safe completion of locked original products 951-1050')
    if not result['ok']: raise RuntimeError(f"final100 incomplete: passed={passed} failed={len(errors)}")
    print(json.dumps({'ok':True,'passed':passed,'stats':stats,'live_total':total,'drift':delta},ensure_ascii=False))

if __name__=='__main__': main()
