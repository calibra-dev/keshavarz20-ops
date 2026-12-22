"""Package authorized product exports: single units, exactly JSON and main JPEG."""
import argparse
import io
import json
import re
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image

DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
ASCII_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
REQUIRED = ("product.json", "main.jpg")


def archive_name(start, end):
    return f"{start}-{end}".translate(DIGITS) + ".zip"


def plan(total, size=200):
    if type(total) is not int or total < 0 or type(size) is not int or not 1 <= size <= 200:
        raise ValueError("Invalid count or batch size")
    return [(i, min(i + size - 1, total)) for i in range(1, total + 1, size)]


def is_multipack(data):
    title = " ".join(str(data.get(k) or "") for k in ("name_fa", "name", "listing_title", "title"))
    title = title.translate(ASCII_DIGITS).replace("\u200c", " ")
    if any(int(n) >= 2 for n in re.findall(r"(\d+)\s*عددی", title)):
        return True
    if re.search(r"(?:بسته|مجموعه|پک)\s*(?:دو|سه|چهار|پنج|شش|هفت|هشت|نه|ده)\s*عدد", title):
        return True
    facts = data.get("source_page_facts_unverified") or {}
    specs = facts.get("specs", []) if isinstance(facts, dict) else []
    for spec in specs:
        if isinstance(spec, (list, tuple)):
            text = " ".join(map(str, spec)).translate(ASCII_DIGITS).replace("\u200c", " ")
            if any(int(n) >= 2 for n in re.findall(r"تعداد\s+در\s+بسته\s*بندی\s*[:：]?\s*(\d+)\s*عدد", text)):
                return True
    return False


def validate_jpeg(data):
    with Image.open(io.BytesIO(data)) as im:
        if im.format != "JPEG" or min(im.size) < 1:
            raise ValueError("Invalid main JPEG")
        im.verify()
    with Image.open(io.BytesIO(data)) as im:
        im.load()


def package(source, manifest, destination, size=200):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    records = json.loads(Path(manifest).read_text(encoding="utf-8-sig"))
    if not isinstance(records, list) or not records:
        raise ValueError("A nonempty ordered manifest is required")
    plan(0, size)
    if destination.exists():
        raise FileExistsError("Output directory must not already exist")
    ids, folders, entries = set(), set(), []
    for r in records:
        pid, folder = str(r["dkp"]).strip(), r["folder"]
        if not re.fullmatch(r"[0-9]+", pid) or pid in ids:
            raise ValueError("Duplicate or invalid DKP: " + pid)
        if not isinstance(folder, str) or folder in ("", ".", "..") or "/" in folder or chr(92) in folder or folder.casefold() in folders:
            raise ValueError("Unsafe or duplicate product folder")
        ids.add(pid); folders.add(folder.casefold())
        p = source / folder
        if p.is_symlink() or not p.is_dir() or p.resolve().parent != source:
            raise ValueError("Invalid product directory: " + folder)
        j = p / "product.json"
        if j.is_symlink() or not j.is_file() or j.stat().st_size == 0:
            raise ValueError("Missing product.json: " + folder)
        data = json.loads(j.read_text(encoding="utf-8-sig"))
        if str(data.get("dkp")) != pid:
            raise ValueError("Manifest/product ID mismatch")
        name = data.get("name_fa") or data.get("name") or data.get("listing_title")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Missing product name")
        if is_multipack(data) or is_multipack(r):
            continue
        image = p / "main.jpg"
        if image.is_symlink() or not image.is_file() or image.stat().st_size == 0:
            raise ValueError("Missing main.jpg: " + folder)
        raw = image.read_bytes()
        validate_jpeg(raw)
        data["main_image_count"] = 1
        data["gallery_image_count"] = 0
        data["image_status"] = "main_only_by_user_request"
        if isinstance(data.get("missing_fields"), list):
            data["missing_fields"] = [x for x in data["missing_fields"] if "گالری" not in str(x) and "gallery" not in str(x).lower()]
        entries.append((folder, json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"), raw))
    if not entries:
        raise ValueError("No eligible single products")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp) / "output"; stage.mkdir()
        for start, end in plan(len(entries), size):
            batch = entries[start-1:end]
            path = stage / archive_name(start, end)
            expected = {f"{folder}/{filename}" for folder, _, _ in batch for filename in REQUIRED}
            with ZipFile(path, "w", compression=ZIP_DEFLATED) as z:
                for folder, product, image in batch:
                    z.writestr(folder + "/product.json", product)
                    z.writestr(folder + "/main.jpg", image)
            with ZipFile(path) as z:
                if z.testzip() is not None or len(z.namelist()) != len(expected) or set(z.namelist()) != expected:
                    raise ValueError("ZIP contents or CRC validation failed")
        stage.rename(destination)
    return list(sorted(destination.glob("*.zip")))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source"); p.add_argument("manifest"); p.add_argument("destination")
    p.add_argument("--size", type=int, default=200)
    a = p.parse_args()
    for path in package(a.source, a.manifest, a.destination, a.size): print(path)
