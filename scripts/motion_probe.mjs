// 無頭瀏覽器實測「減少動態效果」：node scripts/motion_probe.mjs → 印出 JSON（scripts/test_site.py 的 MotionHeadlessTest 會呼叫）。
// 零依賴：瀏覽器與本機伺服器見 scripts/cdp.mjs（Node 18+、本機 Chrome／Edge 或 CHROME_PATH；外部網址一律攔下，不連網）。
// 每頁分別在 prefers-reduced-motion: reduce／no-preference 下量全頁（含 ::before／::after）最長轉場與動畫秒數、
// html 的 scroll-behavior，並實按 Tab 看第一個焦點（跳過連結）的焦點框。
import { openBrowser } from './cdp.mjs';

const PAGES = process.argv.slice(2);
const { origin, send, evaluate, goto, key, errors, close } = await openBrowser();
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

// 觸控手機（320／360px）：頂部列有沒有超出畫面、每顆鈕多大；從頭 Tab 到尾再 Shift+Tab 回來，有沒有焦點整個被黏在上面的頂部列蓋住；跳過連結與燈箱的鍵盤操作。
const NAV = `(() => { const r = document.querySelector('.top').getBoundingClientRect();
  return { coarse: matchMedia('(pointer:coarse)').matches, vw: document.documentElement.clientWidth, left: r.left, right: r.right, overflow: document.documentElement.scrollWidth,
    items: [...document.querySelectorAll('.top a,.top button')].map(e => { const b = e.getBoundingClientRect(); return { t: e.textContent.trim(), w: b.width, h: b.height, l: b.left, r: b.right }; }) }; })()`;
const STOP = `(() => { const a = document.activeElement; if (!a || a === document.body) return null;
  const r = a.getBoundingClientRect(), n = document.querySelector('.top').getBoundingClientRect();
  return { at: a.tagName.toLowerCase() + ' ' + (a.textContent.trim() || a.alt || '').slice(0, 30), top: r.top, bottom: r.bottom,
    covered: !a.closest('.top,.skip') && Math.min(r.bottom, innerHeight) - Math.max(r.top, n.bottom, 0) < Math.min(r.height, 24) }; })()`;
const LB = `(() => { const lb = document.getElementById('lb'), x = lb.querySelector('.lb-x'), r = x.getBoundingClientRect(), c = getComputedStyle(x);
  return { open: lb.open, onClose: document.activeElement === x, w: r.width, h: r.height, outline: c.outlineStyle, width: c.outlineWidth, color: c.outlineColor }; })()`;
const probeTouch = async rel => {
  const r = { nav: {} };
  for (const [width, height] of [[360, 740], [320, 568]]) { // 320×568 要在後面：接著的 Tab 巡檢用這個尺寸，矮螢幕才抓得到焦點被頂部列蓋住
    await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: true });
    await goto(`${origin}/${rel}?n=${++n}`);
    r.nav[width] = await evaluate(NAV);
  }
  r.stops = [];
  for (let i = 0; i < 80; i++) { await key('Tab', 9); const s = await evaluate(STOP); if (!s) break; r.stops.push(s); }
  r.stopsBack = []; // 往回走才會捲到上緣，最容易被頂部列蓋住
  await evaluate(`(() => { const l = [...document.querySelectorAll('a[href],button')].filter(e => e.getClientRects().length); l.at(-1).focus(); })()`);
  for (let i = 0; i < 80; i++) { await key('Tab', 9, 8); const s = await evaluate(STOP); if (!s) break; r.stopsBack.push(s); if (s.at.startsWith('a') && await evaluate(`document.activeElement.classList.contains('skip')`)) break; }
  await goto(`${origin}/${rel}?n=${++n}`);
  await key('Tab', 9); await key('Enter', 13);
  r.skipTo = await evaluate('document.activeElement.id'); await key('Tab', 9);
  r.nextInMain = await evaluate(`document.activeElement !== document.body && document.querySelector('main').contains(document.activeElement)`);
  r.lightbox = null;
  if (await evaluate(`!!document.querySelector('[data-zoom]')`)) {
    await evaluate(`document.documentElement.dataset.theme = 'light'; document.querySelector('[data-zoom]').focus()`);
    await key('Enter', 13); const opened = await evaluate(LB);
    // 原生 dialog：Tab 可以走到瀏覽器自己的介面（這時 activeElement 是 body），但不能跑到背後的頁面
    const trap = []; for (const mod of [0, 0, 0, 8]) { await key('Tab', 9, mod); trap.push(await evaluate(`(a => !a || a === document.body ? 'body' : document.getElementById('lb').contains(a) ? 'in' : 'out')(document.activeElement)`)); }
    const trapped = trap.includes('in') && !trap.includes('out');
    await key('Escape', 27);
    r.lightbox = { ...opened, trapped, closed: await evaluate(`!document.getElementById('lb').open`), restored: await evaluate(`document.activeElement === document.querySelector('[data-zoom]')`) };
  }
  return r;
};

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
  await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] }); // 不平滑捲動，Tab 後馬上量得到位置
  for (const rel of PAGES) { errors.length = 0; out[rel].touch = await probeTouch(rel); out[rel].touch.errors = [...errors]; }
} finally {
  await close();
}
console.log(JSON.stringify(out));
