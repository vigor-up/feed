"""richtrong.com 建置：繁體、簡體、英文三語頁面，影片由影音館目錄自動帶入。

python -X utf8 build_site.py            讀影音館最新目錄後建置
python -X utf8 build_site.py --offline  用上次的 media_catalog.json 建置
"""

from __future__ import annotations

from collections import Counter
from datetime import date
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys

from opencc import OpenCC
import brand_font
import media_catalog
import modern_modules as mm
import site_data as data
import ui

ROOT = Path(__file__).resolve().parent
SITE = "https://richtrong.com"
VIDEO = "https://v.feed-pet.com"
MEDIA = "https://media.feed-pet.com"
LOGO = SITE + "/assets/huolide-36751031.png"

# 數字與措辭取自 2026 簡報；目標值標明為目標。
PRODUCT_STORIES = {
    "junzaiwang": {
        "hook": "繁殖力不只看產仔數，也看母體能否持續承載。",
        "value": "21–22 → >28", "unit": "PSY", "metric": "每頭母豬年斷奶仔豬數",
        "basis": "台灣 6,000 頭母豬場紀錄；依同場繁殖週期與離乳口徑閱讀。",
        "source": "2026 活力得繁殖線簡報 D2・第 7 頁",
        "secondary": [("1.80 → 2.33", "年胎次"), ("<7 → >10 kg", "離乳重")],
        "vet": "看母豬體況、肢蹄與離乳後發情間隔，連接母體承載和下一胎。",
        "formulator": "按妊娠、泌乳與保育階段核對日糧蛋白利用及礦物質供給。",
        "farmer": "用 PSY、同窩均勻度與離乳重，把產房變化換算為每母豬年產出。",
    },
    "keliwang": {
        "hook": "每天一顆蛋的輸出，考驗蛋殼與骨骼的結構。",
        "value": "+12–15%", "unit": "厚度", "metric": "蛋殼厚度的比較值",
        "basis": "蛋雞蛋殼對照；厚度、破損率與產蛋率分開記錄。",
        "source": "2026 活力得家禽線簡報 D5・第 6–7 頁",
        "secondary": [("8.42% → 3.96%", "破損率"), ("+2.8%", "產蛋率")],
        "vet": "查看產蛋後期骨骼與蛋殼結構，區分營養壓力和管理因素。",
        "formulator": "把蛋白利用、鈣磷與游離硅結構路徑放在同一日糧框架檢視。",
        "farmer": "按商品蛋分級、破損與高峰期日數核算可售蛋量。",
    },
    "duoluanzhuang": {
        "hook": "種苗品質，是養殖利潤的起點。",
        "value": "85%+", "unit": "目標", "metric": "高值海水魚親本受精率管理目標",
        "basis": "受精率 85%+ 為管理目標，並以親本繁殖週期觀察。",
        "source": "2026 活力得繁殖線簡報 D2・第 13 頁",
        "secondary": [("受精率", "親本"), ("孵化率", "種苗")],
        "vet": "把親本體況、卵質、孵化與苗期健康放進同一繁殖週期。",
        "formulator": "依親本魚種與產卵階段核對蛋白供給和結構營養。",
        "farmer": "按每批有效受精卵、可售苗量與苗種單價計算收益。",
    },
    "zhangbiaowang": {
        "hook": "利潤不只在增重，也在飼料利用與胴體結構。",
        "value": "2.0", "unit": "FCR 管理目標", "metric": "育肥豬料肉比目標",
        "basis": "以同一育肥批次的總飼料投入（kg）÷ 活重增量（kg）計算；2.0 為目標值。",
        "source": "內部 FCR_benchmark.jpg 指標稿；田間比較數據見 D3 第 10 頁",
        "secondary": [("−74%", "糞篩未消化殘渣"), ("12.45 → 3.21 g", "糞篩對照")],
        "vet": "從糞篩、體況和肢蹄觀察營養利用與結構壓力。",
        "formulator": "同批比較日糧蛋白、採食量與可消化養分損失。",
        "farmer": "以活重增量、飼料投入、背膘與胴體計價核算每頭利潤。",
    },
    "zujinwang": {
        "hook": "同樣吃料，胸肉與出欄規格能多多少？",
        "value": "+15.24%", "unit": "胸肉", "metric": "肉雞胸肉產量比較",
        "basis": "肉雞企業數據。",
        "source": "2026 活力得家禽線簡報 D5・第 10 頁",
        "secondary": [("−2.5–3.2%", "FCR"), ("+3.4–3.9%", "出欄重")],
        "vet": "觀察腿部承載、體況與生長速度的平衡。",
        "formulator": "按白羽與黃羽品系分開核算蛋白利用、FCR 和日糧成本。",
        "farmer": "把胸肉、可售胴體、出欄重與每批飼料投入放進同一本帳，算出年度可售增量。",
    },
    "baomiaowang": {
        "hook": "苗期育成率，決定一整池的收成起點。",
        "value": "60% → 80%", "unit": "育成", "metric": "場域幼蝦育成率對照",
        "basis": "台灣場域幼蝦紀錄；魚類增重與蝦類育成分開閱讀。",
        "source": "2026 活力得水產線簡報 D6・第 13 頁",
        "secondary": [("18% → 12%", "規格 CV"), ("+44.6%", "午仔魚存活")],
        "vet": "把腸道、脫殼、病原壓力和水質放在同一池次檢視。",
        "formulator": "按蝦種、魚種與苗期密度核對蛋白利用和投餌策略。",
        "farmer": "以放苗量、可售尾數、規格與投餌成本計算每池收益。",
    },
}

# 科普片標題與重點（影片檔名、時長、日期一律由影音館目錄帶入）
SCI_NEW = [
    ("sci-v04", "攪拌越快，酶越快死？流場結構決定穩定性", "製程研發・技術壁壘", ["剪切讓酶解摺疊失活", "泰勒渦流：沒有攪拌棒的共組裝"]),
    ("sci-v05", "量產為什麼翻車？放大不是把設備做大", "製程研發・技術壁壘", ["放大不是把設備做大", "溫度・流量・停留時間 三參數鎖住"]),
    ("sci-v06", "同款設備，為何結果不同？", "製程研發・技術壁壘", ["設備買得到，參數窗口買不到", "4–10°C × 30–120 秒"]),
    ("sci-v07", "1 公斤憑什麼贏 25 公斤？", "科普・生物機轉", ["蛋白酶像剪刀，可重複使用", "育肥豬 FCR 2.8 → 2.0"]),
    ("sci-v08-r2", "細菌也當工人？枯草桿菌的蛋白酶", "科普・生物機轉", ["土壤篩選的枯草桿菌", "把蛋白酶分泌到細胞外"]),
    ("sci-v09", "奈米硅其實只是奈米石頭", "製程研發・技術壁壘", ["磨得再細也是石頭：吸收率 < 0.2%", "泰勒渦流＋玻璃態鎖存，扛過 85°C 製粒"]),
    ("sci-v10", "配方成本做高卻反而划算，豬為什麼吃得少、長得快？", "配方決策", ["粗蛋白 17%・粗脂肪 7%・胺基酸拉到上限", "料肉比 2.8 → 2.0"]),
    ("sci-v11", "單體硅最好吸收，為什麼沒人直接賣純的？", "獸醫營養", ["2 mM 飽和紅線・分子隔離罩", "有效濃度 ×125・製粒後釋放率 ≥40%"]),
    ("sci-v12", "飼料配方一點沒改，為什麼加了蛋白酶，肉雞就長得更好？", "配方決策", ["粗蛋白、粗脂肪不變・只加蛋白酶", "料肉比 −2.5–3.2%・胸肉 +15.24%"]),
    ("sci-v13", "牛羊吃得不少，為什麼就是長不上膘？", "獸醫營養", ["蹄病淘汰 3–8%・奶牛減產 10–15%", "蛋白酶 × 游離硅・骨架跟上體重"]),
    ("sci-v16", "小雞出殼時，肚子裡為什麼還帶著便當？", "獸醫營養", ["卵黃便當・開口料交接期", "足斤旺 三段加量 500→1000 克/噸"]),
    ("sci-v17", "同樣是雞蛋，為什麼有的放幾天就不新鮮？", "獸醫營養", ["哈夫單位・蛋清高度・老母雞實測", "殼力旺・兩項都穩住"]),
    ("sci-v18", "一顆蛋殼，為什麼是母雞半夜趕出來的？", "獸醫營養", ["髓質骨夜裡借鈣・開產前四週存滿", "殼力旺・破損率 8.42%→3.96%"]),
    ("sci-v19", "母雞肚子裡的蛋黃在排隊，為什麼有的半路被淘汰？", "獸醫營養", ["卵泡排隊・荷爾蒙指揮鏈", "殼力旺・高峰期延長約 7–10 天"]),
    ("sci-v20", "油加進飼料裡，為什麼有一半又被排了出來？", "獸醫營養", ["剪開油脂・微膠粒小船", "雙酶協同・吸收效率提高 3–5 倍"]),
    ("sci-v21", "斷奶那天，母豬為什麼瘦了一圈？", "獸醫營養", ["母豬料粗脂肪提到 6.5%", "實測仔豬平均體重再提高 5–10%"]),
    ("sci-v22", "蝦沒有膽，油要怎麼消化？", "獸醫營養", ["對蝦幾乎沒有膽汁酸", "植物油替代部分魚油"]),
    ("sci-v24", "一場暴雨，為什麼整池都不吃了？", "獸醫營養", ["應激期存活率提高", "水質負擔變輕、換水減少"]),
    ("sci-v23", "同一包料，為什麼這一批雞特別吃料？", "獸醫營養", ["配方代謝能可下調 50–75 大卡", "料肉比改善、用藥減少"]),
    ("sci-v25", "油加多了，豬為什麼反而更省料？", "獸醫營養", ["粗脂肪提到 7% 也消化得了", "實測料肉比 1.9 左右"]),
    ("sci-v26", "產蛋高峰一過，母雞的肝在扛什麼？", "獸醫營養", ["高峰後肝裡脂肪越積越多", "促進脂肪酸氧化供能"]),
    ("sci-v27", "奶量上去了，乳脂怎麼掉了？", "獸醫營養", ["不飽和脂肪酸壓住纖維分解菌", "小腸吸收長鏈脂肪酸"]),
    ("sci-v30", "蝦自己不會做膽固醇，為什麼還能少加一點？", "獸醫營養", ["蛻殼靠膽固醇合成激素", "膽固醇和卵磷脂減少三成到五成"]),
    ("sci-v28", "鱸魚吃得越好，肝為什麼越花？", "獸醫營養", ["脂蛋白把油運出肝", "肝體比與腸系膜脂肪一起下降"]),
    ("sci-v29", "魚粉換成豆粕，魚的腸子為什麼先發炎？", "獸醫營養", ["抗營養因子撬開腸壁接縫", "拉鍊蛋白重新扣緊"]),
    ("sci-v31", "三文魚的肉，為什麼紅得不均勻？", "獸醫營養", ["天然色素包進超微膠粒", "魚肉紅度更均勻"]),
    ("sci-v33", "蝦吃一顆料要兩小時，營養為什麼先溶掉了？", "獸醫營養", ["泡水幾個小時依然成形", "營養留在料裡"]),
    ("sci-v32", "羅非魚肚子裡的油，是誰多餵的？", "獸醫營養", ["少餵油 多長肉", "腹脂率下降"]),
    ("sci-v34", "脂肪酶和乳化剂，差在打散还是剪开？", "兽医营养", ["水解甘油三酯酯键 · 微胶粒吸收", "打散油滴 vs 剪开油脂"]),
]

# 產品頁三個專業視角配圖
ROLE_IMG = {
    "junzaiwang": ("獸醫師在豬舍檢查母豬蹄部", "豬場主在產房看紀錄，母豬正在哺乳仔豬"),
    "zhangbiaowang": ("獸醫師在育肥豬欄內檢查豬隻肢蹄與體況", "農場主在育肥豬舍走道翻看生產紀錄"),
    "keliwang": ("獸醫師在蛋雞舍檢查蛋雞", "蛋雞場主在雞舍檢查一盤雞蛋"),
    "duoluanzhuang": ("水產獸醫在繁殖場檢查親魚", "魚苗場主在孵化桶旁觀察魚卵"),
    "zujinwang": ("獸醫師在肉雞舍檢查白羽肉雞腿部", "肉雞場主在白羽肉雞舍看紀錄"),
    "baomiaowang": ("水產獸醫在蝦池邊檢查白蝦樣本", "養蝦戶在池邊檢查飼料台吃料情況"),
}


SCI_TITLES = {re.sub(r"-r\d+$", "", s): t for s, t, _, _ in SCI_NEW} | {
    "sci-v01": "同樣叫蛋白酶，為什麼效率差到百億倍？", "sci-v02": "同一台反應器，為什麼每一批都一樣？",
    "sci-v03": "硅不是加了就有用", "sci-mech": "抗營養因子、蛋殼、骨膠原，一次看懂作用機轉"}
SCI_TITLES["sci-v34"] = "脂肪酶和乳化劑，差在打散還是剪開？"
FILM_TITLES = {"p5-v04": "豆粕蛋白被浪費？蛋白酶剪開抗營養因子", "brand-v05": "同樣的料，為什麼隔壁欄賺更多？"}
HANS, HANT = OpenCC("t2s"), OpenCC("s2tw")
# 新版品牌層已上線的頁面（網址, 語言）；其餘頁面審核通過後改成 None＝全部套用。環境變數 BRAND_ALL=1 可先產生全站審核版
BRAND_PAGES: set[tuple[str, str]] | None = {("", "zh")}
if os.environ.get("BRAND_ALL"):
    BRAND_PAGES = None


def branded(rel: str, lang: str) -> bool:
    return BRAND_PAGES is None or (rel, lang) in BRAND_PAGES


def tech_block(rel: str, lang: str, rows: list[dict], copy: dict) -> str:
    """技術對照區：新版頁面用配圖版，其餘沿用表格。zh 的內容同時供繁體與簡體頁使用，由 _write 依頁面挑選。"""
    return f"<!--table-->{ui.compare(rows, copy)}<!--/table--><!--proofs-->{ui.proofs(rows, copy)}<!--/proofs-->"


# 兩岸用詞：左＝繁體頁寫法，右＝簡體頁寫法（轉成簡體字之後替換）
CN_TERMS = [("吴郭鱼", "罗非鱼"), ("奈米", "纳米"), ("机转", "机理"), ("离乳", "断奶"), ("影音馆", "视频馆"), ("影音", "视频"), ("影片", "视频"),
            ("胺基酸", "氨基酸"), ("饲料转换率", "饲料转化率"), ("电宰", "屠宰"), ("鲑鱼", "三文鱼"), ("网路", "网络"),
            ("计画", "计划"), ("资讯", "信息"), ("电子信箱", "电子邮箱"), ("萤幕", "屏幕")]
TW_TERMS = [("遊離", "游離"), ("羅非魚", "吳郭魚"), ("四指馬鲅（午仔魚）", "午仔魚"), ("四指馬鮁（午仔魚）", "午仔魚"), ("三文魚", "鮭魚"), ("納米", "奈米"), ("斷奶重", "離乳重"),
            ("視頻", "影片"), ("裏", "裡"), ("遊不動", "游不動"), ("飼料轉化率", "飼料轉換率")]

CATALOG: dict[str, dict] = {}
STRUCTURE = ("", "technology.html", "lipase.html", "products/", "stories.html", "products/ruminants.html",
             *(f"products/{p[0]}.html" for p in data.PRODUCTS))
PAGE_META: dict[str, dict[str, str]] = {}
NAMES = {p[0]: (p[1], p[2]) for p in data.PRODUCTS}


def to_hans(text: str) -> str:
    text = HANS.convert(text)
    for a, b in CN_TERMS:
        text = text.replace(a, b)
    return text


def film_title(film: dict) -> str:
    title = FILM_TITLES.get(film["id"]) or SCI_TITLES.get(film["id"]) or HANT.convert(film["title_hans"])
    for a, b in TW_TERMS:
        title = title.replace(a, b)
    return title


def films_for(product: str, sci: bool) -> list[dict]:
    rows = [f for f in CATALOG.values() if f["product"] == product and f["id"].startswith("sci-") == sci]
    return sorted(rows, key=lambda f: f["id"], reverse=sci)


def tech_films() -> list[dict]:
    first = ["sci-v02", "sci-v03", "sci-v01"]
    rows = [f for f in CATALOG.values() if f["id"].startswith("sci-") and not f["product"]]
    return sorted(rows, key=lambda f: (first.index(f["id"]) if f["id"] in first else 9, f["id"]))


def reel_films() -> list[dict]:
    """首頁主視覺：每條產品線最新發布的一支；同日發布取編號在前者。"""
    out = []
    for p in ui.PRODUCT_KEYS:
        rows = films_for(p, False)
        newest = max(f["uploaded"][:10] for f in rows)
        out.append(next(f for f in rows if f["uploaded"][:10] == newest))
    return out


def latest_films(skip: set[str], n: int = 8, titled=lambda f: True) -> list[dict]:
    """最新影片列：先各產品線取最新一支，再依日期補滿，避免整排同一物種。"""
    rows = [f for f in sorted(CATALOG.values(), key=lambda f: (f["uploaded"][:10], f["id"]), reverse=True)
            if f["id"] not in skip and not f["id"].startswith("brand") and titled(f)]
    first = {f["product"]: f for f in reversed(rows)}.values()
    chosen = sorted(first, key=lambda f: f["uploaded"][:10], reverse=True)
    return (chosen + [f for f in rows if f not in chosen])[:n]


def asset(name: str) -> str:
    """附內容雜湊，檔案一改瀏覽器就會重抓。"""
    # 換行統一成 LF 再算，Windows 與排程環境才會得到同一個值
    raw = (ROOT / "assets" / name).read_bytes()
    if name.endswith((".css", ".js")):
        raw = raw.replace(b"\r\n", b"\n")
    return f"/assets/{name}?v={hashlib.sha256(raw).hexdigest()[:12]}"


def og_variant(stem: str) -> str:
    f = ROOT / "assets/og" / f"{stem}-1200x630.webp"
    if not f.is_file():
        raise FileNotFoundError(f)
    return f"{SITE}/assets/og/{f.name}"


def url(rel: str, lang: str) -> str:
    return SITE + {"zh": "/", "hans": "/zh-cn/", "en": "/en/"}[lang] + rel


def alternates(rel: str) -> list[tuple[str, str]]:
    """三語互指；中國內地專站只在兩站頁面一對一時互指。"""
    rows = [("zh-Hant", url(rel, "zh")), ("zh-Hant-TW", url(rel, "zh")), ("zh-Hans", url(rel, "hans")), ("en", url(rel, "en"))]
    cn = mm.CN_ROUTE_MAP.get(rel, "")
    if rel == "" or cn:
        rows.append(("zh-Hans-CN", f"{VIDEO}/{cn}"))
    return rows + [("x-default", url(rel, "zh"))]


def lang_switch(rel: str, current: str) -> str:
    items = (("zh", "zh-Hant", "繁", "繁體中文"), ("hans", "zh-Hans", "简", "简体中文"), ("en", "en", "EN", "English"))
    links = "".join(
        f'<a href="{url(rel, k).removeprefix(SITE)}" lang="{code}" hreflang="{code}" aria-label="{name}"{" aria-current=true" if k == current else ""}>{short}</a>'
        for k, code, short, name in items)
    return f'<div class="lang-switch" role="group" aria-label="{"Language" if current == "en" else "語言" if current == "zh" else "语言"}">{links}</div>'


CHROME = {
    "zh": {"nav": (("products/", "產品線"), ("technology.html", "核心技術"), ("lipase.html", "重組脂肪酶"), ("stories.html", "影片")),
           "menu": "選單", "skip": "跳至內容", "home": "活力得®首頁", "brand": "活力得", "sub": "動物營養材料", "navlabel": "主要導覽", "action": ("試算年度增量", "#value"),
           "tag": "重組蛋白酶與活性游離硅的單一複合功能材料", "mark": "活力得® 註冊商標第 36751031 號", "cn": "中國內地專屬站", "products": "產品線", "learn": "了解活力得", "homecrumb": "首頁"},
    "en": {"nav": (("products/", "Product lines"), ("technology.html", "Technology"), ("lipase.html", "Recombinant lipase"), ("stories.html", "Films")),
           "menu": "Menu", "skip": "Skip to content", "home": "Huolide® home", "brand": "Huolide", "sub": "Animal nutrition", "navlabel": "Main", "action": ("Estimate annual gain", "#value"),
           "tag": "One functional material: recombinant protease and bioactive free silicon", "mark": "Huolide® registered trademark No. 36751031", "cn": "Mainland China site", "products": "Product lines", "learn": "About Huolide", "homecrumb": "Home"},
}


def page(rel: str, lang: str, title: str, description: str, body: str, *, og: str = "sow", names: dict | None = None,
         graph: list[dict] | None = None, trail: list[tuple[str, str]] | None = None) -> None:
    """lang='zh' 會同時產出繁體與簡體頁；lang='en' 產出英文頁。"""
    for out_lang in (("zh", "hans") if lang == "zh" else ("en",)):
        _write(rel, lang, out_lang, title, description, body, og, names or {}, graph or [], trail or [])


def _write(rel, lang, out_lang, title, description, body, og, names, graph, trail) -> None:
    c = CHROME[lang]
    conv = to_hans if out_lang == "hans" else (lambda s: s)
    home = url("", out_lang).removeprefix(SITE)
    canonical = url(rel, out_lang)
    code = {"zh": "zh-Hant", "hans": "zh-Hans", "en": "en"}[out_lang]
    html_lang = {"zh": "zh-Hant-TW", "hans": "zh-Hans", "en": "en"}[out_lang]
    locales = {"zh": "zh_TW", "hans": "zh_CN", "en": "en_US"}
    brand = "Huolide®" if lang == "en" else "活力得®"
    localize = lambda h: re.sub(r'(href|data-href|data-base)="/(?!assets/|zh-cn/|en/)', rf'\1="{home}', h) if out_lang == "hans" else h

    crumbs = [(c["homecrumb"], url("", out_lang))] + [(n, url(r, out_lang)) for n, r in trail]
    if rel:
        crumbs.append((re.split(r"[｜|]", title)[0].strip(), canonical))
    nodes = [
        {"@type": "Organization", "@id": SITE + "/#org", "name": brand, "alternateName": "活力得®" if lang == "en" else "Huolide®", "url": SITE + "/", "logo": {"@type": "ImageObject", "url": LOGO}, "email": data.CONTACT_EMAIL, "sameAs": [VIDEO + "/"]},
        {"@type": "WebSite", "@id": url("", out_lang) + "#site", "name": brand, "url": url("", out_lang), "inLanguage": code, "publisher": {"@id": SITE + "/#org"}},
        {"@type": "WebPage", "@id": canonical + "#page", "name": title, "url": canonical, "description": description, "inLanguage": code,
         "isPartOf": {"@id": url("", out_lang) + "#site"}, "primaryImageOfPage": og_variant(og), "breadcrumb": {"@id": canonical + "#crumbs"}},
        {"@type": "BreadcrumbList", "@id": canonical + "#crumbs", "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": u} for i, (n, u) in enumerate(crumbs, 1)]},
        *graph]
    schema = conv(json.dumps({"@context": "https://schema.org", "@graph": nodes}, ensure_ascii=False)).replace("</", "<\\/")
    nav = "".join(f'<li><a href="{home}{r}"{" aria-current=page" if r == rel else ""}>{conv(n)}</a></li>' for r, n in c["nav"])
    plinks = "".join(f'<li><a href="{home}products/{s}.html">{conv(names.get(s, n[0]))}</a></li>' for s, n in NAMES.items())
    crumb_html = ""
    if rel:
        crumb_html = f'<nav class="crumbs wrap" aria-label="{"Breadcrumb" if lang == "en" else conv("所在位置")}"><ol>' + "".join(
            f'<li><a href="{u.removeprefix(SITE)}">{conv(escape(n))}</a></li>' if i < len(crumbs) - 1 else f'<li aria-current="page">{conv(escape(n))}</li>' for i, (n, u) in enumerate(crumbs)) + "</ol></nav>"
    suggest = ""
    if out_lang == "zh":
        suggest = (f'<div class="suggest" id="suggest" hidden><a data-for="zh-hans" lang="zh-Hans" href="{url(rel, "hans").removeprefix(SITE)}">切换到简体中文</a>'
                   f'<a data-for="en" lang="en" href="{url(rel, "en").removeprefix(SITE)}">View this page in English</a><button type="button" aria-label="關閉語言提示">×</button></div>')
    js = "site.hans.js" if out_lang == "hans" else "site.js"
    new = branded(rel, out_lang)
    drop = "table" if new else "proofs"
    body = re.sub(rf"<!--{drop}-->.*?<!--/{drop}-->", "", body, flags=re.S)
    body = re.sub(r"<!--/?(?:table|proofs)-->", "", body)
    if new:
        body = re.sub(r">([^<]*)10⁷–10¹⁰×", lambda m: f">{m[1]}{ui.KAT}", body)
    font = "sc" if out_lang == "hans" else "tc"
    brand_css = f'<link rel="preload" href="/assets/brand/hld-{font}.woff2" as="font" type="font/woff2" crossorigin>\n<link rel="stylesheet" href="{asset("brand/brand.css")}">\n' if new else ""
    action = c["action"][1] if rel == "" else home + c["action"][1]
    html = (
        f'<!doctype html>\n<html lang="{html_lang}">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        f'<title>{conv(escape(title))}</title>\n<meta name="description" content="{conv(ui.q(description))}">\n'
        f'<meta name="robots" content="index,follow,max-image-preview:large,max-video-preview:-1">\n<meta name="referrer" content="same-origin">\n<meta name="theme-color" content="#08191f">\n'
        f'<link rel="canonical" href="{canonical}">\n' + "".join(f'<link rel="alternate" hreflang="{h}" href="{u}">\n' for h, u in alternates(rel)) +
        f'<meta property="og:type" content="website">\n<meta property="og:locale" content="{locales[out_lang]}">\n' + "".join(f'<meta property="og:locale:alternate" content="{v}">\n' for k, v in locales.items() if k != out_lang) +
        f'<meta property="og:site_name" content="{brand}">\n<meta property="og:title" content="{conv(ui.q(title))}">\n<meta property="og:description" content="{conv(ui.q(description))}">\n'
        f'<meta property="og:url" content="{canonical}">\n<meta property="og:image" content="{og_variant(og)}">\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
        f'<meta property="og:image:alt" content="{conv(ui.q(re.split("[｜|]", title)[0].strip()))}">\n<meta name="twitter:card" content="summary_large_image">\n'
        f'<link rel="icon" type="image/webp" href="/assets/logo-192.webp">\n<link rel="apple-touch-icon" href="/assets/huolide-36751031.png">\n'
        f'<link rel="preconnect" href="{MEDIA}">\n<link rel="stylesheet" href="{asset("site.css")}">\n{brand_css}'
        f'<script src="{asset("protect.js")}" defer></script>\n<script src="{asset("responsive-video.js")}" defer></script>\n<script src="{asset(js)}" defer></script>\n'
        f'{mm.SPECULATION_RULES}\n<script type="application/ld+json">{schema}</script>\n</head>\n<body>\n'
        f'<a class="skip" href="#main">{conv(c["skip"])}</a>\n{suggest}'
        f'<header class="site-header"><div class="bar"><a class="brand" href="{home}" aria-label="{conv(c["home"])}"><img src="/assets/logo-192.webp" alt="" width="192" height="161"><span><b>{c["brand"]}<sup>®</sup></b><small>{conv(c["sub"])}</small></span></a>'
        f'<nav class="site-nav" aria-label="{conv(c["navlabel"])}"><button type="button" class="menu-button" popovertarget="site-menu">{conv(c["menu"])}</button><ul id="site-menu" popover>{nav}</ul></nav>'
        f'{lang_switch(rel, out_lang)}<a class="header-action" href="{action}">{conv(c["action"][0])}</a></div></header>\n'
        f'<main id="main">{crumb_html}{localize(conv(ui.clean(body)))}</main>\n'
        f'<footer><div class="wrap foot"><div class="foot-brand"><img src="/assets/logo-192.webp" alt="" width="192" height="161" loading="lazy"><p><strong>{c["brand"]}<sup>®</sup></strong>{conv(c["tag"])}<a class="foot-mail" href="mailto:{data.CONTACT_EMAIL}">{data.CONTACT_EMAIL}</a></p></div>'
        f'<div><h2>{conv(c["products"])}</h2><ul>{plinks}</ul></div><div><h2>{conv(c["learn"])}</h2><ul>{nav}<li><a href="{VIDEO}/" hreflang="zh-Hans-CN" rel="noopener">{conv(c["cn"])}</a></li></ul></div></div>'
        f'<div class="wrap foot-end"><span>{conv(c["mark"])}</span>{lang_switch(rel, out_lang)}</div></footer>\n</body>\n</html>\n')
    out = ROOT / {"zh": "", "hans": "zh-cn", "en": "en"}[out_lang] / (rel + "index.html" if rel == "" or rel.endswith("/") else rel)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8", newline="\n")
    main = re.search(r'<main id="main">(.*?)</main>', html, re.S).group(1)
    PAGE_META[url(rel, out_lang)] = {"key": hashlib.sha256(re.sub(r"\?v=\w+", "", main).encode()).hexdigest()[:16], "rel": rel}


def pane_img(name: str, alt: str, group: tuple = ()) -> str:
    """同一排配圖全部到齊才放。"""
    if not all((ROOT / "assets/img" / f"{n}.webp").is_file() for n in (group or (name,))):
        return ""
    return f'<img src="{asset(f"img/{name}.webp")}" alt="{ui.q(alt)}" width="1200" height="800" loading="lazy" decoding="async">'


def pane_video(name: str, label: str) -> str:
    return (f'<div class="stage molecule"><img src="{asset(f"img/{name}.jpg")}" alt="{ui.q(label)}" width="480" height="300" loading="lazy">'
            f'<video class="motion-preview" data-preview="{asset(f"img/{name}.mp4")}" muted loop playsinline preload="none" width="480" height="300" aria-hidden="true" tabindex="-1"></video></div>')


def head(h2: str, link: tuple[str, str] | None = None, note: str = "") -> str:
    a = f'<a class="text-link" href="{link[1]}">{escape(link[0])}</a>' if link else ""
    p = f"<p>{escape(note)}</p>" if note else ""
    return f'<div class="section-head"><div><h2>{h2}</h2>{p}</div>{a}</div>'


def inner_hero(h1: str, lead: str, media: str, actions: str = "") -> str:
    act = f'<div class="actions">{actions}</div>' if actions else ""
    return f'<section class="inner-hero"><div class="wrap split"><div><h1>{h1}</h1><p class="lead">{lead}</p>{act}</div>{media}</div></section>'


def scene(n: int | str) -> str:
    return f"/assets/scenes/{f'p{n}' if isinstance(n, int) else n}-hero-1280.webp"


def product_card(slug: str, lang: str, name: str, audience: str, hook: str, value: str, metric: str, secondary: list[tuple[str, str]]) -> str:
    img = scene(ui.PRODUCT_KEYS.index(slug) + 1)
    film = films_for(slug, False)[0]
    base = "/en/" if lang == "en" else "/"
    dl = "".join(f'<div><dt>{escape(k)}</dt><dd class="num">{escape(v)}</dd></div>' for v, k in secondary)
    return (f'<a class="product-card" href="{base}products/{slug}.html"><div class="stage"><img src="{img.replace("1280", "800")}" srcset="{img.replace("1280", "800")} 800w, {img} 1280w" sizes="(min-width:1000px) 32vw, (min-width:640px) 50vw, 100vw" alt="{ui.q(audience)}" width="800" height="450" loading="lazy" decoding="async">'
            f'<video data-hover="{film["preview"]}" data-clip="5.8" muted loop playsinline preload="none" aria-hidden="true" tabindex="-1"></video></div>'
            f'<div class="product-copy"><h3>{escape(name)}<small>{escape(audience)}</small></h3><p>{escape(hook)}</p>'
            f'<p class="product-value"><strong class="num">{escape(value)}</strong><span>{escape(metric)}</span></p><dl>{dl}</dl></div></a>')


class VisibleImages(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.paths: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "img" and a.get("src"):
            self.paths.append(a["src"])
        if tag == "video" and a.get("poster"):
            self.paths.append(a["poster"])
        if a.get("style"):
            self.paths.extend(re.findall(r"background-image:url\('([^']+)'\)", a["style"]))


def verify_unique_visible_images() -> None:
    for u in PAGE_META:
        path = ROOT / (u.removeprefix(SITE + "/") + ("index.html" if u.endswith("/") else ""))
        parser = VisibleImages()
        parser.feed(path.read_text(encoding="utf-8"))
        duplicate = {k: n for k, n in Counter(x for x in parser.paths if "logo" not in x).items() if n > 1}
        if duplicate:
            raise ValueError(f"同頁重複圖片 {u}: {duplicate}")
    print(f"DEDUP PASS pages={len(PAGE_META)}")


COMPARE_ZH = [
    {"title": "製程剪切變異", "note": "剪力均勻，酶的構象才完整，批次之間活性不會大起大落。", "ours": "<5%", "ours_label": "連續流泰勒渦流反應器", "other": ">40%", "other_label": "傳統攪拌釜批次製程"},
    {"title": "蛋白水解催化", "note": "針對豆粕等植物蛋白的抗營養因子，快速切成可吸收的小肽。", "ours": "10⁷–10¹⁰×", "ours_label": "Ser-His-Asp 三聯體蛋白酶", "other": "1×", "other_label": "無酶催化的自然水解"},
    {"title": "可利用單體硅", "note": "支持膠原交聯與骨、蹄、蛋殼、蝦殼礦化。", "ours": "≥80%", "ours_label": "活性游離單體硅", "other": "難吸收", "other_label": "無機硅、聚合態硅易聚合"},
    {"title": "HPLC 批間差", "note": "每批依層析指紋放行，配方師算得準。", "ours": "2.3%", "ours_label": "逐批檢驗放行", "other": "難追蹤", "other_label": "一般複合添加劑"},
]
COMPARE_COPY = {"h2": "同樣叫添加劑，<br>差在製程和分子。", "cols": ("比較項目", "活力得®", "傳統做法"), "link": ("看反應器與製程", "/technology.html"),
                "alts": ("連續流泰勒渦流反應器內的渦流", "蛋白酶分子，催化中心以琥珀色標示", "緻密的骨小梁結構", "高效液相層析圖譜")}
CALC_ZH = {"h2": "輸入飼養規模，<br>算出一年多賣多少。", "p": "用田間數據換算：拉動規模與單價，立即看到年度可售增量。", "species_label": "選擇養殖物種", "currency_label": "顯示幣別",
           "species": [("layer", "蛋雞"), ("broiler", "肉雞"), ("shrimp", "養殖蝦"), ("pig", "育肥豬"), ("sow", "母豬")], "currency": [("TWD", "新台幣"), ("USD", "美元")],
           "scale": "飼養規模", "out": "年度可售增量估計", "prefill": "帶入需求單"}
ROLE_PHOTO = {"farmer": ("rt_farmer_zhangbiaowang", "農場主在育肥豬舍走道翻看生產紀錄"), "formulator": ("rt_formulator", "配方師在飼料廠辦公室電腦前調整配方"), "vet": ("rt_vet_junzaiwang", "獸醫師在豬舍檢查母豬蹄部")}


def roles_section() -> str:
    tabs, panels = "", ""
    for i, r in enumerate(mm.ROLE_VIEWS):
        tabs += f'<button type="button" role="tab" id="tab-{r["id"]}" aria-selected="{"true" if i == 0 else "false"}" aria-controls="panel-{r["id"]}">{escape(r["label"])}</button>'
        cards = "".join(f'<li><a href="{h}"><span>{escape(k)}</span><strong class="num">{escape(v)}</strong><p>{escape(d)}</p></a></li>' for k, v, d, h in r["cards"])
        panels += (f'<div role="tabpanel" id="panel-{r["id"]}" aria-labelledby="tab-{r["id"]}" class="role-panel"{"" if i == 0 else " hidden"}>{pane_img(*ROLE_PHOTO[r["id"]])}'
                   f'<div><h3>{escape(r["headline"])}</h3><ul class="role-facts">{cards}</ul><a class="text-link" href="{r["cta_href"]}">{escape(r["cta_text"])}</a></div></div>')
    return f'<section class="roles wrap" id="roles"><div class="section-head"><h2>同一份數據，<br>三種看法。</h2><div class="tabs" role="tablist" aria-label="專業角色">{tabs}</div></div>{panels}</section>'


def request_section() -> str:
    """需求單：在瀏覽器內整理成文字供複製；寄信鈕會開啟訪客自己的郵件程式，收件人為 site_data.CONTACT_EMAIL。"""
    mail = data.CONTACT_EMAIL
    send = f'<button type="submit" class="button solid" data-mail="{ui.q(mail)}">用電子郵件寄出</button>'
    return (f'<section class="request" id="consult"><div class="wrap split"><div><h2>把場裡的條件<br>整理成一張需求單。</h2><p class="lead">填好物種、規模和想改善的指標，寄到 <a class="text-link" href="mailto:{mail}">{mail}</a>，技術顧問就能直接回覆添加比例與追蹤方式。</p></div>'
            f'<form id="request-form" novalidate><label for="r-org">牧場或飼料廠</label><input id="r-org" name="org" autocomplete="organization" required>'
            f'<label for="r-species">物種與規模</label><input id="r-species" name="species" required placeholder="例如：蛋雞 50,000 羽">'
            f'<label for="r-goal">想改善的指標</label><textarea id="r-goal" name="goal" rows="3" required placeholder="例如：破損率、料肉比、離乳重"></textarea>'
            f'<div class="actions">{send}<button type="button" class="button outline" id="request-copy">複製需求單</button></div><p id="request-status" role="status"></p></form></div></section>')


def market_taxonomy() -> str:
    P = "/products/"
    groups = [("pig", "豬", [("仔豬、保育豬", "junzaiwang"), ("哺乳母豬", "junzaiwang"), ("育肥豬", "zhangbiaowang"), ("種公豬", None)]),
              ("poultry", "家禽", [("白羽肉雞", "zujinwang"), ("黃羽肉雞", "zujinwang"), ("蛋雞", "keliwang"), ("三黃雞", None), ("土雞", None), ("種雞", None), ("鴨", None), ("鵝", None)]),
              ("aquaculture", "水產", [("淡水魚", "baomiaowang"), ("海水魚", "baomiaowang"), ("養殖蝦", "baomiaowang"), ("親魚與種苗", "duoluanzhuang"), ("養殖蟹", None), ("養殖貝類", None)]),
              ("ruminant", "牛羊", [("奶牛", "ruminants"), ("肉牛", "ruminants"), ("綿羊、肉羊", "ruminants"), ("奶山羊", "ruminants")])]
    cards = "".join(f'<div id="{i}"><h3>{h}</h3><ul>' + "".join(f'<li><a href="{P}{s}.html">{n}</a></li>' if s else f"<li>{n}</li>" for n, s in items) + "</ul></div>" for i, h, items in groups)
    return f'<section class="taxonomy"><div class="wrap">{head("依物種找產品")}<div class="taxonomy-grid">{cards}</div></div></section>'


def product_dossier(slug: str, name: str) -> str:
    d = mm.PRODUCT_DOSSIER[slug]
    heads = ("物種與階段", "基礎日糧", "對照組", "使用活力得®", "紀錄來源")
    rows = "".join("<tr>" + "".join(f'<td data-label="{h}"{" class=ours" if i == 3 else ""}>{escape(v)}</td>' for i, (h, v) in enumerate(zip(heads, row))) + "</tr>" for row in d["table_rows"])
    film = CATALOG[mech_id(slug)]
    src, _, _ = ui.card_image(film)
    media = ui.stage(film, film_title(film), src, "zh", lcp=False)
    return (f'<section class="wrap block" id="dossier">{head("田間對照", None, d["summary"])}<table class="trial"><thead><tr>{"".join(f"<th scope=col>{h}</th>" for h in heads)}</tr></thead><tbody>{rows}</tbody></table></section>'
            f'<section class="mechanism"><div class="wrap split">{media}<div><h2>{escape(d["mech_title"])}</h2><p>{escape(d["mech_desc"])}</p></div></div></section>')


def faq(slug: str) -> str:
    items = "".join(f'<details name="faq"><summary>{escape(q)}</summary><p>{escape(a)}</p></details>' for q, a in mm.PRODUCT_DOSSIER[slug]["faqs"])
    return f'<section class="faq wrap split" id="faq"><h2>配方師與場長<br>常問的問題</h2><div>{items}</div></section>'


def number_story(value: str, unit: str, metric: str, basis: str, secondary: list[tuple[str, str]]) -> str:
    side = "".join(f'<li><strong class="num">{escape(n)}</strong><span>{escape(t)}</span></li>' for n, t in secondary)
    return (f'<section class="numbers" id="numbers"><div class="wrap"><div><strong class="num">{escape(value)}</strong><p><b>{escape(metric)}（{escape(unit)}）</b>{escape(basis)}</p></div><ul>{side}</ul></div></section>')


def mech_id(slug: str) -> str:
    return re.sub(r"-r\d+$", "", mm.PRODUCT_DOSSIER[slug]["mech_video"][0])


def walls(product: str, lang: str, title, h_product: str, h_sci: str, more: str, skip: str = "") -> str:
    out = ""
    for sci, h in ((False, h_product), (True, h_sci)):
        cards = [ui.film_card(f, title(f), lang) for f in films_for(product, sci) if title(f) and f["id"] != skip]
        if cards:
            out += f'<section class="wrap block">{head(h, (more, f"{VIDEO}/p/{product}/") if not sci else None)}{ui.wall(cards)}</section>'
    return out


def neighbours(slug: str, lang: str, names: dict[str, str]) -> str:
    keys = list(ui.PRODUCT_KEYS); i = keys.index(slug)
    base = "/en/products/" if lang == "en" else "/products/"
    a, b = keys[i - 1], keys[(i + 1) % len(keys)]
    prev, nxt = ("Previous", "Next") if lang == "en" else ("上一個產品", "下一個產品")
    return f'<nav class="neighbours wrap" aria-label="{"Product lines" if lang == "en" else "產品線"}"><a href="{base}{a}.html" rel="prev"><small>{prev}</small>{escape(names[a])}</a><a href="{base}{b}.html" rel="next"><small>{nxt}</small>{escape(names[b])}</a></nav>'


PRODUCT_DESC = {
    "junzaiwang": "均仔旺為母豬與仔豬設計：PSY 由 21–22 提升到 28 以上，離乳重超過 10 公斤，斷奶 24–48 小時發情。看田間對照、作用機轉影片與添加問答。",
    "keliwang": "殼力旺為蛋雞設計：蛋殼厚度 +12–15%，破損率由 8.42% 降到 3.96%，產蛋率 +2.8%。看田間對照、蛋殼礦化影片與添加問答。",
    "duoluanzhuang": "多卵壯為水產親本與種苗設計：受精率目標 85% 以上，卵徑均勻、苗期活力提升。看繁育場對照、親魚營養影片與投餵時機問答。",
    "zhangbiaowang": "長膘旺為育肥豬設計：料肉比目標 2.0，糞篩未消化殘渣減少 74%，背膘減少 11.1 mm。看育肥對照、豆粕水解影片與添加問答。",
    "zujinwang": "足斤旺為肉雞設計：胸肉產量 +15.24%，出欄體重 +3.4–3.9%，料肉比改善 2.5–3.2%。看電宰實測、作用機轉影片與添加問答。",
    "baomiaowang": "保苗旺為魚蝦苗期設計：幼蝦育成率由 60% 提升到 80%，規格變異係數由 18% 降到 12%。看養殖池對照、脫殼礦化影片與添加問答。",
}


def build(offline: bool = False) -> None:
    CATALOG.update(media_catalog.load(update=not offline))
    (ROOT / "assets/site.hans.js").write_text(to_hans((ROOT / "assets/site.js").read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    brand = CATALOG["brand-v05"]
    cards = "".join(product_card(s, "zh", NAMES[s][0], NAMES[s][1], PRODUCT_STORIES[s]["hook"], PRODUCT_STORIES[s]["value"], PRODUCT_STORIES[s]["metric"], PRODUCT_STORIES[s]["secondary"]) for s in ui.PRODUCT_KEYS)

    # 首頁
    reel = [{"film": f, "title": film_title(f), "name": NAMES[f["product"]][0], "audience": NAMES[f["product"]][1], "img": ui.card_image(f)[0], "href": f"/products/{f['product']}.html"} for f in reel_films()]
    latest = latest_films({r["film"]["id"] for r in reel})
    home = ui.hero(reel, brand, {
        "h1": "同一批料，<br>利潤差在哪？", "lead": "活力得®把重組蛋白酶與活性游離硅做成單一動物營養材料，讓吃進去的飼料，變成賣得出去的肉、蛋和苗。",
        "brand_title": FILM_TITLES["brand-v05"], "brand_btn": "看品牌影片", "second": ("試算年度增量", "#value"),
        "metrics": [("21–22 → >28", "母豬 PSY，每年每頭斷奶仔豬"), ("8.42% → 3.96%", "蛋殼破損率"), ("+15.24%", "肉雞胸肉產量"), ("60% → 80%", "幼蝦育成率")]}, "zh")
    home += f'<section class="wrap block">{head("對準現場問題的<br>六條產品線", ("依物種找產品", "/products/"))}<div class="product-grid">{cards}</div></section>'
    home += f'<section class="latest"><div class="wrap">{head("最新影片", ("看全部影片", "/stories.html"))}</div>{ui.rail([ui.film_card(f, film_title(f), "zh", NAMES[f["product"]][0] if f["product"] else "技術") for f in latest], "最新影片")}</section>'
    home += tech_block("", "zh", COMPARE_ZH, COMPARE_COPY) + roles_section() + ui.calculator(CALC_ZH, "TWD", "/") + request_section()
    page("", "zh", "活力得®動物營養材料｜重組蛋白酶與活性游離硅，豬禽水產飼料添加劑", "活力得®以重組蛋白酶與活性游離硅，改善母豬 PSY、蛋殼破損率、肉雞胸肉與蝦苗育成率。看六條產品線的田間數據與影片，並試算年度可售增量。", home, og="sow",
         graph=[ui.video_node(brand, "活力得®品牌影片｜" + FILM_TITLES["brand-v05"], "重組蛋白酶與活性游離硅如何把飼料轉成可售產出。", "zh")])

    # 核心技術
    tf = tech_films()
    first = tf[0]
    tech = inner_hero("蛋白質利用，<br>連接結構營養。", "重組 C 系絲氨酸蛋白酶負責把蛋白質切成可吸收的小肽，活性游離硅支持骨、蹄、殼的結構。兩者做在同一個材料裡。", ui.stage(first, film_title(first), scene("science"), "zh"))
    tech += (f'<section class="wrap block pair"><article>{pane_video("triad", "Ser-His-Asp 三聯體蛋白酶的立體結構")}<h2>重組蛋白酶</h2><p>絲氨酸蛋白酶以 Ser–His–Asp 催化三聯體參與蛋白水解，對應小肽與胺基酸供給。</p></article>'
             f'<article>{pane_video("silicon", "有機游離單體硅與螺旋骨架")}<h2>活性游離硅</h2><p>游離硅相關組分連接膠原基質、骨礦化與殼部結構，與蛋白利用放在同一材料軸心。</p></article></section>')
    tech += tech_block("technology.html", "zh", COMPARE_ZH, {**COMPARE_COPY, "link": None})
    tech += (f'<section class="wrap block">{head("把製程和作用路徑<br>看清楚")}{ui.wall([ui.film_card(f, film_title(f), "zh") for f in tf[1:]])}</section>'
             f'<section class="banner"><div class="wrap"><h2>再加上重組脂肪酶，<br>雙酶協同 1+1≫2。</h2><a class="button solid" href="/lipase.html">看各物種的應用與效益</a></div></section>')
    page("technology.html", "zh", "核心技術｜重組蛋白酶、活性游離硅與連續流製程｜活力得®", "活力得®核心技術：Ser-His-Asp 三聯體蛋白酶、80% 以上可利用單體硅、剪切變異小於 5% 的連續流反應器，HPLC 批間差 2.3%。附製程與作用機轉影片。", tech, og="sow",
         graph=[ui.video_node(first, film_title(first), "活力得®連續流反應器與批次一致性。", "zh")])

    # 重組脂肪酶；口徑 SSOT＝ops/dmweb/src/brief_07_lipase_newmaterial.md
    lip_stats = "".join(f'<div><strong>{escape(n)}</strong><span>{escape(t)}</span></div>' for n, t in data.LIPASE_STATS)
    lip_mech = "".join(f'<article><strong>{escape(h)}</strong><p>{escape(t)}</p></article>' for h, t in data.LIPASE_MECH)
    lip_species = "".join(
        f'<article><span>{escape(sp)}</span><h3>{escape(hook)}</h3><dl><dt>現場問題</dt><dd>{escape(pain)}</dd><dt>作用機轉</dt><dd>{escape(mech)}</dd><dt>經營效益</dt><dd><b>{escape(roi)}</b></dd></dl><a class="text-link" href="{link}">對應產品線</a></article>'
        for sp, hook, pain, mech, roi, link in data.LIPASE_SPECIES)
    lip_views = "".join(f'<article><strong>{escape(r)}</strong><p>{escape(t)}</p></article>' for r, t in data.LIPASE_VIEWS)
    lf = CATALOG["sci-v20"]
    lipase = inner_hero("油加了，<br>吸收了嗎？", "高能日糧加了大把油脂，母豬照樣掉膘、蝦照樣肝胰腺發白、雞照樣吃料不長肉。枯草菌源重組脂肪酶與重組蛋白酶雙酶協同：一個替油脂打開吸收通道，一個讓營養真正進到體內。",
                        ui.stage(lf, film_title(lf), ui.card_image(lf)[0], "zh"), '<a class="button solid" href="#synergy">看 1+1≫2 機轉</a><a class="button outline" href="#species">依物種看應用</a>')
    lipase += f'''<section class="number-story wrap" id="synergy"><div class="number-big"><strong>1+1≫2</strong><span>不是兩種酶相加，是一個幫另一個進門</span><p>脂肪酶把油脂水解成脂肪酸並聚成微膠粒，蛋白酶系的活性組分搭上同一條吸收通道。單用吸收不到一成的部分，被帶進了體內。</p></div><div class="number-side"><h2>數字背後，<br>是可重算的配方帳。</h2>{lip_stats}</div></section><section class="field-section wrap"><div><h2>從腸道水相，<br>到肝臟與黏膜。</h2></div><div class="field-grid">{lip_mech}</div></section><section class="lip-species wrap" id="species"><div class="section-head"><h2>每一個物種，<br>都卡在同一口油。</h2></div><div class="lip-grid">{lip_species}</div></section><section class="field-section wrap"><div><h2>同一組雙酶，<br>對應三種決策。</h2></div><div class="field-grid">{lip_views}</div></section><section class="value-section" id="value"><div class="wrap"><div class="value-intro"><h2>油吃得進去，<br>就是看得見的利潤。</h2><p>高能路線看 FCR 與仔豬體重，省油路線看每噸省下的油；金額依當日油價自行換算，添加建議由技術服務依配方提供。</p></div><div class="value-grid"><a href="/products/zhangbiaowang.html"><span>育肥豬 / 高能日糧</span><strong>FCR ≈1.9</strong><p>粗脂肪 3.5–4% 提到 7%，熱能轉成增重（田間實測）。</p></a><a href="/products/junzaiwang.html"><span>母豬 → 仔豬 / 泌乳料</span><strong>+5–10%</strong><p>母豬料粗脂肪 6.5%，仔豬平均體重再提高（田間實測）。</p></a><a href="/products/baomiaowang.html"><span>白蝦 / 油脂來源</span><strong>植物油</strong><p>替代部分高價魚油，肝胰腺飽滿、存活率提高。</p></a></div></div></section>'''
    page("lipase.html", "zh", "枯草菌源重組脂肪酶｜雙酶協同 1+1≫2｜活力得®", "活力得®枯草菌源重組脂肪酶與重組蛋白酶雙酶協同：育肥豬粗脂肪提到 7%、FCR 約 1.9，母豬保背膘，白蝦可用植物油替代部分魚油。依物種看機轉與效益。", lipase, og="sow",
         graph=[ui.video_node(lf, film_title(lf), "脂肪酶水解油脂並聚成微膠粒的吸收路徑。", "zh")])

    # 產品線
    listing = (f'<section class="page-title wrap"><h1>六條產品線，對應六本生產帳。</h1><p class="lead">先找物種，再看 PSY、料肉比、蛋殼、胸肉與育成率。每條產品線都附田間對照和影片。</p></section>'
               f'<section class="wrap block tight"><div class="product-grid">{cards}</div></section>{market_taxonomy()}')
    page("products/", "zh", "產品線｜母豬、蛋雞、育肥豬、肉雞、魚蝦飼料添加劑｜活力得®", "活力得®六條產品線：均仔旺（母豬仔豬）、殼力旺（蛋雞）、多卵壯（水產親本）、長膘旺（育肥豬）、足斤旺（肉雞）、保苗旺（魚蝦苗期），依物種比較田間數據。", listing, og="cattle",
         graph=[{"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i, "name": NAMES[s][0], "url": url(f"products/{s}.html", "zh")} for i, s in enumerate(ui.PRODUCT_KEYS, 1)]}])

    trail = [("產品線", "products/")]
    rf = CATALOG["sci-v13"]
    rum = inner_hero("牛羊營養，<br>從採食到出欄。", "肉牛肉羊看育肥，奶牛奶羊看泌乳，日糧、體況與收益各有算法。重組蛋白酶與活性游離硅，同時照顧蛋白利用、蹄部與骨架。", ui.stage(rf, film_title(rf), ui.card_image(rf)[0], "zh"), '<a class="button solid" href="/products/">看全部產品線</a>')
    rum += (f'<section class="wrap block pair"><article>{pane_img("rt_meat", "肉牛育肥場牛舍內，肉牛在飼槽前採食")}<h2>肉牛、肉羊</h2><p>按同物種和育肥階段追蹤採食、日增重、終重、料肉比、肢蹄與出欄價格。</p></article>'
            f'<article>{pane_img("rt_dairy", "奶牛場牛舍內，荷斯坦奶牛在飼槽前採食")}<h2>奶牛、奶山羊</h2><p>將泌乳量、乳成分、體況、採食與肢蹄紀錄分開閱讀，不套用肉用動物的數值。</p></article></section>')
    page("products/ruminants.html", "zh", "牛羊與反芻動物營養｜育肥、泌乳與肢蹄｜活力得®", "活力得®用於肉牛、肉羊、奶牛與奶山羊：依育肥或泌乳型態追蹤採食、日增重、乳成分與肢蹄表現，並看牛羊長膘的營養影片。", rum, og="cattle", trail=trail,
         graph=[ui.video_node(rf, film_title(rf), "牛羊採食、骨架與增重的營養關係。", "zh")])

    zh_names = {s: n[0] for s, n in NAMES.items()}
    for i, slug in enumerate(ui.PRODUCT_KEYS, 1):
        name, audience = NAMES[slug]
        s = PRODUCT_STORIES[slug]
        lead = films_for(slug, False)[0]
        group = (f"rt_vet_{slug}", "rt_formulator", f"rt_farmer_{slug}")
        views = "".join(f'<article>{pane_img(img, alt, group)}<h3>{role}</h3><p>{escape(text)}</p></article>' for img, alt, role, text in (
            (group[0], ROLE_IMG[slug][0], "獸醫師", s["vet"]), (group[1], "配方師在飼料廠辦公室電腦前調整配方", "配方師", s["formulator"]), (group[2], ROLE_IMG[slug][1], "農場主", s["farmer"])))
        focus = "".join(f"<div><dt>{escape(a)}</dt><dd>{escape(b)}</dd></div>" for a, b in data.FIELD_FOCUS[slug])
        body = inner_hero(f'<small>{escape(audience)}</small>{escape(name)}', escape(s["hook"]), ui.stage(lead, film_title(lead), scene(i), "zh"), '<a class="button solid" href="#dossier">看田間對照</a><a class="button outline" href="#faq">常見問題</a>')
        body += number_story(s["value"], s["unit"], s["metric"], s["basis"], s["secondary"]) + product_dossier(slug, name)
        body += f'<section class="wrap block">{head("三種專業，各看什麼")}<div class="views">{views}</div></section>'
        body += walls(slug, "zh", film_title, f"{name}影片", "科普影片", "影音館完整頁面", mech_id(slug))
        body += f'<section class="record"><div class="wrap split"><h2>同一批次，<br>記這三件事。</h2><dl>{focus}</dl></div></section>' + faq(slug) + neighbours(slug, "zh", zh_names)
        page(f"products/{slug}.html", "zh", f"{name}｜{audience}飼料添加劑，田間數據與影片｜活力得®", PRODUCT_DESC[slug], body, og=f"p{i}", trail=trail, graph=[
            ui.video_node(lead, f"{name}｜{film_title(lead)}", s["hook"], "zh"),
            {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in mm.PRODUCT_DOSSIER[slug]["faqs"]]}])

    # 影片
    jump = "".join(f'<li><a href="#{s}">{NAMES[s][0]}<small>{NAMES[s][1]}</small></a></li>' for s in ui.PRODUCT_KEYS) + '<li><a href="#tech">技術<small>製程與機轉</small></a></li>'
    lib = "".join(f'<section class="wrap block" id="{s}">{head(f"{NAMES[s][0]}<small>{NAMES[s][1]}</small>", ("產品數據", f"/products/{s}.html"))}{ui.wall([ui.film_card(f, film_title(f), "zh") for f in films_for(s, False) + films_for(s, True)])}</section>' for s in ui.PRODUCT_KEYS)
    lib += f'<section class="wrap block" id="tech">{head("技術<small>製程與機轉</small>", ("核心技術", "/technology.html"))}{ui.wall([ui.film_card(f, film_title(f), "zh") for f in tf])}</section>'
    count = len(CATALOG) - 1
    page("stories.html", "zh", f"影片｜{count} 支豬禽水產營養與技術短片｜活力得®", f"活力得®影片庫共 {count} 支：母豬仔豬、蛋雞、育肥豬、肉雞、魚蝦與製程技術，每支約 30 秒，從現場問題講到作用機轉。",
         f'<section class="page-title wrap"><h1>一支 30 秒，看懂一個現場問題。</h1><ul class="jump">{jump}</ul></section>{lib}', og="sow")

    for old, destination in data.OLD_ROUTES.items():
        target = f"{SITE}/{destination}"
        dest = ROOT / old
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(f'<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="robots" content="noindex,follow"><meta http-equiv="refresh" content="0;url={target}"><link rel="canonical" href="{target}"><title>頁面已移至活力得®新站</title></head><body><a href="{target}">前往新版頁面</a></body></html>', encoding="utf-8", newline="\n")

    import build_en
    build_en.build(sys.modules[__name__])
    missing = [u for r in STRUCTURE for u in (url(r, "zh"), url(r, "hans"), url(r, "en")) if u not in PAGE_META]
    if missing:
        raise SystemExit(f"缺頁：{missing}")
    build_fonts()
    write_sitemaps()
    write_media_sources()
    verify_unique_visible_images()
    print(f"BUILD OK pages={len(PAGE_META)} films={len(CATALOG)}")


def build_fonts() -> None:
    for kind, langs in (("TC", ("zh", "en")), ("SC", ("hans",))):
        pages = [(ROOT / {"zh": "", "hans": "zh-cn", "en": "en"}[k] / (r + "index.html" if r == "" or r.endswith("/") else r)).read_text(encoding="utf-8")
                 for r in STRUCTURE for k in langs if branded(r, k)]
        if pages:
            brand_font.build(kind, pages)


def write_sitemaps() -> None:
    """lastmod 只在頁面內容真的改變時更新。"""
    store = ROOT / "sitemap_dates.json"
    old = json.loads(store.read_text(encoding="utf-8")) if store.is_file() else {}
    today, dates, rows = date.today().isoformat(), {}, []
    for u, meta in PAGE_META.items():
        prev = old.get(u, {})
        dates[u] = {"key": meta["key"], "date": prev["date"] if prev.get("key") == meta["key"] else today}
        links = "".join(f'<xhtml:link rel="alternate" hreflang="{h}" href="{a}"/>' for h, a in alternates(meta["rel"]))
        rows.append(f"<url><loc>{u}</loc><lastmod>{dates[u]['date']}</lastmod>{links}</url>")
    store.write_text(json.dumps(dates, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n", encoding="utf-8", newline="\n")
    pages: dict[str, list[dict]] = {}
    for f in CATALOG.values():
        rel = "" if f["id"].startswith("brand") else f"products/{f['product']}.html" if f["product"] else "technology.html"
        pages.setdefault(rel, []).append(f)
    vid = "".join(f"<url><loc>{url(rel, 'zh')}</loc>" + "".join(
        f"<video:video><video:thumbnail_loc>{f['poster']}</video:thumbnail_loc><video:title>{escape(film_title(f))}</video:title><video:description>{escape('活力得®' + (NAMES[f['product']][0] if f['product'] else '') + '：' + film_title(f))}</video:description>"
        f"<video:content_loc>{f['video']}</video:content_loc><video:duration>{f['seconds']}</video:duration><video:publication_date>{f['uploaded']}</video:publication_date></video:video>" for f in fs) + "</url>\n" for rel, fs in pages.items())
    (ROOT / "video-sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n' + vid + "</urlset>\n", encoding="utf-8", newline="\n")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\nSitemap: {SITE}/video-sitemap.xml\n", encoding="utf-8", newline="\n")


def write_media_sources() -> None:
    row = lambda f: {"watch_page": f["watch"], "r2_video": f["video"], "preview": f["preview"], "poster": f["poster"], "topic": film_title(f)}
    b = CATALOG["brand-v05"]
    out = {"source_site": VIDEO + "/", "public_r2_base": MEDIA + "/", "brand": {"watch_page": b["watch"], "video": b["video"], "preview": b["preview"]},
           "products": [{"slug": s, "name": NAMES[s][0], "source_page": f"{VIDEO}/p/{s}/", "videos": [row(f) for f in films_for(s, False)]} for s in ui.PRODUCT_KEYS]}
    (ROOT / "media-sources.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    build(offline="--offline" in sys.argv)

