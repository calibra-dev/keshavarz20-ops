#!/usr/bin/env python3
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

LOCKED_TOTAL = 1064
BATCHES = [
    ("Batch05", "201-250", 201, 250),
    ("Batch10", "451-500", 451, 500),
    ("Batch15", "701-750", 701, 750),
    ("Batch19", "901-950", 901, 950),
]
EXPECTED_B05 = [
    141523,141515,141516,141517,141518,141513,141505,141504,141503,141502,
    141506,141479,141480,141481,141482,141483,141471,141470,141469,141468,
    141467,141466,141448,141453,141452,141451,141455,141454,141444,141442,
    141367,141363,141356,141351,141298,141222,141221,141220,141218,141217,
    141216,141201,141202,141199,141197,141198,141196,141188,135383,141128,
]
PROTECTED = [
    "id", "title", "slug", "status", "url", "featured_media", "sku",
    "regular_price", "sale_price", "stock_status", "manage_stock", "stock_quantity",
]
LEGACY_REPLACEMENTS = [
    ("فروشگاه ایران کشت", "کشاورز بیست"),
    ("کشاورزی بیست", "کشاورز بیست"),
]
LEGACY_SPAM = [
    "انواع بذر،انواع سم،انواع کود",
    "انواع بذر,انواع سم,انواع کود",
]


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def jdump(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def normalize_text(value):
    if value is None:
        return ""
    s = str(value).replace("ي", "ی").replace("ك", "ک")
    return re.sub(r"\s+", " ", s).strip()


def comma_count(s):
    return len(re.findall(r"[,،]", s or ""))


def has_legacy_spam(s):
    if not s:
        return False
    return any(x in s for x in ["فروشگاه ایران کشت", "کشاورزی بیست", *LEGACY_SPAM])


def surgical_cleanup(s):
    if not s:
        return s
    out = str(s)
    for old, new in LEGACY_REPLACEMENTS:
        out = out.replace(old, new)
    for spam in LEGACY_SPAM:
        out = out.replace(spam, "نهاده‌ها و تجهیزات کشاورزی")
    return out


def short_title(title, limit=58):
    title = normalize_text(title)
    if len(title) <= limit:
        return title
    cut = title[:limit]
    pos = cut.rfind(" ")
    if pos > 35:
        cut = cut[:pos]
    return cut.strip()


def safe_meta(title):
    t = normalize_text(title)
    return f"{t}؛ راهنمای مشخصات، کاربرد و نکات انتخاب در کشاورز بیست. پیش از سفارش، مشخصات درج‌شده روی محصول و سازگاری آن با نیاز خود را بررسی کنید."


def safe_excerpt(title):
    t = normalize_text(title)
    return (
        '<div dir="rtl"><p><strong>' + html_escape(t) + '</strong>؛ '
        'برای انتخاب دقیق، نام و مشخصات درج‌شده روی محصول، کاربرد موردنظر و شرایط استفاده را با نیاز خود تطبیق دهید. '
        'مشخصات فنی نهایی، برچسب یا دستور رسمی سازنده ملاک است.</p></div>'
    )


def html_escape(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def safe_content(title):
    t = html_escape(normalize_text(title))
    return f'''<div dir="rtl" class="keshavarz20-product-guide">
<p><strong>{t}</strong> برای کمک به انتخاب دقیق‌تر معرفی شده است. مشخصات فنی، آنالیز، مقدار مصرف، فشار کاری یا سازگاری را فقط از اطلاعات همان محصول و دستور رسمی سازنده بررسی کنید.</p>
<h2>پیش از سفارش چه چیزهایی را بررسی کنیم؟</h2>
<ul>
<li>نام دقیق محصول، مدل، سایز، وزن یا حجم را با نیاز واقعی خود تطبیق دهید.</li>
<li>در تجهیزات، سایز و نوع اتصال و در نهاده‌ها، برچسب و دستور مصرف همان محصول را کنترل کنید.</li>
<li>از حدس‌زدن دوز، فشار، اختلاط یا سازگاری بر اساس محصول مشابه خودداری کنید.</li>
</ul>
<h2>نکات استفاده و ایمنی</h2>
<p>در نهاده‌های کشاورزی دستور برچسب و توصیه مسئول فنی را رعایت کنید. در تجهیزات آبیاری، نصب را پس از قطع فشار و با تطبیق کامل اتصال‌ها انجام دهید و پس از راه‌اندازی، نشتی یا عملکرد غیرعادی را کنترل کنید.</p>
<h2>اشتباهات رایج</h2>
<ul>
<li>خرید صرفاً بر اساس شباهت ظاهری یا نام کوتاه محصول؛</li>
<li>نادیده گرفتن مدل، سایز، وزن، حجم یا نوع اتصال؛</li>
<li>استفاده از مشخصات محصول مشابه بدون تأیید سازنده.</li>
</ul>
<h2>پرسش‌های متداول</h2>
<details><summary>چطور مطمئن شوم همین مدل برای من مناسب است؟</summary><p>عنوان و مشخصات روی محصول را با نیاز واقعی تطبیق دهید و در صورت ابهام، پیش از سفارش استعلام بگیرید.</p></details>
<details><summary>آیا می‌توان مقدار مصرف یا فشار کاری را از نام محصول تعیین کرد؟</summary><p>خیر. این موارد باید از برچسب، کاتالوگ یا مشخصات رسمی همان مدل بررسی شوند.</p></details>
<details><summary>اگر مشخصات صفحه با برچسب محصول متفاوت بود چه کار کنم؟</summary><p>اطلاعات روی بسته‌بندی یا بدنه و مستند رسمی سازنده را ملاک قرار دهید و پیش از استفاده یا نصب، موضوع را با پشتیبانی کشاورز بیست تطبیق دهید.</p></details>
<h2>جمع‌بندی</h2>
<p>برای انتخاب {t}، تطبیق دقیق مدل و مشخصات با نیاز واقعی اولویت دارد و کشاورز بیست از درج مشخصات تأییدنشده خودداری می‌کند.</p>
</div>'''


def obvious_bad_tag(name):
    n = normalize_text(name)
    if not n or len(n) > 80:
        return True
    if comma_count(n) >= 2:
        return True
    if has_legacy_spam(n):
        return True
    return False


def same_ids(a, b):
    return sorted(int(x) for x in (a or [])) == sorted(int(x) for x in (b or []))


def http_json(url, method="GET", headers=None, payload=None, timeout=180):
    hdr = dict(headers or {})
    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        hdr.setdefault("Content-Type", "application/json; charset=utf-8")
    req = urllib.request.Request(url, method=method, headers=hdr, data=data)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} {method} {url}: {body[:3000]}") from exc


class GitHub:
    def __init__(self, repo, token):
        self.repo = repo
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "keshavarz20-original-200-v3",
        }

    def api(self, path):
        return f"https://api.github.com/repos/{self.repo}/{path.lstrip('/')}"

    def get_file(self, path, ref="main"):
        qpath = "/".join(urllib.parse.quote(p, safe="") for p in path.split("/"))
        obj = http_json(self.api(f"contents/{qpath}?ref={urllib.parse.quote(ref, safe='')}"), headers=self.headers)
        return base64.b64decode(obj["content"]).decode("utf-8")

    def put_file(self, path, text, message, branch="main"):
        qpath = "/".join(urllib.parse.quote(p, safe="") for p in path.split("/"))
        url = self.api(f"contents/{qpath}")
        sha = None
        try:
            existing = http_json(url + f"?ref={urllib.parse.quote(branch, safe='')}", headers=self.headers)
            sha = existing.get("sha")
        except RuntimeError as exc:
            if "HTTP 404" not in str(exc):
                raise
        payload = {
            "message": message,
            "content": base64.b64encode(text.encode("utf-8")).decode("ascii"),
            "branch": branch,
        }
        if sha:
            payload["sha"] = sha
        return http_json(url, method="PUT", headers=self.headers, payload=payload, timeout=120)


class WordPressBridge:
    def __init__(self, base, username, app_password):
        self.base = base.rstrip("/")
        auth = base64.b64encode(f"{username}:{app_password}".encode("utf-8")).decode("ascii")
        self.headers = {
            "Authorization": f"Basic {auth}",
            "Accept": "application/json",
            "User-Agent": "keshavarz20-original-200-v3",
        }
        self.endpoint = self.base + "/wp-json/keshavarz20-ops/v2/execute"

    def call(self, payload):
        return http_json(self.endpoint, method="POST", headers=self.headers, payload=payload, timeout=180)

    def list_products(self, page, per_page=100):
        r = self.call({
            "mode": "list", "resource": "product",
            "query": {"status": "any", "per_page": int(per_page), "page": int(page)},
            "changes": {}, "confirm": False,
        })
        if not r.get("ok"):
            raise RuntimeError(f"Product list failed page={page}: {r}")
        return r

    def inspect(self, resource, rid):
        r = self.call({"mode": "inspect", "resource": resource, "id": int(rid), "changes": {}, "query": {}, "confirm": False})
        if not r.get("ok") or "before" not in r:
            raise RuntimeError(f"Inspect failed {resource}/{rid}: {r}")
        return r["before"]

    def apply_product(self, pid, changes):
        r = self.call({"mode": "apply", "resource": "product", "id": int(pid), "changes": changes, "query": {}, "confirm": True})
        if not r.get("ok"):
            raise RuntimeError(f"Apply failed product/{pid}: {r}")
        return r

    def get_media(self, mid):
        return http_json(self.base + f"/wp-json/wp/v2/media/{int(mid)}", headers=self.headers, timeout=90)

    def update_media_alt(self, mid, alt_text):
        return http_json(
            self.base + f"/wp-json/wp/v2/media/{int(mid)}",
            method="POST", headers=self.headers, payload={"alt_text": alt_text}, timeout=90,
        )


def discover_request_path(event_path, prefix):
    with open(event_path, "r", encoding="utf-8") as f:
        event = json.load(f)
    candidates = []
    for commit in event.get("commits") or []:
        for key in ("added", "modified"):
            for path in commit.get(key) or []:
                if path.startswith(prefix) and path.endswith(".json"):
                    candidates.append(path)
    if not candidates:
        raise RuntimeError("No V3 request file found in push event")
    return sorted(set(candidates))[-1]


def build_changes(before, bridge, tag_cache):
    title = normalize_text(before.get("title"))
    changes = {}
    reasons = []

    focus = normalize_text(before.get("yoast_focuskw"))
    if not focus or has_legacy_spam(focus) or comma_count(focus) > 1 or len(focus) > 110:
        changes["yoast_focuskw"] = title
        reasons.append("focuskw")

    seo_title = normalize_text(before.get("yoast_title"))
    if not seo_title or has_legacy_spam(seo_title) or len(seo_title) > 95:
        changes["yoast_title"] = f"{short_title(title)} | کشاورز بیست"
        reasons.append("yoast_title")
    else:
        cleaned = surgical_cleanup(str(before.get("yoast_title") or ""))
        if cleaned != str(before.get("yoast_title") or ""):
            changes["yoast_title"] = cleaned
            reasons.append("yoast_title_legacy_brand")

    meta = normalize_text(before.get("yoast_metadesc"))
    if not meta or has_legacy_spam(meta) or comma_count(meta) > 4 or len(meta) > 210:
        changes["yoast_metadesc"] = safe_meta(title)
        reasons.append("yoast_metadesc")

    excerpt = str(before.get("excerpt") or "")
    if not excerpt.strip() or len(excerpt.strip()) < 40:
        changes["excerpt"] = safe_excerpt(title)
        reasons.append("excerpt")
    else:
        cleaned_excerpt = surgical_cleanup(excerpt)
        if cleaned_excerpt != excerpt:
            changes["excerpt"] = cleaned_excerpt
            reasons.append("excerpt_legacy_cleanup")

    content = str(before.get("content") or "")
    if not content.strip() or len(content.strip()) < 900:
        changes["content"] = safe_content(title)
        reasons.append("content_rewrite_short")
    else:
        cleaned_content = surgical_cleanup(content)
        if cleaned_content != content:
            changes["content"] = cleaned_content
            reasons.append("content_legacy_cleanup")

    old_tags = [int(x) for x in (before.get("tag_ids") or [])]
    new_tags = []
    removed = []
    for tid in old_tags:
        if tid not in tag_cache:
            try:
                tag_cache[tid] = bridge.inspect("product_tag", tid)
            except Exception as exc:
                tag_cache[tid] = {"_inspect_error": str(exc), "id": tid, "name": ""}
        term = tag_cache[tid]
        if term.get("_inspect_error"):
            new_tags.append(tid)
            continue
        if obvious_bad_tag(term.get("name")):
            removed.append({"id": tid, "name": term.get("name")})
        else:
            new_tags.append(tid)
    if not same_ids(old_tags, new_tags):
        changes["tag_ids"] = new_tags
        reasons.append("garbage_tags")

    return changes, reasons, removed


def compare_changed_field(after, key, expected):
    actual = after.get(key)
    if key == "tag_ids":
        return same_ids(actual or [], expected or [])
    if key in ("content", "excerpt"):
        return normalize_text(actual) == normalize_text(expected)
    return str(actual if actual is not None else "") == str(expected if expected is not None else "")


def main():
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    token = os.environ.get("GITHUB_TOKEN", "")
    sha = os.environ.get("GITHUB_SHA", "main")
    event_path = os.environ.get("GITHUB_EVENT_PATH", "")
    base = os.environ.get("WP_BASE_URL", "")
    username = os.environ.get("WP_USERNAME", "")
    app_password = os.environ.get("WP_APP_PASSWORD", "")
    required = {"GITHUB_REPOSITORY": repo, "GITHUB_TOKEN": token, "GITHUB_EVENT_PATH": event_path,
                "WP_BASE_URL": base, "WP_USERNAME": username, "WP_APP_PASSWORD": app_password}
    missing = [k for k, v in required.items() if not v]
    if missing:
        raise RuntimeError("Missing required environment: " + ", ".join(missing))

    gh = GitHub(repo, token)
    wp = WordPressBridge(base, username, app_password)
    request_path = discover_request_path(event_path, "k20-200-completion-v3-requests/")
    request = json.loads(gh.get_file(request_path, sha))
    if request.get("locked_universe_total") != LOCKED_TOTAL or request.get("confirm_apply") is not True or request.get("site_write") is not True:
        raise RuntimeError("Request authorization/universe guard failed")

    all_items = []
    page = 1
    total = None
    total_pages = None
    while True:
        listing = wp.list_products(page, 100)
        if total is None:
            total = int(listing.get("total") or 0)
            total_pages = int(listing.get("total_pages") or 0)
        all_items.extend(listing.get("items") or [])
        if page >= total_pages:
            break
        page += 1

    if len(all_items) != total:
        raise RuntimeError(f"Universe list mismatch items={len(all_items)} total={total}")
    delta = total - LOCKED_TOTAL
    if delta < 0 or delta > 30:
        raise RuntimeError(f"Unexpected universe delta={delta}; fail closed")
    if delta + LOCKED_TOTAL > len(all_items):
        raise RuntimeError("Cannot reconstruct locked universe")
    locked = all_items[delta:delta + LOCKED_TOTAL]
    guard_ids = [int(x["id"]) for x in locked[200:250]]
    if guard_ids != EXPECTED_B05:
        raise RuntimeError(f"Batch05 guard mismatch delta={delta}; fail closed")

    batch_ids = {}
    targets = []
    for name, scope, start, end in BATCHES:
        ids = [int(x["id"]) for x in locked[start - 1:end]]
        if len(ids) != 50 or len(set(ids)) != 50:
            raise RuntimeError(f"Invalid resolution for {name}: {len(ids)} ids")
        batch_ids[name] = ids
        targets.extend(ids)
    if len(targets) != 200 or len(set(targets)) != 200:
        raise RuntimeError("Resolved 200-product package overlaps or is incomplete")

    tag_cache = {}
    rows = []
    errors = []
    stats = {
        "updated": 0, "no_op": 0, "content_rewritten": 0, "content_legacy_cleaned": 0,
        "excerpt_updated": 0, "seo_updated": 0, "garbage_tags_removed": 0,
        "alt_updated": 0, "alt_present": 0, "alt_review": 0,
    }

    for name, scope, _start, _end in BATCHES:
        for pid in batch_ids[name]:
            row = {"batch": name, "scope": scope, "id": pid, "started_utc": utc_now()}
            try:
                before = wp.inspect("product", pid)
                title = normalize_text(before.get("title"))
                row.update({"title": title, "status": before.get("status")})
                before_protected = {k: before.get(k) for k in PROTECTED}
                changes, reasons, removed_tags = build_changes(before, wp, tag_cache)
                row["reasons"] = reasons
                row["removed_tags"] = removed_tags
                row["changed_fields"] = list(changes.keys())

                if changes:
                    wp.apply_product(pid, changes)
                    stats["updated"] += 1
                    row["result"] = "PASS_UPDATED"
                    if "content" in changes:
                        if "content_rewrite_short" in reasons:
                            stats["content_rewritten"] += 1
                        else:
                            stats["content_legacy_cleaned"] += 1
                    if "excerpt" in changes:
                        stats["excerpt_updated"] += 1
                    if any(k.startswith("yoast_") for k in changes):
                        stats["seo_updated"] += 1
                    stats["garbage_tags_removed"] += len(removed_tags)
                else:
                    stats["no_op"] += 1
                    row["result"] = "PASS_NO_OP"

                after = wp.inspect("product", pid)
                protected_diff = {}
                for k in PROTECTED:
                    if jdump(before_protected.get(k)) != jdump(after.get(k)):
                        protected_diff[k] = {"before": before_protected.get(k), "after": after.get(k)}
                if protected_diff:
                    raise RuntimeError("Protected field changed: " + ",".join(protected_diff.keys()))
                declared_mismatch = {}
                for k, expected in changes.items():
                    if not compare_changed_field(after, k, expected):
                        declared_mismatch[k] = {"expected": expected, "actual": after.get(k)}
                if declared_mismatch:
                    raise RuntimeError("Readback mismatch: " + ",".join(declared_mismatch.keys()))

                alt_status = "NO_MEDIA"
                mid = int(after.get("featured_media") or 0)
                if mid > 0:
                    try:
                        media = wp.get_media(mid)
                        existing_alt = normalize_text(media.get("alt_text"))
                        if existing_alt:
                            alt_status = "ALT_PRESENT"
                            stats["alt_present"] += 1
                        elif int(media.get("post") or 0) == pid:
                            updated_media = wp.update_media_alt(mid, title)
                            if normalize_text(updated_media.get("alt_text")) != title:
                                raise RuntimeError("Media ALT readback mismatch")
                            alt_status = "ALT_UPDATED"
                            stats["alt_updated"] += 1
                        else:
                            alt_status = "ALT_REVIEW_PARENT_MISMATCH"
                            stats["alt_review"] += 1
                    except Exception as exc:
                        alt_status = "ALT_REVIEW_API_ERROR"
                        row["alt_error"] = str(exc)
                        stats["alt_review"] += 1
                row["alt_status"] = alt_status
                row.update({
                    "protected_ok": True,
                    "content_len_before": len(str(before.get("content") or "")),
                    "content_len_after": len(str(after.get("content") or "")),
                    "excerpt_len_after": len(str(after.get("excerpt") or "")),
                    "yoast_focuskw": after.get("yoast_focuskw"),
                    "yoast_title": after.get("yoast_title"),
                    "yoast_metadesc": after.get("yoast_metadesc"),
                    "category_ids": after.get("category_ids") or [],
                    "tag_ids": after.get("tag_ids") or [],
                    "featured_media": after.get("featured_media"),
                    "sku": after.get("sku"),
                    "regular_price": after.get("regular_price"),
                    "sale_price": after.get("sale_price"),
                    "stock_status": after.get("stock_status"),
                    "stock_quantity": after.get("stock_quantity"),
                    "finished_utc": utc_now(),
                })
            except Exception as exc:
                row["result"] = "FAIL"
                row["error"] = str(exc)
                errors.append({"batch": name, "id": pid, "message": str(exc)})
            rows.append(row)
            time.sleep(0.03)

    passed = sum(1 for r in rows if r.get("result") in ("PASS_UPDATED", "PASS_NO_OP"))
    ok = len(rows) == 200 and passed == 200 and not errors
    summary = {
        "ok": ok,
        "completed_utc": utc_now(),
        "locked_universe_total": LOCKED_TOTAL,
        "live_total": total,
        "front_offset": delta,
        "batch_ids": batch_ids,
        "requested": 200,
        "processed": len(rows),
        "passed": passed,
        **stats,
        "errors": errors,
        "protected_fields": PROTECTED,
        "drafts_preserved": True,
        "site_write": True,
        "request_path": request_path,
    }

    stem = os.path.splitext(os.path.basename(request_path))[0]
    rows_text = "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows)
    gh.put_file(f"k20-200-completion-results/{stem}-products.jsonl", rows_text,
                "ops: record V3 original-200 product readbacks")
    gh.put_file(f"k20-200-completion-results/{stem}-summary.json", json.dumps(summary, ensure_ascii=False, indent=2),
                "ops: record V3 original-200 completion summary")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if ok else 3


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(json.dumps({"ok": False, "fatal": str(exc), "utc": utc_now()}, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(2)
