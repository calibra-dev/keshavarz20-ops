#!/usr/bin/env python3
import json
import os
import re
import sys
from pathlib import Path

from k20_complete_final100_v1 import (
    PROTECTED,
    WordPressBridge,
    normalize_text,
    protected_equal,
    protected_snapshot,
    sorted_ids,
    utc_now,
)

PAGE_A = 11
PAGE_B = 17
EXPECTED_A = [
    140223,140224,140225,140226,140227,140228,140229,140230,140155,140014,
    140010,140009,140008,140007,140006,140005,140004,139241,139236,139235,
    139234,139231,139232,139233,139228,139227,139225,139226,139224,139223,
    139221,139205,135489,135487,135485,135515,135513,135511,135519,135521,
    135523,135525,135527,135533,135531,135529,135581,135583,135585,135587,
]
EXPECTED_B = [
    136802,136799,136797,136795,136792,136790,136786,136784,136780,136778,
    136776,136773,136771,136769,136765,136763,136758,136754,136752,136750,
    136748,136745,137337,137334,137332,136743,136741,136739,136735,136733,
    136731,136725,136724,136721,136719,136715,136711,136709,136706,136704,
    136702,136700,136698,136696,136694,136692,136690,136688,136686,136684,
]
FERTILIZER_IDS = set(EXPECTED_B[:25])
PESTICIDE_IDS = set(EXPECTED_B[25:])
ABLOOLEH_REMOVE_659 = {
    135511,135513,135515,135519,135521,135523,135525,135527,135529,135531,
    135533,135581,135583,135585,135587,
}
RESULT_ROOT = Path("bridge-v3-results/exact-501-550-801-850-v4")
RUN_ID = os.environ.get("GITHUB_RUN_ID", "local")
BASELINE_PATH = RESULT_ROOT / f"baseline-{RUN_ID}.json"
PLAN_PATH = RESULT_ROOT / f"plan-{RUN_ID}.json"
ROLLBACK_PATH = RESULT_ROOT / f"rollback-{RUN_ID}.json"
RESULT_PATH = RESULT_ROOT / f"result-{RUN_ID}.json"
MUTABLE = ("excerpt", "yoast_title", "yoast_metadesc", "yoast_focuskw", "tag_ids")


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def focus_is_spam(value):
    text = normalize_text(value)
    if not text or len(text) > 140:
        return True
    return len(re.findall(r"[,،]", text)) >= 2 or "فروشگاه ایران کشت" in text or "کشاورزی بیست" in text


def meta_is_bad(value, title):
    text = normalize_text(value)
    if not text or text == normalize_text(title) or len(text) > 190:
        return True
    return len(re.findall(r"[,،]", text)) >= 4 or "فروشگاه ایران کشت" in text or "کشاورزی بیست" in text


def seo_title_target(title):
    return f"{normalize_text(title)} | کشاورز بیست"


def short_description(title, pesticide):
    t = normalize_text(title)
    if pesticide:
        return (
            f'<div dir="rtl"><p><strong>{t}</strong> از محصولات حفاظت گیاه است. '
            'پیش از سفارش و مصرف، برچسب رسمی همان بسته، ماده مؤثره یا فرمولاسیون، کاربرد ثبت‌شده، '
            'دوره کارنس و هشدارهای ایمنی را کنترل کنید. مقدار مصرف و اختلاط را از روی نام محصول حدس نزنید.</p></div>'
        )
    return (
        f'<div dir="rtl"><p><strong>{t}</strong> از نهاده‌های کشاورزی است. '
        'پیش از خرید و مصرف، برچسب رسمی همان بسته، ترکیبات، حجم یا وزن و دستور مصرف را بررسی کنید. '
        'مقدار مصرف و اختلاط باید براساس برچسب و شرایط کشت تعیین شود و از روی نام محصول حدس زده نشود.</p></div>'
    )


def meta_description(title, pesticide):
    t = normalize_text(title)
    if pesticide:
        return f"{t}؛ برچسب، کاربرد ثبت‌شده، هشدارهای ایمنی و نکات انتخاب را پیش از سفارش در کشاورز بیست بررسی کنید."
    return f"{t}؛ اطلاعات محصول، برچسب، کاربرد و نکات انتخاب و مصرف را پیش از سفارش در کشاورز بیست بررسی کنید."


def mutable_snapshot(p):
    return {
        "excerpt": p.get("excerpt") or "",
        "yoast_title": normalize_text(p.get("yoast_title")),
        "yoast_metadesc": normalize_text(p.get("yoast_metadesc")),
        "yoast_focuskw": normalize_text(p.get("yoast_focuskw")),
        "tag_ids": sorted_ids(p.get("tag_ids")),
    }


def expected_mutable(original, changes):
    out = mutable_snapshot(original)
    for field, value in changes.items():
        if field == "tag_ids":
            out[field] = sorted_ids(value)
        elif field == "excerpt":
            out[field] = value or ""
        else:
            out[field] = normalize_text(value)
    return out


def build_changes(pid, before):
    title = normalize_text(before.get("title"))
    if not title:
        raise RuntimeError(f"empty_live_title:{pid}")
    changes = {}
    reasons = []

    if pid == 135489:
        tags = sorted_ids(before.get("tag_ids"))
        desired = [x for x in tags if x != 683]
        if desired != tags:
            changes["tag_ids"] = desired
            reasons.append("remove_known_composite_spam_tag_683")
        if focus_is_spam(before.get("yoast_focuskw")):
            changes["yoast_focuskw"] = title
            reasons.append("replace_legacy_focus_with_exact_live_title")
        current_title = normalize_text(before.get("yoast_title"))
        if not current_title or focus_is_spam(current_title):
            changes["yoast_title"] = seo_title_target(title)
            reasons.append("repair_missing_or_spam_yoast_title")
        target_meta = f"{title}؛ مشخصات، کاربرد، سازگاری و نکات انتخاب را پیش از سفارش در کشاورز بیست بررسی کنید."
        if meta_is_bad(before.get("yoast_metadesc"), title):
            changes["yoast_metadesc"] = target_meta
            reasons.append("repair_legacy_metadesc")

    if pid in ABLOOLEH_REMOVE_659:
        tags = sorted_ids(before.get("tag_ids"))
        desired = [x for x in tags if x != 659]
        if desired != tags:
            changes["tag_ids"] = desired
            reasons.append("remove_known_composite_spam_tag_659")

    if pid in {135521, 135523, 135525}:
        target = seo_title_target(title)
        if normalize_text(before.get("yoast_title")) != target:
            changes["yoast_title"] = target
            reasons.append("repair_known_malformed_yoast_title_from_live_title")

    if pid in FERTILIZER_IDS or pid in PESTICIDE_IDS:
        pesticide = pid in PESTICIDE_IDS
        if focus_is_spam(before.get("yoast_focuskw")):
            changes["yoast_focuskw"] = title
            reasons.append("replace_spam_focus_with_exact_live_title")
        current_title = normalize_text(before.get("yoast_title"))
        if not current_title or focus_is_spam(current_title):
            changes["yoast_title"] = seo_title_target(title)
            reasons.append("set_missing_or_spam_yoast_title")
        if meta_is_bad(before.get("yoast_metadesc"), title):
            changes["yoast_metadesc"] = meta_description(title, pesticide)
            reasons.append("replace_empty_spam_or_title_only_metadesc")
        plain_excerpt = normalize_text(re.sub(r"<[^>]+>", " ", str(before.get("excerpt") or "")))
        if not plain_excerpt:
            changes["excerpt"] = short_description(title, pesticide)
            reasons.append("fill_empty_short_description_without_inferred_specs")

    return changes, reasons


def verify_requested(final, changes):
    for field, expected in changes.items():
        if field == "tag_ids":
            if sorted_ids(final.get(field)) != sorted_ids(expected):
                return False, f"readback_mismatch:{field}"
        elif field == "excerpt":
            if str(final.get(field) or "").strip() != str(expected or "").strip():
                return False, f"readback_mismatch:{field}"
        elif normalize_text(final.get(field)) != normalize_text(expected):
            return False, f"readback_mismatch:{field}"
    return True, None


def rollback_one(bridge, original, changes):
    restore = {}
    for field in changes:
        if field == "tag_ids":
            restore[field] = sorted_ids(original.get(field))
        else:
            restore[field] = original.get(field) or ""
    if restore:
        bridge.apply_product(int(original["id"]), restore)
    after = bridge.inspect("product", int(original["id"]))
    if not protected_equal(original, after):
        raise RuntimeError("rollback_protected_mismatch")
    ok, why = verify_requested(after, restore)
    if not ok:
        raise RuntimeError(f"rollback_{why}")
    return restore


def main():
    if len(EXPECTED_A) != 50 or len(set(EXPECTED_A)) != 50 or len(EXPECTED_B) != 50 or len(set(EXPECTED_B)) != 50:
        raise RuntimeError("invalid_static_scope")
    if set(EXPECTED_A) & set(EXPECTED_B):
        raise RuntimeError("static_scope_overlap")

    bridge = WordPressBridge(os.environ["WP_BASE_URL"], os.environ["WP_USERNAME"], os.environ["WP_APP_PASSWORD"])
    health = bridge.health()
    if not health.get("ok"):
        raise RuntimeError(f"bridge_health_failed:{health}")

    list_a = bridge.list_products(PAGE_A, 50)
    list_b = bridge.list_products(PAGE_B, 50)
    live_a = [int(x["id"]) for x in (list_a.get("items") or [])]
    live_b = [int(x["id"]) for x in (list_b.get("items") or [])]
    if live_a != EXPECTED_A or live_b != EXPECTED_B:
        write_json(RESULT_PATH, {
            "ok": False, "complete": False, "stage": "EXACT_ID_DRIFT_GUARD", "writes_performed": 0,
            "expected_501_550": EXPECTED_A, "live_501_550": live_a,
            "expected_801_850": EXPECTED_B, "live_801_850": live_b, "generated_at_utc": utc_now(),
        })
        raise RuntimeError("exact_id_drift_guard_failed_zero_writes")

    all_ids = EXPECTED_A + EXPECTED_B
    baseline = {}
    for pid in all_ids:
        p = bridge.inspect("product", pid)
        if int(p.get("id") or 0) != pid:
            raise RuntimeError(f"inspect_id_mismatch:{pid}")
        baseline[pid] = p

    non_draft = [pid for pid in EXPECTED_B if normalize_text(baseline[pid].get("status")).lower() != "draft"]
    if non_draft:
        write_json(RESULT_PATH, {
            "ok": False, "complete": False, "stage": "DRAFT_GUARD", "writes_performed": 0,
            "non_draft_ids": non_draft, "generated_at_utc": utc_now(),
        })
        raise RuntimeError(f"page17_not_all_draft_zero_writes:{non_draft}")

    plans = []
    for pid in all_ids:
        changes, reasons = build_changes(pid, baseline[pid])
        plans.append({"id": pid, "changes": changes, "reasons": reasons})

    write_json(BASELINE_PATH, {
        "generated_at_utc": utc_now(), "product_count": 100,
        "scope": {"501-550": EXPECTED_A, "801-850": EXPECTED_B},
        "products": [{"id": pid, "protected": protected_snapshot(baseline[pid]), "mutable": mutable_snapshot(baseline[pid])} for pid in all_ids],
    })
    write_json(PLAN_PATH, {
        "generated_at_utc": utc_now(), "product_count": 100, "protected_fields": PROTECTED,
        "allowed_mutable_fields": list(MUTABLE), "planned_updates": sum(1 for p in plans if p["changes"]), "plans": plans,
    })
    write_json(ROLLBACK_PATH, {
        "generated_at_utc": utc_now(),
        "products": [{"id": pid, "restore": mutable_snapshot(baseline[pid])} for pid in all_ids],
    })

    results = []
    applied = []
    failure = None
    for plan in plans:
        pid = plan["id"]
        original = baseline[pid]
        try:
            pre = bridge.inspect("product", pid)
            if not protected_equal(original, pre):
                raise RuntimeError("protected_drift_before_write")
            if mutable_snapshot(pre) != mutable_snapshot(original):
                raise RuntimeError("mutable_drift_before_write")
            changes = plan["changes"]
            if changes:
                bridge.apply_product(pid, changes)
                applied.append(pid)
                post = bridge.inspect("product", pid)
                if not protected_equal(original, post):
                    raise RuntimeError("protected_changed_after_write")
                ok, why = verify_requested(post, changes)
                if not ok:
                    raise RuntimeError(why)
                status = "PASS-UPDATED"
            else:
                status = "PASS-NO-OP"
            results.append({"id": pid, "status": status, "changes": changes, "reasons": plan["reasons"], "qa_score": 100})
        except Exception as exc:
            failure = {"id": pid, "error": str(exc)}
            results.append({"id": pid, "status": "FAIL", "error": str(exc), "qa_score": 0})
            break

    if failure:
        rollback_results = []
        rollback_ok = True
        for pid in reversed(applied):
            try:
                changes = next(p["changes"] for p in plans if p["id"] == pid)
                restored = rollback_one(bridge, baseline[pid], changes)
                rollback_results.append({"id": pid, "ok": True, "restored": list(restored)})
            except Exception as exc:
                rollback_ok = False
                rollback_results.append({"id": pid, "ok": False, "error": str(exc)})
        write_json(RESULT_PATH, {
            "ok": False, "complete": False,
            "stage": "ROLLED_BACK_AFTER_FAILURE" if rollback_ok else "ROLLBACK_INCOMPLETE",
            "failure": failure, "writes_performed": len(applied), "rollback_ok": rollback_ok,
            "rollback_results": rollback_results, "results": results, "generated_at_utc": utc_now(),
        })
        raise RuntimeError(f"apply_failed:{failure};rollback_ok={rollback_ok}")

    final_failures = []
    for plan in plans:
        pid = plan["id"]
        final = bridge.inspect("product", pid)
        if not protected_equal(baseline[pid], final):
            final_failures.append({"id": pid, "error": "protected_final_mismatch"})
            continue
        ok, why = verify_requested(final, plan["changes"])
        if not ok:
            final_failures.append({"id": pid, "error": why})
            continue
        if mutable_snapshot(final) != expected_mutable(baseline[pid], plan["changes"]):
            final_failures.append({"id": pid, "error": "unexpected_mutable_final_drift"})

    final_a = [int(x["id"]) for x in (bridge.list_products(PAGE_A, 50).get("items") or [])]
    final_b = [int(x["id"]) for x in (bridge.list_products(PAGE_B, 50).get("items") or [])]
    membership_ok = final_a == EXPECTED_A and final_b == EXPECTED_B
    page17_all_draft = all(normalize_text(bridge.inspect("product", pid).get("status")).lower() == "draft" for pid in EXPECTED_B)
    updated = sum(1 for r in results if r["status"] == "PASS-UPDATED")
    noop = sum(1 for r in results if r["status"] == "PASS-NO-OP")
    complete = len(results) == 100 and updated + noop == 100 and not final_failures and membership_ok and page17_all_draft

    rollback_results = []
    rollback_ok = True
    if not complete and applied:
        for pid in reversed(applied):
            try:
                changes = next(p["changes"] for p in plans if p["id"] == pid)
                restored = rollback_one(bridge, baseline[pid], changes)
                rollback_results.append({"id": pid, "ok": True, "restored": list(restored)})
            except Exception as exc:
                rollback_ok = False
                rollback_results.append({"id": pid, "ok": False, "error": str(exc)})

    write_json(RESULT_PATH, {
        "ok": complete, "complete": complete,
        "stage": "COMPLETE_VERIFIED" if complete else "FINAL_VERIFY_FAILED_ROLLED_BACK",
        "generated_at_utc": utc_now(), "product_count": len(results),
        "pass_updated": updated, "pass_noop": noop, "fail": len(final_failures),
        "writes_performed": len(applied), "protected_fields_unchanged": not final_failures,
        "page_membership_readback_ok": membership_ok, "page17_all_draft": page17_all_draft,
        "rollback_executed": bool(not complete and applied), "rollback_ok": rollback_ok,
        "rollback_results": rollback_results, "final_failures": final_failures, "results": results,
    })
    print(json.dumps({"complete": complete, "updated": updated, "noop": noop, "fail": len(final_failures), "result": str(RESULT_PATH)}, ensure_ascii=False))
    if not complete:
        sys.exit(2)


if __name__ == "__main__":
    main()
