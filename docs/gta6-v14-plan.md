# GTA 6 攻略 PWA — v14 改版總計畫與接手交接文件

> 更新時間：2026-12-18  
> 適用對象：其他環境接手開發的 Agent 與維護者  
> 相關文件：[README.md](../README.md)、[docs/code-map.md](code-map.md)

## 一、原始 v14 改版總計畫（4 大模組）

本次「終極完整版（v14）」目標是在**不退步既有 ID、防雷引擎、離線 PWA 與測試**的前提下，補齊與 2026-12 中文 GTA 6 攻略對比後的內容缺口，並整合實用互動工具：

### 模組 A：資料修復與圖文更新（第 1～4 章）
- 整合 2026-12-18 最新圖文節點（延伸至第 4 章 `I1–I15`），補齊 `YOUMIN_TO_SLUG` 對應並保留所有舊有 `p-*` / `y-*` 任務 ID。
- 強化第 3～4 章重點任務說明（`p-dealers-choice`、`p-first-impressions`、`p-bad-driver`、`p-watch-it`、`p-fresh-evidence`、`p-vcia-takedown`、`p-sunset` 等）。
- 清除殘缺空白片語、第三方站名與簡體／陸詞用語，統一為台灣繁體中文。

### 模組 B：完整收集資料庫（`gta6/codex.js` ＋ 新增延遲載入 `gta6/extras.js`）
- **55 座白金獎盃**（`白金 1`／`金 2`／`銀 6`／`銅 46`，保留原有 42 個 ID 並補齊 13 個主線與白金獎盃）。
- **80 項挑戰**（戰鬥／犯罪／探索／健身／購物／運動／生存／載具 8 類各 10 項）＋ **17 項挑戰里程碑解鎖載具秘技**（各類 5/10 與 80 全制霸 `豪納斯 P-996 天煞`）。
- **官方更新紀錄與漏洞現況**：6 日 12 則官方更新日誌（含 `01.003.001` 版號標籤）＋ 26 條秘技與漏洞現況（`可用`／`待確認`／`已修正`）。
- **金色獨特武器與免費軍火**（220 把，支援分組／槍種／會錯過篩選與收集勾選）。
- **特殊／少女系 16 台／極速 Top 5 載具**（282 台，支援免鑰匙複製器／特殊塗裝／極速篩選）。
- **隱藏服裝、名錶與實用造型**（16 項）。
- **收集總匯**：1010 壁畫（5 幅＋第 3 章期限警示）、古柯鹼紅鶴（125 隻分區與計數器）、18 套收藏卡（480 張）、10 類收集總表。
- **24 台電台與 818 首曲目**（含 2 台隱藏解鎖電台與 2 台談話節目）。
- **20 大特別互動彩蛋**（較 v13 的 16 大新增 `sec.1010`、`sec.hurricane`、`sec.moneyheist`、`sec.noflush`）。
- **40 篇實用攻略筆記**（含 `minCh` 防雷分級；較 v13 新增 4 篇：`unlocks`、`glossary`、`money-top8`、`activities`）。

### 模組 C：互動工具總匯（`#/tools`）
- **18 分鐘感情保鮮倒數計時器 & 24H 遊戲時間視窗**（`#/tools/clock`）：持久化 `romTimer`、到期震動與提示音開關、0–23 時事件滑桿篩選。
- **能力上限規劃器**（`#/tools/stats`）：9 項永久能力上限來源與雙主角（傑森／露西亞／雙人完成）分配追蹤。
- **電台 24 台查歌器**（`#/tools/radio`）：即時搜尋歌名、歌手、DJ、電台與解鎖方式。
- **雙層防雷結局系統**（`#/endings`）：
  - 上層：**無雷結局條件模擬器**（資料僅來自 `GUIDE.endingGuide`，100% 零劇情劇透，試算 `#1–#8`）。
  - 下層：**已破關二段式防雷展開區**（12+1 種完整結局變體 `EXTRAS.endingVariants` 只存於記憶體、重新整理即重新上鎖、**嚴禁進入全文搜尋索引**）。
- **雙繁中互動地圖捷徑**（8 組外連：不複製地圖內容）。

### 模組 D：導覽架構、儲存與離線策略
- 底部導覽列改為 **5 個分頁**：`章節 (#/)`、`清單 (#/checklists)`、`工具 (#/tools)`、`百科 (#/wiki)`、`搜尋 (#/search)`。
- `清單` 升級為 **5 子分頁**：`各章必做`、`會錯過`、`55 白金獎盃`、`80 項挑戰`、`100% 總表`（紅鶴／壁畫／收藏卡與 `EXTRAS` 計數同步）。
- 新增 `gta6/extras.js` 按需延遲載入（`ensureExtras()`），並納入 `gta6/sw.js` 離線預快取（`CACHE = "gta6-guide-v14"`、`IMG_MAX = 850`）。
- 新增 `localStorage` 鍵：`gta6.exCol`、`gta6.flamingo`、`gta6.statAlloc`、`gta6.romTimer`。
- 備份碼升級至 **`GTA6:` v3**，還原時向下相容 **v1、v2、v3**。

---

## 二、目前完成狀態與實測紀錄（2026-12-18）

**結論：v14 原始計畫的主體功能與文件均已完成並通過驗證，可直接以此版本繼續往後續章節／功能延伸。**

### 已完成檔案
| 檔案 | 狀態與說明 |
|---|---|
| `scripts/extra_db.json` | 已產生（約 294 KB），收錄 v14 擴充資料庫 |
| `scripts/build_gta6.py` | 已更新 `YOUMIN_TO_SLUG` 與 `gta6/extras.js` 輸出邏輯，建置 0 警告 |
| `scripts/clean_tw.py` | 已整合 Ch3–4 任務補強、20 大彩蛋、4 篇新攻略、55 獎盃、80 挑戰、`process_extras()` |
| `gta6/data.js` | 已建置（883 KB：5 章 199 關、119 關 716 張截圖、65 清單、73 密碼、20 彩蛋、40 篇攻略） |
| `gta6/codex.js` | 已建置（300 KB：23 分類 1,263 則、55 獎盃、80 挑戰、194 彩蛋、27 圖示、6 日 12 則更新） |
| `gta6/extras.js` | 已建置（188 KB：220 金武、282 特車、16 服裝、24 台 818 歌、26 漏洞、17 挑戰獎勵、9 能力、10 時間窗、13 結局變體、8 組地圖） |
| `gta6/index.html` | 已完成全部 v14 UI、5 分頁導覽、工具頁、5 子分頁清單、無雷模擬器與二段防雷、搜尋索引（排除 `endingVariants`）、v3 備份還原、`route()` 計時器清理 |
| `gta6/sw.js` | 已升版至 `gta6-guide-v14`、`IMG_MAX = 850`，並預快取 `./extras.js` |
| `scripts/test_site.py` | 已擴充至 41 項測試（含 `test_extras_and_v14_integrity`） |
| `docs/code-map.md`、`README.md` | 已同步更新至 v14 架構與數據 |

### 已執行的驗證
- **JS 語法檢查**：`node --check` 通過 `index.html` 兩段 inline script、`gta6/data.js`、`gta6/codex.js`、`gta6/extras.js`、`gta6/sw.js`。
- **單元測試與中英檢查**：`python3 -m unittest discover -s scripts -p "test_*.py" -v`（**41/41 OK**）與 `python3 scripts/check_i18n.py`（全部一致）。
- **Playwright E2E 實測**（手機 `390×844` 深色／淺色＋桌機 `1280×800`＋離線 `sw.js v14`）：
  - 5 個底部導覽頁無水平溢出、無 `console.error` / `pageerror` / 本機 4xx / 圖片 Referer 外洩。
  - 18 分鐘倒數啟動／跳動／重置、能力上限雙主角分配、24 台電台查歌與隱藏電台篩選。
  - 紅鶴計數與 `100% 總表` 同步、金武／特車／服裝勾選寫入 `localStorage.exCol`。
  - 55 獎盃篩選與勾選、80 挑戰分類與 5/10 解鎖載具徽章、`#/updates` 漏洞狀態篩選。
  - `#/endings` 無雷模擬器切換（`#1`→`#2`→`#3`→`#5`）與二段防雷（未勾選不能展開、勾選後載入 13 筆、重新整理自動上鎖）。
  - `#/search` 搜尋「沼澤處決」「兩年後重逢」為 0 筆（確認 `endingVariants` 無劇透洩漏），搜尋特盧菲瑟雷斯／電台歌曲／漏洞可正常命中。
  - 備份碼 `v3` 匯出與 `v1`／`v2`／`v3` 還原兼容、重設進度清空新鍵。
  - Service Worker `gta6-guide-v14` 啟用並預快取 `extras.js`，斷網重開 `#/`、`#/tools`、`#/checklists?t=trophy`、`#/gold-weapons` 皆正常顯示。
  - 已透過截圖人工檢視首頁、工具、倒數計時、55 獎盃、80 挑戰、二段防雷結局與淺色百科頁。

---

## 三、給接手 Agent 的關鍵規則（必讀）

1. **DOM 安全渲染**：所有來自資料的文字一律用 `h()`、`rich()`、`textContent`、`createTextNode`，**嚴禁**用 `innerHTML` 渲染資料（目前 3 處 `.innerHTML` 僅限靜態內建 SVG 圖示）。
2. **圖床防盜連結**：`img1.gamersky.com` 帶 `Referer` 會回 403。任何新增的 `<img>` 或 `fetch` 都必須保留 `referrerPolicy = "no-referrer"`（`<head>` 已有 meta）。
3. **防雷底線**：`GUIDE.endingGuide` 與無雷模擬器不得出現劇情劇透關鍵字；`EXTRAS.endingVariants` **絕對不可加入** `buildIndex()` 搜尋索引，也不可寫入 `localStorage`（展開狀態僅存記憶體）。
4. **ID 與存檔相容性**：oplay 任務為 `p-<slug>`、獨有節點為 `y-<id>`。若修改 `YOUMIN_TO_SLUG` 導致 ID 變更，必須在 `LEGACY_Y_IDS` / `LEGACY_P_IDS` 補 `aliases`。新增任何存檔鍵須同步納入 `backupCode()` / `restoreCode()`（保持相容 v1–v3）與設定頁「重設進度」。
5. **PWA 快取版號**：每次修改 `gta6/index.html`、`gta6/data.js`、`gta6/codex.js`、`gta6/extras.js` 後，必須將 `gta6/sw.js` 的 `CACHE` 版號加 1（目前 `gta6-guide-v31`；併入 12/26 修正分支後跳號，內容仍是 v14）。
6. **文案規範**：所有介面、commit message 與文件一律使用**台灣繁體中文**，不得出現第三方網站名稱或常見陸詞（`scripts/test_site.py` 與 `check_i18n.py` 會自動掃描）。
7. **不要提交暫存或快取**：`.oplay-cache/` 與 `.playwright-cli/` 已在 `.gitignore`，不要強制加入版控。

---

## 四、後續可繼續推進的項目與建議

目前 v14 已完成並穩定上線，接手 Agent 可依使用者新需求繼續推進：

1. **第 4 章後段與第 5 章圖文補齊**：待外部圖文攻略持續更新後，下載最新快照至獨立暫存資料夾，在 `scripts/build_gta6.py` 的 `YOUMIN_TO_SLUG` 補上新對應（一對多用 tuple，注意避免主線 ID 遺失），重跑 `build_gta6.py` 並將 `sw.js` 升版。
2. **UI／體驗精修（截圖觀察到的可選優化點）**：
   - `gta6/index.html` `#/endings` 頁面頂端與底部的「完整劇情解析（含劇透）」入口可再檢查是否需合併或簡化文案，減少重複引導。
   - `#/tools` 雙繁中地圖卡片按鈕「繁中圖 B（gta6map）↗」在 390px 手機寬度略為換行，可考慮縮短文案為「繁中圖 B ↗」讓左右兩鈕等高對齊。
   - `#/checklists?t=trophy` / `t=chal` 的頂部篩選晶片列在手機需橫向滑動，可視需求加右側漸層提示或折行切換。
   - `#/wiki` 淺色模式的 `mtile` 卡片「副標題文字」對比度可再稍加深一些以提升戶外可讀性。
3. **實機 PWA 與離線圖片限制觀察**：
   - `img1.gamersky.com` 沒有 CORS，離線快取為 opaque 回應，單張在瀏覽器配額估算可能偏大，實機手機未必能存滿全部 716 張；文字、圖鑑與 `extras.js` 皆已可 100% 離線使用。
4. **未確認／原站兩說項目**：部分早期收集或攻略數字若原站仍標示「待確認／暫估」，後續有更明確實測結果時可透過 `scripts/clean_tw.py` 與 `scripts/extra_db.json` 覆蓋修正。

---

## 五、常用建置與驗證指令

```bash
# 重新產生 gta6/data.js、gta6/codex.js、gta6/extras.js（需 opencc-python-reimplemented）
python3 scripts/build_gta6.py <攻略HTML快照> .oplay-cache gta6/data.js

# 單元測試（41 項）與中英一致性檢查
python3 -m unittest discover -s scripts -p "test_*.py" -v
python3 scripts/check_i18n.py

# JS 語法檢查
node --check gta6/data.js && node --check gta6/codex.js && node --check gta6/extras.js && node --check gta6/sw.js
```

*(Windows 環境請將 `python3` 改為 `py -3`。)*
