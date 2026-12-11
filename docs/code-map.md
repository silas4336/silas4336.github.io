# 程式碼地圖

2026-11-26 依 `main` 現況整理；2026-12-11 依 `duet/portfolio-redesign` 的改版更新主站部分。

## 整體架構

```
GitHub Pages ◀── main 分支（整個 repo 原樣發佈，.nojekyll）
├── 主站（在這個 repo 直接手寫維護）
│   ├── index.html、work-*.html        中文
│   ├── en/index.html、en/work-*.html  英文（檔名一一對應）
│   ├── style.css、site.js             12 頁與 404.html 共用
│   ├── 404.html                       找不到頁面（中英並列、noindex）
│   ├── og/                            每頁的分享預覽圖 1200×630
│   └── assets/                        截圖；-zh／-en 結尾是分語言的同一張圖；thumb/ 是寬 800 的縮圖
├── math-logic/、neko/                 由 math-logic-games 的 deploy.sh 同步進來（部署工作區 ../_site_deploy）
├── gta6/                              個人用 GTA 6 攻略 PWA，noindex、不進 sitemap
├── scripts/                           本機檢查，不影響網站
└── .github/                           duet/ 分支的截圖、視覺回歸與 Lighthouse 工作流程（workflows/visual-check.yml、visual/*.cjs）
```

沒有 JavaScript 框架、沒有建置。主站共用一支 `site.js`，每頁 `<head>` 另有一行內嵌的主題判斷。

## 主站頁面

版型是「產品介面」風格：截圖當主角、卡片式、資訊好掃讀。字型用系統字（不載入 Google Fonts），深淺色各一組配好的值，寫在 `style.css` 開頭的 `:root` 與 `:root[data-theme="dark"]`。

| 頁面 | 組成 |
|---|---|
| 共同 | `.skip` 跳到主要內容 → `header.top`（`.brand`、`nav.sections` 三個段落、`nav.tools` 語言切換與 `#themeToggle`）→ `main#main` → `footer`（聯絡方式與截圖來源說明） |
| `index.html` | `.hero`（介紹＋`.scope` 三條產品線卡片）→ `.wins` 三張「改動前後」卡片（內容都出自作品頁原文，各自連到出處段落）→ `#work`、`#side` 兩區 `.grid` 作品卡片（`li.feature` 佔整列、`li.small` 個人專案）→ `#experience` `.timeline` |
| `work-*.html` | `.crumbs` 麵包屑 → `.case-head`（標題、引言、`dl.facts` 角色／期間／範圍／工具）→ 有的頁面有 `.case-hero` 開頭大圖 → `.case-body`（`article` 裡一段一個 `.chapter`，截圖放 `.gallery`；右側 `.toc` 本頁目錄，960px 以下隱藏）→ `.pager` 上一個／下一個專案 → `dialog#lb` 燈箱 |

`site.js`（`defer` 載入）：

1. 深淺色：`<head>` 那一行先依 `localStorage.theme` → 系統設定決定 `<html data-theme>`，避免閃一下；`#themeToggle` 切換時存進 `localStorage.theme`，按鈕名稱會說「切換成淺色／深色」，並同步 `theme-color`。支援時用 View Transition 淡入淡出。
2. 燈箱：截圖是 `<a class="zoom" href="原圖" data-zoom>`，沒有 JS 時直接開原圖；有 JS 時開原生 `<dialog>`（焦點留在裡面、Esc 關閉、關閉後焦點回到原圖）。按住 ⌘／Ctrl／Shift 點擊照樣開新分頁。
3. 捲動進場：`.reveal` 元素進入畫面時淡入，只有支援 IntersectionObserver 且沒有開「減少動態效果」時才啟用（才會加 `js-reveal`），否則內容一開始就看得到。
4. 目前段落：`[data-spy]` 裡的錨點連結（首頁頂部選單、作品頁目錄），捲到哪段就加 `aria-current`。

換頁轉場用 CSS `@view-transition`（同站換頁淡入淡出；首頁的官網、MaiGPT 卡片截圖會移到作品頁開頭大圖，靠 `.vt-website`、`.vt-maigpt`）。系統開了減少動態效果時全部關掉。

瀏覽器儲存只有 `localStorage.theme`（`light`／`dark`）。

## 中英版對應與 SEO

- 每頁 `<head>` 有 `<link rel="alternate" hreflang="zh-Hant|en|x-default">` 互相指向。
- 頁內的語言切換按鈕帶 `hreflang`，是英文頁唯一可以連回中文頁的連結。英文頁連到 `../assets/` 的截圖原圖不算連回中文頁。
- 每頁有 `canonical`、Open Graph 與 Twitter 卡片標籤，分享圖是 `og/` 裡該頁自己的那張；首頁有 `Person`、作品頁有 `BreadcrumbList` 的 JSON-LD。
- `sitemap.xml` 只列主站 12 頁；`robots.txt` 指向 sitemap。`math-logic/`、`neko/` 不擋 robots，改成每頁自己帶 `noindex`。

## 檢查腳本（`scripts/`）

| 檔案 | 作用 |
|---|---|
| `check_i18n.py` | 逐對比較中英頁：內文數字（`eight` 也能對上 `8`，年份與日期不比）、圖片檔（忽略 `-zh`／`-en`）、作品頁連結、英文頁不連回中文頁（`../`、`/en/` 以外的站內絕對路徑或完整網址，`hreflang` 除外）。`main(root)` 回傳結束碼，有不一致回 1 |
| `fetch_oplay.py` | 把 oplay.cc 的 62 頁（5 章、筆記索引＋28 篇筆記、圖鑑索引＋23 分類、彩蛋、圖示全解、更新紀錄、進度清單）抓進 `.oplay-cache/`（已列入 `.gitignore`）。**會連網、會寫檔** |
| `oplay_parse.py` | oplay 頁面解析（任務、本章重點、筆記、圖鑑 `data-d`／`dxc-card`／`dxa-row`、彩蛋、HUD 圖示、更新紀錄、進度總表、內文轉純文字），沒有副作用，由 `build_gta6.py` 使用 |
| `build_gta6.py` | 產生 `gta6/data.js` 與 `gta6/codex.js`，並呼叫 `clean_tw.py` 注入必做清單與台灣用語清理，見下一節。**會寫檔**，除了它和 `fetch_oplay.py`，其餘腳本都是唯讀 |
| `clean_tw.py` | 查證後重點修訂、53 項各章必做清單（`CHAPTER_CHECKLISTS`）與關鍵任務提醒（`MISSION_TODOS`）、26 組保險箱與門鎖密碼（`SAFE_DOOR_CODES`）、5 章無回頭點提醒（`CHAPTER_PONR`）、29 篇實用攻略防雷分級（`NOTE_META`）與免費獨特武器專文（`EARLY_WEAPONS_NOTE`，含第 3 章限時獨特手槍）、移除第三方站名與系統編目雜訊、統一為台灣繁體用語，由 `build_gta6.py` 呼叫 |
| `test_redesign.py` | 改版後的靜態檢查：每頁一個 `h1`、跳到主要內容、`lang`、說明、canonical／hreflang、分享圖存在且 1200×630、圖片都有 alt 與寬高、srcset 檔案存在、不載外部字型、JSON-LD 解析得了、id 不重複、錨點對得到、有燈箱就有 `dialog#lb`；`style.css` 深淺兩組文字對比都 ≥ 4.5:1；`404.html` noindex 且資源存在 |
| `test_site.py` | `check_i18n.py` 各規則的單元測試（暫存資料夾假頁面）；`gta6/data.js` 與 `gta6/codex.js` 結構與內容完整性（每個任務有步驟與連結、行內標記成對、`see`/`covers`/`todo`/`checklists`/`codes`/`ponr`/`minCh` 指向有效項目、不含第三方站名或常見陸詞／生硬用語、筆記、圖鑑不收原站圖片）、離線檔案清單、不在 sitemap；`oplay_parse.py`、`build_gta6.py`、`clean_tw.py` 的解析、合併與清洗規則；12 頁本機連結與圖片都存在；sitemap 與主站頁面一致；robots.txt；隱藏區（含 `gta6/`）每頁有 noindex；`.gitignore` 擋住快取與 `.env`，且版控裡沒有這些檔 |

資料流：

```
index.html、work-*.html ─┐
en/index.html、en/work-*.html ─┴▶ check_i18n.parse()：數字、圖片、作品頁連結、連回中文頁的連結
                                    └▶ num_diff()／diff() 比較 ─▶ main() 印出 ✓／✗ 與結束碼
主站 12 頁、sitemap.xml、robots.txt、隱藏區 HTML ─▶ test_site.SiteTest
```

## gta6/（攻略 PWA）

```
oplay.cc（5 章 130 個任務、章節速查、28 篇實用攻略、23 圖鑑分類、彩蛋、HUD、更新、進度表）
  ─▶ scripts/fetch_oplay.py ─▶ .oplay-cache/（本機快取，不進版控）─┐
                                                                    ├▶ scripts/build_gta6.py ─▶ scripts/clean_tw.py ─▶ gta6/data.js ＋ gta6/codex.js ─▶ gta6/index.html
遊民星空原站圖文（gamersky.com，截圖圖文，已至第 2 章 D9）─▶ OpenCC s2twp 簡轉繁 ────┘
```

| 檔案 | 作用 |
|---|---|
| `index.html` | 整個 App（CSS、JS 都內嵌），採 **GTA VI 官方雷奧尼達視覺主題**（Vice Night 深色霓虹＋Ocean Beach 裝飾藝術淺色模式、5 章專屬地區觀光明信片插畫橫幅與動態環境光暈、進場 VI 標誌穿梭動畫約 2.35 秒、捲動視差與進場交錯動畫、游標鏡面光澤、過關霓虹粒子慶祝特效、保險箱密碼霓虹掃光鍵盤與「視覺特效與動畫」開關）結合垂直時間軸分關卡片風格（深色垂直時間軸抽屜／桌機側欄附脈動定位光點＋「進度」徽章＋篩選與快速跳轉、旗標章節 A～E、頂端 sticky 目前關卡列含序數、進度一鍵定位鈕與 scroll-spy、單張關卡雙向收合／展開＋章節頂部「收起已完成／全部收起」工具列、`content-visibility:auto`、關鍵任務內嵌可勾選「這關前後提醒」、5 章無回頭點紅框警告、每關私人筆記編輯與顯示）。各分組與列表頁（首頁章節、章節速查含區塊錨點跳轉、分章清單、100% 檢核、特別彩蛋、實用攻略、彩蛋地點、畫面圖示、更新紀錄）均提供摺疊卡片與「全部展開／全部收起」鈕。內建**防雷保護引擎**（頂欄盾牌按鈕隨時切換，預設依已完成任務自動追蹤章節並於章節終點過關自動解鎖下一章，並支援手動鎖章／關閉／同章未到任務先折疊，跨總覽、章節攻略、分章清單、密碼速查、百科與搜尋全面防雷）。底部 4 頁：章節（`#/`）／清單（`#/checklists`）／百科（`#/wiki`）／搜尋（`#/search`），頂欄左側在根分頁為設定鈕（`#/settings`）、內頁為返回鈕。完整 hash 路由：`#/` 章節總覽、`#/book/<章>` 章節任務攻略、`#/m/<任務ID>?md=s\|p&p=<序號>` 開啟該章任務攻略並捲至對應關卡、`#/ch/<章>?r=<區塊>-<列>` 本章速查、`#/checklists?t=chap\|miss\|trophy\|progress&ch=<章>` 分章清單中心（相容 `#/progress`、`#/index`）、`#/endings` 無劇透結局路線條件與準備檢核、`#/secrets?hl=<ID>` 10 大特別互動彩蛋與隱藏玩法（含 2002 VC 12 站逐站打勾清單）、`#/codes?ch=<章>&hl=<ID>` 保險箱與門鎖密碼速查、`#/wiki?t=guides\|codex` 百科中心（相容 `#/notes`、`#/codex`、`#/more`）、`#/codex/<分類>?hl=<ID>` 圖鑑分類、`#/eggs?hl=<ID>` 彩蛋、`#/hud?hl=<ID>` 畫面圖示全解、`#/updates` 更新紀錄、`#/n/<代號>` 實用攻略、`#/search?q=` 全站搜尋、`#/settings` 設定。資料文字一律用 DOM 方法放進頁面，不用 `innerHTML`；`**粗體**`、`⟦按鍵⟧` 兩種標記由 `rich()` 轉成 `<strong>`、`<kbd>` |
| `data.js` | `window.GUIDE`，**由腳本產生，不要手改**（約 724KB）。`chapters` → `missions`（`steps`／`keys`／`stuck`／`todo`／`ponr`、`blocks`／`ytags`、`see`／`seeLabel`／`covers` 用於一對多對應）、每章 `info`（本章速查）與 `ponr`（無回頭點資訊）；另有 `checklists`（6 組共 53 項可勾必做清單）、`codes`（26 組保險箱與門鎖密碼）、`endingGuide`（無劇透 8 結局條件與 7 項準備檢核）、`secrets`（10 大特別互動彩蛋與可勾步驟）、`notes`（31 篇，含 `minCh` 防雷分級）、`noteCats`、`progress`（100%／白金總表）、`aliases`、`trophies`、`optionals` |
| `codex.js` | `window.CODEX`，**由腳本產生，不要手改**（約 260KB），首次渲染後於閒置時或進入百科圖鑑／搜尋／100% 進度時動態載入，避免拖慢首屏。含 `groups`、`cards`（23 分類 1,250 則，含載具／武器數值與 61 組秘技，不複製原站圖鑑圖片）、`eggs`（64 個彩蛋，含 2002 VC 傳送門、地獄撒旦與 2 個隱藏電台）、`hud`（27 個畫面圖示說明）、`updates`（更新紀錄） |
| `sw.js` | 離線（`gta6-guide-v12`）：預快取 `index.html`、`data.js`、`codex.js` 與圖示，有網路先抓新版（3 秒逾時退回快取）；截圖看過即暫存（上限 350 張，no-cors opaque 回應） |
| `manifest.webmanifest`、`icons/` | 安裝到主畫面用 |

`scripts/` 裡跟它有關的四支：`fetch_oplay.py`（客氣地爬 oplay：62 頁，間隔 1 秒，遵守 robots.txt，已抓過的不重抓）、`oplay_parse.py`（純文字＋小標記解析）、`build_gta6.py`（讀快取與遊民頁面，合併並呼叫 `clean_tw.py` 產出 `data.js` 與 `codex.js`）、`clean_tw.py`（台灣用語正規化、清除第三方站名與編目廢話、注入查證修訂、必做清單、密碼表、無回頭點與實用攻略防雷分級）。

**資料怎麼合併**：以 oplay 的順序（官方順序、台灣官方譯名、5 章 130 個任務）為骨架；`YOUMIN_TO_SLUG` 把遊民任務對到 oplay 代號，對上的就把遊民截圖掛到同一個任務，且不覆蓋原本的主線類型；若遊民一個段落涵蓋多個 oplay 任務（如「買槍、理髮、買衣服」），`YOUMIN_TO_SLUG` 填多個 slug 的 tuple，圖文掛在第一個並記 `covers`，其餘任務記 `see`／`seeLabel` 顯示跳轉橫幅。遊民獨有的支線、搶劫、陌生人插在它前一個已對上的任務後面；遊民漏標標籤但有截圖的任務（如 D7、D9）仍保留為任務。最後由 `clean_tw.py` 套用查證修訂、移除外站雜訊與作者預告、統一台灣用語並注入 `checklists`、`codes`、`ponr`、攻略防雷分級與任務 `todo`。

- 瀏覽器儲存（`localStorage`，鍵都以 `gta6.` 開頭）：`done` 已完成任務 ID、`fav` 收藏、`ticks` 各章必做清單（`chk.*`）與會錯過項目勾選、`steps`（任務 ID → 已標記步驟的內容雜湊）、`col` 圖鑑／彩蛋／密碼已收集 ID、`pcounts` 100% 檢核表的計數與旗標、`memos` 各任務私人筆記、`spoil` 防雷上限（`"auto"`／`1..5`／`"off"`）、`spoilInner` 同章未到任務折疊開關、`pos` 上次閱讀位置、`fs` 字級、`theme`、`imgs` 是否載入圖片、`stepsOn`／`swipe`／`awake`／`fx` 四個開關、`open` 目錄展開的章節。設定頁的「備份進度」輸出 `GTA6:` 開頭的 v2 備份碼（包含 `ticks`、`col`、`pcounts`、`memos`、`spoil`、`spoilInner`），還原時向下相容舊版 v1。
- 任務 ID：oplay 的任務用 `p-<oplay 代號>`（`p-gone-fishing`），只有遊民有的用遊民的編號（`y-1468083467`）。來源改標題、補內容時 ID 都不變，已勾選進度不會跑掉。**加／改 `YOUMIN_TO_SLUG` 對照會讓遊民任務從 `y-` 變成 `p-`，舊 ID 要有對照：** `LEGACY_Y_IDS`、`LEGACY_P_IDS`，輸出的 `aliases` 讓頁面啟動時把舊進度轉成新 ID。
- 步驟標記與閱讀位置存的是「段落內容的雜湊」（`data-k`），不是段落序號，來源改文章、插圖時不會錯位；找不到時退回序號。
- 圖片直接引用 `img1.gamersky.com`，不複製進 repo。`_S.jpg` 是 600 寬縮圖（約 25KB），去掉 `_S` 是原圖（約 100KB，點圖放大時才載）。每張圖帶寬高，頁面先用 `aspect-ratio` 留好位置。
- **圖床有防盜連結：請求帶 Referer（連自己網站的都算）會 403，不帶才正常。** 所以 `<head>` 有 `<meta name="referrer" content="no-referrer">`，每個 `<img>`、`fetch` 也都明確設 no-referrer。新加任何載圖的地方都不能漏。
- 圖片離線的限制：截圖沒有 CORS，只能存成 opaque 回應，瀏覽器配額每張估計約 7MB，不保證存得滿全部圖片。`sw.js` 存不進去時會丟掉最舊的 15 張再試；下載完頁面會比對實際存了幾張並告知。文字（任務步驟、必做清單、章節速查、實用攻略、圖鑑、彩蛋、HUD、更新紀錄）全在 `data.js` 與 `codex.js`，一定能離線看。
- 互動地圖不複製，僅於「百科」與各項目外連至網頁互動地圖。

**來源更新內容時**：

1. `py -3 scripts/fetch_oplay.py --refresh` 重抓 oplay（約 1 分鐘）。
2. 第一次要裝簡轉繁套件：`py -3 -m pip install opencc-python-reimplemented`（只有重新產生資料時才要）。然後 `py -3 scripts/build_gta6.py`（遊民頁面線上抓；oplay 讀快取；自動經過 `clean_tw.py` 清理與注入清單）。新寫的任務若已有對應，把（繁體）中文名加進 `YOUMIN_TO_SLUG`（一對多用 tuple）；沒對上的主線任務腳本會印警告。
3. 把 `gta6/sw.js` 的 `CACHE` 版本號加 1，已安裝的 PWA 才會收到新內容。
4. 跑測試（`unittest` + `check_i18n.py`），push。

## 改東西時

- 改了中文頁要同步英文頁，跑 `py -3 scripts/check_i18n.py`。
- 新增作品頁要一起改：兩種語言的頁面、兩個首頁的作品卡片、`sitemap.xml`、每頁的 `hreflang`、`og/` 兩張分享圖，以及前後作品頁的 `.pager`。`test_site.py` 會檢查 sitemap 和頁面對不對得上。
- `math-logic/`、`neko/` 在 `math-logic-games` 改，再用它的 `deploy.sh` 同步，不要直接改這裡。
