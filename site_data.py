"""Build the static richtrong.com editorial site from the approved video URLs."""

from __future__ import annotations

from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote
import json
import re
from opencc import OpenCC

ROOT = Path(__file__).resolve().parent
SITE = "https://richtrong.com"
VIDEO = "https://v.feed-pet.com"
MEDIA = "https://media.feed-pet.com"
TODAY = date.today().isoformat()
TO_SIMPLIFIED = OpenCC("t2s")

# Titles and immutable R2 object names were read from the published video site.
PRODUCTS = [
    ("junzaiwang", "均仔旺", "母豬與仔豬", "從母豬營養到仔豬離乳，閱讀產房與保育階段的產品故事。", "n_sow.jpg", [
        ("p1-v01", "p1-v01-v8", "同一窩仔豬有胖有瘦？"), ("p1-v02", "p1-v02-v8", "母豬年產斷奶仔豬的營養管理"), ("p1-v03", "p1-v03-v7", "母豬蹄部與骨架的營養支持"), ("p1-v04", "p1-v04-v7", "弱仔與整窩離乳管理"),
    ]),
    ("keliwang", "殼力旺", "蛋雞與蛋殼", "聚焦蛋殼品質、產蛋高峰與蛋雞營養。", "n_layer.jpg", [
        ("p2-v01", "p2-v01-v10", "蛋殼品質與破損管理"), ("p2-v02", "p2-v02-v7", "產蛋高峰期的營養支持"), ("p2-v03", "p2-v03-v9", "蛋黃與產蛋表現"), ("p2-v04", "p2-v04-v8", "老母雞穩產管理"), ("p2-v06", "p2-v06-v8", "蛋品營養與賣相"),
    ]),
    ("duoluanzhuang", "多卵壯", "水產親本與種苗", "從親魚營養到受精、孵化與種苗整齊度。", "n_breeder.jpg", [
        ("p3-v01", "p3-v01-v7", "親本受精率的管理"), ("p3-v02", "p3-v02-v4", "種苗整齊度"), ("p3-v03", "p3-v03-v7", "親魚繁殖週期"), ("p3-v04", "p3-v04-v6", "高值魚苗受精管理"), ("p3-v05", "p3-v05-v9", "孵化與苗期活力"), ("p3-v06", "p3-v06-v7", "種苗存活管理"),
    ]),
    ("zhangbiaowang", "長膘旺", "育肥豬", "以肉質、料效與出欄整齊度為主題。", "n_pig.jpg", [
        ("p4-v01", "p4-v01-v7", "背膘與腰肌眼的管理"), ("p4-v02", "p4-v02-v6", "從糞篩觀察飼料利用"), ("p4-v03", "p4-v03-v6", "骨架與生長節奏"), ("p4-v04", "p4-v04-v4", "瘦肉率與肉質"),
    ]),
    ("zujinwang", "足斤旺", "肉雞", "關注蛋白質利用、體重與胸肉表現。", "n_broiler.jpg", [
        ("p5-v01", "p5-v01-v8", "料肉比與利潤"), ("p5-v02", "p5-v02-v6", "肉雞出欄體重"), ("p5-v03", "p5-v03-v7", "胸肉產量"), ("p5-v04", "p5-v04-v5", "豆粕蛋白與抗營養因子"),
    ]),
    ("baomiaowang", "保苗旺", "魚蝦養殖", "涵蓋苗期育成、規格整齊與蝦殼礦化。", "n_aqua.jpg", [
        ("p6-v01", "p6-v01-v13", "苗期育成管理"), ("p6-v02", "p6-v02-v7", "蝦苗規格整齊度"), ("p6-v03", "p6-v03-v7", "脫殼與礦化"), ("p6-v04", "p6-v04-v8", "魚苗存活與生長"),
    ]),
]

SPECIES = {
    "junzaiwang": ("哺乳母豬", "哺乳仔豬", "保育仔豬"),
    "keliwang": ("蛋雞",),
    "duoluanzhuang": ("親魚", "魚卵", "魚苗"),
    "zhangbiaowang": ("育肥豬",),
    "zujinwang": ("白羽肉雞", "黃羽肉雞"),
    "baomiaowang": ("蝦苗", "養殖蝦", "養殖魚"),
}

# Product-specific editorial content distilled from the current D1-D6 PPT
# themes and old site headings. These are measurement topics, not efficacy data.
FIELD_FOCUS = {
    "junzaiwang": (
        ("產房", "記錄母豬採食、哺乳狀態與同窩仔豬初生重差異。"),
        ("保育", "追蹤離乳重、均勻度、日糧攝取與保育階段增重。"),
        ("比較", "用同一農場、胎次與離乳日齡建立批次比較口徑。"),
    ),
    "keliwang": (
        ("蛋殼", "追蹤蛋殼厚度、破損率與商品蛋分級。"),
        ("產蛋", "分別記錄產蛋高峰及後期的產蛋率和蛋重。"),
        ("日糧", "同步記錄採食量、鈣磷來源與飼養週齡。"),
    ),
    "duoluanzhuang": (
        ("親本", "按魚種及繁殖週期記錄親魚體況與產卵批次。"),
        ("孵化", "分開追蹤受精率、孵化率與苗期規格整齊度。"),
        ("水質", "同步保存水溫、溶氧與放養密度等養殖條件。"),
    ),
    "zhangbiaowang": (
        ("育肥", "以入欄重、出欄重、育肥天數與日增重建立批次紀錄。"),
        ("料效", "FCR 需配合飼料投入、活重增量及死亡淘汰口徑解讀。"),
        ("肉質", "依同一屠宰與測量方式記錄背膘和胴體指標。"),
    ),
    "zujinwang": (
        ("出欄", "按白羽與黃羽肉雞的品系和日齡分開追蹤體重。"),
        ("料效", "記錄各批次採食、增重與料肉比，避免跨品系直接比較。"),
        ("胴體", "依同一屠宰規格記錄胸肉與腿部表現。"),
    ),
    "baomiaowang": (
        ("苗期", "按魚種或蝦種記錄放苗規格、密度和存活率。"),
        ("養成", "追蹤日糧投入、規格分布與收成重量。"),
        ("環境", "把水質、鹽度及脫殼週期與生產紀錄一起檢視。"),
    ),
}

OLD_ROUTES = {
    "feed/fcr/index.html": "products/",
    "swine-breeding.html": "products/junzaiwang.html",
    "活力旺種公豬精液品質提升方案.html": "products/#pig",
    "活力旺懷孕期母豬生產性能優化方案.html": "products/junzaiwang.html",
    "活力旺哺乳母豬性能提升方案.html": "products/junzaiwang.html",
    "活力旺仔豬人工乳性能提升方案.html": "products/junzaiwang.html",
    "活力旺育肥豬性能提升方案.html": "products/zhangbiaowang.html",
    "活力旺育肥豬FCR性能提升方案.html": "products/zhangbiaowang.html",
    "活力旺蛋雞性能提升方案.html": "products/keliwang.html",
    "活力旺種雞性能提升方案.html": "products/#poultry",
    "活力旺土雞性能提升方案.html": "products/#poultry",
    "活力旺白肉雞FCR性能提升方案.html": "products/zujinwang.html",
    "活力旺白蝦存活率提升方案.html": "products/baomiaowang.html",
    "活力旺吳郭魚存活率提升方案.html": "products/baomiaowang.html",
    "活力旺羅氏沼蝦性能提升方案.html": "products/baomiaowang.html",
}


# 新原料 07（2026-12-01 總監令）：枯草菌源重組脂肪酶 × 重組蛋白酶 雙酶協同。
# 對外口徑 SSOT＝D:\LLM\ops\dmweb\src\brief_07_lipase_newmaterial.md；真名、添加量、工藝一律不上站。
LIPASE_STATS = (
    ("3.5–4% → 7%", "育肥豬全價料粗脂肪（田間實測）"),
    ("≈1.9", "育肥豬 FCR（田間實測）"),
    ("+5–10%", "母豬料脂肪 6.5%，仔豬平均體重（田間實測）"),
    ("3–5×", "活性組分搭載吸收效率"),
)
LIPASE_MECH = (
    ("01 剪開油脂", "重組脂肪酶在腸道水相把油脂分解成可吸收的小分子，自組裝成極小的混合微膠粒，讓原本整團排出的油脂進得了腸壁。"),
    ("02 搭載增效", "蛋白酶系的活性組分單獨吸收不到一成；包進微膠粒後隨之跨過腸壁，吸收效率提升 3–5×。這就是 1+1≫2，不是相加。"),
    ("03 體內雙軌", "脂肪酶提高腸上皮細胞膜流動性，加速脂肪酸與胺基酸跨膜；蛋白酶系支持呼吸道黏膜、肝臟與肝胰腺穩定，緩和熱、分娩與環境應激。"),
)
# (物種, 標題問句, 現場問題, 作用機轉, 經營效益, 連結)
LIPASE_SPECIES = (
    ("育肥豬", "油加多了，豬為什麼反而更省料？", "一般全價料粗脂肪只有 3.5–4%，再往上加豬消化不了，多的油跟著糞便排掉，還容易拉稀。", "脂肪酶把油脂水解成脂肪酸，再聚成微膠粒，粗脂肪提到 7% 也吃得進、消化得了，多出的熱能直接轉成長肉能量；蛋白酶系緩和應激。", "田間實測：粗脂肪 3.5–4% → 7%，FCR 約 1.9。", "/products/zhangbiaowang.html"),
    ("哺乳母豬", "斷奶那天，母豬為什麼瘦了一圈？", "夏季熱應激吃不下，背膘流失、斷奶到發情拖長；泌乳料加了油卻消化不良。", "脂肪酶提高泌乳料油脂利用，乳脂與乳蛋白上升；蛋白酶系緩和分娩與高溫應激，保住背膘。", "田間實測：母豬料粗脂肪提到 6.5%，仔豬平均體重再提高 5–10%。", "/products/junzaiwang.html"),
    ("斷奶仔豬", "斷奶第三天的油便，是誰沒消化？", "仔豬自身膽鹽分泌不足，油脂原封不動排出，脂肪性腹瀉拖垮整欄。", "脂肪酶補上仔豬不足的消化能力，油脂在小腸就被水解吸收。", "減少腹瀉掉隊，整欄離乳重更整齊。", "/products/junzaiwang.html"),
    ("肉雞", "同一包料，為什麼這一批雞特別吃料？", "減抗之後，慢性呼吸道問題反覆發作，料肉比一路被拖累。", "雙酶提高能量利用；蛋白酶系支持呼吸道黏膜屏障，緩和應激。", "代謝能可下調 50–75 kcal/kg；料肉比改善，減少用藥依賴。", "/products/zujinwang.html"),
    ("蛋雞", "產蛋高峰一過，母雞的肝在扛什麼？", "高峰後肝臟脂質代謝負擔重，蛋殼品質與產蛋率一起下滑。", "促進脂肪酸 β-氧化，減輕肝臟脂質堆積。", "產蛋高峰撐得更久，蛋殼品質更穩。", "/products/keliwang.html"),
    ("南美白對蝦", "蝦沒有膽，油要怎麼消化？", "蝦缺膽汁酸；魚油昂貴，換成植物油後肝胰腺白化、萎縮。", "脂肪酶直接把植物油水解成脂肪酸，植物油變得可用；蛋白酶系加速肝胰腺脂質轉運。", "以植物油替代部分魚油，肝胰腺飽滿、存活率提高。", "/products/baomiaowang.html"),
    ("牛蛙・膨化魚", "一場暴雨，為什麼整池都不吃了？", "暴雨、換水、分篩引發應激拒食；高蛋白料消化不完，氨氮與亞硝酸鹽飆升。", "蛋白酶系緩和變溫動物應激；雙酶讓高能料吃得完、也消化得完。", "應激期存活率提高，水質負荷下降、少換水。", "/products/baomiaowang.html"),
    ("泌乳牛（延伸）", "奶量上去了，乳脂怎麼掉了？", "泌乳早期能量負平衡；高精料易瘤胃酸中毒、乳脂率下降。", "減輕不飽和脂肪酸對瘤胃纖維分解菌的抑制、穩定瘤胃 pH；小腸提升長鏈脂肪酸吸收。", "乳脂產量提升，降低產後酮病風險。", "/products/ruminants.html"),
)
LIPASE_VIEWS = (
    ("VET / 獸醫師", "看肝臟與肝胰腺的脂質代謝、呼吸道黏膜，以及皮質醇、拒食與存活率等應激指標。"),
    ("FORMULATION / 配方師", "兩條路任選：高能路線把育肥料粗脂肪拉到 7%、母豬料 6.5%，熱能轉成增重與仔豬體重；省油路線則下調油脂（母豬料消化能 50–80 kcal/kg、約每噸省 10–15 kg 大豆油）或改用植物油。高能料仍耐制粒高溫。土雞提升料效時，粗蛋白同步提高 0.5–1.0% 並補有機鋅、銅，鎖住緊實肉質。"),
    ("FARM / 農場主", "看育肥 FCR、仔豬平均體重、每噸省下多少油、斷奶重與發情間隔、產蛋高峰長度，以及蝦池存活與換水次數。金額依當日油價自行換算。"),
)

# 對外諮詢信箱：需求單寄信鈕、頁尾與結構化資料共用
CONTACT_EMAIL = "info@feed-pet.com"
