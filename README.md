# richtrong.com 活力得® 品牌站

此 repo 的 `main` 分支由 GitHub Pages 提供 `richtrong.com`。`v.feed-pet.com` 是獨立的正式影音館，影片由公開 R2 網域 `media.feed-pet.com` 提供；本站只引用已發布網址，不修改影音館或 R2 物件。

## 網站架構

繁體（`/`）、簡體（`/zh-cn/`）、英文（`/en/`）各 12 頁，內容與網址一一對應：首頁、核心技術、重組脂肪酶、產品線總覽、六條產品頁、肉牛肉羊應用、影片總覽。每頁有自己的 canonical，並互列 `zh-Hant`、`zh-Hans`、`en`、`x-default`；有中國內地對應頁者另列 `zh-Hans-CN` 指向 v.feed-pet.com。瀏覽器語言不同時只提示，不自動轉址。舊方案檔名保留為 `noindex` 跳轉頁。

| 檔案 | 用途 |
| --- | --- |
| `build_site.py` | 繁體與簡體頁、sitemap、影片 sitemap、`media-sources.json` |
| `build_en.py` | 英文頁（由 `build_site.py` 呼叫；沒有英文片名的影片不列出，建置輸出會列名） |
| `ui.py` | 共用版面元件 |
| `media_catalog.py` | 讀影音館 sitemap 與頁面資料，寫成 `media_catalog.json` |
| `site_data.py`、`modern_modules.py`、`en_content.json` | 文案與產品數據 |
| `assets/brand/`、`brand_font.py`、`fonts/` | 與影音館共用的品牌層：`brand.css`、技術對照配圖、標題字體（未來熒黑，SIL OFL 1.1；每次建置只取頁面用到的字）。套用範圍見 `build_site.py` 的 `BRAND_PAGES` |
| `assets/site.css`、`assets/site.js` | 樣式與互動（`site.hans.js` 由建置產生，勿手改） |

## 影片自動帶入

`.github/workflows/sync-films.yml` 每天台灣時間 04:00 讀影音館；有新片或換版才重建、提交並發布，沒有變動就結束。也可在 GitHub 的 Actions 頁手動執行 `Sync films`。影音館一次少掉超過 10% 的影片時停止，不發布。停用方式：在 Actions 頁停用該工作流程。

## 本機建置

```powershell
pip install -r requirements.txt
python -X utf8 build_site.py            # 先讀影音館最新目錄
python -X utf8 build_site.py --offline  # 沿用上次目錄
```

諮詢信箱：`site_data.py` 的 `CONTACT_EMAIL`，用於需求單寄信鈕、頁尾與結構化資料。寄信鈕會開啟訪客自己的郵件程式，本站不收集或傳送表單資料。

首頁影片規則見 [首頁影片 SSOT](docs/HERO_CAROUSEL_SSOT.md)，圖片採用與拒用規則見 [視覺素材 SSOT](docs/VISUAL_ASSET_SSOT.md)。`main` 分支推送會更新 GitHub Pages。
