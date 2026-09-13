'use strict';

const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright-core');

const configPath = process.argv[2] || 'audit-requests/k20-polyethylene-saddle-category-audit.json';
const outputDir = process.argv[3] || 'audit-output/k20-polyethylene-saddle';
const cfg = JSON.parse(fs.readFileSync(configPath, 'utf8'));

if (cfg.write_allowed !== false) throw new Error('Safety stop: write_allowed must be false.');
fs.mkdirSync(outputDir, { recursive: true });

const base = String(cfg.site_url || '').replace(/\/$/, '');
const ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/140 Safari/537.36 K20ReadOnlyAudit/1.0';

function norm(s) {
  return String(s ?? '')
    .normalize('NFKC')
    .replace(/[يى]/g, 'ی')
    .replace(/ك/g, 'ک')
    .replace(/[\u200c\u200d\u200e\u200f\ufeff]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .toLowerCase();
}

async function getJson(url, retries = 2) {
  let last;
  for (let i = 0; i <= retries; i++) {
    try {
      const r = await fetch(url, { headers: { 'user-agent': ua, accept: 'application/json' }, redirect: 'follow' });
      if (!r.ok) throw new Error(`HTTP ${r.status} ${r.statusText} for ${url}`);
      return await r.json();
    } catch (e) {
      last = e;
      if (i < retries) await new Promise(r => setTimeout(r, 1200 * (i + 1)));
    }
  }
  throw last;
}

async function fetchCollection(endpoint, extra = {}) {
  const out = [];
  for (let page = 1; page <= 100; page++) {
    const u = new URL(base + endpoint);
    u.searchParams.set('per_page', '100');
    u.searchParams.set('page', String(page));
    for (const [k, v] of Object.entries(extra)) u.searchParams.set(k, String(v));
    let arr;
    try {
      arr = await getJson(u.toString());
    } catch (e) {
      if (page > 1 && /HTTP 400/.test(String(e.message))) break;
      throw e;
    }
    if (!Array.isArray(arr)) throw new Error(`Expected array from ${u}`);
    out.push(...arr);
    if (arr.length < 100) break;
  }
  return out;
}

function descendants(all, rootId) {
  const ids = new Set([Number(rootId)]);
  let changed = true;
  while (changed) {
    changed = false;
    for (const c of all) {
      const p = Number(c.parent || 0);
      if (p && ids.has(p) && !ids.has(Number(c.id))) {
        ids.add(Number(c.id));
        changed = true;
      }
    }
  }
  return [...ids];
}

async function discoverScope() {
  const cats = await fetchCollection('/wp-json/wc/store/v1/products/categories');
  const targetNorm = norm(cfg.category_name);
  const exact = cats.filter(c => norm(c.name) === targetNorm);
  if (exact.length !== 1) {
    throw new Error(`Category resolution failed: expected exactly one normalized match for "${cfg.category_name}", got ${exact.length}. Matches=${JSON.stringify(exact.map(x => ({id:x.id,name:x.name,slug:x.slug,parent:x.parent})))}`);
  }
  const root = exact[0];
  const ids = cfg.include_descendants ? descendants(cats, root.id) : [Number(root.id)];
  const relevantCats = cats.filter(c => ids.includes(Number(c.id))).map(c => ({ id: c.id, name: c.name, slug: c.slug, parent: c.parent || 0, count: c.count }));

  const map = new Map();
  for (const id of ids) {
    const list = await fetchCollection('/wp-json/wc/store/v1/products', { category: id });
    for (const p of list) {
      if (!p || !p.id) continue;
      map.set(Number(p.id), {
        id: Number(p.id),
        name: p.name || '',
        permalink: p.permalink || '',
        source_category_ids: [...new Set([...(map.get(Number(p.id))?.source_category_ids || []), id])]
      });
    }
  }
  const products = [...map.values()].sort((a,b) => a.id - b.id);
  if (!products.length) throw new Error('Scope discovery returned zero public products. Failing closed.');
  for (const p of products) {
    if (!/^https:\/\/keshavarz20\.com\//i.test(p.permalink)) {
      throw new Error(`Unsafe/unexpected product permalink for ${p.id}: ${p.permalink}`);
    }
  }
  return { root: { id: root.id, name: root.name, slug: root.slug, parent: root.parent || 0, count: root.count }, categories: relevantCats, products };
}

async function progressiveScroll(page) {
  await page.evaluate(async () => {
    await new Promise(resolve => {
      let y = 0;
      const step = Math.max(500, Math.floor(window.innerHeight * 0.8));
      const timer = setInterval(() => {
        window.scrollBy(0, step);
        y += step;
        if (y >= document.documentElement.scrollHeight + window.innerHeight) {
          clearInterval(timer);
          window.scrollTo(0, 0);
          setTimeout(resolve, 300);
        }
      }, 80);
      setTimeout(() => { clearInterval(timer); window.scrollTo(0,0); resolve(); }, 12000);
    });
  });
}

async function auditViewport(browser, product, label, viewport) {
  const context = await browser.newContext({ viewport, userAgent: ua, ignoreHTTPSErrors: false });
  const page = await context.newPage();
  const result = { viewport: label, width: viewport.width, height: viewport.height, product_id: product.id, product_name: product.name, requested_url: product.permalink, errors: [] };
  let response;
  try {
    response = await page.goto(product.permalink, { waitUntil: 'domcontentloaded', timeout: 60000 });
    result.http_status = response ? response.status() : null;
    result.final_url = page.url();
    await page.waitForTimeout(1800);

    const descTab = page.locator('a[href="#tab-description"], li.description_tab a').first();
    if (await descTab.count()) {
      try { await descTab.click({ timeout: 3000 }); await page.waitForTimeout(300); } catch (_) {}
    }
    await progressiveScroll(page);
    await page.waitForTimeout(900);

    const metrics = await page.evaluate(({ expectedName }) => {
      const visible = el => {
        if (!el) return false;
        const s = getComputedStyle(el);
        if (s.display === 'none' || s.visibility === 'hidden' || Number(s.opacity) === 0) return false;
        const r = el.getBoundingClientRect();
        return r.width > 0 && r.height > 0;
      };
      const clean = s => String(s || '').replace(/\s+/g, ' ').trim();
      const normalize = s => clean(s).normalize('NFKC').replace(/[يى]/g,'ی').replace(/ك/g,'ک').replace(/[\u200c\u200d\u200e\u200f\ufeff]/g,' ').replace(/\s+/g,' ').trim().toLowerCase();
      const firstVisible = sels => {
        for (const sel of sels) {
          const els = [...document.querySelectorAll(sel)].filter(visible);
          if (els.length) return els[0];
        }
        return null;
      };
      const allVisible = sel => [...document.querySelectorAll(sel)].filter(visible);

      const h1s = allVisible('h1');
      const h1Texts = h1s.map(x => clean(x.innerText));
      const shortEl = firstVisible(['.woocommerce-product-details__short-description']);
      const descEl = firstVisible(['#tab-description', '.woocommerce-Tabs-panel--description', '.woocommerce-product-details__description']);
      const shortText = clean(shortEl?.innerText || '');
      const descText = clean(descEl?.innerText || '');

      const faqSelectors = [
        '#tab-description details > summary',
        '.woocommerce-Tabs-panel--description details > summary',
        '#tab-description .faq-question', '#tab-description .rank-math-question', '#tab-description .schema-faq-question',
        '.woocommerce-Tabs-panel--description .faq-question', '.woocommerce-Tabs-panel--description .rank-math-question', '.woocommerce-Tabs-panel--description .schema-faq-question',
        '#tab-description .elementor-accordion-title', '#tab-description .elementor-toggle-title'
      ];
      const faqNodes = new Set();
      for (const sel of faqSelectors) for (const el of document.querySelectorAll(sel)) if (visible(el)) faqNodes.add(el);

      let faqJsonLdCount = 0;
      let productJsonLdCount = 0;
      let offerJsonLdCount = 0;
      const jsonLdTypes = [];
      const visit = node => {
        if (!node) return;
        if (Array.isArray(node)) { node.forEach(visit); return; }
        if (typeof node !== 'object') return;
        const t = node['@type'];
        const types = Array.isArray(t) ? t : (t ? [t] : []);
        for (const type of types) {
          jsonLdTypes.push(String(type));
          if (String(type) === 'Product') productJsonLdCount++;
          if (String(type) === 'Offer' || String(type) === 'AggregateOffer') offerJsonLdCount++;
          if (String(type) === 'FAQPage' && Array.isArray(node.mainEntity)) faqJsonLdCount = Math.max(faqJsonLdCount, node.mainEntity.length);
        }
        for (const v of Object.values(node)) if (v && typeof v === 'object') visit(v);
      };
      for (const s of document.querySelectorAll('script[type="application/ld+json"]')) {
        try { visit(JSON.parse(s.textContent)); } catch (_) {}
      }

      const tables = descEl ? [...descEl.querySelectorAll('table')].filter(visible) : [];
      const h2s = descEl ? [...descEl.querySelectorAll('h2')].filter(visible) : [];
      const markerHaystack = `${h1Texts.join(' ')} ${shortText} ${descText}`;
      const markerPatterns = [
        {name:'TODO', re:/\bTODO\b/i}, {name:'TBD', re:/\bTBD\b/i}, {name:'PLACEHOLDER', re:/\bPLACEHOLDER\b/i},
        {name:'Lorem ipsum', re:/lorem\s+ipsum/i}, {name:'internal k20 marker', re:/\bk20\b/i}
      ];
      const forbidden = markerPatterns.filter(x => x.re.test(markerHaystack)).map(x => x.name);

      const mainImg = firstVisible(['.woocommerce-product-gallery img.wp-post-image', '.woocommerce-product-gallery__image img', 'img.wp-post-image']);
      const imageInfo = el => el ? ({ src: el.currentSrc || el.src || '', complete: !!el.complete, naturalWidth: el.naturalWidth || 0, naturalHeight: el.naturalHeight || 0, broken: !el.complete || (el.naturalWidth || 0) <= 0 }) : null;
      const galleryImgs = [...document.querySelectorAll('.woocommerce-product-gallery img')];
      const brokenGallery = galleryImgs.map(imageInfo).filter(x => x && x.broken);

      const de = document.documentElement;
      const overflow = de.scrollWidth > de.clientWidth + 2;
      const culprits = overflow ? [...document.querySelectorAll('body *')].filter(el => {
        if (!visible(el)) return false;
        const r = el.getBoundingClientRect();
        return r.right > de.clientWidth + 2 || r.left < -2;
      }).slice(0,25).map(el => {
        const r = el.getBoundingClientRect();
        return { tag: el.tagName.toLowerCase(), id: el.id || '', class: typeof el.className === 'string' ? el.className.slice(0,180) : '', left: Math.round(r.left), right: Math.round(r.right), width: Math.round(r.width), text: clean(el.innerText || '').slice(0,120) };
      }) : [];

      const body404 = document.body.classList.contains('error404') || /(^|\s)error404(\s|$)/.test(document.body.className || '');
      const finalPath = location.pathname.toLowerCase();
      return {
        title: document.title,
        body404,
        loginLike: /wp-login|\/login\/?$/.test(finalPath),
        visible_h1_count: h1s.length,
        visible_h1_texts: h1Texts,
        h1_matches_product_name: h1s.length === 1 && normalize(h1Texts[0]) === normalize(expectedName),
        short_description_visible_chars: shortText.length,
        short_description_excerpt: shortText.slice(0,240),
        full_description_visible_chars: descText.length,
        full_description_excerpt: descText.slice(0,240),
        faq_visible_count: faqNodes.size,
        faq_jsonld_count: faqJsonLdCount,
        faq_effective_count: Math.max(faqNodes.size, faqJsonLdCount),
        description_table_count: tables.length,
        description_h2_count: h2s.length,
        description_h2_texts: h2s.map(x => clean(x.innerText)),
        forbidden_markers: forbidden,
        main_image: imageInfo(mainImg),
        gallery_image_count: galleryImgs.length,
        broken_gallery_images: brokenGallery,
        horizontal_overflow: overflow,
        viewport_client_width: de.clientWidth,
        document_scroll_width: de.scrollWidth,
        overflow_culprits: culprits,
        jsonld_product_count: productJsonLdCount,
        jsonld_offer_count: offerJsonLdCount,
        jsonld_types: [...new Set(jsonLdTypes)].sort()
      };
    }, { expectedName: product.name });

    Object.assign(result, metrics);
    const screenshot = path.join(outputDir, `${product.id}-${label}.png`);
    await page.screenshot({ path: screenshot, fullPage: true });
    result.screenshot = screenshot.replace(/\\/g, '/');
    result.screenshot_exists = fs.existsSync(screenshot) && fs.statSync(screenshot).size > 0;

    const min = cfg.minimums || {};
    const hostOk = (() => { try { return new URL(result.final_url).hostname.toLowerCase() === 'keshavarz20.com'; } catch { return false; } })();
    const checks = {
      http_200: result.http_status === 200,
      public_product_url: hostOk && !result.body404 && !result.loginLike,
      exactly_one_visible_h1: result.visible_h1_count === 1,
      h1_matches_product_name: !!result.h1_matches_product_name,
      short_description_visible: result.short_description_visible_chars > 0,
      full_description_min_chars: result.full_description_visible_chars >= Number(min.full_description_visible_characters || 3000),
      faq_min_count: result.faq_effective_count >= Number(min.faq_questions || 15),
      table_min_count: result.description_table_count >= Number(min.description_tables || 1),
      h2_min_count: result.description_h2_count >= Number(min.description_h2 || 4),
      no_forbidden_markers: result.forbidden_markers.length === 0,
      main_image_ok: !!result.main_image && !result.main_image.broken,
      no_broken_gallery_images: result.broken_gallery_images.length === 0,
      no_horizontal_overflow: result.horizontal_overflow === false,
      screenshot_saved: result.screenshot_exists === true
    };
    result.checks = checks;
    result.failed_checks = Object.entries(checks).filter(([,v]) => !v).map(([k]) => k);
    result.pass = result.failed_checks.length === 0;
  } catch (e) {
    result.errors.push(String(e && e.stack ? e.stack : e));
    result.pass = false;
    result.failed_checks = ['audit_execution'];
  } finally {
    await context.close();
  }
  return result;
}

(async () => {
  const startedAt = new Date().toISOString();
  let scope;
  try {
    scope = await discoverScope();
  } catch (e) {
    const failed = { started_at: startedAt, finished_at: new Date().toISOString(), category_name_requested: cfg.category_name, complete_verified: false, status: 'DISCOVERY_FAILED', error: String(e && e.stack ? e.stack : e) };
    fs.writeFileSync(path.join(outputDir, 'summary.json'), JSON.stringify(failed, null, 2));
    console.error(failed.error);
    process.exit(2);
  }

  const manifest = {
    generated_at: new Date().toISOString(),
    site_url: base,
    category_name_requested: cfg.category_name,
    include_descendants: !!cfg.include_descendants,
    write_allowed: false,
    resolved_category: scope.root,
    included_categories: scope.categories,
    product_count: scope.products.length,
    products: scope.products
  };
  fs.writeFileSync(path.join(outputDir, 'manifest.json'), JSON.stringify(manifest, null, 2));
  console.log(`Resolved category ${scope.root.id} ${scope.root.name}; products=${scope.products.length}`);

  let browser;
  try {
    browser = await chromium.launch({ channel: 'msedge', headless: true });
  } catch (e) {
    const failed = { started_at: startedAt, finished_at: new Date().toISOString(), manifest_product_count: scope.products.length, complete_verified: false, status: 'BROWSER_LAUNCH_FAILED', error: String(e && e.stack ? e.stack : e) };
    fs.writeFileSync(path.join(outputDir, 'summary.json'), JSON.stringify(failed, null, 2));
    console.error(failed.error);
    process.exit(3);
  }

  const results = [];
  try {
    const viewports = cfg.viewports || { desktop:{width:1440,height:1200}, mobile:{width:390,height:844} };
    for (let i = 0; i < scope.products.length; i++) {
      const p = scope.products[i];
      console.log(`[${i+1}/${scope.products.length}] ${p.id} ${p.name}`);
      const productResult = { product_id: p.id, product_name: p.name, permalink: p.permalink, source_category_ids: p.source_category_ids, viewports: {} };
      for (const label of ['desktop','mobile']) {
        productResult.viewports[label] = await auditViewport(browser, p, label, viewports[label]);
      }
      productResult.pass = productResult.viewports.desktop.pass === true && productResult.viewports.mobile.pass === true;
      results.push(productResult);
      fs.writeFileSync(path.join(outputDir, `${p.id}.json`), JSON.stringify(productResult, null, 2));
    }
  } finally {
    await browser.close();
  }

  const passed = results.filter(r => r.pass).length;
  const failedProducts = results.filter(r => !r.pass).map(r => ({ product_id: r.product_id, product_name: r.product_name, desktop_failed: r.viewports.desktop.failed_checks || [], mobile_failed: r.viewports.mobile.failed_checks || [], desktop_errors: r.viewports.desktop.errors || [], mobile_errors: r.viewports.mobile.errors || [] }));
  const complete = passed === scope.products.length && scope.products.length > 0;
  const summary = {
    started_at: startedAt,
    finished_at: new Date().toISOString(),
    category: scope.root,
    included_category_count: scope.categories.length,
    product_count: scope.products.length,
    passed_products: passed,
    failed_products_count: scope.products.length - passed,
    complete_verified: complete,
    verification: complete ? `VERIFIED ${passed}/${scope.products.length}` : `NOT VERIFIED ${passed}/${scope.products.length}`,
    failed_products: failedProducts
  };
  fs.writeFileSync(path.join(outputDir, 'summary.json'), JSON.stringify(summary, null, 2));
  console.log(JSON.stringify(summary, null, 2));
  process.exit(complete ? 0 : 10);
})().catch(e => {
  console.error(e && e.stack ? e.stack : e);
  process.exit(99);
});
