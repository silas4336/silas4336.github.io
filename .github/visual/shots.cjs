// 截圖＋互動檢查（只給 CI 用）。
// 改版後（:8080）與 main（:8081）的每一頁，各拍手機 390、平板 820、桌機 1280，淺色與深色，整頁。
// 同時記錄：主控台錯誤、載入失敗的資源、橫向捲動（版面超出寬度），以及幾個互動：
// 跳到主要內容是第一個 Tab 停點、深淺色按鈕會切換且名稱跟著變、截圖燈箱開得起來且 Esc 關閉後焦點回原圖。
// 結果寫到 out/shots-report.json 與 GitHub 的執行摘要；有問題時結束碼為 1。
const { chromium } = require("playwright-core");
const fs = require("fs"), path = require("path");

const OUT = path.resolve(process.env.OUT || "out");
const PAGES = ["index.html", "work-website.html", "work-maigpt.html", "work-crm.html", "work-agentic.html", "work-side.html"];
const ALL = [...PAGES, ...PAGES.map(p => "en/" + p)];
const VIEWPORTS = { phone: { width: 390, height: 844, isMobile: true, hasTouch: true }, tablet: { width: 820, height: 1180, hasTouch: true }, desktop: { width: 1280, height: 800 } };
const SITES = [{ name: "after", base: "http://127.0.0.1:8080/", pages: [...ALL, "404.html"] }, { name: "before", base: "http://127.0.0.1:8081/", pages: ALL }];
const report = { problems: [], checks: [] };
const slug = p => p.replace("/", "-").replace(".html", "");

async function settle(page) {
  await page.waitForLoadState("networkidle");
  await page.evaluate(async () => {
    for (let y = 0; y < document.body.scrollHeight; y += innerHeight * 0.8) { scrollTo(0, y); await new Promise(r => setTimeout(r, 60)); }
    scrollTo(0, 0);
    await Promise.all([...document.images].filter(i => i.getAttribute("src")).map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
    await document.fonts.ready;
  });
  await page.waitForTimeout(150);
}

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
  for (const site of SITES) {
    for (const [vname, vp] of Object.entries(VIEWPORTS)) {
      for (const scheme of ["light", "dark"]) {
        const ctx = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, isMobile: !!vp.isMobile, hasTouch: !!vp.hasTouch,
          deviceScaleFactor: 1, colorScheme: scheme, reducedMotion: "reduce" });
        for (const p of site.pages) {
          const page = await ctx.newPage();
          const where = `${site.name} ${vname} ${scheme} ${p}`;
          if (site.name === "after") {
            page.on("console", m => { if (m.type() === "error") report.problems.push(`${where}：主控台錯誤 ${m.text()}`); });
            page.on("pageerror", e => report.problems.push(`${where}：JS 錯誤 ${e.message}`));
            page.on("requestfailed", r => report.problems.push(`${where}：載入失敗 ${r.url()}`));
            page.on("response", r => { if (r.status() >= 400 && !r.url().endsWith("404.html") && !r.url().includes("favicon")) report.problems.push(`${where}：${r.status()} ${r.url()}`); });
          }
          await page.goto(site.base + p);
          await settle(page);
          if (site.name === "after") {
            const o = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, w: innerWidth }));
            if (o.sw > o.w + 1) report.problems.push(`${where}：版面比畫面寬（${o.sw} > ${o.w}），會左右捲動`);
          }
          const dir = path.join(OUT, site.name, `${vname}-${scheme}`);
          fs.mkdirSync(dir, { recursive: true });
          await page.screenshot({ path: path.join(dir, slug(p) + ".jpg"), fullPage: true, type: "jpeg", quality: 85 });
          await page.close();
        }
        await ctx.close();
      }
    }
  }

  // 互動檢查（改版後，桌機與手機）
  for (const [vname, vp] of [["desktop", VIEWPORTS.desktop], ["phone", VIEWPORTS.phone]]) {
    const ctx = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, isMobile: !!vp.isMobile, hasTouch: !!vp.hasTouch, colorScheme: "light", reducedMotion: "reduce" });
    const page = await ctx.newPage();
    const check = (name, ok, detail = "") => { report.checks.push({ name: `${vname}：${name}`, ok, detail }); if (!ok) report.problems.push(`${vname}：${name} ${detail}`); };
    for (const p of ["index.html", "en/work-crm.html"]) {
      await page.goto("http://127.0.0.1:8080/" + p); await settle(page);
      await page.keyboard.press("Tab");
      const first = await page.evaluate(() => ({ cls: document.activeElement.className, href: document.activeElement.getAttribute("href") }));
      check(`${p} 第一個 Tab 是跳到主要內容`, first.href === "#main", JSON.stringify(first));
    }
    await page.goto("http://127.0.0.1:8080/index.html"); await settle(page);
    const before = await page.evaluate(() => [document.documentElement.dataset.theme, document.getElementById("themeToggle").getAttribute("aria-label")]);
    await page.click("#themeToggle"); await page.waitForTimeout(200);
    const after = await page.evaluate(() => [document.documentElement.dataset.theme, document.getElementById("themeToggle").getAttribute("aria-label"), localStorage.getItem("theme")]);
    check("深淺色按鈕會切換並記住", before[0] !== after[0] && after[2] === after[0], JSON.stringify({ before, after }));
    check("深淺色按鈕名稱跟著變", before[1] !== after[1], JSON.stringify({ before, after }));
    await page.reload(); await settle(page);
    const kept = await page.evaluate(() => document.documentElement.dataset.theme);
    check("重新整理後主題不變", kept === after[0], kept);
    await page.evaluate(() => localStorage.removeItem("theme"));

    await page.goto("http://127.0.0.1:8080/work-website.html"); await settle(page);
    const zoom = page.locator(".gallery [data-zoom]").first();
    await zoom.scrollIntoViewIfNeeded(); await zoom.focus(); await page.keyboard.press("Enter");
    await page.waitForTimeout(300);
    const open = await page.evaluate(() => { const d = document.getElementById("lb"); return { open: d.open, src: d.querySelector("img").getAttribute("src"), focusInside: d.contains(document.activeElement) }; });
    check("燈箱用鍵盤打得開，焦點在燈箱裡", open.open && !!open.src && open.focusInside, JSON.stringify(open));
    const big = await page.evaluate(() => new Promise(r => { const i = document.querySelector("#lb img"); i.complete ? r(i.naturalWidth) : i.onload = () => r(i.naturalWidth); }));
    check("燈箱載入原圖", big > 800, String(big));
    fs.mkdirSync(path.join(OUT, "after", "interactions"), { recursive: true });
    await page.screenshot({ path: path.join(OUT, "after", "interactions", `${vname}-lightbox.jpg`), type: "jpeg", quality: 85 });
    await page.keyboard.press("Escape"); await page.waitForTimeout(200);
    const closed = await page.evaluate(() => ({ open: document.getElementById("lb").open, back: document.activeElement.hasAttribute("data-zoom") }));
    check("Esc 關閉燈箱、焦點回到原圖", !closed.open && closed.back, JSON.stringify(closed));

    await page.goto("http://127.0.0.1:8080/index.html#experience"); await settle(page);
    const hidden = await page.evaluate(() => { const h = document.getElementById("exp-h").getBoundingClientRect(); const top = document.querySelector(".top").getBoundingClientRect(); return { h: h.top, header: top.bottom }; });
    check("錨點標題沒被頂部列蓋住", hidden.h >= hidden.header - 1, JSON.stringify(hidden));
    await ctx.close();
  }
  await browser.close();

  fs.writeFileSync(path.join(OUT, "shots-report.json"), JSON.stringify(report, null, 2));
  const md = ["## 截圖與互動檢查", "", ...report.checks.map(c => `- ${c.ok ? "✅" : "❌"} ${c.name}${c.ok ? "" : "：" + c.detail}`), "",
    report.problems.length ? `### 問題（${report.problems.length}）\n` + [...new Set(report.problems)].slice(0, 80).map(x => "- " + x).join("\n") : "沒有主控台錯誤、載入失敗或橫向捲動。", ""].join("\n");
  if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, md);
  console.log(md);
  console.log(`::notice title=截圖與互動::互動檢查 ${report.checks.filter(c => c.ok).length}/${report.checks.length} 通過，問題 ${new Set(report.problems).size} 個`);
  process.exit(report.problems.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
