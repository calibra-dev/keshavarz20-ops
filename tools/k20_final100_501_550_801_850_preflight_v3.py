#!/usr/bin/env python3
import json
import os
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# The Windows embeddable Python distribution runs in isolated path mode and
# does not automatically add the script directory to sys.path. Add this
# repository-local tools directory explicitly so the existing helper module
# can be imported without installing packages or changing product data.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from k20_complete_final100_v1 import (
    WordPressBridge,
    build_plan_entry,
    norm_title_key,
    normalize_text,
    utc_now,
    verify_category_terms,
)

PAGE_A = 11
PAGE_B = 17
OUT_DIR = Path("bridge-v3-results/final100-501-550-801-850")
RUN_ID = os.environ.get("GITHUB_RUN_ID", "local")
OUT_PATH = OUT_DIR / f"preflight-{RUN_ID}.json"
MAX_INSPECT_WORKERS = 6


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    bridge = WordPressBridge(
        os.environ["WP_BASE_URL"],
        os.environ["WP_USERNAME"],
        os.environ["WP_APP_PASSWORD"],
    )
    doc = {
        "ok": False,
        "preflight_only": True,
        "read_only": True,
        "writes_performed": 0,
        "run_id": RUN_ID,
        "generated_at_utc": utc_now(),
        "scope": {"501-550": {"page": PAGE_A}, "801-850": {"page": PAGE_B}},
        "inspect_workers": MAX_INSPECT_WORKERS,
    }
    try:
        health = bridge.health()
        doc["health"] = health
        if not health.get("ok"):
            raise RuntimeError(f"Bridge health failed: {health}")

        live_a = bridge.list_products(PAGE_A, 50)
        live_b = bridge.list_products(PAGE_B, 50)
        items_a = live_a.get("items") or []
        items_b = live_b.get("items") or []
        ids_a = [int(x["id"]) for x in items_a]
        ids_b = [int(x["id"]) for x in items_b]
        locked_ids = ids_a + ids_b
        doc["scope"] = {
            "501-550": {"page": PAGE_A, "ids": ids_a, "count": len(ids_a)},
            "801-850": {"page": PAGE_B, "ids": ids_b, "count": len(ids_b)},
        }
        doc["unique_id_count"] = len(set(locked_ids))
        if len(ids_a) != 50 or len(ids_b) != 50 or len(locked_ids) != 100 or len(set(locked_ids)) != 100:
            raise RuntimeError("Scope lock failed: expected 50+50 and 100 unique IDs")

        # Inspect calls are read-only and independent. Keep writes at zero while
        # reducing the long sequential runner time through bounded concurrency.
        baseline = {}

        def inspect_one(pid):
            item = bridge.inspect("product", pid)
            if int(item.get("id", 0)) != pid:
                raise RuntimeError(f"Baseline inspect ID mismatch for product {pid}")
            return pid, item

        with ThreadPoolExecutor(max_workers=MAX_INSPECT_WORKERS) as pool:
            futures = {pool.submit(inspect_one, pid): pid for pid in locked_ids}
            for future in as_completed(futures):
                pid, item = future.result()
                baseline[pid] = item

        if set(baseline) != set(locked_ids):
            raise RuntimeError("Baseline inspect did not return the full locked 100-product set")

        non_draft_b = [pid for pid in ids_b if normalize_text(baseline[pid].get("status")).lower() != "draft"]
        doc["page17_non_draft_ids"] = non_draft_b
        doc["page17_draft_count"] = 50 - len(non_draft_b)
        if non_draft_b:
            raise RuntimeError(f"Page17 draft guard failed: {non_draft_b}")

        title_counts = Counter(norm_title_key(baseline[pid].get("title")) for pid in locked_ids)
        category_terms_ok, category_term_details = verify_category_terms(bridge)
        entries = []
        ids_a_set = set(ids_a)
        for pid in locked_ids:
            entry = build_plan_entry(baseline[pid], title_counts, category_terms_ok)
            entry["wave"] = "501-550" if pid in ids_a_set else "801-850"
            entries.append(entry)

        blocked = [e for e in entries if e.get("blocked")]
        changed = [e for e in entries if e.get("changes")]
        focus_changed = [e for e in entries if "yoast_focuskw" in (e.get("changes") or {})]
        category_changed = [e for e in entries if "category_ids" in (e.get("changes") or {})]
        doc.update({
            "category_term_verification": {"enabled": category_terms_ok, "details": category_term_details},
            "blocked_prewrite_count": len(blocked),
            "blocked_ids": [e["id"] for e in blocked],
            "planned_change_count": len(changed),
            "planned_change_ids": [e["id"] for e in changed],
            "planned_focus_change_count": len(focus_changed),
            "planned_category_change_count": len(category_changed),
            "plan_entries": entries,
            "ok": not blocked,
        })
    except Exception as exc:
        doc["error"] = str(exc)
    finally:
        write_json(OUT_PATH, doc)
        print(json.dumps({
            "ok": doc.get("ok"),
            "run_id": RUN_ID,
            "read_only": True,
            "writes_performed": 0,
            "unique_id_count": doc.get("unique_id_count"),
            "page17_draft_count": doc.get("page17_draft_count"),
            "blocked_prewrite_count": doc.get("blocked_prewrite_count"),
            "planned_change_count": doc.get("planned_change_count"),
            "output": str(OUT_PATH),
            "error": doc.get("error"),
        }, ensure_ascii=False))


if __name__ == "__main__":
    main()
