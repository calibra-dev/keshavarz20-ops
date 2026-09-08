#!/usr/bin/env python3
"""Strict non-secret validator for keshavarz20.com IndexNow bootstrap evidence."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ALLOWED_CODES = {200, 202}
SECRET_KEYS = {
    "key",
    "api_key",
    "apikey",
    "password",
    "wp_app_password",
    "wp_password",
    "token",
    "gh_token",
    "authorization",
}


def fail(message: str) -> None:
    raise ValueError(message)


def walk_for_secret_keys(value: Any, path: str = "$") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).strip().lower()
            if normalized in SECRET_KEYS:
                fail(f"secret-like field is not allowed in durable evidence: {path}.{key}")
            walk_for_secret_keys(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            walk_for_secret_keys(child, f"{path}[{index}]")


def require_true(data: dict[str, Any], key: str) -> None:
    if data.get(key) is not True:
        fail(f"{key} must be true")


def validate(data: dict[str, Any]) -> dict[str, Any]:
    walk_for_secret_keys(data)

    if data.get("ok") is not True:
        fail("ok must be true")

    site = str(data.get("site", "")).rstrip("/")
    if site != "https://keshavarz20.com":
        fail(f"unexpected site: {site!r}")

    for key in (
        "official_plugin_active",
        "auto_submission",
        "api_key_present",
        "api_key_marked_valid",
        "key_file_verified",
    ):
        require_true(data, key)

    if int(data.get("key_file_http", 0)) != 200:
        fail("key_file_http must be 200")
    if int(data.get("robots_http", 0)) != 200:
        fail("robots_http must be 200")

    sitemap_http = int(data.get("sitemap_index_http", 0))
    if sitemap_http < 200 or sitemap_http >= 300:
        fail(f"sitemap_index_http must be 2xx, got {sitemap_http}")

    discovered = int(data.get("discovered_urls", 0))
    submitted = int(data.get("submitted_urls", 0))
    if discovered <= 0:
        fail("discovered_urls must be greater than zero")
    if submitted <= 0:
        fail("submitted_urls must be greater than zero")
    if submitted != discovered:
        fail(f"submitted_urls ({submitted}) must equal discovered_urls ({discovered})")

    batches = data.get("batches")
    if not isinstance(batches, list) or not batches:
        fail("batches must be a non-empty list")

    batch_total = 0
    codes: list[int] = []
    for index, batch in enumerate(batches, start=1):
        if not isinstance(batch, dict):
            fail(f"batch {index} must be an object")
        if batch.get("ok") is not True:
            fail(f"batch {index} ok must be true")
        code = int(batch.get("http_code", 0))
        if code not in ALLOWED_CODES:
            fail(f"batch {index} HTTP code must be 200 or 202, got {code}")
        count = int(batch.get("url_count", 0))
        if count <= 0 or count > 10000:
            fail(f"batch {index} url_count must be 1..10000, got {count}")
        error = str(batch.get("error", ""))
        if error:
            fail(f"batch {index} contains non-empty error: {error}")
        batch_total += count
        codes.append(code)

    if batch_total != submitted:
        fail(f"sum(batch.url_count) ({batch_total}) must equal submitted_urls ({submitted})")

    errors = data.get("errors", [])
    if not isinstance(errors, list):
        fail("errors must be a list")
    if errors:
        fail(f"errors must be empty for final evidence, got {len(errors)} item(s)")

    completed = data.get("completed_utc")
    if not completed:
        fail("completed_utc is required")

    return {
        "ok": True,
        "site": site,
        "discovered_urls": discovered,
        "submitted_urls": submitted,
        "batch_http_codes": codes,
        "key_file_http": 200,
        "robots_http": 200,
        "sitemap_index_http": sitemap_http,
        "completed_utc": completed,
    }


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"usage: {Path(argv[0]).name} indexnow-results/<result>.json", file=sys.stderr)
        return 2

    path = Path(argv[1])
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            fail("top-level JSON must be an object")
        summary = validate(data)
    except Exception as exc:  # noqa: BLE001 - CLI must report any validation/read failure.
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
