# Keshavarz20 Daily Agriculture News Draft Engine

This engine researches the previous 24 hours of agriculture news and creates exactly one **WordPress draft** in the custom `news` post type for human review. It never publishes a news item automatically.

## Schedule

GitHub Actions runs at `30 4 * * *` UTC, which is **08:00 Asia/Tehran**. GitHub-hosted scheduled workflows can start a few minutes late under platform load; the research window itself is calculated at runtime as the exact preceding 24 hours in `Asia/Tehran`.

## Pipeline

1. Read recent Keshavarz20 news titles through WordPress XML-RPC to avoid duplicate coverage.
2. Discovery pass with OpenAI Responses + high-context web search + maximum reasoning: compare up to five stories published inside the previous 24 hours.
3. Select the highest-impact, well-corroborated agriculture story, prioritizing relevance to Iranian farmers and agricultural markets.
4. Editorial pass: search again, fact-check, and write a fully original Persian article with a conclusion and a clearly labelled `نظر کارشناسی کشاورز بیست` section.
5. Fill the editorial/SEO package: title, slug, excerpt, `news_cat=کشاورزی`, `news_tag`, Yoast focus keyphrase, keyphrase synonyms, SEO title, meta description, primary category, and suggested-product IDs when a genuinely relevant store product is found.
6. Generate a dedicated 3:2 WebP editorial featured image, upload it to WordPress, and set it as the featured image.
7. Create the `news` item with `post_status=draft` only.
8. Read the draft back and fail the run unless draft status, featured image, agriculture category, and the core Yoast fields are present.
9. Upload a JSON audit artifact for each run.

## Required GitHub Actions secrets

- `OPENAI_API_KEY`
- `WP_BASE_URL` (falls back to `https://keshavarz20.com`, but keeping the secret is recommended)
- `WP_USERNAME`
- `WP_APP_PASSWORD`

The repository already uses the three WordPress secret names in existing Keshavarz20 workflows. Secret values are never written to artifacts or logs.

## Models

Defaults are intentionally quality-first:

- Research/writing: `gpt-5.6-sol`, reasoning effort `max`, web-search context `high`
- Featured image: `gpt-image-2.5-sunburst`, `1536x1024`, quality `high`, WebP

They can be changed with `K20_NEWS_MODEL` and `K20_NEWS_IMAGE_MODEL` environment variables in the workflow.

## WordPress field map

- Post type: `news`
- Status: `draft`
- Agriculture category: `news_cat` term ID `839`
- Tags: `news_tag`
- Featured image: WordPress attachment / post thumbnail
- Suggested products: `irk_suggested_products` (comma-separated product IDs)
- Yoast: `_yoast_wpseo_title`, `_yoast_wpseo_metadesc`, `_yoast_wpseo_focuskw`, `_yoast_wpseo_keywordsynonyms`, `_yoast_wpseo_primary_news_cat`

The IDs/meta names above were read from the live site before this engine was added.

## Safety / quality gates

- No automatic publishing.
- Story must be inside the last-24-hour Tehran window.
- At least two independent domains are required at final fact-check.
- Duplicate title/topic/source fingerprints stop the write.
- No image is generated until all editorial checks pass.
- Policy/political agriculture stories are written neutrally and descriptively; the engine does not endorse political actors.
- The featured image avoids fake event photography of named real people and is framed as an editorial agriculture visual.
- If no sufficiently verified story exists, the run fails safely and writes no WordPress draft.
