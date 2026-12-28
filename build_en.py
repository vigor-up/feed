"""英文頁（/en/），與中文頁一對一。文案在 en_content.json 與本檔；影片由同一份目錄帶入。

新片還沒有英文標題時，英文頁先不放該片，並在建置訊息列出；補進 FILM_TITLES 即會出現。
"""
from __future__ import annotations

import json
import re
from html import escape
from pathlib import Path

import ui

ROOT = Path(__file__).resolve().parent
FILM_TITLES = {
    "brand-v05": "Same feed. Why does the next pen earn more?",
    "sci-v01": "Both are called protease. Why the gap in efficiency?", "sci-v02": "Why is every batch from the same reactor identical?",
    "sci-v03": "Silicon only works in the right form", "sci-mech": "Antinutrients, eggshell and collagen: the mode of action",
    "sci-v34": "Lipase or emulsifier: cut the fat, or just scatter it?",
}
COMPARE = [
    {"title": "Shear variation in process", "note": "Even shear keeps the enzyme folded, so activity holds from batch to batch.", "ours": "<5%", "ours_label": "Continuous Taylor-vortex reactor", "other": ">40%", "other_label": "Conventional stirred batch tank"},
    {"title": "Protein hydrolysis rate", "note": "Cuts antinutritional factors in soybean meal into absorbable small peptides.", "ours": "10⁷–10¹⁰×", "ours_label": "Ser-His-Asp triad protease", "other": "1×", "other_label": "Uncatalysed hydrolysis"},
    {"title": "Available monomeric silicon", "note": "Supports collagen cross-linking and bone, hoof and shell mineralization.", "ours": "≥80%", "ours_label": "Bioactive free silicon", "other": "Poor", "other_label": "Inorganic or polymerized silicon"},
    {"title": "HPLC batch variance", "note": "Every batch is released against its chromatographic fingerprint.", "ours": "2.3%", "ours_label": "Tested batch by batch", "other": "Untracked", "other_label": "Typical blended additives"},
]
COMPARE_COPY = {"h2": "Both are feed additives.<br>The process sets them apart.", "cols": ("Measure", "Huolide®", "Conventional"), "link": ("Reactor and process", "/en/technology.html"),
                "alts": ("Vortices inside the continuous Taylor-vortex reactor", "Protease molecule with its catalytic centre in amber", "Dense trabecular bone", "Liquid chromatography trace")}
CALC = {"h2": "Enter your herd or flock size.<br>See the extra you could sell.", "p": "Based on field data. Move the sliders for scale and price to see the annual gain.", "species_label": "Species", "currency_label": "Currency",
        "species": [("layer", "Layers"), ("broiler", "Broilers"), ("shrimp", "Shrimp"), ("pig", "Finishing pigs"), ("sow", "Sows")], "currency": [("USD", "USD"), ("TWD", "TWD")],
        "scale": "Scale", "out": "Estimated annual gain"}
EN_RESULT = {"junzaiwang": "PSY from 21–22 to over 28 and weaning weight above 10 kg", "keliwang": "eggshell breakage down from 8.42% to 3.96% and laying rate up 2.8%",
             "duoluanzhuang": "a fertilization target of 85% or higher for marine broodstock", "zhangbiaowang": "a feed conversion target of 2.0 and 74% less undigested residue",
             "zujinwang": "breast yield up 15.24% and market weight up 3.4–3.9%", "baomiaowang": "juvenile shrimp survival from 60% to 80%"}
NOTE = "Narration is in Chinese; titles are in English."


def build(bs) -> None:
    data = bs.data
    C = json.loads((ROOT / "en_content.json").read_text(encoding="utf-8"))
    P, ST, FF = {p["slug"]: p for p in C["products"]}, C["stories"], C["field_focus"]
    titles = dict(FILM_TITLES)
    titles |= {re.sub(r"-r\d+$", "", k): t for k, t, _ in C["sci"]}
    for slug, _, _, _, _, videos in data.PRODUCTS:
        titles |= {v[0]: t for v, t in zip(videos, P[slug]["videos"])}
    waiting = [k for k in bs.CATALOG if k not in titles]
    if waiting:
        print(f"EN 尚無英文標題，英文頁暫不放：{waiting}")
    title = lambda f: titles.get(f["id"])
    names = {s: P[s]["name"] for s in ui.PRODUCT_KEYS}
    short = {s: n.split(" (")[0] for s, n in names.items()}
    sec = lambda s: list(zip(ST[s].get("secondary_values") or [n for n, _ in bs.PRODUCT_STORIES[s]["secondary"]], ST[s]["secondary"]))
    cn_page = bs.page

    def page(rel, t, d, body, **kw):
        cn_page(rel, "en", t, d, body, names=names, **kw)

    cards = "".join(bs.product_card(s, "en", names[s], P[s]["audience"], ST[s]["hook"], bs.PRODUCT_STORIES[s]["value"], ST[s]["metric"], sec(s)) for s in ui.PRODUCT_KEYS)
    brand = bs.CATALOG["brand-v05"]
    reel_src = [f for f in bs.reel_films() if title(f)]
    reel = [{"film": f, "title": title(f), "name": short[f["product"]], "audience": P[f["product"]]["audience"], "img": ui.card_image(f)[0], "href": f"/en/products/{f['product']}.html"} for f in reel_src]
    latest = bs.latest_films({f["id"] for f in reel_src}, titled=title)
    home = ui.hero(reel, brand, {
        "h1": "Same feed.<br>Better margin.", "lead": "Huolide® combines recombinant protease and bioactive free silicon in one animal nutrition material, turning feed into meat, eggs and seedstock you can sell.",
        "brand_title": titles["brand-v05"], "brand_btn": "Brand film", "second": ("Estimate annual gain", "#value"),
        "metrics": [("21–22 → >28", "PSY, pigs weaned per sow per year"), ("8.42% → 3.96%", "Eggshell breakage"), ("+15.24%", "Broiler breast yield"), ("60% → 80%", "Juvenile shrimp survival")]}, "en")
    home += f'<section class="wrap block" id="products">{bs.head("Six product lines,<br>one for each field problem", ("Browse by species", "/en/products/"))}<div class="product-grid">{cards}</div></section>'
    home += f'<section class="latest"><div class="wrap">{bs.head("Latest films", ("All films", "/en/stories.html"), NOTE)}</div>{ui.rail([ui.film_card(f, title(f), "en", short[f["product"]] if f["product"] else "Technology") for f in latest], "Latest films")}</section>'
    home += bs.tech_block("", "en", COMPARE, COMPARE_COPY) + ui.calculator(CALC, "USD", "/en/")
    page("", "Huolide® feed additives for swine, poultry and aquaculture", "Huolide® pairs recombinant protease with bioactive free silicon. Field data and films for pigs, poultry, fish and shrimp.", home, og="sow",
         graph=[ui.video_node(brand, titles["brand-v05"], "How recombinant protease and bioactive free silicon turn feed into saleable output.", "en")])

    tf = [f for f in bs.tech_films() if title(f)]
    tech = bs.inner_hero("Protein utilization,<br>linked to structure.", "A recombinant C-family serine protease cuts protein into absorbable peptides. Bioactive free silicon supports bone, hoof and shell. Both work in a single material.", ui.stage(tf[0], title(tf[0]), bs.scene("science"), "en"))
    tech += (f'<section class="wrap block pair"><article>{bs.pane_video("triad", "Structure of the Ser-His-Asp triad protease")}<h2>Recombinant protease</h2><p>The serine protease hydrolyses protein through its Ser–His–Asp catalytic triad, supplying small peptides and amino acids.</p></article>'
             f'<article>{bs.pane_video("silicon", "Free monomeric silicon and helical framework")}<h2>Bioactive free silicon</h2><p>Free-silicon components connect the collagen matrix, bone mineralization and shell structure, on the same material axis as protein utilization.</p></article></section>')
    tech += bs.tech_block("technology.html", "en", COMPARE, {**COMPARE_COPY, "link": None})
    tech += (f'<section class="wrap block">{bs.head("The process and the<br>mode of action", None, NOTE)}{ui.wall([ui.film_card(f, title(f), "en") for f in tf[1:]])}</section>'
             f'<section class="banner"><div class="wrap"><h2>Add recombinant lipase<br>and 1+1≫2.</h2><a class="button solid" href="/en/lipase.html">Applications and results by species</a></div></section>')
    page("technology.html", "Protease, free silicon and continuous-flow technology | Huolide®", "Inside Huolide®: a Ser-His-Asp triad protease, over 80% available monomeric silicon, and a continuous-flow reactor with 2.3% HPLC batch variance.", tech, og="sow",
         graph=[ui.video_node(tf[0], title(tf[0]), "Continuous-flow reactor and batch consistency.", "en")])

    L = C["lipase"]
    stats = "".join(f'<div><strong class="num">{escape(n)}</strong><span>{escape(t)}</span></div>' for n, t in L["stats"])
    mech = "".join(f"<article><strong>{escape(h)}</strong><p>{escape(t)}</p></article>" for h, t in L["mech"])
    species = "".join(
        f'<article><span>{escape(sp)}</span><h3>{escape(hook)}</h3><dl><dt>Field problem</dt><dd>{escape(pain)}</dd><dt>Mode of action</dt><dd>{escape(m)}</dd><dt>Business result</dt><dd><b>{escape(gain)}</b></dd></dl>'
        f'<a class="text-link" href="/en{link}">Matching product line</a></article>' for (sp, hook, pain, m, gain, _), (*_, link) in zip(L["species"], data.LIPASE_SPECIES))
    views = "".join(f"<article><strong>{escape(r)}</strong><p>{escape(t)}</p></article>" for r, t in L["views"])
    lf = bs.CATALOG["sci-v20"]
    lipase = bs.inner_hero("Oil added.<br>But absorbed?", "High-energy diets carry plenty of oil, yet sows still lose backfat and broilers still eat without gaining. A Bacillus-derived recombinant lipase works with recombinant protease: one opens the absorption route for fat, the other carries nutrients in.",
                           ui.stage(lf, title(lf), ui.card_image(lf)[0], "en"), '<a class="button solid" href="#synergy">The 1+1≫2 mechanism</a><a class="button outline" href="#species">By species</a>')
    lipase += (f'<section class="number-story wrap" id="synergy"><div class="number-big"><strong>1+1≫2</strong><span>Not two enzymes added together. One lets the other in.</span></div><div class="number-side"><h2>Field results,<br>by the numbers.</h2>{stats}</div></section>'
               f'<section class="field-section wrap"><div><h2>Three steps<br>from oil to growth.</h2></div><div class="field-grid">{mech}</div></section>'
               f'<section class="lip-species wrap" id="species"><div class="section-head"><h2>Every species<br>is stuck on the same oil.</h2></div><div class="lip-grid">{species}</div></section>'
               f'<section class="field-section wrap"><div><h2>One dual-enzyme system,<br>three decisions.</h2></div><div class="field-grid">{views}</div></section>')
    page("lipase.html", "Recombinant lipase and dual-enzyme synergy | Huolide®", "Recombinant lipase plus protease: finishing diets at 7% crude fat with FCR near 1.9, and plant oil replacing part of the fish oil for shrimp.", lipase, og="sow",
         graph=[ui.video_node(lf, title(lf), "How lipase hydrolyses fat into absorbable micelles.", "en")])

    page("products/", "Six feed additive product lines by species | Huolide®", "Compare six Huolide® product lines by species, with field data on PSY, eggshell breakage, feed conversion, breast yield and survival.",
         f'<section class="page-title wrap"><h1>Six product lines, six production ledgers.</h1><p class="lead">Find your species, then read PSY, feed conversion, eggshell, breast yield and survival. Each line comes with field data and films.</p></section><section class="wrap block tight"><div class="product-grid">{cards}</div></section>', og="cattle",
         graph=[{"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i, "name": names[s], "url": bs.url(f"products/{s}.html", "en")} for i, s in enumerate(ui.PRODUCT_KEYS, 1)]}])

    trail = [("Product lines", "products/")]
    rf = bs.CATALOG["sci-v13"]
    page("products/ruminants.html", "Ruminant nutrition | Beef, dairy, sheep and goats | Huolide®", "Huolide® for beef cattle, sheep, dairy cows and dairy goats: follow intake, daily gain, milk components and hoof condition by production type.",
         bs.inner_hero("Ruminant nutrition,<br>from intake to market.", "Beef cattle and sheep are judged on finishing, dairy cows and goats on milk. Recombinant protease and bioactive free silicon support protein use, hooves and frame in both.", ui.stage(rf, title(rf), ui.card_image(rf)[0], "en"), '<a class="button solid" href="/en/products/">All product lines</a>')
         + f'<section class="wrap block pair"><article>{bs.pane_img("rt_meat", "Beef cattle feeding at the bunk in a finishing barn")}<h2>Beef cattle and sheep</h2><p>Track intake, daily gain, final weight, feed conversion, hoof condition and market price by species and finishing stage.</p></article>'
         f'<article>{bs.pane_img("rt_dairy", "Holstein cows feeding at the bunk in a dairy barn")}<h2>Dairy cows and goats</h2><p>Read milk yield, milk components, body condition, intake and hoof records separately from meat animals.</p></article></section>', og="cattle", trail=trail,
         graph=[ui.video_node(rf, title(rf), "Intake, frame and gain in cattle and sheep.", "en")])

    roles = (("Veterinarian", "vet"), ("Nutritionist", "formulator"), ("Farm owner", "farmer"))
    for i, slug in enumerate(ui.PRODUCT_KEYS, 1):
        p, s, st, imgs = P[slug], ST[slug], bs.PRODUCT_STORIES[slug], C["role_img"][slug]
        lead = bs.films_for(slug, False)[0]
        group = (f"rt_vet_{slug}", "rt_formulator", f"rt_farmer_{slug}")
        views = "".join(f'<article>{bs.pane_img(n, alt, group)}<h3>{r}</h3><p>{escape(s[k])}</p></article>' for (r, k), n, alt in zip(roles, group, (imgs[0], "Feed nutritionist adjusting a formula", imgs[1])))
        focus = "".join(f"<div><dt>{escape(a)}</dt><dd>{escape(b)}</dd></div>" for a, b in FF[slug])
        body = bs.inner_hero(f'<small>{escape(p["audience"])}</small>{escape(p["name"])}', escape(s["hook"]), ui.stage(lead, title(lead) or p["name"], bs.scene(i), "en"), '<a class="button solid" href="#numbers">Key numbers</a><a class="button outline" href="#record">What to record</a>')
        body += bs.number_story(st["value"], s["unit"], s["metric"], s["basis"], sec(slug)).replace("（", " (").replace("）", ") ")
        body += f'<section class="wrap block">{bs.head("Three professional views")}<div class="views">{views}</div></section>'
        body += bs.walls(slug, "en", title, f"{short[slug]} films", "Science films", "Full film page")
        body += f'<section class="record" id="record"><div class="wrap split"><h2>Same batch,<br>three records.</h2><dl>{focus}</dl></div></section>' + bs.neighbours(slug, "en", names)
        page(f"products/{slug}.html", f"{p['name']} | {p['audience']} | Huolide®", f"{short[slug]} feed additive for {p['audience'].lower()}: {EN_RESULT[slug]}. See field data and films.", body, og=f"p{i}", trail=trail,
             graph=[ui.video_node(lead, f"{p['name']}: {title(lead) or ''}", s["hook"], "en")])

    ordered = {s: [f for f in bs.films_for(s, False) + bs.films_for(s, True) if title(f)] for s in ui.PRODUCT_KEYS}
    jump = "".join(f'<li><a href="#{s}">{escape(short[s])}<small>{escape(P[s]["audience"])}</small></a></li>' for s in ui.PRODUCT_KEYS) + '<li><a href="#tech">Technology<small>Process</small></a></li>'
    lib = "".join(f'<section class="wrap block" id="{s}">{bs.head(f"{escape(short[s])}<small>{escape(P[s]["audience"])}</small>", ("Product data", f"/en/products/{s}.html"))}{ui.wall([ui.film_card(f, title(f), "en") for f in fs])}</section>' for s, fs in ordered.items())
    lib += f'<section class="wrap block" id="tech">{bs.head("Technology<small>Process and mode of action</small>", ("Technology", "/en/technology.html"))}{ui.wall([ui.film_card(f, title(f), "en") for f in tf])}</section>'
    page("stories.html", "Films | Swine, poultry and aquaculture nutrition in 30 seconds | Huolide®", f"{sum(map(len, ordered.values())) + len(tf)} short Huolide® films on sows, layers, finishing pigs, broilers, fish, shrimp and process technology, from field problem to mode of action.",
         f'<section class="page-title wrap"><h1>One field problem, explained in 30 seconds.</h1><p class="lead">{NOTE}</p><ul class="jump">{jump}</ul></section>{lib}', og="sow")
