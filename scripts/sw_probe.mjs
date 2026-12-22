// Service Worker 快取實測：node scripts/sw_probe.mjs → 印出 JSON（scripts/test_site.py 的 ServiceWorkerHeadlessTest 會呼叫）。
// gta6/、neko/ 和另一個 repo 的 xmas-play-2026/ 都在 silas4336.github.io 這個 origin，caches 是整個 origin 共用的。
// 先放好「別的 App」與「自己舊版」的快取，再真的安裝兩支 sw.js，看 activate 後剩下哪些；最後斷線，確認兩個 App 都還開得起來。
// 零依賴，瀏覽器與本機伺服器見 scripts/cdp.mjs。
import { openBrowser } from './cdp.mjs';

const { origin, setOffline, send, evaluate, goto, errors, close } = await openBrowser();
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

const out = {};
try {
  await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await goto(`${origin}/style.css`); // 同 origin、不會註冊 Service Worker 的網址
  await seed(['xmas-play-v20', 'gta6-guide-v1', 'gta6-guide-v12', 'gta6-images-v1', 'gta6-images-v2', 'neko-app-v1', 'neko-app-v4']);
  out.before = await names();
  out.afterGta6 = await install('gta6');
  out.afterNeko = await install('neko');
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
