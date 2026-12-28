"""影片自動帶入：讀影音館已發布頁面，產生 media_catalog.json。

影音館換版或上新片後，重跑 build_site.py（或等每日排程）主站就會跟上，不必手改檔名。
只收影音館 sitemap 內、且 MP4 與短預覽都能播放的影片；連不上影音館時沿用上次的目錄。
"""
from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILE = ROOT / "media_catalog.json"
VIDEO = "https://v.feed-pet.com"
MEDIA = "https://media.feed-pet.com"
PRODUCTS = ("junzaiwang", "keliwang", "duoluanzhuang", "zhangbiaowang", "zujinwang", "baomiaowang")
UA = {"User-Agent": "curl/8"}


def _get(url: str) -> str:
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read().decode("utf-8")
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise
    raise RuntimeError(url)


def _playable(url: str) -> bool:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA, method="HEAD"), timeout=40) as r:
            return r.status == 200 and r.headers.get("content-type", "").startswith("video/")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        raise


def _seconds(iso: str) -> int:
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso)
    if not m:
        raise ValueError(f"duration {iso}")
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


def _film(url: str) -> dict | None:
    html = _get(url)
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        node = json.loads(raw)
        if node.get("@type") != "VideoObject":
            continue
        name = node["contentUrl"].rsplit("/", 1)[-1].removesuffix(".mp4")
        slug = url.rstrip("/").rsplit("/", 1)[-1]
        sci = slug.startswith("sci-")
        obj = name if sci else name.removesuffix("-h")
        thumb = node["thumbnailUrl"]
        return {"id": re.sub(r"-r\d+$", "", slug) if sci else slug, "watch": url, "object": obj,
                "video": f"{MEDIA}/{name}.mp4", "preview": f"{MEDIA}/{obj}-hero-h.mp4",
                "poster": thumb[0] if isinstance(thumb, list) else thumb,
                "title_hans": unescape(node["name"]).split("｜", 1)[-1], "uploaded": node["uploadDate"],
                "seconds": _seconds(node["duration"]), "product": None}
    return None


def refresh() -> list[dict]:
    urls = re.findall(r"<loc>([^<]+)</loc>", _get(f"{VIDEO}/sitemap.xml"))
    pages = [u for u in urls if re.search(r"/(?:v|s)/[^/]+/$", u)]
    with ThreadPoolExecutor(8) as pool:
        films = [f for f in pool.map(_film, pages) if f]
        ok = list(pool.map(lambda f: _playable(f["video"]) and _playable(f["preview"]), films))
        lists = list(pool.map(lambda p: _get(f"{VIDEO}/p/{p}/"), PRODUCTS))
    films = [f for f, good in zip(films, ok) if good]
    for product, html in zip(PRODUCTS, lists):
        # 只看產品頁的科普影片區；機轉說明也會連到共用的技術片，不能算進產品
        block = re.search(r'id="science".*?</section>', html, re.S)
        linked = set(re.findall(r"/s/(sci-[\w-]+)/", block.group(0) if block else ""))
        for f in films:
            if f["watch"].rstrip("/").rsplit("/", 1)[-1] in linked:
                f["product"] = product
    for f in films:
        m = re.match(r"p([1-6])-v", f["id"])
        if m:
            f["product"] = PRODUCTS[int(m.group(1)) - 1]
    films.sort(key=lambda f: f["id"])
    return films


def load(update: bool = True) -> dict[str, dict]:
    old = json.loads(FILE.read_text(encoding="utf-8")) if FILE.is_file() else []
    films = old
    if update:
        try:
            films = refresh()
        except (urllib.error.URLError, TimeoutError) as e:
            if not old:
                raise
            print(f"CATALOG 影音館連線失敗，沿用上次目錄：{e}")
        # 突然少掉一成以上多半是影音館異常，不讓它清空主站
        if old and len(films) < len(old) * 0.9:
            raise SystemExit(f"CATALOG 影片由 {len(old)} 支降為 {len(films)} 支，停止更新")
        if films != old:
            FILE.write_text(json.dumps(films, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"CATALOG {len(films)} 支影片" + ("（有更新）" if films != old else ""))
    return {f["id"]: f for f in films}


if __name__ == "__main__":
    load()
    sys.exit(0)
