// 無頭瀏覽器共用底座（motion_probe.mjs、interaction_probe.mjs、sw_probe.mjs 共用）：零依賴，Node 18+ 內建 http／WebSocket＋本機 Chrome／Edge（找不到時設 CHROME_PATH）。
// 起一個只服務 repo 檔案的本機伺服器、開無頭瀏覽器並接上 DevTools 協定；外部網址（字型等）一律攔下，不連網。
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { existsSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, extname, join, normalize, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.ico': 'image/x-icon' };
export const sleep = ms => new Promise(r => setTimeout(r, ms));

// 瀏覽器和 Node 的 fetch 一律拒連的埠（Fetch 規格的 bad port，只列 1024 以上）。系統配的隨機埠可能剛好是其中一個（Windows 的動態範圍可能從 1024 起），
// 拿到的話瀏覽器會停在錯誤頁，整支探測都是不相干的錯（例如 caches is not defined）。
export const BLOCKED_PORTS = new Set([1719, 1720, 1723, 2049, 3659, 4045, 4190, 5060, 5061, 6000, 6566, 6665, 6666, 6667, 6668, 6669, 6679, 6697, 10080]);
// 開在瀏覽器連得到的隨機埠；拿到拒連的埠就換一個，換到之前先占著，系統才不會又配同一個。nextPort 只給測試指定埠用
export async function listenOnUsablePort(handler, nextPort = () => 0) {
  const skipped = [];
  try {
    for (;;) {
      const server = createServer(handler);
      await new Promise((ok, bad) => { server.once('error', bad); server.listen(nextPort(), '127.0.0.1', ok); });
      if (!BLOCKED_PORTS.has(server.address().port)) return server;
      skipped.push(server);
    }
  } finally { skipped.forEach(s => s.close()); }
}

export async function openBrowser() {
  let offline = false, broken = 0;
  const server = await listenOnUsablePort((req, res) => {
    if (offline) { req.socket.destroy(); return; }
    if (broken) { res.writeHead(broken, { 'content-type': 'text/html' }); res.end('server error'); return; }
    let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    if (p.endsWith('/')) p += 'index.html';
    const file = normalize(join(ROOT, p));
    if (!file.startsWith(ROOT + sep) || !existsSync(file) || !statSync(file).isFile()) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream', 'cache-control': 'no-store' });
    res.end(readFileSync(file));
  });
  const origin = `http://127.0.0.1:${server.address().port}`;

  const browser = [process.env.CHROME_PATH,
    'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'].filter(Boolean).find(p => existsSync(p));
  if (!browser) { server.close(); console.error('找不到 Chrome／Edge，請設定 CHROME_PATH'); process.exit(2); }
  const dir = mkdtempSync(join(tmpdir(), 'portfolio-probe-'));
  const launch = () => spawn(browser, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${dir}`, '--no-first-run', '--no-default-browser-check',
    '--disable-gpu', '--disable-extensions', '--disable-background-networking', '--mute-audio',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1', // Service Worker 自己發的請求不經過下面的 Fetch 攔截，從網域解析擋掉，確保不連外
     '--window-size=1280,720', 'about:blank'], { stdio: 'ignore' });
  const portFile = join(dir, 'DevToolsActivePort');
  let proc, port = 0;
  do { // 除錯埠也是瀏覽器隨機挑的，挑到 Node 拒連的埠就關掉重開一次瀏覽器
    if (port) { const gone = new Promise(ok => proc.once('exit', ok)); proc.kill(); await gone; rmSync(portFile, { force: true }); port = 0; }
    proc = launch();
    for (let i = 0; i < 300 && !port; i++) { await sleep(100); if (existsSync(portFile)) port = +readFileSync(portFile, 'utf8').split('\n')[0]; }
  } while (BLOCKED_PORTS.has(port));
  if (!port) { proc.kill(); server.close(); console.error('瀏覽器沒有開出除錯埠'); process.exit(2); }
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
  const send = (method, params = {}, sessionId) => new Promise((ok, bad) => { const id = ++seq; pending.set(id, { ok, bad }); ws.send(JSON.stringify({ id, method, params, sessionId })); });
  // 攔下的請求若在換頁時已被瀏覽器取消，放行／擋下會回錯；另記在 netErrors（不算頁面錯誤），不默默吞掉
  const netErrors = [];
  const settle = p => p.catch(e => { if (!closing) netErrors.push(e.message); });
  let closing = false, held = null; // held：外部請求先扣著不回應，模擬連不上或很慢的字型主機
  listeners.add(m => {
    if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
    if (m.method === 'Fetch.requestPaused' && !m.sessionId) {
      const { requestId, request } = m.params;
      if (request.url.startsWith(origin + '/')) settle(send('Fetch.continueRequest', { requestId }));
      else if (held) held.push(m.params);
      else settle(send('Fetch.failRequest', { requestId, errorReason: 'Failed' }));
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
    const { errorText } = await send('Page.navigate', { url });
    if (errorText) throw new Error(`${url} 打不開：${errorText}`); // 不說清楚的話，後面會在瀏覽器的錯誤頁上量，報出不相干的錯
    let t; await Promise.race([loaded, new Promise(r => { t = setTimeout(r, 10000); })]); clearTimeout(t);
  };
  const key = async (k, code, modifiers = 0) => {
    for (const type of ['keyDown', 'keyUp']) await send('Input.dispatchKeyEvent', { type, key: k, code: k, windowsVirtualKeyCode: code, modifiers, ...(k === 'Enter' && type === 'keyDown' ? { text: '\r' } : {}) });
    await evaluate('new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))');
  };
  const close = async () => {
    closing = true;
    ws.close(); proc.kill(); server.close(); server.closeAllConnections();
    await sleep(300);
    try { rmSync(dir, { recursive: true, force: true }); } catch (e) { console.error(`暫存資料夾沒刪掉（Windows 可能還鎖著）：${dir}：${e.code || e.message}`); }
  };
  const setOffline = v => { offline = v; if (v) server.closeAllConnections(); }; // 模擬斷網：本機伺服器直接斷線，連 Service Worker 發的請求也收不到
  const setBroken = status => { broken = status; }; // 模擬伺服器出錯：每個請求都回這個狀態碼，0＝恢復正常
  // 接管某支 Service Worker 自己發往外部網址的請求（上面的 Fetch 攔截管不到），answer() 給 { status, type, body（base64）}
  const answerWorker = async (script, urlPattern, answer) => {
    const { targetInfos } = await send('Target.getTargets');
    const { sessionId } = await send('Target.attachToTarget', { targetId: targetInfos.find(t => t.type === 'service_worker' && t.url === script).targetId, flatten: true });
    listeners.add(m => {
      if (m.sessionId !== sessionId || m.method !== 'Fetch.requestPaused') return;
      const { status, type, body } = answer();
      settle(send('Fetch.fulfillRequest', { requestId: m.params.requestId, responseCode: status, responseHeaders: [{ name: 'content-type', value: type }], body }, sessionId));
    });
    await send('Fetch.enable', { patterns: [{ urlPattern }] }, sessionId);
  };
  const holdExternal = () => { held = []; };
  // 放行扣住的請求：樣式表回傳指定的 CSS，其他照常擋下；回傳扣了幾份樣式表
  const releaseExternal = async css => {
    const list = held; held = null;
    await Promise.all(list.map(({ requestId, resourceType }) => settle(resourceType === 'Stylesheet'
      ? send('Fetch.fulfillRequest', { requestId, responseCode: 200, responseHeaders: [{ name: 'content-type', value: 'text/css' }], body: Buffer.from(css).toString('base64') })
      : send('Fetch.failRequest', { requestId, errorReason: 'Failed' }))));
    return list.filter(r => r.resourceType === 'Stylesheet').length;
  };
  return { origin, setOffline, setBroken, answerWorker, holdExternal, releaseExternal, send, evaluate, goto, key, errors, netErrors, close };
}
