// 無頭瀏覽器實測「減少動態效果」：node scripts/motion_probe.mjs → 印出 JSON（scripts/test_site.py 的 MotionHeadlessTest 會呼叫）。
// 零依賴：Node 18+ 內建 http／WebSocket＋本機 Chrome／Edge（找不到時設 CHROME_PATH）。外部網址（字型等）一律攔下，不連網。
// 每頁分別在 prefers-reduced-motion: reduce／no-preference 下量全頁（含 ::before／::after）最長轉場與動畫秒數、
// html 的 scroll-behavior，並實按 Tab 看第一個焦點（跳過連結）的焦點框。
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { existsSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, extname, join, normalize, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const PAGES = process.argv.slice(2);
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.ico': 'image/x-icon' };
const sleep = ms => new Promise(r => setTimeout(r, ms));

const server = createServer((req, res) => {
  let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (p.endsWith('/')) p += 'index.html';
  const file = normalize(join(ROOT, p));
  if (!file.startsWith(ROOT + sep) || !existsSync(file) || !statSync(file).isFile()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream', 'cache-control': 'no-store' });
  res.end(readFileSync(file));
});
await new Promise(ok => server.listen(0, '127.0.0.1', ok));
const origin = `http://127.0.0.1:${server.address().port}`;

const browser = [process.env.CHROME_PATH,
  'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'].filter(Boolean).find(p => existsSync(p));
if (!browser) { console.error('找不到 Chrome／Edge，請設定 CHROME_PATH'); process.exit(2); }
const dir = mkdtempSync(join(tmpdir(), 'portfolio-motion-'));
const proc = spawn(browser, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${dir}`, '--no-first-run', '--no-default-browser-check',
  '--disable-gpu', '--disable-extensions', '--disable-background-networking', '--mute-audio', '--window-size=1280,720', 'about:blank'], { stdio: 'ignore' });
let port = 0;
for (let i = 0; i < 100 && !port; i++) { await sleep(100); const f = join(dir, 'DevToolsActivePort'); if (existsSync(f)) port = +readFileSync(f, 'utf8').split('\n')[0]; }
if (!port) { proc.kill(); console.error('瀏覽器沒有開出除錯埠'); process.exit(2); }
let target;
for (let i = 0; i < 50 && !target; i++) { target = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'); if (!target) await sleep(100); }
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((ok, bad) => { ws.onopen = ok; ws.onerror = bad; });
let seq = 0; const pending = new Map(), listeners = new Set(), errors = [];
ws.onmessage = ev => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { const { ok, bad } = pending.get(m.id); pending.delete(m.id); m.error ? bad(new Error(m.error.message)) : ok(m.result); }
  else if (m.method) listeners.forEach(fn => fn(m));
};
const send = (method, params = {}) => new Promise((ok, bad) => { const id = ++seq; pending.set(id, { ok, bad }); ws.send(JSON.stringify({ id, method, params })); });
listeners.add(m => {
  if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
  if (m.method === 'Fetch.requestPaused') {
    const { requestId, request } = m.params;
    if (request.url.startsWith(origin + '/')) send('Fetch.continueRequest', { requestId }).catch(() => {});
    else send('Fetch.failRequest', { requestId, errorReason: 'Failed' }).catch(() => {});
  }
});
await send('Page.enable'); await send('Runtime.enable');
await send('Fetch.enable', { patterns: [{ urlPattern: '*' }] });
const evaluate = async expr => {
  const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true, userGesture: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r.result.value;
};
const goto = async url => {
  const loaded = new Promise(ok => { const fn = m => { if (m.method === 'Page.loadEventFired') { listeners.delete(fn); ok(); } }; listeners.add(fn); });
  await send('Page.navigate', { url });
  let t; await Promise.race([loaded, new Promise(r => { t = setTimeout(r, 10000); })]); clearTimeout(t);
};
const MEASURE = `(() => {
  const sec = v => Math.max(0, ...String(v).split(',').map(x => x.trim().endsWith('ms') ? parseFloat(x) / 1000 : parseFloat(x) || 0));
  const name = (el, pe) => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (typeof el.className === 'string' && el.className.trim() ? '.' + el.className.trim().split(/\\s+/).join('.') : '') + (pe || '');
  let tr = 0, an = 0, trAt = '', anAt = '';
  for (const el of document.querySelectorAll('*')) for (const pe of [null, '::before', '::after']) {
    const cs = getComputedStyle(el, pe), t = sec(cs.transitionDuration);
    if (t > tr) { tr = t; trAt = name(el, pe); }
    if (cs.animationName !== 'none') { const a = sec(cs.animationDuration); if (a > an) { an = a; anAt = name(el, pe); } }
  }
  return { mq: matchMedia('(prefers-reduced-motion: reduce)').matches, tr, trAt, an, anAt, scroll: getComputedStyle(document.documentElement).scrollBehavior };
})()`;

const out = {};
let n = 0;
try {
  await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  for (const rel of PAGES) {
    out[rel] = {};
    for (const motion of ['reduce', 'no-preference']) {
      await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: motion }] });
      errors.length = 0;
      await goto(`${origin}/${rel}?n=${++n}`);
      const r = await evaluate(MEASURE);
      for (const type of ['keyDown', 'keyUp']) await send('Input.dispatchKeyEvent', { type, key: 'Tab', code: 'Tab', windowsVirtualKeyCode: 9 });
      r.focus = await evaluate(`(() => { const a = document.activeElement; if (!a || a === document.body) return null;
        const cs = getComputedStyle(a); return { cls: a.className, fv: a.matches(':focus-visible'), outline: cs.outlineStyle, width: cs.outlineWidth }; })()`);
      r.errors = [...errors];
      out[rel][motion] = r;
    }
  }
} finally {
  ws.close(); proc.kill(); server.close(); server.closeAllConnections();
  await sleep(300); try { rmSync(dir, { recursive: true, force: true }); } catch { /* Windows 可能還鎖著暫存資料夾 */ }
}
console.log(JSON.stringify(out));
