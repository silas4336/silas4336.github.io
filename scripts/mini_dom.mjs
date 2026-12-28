// 沒有瀏覽器時用的迷你 DOM：只做 gta6/index.html 與主站 site.js 用得到的部分（節點、選擇器、事件、焦點、localStorage、hash 路由、原生 dialog）。
// 不算版面、不套 CSS；要看畫面、對比與列印還是得用 cdp.mjs 開真的瀏覽器。零依賴。
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';

const VOID = new Set(['img', 'input', 'br', 'hr', 'meta', 'link']);
const kebab = k => k.replace(/[A-Z]/g, c => '-' + c.toLowerCase());

/* ───── 選擇器：標籤、#id、.class、[屬性]、[屬性=值]、[屬性^=值]、:not()、空白與 > ───── */
const TOKEN = /([a-zA-Z][\w-]*|\*)|#((?:\\.|[\w-])+)|\.((?:\\.|[\w-]|[^\x00-\x7f])+)|\[([\w-]+)(?:([\^*$]?=)(?:"((?:\\.|[^"\\])*)"|'([^']*)'|([^\]]*)))?\]|:not\(([^)]*)\)|:(first-child|last-child|disabled|checked|root)/y;
const unesc = s => s.replace(/\\(.)/g, '$1');
function compileOne(src) {
  const tests = [];
  for (let at = 0; at < src.length;) {
    TOKEN.lastIndex = at;
    const m = TOKEN.exec(src);
    if (!m) throw new Error(`迷你 DOM 不認得選擇器：${src.slice(at)}（${src}）`);
    at += m[0].length;
    const [, tag, id, cls, attr, op, q1, q2, q3, not, pseudo] = m;
    if (tag) { if (tag !== '*') tests.push(e => e.localName === tag.toLowerCase()); }
    else if (id) { const want = unesc(id); tests.push(e => e.id === want); }
    else if (cls) { const want = ` ${unesc(cls)} `; tests.push(e => e._attrs.has('class') && ` ${e._attrs.get('class')} `.includes(want)); }
    else if (attr) {
      const want = unesc(q1 ?? q2 ?? q3 ?? '');
      tests.push(e => { const v = e.getAttribute(attr); return v !== null && (!op || (op === '=' ? v === want : op === '^=' ? v.startsWith(want) : op === '$=' ? v.endsWith(want) : v.includes(want))); });
    } else if (not !== undefined) { const inner = compile(not); tests.push(e => !inner(e)); }
    else tests.push({ 'first-child': e => e.parentNode?.children[0] === e, 'last-child': e => e.parentNode?.children.at(-1) === e, disabled: e => e.disabled, checked: e => e.checked, root: e => e.localName === 'html' }[pseudo]);
  }
  return e => tests.every(t => t(e));
}
const cache = new Map();
export function compile(sel) {
  if (cache.has(sel)) return cache.get(sel);
  const alts = sel.split(/,(?![^[(]*[\])])/).map(part => {
    const steps = part.trim().replace(/\s*>\s*/g, ' > ').split(/\s+(?![^[]*\])/);
    const chain = []; let direct = false;
    for (const s of steps) { if (s === '>') { direct = true; continue; } chain.push({ test: compileOne(s), direct }); direct = false; }
    const match = (e, i) => {
      if (!chain[i].test(e)) return false;
      if (!i) return true;
      for (let p = e.parentNode; p && p.nodeType === 1; p = p.parentNode) { if (match(p, i - 1)) return true; if (chain[i].direct) return false; }
      return false;
    };
    return e => match(e, chain.length - 1);
  });
  const fn = e => alts.some(a => a(e));
  cache.set(sel, fn);
  return fn;
}

/* ───── 節點 ───── */
class Target {
  constructor() { this._on = {}; }
  addEventListener(type, fn, opt) { (this._on[type] ||= []).push({ fn, once: !!(opt && opt.once) }); }
  removeEventListener(type, fn) { this._on[type] = (this._on[type] || []).filter(x => x.fn !== fn); }
  _fire(ev) {
    ev.currentTarget = this;
    for (const x of [...(this._on[ev.type] || [])]) {
      if (x.once) this.removeEventListener(ev.type, x.fn);
      x.fn.call(this, ev);
      if (ev._now) return;
    }
    const inline = this['on' + ev.type];
    if (typeof inline === 'function') inline.call(this, ev);
  }
  dispatchEvent(ev) {
    ev.target = this;
    const route = [this];
    if (ev.bubbles) { for (let p = this.parentNode; p; p = p.parentNode) route.push(p); if (route.at(-1).nodeType === 9) route.push(route.at(-1).defaultView); }
    for (const t of route) { if (t) t._fire(ev); if (ev._stop) break; }
    return !ev.defaultPrevented;
  }
}
class Ev {
  constructor(type, init = {}) { Object.assign(this, { bubbles: false, key: '', repeat: false, metaKey: false, ctrlKey: false, altKey: false }, init); this.type = type; this.defaultPrevented = false; }
  preventDefault() { this.defaultPrevented = true; }
  stopPropagation() { this._stop = true; }
  stopImmediatePropagation() { this._stop = this._now = true; }
}
class Node extends Target {
  constructor(doc) { super(); this.ownerDocument = doc; this.parentNode = null; this.childNodes = []; }
  get children() { return this.childNodes.filter(c => c.nodeType === 1); }
  get parentElement() { return this.parentNode && this.parentNode.nodeType === 1 ? this.parentNode : null; }
  get firstChild() { return this.childNodes[0] || null; }
  get lastChild() { return this.childNodes.at(-1) || null; }
  get firstElementChild() { return this.children[0] || null; }
  get nextElementSibling() { const s = this.parentNode ? this.parentNode.children : []; return s[s.indexOf(this) + 1] || null; }
  get previousElementSibling() { const s = this.parentNode ? this.parentNode.children : []; return s[s.indexOf(this) - 1] || null; }
  get isConnected() { let n = this; while (n.parentNode) n = n.parentNode; return n.nodeType === 9; }
  contains(n) { for (; n; n = n.parentNode) if (n === this) return true; return false; }
  _put(list, at) {
    const doc = this.ownerDocument || this;
    for (let n of list) {
      if (n == null || !n.nodeType) n = doc.createTextNode(String(n));
      for (const c of n.nodeType === 11 ? [...n.childNodes] : [n]) {
        if (c.parentNode) c.remove();
        c.parentNode = this;
        if (at === undefined) this.childNodes.push(c); else this.childNodes.splice(at++, 0, c);
        if (c.localName === 'script' && this.isConnected) doc.defaultView._loadScript(c);
      }
    }
  }
  append(...list) { this._put(list); }
  appendChild(n) { this._put([n]); return n; }
  prepend(...list) { this._put(list, 0); }
  insertBefore(n, ref) { if (n.parentNode) n.remove(); this._put([n], ref ? this.childNodes.indexOf(ref) : undefined); return n; }
  after(...list) { this.parentNode._put(list, this.parentNode.childNodes.indexOf(this) + 1); }
  before(...list) { this.parentNode._put(list, this.parentNode.childNodes.indexOf(this)); }
  remove() { if (this.parentNode) { this.parentNode.childNodes.splice(this.parentNode.childNodes.indexOf(this), 1); this.parentNode = null; } }
  replaceWith(...list) { const p = this.parentNode, i = p.childNodes.indexOf(this); this.remove(); p._put(list, i); }
  replaceChildren(...list) { for (const c of [...this.childNodes]) c.remove(); this._put(list); }
  *_walk() { for (const c of this.childNodes) if (c.nodeType === 1) { yield c; yield* c._walk(); } }
  querySelectorAll(sel) { const t = compile(sel); return [...this._walk()].filter(t); }
  querySelector(sel) { const t = compile(sel); for (const e of this._walk()) if (t(e)) return e; return null; }
  get textContent() { return this.childNodes.map(c => c.nodeType === 3 ? c.data : c.textContent).join(''); }
  set textContent(v) { this.replaceChildren(...(v === '' || v == null ? [] : [String(v)])); }
}
class Text extends Node { constructor(doc, data) { super(doc); this.nodeType = 3; this.data = data; } get textContent() { return this.data; } set textContent(v) { this.data = String(v); } }
class Style { setProperty(k, v) { this[k] = v; } removeProperty(k) { delete this[k]; } getPropertyValue(k) { return this[k] || ''; } }
const REFLECT = ['id', 'content', 'type', 'href', 'src', 'alt', 'title', 'loading', 'decoding', 'referrerPolicy', 'placeholder', 'rel', 'target'];
const FLAGS = ['hidden', 'disabled', 'open', 'inert'];
class El extends Node {
  constructor(doc, tag) {
    super(doc); this.nodeType = 1; this.localName = tag; this.tagName = this.nodeName = tag.toUpperCase(); this._attrs = new Map(); this.style = new Style(); this.scrollTop = 0;
    const el = this, names = () => (this.getAttribute('class') || '').split(/\s+/).filter(Boolean), put = a => this.setAttribute('class', a.join(' '));
    this.classList = {
      contains: c => names().includes(c), add: (...c) => put([...new Set([...names(), ...c])]), remove: (...c) => put(names().filter(x => !c.includes(x))),
      toggle: (c, on = !names().includes(c)) => { put(on ? [...new Set([...names(), c])] : names().filter(x => x !== c)); return on; }, get 0() { return names()[0]; }, get length() { return names().length; },
    };
    this.dataset = new Proxy({}, {
      get: (_, k) => typeof k === 'string' ? el.getAttribute('data-' + kebab(k)) ?? undefined : undefined, set: (_, k, v) => { el.setAttribute('data-' + kebab(k), v); return true; },
      has: (_, k) => el.hasAttribute('data-' + kebab(k)), deleteProperty: (_, k) => { el.removeAttribute('data-' + kebab(k)); return true; },
    });
  }
  getAttribute(k) { return this._attrs.has(k) ? this._attrs.get(k) : null; }
  setAttribute(k, v) { const had = this._attrs.has(k); this._attrs.set(k, String(v)); if (k === 'open' && !had && this.localName === 'details') this._toggled(); }
  removeAttribute(k) { const had = this._attrs.delete(k); if (k === 'open' && had && this.localName === 'details') this._toggled(); }
  _toggled() { setTimeout(() => this.dispatchEvent(new Ev('toggle')), 0); }
  hasAttribute(k) { return this._attrs.has(k); }
  toggleAttribute(k, on = !this.hasAttribute(k)) { if (on) this.setAttribute(k, ''); else this.removeAttribute(k); return on; }
  get className() { return this.getAttribute('class') || ''; }
  set className(v) { this.setAttribute('class', v); }
  get innerHTML() { return this._html || ''; }
  set innerHTML(v) { this.replaceChildren(); this._html = v; } // 頁面只拿它放內建的 SVG 圖示
  get value() { return this._value ?? this.getAttribute('value') ?? (this.localName === 'textarea' ? this.textContent : ''); }
  set value(v) { this._value = String(v); }
  get checked() { return this._checked ?? this.hasAttribute('checked'); }
  set checked(v) { this._checked = !!v; }
  get tabIndex() { return this.hasAttribute('tabindex') ? +this.getAttribute('tabindex') : /^(a|button|input|textarea|select|summary)$/.test(this.localName) ? 0 : -1; }
  set tabIndex(v) { this.setAttribute('tabindex', v); }
  get maxLength() { return this.hasAttribute('maxlength') ? +this.getAttribute('maxlength') : -1; }
  get offsetWidth() { return 0; } get offsetHeight() { return 0; } get offsetTop() { return 0; } get clientHeight() { return 0; } get scrollHeight() { return 0; } get scrollWidth() { return 0; } get clientWidth() { return 0; }
  getBoundingClientRect() { return { top: 0, bottom: 0, left: 0, right: 0, width: 0, height: 0 }; }
  scrollIntoView(o) { this.ownerDocument.defaultView._log.push(['scrollIntoView', this.className, o && o.behavior]); }
  animate() { return { finished: Promise.resolve(), cancel() {} }; }
  matches(sel) { return compile(sel)(this); }
  closest(sel) { const t = compile(sel); for (let e = this; e && e.nodeType === 1; e = e.parentNode) if (t(e)) return e; return null; }
  get _focusable() { // 停用、藏起來、inert 或已經離開頁面的元素拿不到焦點
    if (!this.isConnected || this.disabled || this.tabIndex < -1 || (this.tabIndex < 0 && !this.hasAttribute('tabindex'))) return false;
    if (this.localName === 'a' && !this.hasAttribute('href') && !this.hasAttribute('tabindex')) return false;
    const modal = this.ownerDocument._modal;
    return !this.closest('[inert],[hidden]') && (!modal || modal.contains(this));
  }
  focus(opt) { if (!this._focusable) return; this.ownerDocument._active = this; this.ownerDocument._focusOpt = opt || {}; }
  blur() { if (this.ownerDocument._active === this) this.ownerDocument._active = null; }
  // 原生 <dialog>：開啟時焦點進去、背景拿不到焦點；close 事件和瀏覽器一樣晚一拍才發
  showModal() { const doc = this.ownerDocument; this.setAttribute('open', ''); this._from = doc.activeElement; doc._modal = this; (this.querySelectorAll('button,a,input').find(e => e._focusable) || this).focus(); }
  close() { const doc = this.ownerDocument; if (!this.hasAttribute('open')) return; this.removeAttribute('open'); if (doc._modal === this) doc._modal = null; if (this._from) this._from.focus({ preventScroll: true }); doc.defaultView.setTimeout(() => this.dispatchEvent(new Ev('close')), 0); }
  click() {
    if (this.disabled) return;
    if (this.localName === 'input' && this.type === 'checkbox') { this.checked = !this.checked; this.dispatchEvent(new Ev('click', { bubbles: true })); this.dispatchEvent(new Ev('input', { bubbles: true })); this.dispatchEvent(new Ev('change', { bubbles: true })); return; }
    if (!this.dispatchEvent(new Ev('click', { bubbles: true }))) return;
    const sum = this.closest('summary'); if (sum && sum.parentNode?.localName === 'details' && !this.closest('button,a')) sum.parentNode.toggleAttribute('open');
    const form = this.localName === 'button' && this.closest('form'); if (form && form.getAttribute('method') === 'dialog') this.closest('dialog').close();
    const a = this.closest('a'); if (a && (a.getAttribute('href') || '').startsWith('#')) this.ownerDocument.defaultView.location.hash = a.getAttribute('href');
  }
}
for (const k of REFLECT) Object.defineProperty(El.prototype, k, { get() { return this.getAttribute(k.toLowerCase()) || ''; }, set(v) { this.setAttribute(k.toLowerCase(), v); if (k === 'src' && this.localName === 'img') this.ownerDocument.defaultView._imgs.push(this); } });
for (const k of FLAGS) Object.defineProperty(El.prototype, k, { get() { return this.hasAttribute(k); }, set(v) { this.toggleAttribute(k, !!v); } });

/* 只給自己 repo 的頁面骨架用的簡單 HTML 解析（script 與 style 內容略過） */
function parseInto(root, html) {
  const doc = root.ownerDocument || root, stack = [root];
  for (const m of html.matchAll(/<!--[\s\S]*?-->|<(script|style|noscript)\b[^>]*>[\s\S]*?<\/\1>|<\/([a-zA-Z][\w-]*)\s*>|<([a-zA-Z][\w-]*)((?:\s+[^\s=>]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+))?)*)\s*\/?>|([^<]+)/g)) {
    const [, skip, end, tag, attrs, text] = m;
    if (skip) continue;
    if (end) { while (stack.length > 1 && stack.pop().localName !== end.toLowerCase()); continue; }
    if (tag) {
      const el = doc.createElement(tag);
      for (const [, k, a, b, c] of attrs.matchAll(/([^\s=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g)) el.setAttribute(k, a ?? b ?? c ?? '');
      stack.at(-1).append(el);
      if (!VOID.has(el.localName)) stack.push(el);
    } else if (text && text.trim()) stack.at(-1).append(text);
  }
}

/* 開一頁。storage 傳同一個 Map 就等於兩個分頁共用儲存；setup(app) 在頁面的程式跑之前執行；broken 裡的檔名會載入失敗；media 是系統設定 */
export function openApp(file, { storage = new Map(), hash = '', broken = new Set(), media = { 'prefers-reduced-motion': 'reduce' }, online = true, peers = [], setup = () => {} } = {}) {
  const dir = path.dirname(file), html = fs.readFileSync(file, 'utf8');
  const win = new Target(), doc = new Node(null);
  Object.assign(doc, { nodeType: 9, ownerDocument: null, defaultView: win, _active: null, hidden: false, title: '', visibilityState: 'visible' });
  doc.createElement = t => new El(doc, t.toLowerCase()); doc.createElementNS = (_, t) => new El(doc, t); doc.createTextNode = t => new Text(doc, t);
  doc.createDocumentFragment = () => Object.assign(new Node(doc), { nodeType: 11 });
  doc.getElementById = id => { for (const e of doc._walk()) if (e.id === id) return e; return null; };
  doc.documentElement = doc.createElement('html'); doc.append(doc.documentElement);
  doc.head = doc.createElement('head'); doc.body = doc.createElement('body'); doc.documentElement.append(doc.head, doc.body);
  Object.defineProperty(doc, 'activeElement', { get: () => { const a = doc._active; return a && a._focusable ? a : doc.body; } });
  parseInto(doc.head, html.match(/<head[^>]*>([\s\S]*?)<\/head>/)[1]);
  parseInto(doc.body, html.match(/<body[^>]*>([\s\S]*)<\/body>/)[1]);

  const errors = [], timers = new Set(), ctx = vm.createContext(win);
  const guard = fn => (...a) => { try { return fn(...a); } catch (e) { errors.push(e); } };
  const run = (src, name) => vm.runInContext(src, ctx, { filename: name });
  const later = (fn, ms = 0) => { const t = setTimeout(() => { timers.delete(t); guard(fn)(); }, ms); timers.add(t); return t; };
  const loc = { protocol: 'http:', origin: 'http://127.0.0.1', pathname: '/gta6/', search: '', _h: hash, reload() { win._log.push(['reload']); } };
  const setHash = h => { h = h && !h.startsWith('#') ? '#' + h : h; if (h === '#') h = ''; if (h === loc._h) return false; loc._h = h; return true; };
  const goneTo = () => later(() => win.dispatchEvent(new Ev('hashchange')));
  const past = [];
  Object.defineProperty(loc, 'hash', { get: () => loc._h, set: h => { const was = loc._h; if (setHash(h)) { past.push(was); goneTo(); } } });
  Object.defineProperty(loc, 'href', { get: () => loc.origin + loc.pathname + loc._h });
  const LIMIT = { full: false };
  for (const k of ['addEventListener', 'removeEventListener', 'dispatchEvent']) win[k] = Target.prototype[k].bind(win); // 頁面直接寫 addEventListener(…)，沒有 this
  Object.assign(win, {
    window: win, self: win, document: doc, location: loc, console, _log: [], _imgs: [], innerWidth: 390, innerHeight: 844, scrollY: 0, scrollX: 0,
    localStorage: {
      getItem: k => storage.has(k) ? storage.get(k) : null, removeItem: k => { storage.delete(k); }, clear: () => storage.clear(),
      setItem: (k, v) => { if (LIMIT.full) throw new Error('QuotaExceededError'); const old = storage.get(k); storage.set(k, String(v)); if (old !== String(v)) peers.forEach(p => p.win !== win && setTimeout(() => p.win.dispatchEvent(new Ev('storage', { key: k })), 0)); },
    },
    history: { scrollRestoration: 'auto', replaceState: (_, __, h) => { setHash(h); }, pushState: (_, __, h) => { past.push(loc._h); setHash(h); }, back: () => { if (past.length) { loc._h = past.pop(); goneTo(); } } },
    navigator: { onLine: online, userAgent: 'mini-dom', clipboard: { writeText: async t => { win._clip = t; } } },
    matchMedia: q => ({ matches: Object.entries(media).some(([k, v]) => q.includes(`(${k}: ${v})`)), addEventListener() {}, removeEventListener() {} }),
    setTimeout: later, clearTimeout: t => { timers.delete(t); clearTimeout(t); },
    setInterval: (fn, ms) => { const t = setInterval(guard(fn), ms); timers.add(t); return t; }, clearInterval: t => { timers.delete(t); clearInterval(t); },
    requestAnimationFrame: fn => later(() => fn(Date.now())), cancelAnimationFrame: t => clearTimeout(t), queueMicrotask, getComputedStyle: e => ({ getPropertyValue: k => e.style.getPropertyValue(k) }),
    scrollTo: (a, b) => { const y = typeof a === 'object' ? a.top : b; win.scrollY = Math.min(y || 0, doc.body.textContent.length); // 頁高大約跟字數成正比：內容還沒畫出來時捲不下去
      win._log.push(['scrollTo', win.scrollY, typeof a === 'object' ? a.behavior : undefined]); },
    Event: Ev, KeyboardEvent: Ev, CustomEvent: Ev, CSS: { escape: s => String(s).replace(/[^\w\u0080-\uffff-]/g, c => '\\' + c) }, URL, URLSearchParams, TextEncoder, TextDecoder, atob, btoa, performance,
    caches: { open: async () => ({ keys: async () => [], match: async () => undefined }), delete: async () => true }, confirm: () => true, prompt: () => null, alert() {}, fetch: async () => { throw new TypeError('離線'); },
    _loadScript: s => { const name = s.getAttribute('src'); later(() => { if (broken.has(name)) return s.dispatchEvent(new Ev('error')); run(fs.readFileSync(path.join(dir, name), 'utf8'), name); s.dispatchEvent(new Ev('load')); }); },
  });
  win.Image = function () { return doc.createElement('img'); };
  const app = {
    win, doc, storage, errors, broken, limit: LIMIT,
    get view() { return doc.getElementById('view'); },
    $: (s, r = doc) => r.querySelector(s), $$: (s, r = doc) => r.querySelectorAll(s),
    async settle(ms = 0) { for (let i = 0; i < 4; i++) await new Promise(r => setTimeout(r, ms)); },
    async go(h) { if (loc._h === h) win.dispatchEvent(new Ev('hashchange')); else loc.hash = h; await app.settle(); },
    async type(el, text) { el.focus(); el.value = el.maxLength >= 0 ? text.slice(0, el.maxLength) : text; el.dispatchEvent(new Ev('input', { bubbles: true })); await app.settle(45); },
    key(el, k, init = {}) { return el.dispatchEvent(new Ev('keydown', { bubbles: true, key: k, ...init })); },
    // 真的按一下 Enter：沒被擋下來就等於點擊目前的焦點；按住不放時後面幾下 repeat 為 true
    async enter(repeat = false) { const e = doc.activeElement; if (app.key(e, 'Enter', { repeat })) e.click(); await app.settle(); },
    async escape() { const d = doc._modal; if (d) d.close(); await app.settle(); },
    async press(el) { el.focus(); el.click(); await app.settle(); },
    byText: (t, sel = 'button,a', r = doc) => r.querySelectorAll(sel).find(e => e.textContent.trim() === t) || r.querySelectorAll(sel).find(e => e.textContent.includes(t)),
    label: e => e === doc.body ? 'body' : (e.getAttribute('aria-label') || e.textContent).trim(),
    toast: () => doc.querySelectorAll('.toast').map(t => t.textContent).join('｜'),
    close() { for (const t of timers) { clearTimeout(t); clearInterval(t); } timers.clear(); },
  };
  peers.push(app);
  setup(app);
  const scripts = [...html.matchAll(/<script(?:\s+src="([^"]+)")?(\s+defer)?>([\s\S]*?)<\/script>/g)];
  for (const [, src, , body] of [...scripts.filter(s => !s[2]), ...scripts.filter(s => s[2])]) run(src ? fs.readFileSync(path.join(dir, src), 'utf8') : body, src || path.basename(file));
  return app;
}
