// 比對兩份 gta6/index.html 畫出來的內容：node scripts/gta6_compare.mjs <舊的 index.html> <新的 index.html>
// 加上 --click：再把每一頁的按鈕在兩邊同步按一輪（長清單取樣），每按一下就比一次畫面與存下來的進度。
// 逐頁打開兩邊（防雷關閉與預設防雷各一次），列出「舊的有、新的沒有」的文字、按鈕、連結與欄位；都沒少就結束碼 0。零依賴、不用瀏覽器，見 mini_dom.mjs。
import fs from 'node:fs';
import path from 'node:path';
import { openApp } from './mini_dom.mjs';

const global = (file, name) => { const t = fs.readFileSync(file, 'utf8'); return JSON.parse(t.slice(t.indexOf('{', t.indexOf(name)), t.lastIndexOf('}') + 1)); };
export function allRoutes(index) {
  const dir = path.dirname(index), G = global(path.join(dir, 'data.js'), 'GUIDE'), C = global(path.join(dir, 'codex.js'), 'CODEX');
  const one = [1, 2, 3, 4, 5];
  return ['#/', '#/tools', '#/tools/clock', '#/tools/stats', '#/tools/radio', '#/tools/radio?q=Tom%20Petty', '#/gold-weapons', '#/special-vehicles', '#/outfits', '#/collect-hub', '#/updates', '#/endings', '#/secrets', '#/wiki', '#/wiki?t=codex',
    '#/eggs', '#/hud', '#/codes', '#/settings', '#/progress', '#/index', '#/notes', '#/codex', '#/more',
    ...['1010', 'flm', 'cards', 'sum'].map(t => '#/collect-hub?t=' + t), ...['chap', 'miss', 'trophy', 'chal', 'progress'].map(t => '#/checklists?t=' + t), ...['1', '2', '3', '4', '5', '0', 'all'].map(c => '#/checklists?ch=' + c),
    ...['1', '2', '3', '4', 'all'].map(c => '#/codes?ch=' + c), ...one.map(c => '#/book/' + c), ...one.map(c => '#/ch/' + c), ...G.notes.map(n => '#/n/' + encodeURIComponent(n.slug)), ...Object.keys(C.cards).map(s => '#/codex/' + encodeURIComponent(s)),
    ...['1010', '特盧菲瑟雷斯', '1200', '$1,200', '傑森', '紅鶴', 'In The End', '漏洞', '沼澤處決', '兩年後重逢'].map(q => '#/search?q=' + encodeURIComponent(q))];
}
// 一頁的內容：每段文字、每個按鈕／連結／欄位各一行。搜尋結果的摘要（.hit 裡的 p）會隨標亮的位置取不同段，不比
export function snapshot(root) {
  const out = [];
  const text = e => e.classList.contains('hit') ? e.children.filter(c => c.localName !== 'p').map(c => c.textContent).join('') : e.textContent.trim();
  for (const e of root.querySelectorAll('*')) {
    if (e.closest('.hit p')) continue;
    const own = e.childNodes.filter(c => c.nodeType === 3 && c.data.trim()).map(c => c.data.trim()).join('');
    if (e.localName === 'a') out.push(`連結 ${e.getAttribute('href')}｜${text(e)}`);
    else if (e.localName === 'button') out.push(`按鈕 ${e.textContent.trim()}`);
    else if (e.localName === 'input') out.push(`欄位 ${e.type}｜${e.getAttribute('placeholder') || ''}`);
    if (own) out.push(`文字 ${own}`);
  }
  return out;
}
export const missing = (was, now) => { const left = new Map(); now.forEach(x => left.set(x, (left.get(x) || 0) + 1)); return was.filter(x => { const n = left.get(x) || 0; if (n) left.set(x, n - 1); return !n; }); };

export async function compare(oldIndex, newIndex) {
  const rows = [];
  for (const [mode, seed] of [['防雷關閉', [['gta6.spoil', '"off"']]], ['預設防雷', []]]) {
    const [a, b] = [oldIndex, newIndex].map(f => openApp(f, { storage: new Map(seed) }));
    await a.settle();
    for (const r of allRoutes(oldIndex)) {
      await Promise.all([a.go(r), b.go(r)]); await Promise.all([a.settle(), b.settle()]);
      const was = snapshot(a.doc.body), now = snapshot(b.doc.body);
      rows.push({ mode, route: r, was: was.length, now: now.length, missing: missing(was, now), added: missing(now, was) });
    }
    rows.push({ mode, route: '（執行錯誤）', was: a.errors.length, now: b.errors.length, missing: b.errors.map(String), added: [] });
    a.close(); b.close();
  }
  return rows;
}
// 兩邊同一顆按鈕按下去，畫面與儲存內容要一樣。長清單平均取 PER_PAGE 顆；分類鈕與工具按鈕全按
const PER_PAGE = 24;
export async function compareClicks(oldIndex, newIndex) {
  const rows = [], routes = allRoutes(oldIndex).filter(r => !/^#\/(n|search|book\/[2-5]|ch\/[2-5]|codex\/(?!weapon|vehicle))/.test(r));
  await Promise.all(routes.map(async route => {
    const [a, b] = [oldIndex, newIndex].map(f => openApp(f, { storage: new Map([['gta6.spoil', '"off"']]) })), both = fn => Promise.all([a, b].map(fn));
    await both(x => x.settle()); await both(x => x.go(route)); await both(x => x.settle());
    const buttons = x => x.$$('button,input[type=checkbox]', x.view), n = buttons(a).length, small = x => x.classList.contains('chk') || x.classList.contains('chkbtn') || x.classList.contains('code-pin');
    const ticks = [...Array(n).keys()].filter(i => small(buttons(a)[i])), step = Math.max(1, Math.floor(ticks.length / PER_PAGE));
    const picks = [...Array(n).keys()].filter(i => !small(buttons(a)[i]) || ticks.indexOf(i) % step === 0);
    let clicks = 0; const bad = [];
    for (const i of picks) {
      const [p, q] = [a, b].map(x => buttons(x)[i]); if (!p || !q) { if (!!p !== !!q) bad.push(`第 ${i} 顆按鈕只有一邊有`); continue; }
      const name = (p.getAttribute('aria-label') || p.textContent).trim().slice(0, 24); clicks++;
      p.click(); q.click(); await both(x => x.settle());
      const clock = t => t.filter(x => !/\d\d:\d\d/.test(x)), saved = x => JSON.stringify([...x.storage].filter(([k]) => k !== 'gta6.romTimer').sort());
      const [was, now] = [a, b].map(x => clock(snapshot(x.doc.body))), lost = missing(was, now), more = missing(now, was);
      if (lost.length || more.length || saved(a) !== saved(b)) bad.push(`按「${name}」：${lost[0] || more[0] || '存下來的進度不同'}`);
      if (a.win.location.hash !== route) await both(x => x.go(route));
    }
    if (a.errors.length || b.errors.length) bad.push(`執行錯誤 ${a.errors[0] || ''}｜${b.errors[0] || ''}`);
    rows.push({ route, clicks, bad }); a.close(); b.close();
  }));
  return rows;
}
if (process.argv[1] && import.meta.url.endsWith('/' + path.basename(process.argv[1])) && process.argv.length >= 4) {
  const rows = await compare(path.resolve(process.argv[2]), path.resolve(process.argv[3]));
  const total = rows.reduce((n, r) => n + r.was, 0), lost = rows.reduce((n, r) => n + r.missing.length, 0), more = rows.reduce((n, r) => n + r.added.length, 0);
  for (const r of rows) for (const [mark, list] of [['－', r.missing], ['＋', r.added]]) for (const x of list.slice(0, 6)) console.log(`${mark} ${r.mode} ${r.route}：${x.slice(0, 110)}`);
  console.log(`比了 ${rows.length} 頁、${total} 項內容：少了 ${lost} 項、多了 ${more} 項`);
  process.exitCode = lost ? 1 : 0;
  if (process.argv.includes('--click')) {
    const clicks = await compareClicks(path.resolve(process.argv[2]), path.resolve(process.argv[3])), bad = clicks.filter(r => r.bad.length);
    for (const r of bad) for (const x of r.bad.slice(0, 4)) console.log(`≠ ${r.route}：${x.slice(0, 160)}`);
    console.log(`按了 ${clicks.length} 頁、${clicks.reduce((n, r) => n + r.clicks, 0)} 下：${bad.reduce((n, r) => n + r.bad.length, 0)} 下結果不同`);
    if (bad.length) process.exitCode = 1;
  }
}
