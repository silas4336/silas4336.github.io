# silas4336.github.io

個人作品集網站，GitHub Pages 直接發佈這個 repo 的 `main`（有 `.nojekyll`，檔案原樣上線，push 後約 1 分鐘生效）。純 HTML／CSS 加一支小 `site.js`，沒有建置步驟與依賴。

- 中文版：https://silas4336.github.io/
- 英文版：https://silas4336.github.io/en/

架構、頁面組成與資料流見 [docs/code-map.md](docs/code-map.md)。

## 內容

| 路徑 | 內容 |
|---|---|
| `index.html`、`work-*.html` | 中文首頁與 5 個作品頁（agentic、crm、maigpt、side、website） |
| `en/` | 同樣 6 頁的英文版，檔名一一對應 |
| `style.css`、`site.js` | 共用樣式（深淺色兩組配色）；共用小腳本（深淺色切換、切換語言時停在同一段、截圖燈箱、捲動進場、目前段落標示），沒有 JS 時內容照樣完整 |
| `assets/`、`assets/thumb/` | 截圖（WebP 為主，部分保留 JPG）；`thumb/` 是寬 800 的縮圖，給首頁卡片與作品頁截圖用，點圖才載原圖 |
| `og/` | 每頁一張 1200×630 分享預覽圖（`index.jpg`、`work-*.jpg`；英文版加 `en-` 開頭） |
| `404.html` | 找不到頁面，中英並列，`noindex`、不在 sitemap，資源用 `/` 開頭的絕對路徑 |
| `robots.txt`、`sitemap.xml` | sitemap 只列主站 12 頁 |
| `math-logic/`、`neko/` | 八大智能活動小遊戲與貓咪數獨 1000 關 App，**不在這裡改**：原始檔在私人 repo `math-logic-games`，用它的 `deploy.sh` 同步過來 |
| `gta6/` | 自己用的 GTA 6 攻略 PWA（Leonida 霓虹主題＋時間軸式分關、5 分頁導覽、可離線、內容版本 v14；5 章 199 關、119 關 716 張截圖圖文、65 項各章清單、55 白金獎盃＋80 項挑戰追蹤、73 組密碼、20 大特別彩蛋、無劇透 8 結局條件模擬器與二段防雷 12+1 結局解析、18 分鐘感情倒數＆24H 時間視窗、9 大能力上限規劃、24 台電台 818 首歌查尋、220 金武／282 特車／16 服裝／1010 壁畫・125 紅鶴・18 套卡組、40 篇實用攻略、23 分類 1,263 則圖鑑、194 則彩蛋、27 個圖示、26 條秘技漏洞現況、v3 備份碼、防雷引擎與全站搜尋）。不在 sitemap、首頁沒連結、每頁 `noindex`，網址 `/gta6/`。資料由 `scripts/build_gta6.py` 產生（`data.js`＋`codex.js`＋`extras.js`），見 [docs/code-map.md](docs/code-map.md) |
| `scripts/` | 檢查腳本與測試；`build_gta6.py`＋`clean_tw.py`＋`extra_eggs.json`＋`extra_db.json` 會重寫 `gta6/data.js`、`gta6/codex.js` 與 `gta6/extras.js` |

## 檢查

Windows 上 Python 用 `py -3`。`scripts/` 裡的 `.mjs` 都只用 Node 內建模組，Node 18 以上即可（已在 Node 22 實測），不用 `npm install`。

```bash
py -3 scripts/check_i18n.py                              # 中英版數字、圖片、作品頁連結一致，英文頁不連回中文頁
py -3 -m unittest discover -s scripts -p "test_*.py"     # 上面規則的單元測試＋本機連結、sitemap、noindex、.gitignore。有四組要開 Chrome／Edge，沒裝會報 ERROR，其他照跑
                                                         # test_redesign.py：h1、跳到主要內容、SEO 標籤、分享圖尺寸、圖片寬高、配色對比
                                                         # RedesignFusionTest（在 test_redesign.py）跑 scripts/site_dom_probe.mjs：不用瀏覽器，在迷你 DOM 上真的執行 site.js，檢查 13 頁的語言切換、主題、燈箱、對比、列印、觸控大小
                                                         # MotionHeadlessTest 會用 node 跑 scripts/motion_probe.mjs 開本機無頭 Chrome／Edge（或 CHROME_PATH）實測 12 頁的「減少動態效果」、焦點框，以及 320／360px 觸控的導覽列、Tab 巡檢與燈箱
                                                         # InteractionHeadlessTest 跑 scripts/interaction_probe.mjs 實測 Tab 順序與焦點框、頁面語系文字、JSON-LD，以及 gta6 搜尋欄貼入超長文字
                                                         # ServiceWorkerHeadlessTest 跑 scripts/sw_probe.mjs 真的安裝 gta6、neko 的 sw.js：只清自己的舊快取、斷線後都開得起來
                                                         # Gta6HeadlessTest 跑 scripts/gta6_probe.mjs 實測 gta6 的存檔、焦點、列印、搜尋摘要與放大到 400%
                                                         # Gta6FusionTest 跑 scripts/gta6_dom_probe.mjs：不用瀏覽器，把整個攻略跑在迷你 DOM 上，檢查 v14 每頁內容、存檔與備份碼、讀屏、焦點、對比、離線
node scripts/gta6_compare.mjs <舊的 gta6/index.html> gta6/index.html --click   # 逐頁比對兩個版本少了什麼，並把按鈕同步按一輪
```

在 `duet/` 開頭的分支 push 時，GitHub Actions（`.github/workflows/visual-check.yml`）會自動：跑上面全部測試（那台機器有 Chrome，四組無頭測試也會跑）；拍改版後與 `main` 每頁的手機／平板／桌機、淺色／深色整頁截圖，做互動檢查（跳到主要內容、深淺色切換、截圖燈箱、錨點）與視覺回歸（跟同分支上一次截圖比），並跑 Lighthouse（四項低於 95 就失敗）。結果在該次執行的摘要與附件，保留 14 天；畫面有意改變時，用「Run workflow」勾「接受畫面變化」或在 commit 訊息加 `[visual-ok]`。

本機改版面後要看手機 390px 與 1280×720 兩種寬度；優先用全域 `playwright-cli` 無頭驗證（預設無頭，**禁止 `--headed`**），日常以 `snapshot`＋`console` 為主、有視覺改動才截圖：

```bash
py -3 -m http.server 8765 --bind 127.0.0.1
playwright-cli -s=portfolio open http://127.0.0.1:8765/
playwright-cli -s=portfolio resize 1280 720
playwright-cli -s=portfolio snapshot --depth=3
playwright-cli -s=portfolio resize 390 844
playwright-cli -s=portfolio eval "({w: innerWidth, scrollW: document.documentElement.scrollWidth})"
playwright-cli -s=portfolio console
playwright-cli -s=portfolio close
```

- 測完務必關閉 session、停掉本機 `http.server`，並清除 `.playwright-cli/`（已加進 `.gitignore`）。
- 需要深度追網路資源或效能時，才按需使用 `chrome-devtools` CLI。
