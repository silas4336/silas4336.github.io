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
| `style.css`、`site.js` | 共用樣式（深淺色兩組配色）；共用小腳本（深淺色切換、截圖燈箱、捲動進場、目前段落標示），沒有 JS 時內容照樣完整 |
| `assets/`、`assets/thumb/` | 截圖（WebP 為主，部分保留 JPG）；`thumb/` 是寬 800 的縮圖，給首頁卡片與作品頁截圖用，點圖才載原圖 |
| `og/` | 每頁一張 1200×630 分享預覽圖（`index.jpg`、`work-*.jpg`；英文版加 `en-` 開頭） |
| `404.html` | 找不到頁面，中英並列，`noindex`、不在 sitemap，資源用 `/` 開頭的絕對路徑 |
| `robots.txt`、`sitemap.xml` | sitemap 只列主站 12 頁 |
| `math-logic/`、`neko/` | 八大智能活動小遊戲與貓咪數獨 1000 關 App，**不在這裡改**：原始檔在私人 repo `math-logic-games`，用它的 `deploy.sh` 同步過來 |
| `gta6/` | 自己用的 GTA 6 攻略 PWA（遊民路書風格時間軸、離線；5 章 143 節點、本章重點、28 篇筆記、23 分類圖鑑、彩蛋、HUD 圖示全解、100% 進度儀表板、全站搜尋）。不在 sitemap、首頁沒連結、每頁 `noindex`，網址 `/gta6/`。資料由 `scripts/build_gta6.py` 產生（`data.js`＋`codex.js`），見 [docs/code-map.md](docs/code-map.md) |
| `scripts/` | 檢查腳本與測試；`fetch_oplay.py` 爬 oplay 進本機快取、`build_gta6.py` 會重寫 `gta6/data.js` 與 `gta6/codex.js` |

## 檢查

Windows 上 Python 用 `py -3`。

```bash
py -3 scripts/check_i18n.py                              # 中英版數字、圖片、作品頁連結一致，英文頁不連回中文頁
py -3 -m unittest discover -s scripts -p "test_*.py"     # 上面規則的單元測試＋本機連結、sitemap、noindex、.gitignore；
                                                         # test_redesign.py：h1、跳到主要內容、SEO 標籤、分享圖尺寸、圖片寬高、配色對比
```

在 `duet/` 開頭的分支 push 時，GitHub Actions（`.github/workflows/visual-check.yml`）會自動：拍改版後與 `main` 每頁的手機／平板／桌機、淺色／深色整頁截圖，做互動檢查（跳到主要內容、深淺色切換、截圖燈箱、錨點）與視覺回歸（跟同分支上一次截圖比），並跑 Lighthouse（四項低於 95 就失敗）。結果在該次執行的摘要與附件，保留 14 天；畫面有意改變時，用「Run workflow」勾「接受畫面變化」或在 commit 訊息加 `[visual-ok]`。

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
