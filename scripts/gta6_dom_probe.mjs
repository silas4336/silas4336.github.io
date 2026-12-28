// gta6/「v14 內容＋無障礙修正」融合後的實測，不用瀏覽器：node scripts/gta6_dom_probe.mjs → 印出 JSON（scripts/test_site.py 的 Gta6FusionTest 會呼叫）。
// 只跑其中幾段：node scripts/gta6_dom_probe.mjs gta6/index.html focus search。
// 頁面跑在 mini_dom.mjs 的迷你 DOM，顏色與定位由 mini_css.mjs 算；版面、真正的列印與 Service Worker 安裝仍由 gta6_probe.mjs／sw_probe.mjs 開瀏覽器測。零依賴。
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';
import { openApp } from './mini_dom.mjs';
import { styler } from './mini_css.mjs';

const INDEX = process.argv[2] ? path.resolve(process.argv[2]) : path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'gta6', 'index.html');
const V14_ROUTES = ['#/checklists?t=trophy', '#/checklists?t=chal', '#/checklists?t=progress', '#/tools', '#/tools/clock', '#/tools/stats', '#/tools/radio', '#/gold-weapons', '#/special-vehicles', '#/outfits',
  '#/collect-hub?t=1010', '#/collect-hub?t=flm', '#/collect-hub?t=cards', '#/collect-hub?t=sum', '#/updates', '#/endings', '#/wiki'];
const OLD_ROUTES = ['#/', '#/book/1', '#/ch/1', '#/checklists', '#/secrets', '#/codes', '#/eggs', '#/settings', '#/search'];
const OFF = [['gta6.spoil', '"off"']];
const open = async (seed = [], opt = {}) => { const a = openApp(INDEX, { storage: new Map([...OFF, ...seed]), ...opt }); await a.settle(); return a; };
const TINT = '.tclock,.sp-gate2'; // 底色是淡淡漸層的卡片
const PAYLOAD = '<img src=x onerror="window.__xss=1"><b>粗</b>' + '長'.repeat(2400);
const parts = {}; // 每一段各自開頁、互不相干，最後一起跑

// 每一頁都開得起來，而且資料一筆不少（頁面上的列數，不是檔案裡的筆數）
parts.pages = async () => {
  const a = await open(), E = () => a.win.EXTRAS, r = {};
  const rows = async (route, sel) => { await a.go(route); await a.settle(); return a.$$(sel, a.view).length; };
  r['獎盃'] = [await rows('#/checklists?t=trophy', '.ditem .chk'), a.win.CODEX.cards.trophy.length];
  r['挑戰'] = [await rows('#/checklists?t=chal', '.ditem .chk'), a.win.CODEX.cards.challenge.length];
  r['金武'] = [await rows('#/gold-weapons', '[data-exid]'), E().goldWeapons.length];
  r['特殊載具'] = [await rows('#/special-vehicles', '[data-exid]'), E().specialVehicles.length];
  r['服裝'] = [await rows('#/outfits', '[data-exid]'), E().outfits.length];
  r['壁畫'] = [await rows('#/collect-hub?t=1010', '[data-exid]'), E().collectGuides.murals1010.murals.length];
  r['卡組'] = [await rows('#/collect-hub?t=cards', '[data-exid]'), E().collectGuides.cardSets.length];
  r['電台'] = [await rows('#/tools/radio', 'details.chap'), E().radio.length];
  r['歌曲'] = [await rows('#/tools/radio', 'details.chap li'), E().radio.reduce((n, s) => n + s.songs.length, 0)];
  r['能力'] = [await rows('#/tools/stats', '.st-alloc'), E().statAlloc.length];
  r['時間視窗'] = [await rows('#/tools/clock', '.card .pad b'), E().timeWindows.length];
  r['漏洞'] = [await rows('#/updates', '.st-gl'), E().glitches.length];
  r['地圖'] = [await rows('#/tools', '.dual-map'), E().maps.length];
  r['底部分頁'] = [a.$$('#nav a').length, 5];
  r.errors = a.errors.map(String);
  a.close();
  return r;
};

// 分類鈕選了哪一個，讀屏要聽得出來：role=tab 只看 aria-selected，寫 aria-pressed 不會念；按鈕與欄位都要有名字
parts.names = async () => {
  const a = await open(), r = {};
  for (const route of [...OLD_ROUTES, ...V14_ROUTES]) {
    await a.go(route);
    r[route] = { mute: a.$$('[role=tab]:not([aria-selected]),[role=tablist]').map(e => a.label(e).slice(0, 20)),
      nameless: a.$$('button,input,a').filter(e => !e.hidden && !(e.getAttribute('aria-label') || e.textContent.trim() || e.closest('label'))).map(e => e.localName + '.' + e.className) };
  }
  await a.go('#/endings'); r.sim = a.$$('.sim-row .chip').slice(0, 4).map(e => e.getAttribute('aria-label') || e.textContent);
  await a.go('#/collect-hub?t=flm'); r.flm = a.$$('.cnt-ctrl button').map(e => e.getAttribute('aria-label') || e.textContent);
  a.close();
  return r;
};

// 儲存內容被改壞：v14 的四個鍵也不能讓攻略打不開，也不能畫出 NaN
parts.badData = async () => {
  const r = {};
  for (const [name, v] of Object.entries({ null: 'null', 數字: '5', 字串: '"x"', 物件: '{"endAt":"x","remMs":null,"a":1}', 清單: '[null,1,{}]', '不是 JSON': '[' })) {
    const a = await open(['exCol', 'flamingo', 'statAlloc', 'romTimer'].map(k => ['gta6.' + k, v])), text = [];
    for (const route of ['#/tools/clock', '#/tools/stats', '#/collect-hub?t=flm', '#/gold-weapons', '#/checklists?t=progress', '#/settings']) { await a.go(route); text.push(a.view.textContent); }
    r[name] = { errors: a.errors.map(String), short: text.filter(t => t.length < 100).length, junk: text.some(t => /NaN|undefined|\[object/.test(t)) };
    a.close();
  }
  return r;
};

// 存不進去要說出來：v14 的收集、紅鶴、能力分配、倒數計時
parts.full = async () => {
  const r = {};
  for (const [name, route, pick] of [['金武', '#/gold-weapons', a => a.$('.chk', a.view)], ['紅鶴', '#/collect-hub?t=flm', a => a.byText('+1')], ['能力', '#/tools/stats', a => a.$('[data-sa=j]')], ['倒數', '#/tools/clock', a => a.byText('開始 18 分鐘倒數')]]) {
    const a = await open(); await a.go(route); a.limit.full = true;
    await a.press(pick(a)); r[name] = a.toast(); a.close();
  }
  return r;
};

// 兩個分頁各改各的：後存的那頁不能把先存的蓋掉
parts.tabs = async () => {
  const storage = new Map(OFF), peers = [], a = openApp(INDEX, { storage, peers }), b = openApp(INDEX, { storage, peers });
  await a.settle(); await a.go('#/gold-weapons'); await b.go('#/outfits');
  await a.press(a.$('.chk', a.view)); await a.settle(5); await b.press(b.$('.chk', b.view)); await b.settle(5);
  await a.go('#/collect-hub?t=flm'); await b.go('#/collect-hub?t=flm');
  await a.press(a.byText('+5')); await a.settle(5); await b.press(b.byText('+1')); await b.settle(5);
  await a.go('#/tools/stats'); await b.go('#/tools/stats');
  await a.press(a.$$('[data-sa=j]')[0]); await a.settle(5); await b.press(b.$$('[data-sa=l]')[1]); await b.settle(5);
  const get = k => JSON.parse(storage.get('gta6.' + k));
  const r = { exCol: get('exCol').length, flamingo: get('flamingo'), stat: Object.values(get('statAlloc')).sort(), shownInA: a.$$('.st-alloc [aria-pressed=true]').filter(x => x.dataset.sa).length };
  // 別的分頁打勾時，這頁長清單的捲動位置與焦點不動
  await a.go('#/special-vehicles'); a.win.scrollY = 1200; const at = a.$$('.chk', a.view)[7]; at.focus(); const want = a.label(at);
  await b.go('#/outfits'); await b.press(b.$$('.chk', b.view)[3]); await b.settle(8); await a.settle(8);
  r.stay = { y: a.win.scrollY, focus: a.label(a.doc.activeElement) === want, redrawn: !at.isConnected };
  r.errors = [...a.errors, ...b.errors].map(String); a.close(); b.close();
  return r;
};

// 備份碼：v3 一進一出相同；v1、v2 照樣能還原；壞掉的碼不動現在的進度
parts.backup = async () => {
  const a = await open(); const r = { tries: {} };
  const copy = async app => { await app.go('#/settings'); await app.press(app.byText('複製')); return JSON.parse(Buffer.from(app.win._clip.slice(5), 'base64').toString('utf8')); };
  const paste = async (app, o) => { app.$$('.toast').forEach(t => t.remove()); await app.go('#/settings'); app.win.prompt = () => 'GTA6:' + Buffer.from(JSON.stringify(o)).toString('base64'); await app.press(app.byText('貼上')); return app.toast(); };
  await a.go('#/gold-weapons'); for (const i of [0, 3, 9]) await a.press(a.$$('.chk', a.view)[i]);
  await a.go('#/checklists?t=trophy'); await a.press(a.$$('.chk', a.view)[2]); await a.go('#/checklists?t=chal'); await a.press(a.$$('.chk', a.view)[5]);
  await a.go('#/collect-hub?t=flm'); await a.press(a.byText('+5')); await a.go('#/tools/stats'); await a.press(a.$('[data-sa=both]'));
  await a.go('#/book/1'); await a.press(a.$('.chkbtn'));
  const code = await copy(a), b = await open(); r.toast = await paste(b, code); r.v = code.v; r.keys = Object.keys(code).sort(); r.same = JSON.stringify(await copy(b)) === JSON.stringify(code);
  r.filled = [code.exCol.length, code.col.length, code.flamingo, Object.keys(code.statAlloc).length, code.done.length];
  for (const [name, bad] of Object.entries({ 進階收集壞掉: { ...code, done: [], exCol: 7 }, 清單壞掉: { ...code, done: [], ticks: { a: 1 } }, 空的: null, 版本太新: { v: 9 } })) r.tries[name] = [await paste(b, bad), JSON.stringify(await copy(b)) === JSON.stringify(code)];
  for (const v of [1, 2]) { const c = await open(); const t = await paste(c, { v, done: code.done, fav: [], steps: {}, ticks: [], col: code.col }); const got = await copy(c); r['v' + v] = [t, got.done.length, got.col.length, got.v]; c.close(); }
  r.errors = [...a.errors, ...b.errors].map(String); a.close(); b.close();
  return r;
};

// 鍵盤按下去之後重畫：焦點留在原位；項目被收掉時移到下一項；內容換掉時落在新內容上，不掉回頁首
parts.focus = async () => {
  const r = {};
  for (const [name, route, before, pick] of [
    ['漏洞狀態', '#/updates', null, a => a.byText('已修正 (', '.chip')],
    ['挑戰分類', '#/checklists?t=chal', null, a => a.byText('犯罪', '.chip')],
    ['挑戰打勾', '#/checklists?t=chal', null, a => a.$$('.chk', a.view)[4]],
    ['只看未達成的挑戰打勾', '#/checklists?t=chal', '未達成', a => a.$$('.chk', a.view)[4]],
    ['只看未達成的獎盃打勾', '#/checklists?t=trophy', '未達成', a => a.$$('.chk', a.view)[4]],
    ['總表打勾', '#/checklists?t=progress', null, a => a.$('.prow .chk', a.view)],
    ['模擬器選項', '#/endings', null, a => a.byText('等約 1 分鐘選隱藏交易')],
    ['模擬器條件', '#/endings', null, a => a.$('.sim-row .chip')],
  ]) {
    const a = await open(); await a.go(route); await a.settle();
    if (before) await a.press(a.byText(before, '.chip'));
    const list = a.$$('.chk', a.view), el = pick(a), next = list[list.indexOf(el) + 1], pos = e => e.closest('.ditem,.prow,.sim-row')?.querySelector('b')?.textContent || e.textContent.replace(/[\d/]+$/, '');
    const from = pos(el), after = before && next ? pos(next) : from;
    await a.press(el); const to = a.doc.activeElement;
    r[name] = { want: after, got: to === a.doc.body ? '頁首' : pos(to) }; a.close();
  }
  { const a = await open([['gta6.spoil', '"auto"']]); await a.go('#/checklists?t=trophy'); await a.settle(); const lock = a.byText('主線隱藏獎盃', 'button'); await a.press(lock); r['單獨顯示隱藏獎盃'] = { want: 'chk', got: a.doc.activeElement.className || '頁首' }; a.close(); }
  { const a = await open(); await a.go('#/endings'); await a.settle(); const cb = a.$('.sp-gate2 input'); cb.focus(); cb.click(); await a.press(a.byText('步驟 2', '.sp-gate2 button')); await a.settle();
    r['展開結局'] = { want: '收合並重新上鎖（防雷）', got: a.label(a.doc.activeElement), rows: a.$$('.sp-gate2 .card .pad').length };
    await a.press(a.doc.activeElement === a.doc.body ? a.byText('收合並重新上鎖') : a.doc.activeElement); r['重新上鎖'] = { want: 'input', got: a.doc.activeElement.localName }; a.close(); }
  return r;
};

// 搜尋與篩選欄位：貼上長文只留 100 字、當純文字；搜尋摘要的標亮就是搜尋的字；結局內容搜不到；點進去的分頁要對
parts.search = async () => {
  const a = await open(), r = { fields: {}, marks: {}, spoil: {} };
  for (const route of ['#/search', '#/codes', '#/eggs', '#/codex/weapon', '#/tools/radio', '#/gold-weapons', '#/special-vehicles', '#/tools/radio?q=' + encodeURIComponent('長'.repeat(500))]) {
    await a.go(route); await a.settle(); const i = a.$('input[type=search]', a.view), had = i.value.length; await a.type(i, had ? i.value : PAYLOAD);
    r.fields[route.slice(0, 20)] = { max: i.maxLength, len: i.value.length, label: !!i.getAttribute('aria-label'), html: a.$$('img[src=x]', a.view).length, still: i.isConnected };
  }
  await a.go('#/search'); await a.settle(); const box = a.$('input[type=search]', a.view), fold = s => s.normalize('NFKC').toLowerCase().replace(/(?<=\d),(?=\d)/g, '');
  for (const q of ['金色', '1010', '$1,200', '紅鶴', 'Tom Petty', '01.003.001', '複製器', '漏洞']) {
    await a.type(box, q); const hits = a.$$('.hit', a.view), terms = fold(q).split(' ');
    r.marks[q] = { hits: hits.length, unmarked: hits.filter(x => !x.querySelector('mark')).length, wrong: a.$$('.hit mark', a.view).map(m => m.textContent).filter(t => !terms.includes(fold(t))).slice(0, 3) };
  }
  for (const v of a.win.EXTRAS.endingVariants) { await a.type(box, v.outcome.slice(0, 14)); r.spoil[v.code + v.name] = a.$$('.hit', a.view).length; }
  r.tabs = {}; for (const [q, t] of [[a.win.EXTRAS.collectGuides.flamingos.zones[2].n, 'flm'], [a.win.EXTRAS.collectGuides.cardSets[4].n, 'cards'], [a.win.EXTRAS.collectGuides.murals1010.murals[0].n, '1010']]) { await a.type(box, q); r.tabs[t] = [...new Set(a.$$('a.hit', a.view).map(x => x.getAttribute('href')).filter(x => x.startsWith('#/collect-hub')))]; }
  r.errors = a.errors.map(String); a.close();
  return r;
};

// 擴充資料第一次載入失敗：不能整個分頁都救不回來，再按一次就要重抓
parts.retry = async () => {
  const a = await open([], { broken: new Set(['extras.js', 'codex.js']) }), r = {};
  await a.go('#/gold-weapons'); r.down = a.view.textContent; await a.go('#/checklists?t=trophy'); r.codexDown = a.$$('.ditem', a.view).length;
  await a.go('#/endings'); const cb = a.$('.sp-gate2 input'); cb.click(); const go = a.byText('步驟 2', '.sp-gate2 button'); await a.press(go); await a.settle();
  r.gate = { toast: a.toast(), focus: a.doc.activeElement === go, text: go.textContent };
  a.broken.clear(); await a.press(go); await a.settle(); r.gateBack = a.$$('.sp-gate2 .card .pad').length;
  await a.go('#/gold-weapons'); r.back = a.$$('[data-exid]', a.view).length; await a.go('#/checklists?t=trophy'); await a.settle(); r.codexBack = a.$$('.ditem', a.view).length;
  a.close(); return r;
};

// 紅鶴在收集頁和 100% 總表各有一個計數器：兩邊加減都要一致
parts.flamingo = async () => {
  const a = await open(), inTable = async () => { await a.go('#/checklists?t=progress'); await a.settle(); return a.$$('.prow', a.view).find(r => r.textContent.includes('紅鸛')); };
  const plus = (await inTable()).querySelectorAll('.pctl button').at(-1); for (let i = 0; i < 3; i++) await a.press(plus);
  await a.go('#/collect-hub?t=flm'); const r = { hubAfterTable: a.$('.cnt-ctrl output').textContent }; await a.press(a.byText('-1', '.cnt-ctrl button')); await a.press(a.byText('-1', '.cnt-ctrl button'));
  r.hub = a.$('.cnt-ctrl output').textContent; r.table = (await inTable()).querySelector('.pnum').textContent; a.close();
  return r;
};

// 倒數計時：狀態有念出來、數字不會每 0.25 秒重念、到期有提示、離開再回來還在
parts.clock = async () => {
  const a = await open(); await a.go('#/tools/clock'); const st = () => a.$('.tclock [role=status]'), r = { status: !!st() };
  await a.press(a.byText('開始 18 分鐘倒數')); r.running = st()?.textContent; let writes = 0; const el = st();
  if (el) { const put = el._put; el._put = function (...x) { writes++; return put.apply(this, x); }; } await a.settle(160); r.rewrites = writes;
  await a.go('#/tools'); await a.go('#/tools/clock'); r.kept = !!a.byText('暫停計時'); const range = a.$('input[type=range]', a.view); range.value = '2'; range.dispatchEvent(new a.win.Event('input')); r.slider = range.getAttribute('aria-valuetext');
  a.close(); const b = await open([['gta6.romTimer', JSON.stringify({ endAt: Date.now() - 5, remMs: 0, alert: false })]]); await b.go('#/tools/clock'); r.zero = [b.$('.tclock-num').textContent, b.$('.tclock [role=status]')?.textContent, b.$('.tclock').classList.contains('is-warn')]; b.close();
  return r;
};

// 顏色：深色、淺色、跟著系統的淺色與列印，每一頁看得見的小字對比都要夠；列印與放大到 400% 時沒有東西浮在內文上
parts.paint = async () => {
  const r = { contrast: {}, print: {}, zoom: {} };
  const warn = [['gta6.romTimer', JSON.stringify({ endAt: 0, remMs: 0, alert: false })]];
  for (const [name, theme, scheme, type] of [['深色', 'dark', 'dark', 'screen'], ['淺色', 'light', 'dark', 'screen'], ['跟著系統的淺色', 'auto', 'light', 'screen'], ['列印', 'dark', 'dark', 'print']]) {
    const a = await open([['gta6.theme', JSON.stringify(theme)], ...warn], { media: { 'prefers-reduced-motion': 'reduce', 'prefers-color-scheme': scheme } }); r.contrast[name] = { measured: 0, low: {} };
    const measure = route => { const { measured, low } = styler(INDEX, a, { type, 'prefers-color-scheme': scheme, width: 1280, height: 720 }).lowContrast(a.doc.body, TINT); r.contrast[name].measured += measured; for (const k in low) (r.contrast[name].low[k] ||= [route, ...low[k]]); };
    for (const route of [...OLD_ROUTES, ...V14_ROUTES]) { await a.go(route); await a.settle(); const c = a.$('.chk,.chkbtn', a.view); if (c) { c.click(); a.$$('.toast').forEach(t => t.remove()); } measure(route); }
    await a.go('#/endings'); await a.settle(); a.$('.sp-gate2 input').click(); await a.press(a.byText('步驟 2', '.sp-gate2 button')); await a.settle(); measure('#/endings（已展開）'); a.close();
    const b = await open([['gta6.theme', JSON.stringify(theme)], ['gta6.spoil', '1']], { media: { 'prefers-color-scheme': scheme, 'prefers-reduced-motion': 'reduce' } }); await b.go('#/endings'); await b.settle();
    const { low } = styler(INDEX, b, { type, 'prefers-color-scheme': scheme, width: 1280, height: 720 }).lowContrast(b.view, TINT); for (const k in low) (r.contrast[name].low[k] ||= ['#/endings（防雷中）', ...low[k]]); b.close();
  }
  const a = await open();
  for (const route of ['#/book/1', ...V14_ROUTES]) {
    await a.go(route); await a.settle();
    const p = styler(INDEX, a, { type: 'print', width: 794, height: 1123 }), z = styler(INDEX, a, { width: 320, height: 180 }), all = a.$$('body *'), at = (s, e) => s.shown(e) && s.get(e, 'position') === 'fixed';
    r.print[route] = all.filter(e => at(p, e)).map(e => e.id || e.className); r.zoom[route] = all.filter(e => at(z, e) && !e.closest('.vi-bg,#prog')).map(e => e.id || e.className);
  }
  a.close(); return r;
};

// Service Worker：用假的 caches 與 fetch 跑真的 sw.js，看離線、伺服器出錯時拿不拿得到 v14 的 extras.js，以及會不會動到別的 App 的快取
parts.sw = async () => {
  const boxes = new Map(), box = n => { if (!boxes.has(n)) boxes.set(n, new Map()); const m = boxes.get(n), k = q => typeof q === 'string' ? new URL(q, 'https://x.test/gta6/').href : q.url;
    return { put: async (q, v) => { m.set(k(q), v); }, match: async q => m.get(k(q)), keys: async () => [...m.keys()].map(url => ({ url })), delete: async q => m.delete(k(q)), addAll: async l => { for (const q of l) m.set(k(q), { ok: true, status: 200, type: 'basic', body: '快取的 ' + k(q).split('/').pop(), clone() { return this; } }); } }; };
  const caches = { open: async n => box(n), keys: async () => [...boxes.keys()], delete: async n => boxes.delete(n), match: async q => { for (const n of boxes.keys()) { const v = await box(n).match(q); if (v) return v; } } };
  let net = '通'; const on = {}, self = { addEventListener: (t, f) => { on[t] = f; }, skipWaiting: async () => {}, clients: { claim: async () => {} }, location: new URL('https://x.test/gta6/sw.js'), registration: { scope: 'https://x.test/gta6/' } };
  class Req { constructor(u, o = {}) { this.url = new URL(u, 'https://x.test/gta6/').href; this.method = 'GET'; this.mode = o.mode || 'no-cors'; } }
  const fetch = async q => { if (net === '斷') throw new TypeError('離線'); const bad = net === '壞'; return { ok: !bad, status: bad ? 503 : 200, type: 'basic', body: bad ? '錯誤頁' : '新的 ' + (q.url || q).split('/').pop(), clone() { return this; } }; };
  vm.runInNewContext(fs.readFileSync(path.join(path.dirname(INDEX), 'sw.js'), 'utf8'), { self, caches, fetch, Request: Req, URL, setTimeout, clearTimeout, console: { warn() {} }, Promise, Response: class {}, location: self.location });
  const wait = async (type, extra = {}) => { const jobs = []; let answer; on[type]({ waitUntil: p => jobs.push(Promise.resolve(p).catch(() => {})), respondWith: p => { answer = p; }, ...extra }); const v = await answer; await Promise.all(jobs); return v; };
  for (const n of ['xmas-play-v20', 'neko-app-v4', 'gta6-guide-v14', 'gta6-guide-v30', 'gta6-images-v2']) box(n);
  await wait('install'); await wait('activate'); const r = { left: [...boxes.keys()].sort() };
  const get = async f => (await wait('fetch', { request: new Req(f) }))?.body;
  for (const s of ['通', '壞', '斷']) { net = s; r[s] = {}; for (const f of ['extras.js', 'data.js', 'index.html']) r[s][f] = await get(f); }
  return r;
};

const only = process.argv.slice(3);
const names = Object.keys(parts).filter(n => !only.length || only.includes(n));
const done = await Promise.all(names.map(n => parts[n]()));
console.log(JSON.stringify(Object.fromEntries(names.map((n, i) => [n, done[i]]))));
