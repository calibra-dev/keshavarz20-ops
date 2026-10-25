#!/usr/bin/env python3
import json, hashlib, re, zipfile, pathlib, sys
zip_path=pathlib.Path(__file__).parent.parent/'inputs/Calibra-Dashboard-1.8.15-City-Catalog.zip'
expected_sha='a781622bd6f840eeb30e93305917a2ed9362ecc7a73d54aa1dc20fa26bc52f7f'
checks=[]
def check(name, valid, value=None):
    checks.append(dict(name=name,pass_=bool(valid),details=value))
with zipfile.ZipFile(zip_path) as z:
    expected={
        'k20-dashboard/assets/js/admin.js':'b38d415ef6a6e9389fff3d6b26a3d3e7621f0be10e67cf21d9b3eb8f82dd4615',
        'k20-dashboard/assets/js/iran-map.js':'f228918868f6b40b436c2f12ff7c573b8229562b4b65879dbf95d7e718e8dbbd',
        'k20-dashboard/assets/js/province-geometry.js':'1e8f8c4ed321467316ddf818cc7d06b80e880aff7025282a0c21adeea0eee1c1',
        'k20-dashboard/assets/css/admin.css':'3a14e8a1ce124d5167351f30def9ea130f2240e606973810d76d88eb6198941f1',
        'k20-dashboard/assets/js/iran-cities.js':'f3a0785722c858f28e6f0d3789cbf53fedb634ff786d1782a116e6f31d3841bf',
    }
    for name,digest in expected.items():
        check('exact_file_'+name,hashlib.sha256(z.read(name)).hexdigest()==digest)
    code=z.read('k20-dashboard/assets/js/iran-cities.js').decode()
    m=re.search(r'window\.K20IranCities\s*=\s*(\{.*?\});',code,re.S)
    catalog=json.loads(m.group(1)) if m else {}
    check('all_31_provinces',len(catalog)==31,len(catalog))
    check('catalog_1494_names',sum(map(len,catalog.values()))==1494,sum(map(len,catalog.values())))
    check('new_markazi_city','غرق آباد' in catalog.get('IR-01',[]))
    check('new_gilan_city','آستانه اشرفیه' in catalog.get('IR-02',[]))
    check('catalog_province_assignment',all(len(v)==len(set(v)) for v in catalog.values()))
    main=z.read('k20-dashboard/k20-dashboard.php').decode()
    check('version_1815',"Version: 1.8.15" in main and "define('K20D_VERSION', '1.8.15')" in main)
    check('no_mixed_root',all(n.startswith('k20-dashboard/') for n in z.namelist()))
check('exact_archive_sha256',hashlib.sha256(zip_path.read_bytes()).hexdigest()==expected_sha)
p=pathlib.Path(__file__).parent.parent/'results'
p.mkdir(exist_ok=True)
result={'source':'exact uploaded archive QA in GitHub-hosted runner','checks':checks,'passed':sum(x['pass_'] for x in checks),'failed':sum(not x['pass_'] for x in checks)}
(p/'package.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(json.dumps(result,ensure_ascii=False,indent=2))
if result['failed']:sys.exit(1)
