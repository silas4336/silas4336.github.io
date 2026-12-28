// Lighthouse（只給 CI 用）：改版後 12 頁，手機與桌機各跑一次；main 跑首頁與官網作品頁做對照。
// 四項（效能、無障礙、最佳做法、SEO）任何一項低於 95 就判失敗。
// 為了讓 canonical 等網址指向同一個站，CI 會先把頁面裡的 https://silas4336.github.io/ 換成本機網址再跑（只在 CI 的暫存複本裡換）。
const { spawnSync } = require("child_process");
const fs = require("fs"), path = require("path");
const OUT = path.resolve(process.env.OUT || "out", "lighthouse");
const LH = path.join(process.env.TOOLS, "node_modules", ".bin", "lighthouse");
const PAGES = ["index.html", "work-website.html", "work-maigpt.html", "work-crm.html", "work-agentic.html", "work-side.html"];
const CATS = ["performance", "accessibility", "best-practices", "seo"];
const NAMES = { performance: "效能", accessibility: "無障礙", "best-practices": "最佳做法", seo: "SEO" };
fs.mkdirSync(OUT, { recursive: true });
const runs = [];
for (const p of [...PAGES, ...PAGES.map(x => "en/" + x)]) for (const ff of ["mobile", "desktop"]) runs.push({ site: "after", base: "http://localhost:8082/", p, ff });
for (const p of ["index.html", "work-website.html"]) for (const ff of ["mobile", "desktop"]) runs.push({ site: "before", base: "http://localhost:8083/", p, ff });
const rows = [], low = [];
for (const r of runs) {
  const name = `${r.site}-${r.ff}-${r.p.replace("/", "-").replace(".html", "")}`;
  const args = [r.base + r.p.replace(/(^|\/)index\.html$/, "$1"), "--quiet", "--only-categories=" + CATS.join(","), "--output=json", "--output=html",
    "--output-path=" + path.join(OUT, name), "--chrome-flags=--headless=new --no-sandbox"];
  if (r.ff === "desktop") args.push("--preset=desktop");
  let ok = false, scores;
  for (let tries = 0; tries < 2 && !ok; tries++) {
    const res = spawnSync(LH, args, { env: { ...process.env, CHROME_PATH: process.env.CHROME || "/usr/bin/google-chrome" }, encoding: "utf8" });
    try {
      const j = JSON.parse(fs.readFileSync(path.join(OUT, name + ".report.json"), "utf8"));
      scores = CATS.map(c => Math.round((j.categories[c].score || 0) * 100));
      ok = true;
      if (r.site === "after") {
        const fails = Object.values(j.audits).filter(a => a.score !== null && a.score < 0.9 && a.scoreDisplayMode !== "informative" && a.scoreDisplayMode !== "notApplicable").map(a => a.id);
        if (scores.some(s => s < 95)) low.push(`${r.p}（${r.ff}）：${scores.join(" / ")}；未過的檢查：${fails.slice(0, 12).join(", ")}`);
      }
    } catch (e) { if (tries) { scores = ["錯誤"]; low.push(`${r.p}（${r.ff}）跑不起來：${(res.stderr || "").slice(-300)}`); } }
  }
  rows.push(`| ${r.site === "after" ? "改版後" : "main"} | ${r.p} | ${r.ff === "mobile" ? "手機" : "桌機"} | ${scores.join(" | ")} |`);
  console.log(name, scores);
}
const mins = CATS.map((c, k) => Math.min(...rows.filter(r => r.startsWith("| 改版後")).map(r => +r.split("|")[4 + k])));
console.log(`::notice title=Lighthouse::改版後 ${runs.filter(r => r.site === "after").length} 次，最低分 ${CATS.map((c, k) => NAMES[c] + " " + mins[k]).join("、")}`);
const md = ["## Lighthouse", "", "| 版本 | 頁面 | 裝置 | " + CATS.map(c => NAMES[c]).join(" | ") + " |", "|---|---|---|---|---|---|---|", ...rows, "",
  low.length ? "### 低於 95\n" + low.map(x => "- " + x).join("\n") : "改版後每頁四項都在 95 以上。", ""].join("\n");
fs.writeFileSync(path.join(OUT, "summary.md"), md);
if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, md);
console.log(md);
process.exit(low.length ? 1 : 0);
