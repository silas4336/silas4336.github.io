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
// 極窄（320）與極寬（2560）只拍改版後
const EXTRA = { narrow: { width: 320, height: 640, isMobile: true, hasTouch: true }, wide: { width: 2560, height: 1440 } };
const SITES = [{ name: "after", base: "http://127.0.0.1:8080/", pages: [...ALL, "404.html"], vps: { ...VIEWPORTS, ...EXTRA } },
               { name: "before", base: "http://127.0.0.1:8081/", pages: ALL, vps: VIEWPORTS }];
const report = { problems: [], checks: [], warnings: [] };
function lum(rgb) { const c = rgb.match(/\d+(\.\d+)?/g).slice(0, 3).map(x => +x / 255).map(x => x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; }
function contrast(a, b) { const [x, y] = [lum(a), lum(b)].sort((m, n) => n - m); return (x + 0.05) / (y + 0.05); }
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
    for (const [vname, vp] of Object.entries(site.vps)) {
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
  // 列印：深色主題、有動態效果（捲動進場會啟用）時印出來，內容要全部看得到、底色白、文字夠深、頂部列與目錄不印
  {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, colorScheme: "dark", reducedMotion: "no-preference" });
    const page = await ctx.newPage();
    for (const p of ALL) {
      await page.emulateMedia({ media: "screen" });
      await page.goto("http://127.0.0.1:8080/" + p); await page.waitForLoadState("networkidle");
      await page.emulateMedia({ media: "print" }); await page.waitForTimeout(150);
      const r = await page.evaluate(() => {
        const cs = e => getComputedStyle(e);
        const hidden = [...document.querySelectorAll(".reveal")].filter(e => +cs(e).opacity < 1).length;
        const texts = [...document.querySelectorAll(".prose p, .lead, .dek, .card p, .timeline p, .disclaim, figcaption")].slice(0, 40).map(e => cs(e).color);
        return { hidden, bg: cs(document.body).backgroundColor, texts, top: cs(document.querySelector(".top")).display, toc: document.querySelector(".toc") ? cs(document.querySelector(".toc")).display : "none" };
      });
      const worst = Math.min(...r.texts.map(c => contrast(c, r.bg)));
      const ok = r.hidden === 0 && /255, 255, 255/.test(r.bg) && worst >= 4.5 && r.top === "none" && r.toc === "none";
      report.checks.push({ name: `列印 ${p}`, ok, detail: JSON.stringify({ hidden: r.hidden, bg: r.bg, worst: worst.toFixed(2), top: r.top, toc: r.toc }) });
      if (!ok) report.problems.push(`列印 ${p}：${JSON.stringify({ hidden: r.hidden, bg: r.bg, worst: worst.toFixed(2), top: r.top })}`);
      if (p === "index.html" || p === "work-website.html") {
        fs.mkdirSync(path.join(OUT, "after", "print"), { recursive: true });
        await page.pdf({ path: path.join(OUT, "after", "print", slug(p) + ".pdf"), format: "A4", printBackground: true });
      }
    }
    await ctx.close();
  }
  await browser.close();

  // 外部連結：只警告不判失敗（外站暫時連不上不該擋住）。LinkedIn 這類會擋自動檢查的，記成「沒辦法確認」
  const ext = new Set();
  for (const p of ALL) {
    const html = fs.readFileSync(path.join(process.env.SITE_DIR || "site", p), "utf8");
    for (const m of html.matchAll(/<a [^>]*href="(https?:[^"#]+)/g)) ext.add(m[1]);
  }
  for (const u of ext) {
    try {
      const res = await fetch(u, { redirect: "follow", headers: { "User-Agent": "Mozilla/5.0 (link check)" }, signal: AbortSignal.timeout(20000) });
      if ([404, 410].includes(res.status) || res.status >= 500) report.warnings.push(`外部連結 ${u}：${res.status}`);
      else if (res.status >= 400) report.warnings.push(`外部連結 ${u}：${res.status}（網站擋自動檢查，沒辦法確認）`);
      else report.checks.push({ name: `外部連結 ${u}`, ok: true, detail: String(res.status) });
    } catch (e) { report.warnings.push(`外部連結 ${u}：連不上（${e.cause ? e.cause.code || e.message : e.message}）`); }
  }

  fs.writeFileSync(path.join(OUT, "shots-report.json"), JSON.stringify(report, null, 2));
  const md = ["## 截圖與互動檢查", "", ...report.checks.map(c => `- ${c.ok ? "✅" : "❌"} ${c.name}${c.ok ? "" : "：" + c.detail}`), "",
    report.warnings.length ? "### 提醒（不判失敗）\n" + report.warnings.map(x => "- " + x).join("\n") + "\n" : "",
    report.problems.length ? `### 問題（${report.problems.length}）\n` + [...new Set(report.problems)].slice(0, 80).map(x => "- " + x).join("\n") : "沒有主控台錯誤、載入失敗或橫向捲動。", ""].join("\n");
  if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, md);
  console.log(md);
  console.log(`::notice title=截圖與互動::檢查 ${report.checks.filter(c => c.ok).length}/${report.checks.length} 通過，問題 ${new Set(report.problems).size} 個，提醒 ${report.warnings.length} 個`);
  for (const w of report.warnings) console.log(`::warning title=提醒::${w}`);
  for (const p of [...new Set(report.problems)].slice(0, 20)) console.log(`::error title=問題::${p}`);
  process.exit(report.problems.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
