#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 - <<'PY'
import base64,gzip,pathlib
s=pathlib.Path('qa1814/admin-js.patch.gz.b64').read_text().strip()
pathlib.Path('qa1814/admin-js.patch').write_bytes(gzip.decompress(base64.b64decode(s)))
PY
mkdir -p qa1814/package
cd qa1814/package
unzip -q ../../inputs/Calibra-Dashboard-1.8.13-Pagination-Fix.zip
patch -p1 -d k20-dashboard < ../admin-js.patch
python3 - <<'PY'
from pathlib import Path
p=Path('k20-dashboard')
a=p/'k20-dashboard.php'; s=a.read_text(); assert 'Version: 1.8.13' in s; assert "define('K20D_VERSION', '1.8.13')" in s; s=s.replace('Version: 1.8.13','Version: 1.8.14').replace("define('K20D_VERSION', '1.8.13')","define('K20D_VERSION', '1.8.14')");a.write_text(s)
a=p/'readme.txt';s=a.read_text();assert 'Stable tag: 1.8.13' in s;s=s.replace('Stable tag: 1.8.13','Stable tag: 1.8.14').replace('= 1.8.13 (STABLE ORDER PAGINATION', '= 1.8.14 (STABLE ORDER PAGINATION');a.write_text(s)
import hashlib
lines=[]
for f in sorted(p.rglob('*')):
 if f.is_file() and f.name != 'MANIFEST.sha256':lines.append(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+str(f.relative_to(p)))
(p/'MANIFEST.sha256').write_text('\n'.join(lines)+'\n')
PY
test "$(sha256sum k20-dashboard/assets/js/admin.js | cut -d' ' -f1)" = b38d415ef6a6e9389fff3d6b26a3d3e7621f0be10e67cf21d9b3eb8f82dd4615
test "$(sha256sum k20-dashboard/MANIFEST.sha256 | cut -d' ' -f1)" = 9489c64885d3dd6f2987b1bbe4e91a9340b69f883d8b9f3b4fa9fa9f4b470518
cd ..
python3 - <<'PY'
import zipfile,pathlib
p=pathlib.Path('package')
with zipfile.ZipFile('Calibra-Dashboard-1.8.14.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for f in sorted(p.rglob('*')):
  if f.is_file(): z.write(f,f.relative_to(p))
PY
