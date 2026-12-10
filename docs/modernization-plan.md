# 活力得®（Richtrong）雙官網現代化與品牌記憶升級改造藍圖（Phase 1 Plan）

> 日期：2026-12-10
> 依據：`pva_brief_richtrong_dual_site.md`
> 規範基準：`GoogleChrome/modern-web-guidance@1.0.1` ＋ 本機對外文案閘 `public_copy_lint.py`

---

## 1. 環境前置與靜態掃描基線

- **Node.js 版本**：`v24.16.0`（符合 `>= 22` 要求）。
- **Modern Web Guidance 檢索指南 ID**：
  - `dialog`
  - `declarative-dialog-popover-control`
  - `animate-to-from-top-layer`
  - `improve-next-page-load-performance`（Speculation Rules API）
  - `cross-document-transitions`（View Transitions API）
  - `validate-input-after-interaction`（`:user-invalid` + `autocomplete`）
  - `responsive-design` / `css-layout`（`@container`、CSS Anchor Positioning）
- **`legacy-scan` 實測結果**：
  - **`richtrong.com`（`D:\LLM\temp\drafts\richtrong-sci-20261118`）**：命中 **2 項**
    1. `declarative-dialog-popover-control`：`assets/site.js:195`（純 JS click listener 僅呼叫 `dialog.close()`）→ 改以宣告式 `commandfor` / `command="close"` 取代，並保留 feature-detect 漸進增強降級。
    2. `dialog`：`assets/site.js:196`（手寫 backdrop click 關閉 `<dialog>`）→ 改為原生 `<dialog closedby="any">` 搭配 `"closedBy" in HTMLDialogElement.prototype` 條件降級。
  - **`v.feed-pet.com` 產生器（`D:\LLM\ops\agent_training\v2_motion\web`）與產出站（`V2_PILOT\web\site`）**：命中 **0 項**。

---

## 2. 雙站程式碼邊界與依賴清查

| 維度 | 海外／台港澳主官網 (`richtrong.com`) | 中國內地專屬官網 (`v.feed-pet.com`) |
| :--- | :--- | :--- |
| **本地專案路徑** | `D:\LLM\temp\drafts\richtrong-sci-20261118` | 產生器：`D:\LLM\ops\agent_training\v2_motion\web`<br>產出目錄：`D:\LLM\temp\drafts\HUOLIDE_NOMI_NIGHT10_20261107\V2_PILOT\web\site` |
| **核心建置腳本** | `build_site.py`、`build_en.py`、`site_data.py`、`en_content.json`、`assets/site.css`、`assets/site.js` | `build_site.py`、`home_v3.py`、`pages_v3.py`、`migrate_hans.py`、`site_config.json`、`video_points.py` |
| **現況頁面數與語系** | 49 頁 HTML：`zh-Hant` 27 頁、`en` 10 頁、`zh-Hans` (`/zh-cn/`) 12 頁 | 71 頁 HTML：`zh-Hant` 48 頁、`zh-Hans` 23 頁（大量繁體與台灣詞彙混用） |
| **境外依賴掃描** | **0 筆**（無 Google Fonts / YouTube / 境外 CDN） | **0 筆**（無 Google Fonts / YouTube / 境外 CDN；須持續嚴守零境外依賴 P0 紅線） |
| **影音與靜態託管** | GitHub Pages (`richtrong.com`) + 公開 R2 (`media.feed-pet.com`) | Cloudflare Pages / 內地可達靜態託管 (`v.feed-pet.com`) + `media.feed-pet.com` |

---

## 3. 核心不變量（Invariants）與合規紅線

1. **科學與田間數據不變量（嚴禁捏造）**：
   - 專利與規模：`9 項發明專利（另追加 2 件）`、`150 萬頭隻・六縣市田間使用`、`活力得® 註冊商標・第 36751031 號`
   - 製程與品管：`連續流泰勒渦流反應器 <5% 剪切變異（傳統攪拌釜 >40%）`、`Ser-His-Asp 三聯體蛋白酶 10⁷–10¹⁰×`、`≥80% 可利用單體硅`、`2.3% HPLC 批間差`
   - 六大產品線基準：
     - `均仔旺`：PSY `21–22 → >28`、離乳重 `10kg`、斷奶 `24–48h` 發情
     - `殼力旺`：蛋殼厚 `+12–15%`、破損率 `3% → 1.5%`、產蛋率 `+2.8%`
     - `多卵壯`：受精率 `85%+`、親本增收 `650 元`
     - `長膘旺`：料肉比 `2.0` 目標、背膘 `-11.1mm`、腰肌眼 `+11.21cm²`、未消化殘渣 `-74%`
     - `足斤旺`：胸肉 `+15.24%`、出欄體重 `+3.4–3.9%`、料肉比改善 `2.5–3.2%`
     - `保苗旺`：幼蝦育成 `60% → 80%+`、規格變異係數 `12%`、午仔魚存活 `+40%`
2. **對外文案閘（`public_copy_lint.py`）紅線**：
   - 觀眾可見文字禁止出現：`痛點/痛点`、`鉤子/钩子`、`ROI`（須改白話如「每投 1 元賺回多少」「投入回報試算」）、`實證/实证`（改「田間數據」「現場使用」）、`CTA`、`受眾`、`企畫`、`SSOT`、`營業秘密真名` 等。

---

## 4. Phase 2 改造檔案與模組對應清單

### A. `richtrong.com`（`D:\LLM\temp\drafts\richtrong-sci-20261118`）
- **`build_site.py` / `build_en.py` / `site_data.py`**：
  - **Module A**：首頁加入「三角色動態切換視角」（農場經營者｜飼料配方師｜獸醫師）、「每投 1 元賺回多少」純原生互動試算機（蛋雞／肉雞／養殖蝦／育肥豬／母豬，TWD/USD 切換＋一鍵帶入諮詢表單）、四大技術護城河高對比視覺對照卡。
  - **Module B**：首屏 Hero 改為單一主推影片海報（`fetchpriority="high"`、`aspect-ratio: 16/9`、`preload="none"`）＋前 3 秒高對比標題字幕與靜音／開聲切換，其餘影片改為物種分頁按需載入；產出 WebVTT 字幕（`assets/vtt/*.vtt`）以 `<track kind="captions">` 掛載；六大產品頁改為四段式高密度結構（地域化核心結論、標準化試驗參數對照表、Blender 3D 科學短片 `<dialog>`、原生 `<details>/<summary>` 實務 FAQ，零逐字稿）。
  - **Module C**：`<html lang="zh-Hant-TW">`（英文 `/en/` 為 `lang="en"`）；移除頂部與頁尾「简 / 简体中文」與 `/zh-cn/` 重複內容入口；部署 Self-referencing Canonical ＋ 對稱跨網域 `hreflang`（`zh-Hant-TW` ↔ `zh-Hans-CN` 指向 `v.feed-pet.com` ＋ `x-default`）；新增不阻擋爬蟲的 Geo-IP 溫和引導橫幅（Popover API）；補齊 `Organization`、`Product`、`VideoObject`、`FAQPage` JSON-LD 與 `sitemap.xml` / `video-sitemap.xml`。
  - **Module D**：原生 `<dialog closedby="any">` + Top Layer 進出動畫 + `commandfor`/`command`；原生 Popover API + CSS Anchor Positioning 專業術語氣泡（PSY / FCR / HPLC）；`@container` 卡片排版；`scroll-snap-type` + `overscroll-behavior: contain` 行動端滑動；Speculation Rules API + `@view-transition`；技術顧問諮詢表單（`autocomplete` + `:user-invalid`）。
- **`assets/site.css` / `assets/site.js`**：全面配合上述模組並消除 `legacy-scan` 2 項發現。

### B. `v.feed-pet.com`（`D:\LLM\ops\agent_training\v2_motion\web` → `V2_PILOT\web\site`）
- **`home_v3.py`、`pages_v3.py`、`build_site.py`**：
  - **Module A**：首頁加入簡體三角色切換視角（养殖场经营者｜饲料配方师｜兽医师）、「每投 1 元赚回多少」人民币（RMB）互动试算机（一键带入内地技术顾问预约表单）、四大技术护城河高对比视觉对照卡。
  - **Module B**：首屏与短片卡片加入前 3 秒高对比问题字幕与明确静音／开启旁白切换键；挂载简体 WebVTT 字幕（`zh-Hans.vtt`）；六大产品专页改为四段式高密度结构（内地市场结论、标准化试验参数对照表、3D 科学短片 `<dialog>`、原生 `<details>/<summary>` 实务 FAQ，禁止口语逐字稿充数）。
  - **Module C**：全站 `<html lang="zh-Hans-CN">` 100% 简体净化与术语统一（`吳郭魚→罗非鱼`、`午仔魚→四指马鲅（午仔鱼）`、`奈米硅→纳米硅`、`游離硅→游离硅`、`離乳重→断奶重`、`料效→料肉比/饲料转化率`、`蛋雞→蛋鸡`）；补齐企业微信二维码／内地手机预约技术顾问表单与 ICP 备案号页尾规范；部署 Self-referencing Canonical 与对称跨网域 `hreflang`（`zh-Hans-CN` ↔ `zh-Hant-TW` 指向 `richtrong.com`）；补齐简体 TDK、唯一 `<h1>`、JSON-LD 與 `sitemap.xml`。
  - **Module D**：原生 `<dialog closedby="any">` + Top Layer 动画、Popover API + Anchor Positioning 术语气泡、`@container`、Speculation Rules + `@view-transition`、`:user-invalid` 表单，**100% 零境外依赖**。

---

## 5. Phase 3 驗收閘門（Definition of Done）

1. `npx modern-web-guidance@1.0.1 legacy-scan` 雙站 0 未處理高優先級發現。
2. 語系純淨度掃描：`v.feed-pet.com` 繁體字元與台灣詞彙錯誤數 `= 0`；`richtrong.com` 繁體頁簡體字元與殘留簡體入口 `= 0`；雙站 `public_copy_lint.py` 全數 PASS。
3. `v.feed-pet.com` 零境外依賴檢查（靜態檔＋瀏覽器 Network 請求）錯誤數 `= 0`。
4. SEO 與結構化資料驗收：唯一 `<h1>`、Self-referencing Canonical、對稱跨網域 `hreflang`、合法 JSON-LD（`Product`、`VideoObject`、`FAQPage`）與 `sitemap.xml` / `video-sitemap.xml`。
5. 真實瀏覽器（Playwright）Core Web Vitals、鍵盤無障礙（`Tab`/`Enter`/`Esc` + 焦點返回）與雙視窗（`390×844`、`1440×900`）零水平溢出驗收。
