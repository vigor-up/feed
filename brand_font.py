"""標題與數字字體：每次建置只取頁面用到的字，從 fonts/ 產生小檔，新片名出現新字也會自動補上。

來源為未來熒黑 Condensed Bold（SIL OFL 1.1，授權全文見 fonts/OFL.txt）。
"""
from __future__ import annotations

import logging
from html.parser import HTMLParser
from pathlib import Path

from fontTools import subset

ROOT = Path(__file__).resolve().parent
ALWAYS = set(map(chr, range(32, 127))) | set("¥≥→–−×·・®，。？！「」：；（）、羽頭头尾萬万顆颗公斤噸吨年每")
VOID = {"img", "meta", "link", "input", "br", "source"}
logging.getLogger("fontTools").setLevel(logging.ERROR)


class DisplayText(HTMLParser):
    """收集用標題字體排的文字：h1–h3、粗體、數字、頁尾品牌名。"""

    def __init__(self) -> None:
        super().__init__()
        self.stack: list[tuple[str, bool]] = []
        self.chars: set[str] = set()

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        cls = (dict(attrs).get("class") or "").split()
        self.stack.append((tag, tag in ("h1", "h2", "h3", "b", "strong") or "num" in cls or "foot-brand" in cls))

    def handle_endtag(self, tag):
        while self.stack and self.stack.pop()[0] != tag:
            pass

    def handle_data(self, text):
        if any(on for _, on in self.stack) and not any(t in ("script", "style") for t, _ in self.stack):
            self.chars |= set(text)


def build(kind: str, pages: list[str]) -> None:
    """kind：TC（繁體與英文）或 SC（簡體）。"""
    chars = set(ALWAYS)
    for html in pages:
        p = DisplayText()
        p.feed(html)
        chars |= p.chars
    chars -= {"\n", "\r", "\t"}
    o = subset.Options()
    o.flavor, o.hinting, o.layout_features = "woff2", False, ["kern", "palt", "locl", "tnum", "ccmp"]
    font = subset.load_font(str(ROOT / f"fonts/GlowSans{kind}-Condensed-Bold.woff2"), o)
    missing = sorted(c for c in chars if ord(c) not in font.getBestCmap())
    s = subset.Subsetter(o)
    s.populate(text="".join(sorted(chars)))
    s.subset(font)
    out = ROOT / f"assets/brand/hld-{kind.lower()}.woff2"
    subset.save_font(font, str(out), o)
    print(f"FONT {kind} 字數={len(chars)} {out.stat().st_size // 1024} KB" + (f" 字體沒有：{missing}" if missing else ""))
