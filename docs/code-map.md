# 程式碼地圖

2026-12-28 依 `duet/2026-12-28-portfolio-merge` 現況整理（GTA6 v14＋無障礙修正＋全站改版）。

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

1. 深淺色：`<head>` 那一行先依 `localStorage.theme` → 系統設定決定 `<html data-theme>`，避免閃一下；`#themeToggle` 切換時存進 `localStorage.theme`，按鈕名稱會說「切換成淺色／深色」，並同步 `theme-color`。按上一頁回來或在別的分頁換了主題也會跟上。支援時用 View Transition 淡入淡出。
2. 語言鈕 `a.lang`：點下去才把目前看到的段落 `id` 接在網址後面，換語言後停在同一段；所以每個段落（`main section[id]`）都要有 `id`，中英頁相同。已捲到頁尾附近時以網址上的段落為準。
3. 燈箱：截圖是 `<a class="zoom" href="原圖" data-zoom>`，沒有 JS 時直接開原圖；有 JS 時開原生 `<dialog>`（焦點留在裡面、Esc 關閉、關閉後焦點回到原圖）。按住 ⌘／Ctrl／Shift 點擊照樣開新分頁；按住 Enter 不放只算一下，關掉時不捲動頁面。
4. 捲動進場：`.reveal` 元素進入畫面時淡入，只有支援 IntersectionObserver 且沒有開「減少動態效果」時才啟用（才會加 `js-reveal`），否則內容一開始就看得到。
5. 目前段落：`[data-spy]` 裡的錨點連結（首頁頂部選單、作品頁目錄），捲到哪段就加 `aria-current`。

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
| `fetch_oplay.py` | 把 oplay.cc 頁面抓進 `.oplay-cache/`（已列入 `.gitignore`）。注意來源站改版後直接 `--refresh` 可能影響 `oplay_parse.py` 相容性，新增彩蛋／資料庫改以 `scripts/extra_eggs.json`、`scripts/extra_db.json` 補充。**會連網、會寫檔** |
| `oplay_parse.py` | oplay 頁面解析（任務、本章重點、筆記、圖鑑 `data-d`／`dxc-card`／`dxa-row`、彩蛋、HUD 圖示、更新紀錄、進度總表、內文轉純文字），沒有副作用，由 `build_gta6.py` 使用 |
| `build_gta6.py` | 產生 `gta6/data.js`、`gta6/codex.js` 與 `gta6/extras.js`，並呼叫 `clean_tw.py` 注入必做清單、密碼、秘密、擴充資料庫與台灣用語清理，見下一節。**會寫檔**，除了它和 `fetch_oplay.py`，其餘腳本都是唯讀 |
| `clean_tw.py`＋`extra_eggs.json`＋`extra_db.json` | 查證後重點修訂（含第 1～4 章實測補強）、65 項各章必做清單（`CHAPTER_CHECKLISTS`）與關鍵任務提醒（`MISSION_TODOS`）、73 組第 1～4 章保險箱與門鎖密碼（`SAFE_DOOR_CODES`）、5 章無回頭點提醒（`CHAPTER_PONR`）、40 篇實用攻略與防雷分級、20 大特別互動彩蛋（`SPECIAL_SECRETS`，含 2002 VC 穿越、總統洗腦計畫、1010、颶風、紙鈔屋、不沖水等）、`extra_eggs.json`（補齊至 194 則世界彩蛋）、`extra_db.json`（55 白金獎盃、80 挑戰＋17 項解鎖載具秘技、6 日官方版本日誌與 26 條漏洞現況、220 金武與免費軍火、282 特殊／少女系／極速載具、16 服裝名錶、1010/125紅鶴/18套卡組、24 台電台 818 首曲目、9 永久能力上限、10 時間視窗、12+1 破關結局變體、雙繁中互動地圖）、移除第三方站名與系統編目雜訊並統一為台灣繁體用語，由 `build_gta6.py` 呼叫 |
| `test_site.py` | 共 119 項測試，其中 50 項（`MotionHeadlessTest`、`InteractionHeadlessTest`、`ServiceWorkerHeadlessTest`、`Gta6HeadlessTest`）要有 Chrome／Edge：`check_i18n.py` 各規則單元測試；`gta6/data.js`、`gta6/codex.js` 與 `gta6/extras.js` 結構與內容完整性（每個任務有步驟與連結、行內標記成對、`see`/`covers`/`todo`/`checklists`/`codes`/`ponr`/`minCh` 指向有效項目、40 篇筆記、55 獎盃 1/2/6/46 分級、80 挑戰 8 類各 10、20+ 特別彩蛋、190+ 世界彩蛋、115+ 圖文關卡、24 電台、13 結局變體、26 漏洞現況、不含第三方站名／常見陸詞／殘缺空白句、搜尋嚴禁索引 `endingVariants`、`innerHTML` 僅限靜態 SVG）；離線檔案清單（快取版號不低於 31 ＋ `./extras.js`）、不在 sitemap；`oplay_parse.py`、`build_gta6.py`、`clean_tw.py` 的解析、合併與清洗規則；12 頁本機連結與圖片存在性；sitemap 與 `.gitignore` 檢查 |
| `cdp.mjs`＋`motion_probe.mjs`、`interaction_probe.mjs`、`sw_probe.mjs`、`gta6_probe.mjs` | 開無頭 Chrome／Edge 實測，印出 JSON 給 `test_site.py` 判斷 |
| `mini_dom.mjs`＋`mini_css.mjs`＋`gta6_dom_probe.mjs` | 不用瀏覽器的實測：把 `gta6/index.html` 整個跑在自寫的迷你 DOM 上（選擇器、事件、焦點、`localStorage`、hash 路由），再算每段字的顏色與定位。只支援這兩邊用到的寫法，遇到不認得的選擇器會直接報錯；不算版面。給 `Gta6FusionTest` 用 |
| `site_dom_probe.mjs` | 同一套迷你 DOM，跑主站 12 頁與 `404.html`（真的執行 `site.js`、套 `style.css`）。給 `test_redesign.py` 的 `RedesignFusionTest` 用；後面加一個資料夾路徑可以改跑別的版本來對照 |
| `gta6_compare.mjs` | 比對兩份 `gta6/index.html`：每一頁的文字、按鈕、連結、欄位少了什麼；`--click` 再把按鈕同步按一輪，比畫面與存下來的進度。改版或合併後拿來確認內容沒掉 |
| `test_redesign.py` | 改版後的靜態檢查：每頁一個 `h1`、跳到主要內容、`lang`、說明、canonical／hreflang、分享圖存在且 1200×630、圖片都有 alt 與寬高、srcset 檔案存在、不載外部字型、JSON-LD 解析得了、id 不重複、錨點對得到、有燈箱就有 `dialog#lb`；`RedesignFusionTest`：burn 的主站修正在新版型上仍有效（語言切換停在同一段、主題跟上、燈箱鍵盤操作、對比、列印、觸控 44px、放大時頂部列不蓋住內文）；`style.css` 深淺兩組文字對比都 ≥ 4.5:1；`404.html` noindex 且資源存在 |

資料流：

```
index.html、work-*.html ─┐
en/index.html、en/work-*.html ─┴▶ check_i18n.parse()：數字、圖片、作品頁連結、連回中文頁的連結
                                    └▶ num_diff()／diff() 比較 ─▶ main() 印出 ✓／✗ 與結束碼
主站 12 頁、sitemap.xml、robots.txt、隱藏區 HTML ─▶ test_site.SiteTest
```

## gta6/（攻略 PWA）

```
.oplay-cache/（5 章 130 個任務、章節速查、筆記、圖鑑、彩蛋、HUD、更新、進度表）＋ extra_eggs.json ＋ extra_db.json ─┐
                                                                                                                  ├▶ scripts/build_gta6.py ─▶ scripts/clean_tw.py ─▶ gta6/data.js ＋ codex.js ＋ extras.js ─▶ gta6/index.html
圖文截圖攻略（已對齊第 1～4 章，共 119 關 716 張圖）─▶ OpenCC s2twp 簡轉繁 ───────────────────────────────────────┘
```

| 檔案 | 作用 |
|---|---|
| `index.html` | 整個 App（CSS、JS 都內嵌，約 320 KB），採 **GTA VI 官方雷奧尼達視覺主題**（Vice Night 深色霓虹＋Ocean Beach 裝飾藝術淺色模式、5 章專屬地區觀光明信片插畫橫幅與動態環境光暈、進場 VI 標誌動畫、捲動視差與進場交錯動畫、過關霓虹粒子慶祝特效、保險箱密碼鍵盤與特效開關）結合垂直時間軸分關卡片風格（時間軸抽屜／桌機側欄＋目前關卡 sticky bar＋scroll-spy＋關卡收合／展開／全部摺疊工具列＋私人筆記＋防雷引擎）。**底部 5 個導覽分頁**：章節（`#/`）／清單（`#/checklists`）／工具（`#/tools`）／百科（`#/wiki`）／搜尋（`#/search`），頂欄左側在根分頁為設定鈕（`#/settings`）、內頁為返回鈕。完整 hash 路由：`#/` 章節總覽、`#/book/<章>` 章節攻略、`#/m/<任務ID>?md=s\|p&p=<序號>` 開啟關卡、`#/ch/<章>?r=<區塊>-<列>` 本章速查、`#/checklists?t=chap\|miss\|trophy\|chal\|progress&ch=<章>` 5 子分頁清單中心（含 55 白金獎盃追蹤器〔防雷隱藏章節盃可單點〕與 80 項挑戰＋5/10/80 解鎖載具秘技，相容 `#/progress`、`#/index`）、`#/tools` 工具總匯（`#/tools/clock` 18 分鐘感情保鮮倒數計時器與 24H 時間視窗、`#/tools/stats` 9 大能力上限雙主角分配器、`#/tools/radio` 電台 24 台 818 曲目搜歌器、`#/endings` 無劇透條件模擬器＋記憶體二段式防雷 12+1 結局展開、`#/codes` 密碼速查、`#/collect-hub?t=1010\|flm\|cards\|sum` 1010 壁畫・125 紅鶴計數・18 套卡組＋雙繁中互動地圖捷徑）、`#/gold-weapons`（220 把金武與免費軍火）、`#/special-vehicles`（282 台特殊／少女系 16 車／極速 5 車）、`#/outfits`（16 套隱藏服裝＆名錶）、`#/secrets?hl=<ID>`（20 大特別彩蛋玩法）、`#/wiki?t=guides\|codex` 百科中心（相容 `#/notes`、`#/codex`、`#/more`）、`#/codex/<分類>?hl=<ID>`、`#/eggs`、`#/hud`、`#/updates`（官方版本日誌＋4 態秘技漏洞篩選）、`#/n/<代號>`（40 篇實用攻略）、`#/search?q=`、`#/settings`。資料文字一律用 DOM 方法（`h()`、`rich()`、`textContent`），`EXTRAS.endingVariants` 嚴禁進入搜尋 |
| `data.js` | `window.GUIDE`，**由腳本產生，不要手改**（約 883 KB）。`chapters` → `missions`（5 章 199 個任務，含 130 個逐步攻略與 119 個圖文截圖共 716 張圖，`steps`／`keys`／`stuck`／`todo`／`ponr`、`blocks`／`ytags`、`see`／`seeLabel`／`covers` 用於一對多對應）、每章 `info` 與 `ponr`；`checklists`（6 組共 65 項）、`codes`（73 組密碼）、`endingGuide`（無劇透 8 結局條件與 7 項準備檢核）、`secrets`（20 大特別彩蛋）、`notes`（40 篇，含 `minCh` 防雷分級）、`noteCats`、`progress`（100%／白金總表）、`aliases`、`trophies`、`optionals` |
| `codex.js` | `window.CODEX`，**由腳本產生，不要手改**（約 300 KB），動態載入（`ensureCodex()`）。含 `groups`、`cards`（23 分類 1,263 則，含完整 **55 座白金獎盃**〔白金 1／金 2／銀 6／銅 46〕、**80 項挑戰**〔8 類各 10〕與 61 組秘技，不複製原站圖鑑圖片）、`eggs`（194 則全地圖彩蛋與奇遇）、`hud`（27 個畫面圖示）、`updates`（6 日 12 則官方更新日誌，含 `01.003.001` 與 `ver` 版號） |
| `extras.js` | `window.EXTRAS`，**由腳本產生，不要手改**（約 188 KB），按需延遲載入（`ensureExtras()`）。含 `goldWeapons`（220）、`specialVehicles`（282，含少女系 16 台與極速 Top 5）、`outfits`（16）、`collectGuides`（1010 壁畫 5 處＋125 古柯鹼紅鶴分區＋18 套 480 張卡組＋10 類總表）、`radio`（24 台 818 首歌曲）、`glitches`（26 條秘技與漏洞現況）、`challengeCheats`（17 項挑戰里程碑解鎖載具）、`statAlloc`（9 項永久能力上限）、`timeWindows`（10 個遊戲 24H 時間視窗）、`endingVariants`（12+1 種已破關完整結局，只在二段防雷解除後載入）、`maps`（8 組雙繁中互動地圖捷徑） |
| `sw.js` | 離線（快取名稱一律 `gta6-` 開頭，目前 `gta6-guide-v31`；這是快取版號，和內容版本 v14 分開算。activate 只清自己前綴的舊快取，因為同網域的 `neko/`、`xmas-play-2026/` 共用 `caches`）：預快取 `index.html`、`data.js`、`codex.js`、`extras.js` 與圖示，有網路先抓新版（3 秒逾時退回快取）；伺服器回錯誤時也用快取；截圖看過即暫存（上限 850 張，no-cors opaque 回應；存到圖床錯誤頁時，頁面會帶 `?r=` 重抓一次蓋掉） |
| `manifest.webmanifest`、`icons/` | 安裝到主畫面用 |

`scripts/` 裡跟它有關的六份檔案：`fetch_oplay.py`、`oplay_parse.py`、`build_gta6.py`、`clean_tw.py`、`extra_eggs.json`、`extra_db.json`。

**資料怎麼合併**：以 oplay 的順序（官方順序、台灣官方譯名、5 章 130 個任務）為骨架；`YOUMIN_TO_SLUG` 把圖文任務對到 oplay 代號（涵蓋第 1～4 章共 119 關 716 張圖），對上的就把圖文截圖掛到同一個任務，且不覆蓋原本的主線類型；若圖文一個段落涵蓋多個 oplay 任務（如「買槍、理髮、買衣服」），`YOUMIN_TO_SLUG` 填多個 slug 的 tuple，圖文掛在第一個並記 `covers`，其餘任務記 `see`／`seeLabel` 顯示跳轉橫幅。支線、搶劫、陌生人插在它前一個已對上的任務後面；漏標標籤但有截圖的任務（如 D7、D9）仍保留為任務。最後由 `clean_tw.py` 套用實測修訂、融合 `extra_eggs.json` 與 `extra_db.json`、移除外站雜訊與作者預告、統一台灣用語並寫出 `data.js`、`codex.js` 與 `extras.js`。

- 進度都經過 `LOADERS`（讀，型別不對就當空的；別的分頁改了也重讀）與 `persist()`（寫，存不進去會跳提示）。**新增存檔鍵要兩邊都加**，再加進 `backupCode()`／`restoreCode()` 與「重設進度」。
- 按下去會重畫的按鈕用 `keepFocus(重畫函式)` 包起來，鍵盤與讀屏的位置才不會掉回頁首；整頁重畫用 `redrawView()`。分類鈕用 `role="group"` 加 `aria-pressed`，不要寫 `role="tab"`。
- 文字顏色用色票（`--accent`、`--bad`、`--tier-*`…），不要寫死色碼；淺色有自動與手動兩份、列印一份，新增色票三處都要加。
- 瀏覽器儲存（`localStorage`，鍵都以 `gta6.` 開頭）：`done`、`fav`、`ticks`、`steps`、`col`（圖鑑／彩蛋／密碼／55 獎盃／80 挑戰）、`exCol`（金武／特車／服裝／1010 壁畫／收藏卡套組）、`flamingo`（0–125 隻紅鶴計數，與 100% 總表同步）、`statAlloc`（9 大能力上限雙主角分配）、`romTimer`（18 分鐘感情倒數狀態 `{endAt, remMs, alert}`）、`pcounts`、`memos`、`spoil`、`spoilInner`、`pos`、`fs`、`theme`、`imgs`、`stepsOn`／`swipe`／`awake`／`fx`、`open`。設定頁「備份進度」輸出 `GTA6:` 開頭的 **v3 備份碼**（含 `exCol`、`flamingo`、`statAlloc`），還原時向下相容 v1 與 v2。
- 任務 ID：oplay 的任務用 `p-<oplay 代號>`（`p-gone-fishing`），其餘獨有關卡用原編號（`y-1468083467`）。**加／改 `YOUMIN_TO_SLUG` 對照會讓任務從 `y-` 變成 `p-`，舊 ID 要有對照：** `LEGACY_Y_IDS`、`LEGACY_P_IDS`，輸出的 `aliases` 讓頁面啟動時把舊進度轉成新 ID。
- 步驟標記與閱讀位置存的是「段落內容的雜湊」（`data-k`），不是段落序號，來源改文章、插圖時不會錯位；找不到時退回序號。
- 圖片直接引用 `img1.gamersky.com`，不複製進 repo。`_S.jpg` 是 600 寬縮圖（約 25KB），去掉 `_S` 是原圖（約 100KB，點圖放大時才載）。每張圖帶寬高，頁面先用 `aspect-ratio` 留好位置。
- **圖床有防盜連結：請求帶 Referer（連自己網站的都算）會 403，不帶才正常。** 所以 `<head>` 有 `<meta name="referrer" content="no-referrer">`，每個 `<img>`、`fetch` 也都明確設 no-referrer。新加任何載圖的地方都不能漏。
- 圖片離線的限制：截圖沒有 CORS，只能存成 opaque 回應，瀏覽器配額每張估計約 7MB，不保證存得滿全部圖片。`sw.js` 存不進去時會丟掉最舊的 15 張再試；下載完頁面會比對實際存了幾張並告知。文字、圖鑑與擴充資料庫全在 `data.js`、`codex.js` 與 `extras.js`，一定能離線看。
- 互動地圖不複製，僅於「百科」與「工具」外連至雙繁中網頁互動地圖。

**來源更新內容時**：

1. 如使用既有快取可跳過抓取，直接使用 `.oplay-cache/`、`scripts/extra_eggs.json` 與 `scripts/extra_db.json`（注意若來源 HTML 大改版，`fetch_oplay.py --refresh` 前請先確認解析規則相容性）。
2. 第一次要裝簡轉繁套件：`py -3 -m pip install opencc-python-reimplemented`（只有重新產生資料時才要）。然後執行 `py -3 scripts/build_gta6.py <攻略快照或來源> .oplay-cache gta6/data.js`；自動經過 `clean_tw.py` 清理並輸出 `data.js`、`codex.js`、`extras.js`。新對應的（繁體）中文名加進 `YOUMIN_TO_SLUG`（一對多用 tuple）；沒對上的主線任務腳本會印警告。
3. 把 `gta6/sw.js` 的 `CACHE` 版本號加 1（並視圖片總數調整 `IMG_MAX`），已安裝的 PWA 才會收到新內容。
4. 跑測試（`unittest` + `check_i18n.py`），push。

## 改東西時

- 改了中文頁要同步英文頁，跑 `py -3 scripts/check_i18n.py`。
- 新增作品頁要一起改：兩種語言的頁面、兩個首頁的作品卡片、`sitemap.xml`、每頁的 `hreflang`、`og/` 兩張分享圖，以及前後作品頁的 `.pager`。`test_site.py` 會檢查 sitemap 和頁面對不對得上。
- `math-logic/`、`neko/` 在 `math-logic-games` 改，再用它的 `deploy.sh` 同步，不要直接改這裡。
