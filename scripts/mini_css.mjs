// 配合 mini_dom.mjs 的迷你 CSS：把頁面的 <style> 與本機樣式檔套到迷你 DOM 上，算出某個元素最後的字色、底色、透明度、定位與顯示與否。
// 只支援 gta6/index.html 與主站 style.css 用到的寫法（var()、color-mix(in srgb…)、@media 的寬高／配色／列印）；不算版面，漸層底不判斷。零依賴。
import fs from 'node:fs';
import path from 'node:path';
import { compile } from './mini_dom.mjs';

const INHERIT = new Set(['color', 'font-size', 'font-weight', 'visibility']);
const splitTop = (s, sep = ',') => { const out = []; let d = 0, cur = ''; for (const c of s) { if (c === '(') d++; if (c === ')') d--; if (c === sep && !d) { out.push(cur); cur = ''; } else cur += c; } return [...out, cur].map(x => x.trim()).filter(Boolean); };

function parse(css) {
  const rules = []; let order = 0;
  const walk = (src, medias) => {
    for (let i = 0; i < src.length;) {
      const open = src.indexOf('{', i); if (open < 0) break;
      const head = src.slice(i, open).trim(); let depth = 1, j = open + 1;
      for (; depth; j++) { if (src[j] === '{') depth++; else if (src[j] === '}') depth--; }
      const body = src.slice(open + 1, j - 1); i = j;
      if (head.startsWith('@media')) walk(body, [...medias, head.slice(6).trim()]);
      else if (!head.startsWith('@')) {
        const decls = splitTop(body, ';').map(d => { const at = d.indexOf(':'); return [d.slice(0, at).trim(), d.slice(at + 1).replace(/!important\s*$/, '').trim(), /!important\s*$/.test(d)]; });
        for (const sel of splitTop(head)) {
          if (/::|:(hover|active|focus|before|after)|\+/.test(sel)) continue; // 滑過、按下、偽元素與相鄰選擇器不看
          const bare = sel.replace(/:not\(([^)]*)\)/g, ' $1');
          const spec = (bare.match(/#[\w-]+/g) || []).length * 10000 + (bare.match(/\.[^\s.#:[>+~]+|\[[^\]]*\]|:(root|first-child|last-child|disabled|checked)/g) || []).length * 100 + (bare.match(/(^|[\s>+~])[a-z][\w-]*/g) || []).length;
          rules.push({ test: compile(sel), key: (sel.match(/(?:^|[\s>+~])([^\s>+~]+)$/) || [])[1].match(/\.([^.#:[\]]+)/)?.[1] || null, spec, order: order++, decls, medias });
        }
      }
    }
  };
  walk(css.replace(/\/\*[\s\S]*?\*\//g, ''), []);
  return rules;
}
const mediaOk = (q, env) => splitTop(q).some(one => one.split(/\band\b/).every(part => {
  const p = part.trim().replace(/^\(|\)$/g, '').trim();
  if (p === 'print' || p === 'screen') return env.type === p;
  const [k, v] = p.split(':').map(x => x.trim());
  if (k === 'max-width') return env.width <= parseFloat(v); if (k === 'min-width') return env.width >= parseFloat(v);
  if (k === 'max-height') return env.height <= parseFloat(v); if (k === 'min-height') return env.height >= parseFloat(v);
  return env[k] === v;
}));

const NAMED = { white: [255, 255, 255, 1], black: [0, 0, 0, 1], transparent: [0, 0, 0, 0] };
export function toColor(s) {
  s = s.trim();
  if (NAMED[s]) return NAMED[s];
  if (s[0] === '#') { const h = s.length < 6 ? [...s.slice(1)].map(c => c + c).join('') : s.slice(1); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)).concat(h.length > 6 ? parseInt(h.slice(6, 8), 16) / 255 : 1); }
  const fn = s.match(/^([\w-]+)\((.*)\)$/s); if (!fn) return null;
  if (fn[1] === 'rgb' || fn[1] === 'rgba') { const n = fn[2].split(/[\s,/]+/).filter(Boolean).map(parseFloat); return [n[0], n[1], n[2], n[3] ?? 1]; }
  if (fn[1] === 'color-mix') { // 預乘透明度後再混，和瀏覽器一樣
    const [, a, b] = splitTop(fn[2]).map(x => { const p = x.match(/\s([\d.]+)%$/); return { c: toColor(p ? x.slice(0, p.index) : x), p: p ? +p[1] / 100 : null }; });
    if (!a.c || !b.c) return null;
    const pa = a.p ?? (b.p === null ? .5 : 1 - b.p), pb = b.p ?? 1 - pa, al = a.c[3] * pa + b.c[3] * pb;
    return al ? [0, 1, 2].map(i => (a.c[i] * a.c[3] * pa + b.c[i] * b.c[3] * pb) / al).concat(al) : [0, 0, 0, 0];
  }
  return null;
}
const over = (top, under) => [0, 1, 2].map(i => top[i] * top[3] + under[i] * (1 - top[3])).concat(1);
const lum = c => { const [r, g, b] = c.map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
export const contrast = (a, b) => { const [x, y] = [lum(a), lum(b)]; return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };

const parsed = new Map();
export function styler(file, app, env) {
  env = { type: 'screen', width: 390, height: 844, 'prefers-color-scheme': 'dark', 'prefers-reduced-motion': 'reduce', ...env };
  if (!parsed.has(file)) {
    const html = fs.readFileSync(file, 'utf8');
    const sheets = [...html.matchAll(/<link rel="stylesheet" href="(?!https?:)([^"]+)"/g)].map(m => fs.readFileSync(path.join(path.dirname(file), m[1]), 'utf8')); // 只有根目錄的 404.html 用 / 開頭，剛好也對得到
    parsed.set(file, parse([...sheets, ...[...html.matchAll(/<style>([\s\S]*?)<\/style>/g)].map(m => m[1])].join('\n')));
  }
  const rules = parsed.get(file).filter(r => r.medias.every(m => mediaOk(m, env)));
  const byClass = new Map(); rules.forEach(r => { if (!byClass.has(r.key)) byClass.set(r.key, []); byClass.get(r.key).push(r); });
  const memo = new Map();
  const cascade = el => {
    if (memo.has(el)) return memo.get(el);
    const got = {}, put = (k, v, imp, spec, order) => { const o = got[k]; if (!o || (imp && !o.imp) || (imp === o.imp && (spec > o.spec || (spec === o.spec && order >= o.order)))) got[k] = { v, imp, spec, order }; };
    const cls = (el.getAttribute('class') || '').split(/\s+/).filter(Boolean);
    for (const k of [null, ...cls]) for (const r of byClass.get(k) || []) if (r.test(el)) for (const [p, v, imp] of r.decls) put(p === 'background' ? 'background-color' : p, v, imp, r.spec, r.order);
    const inline = [...splitTop(el.getAttribute('style') || '', ';').map(d => [d.slice(0, d.indexOf(':')).trim(), d.slice(d.indexOf(':') + 1).trim()]), ...Object.entries(el.style).map(([k, v]) => [k.startsWith('--') ? k : k.replace(/[A-Z]/g, c => '-' + c.toLowerCase()), v])];
    for (const [p, v] of inline) if (v) put(p === 'background' ? 'background-color' : p, String(v), false, 1e9, 0);
    if (el.hasAttribute('hidden')) put('display', 'none', false, 0, -1);
    memo.set(el, got);
    return got;
  };
  const remember = fn => { const seen = new Map(); return (el, k) => { if (!seen.has(el)) seen.set(el, new Map()); const m = seen.get(el); if (!m.has(k)) m.set(k, fn(el, k)); return m.get(k); }; };
  const custom = remember((el, name) => { const g = cascade(el)[name]; return g ? sub(el, g.v) : el.parentNode?.nodeType === 1 ? custom(el.parentNode, name) : null; });
  const sub = (el, v) => { for (let i = 0; i < 20 && v.includes('var('); i++) v = v.replace(/var\((--[\w-]+)(?:,([^()]*))?\)/, (_, n, d) => custom(el, n) ?? d ?? 'unset'); return v; };
  const get = remember((el, prop) => {
    const g = cascade(el)[prop], up = el.parentNode?.nodeType === 1 ? el.parentNode : null;
    if (g && g.v !== 'inherit') { const v = sub(el, g.v); return prop === 'color' && /currentcolor/i.test(v) ? up && get(up, 'color') : v; }
    return up && (g || INHERIT.has(prop)) ? get(up, prop) : null;
  });
  const px = el => { const v = (cascade(el)['font-size'] || {}).v, up = el.parentNode?.nodeType === 1 ? el.parentNode : null; if (!v) return up ? px(up) : 16;
    const s = sub(el, v), n = parseFloat(s.replace(/^calc\(/, '')); return /rem/.test(s) ? n * 16 : /em/.test(s) ? n * (up ? px(up) : 16) : /%/.test(s) ? n / 100 * (up ? px(up) : 16) : n; };
  const shown = el => { for (let e = el; e && e.nodeType === 1; e = e.parentNode) { if (get(e, 'display') === 'none') return false; if (e.parentNode?.localName === 'details' && !e.parentNode.hasAttribute('open') && e.localName !== 'summary') return false; } return get(el, 'visibility') !== 'hidden'; };
  const stops = v => { const g = v && v.match(/^linear-gradient\((.*)\)$/s); return g ? splitTop(g[1]).map(x => toColor(x.replace(/\s+[\d.]+%$/, ''))).filter(Boolean) : null; };
  // 可能的底色：一層層疊上去。遇到漸層就回 null（和 interaction_probe.mjs 的量法一致），除非它符合 tint：那種淡色漸層卡片把每個色標都當底色量一次
  const backdrop = (el, tint) => {
    const layers = []; let opacity = 1;
    for (let e = el; e && e.nodeType === 1; e = e.parentNode) {
      const o = get(e, 'opacity'); if (o) opacity *= +o;
      const all = (get(e, 'background-image') || '') + (get(e, 'background-color') || '');
      if (/gradient|url\(/.test(all)) { const c = tint && e.matches(tint) && stops(all); if (!c) return null; layers.unshift(c); continue; }
      const c = all && toColor(all.split(/\s+(?![^(]*\))/)[0]); if (c) layers.unshift([c]);
    }
    return { bgs: layers.reduce((unders, tops) => unders.flatMap(u => tops.map(t => over(t, u))), [[255, 255, 255, 1]]), opacity };
  };
  // 看得見的文字對比不夠的：{ 標籤.class: [最低對比, 例字] }
  const lowContrast = (root, tint) => {
    const low = {}; let measured = 0;
    for (const e of root.querySelectorAll('*')) {
      if (!e.childNodes.some(x => x.nodeType === 3 && x.data.trim()) || /^(script|style|noscript|title)$/.test(e.localName) || !shown(e) || e.closest('.sd') || e.disabled) continue;
      const clip = get(e, 'background-clip') === 'text' && stops(get(e, 'background-color')); // 漸層字：每個色標都當字色量
      const back = backdrop(clip ? e.parentNode : e, tint), colors = clip || [toColor(get(e, 'color') || '#000')]; if (!back || !colors[0]) continue;
      measured++;
      const size = px(e), key = e.localName + '.' + e.className;
      const ratio = Math.min(...back.bgs.flatMap(bg => colors.map(c => contrast(over([...c.slice(0, 3), c[3] * back.opacity], bg), bg))));
      if (ratio < (size >= 24 || (size >= 18.66 && +(get(e, 'font-weight') || 400) >= 700) ? 3 : 4.5) - 1e-9 && !(low[key]?.[0] <= ratio)) low[key] = [+ratio.toFixed(2), e.textContent.trim().slice(0, 16)];
    }
    return { measured, low };
  };
  return { get, shown, backdrop, lowContrast, px, rules: rules.length };
}
