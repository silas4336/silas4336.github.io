// Service Worker 快取實測：node scripts/sw_probe.mjs → 印出 JSON（scripts/test_site.py 的 ServiceWorkerHeadlessTest 會呼叫）。
// gta6/、neko/ 和另一個 repo 的 xmas-play-2026/ 都在 silas4336.github.io 這個 origin，caches 是整個 origin 共用的。
// 先放好「別的 App」與「自己舊版」的快取，再真的安裝兩支 sw.js，看 activate 後剩下哪些；再讓伺服器全部回 503、最後斷線，確認兩個 App 都還開得起來。
// gta6 的截圖：圖床先回錯誤、後來恢復，圖要自己補回來，離線快取裡也要換成好的那份。
// 零依賴，瀏覽器與本機伺服器見 scripts/cdp.mjs。
import { openBrowser, sleep } from './cdp.mjs';

const { origin, setOffline, setBroken, answerWorker, send, evaluate, goto, errors, close } = await openBrowser();
const seed = names => evaluate(`(async () => { for (const n of ${JSON.stringify(names)}) { const c = await caches.open(n); await c.put('/seed/' + n, new Response(n)); } })()`);
const names = () => evaluate('caches.keys().then(k => k.sort())');
const install = async app => {
  await goto(`${origin}/${app}/`);
  await evaluate(`(async () => {
    const reg = await navigator.serviceWorker.ready;
    if (reg.active.state !== 'activated') await new Promise(ok => reg.active.addEventListener('statechange', () => reg.active.state === 'activated' && ok()));
  })()`);
  return names();
};

const PNG = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
const probeImages = async () => {
  let up = false;
  await answerWorker(`${origin}/gta6/sw.js`, 'https://img1.gamersky.com/*', () => (up ? { status: 200, type: 'image/png', body: PNG } : { status: 503, type: 'text/html', body: '' }));
  const first = async () => { // 重新開第一章，捲到第一張截圖，等它載好或放棄
    await goto(`${origin}/style.css`); await goto(`${origin}/gta6/#/book/1`);
    return evaluate(`new Promise(r => { let i = 0; const t = setInterval(() => {
      const f = document.querySelector('.shot'); f?.scrollIntoView({ block: 'center' });
      const s = !f ? '沒有截圖' : f.classList.contains('ok') ? '看得到' : f.querySelector('.imgbtn') ? '失敗' : '還在載';
      if (/看得到|失敗/.test(s) || ++i > 60) { clearInterval(t); r(s); } }, 100); })`);
  };
  const r = { down: await first() };
  await sleep(300); // 存進快取在背景進行
  up = true;
  r.recovered = await first();
  await sleep(300);
  up = false; // 圖床又斷：只剩快取裡的那份
  r.fromCache = await first();
  r.keys = await evaluate(`caches.open('gta6-images-v2').then(c => c.keys()).then(k => k.map(x => x.url))`);
  return r;
};

const out = {};
try {
  await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await goto(`${origin}/style.css`); // 同 origin、不會註冊 Service Worker 的網址
  await seed(['xmas-play-v20', 'gta6-guide-v1', 'gta6-guide-v12', 'gta6-images-v1', 'gta6-images-v2', 'neko-app-v1', 'neko-app-v4']);
  out.before = await names();
  out.afterGta6 = await install('gta6');
  out.afterNeko = await install('neko');
  setBroken(503);
  out.serverError = {};
  for (const app of ['gta6', 'neko']) { await goto(`${origin}/${app}/`); out.serverError[app] = await evaluate('document.title'); }
  setBroken(0);
  out.images = await probeImages();
  setOffline(true);
  out.offline = {};
  for (const app of ['gta6', 'neko']) {
    errors.length = 0;
    await goto(`${origin}/${app}/`);
    out.offline[app] = { controlled: await evaluate('!!navigator.serviceWorker && !!navigator.serviceWorker.controller'), title: await evaluate('document.title'), text: await evaluate('document.body.innerText.trim().length'), errors: [...errors] };
  }
  out.offline.xmas = await evaluate(`caches.match('/seed/xmas-play-v20').then(r => r ? r.text() : null)`);
} finally {
  await close();
}
console.log(JSON.stringify(out));
