"""Package an already authorized product export into fixed, ordered ZIP batches."""
import argparse
import json
import re
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
REQUIRED = ("product.json", "short-description.txt", "full-description.txt", "specifications.csv", "source.txt")

def archive_name(start, end):
    return f"{start}-{end}".translate(DIGITS) + ".zip"

def plan(total, size=200):
    if type(total) is not int or total < 0 or type(size) is not int or not 1 <= size <= 200:
        raise ValueError("Invalid count or batch size")
    return [(i, min(i+size-1,total)) for i in range(1,total+1,size)]

def package(source, manifest, destination):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    records = json.loads(Path(manifest).read_text(encoding="utf-8"))
    if not isinstance(records,list) or not records:
        raise ValueError("A nonempty ordered manifest is required")
    if destination.exists():
        raise FileExistsError("Output directory must not already exist")
    ids, folders, entries = set(), set(), []
    for r in records:
        pid = str(r["dkp"]).strip()
        folder = r["folder"]
        if not re.fullmatch(r"[0-9]+",pid) or pid in ids:
            raise ValueError("Duplicate or invalid DKP: "+pid)
        if not isinstance(folder,str) or folder in ("",".","..") or "/" in folder or chr(92) in folder or folder.casefold() in folders:
            raise ValueError("Unsafe or duplicate product folder")
        p = source / folder
        if p.is_symlink() or not p.is_dir() or p.resolve().parent != source:
            raise ValueError("Invalid product directory: "+folder)
        for required in REQUIRED:
            if not (p/required).is_file() or (p/required).stat().st_size == 0:
                raise ValueError("Missing or empty field: "+folder+"/"+required)
        data = json.loads((p/"product.json").read_text(encoding="utf-8"))
        if str(data.get("dkp")) != pid:
            raise ValueError("Manifest/product ID mismatch")
        if not isinstance(data.get("name"),str) or not data["name"].strip():
            raise ValueError("Missing product name")
        files = sorted(p.rglob("*"))
        if any(f.is_symlink() for f in files):
            raise ValueError("Symlink in product directory")
        ids.add(pid); folders.add(folder.casefold()); entries.append((r,p,files))
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp)/"output"; stage.mkdir()
        for start,end in plan(len(entries)):
            batch = entries[start-1:end]
            path = stage/archive_name(start,end)
            with ZipFile(path,"w",compression=ZIP_DEFLATED) as z:
                z.writestr("manifest.json",json.dumps([r for r,_,_ in batch],ensure_ascii=False,indent=2))
                for r,p,files in batch:
                    for f in files:
                        if f.is_file(): z.write(f,f.relative_to(source).as_posix())
            with ZipFile(path) as z:
                if z.testzip() is not None: raise ValueError("ZIP CRC validation failed")
                roots={n.split("/")[0] for n in z.namelist() if "/" in n}
                if len(roots)!=len(batch) or len(batch)>200: raise ValueError("Incorrect ZIP folder count")
        stage.rename(destination)
    return list(sorted(destination.glob("*.zip")))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source"); p.add_argument("manifest"); p.add_argument("destination")
    a=p.parse_args()
    for path in package(a.source,a.manifest,a.destination): print(path)
