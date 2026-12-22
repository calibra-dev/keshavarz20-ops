"""Package authorized product exports: single units, exactly JSON and main JPEG."""
import argparse
import io
import json
import re
import tempfile
import unicodedata
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image

DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
ASCII_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
REQUIRED = ("product.json", "main.jpg")  # Internal staging inputs only.


def image_filename(title):
    """Use the exact product title wherever filesystem rules permit."""
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Missing product title for JPEG name")
    title = unicodedata.normalize("NFC", title)
    title = re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f]', "-", title).strip().rstrip(". ")
    if not title or title in (".", ".."):
        raise ValueError("Invalid title for JPEG name")
    if re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", title, re.I):
        title = "_" + title
    # Stay below common 255-byte filename limits, including extension.
    title = title.encode("utf-8")[:251].decode("utf-8", errors="ignore").rstrip(". ")
    if not title:
        raise ValueError("Empty JPEG filename")
    return title + ".jpg"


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


def strip_urls(value):
    """Remove link fields and literal HTTP(S) links from delivery, not source evidence."""
    if isinstance(value, dict):
        return {k: strip_urls(v) for k,v in value.items()
                if not re.search(r"(?:^|_)(?:url|urls|uri|link|links)(?:_|$)", k, re.I)}
    if isinstance(value, list):
        return [strip_urls(v) for v in value]
    if isinstance(value, str):
        return re.sub(r"https?://[^\s<>\"']+", "", value, flags=re.I)
    return value


def validate_details(data):
    intro = data.get("introduction")
    if not isinstance(intro, str) or not intro.strip() or not data.get("introduction_status"):
        raise ValueError("Missing or unlabeled introduction")
    sections = data.get("specifications")
    if not isinstance(sections, list) or not sections or not data.get("specifications_status"):
        raise ValueError("Missing source specification table")
    count = 0
    for section in sections:
        if not isinstance(section, dict) or not isinstance(section.get("rows"), list) or not section["rows"]:
            raise ValueError("Invalid specification section")
        for row in section["rows"]:
            if not isinstance(row, dict) or not str(row.get("name") or row.get("label") or "").strip() or not str(row.get("value") or "").strip():
                raise ValueError("Invalid specification row")
            count += 1
    if data.get("specification_row_count") != count:
        raise ValueError("Specification row count mismatch")


def package(source, manifest, destination, size=200, start_rank=None, end_rank=None):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    records = json.loads(Path(manifest).read_text(encoding="utf-8-sig"))
    if not isinstance(records, list) or not records:
        raise ValueError("A nonempty ordered manifest is required")
    plan(0, size)
    ranked = start_rank is not None or end_rank is not None
    if ranked:
        if type(start_rank) is not int or type(end_rank) is not int or not 1 <= start_rank <= end_rank:
            raise ValueError("Both original rank bounds are required")
        if len(records) != end_rank - start_rank + 1 or any(type(r.get("rank")) is not int or r["rank"] != start_rank+i for i,r in enumerate(records)):
            raise ValueError("Missing, duplicate or reordered source rank; no export")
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
        # A clearly labeled multi-unit record can be excluded before opening its folder.
        if ranked and is_multipack(r):
            continue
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
        if ranked:
            if data.get("rank") != r["rank"]:
                raise ValueError("Manifest/product rank mismatch")
            validate_details(data)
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
        photo_name = image_filename(name)
        data = strip_urls(data)
        data["main_image_filename"] = photo_name
        entries.append((r.get("rank") if ranked else len(entries)+1, folder, photo_name, json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"), raw))
    if not entries:
        raise ValueError("No eligible single products")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp) / "output"; stage.mkdir()
        ranges = ([(i, min(i + size - 1, end_rank)) for i in range(start_rank, end_rank+1, size)]
                  if ranked else plan(len(entries), size))
        for start, end in ranges:
            batch = [entry for entry in entries if start <= entry[0] <= end]
            if not batch:
                print(f"No eligible products in original range {start}-{end}")
                continue
            path = stage / archive_name(start, end)
            expected = {f"{folder}/{filename}" for _, folder, photo_name, _, _ in batch for filename in ("product.json", photo_name)}
            with ZipFile(path, "w", compression=ZIP_DEFLATED) as z:
                for _, folder, photo_name, product, image in batch:
                    z.writestr(folder + "/product.json", product)
                    z.writestr(folder + "/" + photo_name, image)
            with ZipFile(path) as z:
                if z.testzip() is not None or len(z.namelist()) != len(expected) or set(z.namelist()) != expected:
                    raise ValueError("ZIP contents or CRC validation failed")
        stage.rename(destination)
    return list(sorted(destination.glob("*.zip")))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source"); p.add_argument("manifest"); p.add_argument("destination")
    p.add_argument("--size", type=int, default=200)
    p.add_argument("--start-rank", type=int)
    p.add_argument("--end-rank", type=int)
    a = p.parse_args()
    for path in package(a.source, a.manifest, a.destination, a.size, a.start_rank, a.end_rank): print(path)
