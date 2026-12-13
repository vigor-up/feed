"""English core pages for richtrong.com (2026-12-04; director: default language is Traditional Chinese, English pages exist for English-language search; x-default = zh-Hant).

Scope (minimal change): home, technology, lipase, products index and the six product pages under /en/.
Layout reuses the Chinese site's CSS classes and images; copy comes from en_content.json
(data strings drafted by the local model and reviewed; page copy written in this file).
Trade-secret code names apply in English too (public_copy_lint / script_gate BAN).
"""
from __future__ import annotations

import json
from html import escape
from pathlib import Path

LAUNCH = "2026-12-04"
ROOT = Path(__file__).resolve().parent
TECH_TITLES = {"sci-v02": "Why is every batch from the same reactor identical?", "sci-v03-r2": "Silicon only works in the right form"}


def build(bs) -> list[str]:
    data, SITE, VIDEO, MEDIA = bs.data, bs.SITE, bs.VIDEO, bs.MEDIA
    C = json.loads((ROOT / "en_content.json").read_text(encoding="utf-8"))
    P = {p["slug"]: p for p in C["products"]}
    ST, FF = C["stories"], C["field_focus"]
    SCI = {k: (t, tags) for k, t, tags in C["sci"]}
    out_routes: list[str] = []

    def en_title(slug: str) -> str:
        return SCI.get(slug, (TECH_TITLES.get(slug, slug),))[0]

    def hero_video(object_name: str, label: str, watch: str, brand: bool = False) -> str:
        preview = f"{MEDIA}/{bs.BRAND_OBJ.removesuffix('-h')}-hero-h.mp4" if brand else f"{MEDIA}/{object_name}-hero-h.mp4"
        return (f'<div class="film-stage"{bs.play_attrs(object_name, watch, label, brand)}><button class="film-play" type="button" aria-label="Play video: {escape(label, quote=True)}">▶</button>'
                f'<video class="motion-preview hero-film" muted loop playsinline preload="none" '
                f'style="{bs.poster_style(object_name, brand)}" data-preview="{preview}" aria-label="{escape(label, quote=True)}"></video>'
                f'<div class="film-bar"><span>Huolide® · Video library</span><a href="{watch}">Watch full video <span aria-hidden="true">↗</span></a></div></div>')

    def video_card(video_slug: str, title: str) -> str:
        if video_slug.startswith("sci-"):
            watch = bs.sci_watch(bs.SCI_MEDIA.get(video_slug, video_slug)) if video_slug in bs.SCI_WATCH else f"{VIDEO}/tech/"
        else:
            watch = f"{VIDEO}/v/{video_slug}/"
        obj = video_slug if video_slug.startswith("sci-") else next((v[1] for p in data.PRODUCTS for v in p[5] if v[0] == video_slug), video_slug)
        poster = bs.card_poster(video_slug, obj)
        if not (ROOT / poster.lstrip("/")).is_file():
            raise FileNotFoundError(f"Missing card art: {poster}")

        return (f'<article class="video-card"><a class="video-thumb" href="{watch}"{bs.play_attrs(obj, watch, title)} aria-label="Watch video: {escape(title, quote=True)}">'
                f'<img src="{poster}" alt="{escape(title, quote=True)}" loading="lazy" decoding="async"><span class="play">▶</span></a>'
                f'<div class="video-meta"><h3>{escape(title)}</h3><a href="{watch}">Key points ↗</a></div></article>')

    def product_card(slug: str) -> str:
        p, s, st = P[slug], ST[slug], bs.PRODUCT_STORIES[slug]
        first = next(x for x in data.PRODUCTS if x[0] == slug)[5][0][1]
        vals = s.get("secondary_values") or [n for n, _ in st["secondary"]]
        bullets = "".join(f'<li>{escape(lab)}: {escape(val)}</li>' for val, lab in zip(vals, s["secondary"]))
        return (f'<a class="product-card" href="/en/products/{slug}.html"><div class="product-film"><video class="motion-preview" muted loop playsinline preload="none" '
                f'style="{bs.poster_style(first)}" data-preview="{MEDIA}/{first}-hero-h.mp4" aria-hidden="true"></video><span class="product-index">{escape(p["audience"])}</span></div>'
                f'<div class="product-card-copy"><div><h3>{escape(p["name"])}</h3><p>{escape(s["hook"])}</p><ul class="product-bullets">{bullets}</ul></div>'
                f'<div class="product-stat"><strong>{escape(st["value"])}</strong><span>{escape(s["unit"])} · {escape(s["metric"])}</span></div></div></a>')

    def page(path: str, title: str, description: str, body: str, image: str | None = None) -> None:
        rel = path.removesuffix("index.html")
        cn_rel = bs.mm.CN_ROUTE_MAP.get(rel, "")
        en, hant, hans = f"{SITE}/en/{rel}", f"{SITE}/{rel}", f"{VIDEO}/{cn_rel}"
        og_image = bs.og_variant(image or SITE + "/assets/species/sow.webp")
        crumbs = [{"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/en/"}]
        if rel:
            crumbs.append({"@type": "ListItem", "position": 2, "name": title.split("|")[0].strip(), "item": en})
        schema = json.dumps({"@context": "https://schema.org", "@graph": [
            {"@type": "WebPage", "name": title, "url": en, "description": description, "inLanguage": "en",
             "isPartOf": {"@type": "WebSite", "name": "Huolide®", "url": SITE + "/en/"}},
            {"@type": "Organization", "name": "Huolide®", "alternateName": "活力得®", "url": SITE + "/",
             "logo": {"@type": "ImageObject", "url": SITE + "/assets/huolide-36751031.png"}, "sameAs": [VIDEO + "/"]},
            {"@type": "BreadcrumbList", "itemListElement": crumbs}]}, ensure_ascii=False)
        nav = '<a href="/en/">Home</a><a href="/en/technology.html">Technology</a><a href="/en/lipase.html">Recombinant lipase</a><a href="/en/products/">Product lines</a>'
        html = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<meta name="referrer" content="same-origin"><title>{escape(title)}</title><meta name="description" content="{escape(description, quote=True)}">'
                f'<meta name="robots" content="index,follow,max-image-preview:large"><link rel="canonical" href="{en}">'
                f'<link rel="alternate" hreflang="en" href="{en}"><link rel="alternate" hreflang="zh-Hant-TW" href="{hant}">'
                f'<link rel="alternate" hreflang="zh-Hans-CN" href="{hans}"><link rel="alternate" hreflang="x-default" href="{hant}">'
                f'<meta property="og:type" content="website"><meta property="og:locale" content="en_US"><meta property="og:locale:alternate" content="zh_TW">'
                f'<meta property="og:locale:alternate" content="zh_CN"><meta property="og:site_name" content="Huolide®">'
                f'<meta property="og:title" content="{escape(title, quote=True)}"><meta property="og:description" content="{escape(description, quote=True)}">'
                f'<meta property="og:url" content="{en}"><meta property="og:image" content="{og_image}"><meta property="og:image:width" content="1200">'
                f'<meta property="og:image:height" content="630"><meta property="og:image:alt" content="Huolide® animal nutrition materials">'
                f'<meta name="twitter:card" content="summary_large_image"><link rel="icon" type="image/png" href="/assets/huolide-36751031.png">'
                f'<link rel="apple-touch-icon" href="/assets/huolide-36751031.png"><link rel="stylesheet" href="/assets/site.css?v={bs.asset_version("site.css")}"><script src="/assets/protect.js?v={bs.asset_version("protect.js")}"></script>'
                f'{bs.mm.SPECULATION_RULES}'
                f'<script src="/assets/responsive-video.js?v={bs.asset_version('responsive-video.js')}" defer></script>'
                f'<script src="/assets/site.js?v={bs.asset_version("site.js")}" defer></script><script type="application/ld+json">{schema}</script></head>'
                f'<body><a class="skip" href="#main">Skip to content</a><header class="site-header"><a class="brand" href="/en/" aria-label="Huolide® home">'
                f'<img src="/assets/huolide-36751031.png" alt="Huolide® registered logo"><span>Huolide<sup>®</sup><small>活力得 · ANIMAL NUTRITION</small></span></a>'
                f'<nav aria-label="Main navigation">{nav}</nav>{bs.lang_switch(rel, "en")}<a class="header-action" href="{VIDEO}/">Video library ↗</a></header>'
                f'<main id="main">{body}</main><footer><div class="footer-top"><div class="footer-brand"><img src="/assets/huolide-36751031.png" alt="Huolide® logo">'
                f'<div><strong>Huolide<sup>®</sup></strong><p>A single functional material combining recombinant protease and bioactive free silicon</p></div></div>'
                f'<div class="footer-links"><a href="/en/technology.html">Technology</a><a href="/en/lipase.html">Recombinant lipase</a><a href="/en/products/">Product lines</a>'
                f'<a href="{hant}" lang="zh-Hant-TW">繁體中文</a><a href="{hans}" lang="zh-Hans-CN" rel="noopener">Mainland China (CN) ↗</a></div></div>'
                f'<div class="footer-bottom"><span>Huolide® registered trademark · No. 36751031</span><span>Veterinarians · Feed nutritionists · Farm operators</span></div></footer></body></html>')
        out = ROOT / "en" / (path or "index.html")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
        out_routes.append("en/" + rel)

    note = '<p class="kicker" style="margin-top:14px">Video narration is in Chinese; titles and key points are shown in English.</p>'

    # Home
    cards = "".join(product_card(p[0]) for p in data.PRODUCTS)
    home = (f'<section class="inner-hero cinematic"><div><p class="kicker">Huolide® · Animal nutrition materials</p><h1>Feed that turns into<br><em>meat, eggs and seedstock.</em></h1>'
            f'<p>Huolide® combines recombinant protease and bioactive free silicon in one functional material, now joined by a Bacillus-derived recombinant lipase. '
            f'Six product lines answer the production numbers that matter on sow, layer, finishing pig, broiler and aquaculture farms.</p>'
            f'<div class="hero-actions"><a class="button solid" href="#products">Explore the six product lines ↘</a><a class="button outline" href="{VIDEO}/">Watch the video library ↗</a></div></div>'
            f'{hero_video(bs.BRAND_OBJ, "Huolide® brand film", VIDEO + "/v/brand-v05/", brand=True)}</section>'
            f'<section class="section-products wrap" id="products"><div class="section-head inline"><div><p class="kicker">Six product lines / six field problems</p>'
            f'<h2>Start from the field problem,<br>find the metric that moves.</h2></div><a class="text-link" href="/en/products/">Browse by species ↗</a></div>'
            f'<div class="product-grid">{cards}</div></section>'
            f'<section class="tech-feature"><div class="wrap"><div><p class="kicker">Material technology</p><h2>Protein utilization ×<br>structural nutrition.</h2>'
            f'<p>Recombinant protease and bioactive free silicon link feed efficiency with bone, hoof and shell structure.</p>'
            f'<a class="button outline" href="/en/technology.html">Technology and process ↗</a> <a class="button outline" href="/en/lipase.html">Bacillus-derived recombinant lipase ↗</a></div>'
            f'{hero_video("sci-v03-r2", "Free silicon and structural nutrition", VIDEO + "/tech/")}</div></section>')
    page("index.html", "Huolide® | Recombinant protease and free-silicon feed additives for swine, poultry and aquaculture",
         "Huolide® animal nutrition materials: recombinant protease, bioactive free silicon and recombinant lipase. Six product lines with field data for sows, layers, finishing pigs, broilers, fish and shrimp.", home)

    # Technology
    tvids = "".join(video_card(s, en_title(s)) for s in ("sci-v02", "sci-v03-r2")) + "".join(
        video_card(s, en_title(s)) for s, _, _, _ in bs.SCI_NEW if s not in bs.SCI_PRODUCT)
    tech = (f'<section class="inner-hero cinematic"><div><p class="kicker">Material technology / process / quality</p><h1>Protein utilization,<br><em>linked to structural nutrition.</em></h1>'
            f'<p>Huolide® pairs a recombinant C-family serine protease with free-silicon components in a single functional material. Veterinarians look at tissue, '
            f'nutritionists at the diet, farm owners at saleable output and cost.</p></div>{hero_video("sci-v02", "Continuous-flow reactor and process", VIDEO + "/tech/")}</section>'
            f'<section class="tech-panes wrap"><article>{bs.pane_video("triad", "Ser-His-Asp catalytic triad protease")}<span>PROTEASE / Protein utilization</span><h2>Recombinant protease</h2>'
            f'<p>The serine protease hydrolyses protein through its Ser–His–Asp catalytic triad, supplying small peptides and amino acids.</p></article>'
            f'<article>{bs.pane_video("silicon", "Free silicon helical framework")}<span>SILICON / Structural nutrition</span><h2>Bioactive free silicon</h2>'
            f'<p>Free-silicon components connect the collagen matrix, bone mineralization and shell structure, on the same material axis as protein utilization.</p></article></section>'
            f'<section class="tech-cta wrap"><p class="kicker">Dual-enzyme synergy / recombinant lipase</p><h2>Bacillus-derived recombinant lipase × recombinant protease: 1+1≫2.</h2>'
            f'<a class="button solid" href="/en/lipase.html">Applications and results by species ↗</a></section>'
            f'<section class="section-videos wrap"><div class="section-head inline"><div><p class="kicker">Technology videos</p><h2>See the process<br>and the mode of action.</h2>{note}</div></div>'
            f'<div class="video-grid">{tvids}</div></section>')
    page("technology.html", "Huolide® technology | Recombinant protease and free-silicon composite material",
         "How Huolide® combines a recombinant C-family serine protease, bioactive free silicon and a continuous-flow process, with technology videos.", tech)

    # Lipase
    L = C["lipase"]
    zh2en = {f"/products/{p[0]}.html": f"/en/products/{p[0]}.html" for p in data.PRODUCTS}
    stats = "".join(f'<div><strong>{escape(n)}</strong><span>{escape(t)}</span></div>' for n, t in L["stats"])
    mech = "".join(f'<article><strong>{escape(h)}</strong><p>{escape(t)}</p></article>' for h, t in L["mech"])
    species = "".join(
        f'<article><span>{escape(sp)}</span><h3>{escape(hook)}</h3><dl><dt>Field problem</dt><dd>{escape(pain)}</dd><dt>Mode of action</dt><dd>{escape(m)}</dd>'
        f'<dt>Business result</dt><dd><b>{escape(roi)}</b></dd></dl><a class="text-link" href="{zh2en.get(link, link)}">Matching product line ↗</a></article>'
        for (sp, hook, pain, m, roi, _), (_, _, _, _, _, link) in zip(L["species"], data.LIPASE_SPECIES))
    views = "".join(f'<article><strong>{escape(r)}</strong><p>{escape(t)}</p></article>' for r, t in L["views"])
    lipase = (f'<section class="inner-hero cinematic"><div><p class="kicker">Bacillus-derived recombinant lipase</p><h1>Oil added —<br><em>but absorbed?</em></h1>'
              f'<p>High-energy diets carry plenty of oil, yet sows still lose backfat, shrimp hepatopancreas still turns pale and broilers still eat without gaining. '
              f'Huolide® adds a Bacillus-derived recombinant lipase that works with recombinant protease: one opens the absorption route for fat, the other carries '
              f'nutrients and anti-stress effects into the body.</p><div class="hero-actions"><a class="button solid" href="#synergy">The 1+1≫2 mechanism ↘</a>'
              f'<a class="button outline" href="#species">Applications by species ↘</a></div></div>{hero_video("sci-v02", "Proprietary process and quality release", VIDEO + "/lipase/")}</section>'
              f'<section class="number-story wrap" id="synergy"><div class="number-big"><p class="kicker">Dual-enzyme synergy / recombinant lipase × recombinant protease</p>'
              f'<strong>1+1≫2</strong><span>Not two enzymes added together — one lets the other in.</span></div><div class="number-side"><h2>Field results,<br>by the numbers.</h2>{stats}</div></section>'
              f'<section class="field-section wrap"><div><p class="kicker">Mode of action</p><h2>Three steps<br>from oil to growth.</h2></div><div class="field-grid">{mech}</div></section>'
              f'<section class="lip-species wrap" id="species"><div class="section-head"><p class="kicker">Swine · poultry · aquaculture</p><h2>Every species<br>is stuck on the same oil.</h2></div>'
              f'<div class="lip-grid">{species}</div></section>'
              f'<section class="field-section wrap"><div><p class="kicker">Three professional views</p><h2>One dual-enzyme system,<br>three decisions.</h2></div>'
              f'<div class="field-grid">{views}</div></section>')
    page("lipase.html", "Bacillus-derived recombinant lipase | Dual-enzyme synergy 1+1≫2 | Huolide®",
         "Huolide® Bacillus-derived recombinant lipase with recombinant protease: higher-fat diets that are digested, sow backfat retained, fewer oily stools in piglets, plant oil replacing fish oil for whiteleg shrimp.", lipase)

    # Products index
    listing = (f'<section class="inner-title wrap"><p class="kicker">By species and production stage</p><h1>Six product lines,<br><em>six production ledgers.</em></h1>'
               f'<p>Find the species, then read PSY, FCR, eggshell, breast meat, survival and saleable fry for each line.</p></section>'
               f'<section class="section-products wrap tight"><div class="product-grid">{cards}</div></section>')
    page("products/index.html", "Huolide® product lines | Feed additives for swine, poultry, fish and shrimp",
         "Browse the six Huolide® product lines by species and production stage, with field data, videos and business value.", listing)

    # Product pages
    roles = (("VET / Veterinarian", "vet"), ("FORMULATION / Nutritionist", "formulator"), ("FARM / Farm owner", "farmer"))
    for slug, _, _, _, _, videos in data.PRODUCTS:
        p, s, st = P[slug], ST[slug], bs.PRODUCT_STORIES[slug]
        sec_vals = s.get("secondary_values") or [n for n, _ in st["secondary"]]
        side = "".join(f'<div><strong>{escape(n)}</strong><span>{escape(lab)}</span></div>' for n, lab in zip(sec_vals, s["secondary"]))
        focus = "".join(f'<article><strong>{escape(a)}</strong><p>{escape(b)}</p></article>' for a, b in FF[slug])
        imgs = C["role_img"][slug]
        group = ("rt_vet_" + slug, "rt_formulator", "rt_farmer_" + slug)
        panes = "".join(f'<article>{bs.pane_img(name, alt, group)}<span>{escape(label)}</span><p>{escape(s[key])}</p></article>'
                        for (label, key), name, alt in zip(roles, group, (imgs[0], "Feed nutritionist adjusting a formula", imgs[1])))
        pv = "".join(video_card(v[0], t) for v, t in zip(videos, p["videos"]))
        sci = [(k, en_title(k)) for k, _, _, _ in reversed(bs.SCI_NEW) if bs.SCI_PRODUCT.get(k) == slug]
        sci_block = (f'<section class="section-videos wrap"><div class="section-head inline"><div><p class="kicker">{escape(p["name"])} / Science videos · {len(sci)}</p>'
                     f'<h2>30 seconds each,<br>mode of action explained.</h2></div><a class="text-link" href="{VIDEO}/p/{slug}/">All videos ↗</a></div>'
                     f'<div class="video-grid">{"".join(video_card(k, t) for k, t in sci)}</div></section>') if sci else ""
        body = (f'<section class="inner-hero product-hero cinematic"><div><p class="kicker">{escape(p["audience"])} / Huolide® product line</p>'
                f'<h1>{escape(p["name"])}<em>{escape(s["hook"])}</em></h1><p>{escape(p["desc"])} Follow intake, gain, saleable size and cost in the same batch — '
                f'from veterinary assessment to diet adjustment.</p><div class="hero-actions"><a class="button solid" href="#numbers">Key numbers ↘</a>'
                f'<a class="button outline" href="#field">Production metrics ↘</a></div></div>{hero_video(videos[0][1], p["name"] + " product video", VIDEO + "/v/" + videos[0][0] + "/")}</section>'
                f'<section class="number-story wrap" id="numbers"><div class="number-big"><p class="kicker">Field numbers / {escape(p["name"])}</p><strong>{escape(st["value"])}</strong>'
                f'<span>{escape(s["unit"])} · {escape(s["metric"])}</span><p>{escape(s["basis"])}</p></div><div class="number-side"><h2>Behind the number,<br>a ledger you can recompute.</h2>{side}</div></section>'
                f'<section class="audience-section wrap"><div class="section-head"><p class="kicker">Three professional views</p><h2>One data set,<br>three decisions.</h2></div>'
                f'<div class="audience-grid">{panes}</div></section>'
                f'<section class="field-section wrap" id="field"><div><p class="kicker">Field records / comparison basis</p><h2>Write the advantage<br>into the same batch record.</h2></div>'
                f'<div class="field-grid">{focus}</div></section>'
                f'<section class="section-videos wrap"><div class="section-head inline"><div><p class="kicker">{escape(p["name"])} / Product videos</p>'
                f'<h2>The field problem first,<br>then the material solution.</h2>{note}</div><a class="text-link" href="{VIDEO}/p/{slug}/">Product video page ↗</a></div>'
                f'<div class="video-grid">{pv}</div></section>{sci_block}')
        page(f"products/{slug}.html", f"{p['name']} | {p['audience']}: production data and return on input | Huolide®",
             f"{p['name']} for {p['audience'].lower()}: {s['metric']} {st['value']}, field records from veterinary, nutritionist and farm views, with product and science videos.",
             body, f"{SITE}/assets/scenes/p{bs.slug_to_number(slug)}.webp")
    return out_routes
