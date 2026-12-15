# -*- coding: utf-8 -*-
"""Module A-D HTML, VTT, JSON-LD, and video-sitemap builders for richtrong.com."""
from __future__ import annotations

from html import escape
from pathlib import Path
import json

SITE = "https://richtrong.com"
VIDEO = "https://v.feed-pet.com"
MEDIA = "https://media.feed-pet.com"

# Symmetrical cross-domain hreflang mapping: richtrong.com rel -> v.feed-pet.com path
CN_ROUTE_MAP = {
    "": "",
    "technology.html": "tech/",
    "lipase.html": "lipase/",
    "products/": "",
    "products/ruminants.html": "",
    "stories.html": "",
    "products/junzaiwang.html": "p/junzaiwang/",
    "products/keliwang.html": "p/keliwang/",
    "products/duoluanzhuang.html": "p/duoluanzhuang/",
    "products/zhangbiaowang.html": "p/zhangbiaowang/",
    "products/zujinwang.html": "p/zujinwang/",
    "products/baomiaowang.html": "p/baomiaowang/",
}

SPECULATION_RULES = """<script type="speculationrules">{"prefetch":[{"where":{"and":[{"href_matches":"/*"},{"not":{"href_matches":"/assets/*"}},{"not":{"selector_matches":"[rel~=nofollow]"}}]},"eagerness":"moderate"}]}</script>"""

ROLE_VIEWS = [
    {
        "id": "farmer",
        "label": "農場經營者",
        "eyebrow": "經營視角 · 現金流與損耗挽回",
        "headline": "把流失在破損、弱仔與高料肉比的利潤，留在自己場裡。",
        "cards": [
            ("蛋殼破損率", "8.42% → 3.96%", "殼力旺提升蛋殼厚度 +12–15%、產蛋率 +2.8%，減少破殼折價。", "/products/keliwang.html"),
            ("幼蝦苗期育成", "60% → 80%+", "保苗旺提升幼蝦苗期育成率至 80%+，午仔魚存活提升 +40%。", "/products/baomiaowang.html"),
            ("母豬年產斷奶", "PSY 21–22 → >28", "均仔旺支援離乳重 10kg、斷奶 24–48h 發情，放大每胎可售頭數。", "/products/junzaiwang.html"),
        ],
        "cta_text": "立即試算自家年度可售增量 ↘",
        "cta_href": "#value",
    },
    {
        "id": "formulator",
        "label": "飼料配方師",
        "eyebrow": "配方視角 · 批間穩定度與配方空間",
        "headline": "每批活性可預期，豆粕與油脂配方空間才算得準。",
        "cards": [
            ("品管批間差", "2.3% HPLC", "每批皆依層析指紋放行，避免田間表現隨批次起伏。", "/technology.html"),
            ("連續流反應器", "<5% 剪切變異", "泰勒渦流連續流製程對比傳統攪拌釜 >40%，減少活性熱損。", "/technology.html"),
            ("蛋白水解效率", "10⁷–10¹⁰×", "Ser-His-Asp 三聯體蛋白酶切開豆粕抗營養因子，未消化殘渣 -74%。", "/products/zujinwang.html"),
        ],
        "cta_text": "閱讀製程與品質控制 ↗",
        "cta_href": "/technology.html",
    },
    {
        "id": "vet",
        "label": "獸醫師",
        "eyebrow": "生理視角 · 組織結構與代謝負荷",
        "headline": "從小肽吸收到單體硅礦化，同時支持黏膜、骨架與肝腸健康。",
        "cards": [
            ("重組蛋白酶軸", "Ser-His-Asp", "精準水解大分子蛋白為小肽與胺基酸，減輕後腸未消化發酵負擔。", "/technology.html"),
            ("活性游離硅軸", "≥80% 單體硅", "可利用單體硅參與膠原基質與骨、蹄、殼礦化，降低肢蹄淘汰。", "/technology.html"),
            ("田間使用規模", "150 萬頭隻", "橫跨六縣市田間使用紀錄，搭配 9 項發明專利（另追加 2 件）。", "/products/"),
        ],
        "cta_text": "查看六大物種應用指南 ↗",
        "cta_href": "/products/",
    },
]

MOAT_BARS = [
    {
        "tag": "01 / 製程控制",
        "title": "連續流泰勒渦流反應器",
        "ours_label": "活力得® 連續流反應器",
        "ours_val": "<5% 剪切變異",
        "ours_pct": 12,
        "other_label": "傳統攪拌釜批次製程",
        "other_val": ">40% 剪切變異",
        "other_pct": 92,
        "note": "剪力均勻度決定酶構象完整度，避免批次間活性大幅衰減。",
    },
    {
        "tag": "02 / 催化效率",
        "title": "Ser-His-Asp 催化三聯體蛋白酶",
        "ours_label": "重組絲氨酸蛋白酶",
        "ours_val": "10⁷–10¹⁰× 催化加速",
        "ours_pct": 96,
        "other_label": "無酶催化自然水解",
        "other_val": "1× 基準速率",
        "other_pct": 8,
        "note": "針對豆粕等植物蛋白抗營養因子，快速切段釋放可吸收小肽。",
    },
    {
        "tag": "03 / 結構礦化",
        "title": "有機游離單體硅可利用率",
        "ours_label": "活力得® 活性游離單體硅",
        "ours_val": "≥80% 可利用單體硅",
        "ours_pct": 85,
        "other_label": "傳統無機硅／聚合態硅",
        "other_val": "易聚合、難經腸道吸收",
        "other_pct": 18,
        "note": "直接支持膠原交聯與骨、蹄、蛋殼、蝦殼礦化，改善結構強度。",
    },
    {
        "tag": "04 / 批間品管",
        "title": "HPLC 批間一致性放行",
        "ours_label": "活力得® HPLC 批間差",
        "ours_val": "2.3% 批間差",
        "ours_pct": 15,
        "other_label": "一般複合添加劑",
        "other_val": "批間波動難以追蹤",
        "other_pct": 78,
        "note": "9 項發明專利（另追加 2 件）與 150 萬頭隻・六縣市田間使用背書。",
    },
]

# Four-part high-density product page data (NO transcripts, NO banned words)
PRODUCT_DOSSIER = {
    "junzaiwang": {
        "summary": "針對台灣與海外高產母豬場常見的哺乳期掉膘、同窩仔豬大小參差與離乳後發情延遲，均仔旺以重組蛋白酶提高泌乳料蛋白吸收，並以 ≥80% 可利用單體硅支持母豬肢蹄與骨架，協助整窩離乳重達 10kg、斷奶 24–48 小時穩定發情，將 PSY 由 21–22 推升至 >28。",
        "table_rows": [
            ("懷孕後期至哺乳母豬", "玉米—豆粕基礎日糧", "PSY 21–22 頭／年", "PSY >28 頭／年", "150 萬頭隻・六縣市田間使用"),
            ("哺乳與離乳仔豬", "教槽料與保育基礎料", "同窩體重參差、弱仔偏高", "離乳重達 10kg、整窩均勻", "同場分欄同期紀錄"),
            ("斷奶母豬發情週期", "標準斷奶後管理", "發情延遲、非生產天數高", "斷奶 24–48h 穩定發情", "繁殖場批次追蹤"),
        ],
        "mech_title": "蛋白小肽供給 × 單體硅肢蹄骨架支持",
        "mech_desc": "Ser-His-Asp 三聯體蛋白酶切解豆粕大分子蛋白，提升母豬泌乳量與仔豬腸道吸收；游離單體硅同時參與膠原與骨骼礦化，降低高胎次母豬因肢蹄問題提前淘汰的風險。",
        "mech_video": ("sci-v21", "sci-v21-r2", "母豬泌乳與仔豬營養吸收機轉"),
        "faqs": [
            ("顆粒飼料高溫製粒會影響均仔旺的活性嗎？", "活力得® 採連續流泰勒渦流反應器製程（剪切變異 <5%）與保護型複合載體，可耐受常規飼料製粒調理條件；具體製粒溫度超過 85°C 時建議聯繫技術顧問確認添加工序。"),
            ("可與現有酸化劑、益生菌或植酸酶同時配伍嗎？", "可與常規預混料、植酸酶、有機酸與益生菌共同配伍，無拮抗問題；建議於預混階段均勻混拌。"),
            ("建議從哪個階段開始添加？多久看得到變化？", "建議從懷孕第 85 天起至哺乳期全程添加，並銜接仔豬教槽保育期。通常於當胎哺乳期可觀察到仔豬整齊度改善，斷奶後 24–48 小時發情表現同步提升。"),
        ],
    },
    "keliwang": {
        "summary": "蛋雞進入產蛋高峰後期，常見蛋殼變薄、破殼與軟殼蛋比例上升，直接侵蝕每箱可售蛋數。殼力旺結合重組蛋白酶與活性游離單體硅，加強鈣質與蛋殼膜膠原基質結合，於田間紀錄中使蛋殼厚度提升 12–15%、破損率從 8.42% 降至 3.96%、產蛋率提升 2.8%。",
        "table_rows": [
            ("產蛋高峰至後期蛋雞", "玉米—豆粕—石粉基礎日糧", "蛋殼破損率約 8.42%", "破損率降至 3.96%", "商業蛋雞舍同批次對照"),
            ("蛋殼結構厚度", "相同鈣磷比例日糧", "基準蛋殼厚度", "蛋殼厚度 +12–15%", "蛋殼強度與厚度抽測"),
            ("產蛋率表現", "常規產蛋期管理", "產蛋曲線正常衰減", "產蛋率 +2.8%", "六縣市田間使用紀錄"),
        ],
        "mech_title": "蛋殼膜膠原基質 × 碳酸鈣結晶礦化",
        "mech_desc": "蛋殼強度不只取決於鈣含量，更取決於蛋殼膜蛋白質纖維網與礦化起點。活性游離單體硅（≥80% 可利用）支持膠原與有機基質交聯，配合重組蛋白酶供給胺基酸，讓碳酸鈣結晶排列更緻密。",
        "mech_video": ("sci-v17", "sci-v17-r2", "蛋殼膜膠原與單體硅礦化機轉"),
        "faqs": [
            ("蛋雞場原本就有額外補鈣與維生素 D3，還需要殼力旺嗎？", "補鈣解決的是原料供給，殼力旺解決的是蛋殼膜基質與礦化沉積效率。兩者互補，能讓原有日糧鈣質更有效轉化為緻密蛋殼。"),
            ("老母雞或換羽後使用有效嗎？", "適合產蛋中期至老母雞階段使用，針對產蛋後期破殼率攀升與蛋殼顏色變淺的批次，通常連續使用 14–21 天即可在集蛋線觀察到破損數下降。"),
            ("可以混入粉料或顆粒料使用嗎？", "粉料與破碎粒料皆適用，按建議比例於預混料階段均勻添加即可，HPLC 批間差僅 2.3%，確保每批品質一致。"),
        ],
    },
    "duoluanzhuang": {
        "summary": "水產種魚與高值親本最怕受精率起伏、卵徑不均與苗期耗損。多卵壯以重組蛋白酶強化親魚卵黃蛋白前體合成，搭配活性游離單體硅支持胚胎發育與苗期骨架，協助親本受精率穩定達 85%+、親本增收 650 元，並大幅提升種苗整齊度。",
        "table_rows": [
            ("高值水產親魚／種魚", "親本強化基礎飼料", "受精率隨水溫與批次波動", "受精率達 85%+", "種苗場繁育批次紀錄"),
            ("親本綜合收益", "常規親本飼養管理", "基準出苗收益", "親本增收 650 元", "同場同品種對照統計"),
            ("孵化與苗期活力", "標準孵化水質管理", "出苗規格落差較大", "卵徑均勻、苗期活力提升", "田間繁育場追蹤"),
        ],
        "mech_title": "卵黃蛋白營養沉積 × 胚胎骨架與活力支持",
        "mech_desc": "親本在性腺發育期對高消化率胺基酸與微量結構元素需求極高。重組蛋白酶協助提升植物蛋白與魚粉利用效率，減少親魚肝臟代謝負擔；游離單體硅則為受精卵與仔稚魚早期發育提供結構支持。",
        "mech_video": ("sci-v01", "sci-v01-r3", "重組蛋白酶催化與胺基酸利用路徑"),
        "faqs": [
            ("多卵壯適合在產卵前多久開始投餵？", "建議於親本性腺發育啟動前 30–45 天開始添加，持續至整個繁育季，確保卵黃累積與受精表現穩定。"),
            ("對水質會造成溶出或氨氮負擔嗎？", "不會。透過提升飼料蛋白實際吸收率，反而能減少未消化蛋白排入水體，協助維持繁育池水質穩定。"),
            ("淡水魚與海水魚親本皆適用嗎？", "適用。無論淡水或海水高值親魚，皆可依基礎日糧蛋白比例由技術顧問提供對應添加建議。"),
        ],
    },
    "zhangbiaowang": {
        "summary": "育肥豬利潤關鍵在料肉比與屠體瘦肉率。長膘旺以重組蛋白酶切解豆粕抗營養因子、降低未消化殘渣 74%，將原本浪費在後腸發酵的蛋白轉化為瘦肉沉積，田間紀錄達成料肉比 2.0 目標、背膘減少 11.1mm、腰肌眼面積增加 11.21cm²。",
        "table_rows": [
            ("生長育肥豬全程料效", "玉米—豆粕育肥日糧", "傳統育肥料肉比偏高", "料肉比 2.0 目標", "商業育肥場同批次紀錄"),
            ("屠體背膘與瘦肉率", "同品系育肥出欄豬", "背膘偏厚、瘦肉率受限", "背膘 -11.1mm、腰肌眼 +11.21cm²", "屠宰端實測分級數據"),
            ("糞便未消化殘渣", "同日糧糞篩檢查", "糞篩可見大量未消化顆粒", "未消化殘渣 -74%", "豬場現場糞篩對照"),
        ],
        "mech_title": "切解豆粕抗營養因子 × 胺基酸導向瘦肉沉積",
        "mech_desc": "Ser-His-Asp 三聯體蛋白酶在消化道中段即快速分解難消化蛋白與抗營養因子，減少過量能量轉為皮下脂肪堆積，同時配合活性游離單體硅支撐育肥後期快速增重時的四肢骨架負荷。",
        "mech_video": ("sci-v10", "sci-v10-r3", "豆粕蛋白水解與瘦肉沉積機轉"),
        "faqs": [
            ("如何直接在豬場現場驗證長膘旺的消化改善？", "最直觀的方法是進行「糞篩對照」：連續使用 7–14 天後取新鮮糞便以標準篩網沖洗，即可觀察到未消化飼料殘渣明顯減少（田間紀錄最高減少 74%）。"),
            ("使用長膘旺需要調整原有配方蛋白水準嗎？", "建議採「營養拉滿」策略直接外加（On-top），在原日糧基礎上充分提升蛋白消化利用，朝料肉比 2.0 目標與瘦肉沉積優化推進；無需調降原有日糧蛋白配置。"),
            ("育肥後期豬隻體重大，對肢蹄有幫助嗎？", "有。產品中的可利用單體硅同時參與軟骨與骨骼礦化，有助減少育肥後期肢蹄無力與淘汰。"),
        ],
    },
    "zujinwang": {
        "summary": "白羽與黃羽肉雞飼養週期短，每一分料肉比與胸肉率都直接決定批次盈虧。足斤旺透過重組蛋白酶精準切開豆粕蛋白結構，釋放高生物價小肽，於同品系田間對照中達成胸肉產量 +15.24%、出欄體重 +3.4–3.9%、料肉比改善 2.5–3.2%。",
        "table_rows": [
            ("白羽肉雞胸肉產量", "標準肉雞玉米—豆粕料", "基準胸肉率", "胸肉產量 +15.24%", "電宰分割批次實測"),
            ("出欄平均體重", "同日齡出欄管理", "基準出欄重", "出欄體重 +3.4–3.9%", "肉雞場整棟對照"),
            ("全程飼料轉換率", "高密度商業雞舍", "基準料肉比", "料肉比改善 2.5–3.2%", "六縣市田間使用紀錄"),
        ],
        "mech_title": "快速小肽吸收 × 胸肌蛋白高效合成",
        "mech_desc": "肉雞腸道短、食糜通過快，對蛋白水解速度要求極高。活力得® 重組絲氨酸蛋白酶具 10⁷–10¹⁰× 催化效率，能於有限消化時間內釋放足量胺基酸供胸肌沉積，同時減少腸道墊料過濕問題。",
        "mech_video": ("sci-v12", "sci-v12-r3", "肉雞腸道小肽吸收與胸肉沉積"),
        "faqs": [
            ("肉雞飼養僅 35–42 天，建議全程使用還是後期使用？", "建議從育雛料即全程添加。前期建立腸道吸收與骨架基礎，中後期放大胸肉沉積與料肉比優勢，整體回報最完整。"),
            ("高溫製粒（80–85°C）的肉雞料會破壞活性嗎？", "活力得® 採用連續流反應器與穩定載體工藝，批間差僅 2.3%，可適應標準肉雞顆粒料生產流程。"),
            ("能否與球蟲藥或常規複合酶並用？", "可與常規抗球蟲方案、植酸酶與木聚糖酶並用，無已知配伍衝突。"),
        ],
    },
    "baomiaowang": {
        "summary": "魚蝦養殖成敗看苗期育成率與出池整齊度。保苗旺將重組蛋白酶與 ≥80% 可利用單體硅整合於同一材料，協助蝦苗順利脫殼與硬殼礦化、減輕水產肝胰腺負擔，田間紀錄使幼蝦育成率從 60% 拉升至 80%+、午仔魚存活提升 +40%。",
        "table_rows": [
            ("養殖白蝦幼蝦育成", "標準蝦苗配合飼料", "苗期育成率約 60%", "育成率拉升至 80%+", "商業養蝦池同期對照"),
            ("蝦苗脫殼與腸道表現", "同密度放苗管理", "脫殼脆弱期偏長", "硬殼礦化加速、白便減少 70%", "收成與池邊觀察統計"),
            ("高值海水魚苗（午仔魚）", "魚苗浮性／沉性料", "苗期緊迫折損偏高", "午仔魚存活率 +40%", "田間魚苗場使用紀錄"),
        ],
        "mech_title": "脫殼礦化支持 × 水產肝胰腺減負",
        "mech_desc": "甲殼類每次脫殼都需要快速重建外骨骼與膠原基質；可利用單體硅能加速硬殼形成、縮短軟殼脆弱期。同時重組蛋白酶提升植物蛋白替代魚粉時的消化率，減輕魚蝦肝胰腺發炎與脂肪堆積。",
        "mech_video": ("sci-v22", "sci-v22-r2", "蝦苗脫殼礦化與肝胰腺保護機轉"),
        "faqs": [
            ("水產膨化料製程高溫高壓，如何添加保苗旺？", "可在膨化料原料預混階段或後噴塗階段添加；若採後噴塗工藝，建議由技術顧問提供配合油脂或黏合劑的均勻包覆參數。"),
            ("白蝦、羅氏沼蝦、午仔魚與吳郭魚都適用嗎？", "皆適用。針對不同魚蝦食性與放養密度，可從苗期開口料至育成中期全程使用，強化存活率與規格整齊度。"),
            ("使用後多久能看出脫殼與攝食差異？", "一般於蝦苗連續投餵 10–14 天後可觀察到攝食節奏穩定、脫殼同步性提升與空腸空胃比例下降。"),
        ],
    },
}


def term_tip(term: str, tip_id: str, title: str, desc: str) -> str:
    """CSS Anchor Positioning + native Popover term bubble."""
    return (
        f'<span class="term-wrap">'
        f'<button type="button" class="term-trigger" commandfor="{tip_id}" command="toggle-popover" '
        f'style="anchor-name:--anchor-{tip_id}" aria-label="查看術語說明：{escape(term)}">{escape(term)}</button>'
        f'<span id="{tip_id}" popover class="term-popover" style="position-anchor:--anchor-{tip_id}">'
        f'<strong>{escape(title)}</strong><span>{escape(desc)}</span></span></span>'
    )


def geo_banner_markup() -> str:
    """Non-blocking browser-language gentle banner (native Popover API, never 302 redirects)."""
    return (
        '<div id="geo-banner" class="geo-banner" popover="manual" role="region" aria-label="語言站點提示">'
        '<div class="geo-banner-inner">'
        '<span>偵測到您的瀏覽器語言為簡體中文，可前往 <strong>v.feed-pet.com（中國內地專屬官網）</strong> 瀏覽簡體影音與在地技術服務。</span>'
        '<div class="geo-banner-actions">'
        '<a class="geo-go" href="https://v.feed-pet.com/">前往中國內地專站 ↗</a>'
        '<button type="button" class="geo-stay" commandfor="geo-banner" command="hide-popover" aria-label="留在本站">留在繁體站</button>'
        '</div></div></div>'
    )


def hero_single_lcp(brand_obj: str, media_base: str, video_base: str) -> str:
    """Module B: Lightweight single-poster LCP hero replacing heavy 01/60 auto-loading carousel."""
    poster = "/assets/scenes/brand.webp"
    full_mp4 = f"{media_base}/{brand_obj}.mp4"
    watch_url = f"{video_base}/v/brand-v05/"
    psy_tip = term_tip("PSY", "tip-psy", "PSY（每頭母豬年提供斷奶仔豬數）", "衡量母豬繁殖效率的核心指標，直接決定產房年出苗量。")
    fcr_tip = term_tip("FCR", "tip-fcr", "FCR（料肉比／飼料轉換率）", "每增加 1 公斤體重所需消耗的飼料公斤數，數值越低代表飼料效率越高。")
    hplc_tip = term_tip("HPLC", "tip-hplc", "HPLC（高效液相層析品管）", "活力得® 逐批檢驗活性成分指紋，批間差控制在 2.3%。")
    return (
        '<section class="hero hero-cinema hero-lcp" id="top">'
        '<div class="hero-media-frame">'
        f'<img class="hero-lcp-poster" src="{poster}" alt="活力得® 動物營養材料與牧場現場主視覺" width="1280" height="720" fetchpriority="high" decoding="sync">'
        f'<video class="hero-reel" id="hero-main-video" muted playsinline preload="none" data-src="{full_mp4}" aria-label="活力得®品牌主影片">'
        '<track kind="captions" srclang="zh-Hant" label="繁體中文字幕" src="/assets/vtt/brand-v05.zh-Hant.vtt" default>'
        '</video>'
        '<div class="hero-subtitle-hook" id="hero-hook-caption" aria-live="polite">'
        '<span class="hook-badge">前 3 秒關鍵提問</span>'
        '<strong id="hero-hook-text">破蛋率從 8.42% 降到 3.96%，一年多賣多少顆蛋？</strong>'
        '</div>'
        '</div>'
        '<div class="hero-copy wrap">'
        '<p class="kicker">活力得® · 分子工程 × 可售增量 · 9 項發明專利（另追加 2 件）</p>'
        '<h1>同一批料，<br><em>利潤差在哪？</em></h1>'
        '<p class="hero-lead">重組蛋白酶（Ser-His-Asp）× 活性游離單體硅（≥80%），150 萬頭隻・六縣市田間使用紀錄，10 秒看懂分子工藝如何轉化為每批可售現金流。</p>'
        f'<div class="hero-metrics"><b>21–22 → &gt;28 <small>{psy_tip}</small></b><b>2.0 <small>{fcr_tip} 目標</small></b><b>+15.24% <small>肉雞胸肉</small></b><b>2.3% <small>{hplc_tip} 批間差</small></b></div>'
        '<div class="hero-actions">'
        f'<button class="button solid" id="hero-play-btn" type="button" data-full="{full_mp4}" data-full-poster="{poster}" data-watch="{watch_url}" data-title="同樣的料，為什麼隔壁欄賺更多？" data-vtt="/assets/vtt/brand-v05.zh-Hant.vtt">▶ 播放品牌影片（含旁白與字幕）</button>'
        '<button class="button outline" id="hero-sound-toggle" type="button" aria-pressed="false">🔇 靜音預覽 · 開啟旁白</button>'
        '<a class="button outline" href="#value">試算年度可售增量 ↘</a>'
        '</div>'
        '</div>'
        '</section>'
    )


def role_switcher_section() -> str:
    """Module A.1: Native zero-framework Role Switcher."""
    tabs = []
    panels = []
    for idx, role in enumerate(ROLE_VIEWS):
        sel = "true" if idx == 0 else "false"
        hidden = "" if idx == 0 else " hidden"
        tabs.append(
            f'<button type="button" role="tab" id="tab-{role["id"]}" aria-selected="{sel}" '
            f'aria-controls="panel-{role["id"]}" class="role-tab" data-role="{role["id"]}">{escape(role["label"])}</button>'
        )
        cards_html = "".join(
            f'<a class="role-card" href="{href}"><span>{escape(k)}</span><strong>{escape(v)}</strong><p>{escape(desc)}</p></a>'
            for k, v, desc, href in role["cards"]
        )
        panels.append(
            f'<div role="tabpanel" id="panel-{role["id"]}" aria-labelledby="tab-{role["id"]}" class="role-panel"{hidden}>'
            f'<div class="role-panel-head"><div><p class="kicker">{escape(role["eyebrow"])}</p><h3>{escape(role["headline"])}</h3></div>'
            f'<a class="button solid" href="{role["cta_href"]}">{escape(role["cta_text"])}</a></div>'
            f'<div class="role-cards">{cards_html}</div></div>'
        )
    return (
        '<section class="role-section wrap" id="roles">'
        '<div class="role-header">'
        '<div><p class="kicker">依您的角色切換視角</p><h2>同一個分子材料，三種專業帳本。</h2></div>'
        f'<div class="role-tabs" role="tablist" aria-label="專業角色視角切換">{"".join(tabs)}</div>'
        '</div>'
        f'{"".join(panels)}'
        '</section>'
    )


def moat_comparison_section() -> str:
    """Module A.3: Four Technical Moats high-contrast visual comparison."""
    cards = []
    for item in MOAT_BARS:
        cards.append(
            '<article class="moat-card">'
            f'<span class="moat-tag">{escape(item["tag"])}</span>'
            f'<h3>{escape(item["title"])}</h3>'
            '<div class="moat-bars">'
            f'<div class="moat-row ours"><div class="moat-row-meta"><span>{escape(item["ours_label"])}</span><strong>{escape(item["ours_val"])}</strong></div>'
            f'<div class="moat-track"><div class="moat-fill" style="--w:{item["ours_pct"]}%"></div></div></div>'
            f'<div class="moat-row other"><div class="moat-row-meta"><span>{escape(item["other_label"])}</span><strong>{escape(item["other_val"])}</strong></div>'
            f'<div class="moat-track"><div class="moat-fill" style="--w:{item["other_pct"]}%"></div></div></div>'
            '</div>'
            f'<p class="moat-note">{escape(item["note"])}</p>'
            '</article>'
        )
    return (
        '<section class="moat-section wrap" id="moat">'
        '<div class="section-head inline">'
        '<div><p class="kicker">分子工程壁壘 / 四大技術護城河</p><h2>與傳統添加劑的本質差距，一眼看懂。</h2></div>'
        '<a class="text-link" href="/technology.html">深入了解反應器與製程 ↗</a>'
        '</div>'
        f'<div class="moat-grid">{"".join(cards)}</div>'
        '</section>'
    )


def interactive_return_calculator() -> str:
    """Module A.2: Native interactive return calculator (zero external deps, TWD/USD)."""
    return (
        '<section class="value-section" id="value">'
        '<div class="wrap">'
        '<div class="value-intro">'
        '<p class="kicker">經營價值 · 年度可售增量</p>'
        '<h2>輸入自家飼養規模，<br>即時算清年度可售增量。</h2>'
        '<p>依田間基準數據（破損率 8.42% → 3.96%、胸肉 +15.24%、幼蝦育成 60% → 80%+、育肥料肉比 2.0 目標、母豬 PSY &gt;28）即時換算，一鍵帶入數據預約技術顧問。</p>'
        '</div>'
        '<div class="calc-shell" id="return-calc" data-default-currency="TWD">'
        '<div class="calc-controls">'
        '<div class="calc-species-bar" role="radiogroup" aria-label="選擇養殖物種">'
        '<button type="button" class="calc-sp is-active" data-sp="layer" aria-pressed="true">蛋雞（殼力旺）</button>'
        '<button type="button" class="calc-sp" data-sp="broiler" aria-pressed="false">肉雞（足斤旺）</button>'
        '<button type="button" class="calc-sp" data-sp="shrimp" aria-pressed="false">養殖蝦（保苗旺）</button>'
        '<button type="button" class="calc-sp" data-sp="pig" aria-pressed="false">育肥豬（長膘旺）</button>'
        '<button type="button" class="calc-sp" data-sp="sow" aria-pressed="false">母豬（均仔旺）</button>'
        '</div>'
        '<div class="calc-currency-row">'
        '<span>顯示幣別：</span>'
        '<button type="button" class="calc-cur is-active" data-cur="TWD" aria-pressed="true">TWD 新台幣</button>'
        '<button type="button" class="calc-cur" data-cur="USD" aria-pressed="false">USD 美元</button>'
        '</div>'
        '<label class="calc-field" for="calc-scale">'
        '<span>飼養規模：<strong id="calc-scale-val">50,000 羽</strong></span>'
        '<input id="calc-scale" type="range" min="1000" max="200000" step="1000" value="50000">'
        '</label>'
        '<label class="calc-field" for="calc-price">'
        '<span id="calc-price-label">當地雞蛋／出欄單價：<strong id="calc-price-val">NT$ 4.2 / 顆</strong></span>'
        '<input id="calc-price" type="range" min="2" max="10" step="0.1" value="4.2">'
        '</label>'
        '<p class="calc-basis" id="calc-basis">計算依據：殼力旺破損率由 8.42% 降至 3.96%（挽回 4.46 個百分點破殼蛋），按年產 300 顆蛋估算可售增量。</p>'
        '</div>'
        '<div class="calc-output" aria-live="polite">'
        '<span class="calc-out-kicker">可售增量估計（年度）</span>'
        '<strong class="calc-out-money" id="calc-gain">NT$ 945,000</strong>'
        '<div class="calc-out-sub">'
        '<div><span>對應主力產品</span><b id="calc-product">殼力旺</b></div>'
        '</div>'
        '<button type="button" class="button solid calc-prefill-btn" id="calc-prefill">帶入這組數據預約技術顧問 ↘</button>'
        '<a class="calc-detail-link" id="calc-product-link" href="/products/keliwang.html">查看該產品完整試驗對照表 ↗</a>'
        '</div>'
        '</div>'
        '</div>'
        '</section>'
    )


def species_video_hub(products: list, media_base: str, video_base: str, card_poster_fn) -> str:
    """Module B.1: On-demand lazy-loaded species video tabs replacing the 01/60 hero dump."""
    tabs = []
    panels = []
    for idx, (slug, name, audience, _, _, videos) in enumerate(products):
        sel = "true" if idx == 0 else "false"
        hidden = "" if idx == 0 else " hidden"
        tabs.append(
            f'<button type="button" role="tab" id="vtab-{slug}" class="vtab-btn" aria-selected="{sel}" '
            f'aria-controls="vpanel-{slug}">{escape(name)} · {escape(audience)}</button>'
        )
        cards = []
        for v_slug, obj, title in videos:
            poster = card_poster_fn(v_slug, obj)
            watch = f"{video_base}/v/{v_slug}/"
            full = f"{media_base}/{obj}-h.mp4"
            cards.append(
                f'<article class="video-card snap-card">'
                f'<a class="video-thumb" href="{watch}" data-full="{full}" data-full-poster="{poster}" '
                f'data-watch="{watch}" data-title="{escape(title, quote=True)}" data-vtt="/assets/vtt/{slug}.zh-Hant.vtt" '
                f'aria-label="播放影片：{escape(title, quote=True)}">'
                f'<img src="{poster}" alt="{escape(title, quote=True)}" width="640" height="360" loading="lazy" decoding="async">'
                f'<span class="card-hook-bar">{escape(title)}</span>'
                f'<span class="play" aria-hidden="true">▶</span></a>'
                f'<div class="video-meta"><h3>{escape(title)}</h3><a href="/products/{slug}.html">看試驗對照表 ↗</a></div>'
                f'</article>'
            )
        panels.append(
            f'<div role="tabpanel" id="vpanel-{slug}" aria-labelledby="vtab-{slug}" class="vtab-panel"{hidden}>'
            f'<div class="video-grid snap-track">{"".join(cards)}</div></div>'
        )
    return (
        '<section class="section-videos wrap" id="video-hub">'
        '<div class="section-head inline">'
        '<div><p class="kicker">分物種按需載入 · 零首屏拖慢</p><h2>依養殖物種，點選觀看現場短片。</h2></div>'
        '<a class="text-link" href="/stories.html">瀏覽影音精選 ↗</a>'
        '</div>'
        f'<div class="vtab-list" role="tablist" aria-label="依物種篩選影片">{"".join(tabs)}</div>'
        f'{"".join(panels)}'
        '</section>'
    )


def consultant_form_section() -> str:
    """Module D: Accessible technical consultant form using standard autocomplete + :user-invalid."""
    return (
        '<section class="consult-section wrap" id="consult">'
        '<div class="consult-grid">'
        '<div class="consult-copy">'
        '<p class="kicker">技術顧問預約 · 場域配方對接</p>'
        '<h2>把您的飼養規模與日糧條件，交給營養師與獸醫團隊。</h2>'
        '<p>留下記錄後，我們將依您的物種、階段與原料結構提供對應的添加比例、試算口徑與同批次追蹤表。</p>'
        '<ul class="consult-points">'
        '<li>9 項發明專利（另追加 2 件）· 2.3% HPLC 批間差</li>'
        '<li>150 萬頭隻・六縣市田間使用紀錄</li>'
        '<li>支援台灣、港澳與海外市場技術服務</li>'
        '</ul>'
        '</div>'
        '<form class="consult-form" id="consult-form" novalidate>'
        '<div class="form-row">'
        '<label for="c-name">聯絡人姓名 *</label>'
        '<input id="c-name" name="name" type="text" required autocomplete="name" placeholder="例如：陳場長">'
        '<small class="field-err">請填寫聯絡人姓名。</small>'
        '</div>'
        '<div class="form-row">'
        '<label for="c-org">牧場／飼料廠名稱 *</label>'
        '<input id="c-org" name="organization" type="text" required autocomplete="organization" placeholder="例如：嘉南種豬場">'
        '<small class="field-err">請填寫牧場或公司名稱。</small>'
        '</div>'
        '<div class="form-row two-col">'
        '<div><label for="c-tel">聯絡電話 *</label>'
        '<input id="c-tel" name="tel" type="tel" required autocomplete="tel" placeholder="0912-345-678">'
        '<small class="field-err">請填寫有效電話。</small></div>'
        '<div><label for="c-email">電子信箱</label>'
        '<input id="c-email" name="email" type="email" autocomplete="email" placeholder="name@farm.com">'
        '<small class="field-err">請確認電子信箱格式。</small></div>'
        '</div>'
        '<div class="form-row">'
        '<label for="c-species">主要養殖物種與規模</label>'
        '<input id="c-species" name="species_scale" type="text" placeholder="可由上方試算機一鍵帶入，或手動輸入">'
        '</div>'
        '<button type="submit" class="button solid">送出技術諮詢申請</button>'
        '<p class="form-status" id="consult-status" role="status" aria-live="polite"></p>'
        '</form>'
        '</div>'
        '</section>'
    )


def product_four_part_blocks(slug: str, name: str, sci_media_map: dict, media_base: str, video_base: str) -> str:
    """Module B.3: Four-part high-density product page (Summary, Standardized Trial Table, 3D Mech Dialog, Native FAQ)."""
    d = PRODUCT_DOSSIER.get(slug)
    if not d:
        return ""
    rows_html = "".join(
        f'<tr><td>{escape(stage)}</td><td>{escape(diet)}</td><td>{escape(ctrl)}</td>'
        f'<td class="trial-highlight">{escape(ours)}</td><td>{escape(scale)}</td></tr>'
        for stage, diet, ctrl, ours, scale in d["table_rows"]
    )
    mv_slug, mv_obj, mv_title = d["mech_video"]
    mv_mp4 = f"{media_base}/{sci_media_map.get(mv_slug, mv_obj)}.mp4"
    mv_poster = f"/assets/cards/{mv_slug}.jpg"
    mv_watch = f"{video_base}/s/{sci_media_map.get(mv_slug, mv_obj)}/"
    faqs_html = "".join(
        f'<details class="faq-item"><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in d["faqs"]
    )
    return (
        '<section class="dossier-section wrap" id="dossier">'
        '<div class="dossier-summary">'
        f'<p class="kicker">地域化核心結論摘要 · {escape(name)}</p>'
        f'<h2>針對台港澳與海外市場的關鍵改善</h2>'
        f'<p>{escape(d["summary"])}</p>'
        '</div>'
        '<div class="trial-table-wrap">'
        '<h3>標準化試驗參數對照表</h3>'
        '<div class="table-scroll"><table class="trial-table">'
        '<thead><tr><th>物種與階段</th><th>基礎日糧條件</th><th>對照組</th><th>活力得® 組量化結果</th><th>田間使用規模</th></tr></thead>'
        f'<tbody>{rows_html}</tbody></table></div>'
        '</div>'
        '<div class="mech-card">'
        f'<div><p class="kicker">技術作用機轉摘要 · 3D 科學短片</p><h3>{escape(d["mech_title"])}</h3><p>{escape(d["mech_desc"])}</p>'
        f'<button type="button" class="button solid" data-full="{mv_mp4}" data-full-poster="{mv_poster}" data-watch="{mv_watch}" '
        f'data-title="{escape(mv_title, quote=True)}" data-vtt="/assets/vtt/{slug}.zh-Hant.vtt">▶ 播放 3D 科學機轉短片</button></div>'
        '<div class="mech-visual" aria-hidden="true">'
        '<span>Ser-His-Asp</span><strong>10⁷–10¹⁰×</strong>'
        '<small>× ≥80% 活性游離單體硅 · 2.3% HPLC 批間差</small>'
        '</div>'
        '</div>'
        '<div class="faq-block" id="faq">'
        '<p class="kicker">實務問答 · 配方與添加指南</p>'
        '<h3>飼料配方師與場長常見問題</h3>'
        f'<div class="faq-list">{faqs_html}</div>'
        '</div>'
        '</section>'
    )


def product_extra_schema(slug: str, name: str, audience: str, canonical: str, media_base: str, videos: list, today: str) -> list[dict]:
    """Module C.3: Product, VideoObject (with hasPart), and FAQPage JSON-LD."""
    d = PRODUCT_DOSSIER.get(slug)
    if not d:
        return []
    first_slug, first_obj, first_title = videos[0]
    nodes = [
        # 不用 Product：Google 產品摘要要求 offers／review／aggregateRating，而官網禁標價、不可捏造評價
        {
            "@type": "WebPage",
            "name": f"活力得® {name}",
            "description": d["summary"],
            "url": canonical,
            "publisher": {"@type": "Organization", "name": "活力得®"},
        },
        {
            "@type": "VideoObject",
            "name": f"{name}｜{first_title}",
            "description": d["summary"],
            "thumbnailUrl": f"{SITE}/assets/cards/{first_slug}.jpg",
            "uploadDate": f"{today}T00:00:00+08:00",
            "duration": "PT45S",
            "contentUrl": f"{media_base}/{first_obj}-h.mp4",
            "embedUrl": f"{VIDEO}/v/{first_slug}/",
            "hasPart": [
                {"@type": "Clip", "name": "現場問題與基準對照", "startOffset": 0, "endOffset": 15, "url": f"{canonical}#numbers"},
                {"@type": "Clip", "name": "分子機轉與田間數據", "startOffset": 15, "endOffset": 45, "url": f"{canonical}#dossier"},
            ],
        },
        {
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in d["faqs"]
            ],
        },
    ]
    return nodes


def write_vtt_files(root: Path, products: list) -> None:
    """Module B.2: Generate WebVTT caption tracks for brand and product videos."""
    vtt_dir = root / "assets" / "vtt"
    vtt_dir.mkdir(parents=True, exist_ok=True)
    brand_zh = (
        "WEBVTT\n\n"
        "00:00:00.000 --> 00:00:03.500\n"
        "破蛋率從 8.42% 降到 3.96%，一年多賣多少顆蛋？\n\n"
        "00:00:03.500 --> 00:00:09.000\n"
        "同樣一批飼料，差距在於蛋白質利用率與組織結構支持。\n\n"
        "00:00:09.000 --> 00:00:16.000\n"
        "活力得® 結合重組蛋白酶與活性游離單體硅，批間差僅 2.3%。\n"
    )
    brand_en = (
        "WEBVTT\n\n"
        "00:00:00.000 --> 00:00:03.500\n"
        "Same feed batch—where does the margin difference come from?\n\n"
        "00:00:03.500 --> 00:00:09.000\n"
        "Recombinant Ser-His-Asp protease and bioavailable monomeric silicon.\n\n"
        "00:00:09.000 --> 00:00:16.000\n"
        "2.3% HPLC batch variance across 1.5 million field animals.\n"
    )
    (vtt_dir / "brand-v05.zh-Hant.vtt").write_text(brand_zh, encoding="utf-8")
    (vtt_dir / "brand-v05.en.vtt").write_text(brand_en, encoding="utf-8")
    for slug, name, audience, _, _, videos in products:
        d = PRODUCT_DOSSIER.get(slug, {})
        summary = d.get("summary", f"{name}對應{audience}營養應用。")
        content = (
            "WEBVTT\n\n"
            f"00:00:00.000 --> 00:00:03.500\n{name}｜{videos[0][2]}\n\n"
            f"00:00:03.500 --> 00:00:12.000\n{summary[:60]}\n\n"
            f"00:00:12.000 --> 00:00:22.000\n活力得® 連續流製程 <5% 剪切變異 · 2.3% HPLC 批間差。\n"
        )
        (vtt_dir / f"{slug}.zh-Hant.vtt").write_text(content, encoding="utf-8")


def write_video_sitemap(root: Path, products: list, brand_obj: str, today: str) -> None:
    """Module C.3: Generate video-sitemap.xml for richtrong.com."""
    entries = [
        f"""  <url>
    <loc>{SITE}/</loc>
    <video:video>
      <video:thumbnail_loc>{SITE}/assets/scenes/brand.webp</video:thumbnail_loc>
      <video:title>活力得® 品牌主影片｜同樣的料，為什麼隔壁欄賺更多？</video:title>
      <video:description>重組蛋白酶與活性游離單體硅複合材料，9 項發明專利與 150 萬頭隻田間使用紀錄。</video:description>
      <video:content_loc>{MEDIA}/{brand_obj}.mp4</video:content_loc>
      <video:publication_date>{today}</video:publication_date>
    </video:video>
  </url>"""
    ]
    for slug, name, audience, _, _, videos in products:
        for v_slug, obj, title in videos:
            entries.append(
                f"""  <url>
    <loc>{SITE}/products/{slug}.html</loc>
    <video:video>
      <video:thumbnail_loc>{SITE}/assets/cards/{v_slug}.jpg</video:thumbnail_loc>
      <video:title>{escape(name)}｜{escape(title)}</video:title>
      <video:description>{escape(audience)}營養應用與田間量化對照紀錄。</video:description>
      <video:content_loc>{MEDIA}/{obj}-h.mp4</video:content_loc>
      <video:publication_date>{today}</video:publication_date>
    </video:video>
  </url>"""
            )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n'
        + "\n".join(entries)
        + "\n</urlset>\n"
    )
    (root / "video-sitemap.xml").write_text(xml, encoding="utf-8")
