// gta6/ 的進度儲存、焦點與列印實測：node scripts/gta6_probe.mjs → 印出 JSON（scripts/test_site.py 的 Gta6HeadlessTest 會呼叫）。零依賴，見 scripts/cdp.mjs。
import { openBrowser, sleep } from './cdp.mjs';

const { origin, send, evaluate, goto, key, errors, close } = await openBrowser();
let n = 0;
const PNG = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
const until = (cond, ms = 5000) => evaluate(`new Promise(r => { const t0 = Date.now(), t = setInterval(() => { const v = (() => { try { return ${cond}; } catch (e) { return false; } })(); if (v || Date.now() - t0 > ${ms}) { clearInterval(t); r(!!v); } }, 50); })`);
// 先在同網域、不會執行攻略的網址放好儲存內容，再開攻略
const openWith = async (items, route) => {
  await goto(`${origin}/style.css`);
  await evaluate(`(() => { localStorage.clear(); for (const [k, v] of Object.entries(${JSON.stringify(items)})) localStorage.setItem('gta6.' + k, v); })()`);
  errors.length = 0;
  await goto(`${origin}/gta6/?n=${++n}${route}`);
};
const FOCUS = `(e => e === document.body ? 'body' : (e.getAttribute('aria-label') || e.textContent).trim())(document.activeElement)`;

// 儲存內容壞掉（型別不對、被別的程式改過）：攻略照樣開得起來
const probeBadData = async () => {
  const out = {};
  for (const [name, items] of Object.entries({
    'null': { done: 'null', fav: 'null', ticks: 'null', col: 'null', pcounts: 'null', steps: 'null', memos: 'null', open: 'null' },
    '數字': { done: '5', fav: '5', ticks: '5', col: '5', pcounts: '5', steps: '5', memos: '5', open: '5', pos: '5', spoil: '99', fs: '"x"' },
    '物件': { done: '{}', fav: '{}', ticks: '{}', col: '{}', open: '{}', pos: '{}', spoil: '{}' },
    '清單裡混了別的': { done: '[null,1,{}]', ticks: '[null,1]', pos: '[]', memos: '[1]' },
    '不是 JSON': { done: '[', ticks: 'x', memos: '{' },
  })) {
    await openWith(items, '#/');
    out[name] = { text: await evaluate(`document.getElementById('view').innerText.trim().length`), errors: [...errors] };
  }
  return out;
};

// 存不進去（容量滿、瀏覽器擋住）：不能說「已儲存」
const probeFull = async () => {
  await openWith({}, '#/book/1');
  await evaluate(`Storage.prototype.setItem = () => { throw new DOMException('full', 'QuotaExceededError'); }`);
  await evaluate(`[...document.querySelectorAll('.rcard-f .rbtn')].find(b => b.textContent === '筆記').click()`);
  await evaluate(`(() => { document.querySelector('.memo-ed textarea').value = '測試筆記'; [...document.querySelectorAll('.memo-ed .btn')].find(b => b.textContent === '儲存筆記').click(); })()`);
  const memo = await evaluate(`document.querySelector('.toast')?.innerText || ''`);
  await evaluate(`document.querySelector('.toast')?.remove(); document.querySelector('.chkbtn[aria-pressed=false]').click()`);
  return { memo, done: await evaluate(`document.querySelector('.toast')?.innerText || ''`), saved: await evaluate(`localStorage.getItem('gta6.memos')`) };
};

// 兩個分頁都開著，各改各的：後存的那頁不能把先存的蓋掉
const probeTabs = async () => {
  await openWith({ spoil: '"off"' }, '#/'); await goto(`${origin}/style.css`);
  await evaluate(`Promise.all(['a', 'b'].map(id => new Promise(ok => { const f = Object.assign(document.createElement('iframe'), { id, src: '/gta6/?t=' + id + '#/book/1', width: 390, height: 700 }); f.onload = ok; document.documentElement.append(f); })))`);
  const act = (id, js) => evaluate(`(d => { ${js} })(document.getElementById('${id}').contentDocument)`);
  const memo = (id, i, text) => act(id, `[...d.querySelectorAll('.rcard')][${i}].querySelectorAll('.rcard-f .rbtn')[1].click(); d.querySelector('.memo-ed textarea').value = '${text}'; [...d.querySelectorAll('.memo-ed .btn')].at(-1).click();`);
  await act('a', `d.querySelectorAll('.chkbtn')[0].click()`); await memo('a', 0, '甲頁'); await sleep(300);
  await act('b', `d.querySelectorAll('.chkbtn')[1].click()`); await memo('b', 1, '乙頁'); await sleep(300);
  const get = k => evaluate(`JSON.parse(localStorage.getItem('gta6.${k}'))`);
  return { done: (await get('done')).length, memos: Object.values(await get('memos')).sort(), shownInA: await evaluate(`document.getElementById('a').contentDocument.querySelectorAll('.chkbtn[aria-pressed=true]').length`) };
};

// 還原到一半才發現備份碼壞掉：原本的進度要原封不動
const probeRestore = async () => {
  await openWith({ spoil: '"off"' }, '#/book/1');
  await evaluate(`document.querySelectorAll('.chkbtn')[0].click(); location.hash = '#/settings'`); await sleep(200);
  const count = () => evaluate(`document.getElementById('view').innerText.match(/任務 (\\d+)\\//)[1]`);
  const before = await count(), out = { before, tries: {} };
  for (const [name, o] of Object.entries({ 收藏壞掉: { v: 2, done: [], fav: 5 }, 清單壞掉: { v: 2, done: [], ticks: { a: 1 } }, 步驟壞掉: { v: 2, done: [], memos: 5, col: 7 } })) {
    await evaluate(`window.prompt = () => ${JSON.stringify('GTA6:' + Buffer.from(JSON.stringify(o)).toString('base64'))}; [...document.querySelectorAll('#view .btn')].find(b => b.textContent === '貼上').click()`);
    const toast = await evaluate(`document.querySelector('.toast')?.innerText || ''`);
    await evaluate(`location.hash = '#/'`); await sleep(100); await evaluate(`location.hash = '#/settings'`); await sleep(100);
    out.tries[name] = { toast, after: await count() };
  }
  return out;
};

// 鍵盤按「離線截圖」「重試」「顯示圖片」後，焦點不掉回頁首
const probeFocus = async () => {
  const out = {};
  await openWith({}, '#/book/1');
  await until(`navigator.serviceWorker.controller`);
  const btn = `[...document.querySelectorAll('.ch-ov-acts .rbtn')].find(b => b.textContent.startsWith('離線截圖'))`;
  await until(btn);
  await evaluate(`window.__b = ${btn}; window.fetch = () => new Promise(r => setTimeout(r, 40)); __b.focus()`);
  await key('Enter', 13);
  out.busy = await evaluate(`({ text: __b.textContent, here: document.activeElement === __b })`);
  await key('Enter', 13); // 下載中再按一次不能重複下載
  await until(`__b.textContent.startsWith('離線截圖')`, 15000);
  out.download = await evaluate(`({ here: document.activeElement === __b, text: __b.textContent })`);
  await until(`document.querySelector('.shot .imgbtn')`, 200) || await evaluate(`document.querySelector('.shot').scrollIntoView({ block: 'center' })`);
  out.found = await until(`document.querySelector('.shot .imgbtn')`);
  await evaluate(`window.__f = document.querySelector('.shot .imgbtn').closest('.shot'); __f.querySelector('.imgbtn').focus()`);
  await key('Enter', 13); await sleep(100);
  await until(`!__f.classList.contains('loading')`);
  out.retryFails = await evaluate(`({ inside: __f.contains(document.activeElement), label: ${FOCUS} })`);
  await evaluate(`(() => { const d = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, 'src'); Object.defineProperty(HTMLImageElement.prototype, 'src', { ...d, set() { d.set.call(this, '${PNG}'); } }); __f.querySelector('.imgbtn')?.focus(); })()`);
  await key('Enter', 13); await until(`__f.classList.contains('ok')`);
  out.retryWorks = await evaluate(`({ inside: __f.contains(document.activeElement), label: ${FOCUS} })`);
  return out;
};

// 列印：不管選哪個主題，浮動的頂欄與導覽不印、字在白紙上看得清楚、還沒捲到的區塊也印得出來
const probePrint = async () => {
  const out = {};
  for (const [route, theme, scheme] of [['#/', 'dark', 'dark'], ['#/book/1', 'light', 'dark'], ['#/codes', 'auto', 'light'], ['#/checklists', 'auto', 'dark'], ['#/checklists?t=trophy', 'dark', 'dark'], ['#/tools/clock', 'light', 'light']]) {
    const features = [{ name: 'prefers-reduced-motion', value: 'no-preference' }, { name: 'prefers-color-scheme', value: scheme }];
    await send('Emulation.setEmulatedMedia', { media: '', features });
    await openWith({ theme: JSON.stringify(theme), spoil: '"off"' }, route); await sleep(400);
    await send('Emulation.setEmulatedMedia', { media: 'print', features }); await sleep(600);
    out[route] = await evaluate(`(() => {
      const lum = c => { const [r, g, b] = c.match(/[\\d.]+/g).map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
      const shown = e => e.checkVisibility();
      return { fixed: [...document.querySelectorAll('body *')].filter(e => shown(e) && getComputedStyle(e).position === 'fixed').map(e => e.id || e.className),
        bg: getComputedStyle(document.body).backgroundColor, ink: +(1.05 / (lum(getComputedStyle(document.body).color) + .05)).toFixed(1),
        invisible: [...document.querySelectorAll('.rv')].filter(e => +getComputedStyle(e).opacity < 1).length, left: Math.round(document.querySelector('main').getBoundingClientRect().left) }; })()`);
  }
  await send('Emulation.setEmulatedMedia', { media: '', features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });
  return out;
};

// 搜尋結果的摘要：要看得到找到的那一段，標亮的字要真的是搜尋的字（回傳沒標亮的筆數與標錯的字）
const probeSearch = async () => {
  const out = {};
  await openWith({ spoil: '"off"' }, '#/search'); await until('window.CODEX');
  for (const q of ['傑森', '$1,200', '1200', '…', '警用 無線電']) {
    out[q] = await evaluate(`(async () => { const i = document.querySelector('input[type=search]'); i.value = ${JSON.stringify(q)}; i.dispatchEvent(new Event('input')); await new Promise(r => setTimeout(r, 400));
      const fold = s => s.normalize('NFKC').toLowerCase().replace(/(?<=\\d),(?=\\d)/g, ''), terms = fold(i.value).split(' '), hits = [...document.querySelectorAll('.hit')];
      return { hits: hits.length, unmarked: hits.filter(h => !h.querySelector('mark')).length, wrong: [...new Set(hits.flatMap(h => [...h.querySelectorAll('mark')].map(m => m.textContent)).filter(t => !terms.includes(fold(t))))].slice(0, 5) }; })()`);
  }
  return out;
};

// 桌機放大到 400%（1280×720 只剩 320×180）：往下讀時，固定的列不可把內文蓋掉；回到頁首仍按得到
const probeZoom = async () => {
  const out = {};
  for (const [name, width, height] of [['200%', 640, 360], ['400%', 320, 180]]) {
    await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
    await openWith({ spoil: '"off"' }, '#/book/1'); await sleep(300);
    out[name] = await evaluate(`(async () => {
      const top = [...document.querySelectorAll('.top,.nav,.rb-bar')].map(e => e.getBoundingClientRect());
      const apart = top.every((a, i) => top.every((b, j) => i >= j || a.bottom <= b.top + 1 || b.bottom <= a.top + 1)), h1 = document.querySelector('#view h1').getBoundingClientRect();
      const r = { apart, titleClear: top.every(b => b.top >= h1.bottom || b.bottom <= h1.top), sideways: document.documentElement.scrollWidth > innerWidth };
      scrollTo(0, 900); await new Promise(ok => setTimeout(ok, 200));
      r.covered = +([...Array(innerHeight).keys()].filter(y => document.elementFromPoint(innerWidth / 2, y)?.closest('.top,.nav,.rb-bar')).length / innerHeight).toFixed(2);
      return r; })()`);
  }
  await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  return out;
};

const out = {};
try {
  await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });
  for (const [name, fn] of Object.entries({ badData: probeBadData, full: probeFull, tabs: probeTabs, restore: probeRestore, focus: probeFocus, print: probePrint, search: probeSearch, zoom: probeZoom })) out[name] = await fn();
} finally {
  await close();
}
console.log(JSON.stringify(out));
