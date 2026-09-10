#!/usr/bin/env python3
import json
import os
import sys
from collections import Counter
from pathlib import Path

from k20_complete_final100_v1 import (
    PROTECTED,
    WordPressBridge,
    build_plan_entry,
    norm_title_key,
    normalize_text,
    protected_equal,
    protected_snapshot,
    sorted_ids,
    utc_now,
    verify_category_terms,
)

PAGE_A = 11
PAGE_B = 17
WAVE_A = "501-550"
WAVE_B = "801-850"
RESULT_ROOT = Path("bridge-v3-results/final100-501-550-801-850")
RUN_ID = os.environ.get("GITHUB_RUN_ID", "local")
BASELINE_PATH = RESULT_ROOT / f"baseline-{RUN_ID}.json"
PLAN_PATH = RESULT_ROOT / f"plan-{RUN_ID}.json"
ROLLBACK_PATH = RESULT_ROOT / f"rollback-manifest-{RUN_ID}.json"
RESULT_PATH = RESULT_ROOT / f"result-{RUN_ID}.json"


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def mutable_snapshot(product):
    return {
        "yoast_focuskw": normalize_text(product.get("yoast_focuskw")),
        "category_ids": sorted_ids(product.get("category_ids")),
        "tag_ids": sorted_ids(product.get("tag_ids")),
    }


def entry_final_ok(entry, original, final):
    if not protected_equal(original, final):
        return False, "protected_mismatch"
    if sorted_ids(final.get("tag_ids")) != entry["tag_ids_preserved"]:
        return False, "tag_mismatch"
    if sorted_ids(final.get("category_ids")) != entry["desired_category_ids"]:
        return False, "category_mismatch"
    if normalize_text(final.get("yoast_focuskw")) != normalize_text(entry["desired_focuskw"]):
        return False, "focuskw_mismatch"
    return True, None


def rollback_applied(bridge, baseline, entries_by_id, applied_ids):
    results = []
    all_ok = True
    for pid in reversed(applied_ids):
        entry = entries_by_id[pid]
        original = baseline[pid]
        changes = entry["changes"]
        try:
            current = bridge.inspect("product", pid)
            if not protected_equal(original, current):
                raise RuntimeError("rollback_blocked_protected_drift")
            if sorted_ids(current.get("tag_ids")) != entry["tag_ids_preserved"]:
                raise RuntimeError("rollback_blocked_tag_drift")
            if "category_ids" in changes and sorted_ids(current.get("category_ids")) != entry["desired_category_ids"]:
                raise RuntimeError("rollback_blocked_category_external_drift")
            if "yoast_focuskw" in changes and normalize_text(current.get("yoast_focuskw")) != normalize_text(entry["desired_focuskw"]):
                raise RuntimeError("rollback_blocked_focus_external_drift")

            restore = {}
            if "category_ids" in changes:
                restore["category_ids"] = sorted_ids(original.get("category_ids"))
            if "yoast_focuskw" in changes:
                restore["yoast_focuskw"] = normalize_text(original.get("yoast_focuskw"))
            if restore:
                bridge.apply_product(pid, restore)

            post = bridge.inspect("product", pid)
            if not protected_equal(original, post):
                raise RuntimeError("rollback_protected_verify_failed")
            if sorted_ids(post.get("tag_ids")) != sorted_ids(original.get("tag_ids")):
                raise RuntimeError("rollback_tag_verify_failed")
            if sorted_ids(post.get("category_ids")) != sorted_ids(original.get("category_ids")):
                raise RuntimeError("rollback_category_verify_failed")
            if normalize_text(post.get("yoast_focuskw")) != normalize_text(original.get("yoast_focuskw")):
                raise RuntimeError("rollback_focus_verify_failed")
            results.append({"id": pid, "ok": True, "restored": restore})
        except Exception as exc:
            all_ok = False
            results.append({"id": pid, "ok": False, "error": str(exc)})
    return all_ok, results


def main():
    RESULT_ROOT.mkdir(parents=True, exist_ok=True)
    wp_base = os.environ["WP_BASE_URL"]
    wp_user = os.environ["WP_USERNAME"]
    wp_pass = os.environ["WP_APP_PASSWORD"]
    bridge = WordPressBridge(wp_base, wp_user, wp_pass)

    health = bridge.health()
    if not health.get("ok"):
        raise RuntimeError(f"Bridge health failed: {health}")

    # Fresh live scope lock. No write is allowed before all 100 IDs are fixed.
    live_a = bridge.list_products(PAGE_A, 50)
    live_b = bridge.list_products(PAGE_B, 50)
    items_a = live_a.get("items") or []
    items_b = live_b.get("items") or []
    ids_a = [int(x["id"]) for x in items_a]
    ids_b = [int(x["id"]) for x in items_b]
    locked_ids = ids_a + ids_b
    if len(items_a) != 50 or len(items_b) != 50:
        raise RuntimeError("Scope lock failed: page11/page17 must each contain exactly 50 products")
    if len(locked_ids) != 100 or len(set(locked_ids)) != 100:
        raise RuntimeError("Scope lock failed: final100 is not exactly 100 unique product IDs")

    baseline = {}
    for pid in locked_ids:
        before = bridge.inspect("product", pid)
        if int(before.get("id", 0)) != pid:
            raise RuntimeError(f"Baseline inspect ID mismatch for product {pid}")
        baseline[pid] = before

    # Wave B is explicitly required to remain draft. Fail before writes if not true now.
    not_draft_b = [pid for pid in ids_b if normalize_text(baseline[pid].get("status")).lower() != "draft"]
    baseline_doc = {
        "ok": not not_draft_b,
        "run_id": RUN_ID,
        "generated_at_utc": utc_now(),
        "scope": {WAVE_A: {"page": PAGE_A, "ids": ids_a}, WAVE_B: {"page": PAGE_B, "ids": ids_b}},
        "total_reported": {"page11": live_a.get("total"), "page17": live_b.get("total")},
        "page17_non_draft_ids": not_draft_b,
        "products": [
            {
                "id": pid,
                "wave": WAVE_A if pid in set(ids_a) else WAVE_B,
                "title": normalize_text(baseline[pid].get("title")),
                "protected": protected_snapshot(baseline[pid]),
                "mutable": mutable_snapshot(baseline[pid]),
            }
            for pid in locked_ids
        ],
    }
    write_json(BASELINE_PATH, baseline_doc)
    if not_draft_b:
        write_json(RESULT_PATH, {
            "ok": False, "complete": False, "stage": "prewrite_page17_draft_guard",
            "run_id": RUN_ID, "writes_performed": 0, "page17_non_draft_ids": not_draft_b,
            "generated_at_utc": utc_now(),
        })
        raise RuntimeError(f"Page17 draft guard failed for IDs: {not_draft_b}")

    title_counts = Counter(norm_title_key(baseline[pid].get("title")) for pid in locked_ids)
    category_terms_ok, category_term_details = verify_category_terms(bridge)
    plan_entries = []
    for pid in locked_ids:
        entry = build_plan_entry(baseline[pid], title_counts, category_terms_ok)
        entry["wave"] = WAVE_A if pid in set(ids_a) else WAVE_B
        entry["evidence"] = ["fresh_live_scope_lock", "deep_live_baseline", "live_product_title", "live_product_taxonomy"]
        plan_entries.append(entry)
    entries_by_id = {e["id"]: e for e in plan_entries}
    blocked = [e for e in plan_entries if e.get("blocked")]

    write_json(PLAN_PATH, {
        "ok": not blocked,
        "run_id": RUN_ID,
        "generated_at_utc": utc_now(),
        "scope": "exactly current page11 (501-550) + page17 (801-850), 50 each",
        "product_count": 100,
        "locked_ids": locked_ids,
        "category_term_verification": {"enabled": category_terms_ok, "details": category_term_details},
        "protected_fields": PROTECTED,
        "blocked_prewrite_count": len(blocked),
        "entries": plan_entries,
    })
    write_json(ROLLBACK_PATH, {
        "run_id": RUN_ID,
        "generated_at_utc": utc_now(),
        "purpose": "Verified rollback source for only fields this run is allowed to mutate",
        "products": [
            {
                "id": pid,
                "wave": entries_by_id[pid]["wave"],
                "restore": {
                    "yoast_focuskw": normalize_text(baseline[pid].get("yoast_focuskw")),
                    "category_ids": sorted_ids(baseline[pid].get("category_ids")),
                },
                "protected": protected_snapshot(baseline[pid]),
                "tag_ids": sorted_ids(baseline[pid].get("tag_ids")),
            }
            for pid in locked_ids
        ],
    })
    if blocked:
        write_json(RESULT_PATH, {
            "ok": False, "complete": False, "stage": "plan_blocked_before_write",
            "run_id": RUN_ID, "writes_performed": 0,
            "blocked_ids": [e["id"] for e in blocked], "generated_at_utc": utc_now(),
        })
        raise RuntimeError(f"Plan blocked before writes: {[e['id'] for e in blocked]}")

    results = []
    applied_ids = []
    failure = None
    for entry in plan_entries:
        pid = entry["id"]
        original = baseline[pid]
        try:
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
                applied_ids.append(pid)
                post = bridge.inspect("product", pid)
                ok, why = entry_final_ok(entry, original, post)
                if not ok:
                    raise RuntimeError(f"immediate_readback_failed:{why}")
                status = "PASS-UPDATED"
            else:
                post = pre
                ok, why = entry_final_ok(entry, original, post)
                if not ok:
                    raise RuntimeError(f"noop_readback_failed:{why}")
                status = "PASS-NO-OP"

            results.append({
                "id": pid, "wave": entry["wave"], "title": entry["title"],
                "status": status, "changes": changes, "reasons": entry["reasons"],
                "readback_ok": True, "protected_ok": True, "tags_preserved": True, "qa_score": 100,
            })
        except Exception as exc:
            failure = {"id": pid, "stage": "apply_or_immediate_readback", "error": str(exc)}
            results.append({
                "id": pid, "wave": entry["wave"], "title": entry["title"], "status": "FAIL",
                "changes": entry["changes"], "error": str(exc), "qa_score": 0,
            })
            break

    if failure:
        rollback_ok, rollback_results = rollback_applied(bridge, baseline, entries_by_id, applied_ids)
        write_json(RESULT_PATH, {
            "ok": False, "complete": False, "stage": "rolled_back_after_apply_failure" if rollback_ok else "rollback_incomplete",
            "run_id": RUN_ID, "generated_at_utc": utc_now(), "failure": failure,
            "writes_performed": len(applied_ids), "rollback_ok": rollback_ok,
            "rollback_results": rollback_results, "results": results,
        })
        raise RuntimeError(f"Final100 apply failed at {failure}; rollback_ok={rollback_ok}")

    # Independent final readback of all 100 after all planned writes/no-ops.
    final_failures = []
    protected_diff_ids = []
    final_statuses = {}
    for entry in plan_entries:
        pid = entry["id"]
        try:
            final = bridge.inspect("product", pid)
            final_statuses[pid] = normalize_text(final.get("status")).lower()
            if not protected_equal(baseline[pid], final):
                protected_diff_ids.append(pid)
            ok, why = entry_final_ok(entry, baseline[pid], final)
            if not ok:
                raise RuntimeError(why)
        except Exception as exc:
            final_failures.append({"id": pid, "error": str(exc)})

    # Independent list readback also proves the locked page membership did not move during this run.
    final_list_a = bridge.list_products(PAGE_A, 50)
    final_list_b = bridge.list_products(PAGE_B, 50)
    final_ids_a = [int(x["id"]) for x in (final_list_a.get("items") or [])]
    final_ids_b = [int(x["id"]) for x in (final_list_b.get("items") or [])]
    membership_ok = final_ids_a == ids_a and final_ids_b == ids_b
    page17_all_draft = all(final_statuses.get(pid) == "draft" for pid in ids_b)

    updated = sum(1 for r in results if r.get("status") == "PASS-UPDATED")
    noop = sum(1 for r in results if r.get("status") == "PASS-NO-OP")
    min_qa = min((r.get("qa_score", 0) for r in results), default=0)
    complete = (
        len(results) == 100
        and updated + noop == 100
        and not final_failures
        and not protected_diff_ids
        and membership_ok
        and page17_all_draft
        and min_qa >= 97
    )

    if not complete and applied_ids:
        rollback_ok, rollback_results = rollback_applied(bridge, baseline, entries_by_id, applied_ids)
    else:
        rollback_ok, rollback_results = True, []

    result_doc = {
        "ok": complete,
        "complete": complete,
        "stage": "COMPLETE_VERIFIED" if complete else "final_verification_failed_rolled_back",
        "run_id": RUN_ID,
        "generated_at_utc": utc_now(),
        "scope": {WAVE_A: {"page": PAGE_A, "ids": ids_a}, WAVE_B: {"page": PAGE_B, "ids": ids_b}},
        "product_count": len(results),
        "writes_performed": len(applied_ids),
        "pass_updated": updated,
        "pass_noop": noop,
        "fail": len(final_failures),
        "min_qa": min_qa,
        "protected_diff_count": len(protected_diff_ids),
        "protected_diff_ids": protected_diff_ids,
        "page_membership_readback_ok": membership_ok,
        "page17_all_draft": page17_all_draft,
        "final_failures": final_failures,
        "rollback_manifest": str(ROLLBACK_PATH),
        "rollback_executed": bool(not complete and applied_ids),
        "rollback_ok": rollback_ok,
        "rollback_results": rollback_results,
        "results": results,
    }
    write_json(RESULT_PATH, result_doc)
    print(json.dumps({
        "complete": complete, "run_id": RUN_ID, "updated": updated, "noop": noop,
        "writes": len(applied_ids), "min_qa": min_qa,
        "protected_diff_count": len(protected_diff_ids), "page17_all_draft": page17_all_draft,
        "result_path": str(RESULT_PATH),
    }, ensure_ascii=False))
    if not complete:
        sys.exit(2)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        RESULT_ROOT.mkdir(parents=True, exist_ok=True)
        fatal = RESULT_ROOT / f"fatal-{RUN_ID}.json"
        if not fatal.exists():
            write_json(fatal, {"ok": False, "complete": False, "run_id": RUN_ID, "generated_at_utc": utc_now(), "error": str(exc)})
        raise
