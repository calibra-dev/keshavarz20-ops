#!/usr/bin/env python3
import base64
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone

BASELINE_PATHS = [
    "bridge-v3-results/0000-k20-final100-page20-20260909.json",
    "bridge-v3-results/0000-k20-final100-page21-20260909.json",
]
PLAN_PATH = "k20-final100-results/2026-09-09-final100-plan-v1.json"
RESULT_PATH = "k20-final100-results/2026-09-09-final100-result-v1.json"
PROTECTED = [
    "id", "title", "slug", "status", "url", "featured_media", "sku",
    "regular_price", "sale_price", "stock_status", "manage_stock", "stock_quantity",
]
PEST_PARENT = 25
PEST_CHILDREN = {"insecticide": 666, "fungicide": 657, "herbicide": 662, "acaricide": 664}
EXPECTED_TERM_FRAGMENTS = {
    25: ["سم"],
    666: ["حشره"],
    657: ["قارچ"],
    662: ["علف"],
    664: ["کنه"],
}
GENERIC_FOCUS_EXACT = {
    "کشاورز بیست", "کشاورزی بیست", "فروشگاه ایران کشت", "لوازم کشاورزی",
    "محصولات کشاورزی", "انواع سم", "انواع کود", "انواع بذر", "فروشگاه کشاورزی",
}
GENERIC_FOCUS_MARKERS = [
    "فروشگاه ایران کشت", "کشاورزی بیست", "انواع سم", "انواع کود", "انواع بذر",
    "لوازم ابیاری", "لوازم آبیاری", "انواع نهاده", "محصولات کشاورزی",
    "کود تقویتی", "کود ریشه زا", "کود مخصوص گلدهی", "سم های کشاورزی",
]


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def normalize_text(value):
    if value is None:
        return ""
    s = html.unescape(str(value))
    s = s.replace("ي", "ی").replace("ى", "ی").replace("ك", "ک")
    s = s.replace("\u200c", " ").replace("\u200f", " ").replace("\ufeff", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def norm_title_key(value):
    s = normalize_text(value).lower()
    s = re.sub(r"[\u060c,;؛:/\\|()\[\]{}]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def comma_count(value):
    return len(re.findall(r"[,،]", value or ""))


def focus_is_bad(value):
    f = normalize_text(value)
    if not f:
        return True
    if f in GENERIC_FOCUS_EXACT:
        return True
    if len(f) > 140:
        return True
    if comma_count(f) >= 2:
        return True
    if "فروشگاه ایران کشت" in f or "کشاورزی بیست" in f:
        return True
    if any(marker in f for marker in GENERIC_FOCUS_MARKERS) and comma_count(f) >= 1:
        return True
    return False


def same_ids(a, b):
    return [int(x) for x in (a or [])] == [int(x) for x in (b or [])]


def sorted_ids(value):
    return sorted(int(x) for x in (value or []))


def protected_snapshot(product):
    return {k: product.get(k) for k in PROTECTED}


def protected_equal(a, b):
    return all(a.get(k) == b.get(k) for k in PROTECTED)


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
            "User-Agent": "keshavarz20-final100-v1",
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
            "User-Agent": "keshavarz20-final100-v1",
        }
        self.endpoint = self.base + "/wp-json/keshavarz20-ops/v2/execute"
        self.health_url = self.base + "/wp-json/keshavarz20-ops/v2/health"

    def health(self):
        return http_json(self.health_url, headers=self.headers, timeout=120)

    def call(self, payload):
        return http_json(self.endpoint, method="POST", headers=self.headers, payload=payload, timeout=180)

    def list_products(self, page, per_page=50):
        r = self.call({
            "mode": "list", "resource": "product",
            "query": {"status": "any", "per_page": int(per_page), "page": int(page)},
            "changes": {}, "confirm": False,
        })
        if not r.get("ok"):
            raise RuntimeError(f"Product list failed page={page}: {r}")
        return r

    def inspect(self, resource, rid):
        r = self.call({
            "mode": "inspect", "resource": resource, "id": int(rid),
            "query": {}, "changes": {}, "confirm": False,
        })
        if not r.get("ok") or "before" not in r:
            raise RuntimeError(f"Inspect failed {resource}/{rid}: {r}")
        return r["before"]

    def apply_product(self, pid, changes):
        r = self.call({
            "mode": "apply", "resource": "product", "id": int(pid),
            "query": {}, "changes": changes, "confirm": True,
        })
        if not r.get("ok"):
            raise RuntimeError(f"Apply failed product/{pid}: {r}")
        return r


def unwrap_bridge_v3_snapshot(text):
    outer = json.loads(text)
    response = outer.get("response") if isinstance(outer, dict) else None
    if not isinstance(response, dict) or not response.get("ok"):
        raise RuntimeError("Locked Bridge v3 snapshot is missing a successful response")
    return response


def explicit_pesticide_class(title):
    t = normalize_text(title)
    checks = []
    patterns = {
        "insecticide": r"حشره\s*کش",
        "fungicide": r"قارچ\s*کش",
        "herbicide": r"علف\s*کش",
        "acaricide": r"کنه\s*کش",
    }
    for key, pattern in patterns.items():
        if re.search(pattern, t):
            checks.append(key)
    return checks[0] if len(checks) == 1 else None


def verify_category_terms(bridge):
    details = {}
    ok = True
    for tid, fragments in EXPECTED_TERM_FRAGMENTS.items():
        try:
            term = bridge.inspect("product_category", tid)
            name = normalize_text(term.get("name"))
            matched = bool(name) and any(fragment in name for fragment in fragments)
            details[str(tid)] = {"name": name, "matched": matched}
            if not matched:
                ok = False
        except Exception as exc:
            details[str(tid)] = {"error": str(exc), "matched": False}
            ok = False
    return ok, details


def build_plan_entry(before, duplicate_title_keys, category_terms_ok):
    pid = int(before["id"])
    title = normalize_text(before.get("title"))
    title_key = norm_title_key(title)
    current_focus = normalize_text(before.get("yoast_focuskw"))
    changes = {}
    reasons = []
    blocked = []

    if focus_is_bad(current_focus):
        if not title or len(title) > 140:
            blocked.append("focus_title_missing_or_too_long")
        elif duplicate_title_keys.get(title_key, 0) > 1:
            blocked.append("duplicate_title_focus_ambiguity")
        else:
            changes["yoast_focuskw"] = title
            reasons.append("replace_legacy_or_empty_focus_with_exact_live_product_title")

    desired_categories = sorted_ids(before.get("category_ids"))
    pclass = explicit_pesticide_class(title)
    if pclass and category_terms_ok:
        expected_child = PEST_CHILDREN[pclass]
        current = set(desired_categories)
        current -= set(PEST_CHILDREN.values())
        current.add(PEST_PARENT)
        current.add(expected_child)
        proposed = sorted(current)
        if proposed != desired_categories:
            changes["category_ids"] = proposed
            desired_categories = proposed
            reasons.append(f"explicit_title_pesticide_class:{pclass}")
    elif pclass and not category_terms_ok:
        reasons.append("category_change_skipped_runtime_term_verification_failed")

    return {
        "id": pid,
        "title": title,
        "status": before.get("status"),
        "url": before.get("url"),
        "current_focuskw": current_focus,
        "desired_focuskw": changes.get("yoast_focuskw", current_focus),
        "current_category_ids": sorted_ids(before.get("category_ids")),
        "desired_category_ids": desired_categories,
        "tag_ids_preserved": sorted_ids(before.get("tag_ids")),
        "changes": changes,
        "reasons": reasons,
        "blocked": blocked,
        "protected_before": protected_snapshot(before),
        "evidence": ["live_product_title", "live_product_taxonomy", "locked_live_batch_snapshot"],
    }


def score_product(entry, final_ok):
    if entry.get("blocked") or not final_ok:
        return 0
    return 100


def main():
    repo = os.environ["REPO"]
    token = os.environ["GH_TOKEN"]
    wp_base = os.environ["WP_BASE_URL"]
    wp_user = os.environ["WP_USERNAME"]
    wp_pass = os.environ["WP_APP_PASSWORD"]
    gh = GitHub(repo, token)
    bridge = WordPressBridge(wp_base, wp_user, wp_pass)

    health = bridge.health()
    if not health.get("ok"):
        raise RuntimeError(f"Bridge health failed: {health}")

    locked_pages = []
    for path in BASELINE_PATHS:
        locked_pages.append(unwrap_bridge_v3_snapshot(gh.get_file(path)))
    if [int(x.get("page", 0)) for x in locked_pages] != [20, 21]:
        raise RuntimeError("Locked baseline pages are not exactly page20/page21")
    for page in locked_pages:
        if int(page.get("per_page", 0)) != 50 or len(page.get("items") or []) != 50:
            raise RuntimeError("Locked baseline does not contain exactly 50 items per page")

    locked_ids_p20 = [int(x["id"]) for x in locked_pages[0]["items"]]
    locked_ids_p21 = [int(x["id"]) for x in locked_pages[1]["items"]]
    locked_ids = locked_ids_p20 + locked_ids_p21
    if len(locked_ids) != 100 or len(set(locked_ids)) != 100:
        raise RuntimeError("Locked final100 IDs are not exactly 100 unique products")

    # Hard drift guard before any mutation.
    live20 = bridge.list_products(20, 50)
    live21 = bridge.list_products(21, 50)
    live20_ids = [int(x["id"]) for x in (live20.get("items") or [])]
    live21_ids = [int(x["id"]) for x in (live21.get("items") or [])]
    if live20_ids != locked_ids_p20 or live21_ids != locked_ids_p21:
        result = {
            "ok": False, "complete": False, "stage": "prewrite_drift_guard",
            "locked_page20_ids": locked_ids_p20, "live_page20_ids": live20_ids,
            "locked_page21_ids": locked_ids_p21, "live_page21_ids": live21_ids,
            "writes_performed": 0, "generated_at_utc": utc_now(),
        }
        gh.put_file(RESULT_PATH, json.dumps(result, ensure_ascii=False, indent=2), "seo: record final100 prewrite drift failure")
        raise RuntimeError("Live page20/page21 IDs drifted from locked final100 baseline; zero writes performed")

    # Deep live baseline used for planning and all protection checks.
    baseline = {}
    for pid in locked_ids:
        before = bridge.inspect("product", pid)
        if int(before.get("id", 0)) != pid:
            raise RuntimeError(f"Inspect ID mismatch for {pid}")
        baseline[pid] = before

    title_counts = Counter(norm_title_key(baseline[pid].get("title")) for pid in locked_ids)
    category_terms_ok, category_term_details = verify_category_terms(bridge)

    plan_entries = []
    for pid in locked_ids:
        plan_entries.append(build_plan_entry(baseline[pid], title_counts, category_terms_ok))

    blocked_prewrite = [e for e in plan_entries if e["blocked"]]
    plan_doc = {
        "ok": len(blocked_prewrite) == 0,
        "scope": "live positions 951-1050 only (page20 + page21, 50 each)",
        "generated_at_utc": utc_now(),
        "product_count": 100,
        "locked_ids": locked_ids,
        "live_total_reported": int(live20.get("total", 0) or 0),
        "category_term_verification": {"enabled": category_terms_ok, "details": category_term_details},
        "gsc_note": "Same-URL GSC lookup was attempted before execution; exact URL filter returned no rows. No search-volume claim is fabricated.",
        "policy": {
            "focuskw": "replace only empty/legacy/generic spam with exact live product title",
            "categories": "only explicit pesticide class words in live title; runtime term IDs verified first",
            "tags": "preserve; no generic tag creation",
            "protected": PROTECTED,
        },
        "entries": plan_entries,
        "blocked_prewrite_count": len(blocked_prewrite),
    }
    gh.put_file(PLAN_PATH, json.dumps(plan_doc, ensure_ascii=False, indent=2), "seo: record guarded final100 product plan")

    # Fail closed before writes if a bad focus cannot be disambiguated safely.
    if blocked_prewrite:
        result = {
            "ok": False, "complete": False, "stage": "plan_blocked_before_write",
            "writes_performed": 0, "blocked_ids": [e["id"] for e in blocked_prewrite],
            "generated_at_utc": utc_now(),
        }
        gh.put_file(RESULT_PATH, json.dumps(result, ensure_ascii=False, indent=2), "seo: record final100 blocked plan")
        raise RuntimeError(f"Blocked before writes: {[e['id'] for e in blocked_prewrite]}")

    results = []
    writes = 0
    for entry in plan_entries:
        pid = entry["id"]
        original = baseline[pid]
        try:
            # Immediate prewrite inspection: no stale or cross-chat mutation allowed.
            pre = bridge.inspect("product", pid)
            if not protected_equal(original, pre):
                raise RuntimeError("protected_field_drift_before_write")
            if sorted_ids(pre.get("tag_ids")) != entry["tag_ids_preserved"]:
                raise RuntimeError("tag_drift_before_write")
            if sorted_ids(pre.get("category_ids")) != entry["current_category_ids"]:
                raise RuntimeError("category_drift_before_write")
            if normalize_text(pre.get("yoast_focuskw")) != entry["current_focuskw"]:
                raise RuntimeError("focuskw_drift_before_write")

            changes = dict(entry["changes"])
            if changes:
                bridge.apply_product(pid, changes)
                writes += 1
                post = bridge.inspect("product", pid)
                if not protected_equal(pre, post):
                    raise RuntimeError("protected_field_changed_after_write")
                if sorted_ids(post.get("tag_ids")) != entry["tag_ids_preserved"]:
                    raise RuntimeError("tag_changed_after_write")
                if "category_ids" in changes and sorted_ids(post.get("category_ids")) != entry["desired_category_ids"]:
                    raise RuntimeError("category_readback_mismatch")
                if "category_ids" not in changes and sorted_ids(post.get("category_ids")) != entry["current_category_ids"]:
                    raise RuntimeError("unexpected_category_change")
                if "yoast_focuskw" in changes and normalize_text(post.get("yoast_focuskw")) != normalize_text(entry["desired_focuskw"]):
                    raise RuntimeError("focuskw_readback_mismatch")
                if "yoast_focuskw" not in changes and normalize_text(post.get("yoast_focuskw")) != entry["current_focuskw"]:
                    raise RuntimeError("unexpected_focuskw_change")
                status = "PASS-UPDATED"
            else:
                post = pre
                status = "PASS-NO-OP"

            results.append({
                "id": pid, "title": entry["title"], "status": status,
                "changes": changes, "reasons": entry["reasons"],
                "readback_ok": True, "protected_ok": True,
                "tags_preserved": True, "qa_score": 100,
            })
        except Exception as exc:
            results.append({
                "id": pid, "title": entry["title"], "status": "FAIL",
                "changes": entry["changes"], "reasons": entry["reasons"],
                "readback_ok": False, "protected_ok": False,
                "tags_preserved": False, "qa_score": 0, "error": str(exc),
            })

    # Final full verification pass after every product has been processed.
    by_id = {r["id"]: r for r in results}
    final_failures = []
    for entry in plan_entries:
        pid = entry["id"]
        r = by_id[pid]
        if r["status"] == "FAIL":
            final_failures.append(pid)
            continue
        try:
            final = bridge.inspect("product", pid)
            original = baseline[pid]
            if not protected_equal(original, final):
                raise RuntimeError("final_protected_mismatch")
            if sorted_ids(final.get("tag_ids")) != entry["tag_ids_preserved"]:
                raise RuntimeError("final_tag_mismatch")
            if sorted_ids(final.get("category_ids")) != entry["desired_category_ids"]:
                raise RuntimeError("final_category_mismatch")
            if normalize_text(final.get("yoast_focuskw")) != normalize_text(entry["desired_focuskw"]):
                raise RuntimeError("final_focuskw_mismatch")
            r["final_verify_ok"] = True
            r["qa_score"] = score_product(entry, True)
        except Exception as exc:
            r["status"] = "FAIL"
            r["final_verify_ok"] = False
            r["qa_score"] = 0
            r["error"] = str(exc)
            final_failures.append(pid)

    updated = sum(1 for r in results if r["status"] == "PASS-UPDATED")
    noop = sum(1 for r in results if r["status"] == "PASS-NO-OP")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    scores = [r["qa_score"] for r in results]
    complete = len(results) == 100 and updated + noop == 100 and failed == 0 and min(scores) >= 97

    result_doc = {
        "ok": complete,
        "complete": complete,
        "scope": "live positions 951-1050 only (page20 + page21)",
        "generated_at_utc": utc_now(),
        "product_count": len(results),
        "writes_performed": writes,
        "pass_updated": updated,
        "pass_noop": noop,
        "fail": failed,
        "min_qa": min(scores) if scores else 0,
        "avg_qa": (sum(scores) / len(scores)) if scores else 0,
        "protected_fields_unchanged": failed == 0,
        "tags_preserved": failed == 0,
        "category_term_verification": {"enabled": category_terms_ok, "details": category_term_details},
        "results": results,
        "failure_ids": sorted(set(final_failures)),
    }
    gh.put_file(RESULT_PATH, json.dumps(result_doc, ensure_ascii=False, indent=2), "seo: record final100 verified apply/readback result")

    print(json.dumps({
        "complete": complete, "updated": updated, "noop": noop, "fail": failed,
        "writes": writes, "min_qa": result_doc["min_qa"], "result_path": RESULT_PATH,
    }, ensure_ascii=False))
    if not complete:
        sys.exit(2)


if __name__ == "__main__":
    main()
