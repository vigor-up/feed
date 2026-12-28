"""三語共用元件：影片舞台、影片牆、首頁主視覺、技術對照、試算機。文字以 lang（zh／en）選取，簡體由繁體轉換。"""
from __future__ import annotations

import hashlib
import re
from html import escape
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
PRODUCT_KEYS = ("junzaiwang", "keliwang", "duoluanzhuang", "zhangbiaowang", "zujinwang", "baomiaowang")
CARD_W = 960

T = {
    "zh": {"play": "播放影片", "watch": "影片頁面", "min": "分", "sec": "秒", "pause": "暫停播放", "reel": "六條產品線的最新影片",
           "latest": "最新影片", "all": "看全部影片", "now": "播放中"},
    "en": {"play": "Play video", "watch": "Video page", "min": "min", "sec": "s", "pause": "Pause", "reel": "Latest film from each product line",
           "latest": "Latest films", "all": "All films", "now": "Playing"},
}


def q(text: str) -> str:
    return escape(text, quote=True)


def clock(seconds: int) -> str:
    return f"{seconds // 60}:{seconds % 60:02d}"


def card_image(film: dict) -> tuple[str, int, int]:
    """本機卡片圖縮成 960 寬；新片還沒有專屬卡片圖時，直接用影音館海報。"""
    src = next((p for p in (ROOT / f"assets/cards/{film['id']}.webp", *sorted((ROOT / "assets/cards").glob(f"{film['id']}-r*.webp"))) if p.is_file()), None)
    if not src:
        return film["poster"], 1280, 720
    # 檔名帶來源雜湊：換了卡片圖就會產生新網址，也不受排程環境的檔案時間影響
    folder = ROOT / "assets/cards/w960"
    out = folder / f"{film['id']}-{hashlib.sha256(src.read_bytes()).hexdigest()[:8]}.webp"
    if not out.is_file():
        folder.mkdir(exist_ok=True)
        for old in folder.glob(f"{film['id']}-*.webp"):
            old.unlink()
        im = Image.open(src).convert("RGB")
        h = min(im.height, im.width * 9 // 16)
        w = h * 16 // 9
        im = im.crop(((im.width - w) // 2, (im.height - h) // 2, (im.width + w) // 2, (im.height + h) // 2))
        im.resize((CARD_W, CARD_W * 9 // 16), Image.LANCZOS).save(out, quality=78, method=6)
    return f"/assets/cards/w960/{out.name}", 960, 540


def play_data(film: dict, title: str) -> str:
    return (f' data-full="{film["video"]}" data-watch="{film["watch"]}" data-title="{q(title)}" data-full-poster="{film["poster"]}"')


def stage(film: dict, title: str, img: str, lang: str, *, sizes: str = "(min-width:1000px) 56vw, 100vw", lcp: bool = True) -> str:
    """首屏影片框：靜態圖先出現，影片載入後淡入；點擊開完整版（含旁白）。"""
    t = T[lang]
    small = img.replace("-1280.webp", "-800.webp")
    srcset = f' srcset="{small} 800w, {img} 1280w" sizes="{sizes}"' if small != img else ""
    clip = ' data-clip="5.8"' if film["id"].startswith("p") else ""
    prio = ' fetchpriority="high"' if lcp else ' loading="lazy"'
    return (f'<div class="screen"><div class="stage"><img src="{img}"{srcset} alt="{q(title)}" width="1280" height="720"{prio}>'
            f'<video class="motion-preview" data-preview="{film["preview"]}"{clip} width="1280" height="720" muted loop playsinline preload="none" aria-hidden="true" tabindex="-1"></video></div>'
            f'<a class="stage-play" href="{film["watch"]}"{play_data(film, title)} aria-label="{t["play"]}{"：" if lang == "zh" else ": "}{q(title)}"><span class="play" aria-hidden="true"></span><span>{escape(title)}</span><span class="num">{clock(film["seconds"])}</span></a></div>')


def film_card(film: dict, title: str, lang: str, tag: str = "", heading: str = "h3") -> str:
    src, w, h = card_image(film)
    label = f'<span class="film-tag">{escape(tag)}</span>' if tag else ""
    clip = ' data-clip="5.8"' if film["id"].startswith("p") else ""
    return (f'<article class="film"><a href="{film["watch"]}"{play_data(film, title)}>'
            f'<span class="film-frame"><img src="{src}" alt="" width="{w}" height="{h}" loading="lazy" decoding="async">'
            f'<video data-hover="{film["preview"]}"{clip} muted loop playsinline preload="none" aria-hidden="true" tabindex="-1"></video>'
            f'<span class="play" aria-hidden="true"></span><span class="film-time num">{clock(film["seconds"])}</span></span>'
            f'{label}<{heading}>{escape(title)}</{heading}></a></article>')


def wall(cards: list[str]) -> str:
    """依片數決定版型，避免最後一列只剩一兩張。"""
    n = len(cards)
    kind = ("one" if n == 1 else "two" if n == 2 else "c3" if n % 3 == 0 and n % 4 else "c4" if n % 4 == 0
            else "big" if n % 4 == 1 else "wide2" if n % 4 == 2 else "wide1")
    return f'<div class="wall {kind}">{"".join(cards)}</div>'


def rail(cards: list[str], label: str) -> str:
    return f'<div class="rail" tabindex="0" role="region" aria-label="{q(label)}">{"".join(cards)}</div>'


def hero(reel: list[dict], brand: dict, copy: dict, lang: str) -> str:
    """reel：每條產品線一支，依影音館最新發布自動挑選。"""
    t = T[lang]
    first = reel[0]
    items = "".join(
        f'<li><button type="button" class="reel-tab"{" aria-current=true" if i == 0 else ""} data-preview="{r["film"]["preview"]}" data-img="{r["img"]}" '
        f'data-href="{r["href"]}"{play_data(r["film"], r["title"])}><b>{escape(r["name"])}</b><span>{escape(r["audience"])}</span><i aria-hidden="true"></i></button></li>'
        for i, r in enumerate(reel))
    metrics = "".join(f'<li><strong class="num">{escape(v)}</strong><span>{escape(k)}</span></li>' for v, k in copy["metrics"])
    small = first["img"].replace("-1280", "-800")
    return (
        f'<section class="hero" id="top"><div class="hero-main"><div class="hero-copy"><h1>{copy["h1"]}</h1><p class="lead">{escape(copy["lead"])}</p>'
        f'<div class="actions"><button type="button" class="button solid"{play_data(brand, copy["brand_title"])}><span class="play" aria-hidden="true"></span>{escape(copy["brand_btn"])} <span class="num">{clock(brand["seconds"])}</span></button>'
        f'<a class="button outline" href="{copy["second"][1]}">{escape(copy["second"][0])}</a></div></div>'
        f'<div class="reel" id="reel" data-clip="5.8"><div class="reel-screen"><img id="reel-img" src="{first["img"]}" srcset="{small} 800w, {first["img"]} 1280w" sizes="(min-width:1000px) 60vw, 100vw" alt="{q(first["title"])}" width="1280" height="720" fetchpriority="high">'
        f'<video id="reel-video" width="1280" height="720" muted playsinline preload="none" aria-hidden="true" tabindex="-1"></video></div>'
        f'<div class="reel-bar"><a id="reel-link" href="{first["film"]["watch"]}"{play_data(first["film"], first["title"])}><span class="play" aria-hidden="true"></span><span id="reel-title">{escape(first["title"])}</span></a>'
        f'<button type="button" id="reel-pause" class="reel-pause">{t["pause"]}</button></div></div></div>'
        f'<ul class="reel-tabs" aria-label="{q(t["reel"])}">{items}</ul>'
        f'<ul class="hero-metrics">{metrics}</ul></section>')


def compare(rows: list[dict], copy: dict) -> str:
    body = "".join(
        f'<tr><th scope="row">{escape(r["title"])}<small>{escape(r["note"])}</small></th><td class="ours"><strong class="num">{escape(r["ours"])}</strong><span>{escape(r["ours_label"])}</span></td>'
        f'<td><strong class="num">{escape(r["other"])}</strong><span>{escape(r["other_label"])}</span></td></tr>' for r in rows)
    link = f'<a class="text-link" href="{copy["link"][1]}">{escape(copy["link"][0])}</a>' if copy.get("link") else ""
    return (f'<section class="compare" id="moat"><div class="wrap"><div class="section-head"><h2>{copy["h2"]}</h2>{link}</div>'
            f'<table class="compare-table"><thead><tr><th scope="col">{copy["cols"][0]}</th><th scope="col">{copy["cols"][1]}</th><th scope="col">{copy["cols"][2]}</th></tr></thead><tbody>{body}</tbody></table></div></section>')


KAT = "10<sup>7</sup>–10<sup>10</sup>×"  # 標題字體沒有上標數字，改用標記


def proofs(rows: list[dict], copy: dict) -> str:
    """技術對照：第一項配反應器大圖，其餘三項並排；圖為自製渲染，在 assets/brand/。"""
    def img(name: str, widths: tuple, size: tuple, sizes: str, alt: str) -> str:
        src = lambda w: f"/assets/brand/{name}-{w}.webp"
        return (f'<img src="{src(widths[-1])}" srcset="{", ".join(f"{src(w)} {w}w" for w in widths)}" width="{size[0]}" height="{size[1]}" sizes="{sizes}" alt="{q(alt)}" loading="lazy" decoding="async">')
    def item(r: dict, picture: str, lead: bool = False) -> str:
        return (f'<article class="proof{" lead-proof" if lead else ""}">{picture}<div><h3>{escape(r["title"])}</h3><p class="why">{escape(r["note"])}</p><div class="vs">'
                f'<div class="ours"><strong class="num">{escape(r["ours"])}</strong><span>{escape(r["ours_label"])}</span></div>'
                f'<div class="old"><strong class="num">{escape(r["other"])}</strong><span>{escape(r["other_label"])}</span></div></div></div></article>')
    alt = copy["alts"]
    first = item(rows[0], img("reactor", (800, 1280, 1920), (1920, 1080), "100vw", alt[0]), True)
    rest = "".join(item(r, img(n, (480, 960), (960, 540), "(min-width:760px) 31vw, 100vw", a)) for r, n, a in zip(rows[1:], ("enzyme", "bone", "hplc"), alt[1:]))
    link = f'<a class="text-link" href="{copy["link"][1]}">{escape(copy["link"][0])}</a>' if copy.get("link") else ""
    return (f'<section class="proofs" id="moat"><div class="wrap"><div class="section-head"><div><h2>{copy["h2"]}</h2></div>{link}</div>{first}<div class="proof-set">{rest}</div></div></section>')


def calculator(copy: dict, currency: str, home: str) -> str:
    sp = "".join(f'<button type="button" class="calc-sp" data-sp="{k}" aria-pressed="{"true" if i == 0 else "false"}">{escape(v)}</button>' for i, (k, v) in enumerate(copy["species"]))
    cur = "".join(f'<button type="button" class="calc-cur" data-cur="{k}" aria-pressed="{"true" if k == currency else "false"}">{escape(v)}</button>' for k, v in copy["currency"])
    prefill = f'<button type="button" class="button solid" id="calc-prefill">{escape(copy["prefill"])}</button>' if copy.get("prefill") else ""
    return (f'<section class="calc" id="value"><div class="wrap"><div class="calc-intro"><h2>{copy["h2"]}</h2><p>{escape(copy["p"])}</p></div>'
            f'<div class="calc-shell" id="return-calc" data-default-currency="{currency}" data-base="{home}"><div class="calc-controls">'
            f'<div class="chips" role="group" aria-label="{q(copy["species_label"])}">{sp}</div>'
            f'<label class="calc-field" for="calc-scale"><span>{escape(copy["scale"])}</span><output id="calc-scale-val" class="num" for="calc-scale"></output><input id="calc-scale" type="range"></label>'
            f'<label class="calc-field" for="calc-price"><span id="calc-price-label"></span><output id="calc-price-val" class="num" for="calc-price"></output><input id="calc-price" type="range"></label>'
            f'<div class="chips small" role="group" aria-label="{q(copy["currency_label"])}">{cur}</div></div>'
            f'<div class="calc-output"><span>{escape(copy["out"])}</span><strong class="num" id="calc-gain" aria-live="polite"></strong><p id="calc-basis"></p>'
            f'<div class="actions">{prefill}<a class="text-link" id="calc-product-link" href="{home}products/keliwang.html"></a></div></div></div></div></section>')


def iso(seconds: int) -> str:
    return f"PT{seconds // 60}M{seconds % 60}S"


def video_node(film: dict, name: str, description: str, lang: str) -> dict:
    return {"@type": "VideoObject", "@id": film["watch"] + "#video", "name": name, "description": description, "thumbnailUrl": film["poster"],
            "uploadDate": film["uploaded"], "duration": iso(film["seconds"]), "contentUrl": film["video"], "url": film["watch"], "inLanguage": "zh"}


def clean(html: str) -> str:
    """文字裡的裝飾箭頭改由樣式處理，避免讀屏唸出符號。"""
    return re.sub(r"\s*(?:<span aria-hidden=\"true\">)?[↗↘](?:</span>)?", "", html)
