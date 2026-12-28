// 視覺回歸（只給 CI 用）：把這次「改版後」的截圖跟同一分支上一次的截圖逐張比，超過 0.2% 像素不同就列出來並輸出差異圖。
// 沒有上一次的截圖時，這次就當基準。用 workflow_dispatch 勾「接受畫面變化」或 commit 訊息含 [visual-ok] 時只報告不判失敗。
const fs = require("fs"), path = require("path");
const jpeg = require("jpeg-js"), pixelmatch = require("pixelmatch");
const [base, cur, outDir] = process.argv.slice(2);
const accept = process.env.ACCEPT === "true";
const lines = ["## 視覺回歸", ""];
let changed = 0, compared = 0;
if (!base || !fs.existsSync(base)) {
  lines.push("這個分支還沒有上一次的截圖，這次的截圖就是之後比對的基準。");
} else {
  const walk = d => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]);
  for (const f of walk(cur).filter(f => f.endsWith(".jpg"))) {
    const rel = path.relative(cur, f), b = path.join(base, rel);
    if (!fs.existsSync(b)) { lines.push(`- 🆕 ${rel}（新的截圖）`); continue; }
    const A = jpeg.decode(fs.readFileSync(b), { useTArray: true }), B = jpeg.decode(fs.readFileSync(f), { useTArray: true });
    compared++;
    if (A.width !== B.width || A.height !== B.height) { changed++; lines.push(`- ❌ ${rel}：尺寸 ${A.width}×${A.height} → ${B.width}×${B.height}`); continue; }
    const diff = { width: A.width, height: A.height, data: Buffer.alloc(A.width * A.height * 4) };
    const n = pixelmatch(A.data, B.data, diff.data, A.width, A.height, { threshold: 0.12 });
    const ratio = n / (A.width * A.height);
    if (ratio > 0.002) {
      changed++;
      lines.push(`- ❌ ${rel}：${(ratio * 100).toFixed(2)}% 像素不同`);
      const out = path.join(outDir, rel); fs.mkdirSync(path.dirname(out), { recursive: true });
      fs.writeFileSync(out, jpeg.encode(diff, 80).data);
    }
  }
  lines.push("", `比對 ${compared} 張，${changed} 張有變化。` + (changed && accept ? "這次已標記為接受畫面變化，不判失敗。" : ""));
}
const md = lines.join("\n") + "\n\n";
console.log(`::notice title=視覺回歸::${base && fs.existsSync(base) ? `比對 ${compared} 張，${changed} 張有變化${changed && accept ? "（已接受）" : ""}` : "沒有基準，這次截圖成為基準"}`);
if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, md);
console.log(md);
process.exit(changed && !accept ? 1 : 0);
