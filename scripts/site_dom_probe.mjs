// 主站「新版型＋無障礙修正」融合後的實測，不用瀏覽器：node scripts/site_dom_probe.mjs [網站根目錄] → 印出 JSON（scripts/test_redesign.py 的 RedesignFusionTest 會呼叫）。
// 頁面跑在 mini_dom.mjs 的迷你 DOM（真的執行 site.js），顏色、定位與顯示與否由 mini_css.mjs 算 style.css。
// 版面沒有真的算：語言鈕那段用假的段落高度排出位置，實際版面由 motion_probe.mjs／interaction_probe.mjs 開瀏覽器量。零依賴。
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { openApp } from './mini_dom.mjs';
import { styler, toColor, contrast } from './mini_css.mjs';

const ROOT = process.argv[2] ? path.resolve(process.argv[2]) : path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const NAMES = ['index', 'work-website', 'work-maigpt', 'work-crm', 'work-agentic', 'work-side'];
const PAGES = [...NAMES.map(n => n + '.html'), ...NAMES.map(n => 'en/' + n + '.html'), '404.html'];
const open = (rel, opt = {}) => {
  const file = path.join(ROOT, rel);
  // site.js 會問 --bg 與 scroll-padding：交給迷你 CSS 算（主題會換，所以每次重算）
  const setup = a => { a.css = env => styler(file, a, { 'prefers-color-scheme': 'dark', ...env });
    a.win.getComputedStyle = e => { const c = a.css({ width: a.win.innerWidth, height: a.win.innerHeight }); return { getPropertyValue: k => c.get(e, k) || '', scrollPaddingTop: parseFloat(c.get(e, 'scroll-padding-top')) * (/rem/.test(c.get(e, 'scroll-padding-top') || '') ? 16 : 1) + 'px' }; }; };
  return openApp(file, { media: { 'prefers-reduced-motion': 'reduce', 'prefers-color-scheme': 'dark' }, setup, ...opt });
};

// 語言鈕：把每個段落排成一疊（高度輪流給高、矮），捲到某段再按，看連結帶到哪一段
const SCREENS = { phone: [390, 844, 98], tablet: [768, 1024, 64], desktop: [1280, 720, 64], small: [667, 375, 98], zoom400: [320, 180, 98] };
const langSwitch = a => {
  const { win, doc } = a, link = a.$('a.lang'); if (!link) return null;
  const secs = a.$$('main section[id]'), out = {};
  for (const [name, [w, h, bar]] of Object.entries(SCREENS)) {
    win.innerWidth = w; win.innerHeight = h;
    const html = doc.documentElement, pad = parseFloat(win.getComputedStyle(html).scrollPaddingTop) || 0, stuck = a.css({ width: w, height: h }).get(a.$('.top'), 'position') === 'sticky';
    let y = 520; const at = {};
    secs.forEach((s, i) => { const from = y, tall = [900, 260, 640, 300][i % 4]; at[s.id] = from; y += tall; s.getBoundingClientRect = () => ({ top: from - win.scrollY, bottom: from + tall - win.scrollY }); });
    a.$('.top').getBoundingClientRect = () => stuck ? { top: 0, bottom: bar } : { top: -win.scrollY, bottom: bar - win.scrollY };
    const full = y + 400; // 最後一段下面還有上一個／下一個專案與頁尾，加起來約 400px
    Object.defineProperty(html, 'scrollHeight', { value: full, configurable: true });
    const to = px => { win.scrollY = Math.max(0, Math.min(px, full - h)); };
    const press = () => { link.click(); return link.getAttribute('href').split('#')[1] || ''; };
    const visit = id => { win.history.replaceState(null, '', '#' + id); to(at[id] - pad); };
    const r = { byHash: {} };
    win.history.replaceState(null, '', ''); to(0); r.top = press();
    for (const s of secs) { visit(s.id); r.byHash[s.id] = press(); }
    visit(secs[0].id); to(at[secs.at(-1).id] - pad); r.scrolled = press(); // 網址停在第一段，自己捲到最後一段
    visit(secs[1].id); to(at[secs[1].id] - h * .9); r.scrolledUp = press(); // 網址停在第二段，往上捲回第一段
    out[name] = r;
  }
  win.innerWidth = 390; win.innerHeight = 844; win.scrollY = 0;
  return { ids: secs.map(s => s.id), href: link.getAttribute('href').split('#')[0], label: link.getAttribute('aria-label'), screens: out };
};

// 燈箱：用鍵盤開、按住 Enter 不放、關掉後焦點回原圖而且不捲動；開著時背景拿不到焦點
const lightbox = async rel => {
  const a = open(rel), shots = a.$$('[data-zoom]'); if (!shots.length) { a.close(); return null; }
  const d = a.$('#lb'), r = { tag: d.localName, label: d.getAttribute('aria-label'), close: a.$('.lb-x').getAttribute('aria-label'), all: shots.length, opened: 0 };
  const isOpen = () => d.hasAttribute('open');
  for (const s of shots) { s.focus(); await a.enter(); if (isOpen() && a.$('img', d).getAttribute('src') === s.getAttribute('href') && a.$('img', d).alt === a.$('img', s).alt) r.opened++; await a.escape(); }
  const z = shots.at(-1); z.focus();
  r.hold = [];
  for (let i = 0; i < 5; i++) { await a.enter(i > 0); r.hold.push(isOpen()); }
  r.modal = a.doc._modal === d; z.focus(); r.focusInside = d.contains(a.doc.activeElement);
  r.release = []; a.$('.lb-x').focus();
  for (let i = 0; i < 5; i++) { await a.enter(i > 0); r.release.push(isOpen()); }
  r.back = a.doc.activeElement === z; r.preventScroll = a.doc._focusOpt.preventScroll === true;
  // 圖片載不到時只剩替代文字；關閉鈕底下可能是白底截圖
  for (const theme of ['dark', 'light']) {
    a.doc.documentElement.dataset.theme = theme; const c = a.css();
    r[theme] = { alt: contrast(toColor(c.get(a.$('img', d), 'color')), [6, 8, 12, 1]), x: overWhite(c, a.$('.lb-x')) };
  }
  r.errors = a.errors.map(String); a.close();
  return r;
};
const blend = (c, under) => [0, 1, 2].map(i => c[i] * c[3] + under * (1 - c[3])).concat(1);
const overWhite = (c, e) => contrast(toColor(c.get(e, 'color')), blend(toColor(c.get(e, 'background-color')), 255));

// 主題：按上一頁還原、別的分頁換了，都要跟上；網址列顏色要等於頁面底色
const theme = async rel => {
  const storage = new Map(), peers = [], a = open(rel, { storage, peers });
  const state = () => ({ theme: a.doc.documentElement.dataset.theme, name: a.$('#themeToggle').getAttribute('aria-label'), same: a.$$('meta[name="theme-color"]').every(m => m.getAttribute('content') === a.css().get(a.doc.documentElement, '--bg')) });
  const r = { before: state() };
  a.$('#themeToggle').click(); r.click = { ...state(), saved: storage.get('theme') };
  storage.set('theme', 'dark'); a.win.dispatchEvent(Object.assign(new a.win.Event('pageshow'), { persisted: true })); r.back = state();
  const b = open(rel, { storage, peers }); b.$('#themeToggle').click(); await a.settle(); r.otherTab = state();
  a.close(); b.close();
  return r;
};

const out = {};
for (const rel of PAGES) {
  const a = open(rel), r = {}, bar = a.$('.top');
  r.main = a.$$('main').map(m => [m.id, m.getAttribute('tabindex')]);
  r.csp = a.$('meta[http-equiv="Content-Security-Policy"]')?.getAttribute('content') || '';
  r.lang = langSwitch(a);
  r.contrast = {}; r.bar = {};
  for (const t of ['dark', 'light']) {
    a.doc.documentElement.dataset.theme = t;
    const c = a.css({ width: 1280, height: 720 }); r.contrast[t] = c.lowContrast(a.doc.body);
    // 頂部列是半透明的：底下捲過全黑、全白的截圖時字都要看得清楚
    for (const under of [0, 255]) { const bg = blend(toColor(c.get(bar, 'background-color')), under); r.bar[t + under] = Math.min(...a.$$('.top a,.top button').map(e => { const own = toColor(c.get(e, 'background-color') || 'none'); return contrast(toColor(c.get(e, 'color')), own ? own : bg); })); }
  }
  a.doc.documentElement.dataset.theme = 'dark';
  const p = a.css({ type: 'print', width: 1280, height: 720 });
  r.print = { ...p.lowContrast(a.doc.body), bg: p.get(a.doc.body, 'background-color'), floating: a.$$('body *').filter(e => /fixed|sticky/.test(p.get(e, 'position') || '') && p.shown(e)).map(e => e.localName + '.' + e.className) };
  const position = (width, height) => a.css({ width, height }).get(bar, 'position');
  r.barAt = { phone: position(390, 844), desktop: position(1280, 720), zoom400: position(320, 180), landscapePhone: position(667, 375), wideLandscape: position(844, 390) };
  const touch = a.css({ pointer: 'coarse' }), size = (e, k) => parseFloat(touch.get(e, k)) || 0;
  r.touch = a.$$('.top a,.top button').map(e => [a.label(e), Math.max(size(e, 'min-width'), size(e, 'width'), e.className === 'brand' ? 44 : 0), size(e, 'min-height')]);
  r.smallLinks = a.$$('.crumbs a,.dek a,.src a,.tag a,footer a').filter(e => touch.get(e, 'position') !== 'relative').map(e => a.label(e));
  r.noJsToggle = a.css({ scripting: 'none' }).shown(a.$('#themeToggle')); r.jsToggle = a.css().shown(a.$('#themeToggle'));
  // 焦點框畫在外面會被 overflow:hidden／auto 的外框切掉：列出這種元素，測試會確認它們的焦點框往內縮
  const c = a.css({ width: 390, height: 844 });
  r.clipped = [...new Set(a.$$('a,button').filter(e => { for (let p = e.parentNode; p && p.nodeType === 1; p = p.parentNode) if (/hidden|auto|scroll/.test((c.get(p, 'overflow') || '') + (c.get(p, 'overflow-x') || ''))) return !e.closest('.sr-only'); return false; }).map(e => '.' + e.parentNode.className.split(' ')[0] + ' .' + e.className.split(' ')[0]))];
  r.errors = a.errors.map(String); a.close();
  r.theme = await theme(rel); r.lightbox = await lightbox(rel);
  out[rel] = r;
}
console.log(JSON.stringify(out));
