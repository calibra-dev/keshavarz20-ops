#!/usr/bin/env python3
"""Keshavarz20 daily agriculture-news draft engine.

Runs at 08:00 Asia/Tehran from GitHub Actions. It performs a two-pass web-research
workflow with OpenAI Responses + Web Search, writes an original Persian article,
generates a relevant editorial featured image, uploads it to WordPress, and creates
ONLY a draft in the custom post type `news` via WordPress XML-RPC.

No article is published automatically.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xmlrpc.client
from pathlib import Path
from typing import Any, Iterable
from zoneinfo import ZoneInfo

TEHRAN = ZoneInfo("Asia/Tehran")
OPENAI_BASE = "https://api.openai.com/v1"
AGRI_CATEGORY_ID = 839
AGRI_CATEGORY_NAME = "کشاورزی"
ENGINE_VERSION = "2.0.0"


def log(msg: str) -> None:
    print(f"[k20-news] {msg}", flush=True)


def env_required(name: str) -> str:
    value = (os.environ.get(name) or "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable/secret: {name}")
    return value


def json_request(url: str, *, method: str = "GET", headers: dict[str, str] | None = None,
                 payload: Any | None = None, timeout: int = 180, retries: int = 3) -> Any:
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    hdr = {"Accept": "application/json", "User-Agent": f"keshavarz20-news-engine/{ENGINE_VERSION}"}
    if headers:
        hdr.update(headers)
    if body is not None:
        hdr.setdefault("Content-Type", "application/json; charset=utf-8")
    last: Exception | None = None
    for attempt in range(retries):
        req = urllib.request.Request(url, data=body, method=method, headers=hdr)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:6000]
            last = RuntimeError(f"HTTP {e.code} from {url}: {detail}")
            if e.code < 500 and e.code != 429:
                raise last
        except Exception as e:
            last = e
        if attempt < retries - 1:
            time.sleep(2 + attempt * 4)
    assert last is not None
    raise last


def response_text(resp: dict[str, Any]) -> str:
    chunks: list[str] = []
    for item in resp.get("output", []) or []:
        if item.get("type") != "message":
            continue
        for content in item.get("content", []) or []:
            if content.get("type") == "output_text" and content.get("text"):
                chunks.append(content["text"])
    if not chunks:
        raise RuntimeError(f"OpenAI response contained no output_text. status={resp.get('status')}")
    return "\n".join(chunks)


def collect_web_sources(obj: Any) -> list[dict[str, str]]:
    found: dict[str, dict[str, str]] = {}

    def walk(x: Any) -> None:
        if isinstance(x, dict):
            url = x.get("url")
            if isinstance(url, str) and url.startswith(("http://", "https://")):
                title = x.get("title") if isinstance(x.get("title"), str) else ""
                found.setdefault(url, {"url": url, "title": title})
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(obj)
    return list(found.values())


def openai_response(api_key: str, *, model: str, schema_name: str, schema: dict[str, Any],
                    instructions: str, user_prompt: str, max_output_tokens: int = 16000,
                    max_tool_calls: int = 24) -> tuple[dict[str, Any], list[dict[str, str]], dict[str, Any]]:
    payload = {
        "model": model,
        "store": False,
        "reasoning": {"effort": "max"},
        "tools": [{
            "type": "web_search",
            "search_context_size": "high",
            "user_location": {"type": "approximate", "country": "IR", "timezone": "Asia/Tehran"},
        }],
        "tool_choice": "auto",
        "max_tool_calls": max_tool_calls,
        "max_output_tokens": max_output_tokens,
        "include": ["web_search_call.action.sources"],
        "text": {
            "verbosity": "high",
            "format": {
                "type": "json_schema",
                "name": schema_name,
                "strict": True,
                "schema": schema,
            },
        },
        "instructions": instructions,
        "input": user_prompt,
    }
    resp = json_request(
        f"{OPENAI_BASE}/responses",
        method="POST",
        headers={"Authorization": f"Bearer {api_key}"},
        payload=payload,
        timeout=900,
        retries=3,
    )
    text = response_text(resp)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Structured response was not valid JSON: {e}: {text[:1000]}") from e
    return data, collect_web_sources(resp), resp


def discovery_schema() -> dict[str, Any]:
    candidate = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "rank": {"type": "integer"},
            "headline": {"type": "string"},
            "topic_key": {"type": "string"},
            "why_important": {"type": "string"},
            "iran_relevance": {"type": "string"},
            "published_within_window": {"type": "boolean"},
            "first_seen_at": {"type": "string"},
            "trend_score": {"type": "integer", "minimum": 0, "maximum": 100},
            "source_count": {"type": "integer", "minimum": 0},
            "source_urls": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["rank", "headline", "topic_key", "why_important", "iran_relevance",
                     "published_within_window", "first_seen_at", "trend_score", "source_count", "source_urls"],
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "window_start": {"type": "string"},
            "window_end": {"type": "string"},
            "search_summary": {"type": "string"},
            "candidates": {"type": "array", "minItems": 1, "maxItems": 5, "items": candidate},
            "selected_rank": {"type": "integer"},
            "selection_reason": {"type": "string"},
        },
        "required": ["window_start", "window_end", "search_summary", "candidates", "selected_rank", "selection_reason"],
    }


def article_schema() -> dict[str, Any]:
    source = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "publisher": {"type": "string"},
            "title": {"type": "string"},
            "url": {"type": "string"},
            "published_at": {"type": "string"},
            "role": {"type": "string", "enum": ["primary", "corroborating", "context"]},
        },
        "required": ["publisher", "title", "url", "published_at", "role"],
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "eligible": {"type": "boolean"},
            "rejection_reason": {"type": "string"},
            "topic_key": {"type": "string"},
            "title": {"type": "string"},
            "slug": {"type": "string"},
            "excerpt": {"type": "string"},
            "article_html": {"type": "string"},
            "focus_keyphrase": {"type": "string"},
            "keyphrase_synonyms": {"type": "array", "maxItems": 6, "items": {"type": "string"}},
            "seo_title": {"type": "string"},
            "meta_description": {"type": "string"},
            "tags": {"type": "array", "minItems": 4, "maxItems": 10, "items": {"type": "string"}},
            "suggested_product_queries": {"type": "array", "maxItems": 4, "items": {"type": "string"}},
            "image_prompt": {"type": "string"},
            "image_title": {"type": "string"},
            "image_alt": {"type": "string"},
            "image_caption": {"type": "string"},
            "sources": {"type": "array", "minItems": 2, "maxItems": 10, "items": source},
            "fact_check_notes": {"type": "array", "maxItems": 10, "items": {"type": "string"}},
        },
        "required": ["eligible", "rejection_reason", "topic_key", "title", "slug", "excerpt", "article_html",
                     "focus_keyphrase", "keyphrase_synonyms", "seo_title", "meta_description", "tags",
                     "suggested_product_queries", "image_prompt", "image_title", "image_alt", "image_caption",
                     "sources", "fact_check_notes"],
    }


def normalize_text(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "").lower()
    s = s.replace("ي", "ی").replace("ك", "ک")
    s = re.sub(r"[^\w\u0600-\u06FF]+", " ", s, flags=re.UNICODE)
    return " ".join(s.split())


def token_similarity(a: str, b: str) -> float:
    aa, bb = set(normalize_text(a).split()), set(normalize_text(b).split())
    if not aa or not bb:
        return 0.0
    return len(aa & bb) / max(1, len(aa | bb))


def sanitize_slug(slug: str, fallback: str) -> str:
    s = unicodedata.normalize("NFKC", (slug or "").strip()).lower()
    s = re.sub(r"[\s_]+", "-", s)
    s = re.sub(r"[^a-z0-9\-\u0600-\u06FF]", "", s)
    s = re.sub(r"-{2,}", "-", s).strip("-")
    if not s:
        digest = hashlib.sha1(fallback.encode("utf-8")).hexdigest()[:10]
        s = f"agri-news-{digest}"
    return s[:150]


def trim(s: str, n: int) -> str:
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[: n - 1].rstrip(" ،؛:-") + "…"


def validate_article(a: dict[str, Any]) -> None:
    if not a.get("eligible"):
        raise RuntimeError(f"Selected story failed final eligibility: {a.get('rejection_reason')}")
    required_text = ["title", "excerpt", "article_html", "focus_keyphrase", "seo_title", "meta_description", "image_prompt", "image_alt"]
    for key in required_text:
        if not str(a.get(key, "")).strip():
            raise RuntimeError(f"Article field is empty: {key}")
    html_text = str(a["article_html"])
    for heading in ("نتیجه‌گیری", "نظر کارشناسی کشاورز بیست"):
        if heading not in html_text:
            raise RuntimeError(f"Article is missing required section: {heading}")
    sources = [x for x in a.get("sources", []) if str(x.get("url", "")).startswith("http")]
    unique_hosts = {urllib.parse.urlparse(x["url"]).netloc.lower().removeprefix("www.") for x in sources}
    if len(sources) < 2 or len(unique_hosts) < 2:
        raise RuntimeError("Final article needs at least two independent web sources")


def discovery_instructions() -> str:
    return """You are the research desk for Keshavarz20, a Persian agriculture publication and store serving Iran.
Do a genuinely deep, current web search. Search Persian and, when relevant, international sources. Use publication timestamps, not vague recency snippets. Prefer primary/official sources and reputable newsrooms; corroborate important claims with independent sources. Never invent a source, quote, number, date, or trend signal. Exclude advertorials, rumor, recycled old stories, and low-quality aggregation.

Selection goal: identify the single most important/trending agriculture story published in the supplied last-24-hour Tehran window. Prioritize direct relevance to Iranian farmers, water/irrigation, crops, inputs/fertilizer, food/agri markets, agricultural technology, climate impacts, trade/logistics, plant/animal health, or major policy that materially affects agriculture. A global story may win only if its impact/relevance is substantial.

Trend_score is a research heuristic based on: number/quality of independent reports, material impact, recency, novelty, and relevance to Keshavarz20 readers. Do not equate social-media virality with truth. If a story touches politics or policy, remain strictly neutral and descriptive; do not endorse, oppose, rank politicians, or speculate about motives.
Return structured data only."""


def article_instructions() -> str:
    return """You are the senior Persian editor and fact-checker for Keshavarz20. Re-research the selected agriculture story on the live web before writing. You must verify publication timing and the core facts from at least two independent domains, and preferably three sources when available. Primary sources are preferred for official numbers and decisions. If the story cannot be verified or falls outside the supplied 24-hour window, set eligible=false and explain why; do not stretch the rules.

Write a fully original Persian news article for an Iranian agricultural audience. Human editorial style: clear, natural, varied sentence rhythm, concrete details, no robotic filler, no fake quotations, no copied passages, no keyword stuffing, and no claims about being AI-free. Paraphrase all source material; do not reproduce long source wording. Separate fact from interpretation.

article_html requirements:
- 900–1500 Persian words when the evidence supports it; shorter is better than padding.
- No H1. Use short paragraphs and useful H2 headings.
- Strong opening that answers what happened and why it matters.
- Explain background/context and practical relevance to farmers or the agricultural market.
- Include a section exactly titled «نتیجه‌گیری».
- Include a final section exactly titled «نظر کارشناسی کشاورز بیست». This is an explicitly labeled editorial analysis based only on established facts; it must not introduce invented facts. If agronomic advice is included, keep it general and risk-aware.
- End with a section «منابع خبر» containing linked source names using the verified URLs.
- Allowed markup only: <p>, <h2>, <h3>, <ul>, <ol>, <li>, <strong>, <em>, <a>. No scripts, styles, iframes, tables, or embedded media.

SEO requirements:
- title: compelling but factual, no clickbait or unsupported certainty.
- focus_keyphrase: one natural Persian keyphrase, not a comma list.
- seo_title: natural and concise (roughly <= 65 characters when practical).
- meta_description: useful, factual, roughly 130–165 Persian characters when practical.
- slug: short and readable; Persian or Latin is acceptable, no tracking terms.
- excerpt: 1–2 sentences, useful on the homepage news card.
- tags: 4–10 precise tags, not broad spam.
- suggested_product_queries: only products/categories genuinely relevant to the story; empty is better than irrelevant commerce.

Featured image requirements: create an image prompt for a high-quality editorial/documentary agriculture visual, 3:2 landscape, strong central composition that survives center-cropping, no written text, no logos, no watermark, no fake official seals, and do not fabricate a photorealistic depiction of a named real person. For policy/economic stories use a truthful conceptual agricultural scene rather than a fake event photo.
Return structured data only."""


def wp_server(base_url: str) -> xmlrpc.client.ServerProxy:
    return xmlrpc.client.ServerProxy(
        base_url.rstrip("/") + "/xmlrpc.php",
        allow_none=True,
        use_builtin_types=True,
    )


def wp_recent_news(server: xmlrpc.client.ServerProxy, user: str, password: str, limit: int = 60) -> list[dict[str, Any]]:
    fields = ["post_id", "post_title", "post_name", "post_status", "post_date", "custom_fields"]
    rows: list[dict[str, Any]] = []
    for status in ("publish", "draft", "pending", "future"):
        try:
            part = server.wp.getPosts(0, user, password, {
                "post_type": "news", "post_status": status, "number": limit,
                "orderby": "post_date", "order": "DESC",
            }, fields)
            rows.extend(part or [])
        except xmlrpc.client.Fault as e:
            log(f"Warning: wp.getPosts({status}) failed: {e}")
    dedup: dict[str, dict[str, Any]] = {}
    for r in rows:
        dedup[str(r.get("post_id"))] = r
    return list(dedup.values())[:limit]


def extract_custom(post: dict[str, Any], key: str) -> list[str]:
    vals: list[str] = []
    for item in post.get("custom_fields", []) or []:
        if item.get("key") == key:
            vals.append(str(item.get("value", "")))
    return vals


def duplicate_guard(article: dict[str, Any], recent: list[dict[str, Any]]) -> tuple[bool, str]:
    topic = normalize_text(article.get("topic_key", ""))
    new_title = article.get("title", "")
    new_sources = {x.get("url", "").split("#")[0].rstrip("/") for x in article.get("sources", [])}
    for p in recent:
        old_title = str(p.get("post_title", ""))
        if token_similarity(new_title, old_title) >= 0.62:
            return True, f"Title too similar to existing news {p.get('post_id')}: {old_title}"
        for old_topic in extract_custom(p, "k20_news_engine_topic_key"):
            if topic and token_similarity(topic, old_topic) >= 0.72:
                return True, f"Topic already covered in news {p.get('post_id')}"
        for raw in extract_custom(p, "k20_news_source_urls"):
            try:
                old_sources = set(json.loads(raw))
            except Exception:
                old_sources = set()
            if new_sources and old_sources and len(new_sources & old_sources) >= 2:
                return True, f"Source fingerprint overlaps existing news {p.get('post_id')}"
    return False, ""


def generate_image(api_key: str, model: str, article: dict[str, Any]) -> bytes:
    prompt = (
        article["image_prompt"].strip()
        + "\nEditorial agriculture news image for Keshavarz20. Landscape 3:2. "
          "Photorealistic/documentary visual language, natural light, high detail, realistic Iranian agricultural context when relevant. "
          "Keep the main subject safely inside the center 70% because the website creates 384x240 and 312x194 center-cropped thumbnails. "
          "No text, captions, logos, watermarks, UI, flags used as decoration, fake certificates, or legible brand marks."
    )
    payload = {
        "model": model,
        "prompt": prompt,
        "size": "1536x1024",
        "quality": "high",
        "output_format": "webp",
        "output_compression": 88,
        "background": "opaque",
        "n": 1,
    }
    resp = json_request(
        f"{OPENAI_BASE}/images/generations",
        method="POST",
        headers={"Authorization": f"Bearer {api_key}"},
        payload=payload,
        timeout=900,
        retries=3,
    )
    data = resp.get("data") or []
    if not data or not data[0].get("b64_json"):
        raise RuntimeError("Image API returned no base64 image")
    return base64.b64decode(data[0]["b64_json"])


def search_product_ids(base_url: str, queries: Iterable[str], max_ids: int = 4) -> list[int]:
    result: list[int] = []
    seen: set[int] = set()
    for query in queries:
        q = " ".join(str(query).split())
        if not q:
            continue
        urls = [
            base_url.rstrip("/") + "/wp-json/wp/v2/search?" + urllib.parse.urlencode({
                "search": q, "type": "post", "subtype": "product", "per_page": 3,
            }),
            base_url.rstrip("/") + "/wp-json/wc/store/v1/products?" + urllib.parse.urlencode({
                "search": q, "per_page": 3,
            }),
        ]
        for url in urls:
            try:
                rows = json_request(url, timeout=40, retries=1)
                if not isinstance(rows, list):
                    continue
                for row in rows:
                    pid = row.get("id") if isinstance(row, dict) else None
                    if pid is None:
                        continue
                    pid = int(pid)
                    if pid not in seen:
                        seen.add(pid)
                        result.append(pid)
                        if len(result) >= max_ids:
                            return result
                if rows:
                    break
            except Exception as e:
                log(f"Product search fallback failed for '{q}': {e}")
    return result


def upload_featured_image(server: xmlrpc.client.ServerProxy, user: str, password: str,
                          image_bytes: bytes, article: dict[str, Any]) -> tuple[int, str]:
    digest = hashlib.sha1(article["topic_key"].encode("utf-8")).hexdigest()[:10]
    filename = f"keshavarz20-news-{dt.datetime.now(TEHRAN):%Y%m%d}-{digest}.webp"
    media = server.wp.uploadFile(0, user, password, {
        "name": filename,
        "type": "image/webp",
        "bits": xmlrpc.client.Binary(image_bytes),
        "overwrite": False,
    })
    media_id = int(media.get("id") or media.get("attachment_id") or 0)
    if not media_id:
        raise RuntimeError(f"WordPress uploadFile returned no attachment id: {media}")
    try:
        server.wp.editPost(0, user, password, media_id, {
            "post_title": trim(article.get("image_title") or article["title"], 160),
            "post_excerpt": trim(article.get("image_caption") or "تصویر اختصاصی کشاورز بیست", 240),
            "post_content": "تصویر اختصاصی تولیدشده برای خبر کشاورز بیست.",
            "custom_fields": [{"key": "_wp_attachment_image_alt", "value": trim(article["image_alt"], 220)}],
        })
    except Exception as e:
        log(f"Warning: image metadata edit failed, upload itself succeeded: {e}")
    return media_id, str(media.get("url") or "")


def ensure_sources_section(article: dict[str, Any]) -> str:
    body = article["article_html"].strip()
    if "منابع خبر" in body:
        return body
    items = []
    for s in article.get("sources", []):
        url = html.escape(str(s.get("url", "")), quote=True)
        pub = html.escape(str(s.get("publisher", "")))
        title = html.escape(str(s.get("title", "")))
        if url.startswith("http"):
            items.append(f'<li><a href="{url}" rel="nofollow noopener" target="_blank">{pub}: {title}</a></li>')
    if items:
        body += "\n<h2>منابع خبر</h2>\n<ul>" + "".join(items) + "</ul>"
    return body


def create_news_draft(server: xmlrpc.client.ServerProxy, user: str, password: str,
                      article: dict[str, Any], media_id: int, product_ids: list[int],
                      window_start: dt.datetime, window_end: dt.datetime) -> int:
    tags = [trim(x, 60) for x in article.get("tags", []) if str(x).strip()]
    source_urls = [x["url"] for x in article.get("sources", []) if x.get("url")]
    custom_fields = [
        {"key": "_yoast_wpseo_title", "value": trim(article["seo_title"], 120)},
        {"key": "_yoast_wpseo_metadesc", "value": trim(article["meta_description"], 190)},
        {"key": "_yoast_wpseo_focuskw", "value": trim(article["focus_keyphrase"], 120)},
        {"key": "_yoast_wpseo_keywordsynonyms", "value": ", ".join(article.get("keyphrase_synonyms", []))[:500]},
        {"key": "_yoast_wpseo_primary_news_cat", "value": str(AGRI_CATEGORY_ID)},
        {"key": "irk_suggested_products", "value": ",".join(str(x) for x in product_ids)},
        {"key": "k20_news_engine_version", "value": ENGINE_VERSION},
        {"key": "k20_news_engine_topic_key", "value": trim(article.get("topic_key", ""), 220)},
        {"key": "k20_news_source_urls", "value": json.dumps(source_urls, ensure_ascii=False)},
        {"key": "k20_news_research_window", "value": f"{window_start.isoformat()}..{window_end.isoformat()}"},
        {"key": "k20_news_generated_at", "value": dt.datetime.now(TEHRAN).isoformat()},
    ]
    post = {
        "post_type": "news",
        "post_status": "draft",
        "post_title": trim(article["title"], 180),
        "post_name": sanitize_slug(article.get("slug", ""), article["title"]),
        "post_excerpt": trim(article["excerpt"], 420),
        "post_content": ensure_sources_section(article),
        "comment_status": "open",
        "post_thumbnail": media_id,
        "terms_names": {
            "news_cat": [AGRI_CATEGORY_NAME],
            "news_tag": tags,
        },
        "custom_fields": custom_fields,
    }
    post_id = int(server.wp.newPost(0, user, password, post))
    if not post_id:
        raise RuntimeError("wp.newPost returned an empty id")
    return post_id


def verify_draft(server: xmlrpc.client.ServerProxy, user: str, password: str, post_id: int,
                 expected_media_id: int) -> dict[str, Any]:
    fields = ["post_id", "post_status", "post_title", "post_name", "post_excerpt", "post_thumbnail", "terms", "custom_fields", "link"]
    p = server.wp.getPost(0, user, password, post_id, fields)
    errors = []
    if p.get("post_status") != "draft":
        errors.append(f"status={p.get('post_status')}")
    thumb = p.get("post_thumbnail") or {}
    thumb_id = int(thumb.get("attachment_id") or thumb.get("id") or 0) if isinstance(thumb, dict) else int(thumb or 0)
    if expected_media_id and thumb_id and thumb_id != expected_media_id:
        errors.append(f"featured_media={thumb_id} expected={expected_media_id}")
    terms = p.get("terms", []) or []
    if not any(t.get("taxonomy") == "news_cat" and (t.get("term_id") == str(AGRI_CATEGORY_ID) or t.get("name") == AGRI_CATEGORY_NAME) for t in terms):
        errors.append("agriculture category missing")
    meta = {x.get("key"): x.get("value") for x in p.get("custom_fields", []) or []}
    for key in ("_yoast_wpseo_title", "_yoast_wpseo_metadesc", "_yoast_wpseo_focuskw", "_yoast_wpseo_primary_news_cat"):
        if not str(meta.get(key, "")).strip():
            errors.append(f"meta missing: {key}")
    if errors:
        raise RuntimeError("Draft verification failed: " + "; ".join(errors))
    return {
        "post_id": post_id,
        "status": p.get("post_status"),
        "title": p.get("post_title"),
        "slug": p.get("post_name"),
        "featured_media": thumb_id or expected_media_id,
        "link": p.get("link", ""),
        "term_count": len(terms),
        "verified_meta": ["_yoast_wpseo_title", "_yoast_wpseo_metadesc", "_yoast_wpseo_focuskw", "_yoast_wpseo_primary_news_cat"],
    }


def safe_report(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", default="news-engine-run/report.json")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    report_path = Path(args.report)
    report: dict[str, Any] = {"engine_version": ENGINE_VERSION, "started_at": dt.datetime.now(TEHRAN).isoformat(), "ok": False}
    try:
        api_key = env_required("OPENAI_API_KEY")
        base_url = (os.environ.get("WP_BASE_URL") or "https://keshavarz20.com").strip().rstrip("/")
        user = env_required("WP_USERNAME")
        password = env_required("WP_APP_PASSWORD")
        model = (os.environ.get("K20_NEWS_MODEL") or "gpt-5.6-sol").strip()
        image_model = (os.environ.get("K20_NEWS_IMAGE_MODEL") or "gpt-image-2.5-sunburst").strip()
        dry_run = args.dry_run or (os.environ.get("K20_NEWS_DRY_RUN", "").lower() in {"1", "true", "yes"})

        now = dt.datetime.now(TEHRAN)
        window_end = now
        window_start = now - dt.timedelta(hours=24)
        report.update({
            "dry_run": dry_run,
            "window_start": window_start.isoformat(),
            "window_end": window_end.isoformat(),
            "text_model": model,
            "image_model": image_model,
        })

        server = wp_server(base_url)
        log("Checking WordPress XML-RPC access and recent news history")
        recent = wp_recent_news(server, user, password, 80)
        recent_titles = [str(x.get("post_title", "")) for x in recent if x.get("post_title")][:50]
        report["recent_news_count"] = len(recent)

        log(f"Discovery pass: deep search for {window_start.isoformat()} -> {window_end.isoformat()}")
        discovery_prompt = f"""Research window in Tehran time:
START: {window_start.isoformat()}
END:   {window_end.isoformat()}

Recent Keshavarz20 news titles to avoid duplicating:
{json.dumps(recent_titles, ensure_ascii=False, indent=2)}

Find up to five strong candidate agriculture stories published in this window, then select exactly one. Search broadly enough to compare candidates, not just the first result."""
        discovery, discovery_sources, _ = openai_response(
            api_key, model=model, schema_name="k20_agri_news_discovery", schema=discovery_schema(),
            instructions=discovery_instructions(), user_prompt=discovery_prompt,
            max_output_tokens=10000, max_tool_calls=30,
        )
        report["discovery"] = discovery
        report["discovery_web_sources_seen"] = discovery_sources[:30]
        candidates = discovery.get("candidates") or []
        selected_rank = int(discovery.get("selected_rank") or 1)
        chosen = next((c for c in candidates if int(c.get("rank", -1)) == selected_rank), None)
        if chosen is None:
            chosen = candidates[0]
        if not chosen.get("published_within_window") or int(chosen.get("source_count") or 0) < 2:
            raise RuntimeError(f"Discovery produced no sufficiently verified in-window story: {chosen}")

        log(f"Selected discovery candidate: {chosen.get('headline')}")
        article_prompt = f"""Research window: {window_start.isoformat()} through {window_end.isoformat()} (Asia/Tehran).
Selected candidate from discovery:
{json.dumps(chosen, ensure_ascii=False, indent=2)}

Selection rationale:
{discovery.get('selection_reason', '')}

Recent Keshavarz20 titles (do not duplicate them):
{json.dumps(recent_titles, ensure_ascii=False, indent=2)}

Re-search this story independently now. Verify every material number/date/name. Then create the complete Persian draft package required by the schema."""
        log("Editorial pass: re-research, fact-check, write, SEO, image brief")
        article, final_web_sources, _ = openai_response(
            api_key, model=model, schema_name="k20_agri_news_article", schema=article_schema(),
            instructions=article_instructions(), user_prompt=article_prompt,
            max_output_tokens=22000, max_tool_calls=30,
        )
        validate_article(article)
        report["article"] = article
        report["final_web_sources_seen"] = final_web_sources[:40]

        dup, reason = duplicate_guard(article, recent)
        if dup:
            raise RuntimeError("Duplicate guard stopped draft creation: " + reason)

        product_ids = search_product_ids(base_url, article.get("suggested_product_queries", []), max_ids=4)
        report["suggested_product_ids"] = product_ids

        if dry_run:
            report.update({"ok": True, "result": "dry_run_complete_no_wordpress_write"})
            log("Dry-run complete; no media or post was written")
            return 0

        log("Generating original WebP featured image")
        image_bytes = generate_image(api_key, image_model, article)
        report["image_bytes"] = len(image_bytes)

        log("Uploading featured image to WordPress media library")
        media_id, media_url = upload_featured_image(server, user, password, image_bytes, article)
        report.update({"media_id": media_id, "media_url": media_url})

        log("Creating news post as DRAFT only")
        post_id = create_news_draft(server, user, password, article, media_id, product_ids, window_start, window_end)
        report["post_id"] = post_id

        log("Read-back verification: draft, category, featured image, Yoast fields")
        verification = verify_draft(server, user, password, post_id, media_id)
        report.update({"ok": True, "result": "draft_created_and_verified", "verification": verification})
        log(f"PASS: draft #{post_id} created and verified; nothing was published")
        return 0

    except Exception as e:
        report.update({"ok": False, "error": f"{type(e).__name__}: {e}"})
        log(report["error"])
        return 1
    finally:
        report["finished_at"] = dt.datetime.now(TEHRAN).isoformat()
        safe_report(report_path, report)


if __name__ == "__main__":
    sys.exit(main())
