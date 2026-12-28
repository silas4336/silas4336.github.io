> **先不要併回 `main`。** 這個分支已經收進全站改版（`duet/portfolio-redesign`），正在用 GitHub 自動檢查跑真的 Chrome。下面的說明還是收改版之前寫的，檢查完會換成新版。

# 交接：GTA6 v14 併入 12/26 修正分支

- 分支：`duet/2026-12-28-portfolio-merge`，從 `origin/main`（`d569b4b`）開，併入 `origin/burn/2026-12-26-w25-portfolio`（`e7180b6`，54 筆）。
- `main` 沒有動，沒有開 PR。`main` 之後若沒有新 commit，可以直接快轉合併。

## 做了什麼

1. **合併**：四個衝突檔（`gta6/index.html`、`gta6/sw.js`、`docs/code-map.md`、`scripts/test_site.py`）逐段解開。
   v14 的 `data.js`、`codex.js`、`extras.js`、`extra_db.json`、`extra_eggs.json`、`build_gta6.py`、`clean_tw.py` 和 `main` 逐位元組相同；主站 12 頁與 `style.css` 和修正分支逐位元組相同。
2. **快取版號**：`gta6-guide-v31`。兩邊原本各自叫 v14 與 v30，取更大的號碼，裝過的人才收得到新版；內容仍是 v14。
3. **把修正補到 v14 的新頁**（單純合併不會自動套用，每項都有修前會失敗的測試）：

| 項目 | 原本 | 現在 |
|---|---|---|
| 淺色主題與列印 | 獎盃等級、「已修正」、防雷警告、倒數數字對比只有 1.4～2.75 | 都達標；深色主題的獎盃等級與倒數漸層顏色不變 |
| 讀屏 | 獎盃、挑戰、漏洞的分類鈕念不出選了哪個；「已達成」「+1」不知道是哪一項 | 念得出來；倒數開始與到期也會念 |
| 鍵盤 | 打勾、換分類、模擬器、展開結局後，焦點掉回頁首 | 留在原位或下一項 |
| 兩個分頁同時開 | 進階收集、紅鶴、能力分配、倒數會互相蓋掉 | 都留著，長清單也不會跳回最上面 |
| 存檔 | 這四種資料壞掉或存不進去時沒有處理 | 壞掉照樣打得開；存不進去會說；壞的備份碼不動原本進度 |
| 欄位 | 電台、金武、載具欄位可貼進幾千字 | 上限 100 字，和其他頁一樣 |

4. **順手修掉三個 v14 自己的問題**：
   - 搜到紅鶴、收藏卡，點進去一律停在壁畫分頁。
   - 資料檔剛好斷線沒載到，按「重試」也沒用，要整頁重新整理。
   - 在 100% 總表加過紅鶴後，到收集頁按 -1，總表不會跟著減。

## v14 沒有少東西的證據

```bash
git worktree add ../v14 d569b4b
node scripts/gta6_compare.mjs ../v14/gta6/index.html gta6/index.html --click
git worktree remove ../v14
```

- 258 頁（防雷開與關各一輪）、65,341 項文字／按鈕／連結／欄位：只有 2 項不同，就是上面修掉的搜尋連結。
- 48 頁的按鈕兩邊同步按了 1,124 下，畫面與存下來的進度全部相同。
- 搜尋結果的摘要沒列入比對，因為標亮修正會改變顯示哪一段；標亮本身另有測試。

## 跑過的測試

| 指令 | 結果 |
|---|---|
| `python3 scripts/check_i18n.py` | 全部一致 |
| `python3 -m unittest scripts/test_site.py` | 共 119 項：**69 項全過，50 項沒跑** |
| `node --check` 內嵌腳本、`sw.js`、所有 `.mjs` | 通過 |

**沒跑的 50 項**：雲端環境沒有 Chrome／Edge，`MotionHeadlessTest`（8）、`InteractionHeadlessTest`（30）、`ServiceWorkerHeadlessTest`（4）、`Gta6HeadlessTest`（8）會報 ERROR，不是失敗。
其中對比、欄位、焦點、列印的清單我加了 v14 的新頁，這些新加的部分**還沒在真的瀏覽器跑過**。
為了補這個洞，新增 `Gta6FusionTest`（17 項，已算在 69 項裡）：把整個攻略跑在自寫的迷你 DOM 上，只要 Node。它不算版面，看不出跑版。

## 需要在本機實測

1. 電腦有 Chrome 時跑一次完整測試，119 項都要過：`py -3 -m unittest discover -s scripts -p "test_*.py"`
2. 手機開已經安裝的 GTA6 攻略：會跳更新提示、原本的進度還在；開飛航模式再開一次，金武、獎盃、工具頁都打得開。
3. 淺色主題看 `#/checklists?t=trophy`、`#/updates`、`#/tools/clock`：標籤與數字看得清楚，配色你看得順眼。
4. 電腦把視窗放大到 400%：五個分頁在頁首、跟著捲走，沒有擠在一起。
5. 列印預覽 `#/checklists?t=trophy` 與 `#/tools/clock`。
6. 手機上的 18 分鐘倒數：到期的震動與提示音。

## 併回 `main`

```bash
git fetch origin
git switch main
git pull --ff-only
git merge --ff-only origin/duet/2026-12-28-portfolio-merge
git push origin main
```

`main` 若已有新 commit，把 `--ff-only` 那行改成 `git merge origin/duet/2026-12-28-portfolio-merge`。推上去就會發佈，這份檔案也會公開；不想留就先刪掉。

## 需要決定

1. **`neko/sw.js` 有 4 行變動**，來自修正分支（只清貓咪數獨自己的舊快取，不會連 GTA6 的離線資料一起刪），我沒有另外改這個資料夾。
   原始檔在私人 repo `math-logic-games`，**下次跑它的 `deploy.sh` 會把這個修正蓋掉**，要留的話得在那邊也改。
2. **要不要接著上全站改版**，見下表第一列。

## 舊的 `duet/` 分支（都沒有動）

四支都從 `043b16a` 開出，沒有包含 v13、v14 與這次的修正。

| 分支 | 內容 | 和這支合併的衝突 | 建議 |
|---|---|---|---|
| `duet/portfolio-redesign` | 選定的方向 B 做成全站 12 頁，含新分享圖、404 頁、截圖檢查流程；首頁改以現職開場 | 15 個檔 | **保留**。這支先併回 `main`，之後要上改版時再從新的 `main` 重新套用：主站版面以改版為準，再逐項補回這次的主站修正（例如切換語言停在同一段），GTA6 以 `main` 為準。它帶了 GitHub Actions 流程與新的分享圖，併之前請再看一次 |
| `duet/portfolio-dir-b-product` | 方向 B 的首頁與官網頁初稿 | 2 個檔 | **可刪**，內容已完整包含在 `portfolio-redesign` |
| `duet/portfolio-dir-a-editorial` | 沒選上的方向 A，只有首頁與官網頁 | 2 個檔 | **可刪** |
| `duet/portfolio-dir-c-index` | 沒選上的方向 C，只有首頁與官網頁 | 2 個檔 | **可刪** |

`origin/burn/2026-12-26-w25-portfolio` 的 54 筆已全部包含在這支，併回 `main` 後也可以刪。
