// 互動邊界實測：node scripts/interaction_probe.mjs 頁面… → 印出 JSON（scripts/test_site.py 的 InteractionHeadlessTest 會呼叫）。
// 零依賴，瀏覽器與本機伺服器見 scripts/cdp.mjs。
// 1. 主站各頁 1280×720：從頭實按 Tab 到底，每個停點的焦點框、順序是否等於 DOM 順序、有沒有 tabindex>0、跳過連結的目標存在
// 2. 同一頁載入後（含 JS 補上的屬性、燈箱）html lang、title、所有 aria-label／alt／placeholder／title 屬性，給測試比對語系
// 3. 瀏覽器裡 JSON.parse 每個 application/ld+json
// 4. gta6/ 的搜尋與篩選欄位（390px 手機）：貼入超長、含 HTML 的字串，不可變成元素或執行、不撐破版面
// 5. 語言鈕：停在頁首、點過章節（手機與直放平板）、捲到別段後各切換一次，記錄落在哪個網址與段落；關掉 JS 時連結照常可用
// 6. 主題：到別頁切換後按上一頁（bfcache 還原）、在別的分頁切換，原本那頁都要跟著換
// 7. 燈箱：按住 Enter 不放（鍵盤自動重複）只開一次、只關一次；用滑鼠點只露出一部分的截圖再關掉，背景頁面不可移動
// 8. 列印：選了深色主題時切到 print 媒體，浮動元件不可留在紙上、底色要是白的
// 9. 半透明的頂部列底下捲過全黑或全白的截圖時，兩種主題的文字對比
// 10. 瀏覽器字級放大到 200%：頂部列不可超出畫面也不可佔掉太多高度、內文跟著變大、還沒按 Tab 時跳過連結不可露出來
// 11. 裁切顯示的截圖：露出來的那一塊要有內容，不可幾乎整塊空白
// 12. 手機直放、橫放與摺疊機展開：點開的截圖要比頁面上的大（頁面上本來就裁切、或比整個畫面還高的除外，那是為了看全圖），直放時不被關閉鈕蓋住
// 13. 外部主機一直不回應：內容照樣要畫出來、主題鈕能按（主站已不載外部字型；gta6 的字型樣式晚到時要套用）；關掉 JavaScript 時也一樣
// 14. 桌機 1280×720 放大到 200%、400%（等於 640×360、320×180）：往下讀時頂部列不可黏著蓋住內文，回到頁首仍完整看得到
// 15. 截圖載不到時點開燈箱：替代文字在深色遮罩上要看得清楚（兩種主題）
// 16. gta6：開著放大的截圖按上一頁，燈箱要跟著關掉，不可蓋在換掉的頁面上，頁面也要能捲動
// 17. 燈箱開著時，讀屏讀得到的只有燈箱：背景的標題、連結、截圖鈕都不在無障礙樹裡；關掉後要全部回來
// 18. gta6 用鍵盤開關彈出層（閱讀設定、防雷、時間軸、筆記、放大截圖）：焦點要進去、Tab 不跑到背後、關掉後回到原本的按鈕
// 19. gta6 各頁在深色、手動淺色、跟著系統的淺色下，小字跟底色的對比（漸層底、刻意淡掉的已標記步驟不量）
// 20. gta6「頂端」鈕：系統設了減少動態效果時直接到頂，沒設時照常平滑捲動
// 21. gta6 用鍵盤按章節鈕、打勾：清單重畫後焦點要留在原位（勾完被收掉時到下一項），不可掉回頁首
import { openBrowser, sleep } from './cdp.mjs';

const PAGES = process.argv.slice(2).filter(a => !a.startsWith('gta6'));
const WITH_GTA6 = process.argv.includes('gta6');
const { origin, send, evaluate, goto, key, errors, holdExternal, releaseExternal, close } = await openBrowser();
const frames = 'new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))';

// 可聚焦且看得見的元素（DOM 順序）；存進 window.__tabbable，之後每個 Tab 停點回報自己在清單的第幾個
const TABBABLE = `(() => {
  const sel = 'a[href],button:not([disabled]),input:not([disabled]):not([type=hidden]),select:not([disabled]),textarea:not([disabled]),[tabindex]';
  const list = [...document.querySelectorAll(sel)].filter(e => e.tabIndex >= 0 && !e.closest('[hidden],[inert]') &&
    (e.getClientRects().length > 0 || e.classList.contains('skip')) && getComputedStyle(e).visibility !== 'hidden');
  window.__tabbable = list;
  const skip = document.querySelector('a.skip');
  return { count: list.length,
    positive: [...document.querySelectorAll('[tabindex]')].filter(e => e.tabIndex > 0).map(e => e.outerHTML.slice(0, 80)),
    skipTarget: skip ? !!document.getElementById(skip.getAttribute('href').slice(1)) : null,
    names: list.map(e => e.tagName.toLowerCase() + ' ' + (e.getAttribute('aria-label') || e.textContent.trim() || e.alt || '').slice(0, 24)) };
})()`;
const STOP = `(() => { const a = document.activeElement; if (!a || a === document.body || a === document.documentElement) return null;
  const cs = getComputedStyle(a);
  return { i: window.__tabbable.indexOf(a), at: a.tagName.toLowerCase() + ' ' + (a.getAttribute('aria-label') || a.textContent.trim() || a.alt || '').slice(0, 24),
    fv: a.matches(':focus-visible'), outline: cs.outlineStyle, width: parseFloat(cs.outlineWidth) || 0 }; })()`;
const TEXTS = `(() => {
  const own = e => (e.closest('[lang]') || document.documentElement).getAttribute('lang');
  const attrs = [];
  for (const name of ['aria-label', 'alt', 'placeholder', 'title', 'aria-description'])
    for (const e of document.querySelectorAll('body [' + name + ']')) attrs.push({ attr: name, value: e.getAttribute(name), lang: own(e), tag: e.tagName.toLowerCase() });
  const ld = [...document.querySelectorAll('script[type="application/ld+json"]')].map(s => {
    try { const d = JSON.parse(s.textContent); return { ok: true, context: d['@context'] || null, type: d['@type'] || null }; }
    catch (e) { return { ok: false, error: String(e.message) }; } });
  return { lang: document.documentElement.lang, title: document.title, attrs, ld };
})()`;

const probePage = async rel => {
  await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });
  await goto(`${origin}/${rel}?n=${++n}`);
  const r = { tab: await evaluate(TABBABLE), stops: [] };
  for (let i = 0; i < 150; i++) { await key('Tab', 9); const s = await evaluate(STOP); if (!s || (s.i === 0 && r.stops.length)) break; r.stops.push(s); } // 無頭模式有時不經過 body 就繞回第一個，繞回即一輪結束
  // 反向：從最後一個停點按 Shift+Tab 要回到前一個
  r.back = null;
  if (r.tab.count > 1) {
    await evaluate(`window.__tabbable[window.__tabbable.length - 1].focus()`);
    await key('Tab', 9, 8); r.back = (await evaluate(STOP))?.i ?? null;
  }
  // 開過燈箱再收集文字，確保 JS 補上的 alt／aria-label 也算進去
  if (await evaluate(`!!document.querySelector('[data-zoom]')`)) {
    await evaluate(`document.querySelector('[data-zoom]').focus()`); await key('Enter', 13);
    r.lightboxOpen = await evaluate(`document.getElementById('lb').open`);
    r.texts = await evaluate(TEXTS);
    await key('Escape', 27);
  } else r.texts = await evaluate(TEXTS);
  return r;
};

// 語言鈕：在每個有 id 的段落按下去，要到另一語言的同一段；頁首則不帶 hash；停用 JS 時是一般連結
const press = async () => {
  await evaluate(`document.querySelector('a.lang').focus()`);
  await key('Enter', 13); await sleep(250);
  return evaluate(`(async () => { for (let i = 0; i < 40 && document.readyState !== 'complete'; i++) await new Promise(r => setTimeout(r, 50));
    const e = location.hash && document.getElementById(location.hash.slice(1)), r = e && e.getBoundingClientRect();
    return { path: location.pathname, hash: location.hash, visible: e ? r.top < innerHeight && r.bottom > 0 : null }; })()`);
};
const probeLang = async rel => {
  await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  const open = async hash => goto(`${origin}/${rel}?n=${++n}${hash}`);
  await open('');
  const r = { ids: await evaluate(`[...document.querySelectorAll('main section[id]')].map(e => e.id)`), byHash: {}, scrolled: null };
  r.top = await press();
  for (const id of r.ids) { await open('#' + id); r.byHash[id] = await press(); }
  // 網址停在第一段，但已經捲到最後一段（點章節之後自己往下捲）
  if (r.ids.length > 1) {
    await open('#' + r.ids[0]);
    await evaluate(`document.getElementById(${JSON.stringify(r.ids.at(-1))}).scrollIntoView()`); await evaluate(frames);
    r.scrolled = await press();
  }
  // 網址停在第二段，但往上捲回第一段（第二段只剩標題露在畫面最下面）
  if (r.ids.length > 1) {
    await open('#' + r.ids[1]);
    await evaluate(`scrollBy(0, document.getElementById(${JSON.stringify(r.ids[1])}).getBoundingClientRect().top - innerHeight * .9)`); await evaluate(frames);
    r.scrolledUp = await press();
  }
  // 直放平板：畫面高，短的段落底下會同時露出下一段的開頭，仍要停在點的那一段
  await send('Emulation.setDeviceMetricsOverride', { width: 768, height: 1024, deviceScaleFactor: 1, mobile: true });
  r.tablet = {};
  for (const id of r.ids) { await open('#' + id); r.tablet[id] = await press(); }
  await send('Emulation.setScriptExecutionDisabled', { value: true });
  await open(''); r.noJsHref = await evaluate(`document.querySelector('a.lang').href`);
  r.noJsDead = await evaluate(`({ toggle: getComputedStyle(document.getElementById('themeToggle')).display, zoom: [...document.querySelectorAll('[data-zoom]')].filter(e => !/\\.(webp|jpg|png)$/.test(e.href)).length })`);
  await send('Emulation.setScriptExecutionDisabled', { value: false });
  return r;
};

// 按住 Enter：第一下之後都是 autoRepeat，回報每一下之後燈箱開著沒
const holdEnter = async () => {
  const seen = [], ev = { key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 };
  for (let i = 0; i < 5; i++) { await send('Input.dispatchKeyEvent', { type: 'keyDown', ...ev, text: '\r', autoRepeat: i > 0 }); seen.push(await evaluate(`document.getElementById('lb').open`)); }
  await send('Input.dispatchKeyEvent', { type: 'keyUp', ...ev });
  return seen;
};
const probeHold = async rel => {
  await goto(`${origin}/${rel}?n=${++n}`);
  if (!await evaluate(`!!document.querySelector('[data-zoom]')`)) return null;
  await evaluate(`document.querySelector('[data-zoom]').focus()`);
  const r = { open: await holdEnter() };
  await evaluate(`document.querySelector('.lb-x').focus()`);
  r.close = await holdEnter();
  return r;
};

// 桌機有捲軸時：點一張上緣被切掉的截圖，記錄開燈箱前、開著、關掉後的捲動位置與標題左緣
const probeLightboxShift = async rel => {
  await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });
  await goto(`${origin}/${rel}?n=${++n}`);
  if (!await evaluate(`!!document.querySelector('[data-zoom]')`)) return null;
  await evaluate(`(() => { const r = document.querySelector('[data-zoom]').getBoundingClientRect(); scrollBy(0, r.top + r.height * .6 - document.querySelector('.top').offsetHeight); })()`); await evaluate(frames);
  const at = () => evaluate(`({ open: document.getElementById('lb').open, y: scrollY, x: document.querySelector('h1').getBoundingClientRect().left, bar: innerWidth - document.documentElement.clientWidth })`);
  const r = { before: await at() };
  const p = await evaluate(`(() => { const r = document.querySelector('[data-zoom]').getBoundingClientRect(); return { x: r.left + 30, y: (document.querySelector('.top').getBoundingClientRect().bottom + r.bottom) / 2 }; })()`);
  for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, ...p, button: 'left', clickCount: 1 });
  await evaluate(frames); r.open = await at();
  await key('Escape', 27); r.closed = await at();
  return r;
};

// 主題：alive 代表真的是 bfcache 還原的同一份頁面，不是重新載入（重新載入本來就會讀到新主題，測不出問題）
const THEME = `({ theme: document.documentElement.dataset.theme, icon: document.querySelector('#themeToggle .sun').getClientRects().length ? 'sun' : 'moon', color: document.querySelector('meta[name="theme-color"]').content, bg: getComputedStyle(document.body).backgroundColor, alive: window.__alive === 1 })`;
const probeTheme = async rel => {
  await goto(`${origin}/${rel}?n=${++n}`); await evaluate(`localStorage.removeItem('theme')`);
  await goto(`${origin}/${rel}?n=${++n}`); await evaluate(`window.__alive = 1`);
  const r = { before: await evaluate(THEME) };
  await goto(`${origin}/${rel.endsWith('work-crm.html') ? 'index.html' : 'work-crm.html'}?n=${++n}`);
  await evaluate(`document.getElementById('themeToggle').click()`); r.set = await evaluate(THEME);
  await evaluate(`void setTimeout(() => history.back(), 0)`); await sleep(400);
  r.path = await evaluate(`location.pathname`); r.back = await evaluate(THEME);
  // 同源 iframe 改 localStorage，外層頁會收到真的 storage 事件，等同別的分頁切換
  await evaluate(`new Promise(ok => { const f = document.createElement('iframe'); f.src = '/style.css'; f.onload = () => {
    f.contentWindow.localStorage.setItem('theme', ${JSON.stringify(r.before.theme)}); setTimeout(() => { f.remove(); ok(); }, 100); }; document.body.append(f); })`);
  r.otherTab = await evaluate(THEME);
  await evaluate(`localStorage.removeItem('theme')`);
  return r;
};

const probePrint = async rel => {
  await goto(`${origin}/${rel}?n=${++n}`); await evaluate(`document.documentElement.dataset.theme = 'dark'`);
  await send('Emulation.setEmulatedMedia', { media: 'print', features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] }); await evaluate(frames);
  const r = await evaluate(`({ theme: document.documentElement.dataset.theme, bg: getComputedStyle(document.body).backgroundColor, ink: getComputedStyle(document.body).color,
    floating: [...document.querySelectorAll('body *')].filter(e => getComputedStyle(e).position === 'fixed' || getComputedStyle(e).position === 'sticky').filter(e => e.getClientRects().length).map(e => e.tagName.toLowerCase()) })`);
  await send('Emulation.setEmulatedMedia', { media: '', features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });
  return r;
};

// 頂部列蓋在截圖上：兩種主題、底下是全黑或全白時，文字與實際疊出來的底色的對比（WCAG 算法）
const probeNavContrast = async rel => {
  await goto(`${origin}/${rel}?n=${++n}`);
  return evaluate(`(() => {
    const cx = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true });
    const mix = (...colors) => { for (const c of colors) { cx.fillStyle = c; cx.fillRect(0, 0, 1, 1); } return [...cx.getImageData(0, 0, 1, 1).data].slice(0, 3); };
    const lum = c => { const [r, g, b] = c.map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
    const out = {}, off = document.head.appendChild(document.createElement('style')); off.textContent = '*{transition:none!important}';
    for (const theme of ['dark', 'light']) for (const under of ['#000', '#fff']) {
      document.documentElement.dataset.theme = theme;
      const bg = lum(mix(under, getComputedStyle(document.querySelector('.top')).backgroundColor));
      out[theme + ' ' + under] = Math.min(...[...document.querySelectorAll('.top a,.top button')].map(e => { const fg = lum(mix(getComputedStyle(e).color)); return (Math.max(fg, bg) + .05) / (Math.min(fg, bg) + .05); }));
    }
    return out; })()`);
};

// 瀏覽器預設字級放大到 200%（32px）的手機：頂部列每一顆都要在畫面內，內文要跟著變大，捲到底時頁尾看得到、不被頂部列蓋住
const probeBigText = async rel => {
  await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await goto(`${origin}/${rel}?n=${++n}`);
  const body = await evaluate(`parseFloat(getComputedStyle(document.body).fontSize)`);
  await evaluate(`document.head.appendChild(document.createElement('style')).textContent = 'html{font-size:200%}'`); await evaluate(frames);
  const skip = await evaluate(`document.querySelector('.skip').getBoundingClientRect().bottom + scrollY`);
  await evaluate(`scrollTo(0, document.documentElement.scrollHeight)`); await evaluate(frames);
  return { body, skip, ...await evaluate(`({ big: parseFloat(getComputedStyle(document.body).fontSize), vw: document.documentElement.clientWidth, scrollW: document.documentElement.scrollWidth,
    off: [...document.querySelectorAll('.top a,.top button')].filter(e => { const r = e.getBoundingClientRect(); return r.left < 0 || r.right > innerWidth || r.bottom > innerHeight; }).map(e => e.textContent),
    bar: document.querySelector('.top').getBoundingClientRect().height / innerHeight, gap: document.querySelector('.disclaim').getBoundingClientRect().top - document.querySelector('.top').getBoundingClientRect().bottom })`) };
};

// 裁切顯示（object-fit:cover）的截圖：把實際露出來的那一塊縮成 160×100，算有幾列看得到東西（同一列明暗差超過 40）
const probeCrops = async rel => {
  await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });
  await goto(`${origin}/${rel}?n=${++n}`);
  return evaluate(`(async () => {
    const out = {}, c = Object.assign(document.createElement('canvas'), { width: 160, height: 100 }), cx = c.getContext('2d', { willReadFrequently: true });
    for (const i of document.querySelectorAll('.gallery .zoom img,.card .shot img')) {
      const cs = getComputedStyle(i); if (cs.objectFit !== 'cover') continue;
      i.loading = 'eager'; await i.decode();
      const s = Math.max(i.clientWidth / i.naturalWidth, i.clientHeight / i.naturalHeight), w = i.clientWidth / s, h = i.clientHeight / s;
      const [px, py] = cs.objectPosition.split(' ').map(v => parseFloat(v) / 100);
      cx.drawImage(i, (i.naturalWidth - w) * px, (i.naturalHeight - h) * py, w, h, 0, 0, 160, 100);
      const d = cx.getImageData(0, 0, 160, 100).data; let rows = 0;
      for (let y = 0; y < 100; y++) { let lo = 255, hi = 0; for (let x = 0; x < 160; x++) { const g = d[(y * 160 + x) * 4 + 1]; lo = Math.min(lo, g); hi = Math.max(hi, g); } if (hi - lo > 40) rows++; }
      out[i.getAttribute('src').split('/').pop()] = rows;
    }
    return out; })()`);
};

// 手機燈箱：每張截圖在頁面上與燈箱裡實際畫出來的寬度（object-fit:contain 的左右留白不算），以及直放時關閉鈕有沒有蓋到圖
const probeZoom = async rel => {
  const out = {};
  for (const [name, width, height] of [['portrait', 390, 844], ['landscape', 844, 390], ['foldable', 673, 841]]) {
    await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: true });
    await goto(`${origin}/${rel}?n=${++n}`);
    out[name] = await evaluate(`(async () => { const list = [];
      for (const i of document.querySelectorAll('[data-zoom] img')) {
        i.loading = 'eager'; await i.decode();
        const page = getComputedStyle(i).objectFit === 'contain' ? Math.min(i.clientWidth, i.clientHeight * i.naturalWidth / i.naturalHeight) : i.clientWidth;
        i.click(); const big = document.querySelector('.lb img'); await big.decode();
        const b = big.getBoundingClientRect(), x = document.querySelector('.lb-x').getBoundingClientRect();
        list.push({ src: i.getAttribute('src').split('/').pop(), page, big: b.width, cropped: getComputedStyle(i).objectFit === 'cover' || i.clientHeight > innerHeight, covered: b.right > x.left && b.top < x.bottom });
        document.querySelector('.lb-x').click();
      } return list; })()`);
  }
  return out;
};

// 字型主機不回應：請求扣住不放，最多等 3 秒看內容有沒有畫出來；之後才放行，確認晚到的字型樣式有套用
const probeStuckFonts = async (rel, ready = `!!document.querySelector('h1')`) => {
  await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  const url = `${origin}/${rel}?n=${++n}`;
  holdExternal();
  await send('Page.navigate', { url });
  let painted = false;
  for (let i = 0; i < 30 && !painted; i++) {
    await sleep(100);
    painted = await evaluate(`location.href === ${JSON.stringify(url)} && ${ready} && performance.getEntriesByName('first-contentful-paint').length > 0`);
  }
  const toggled = painted && await evaluate(`(() => { const d = document.documentElement.dataset, a = d.theme, b = document.getElementById('themeToggle'); if (!b) return null; b.click(); const c = d.theme; b.click(); return a !== c; })()`);
  const sheets = await releaseExternal(':root{--late-font:1}');
  let applied = false;
  for (let i = 0; i < 30 && !applied; i++) { await sleep(50); applied = await evaluate(`getComputedStyle(document.documentElement).getPropertyValue('--late-font') === '1'`); }
  return { painted, toggled, sheets, applied };
};

// 關掉 JavaScript 時也一樣：外部主機不回應，內容照樣先看得到
const probeStuckFontsNoJs = async rel => {
  await send('Emulation.setScriptExecutionDisabled', { value: true });
  try { return await probeStuckFonts(rel); } finally { await send('Emulation.setScriptExecutionDisabled', { value: false }); }
};

// 瀏覽器放大：導覽列在頁首與捲到中段時，佔掉畫面高度的幾成
const probeBrowserZoom = async rel => {
  const out = {};
  for (const [zoom, width, height] of [[200, 640, 360], [400, 320, 180]]) {
    await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: zoom / 100, mobile: false });
    await goto(`${origin}/${rel}?n=${++n}`);
    out[zoom] = await evaluate(`(async () => { const nav = document.querySelector('.top'), share = () => { const r = nav.getBoundingClientRect();
        return Math.max(0, Math.min(innerHeight, r.bottom) - Math.max(0, r.top)) / innerHeight; };
      const r = nav.getBoundingClientRect(), vw = document.documentElement.clientWidth, top = share();
      const fits = r.left >= 0 && r.right <= vw && r.top >= 0 && r.bottom <= innerHeight && document.documentElement.scrollWidth <= vw;
      const covers = document.querySelector('main').firstElementChild.getBoundingClientRect().top < r.bottom - .5;
      scrollTo({ top: 600, behavior: 'instant' }); await ${frames}; return { top, fits, covers, reading: share() }; })()`);
  }
  return out;
};

// 截圖載不到：燈箱只剩替代文字，量它跟遮罩（疊在頁面底色上）的對比
const probeBrokenShot = async rel => {
  await goto(`${origin}/${rel}?n=${++n}`);
  if (!await evaluate(`!!document.querySelector('[data-zoom]')`)) return null;
  return evaluate(`(async () => {
    const cx = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true });
    const mix = (...colors) => { for (const c of colors) { cx.fillStyle = c; cx.fillRect(0, 0, 1, 1); } return [...cx.getImageData(0, 0, 1, 1).data].slice(0, 3); };
    const lum = c => { const [r, g, b] = c.map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
    const link = document.querySelector('[data-zoom]'), el = link.querySelector('img'), lb = document.getElementById('lb'), big = lb.querySelector('img'), out = {};
    link.href = 'assets/not-there.webp';
    for (const theme of ['dark', 'light']) {
      document.documentElement.dataset.theme = theme;
      await new Promise(ok => { big.onerror = ok; el.click(); });
      const bg = lum(mix(getComputedStyle(document.body).backgroundColor, getComputedStyle(lb, '::backdrop').backgroundColor)), fg = lum(mix(getComputedStyle(big).color));
      out[theme] = { shown: big.naturalWidth === 0 && big.alt === el.alt && big.getBoundingClientRect().width > 40, contrast: (Math.max(fg, bg) + .05) / (Math.min(fg, bg) + .05) };
      document.querySelector('.lb-x').click();
    }
    return out; })()`);
};

// gta6：每個搜尋／篩選欄位貼入 5000 字含 HTML 的字串
const PAYLOAD = '<img src=x onerror="window.__xss=1"><script>window.__xss=2<\/script>"\'&<b>粗</b>' + '長'.repeat(2400) + ' ' + 'x'.repeat(2500);
const FIELD = `(async () => {
  const input = document.querySelector('#view input[type=search]');
  if (!input) return null;
  input.focus();
  return { label: input.getAttribute('aria-label'), max: input.maxLength };
})()`;
const AFTER = `(() => {
  const input = document.querySelector('#view input[type=search]');
  return { xss: window.__xss ?? null, injectedImg: document.querySelectorAll('img[src="x"]').length,
    injectedB: [...document.querySelectorAll('#view b')].filter(b => b.textContent === '粗').length,
    valueLen: input ? input.value.length : -1, still: !!input && document.contains(input),
    vw: document.documentElement.clientWidth, scrollW: document.documentElement.scrollWidth, hash: location.hash.length };
})()`;
const probeGta6 = async () => {
  await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await goto(`${origin}/gta6/?n=${++n}#/codex`);
  await evaluate(`new Promise(r => { let i = 0; const t = setInterval(() => { if (document.querySelector('a[href^="#/codex/"]') || ++i > 50) { clearInterval(t); r(); } }, 100); })`);
  const codex = await evaluate(`(document.querySelector('a[href^="#/codex/"]') || {}).getAttribute?.('href') || null`);
  const out = {};
  for (const route of ['#/search', '#/eggs', '#/codes', codex, '#/tools/radio', '#/gold-weapons', '#/special-vehicles'].filter(Boolean)) {
    errors.length = 0;
    await evaluate(`location.hash = ${JSON.stringify(route)}`); await evaluate(frames); await evaluate(`new Promise(r => setTimeout(r, 300))`);
    const field = await evaluate(FIELD);
    if (!field) { out[route] = null; continue; }
    const t0 = Date.now();
    await send('Input.insertText', { text: PAYLOAD });
    await evaluate(`new Promise(r => setTimeout(r, 600))`); await evaluate(frames);
    out[route] = { ...field, ...(await evaluate(AFTER)), ms: Date.now() - t0, errors: [...errors] };
  }
  return out;
};

// 讀屏看到的內容：瀏覽器算出來的無障礙樹裡，標題、連結、按鈕各有哪些
const probeLightboxTree = async rel => {
  await goto(`${origin}/${rel}?n=${++n}`);
  if (!await evaluate(`!!document.querySelector('[data-zoom]')`)) return null;
  const tree = async () => (await send('Accessibility.getFullAXTree')).nodes.filter(x => !x.ignored && ['heading', 'link', 'button'].includes(x.role?.value)).map(x => x.role.value + ' ' + (x.name?.value || ''));
  const before = await tree();
  await evaluate(`document.querySelector('[data-zoom]').focus()`); await key('Enter', 13); const open = await tree();
  await key('Escape', 27);
  return { before, open, closed: await tree(), focusBack: await evaluate(`document.activeElement === document.querySelector('[data-zoom]')`) };
};

// gta6 放大的截圖開著時按上一頁：網址會換，記錄燈箱與捲動鎖有沒有留下來
const probeGta6Back = async () => {
  await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await goto(`${origin}/gta6/?n=${++n}#/`);
  await evaluate(`location.hash = '#/book/1'`);
  await evaluate(`new Promise(r => { let i = 0; const t = setInterval(() => { if (document.querySelector('.shot img') || ++i > 50) { clearInterval(t); r(); } }, 100); })`);
  const state = () => evaluate(`({ hash: location.hash, lb: document.querySelectorAll('.lb').length, lock: document.documentElement.classList.contains('lock') })`);
  await evaluate(`document.querySelector('.shot img').click()`);
  const open = await state();
  await evaluate(`void setTimeout(() => history.back(), 0)`); await sleep(400);
  return { open, back: await state() };
};

// gta6 的彈出層：把焦點放在開啟鈕上按 Enter，連按 Tab 記錄焦點有沒有跑到彈出層外面，再按 Esc 看焦點回到哪
const probeGta6Layers = async () => {
  await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await goto(`${origin}/gta6/?n=${++n}#/book/1`);
  await evaluate(`new Promise(r => { let i = 0; const t = setInterval(() => { if (document.querySelector('.shot img') || ++i > 50) { clearInterval(t); r(); } }, 100); })`);
  const out = {};
  for (const [name, opener, layer] of [['閱讀設定', '#aa', '.sheet'], ['防雷', '#spoilBtn', '.sheet'], ['時間軸', '.rb-cur', '.rb-drawer'], ['筆記', '.rcard-f .rbtn:not(.f-done)', '.sheet'], ['放大截圖', '.shot img', '.lb']]) {
    await evaluate(`(() => { const e = window.__opener = document.querySelector(${JSON.stringify(opener)}); if (e.matches('img')) e.src = '../og/index.jpg'; /* 外部圖片一律攔下，換成站內的圖才不會變成「載入失敗」鈕 */ e.scrollIntoView({ block: 'center' }); e.focus({ preventScroll: true }); })()`);
    const focusable = await evaluate('document.activeElement === window.__opener');
    await key('Enter', 13);
    const at = () => evaluate(`(() => { const l = document.querySelector(${JSON.stringify(layer)}), a = document.activeElement; return !l ? 'closed' : l.contains(a) ? 'in' : a === document.body ? 'body' : 'out'; })()`);
    const start = await at(), stops = [];
    for (let i = 0; i < 12; i++) { await key('Tab', 9); stops.push(await at()); }
    const before = await evaluate('location.hash + scrollY'); await key('ArrowRight', 39); await sleep(150);
    const still = before === await evaluate('location.hash + scrollY');
    await key('Escape', 27);
    out[name] = { focusable, start, stops: [...new Set(stops)].sort(), still, end: await at(), back: await evaluate('document.activeElement === window.__opener'),
      inert: await evaluate(`document.querySelectorAll('[inert]').length`) };
  }
  return out;
};

// gta6 每一頁看得見的文字：把每層底色疊起來，再把透明度算進字色，列出對比不夠的（key＝標籤與 class，值＝最低對比與例字）
const LOW_CONTRAST = `(() => {
  const cx = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true });
  const mix = (colors, last = 1) => { cx.globalAlpha = 1; colors.forEach((c, i) => { cx.globalAlpha = i === colors.length - 1 ? last : 1; cx.fillStyle = c; cx.fillRect(0, 0, 1, 1); }); return [...cx.getImageData(0, 0, 1, 1).data].slice(0, 3); };
  const lum = c => { const [r, g, b] = c.map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
  const low = {}; let measured = 0;
  for (const e of document.querySelectorAll('body *')) {
    if (![...e.childNodes].some(x => x.nodeType === 3 && x.data.trim()) || !e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) || e.closest('.sd,:disabled')) continue;
    const layers = []; let opacity = 1, gradient = false;
    for (let p = e; p; p = p.parentElement) { const s = getComputedStyle(p); opacity *= +s.opacity; if (s.backgroundImage !== 'none') { gradient = true; break; } layers.unshift(s.backgroundColor); }
    if (gradient) continue;
    measured++;
    const s = getComputedStyle(e), size = parseFloat(s.fontSize), a = lum(mix(['#fff', ...layers])), b = lum(mix(['#fff', ...layers, s.color], opacity));
    const ratio = (Math.max(a, b) + .05) / (Math.min(a, b) + .05), key = e.tagName + '.' + e.className;
    if (ratio < (size >= 24 || (size >= 18.66 && +s.fontWeight >= 700) ? 3 : 4.5) && !(low[key]?.[0] <= ratio)) low[key] = [+ratio.toFixed(2), e.textContent.trim().slice(0, 16)];
  }
  return { measured, low };
})()`;
const probeGta6Contrast = async () => {
  const out = {};
  for (const [name, theme, scheme] of [['深色', 'dark', 'dark'], ['淺色', 'light', 'dark'], ['跟著系統的淺色', 'auto', 'light']]) {
    await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }, { name: 'prefers-color-scheme', value: scheme }] });
    await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false }); // 桌機才看得到左側時間軸
    await goto(`${origin}/style.css`);
    await evaluate(`localStorage.setItem('gta6.theme', '"${theme}"'); localStorage.setItem('gta6.spoil', '"off"')`);
    await goto(`${origin}/gta6/?n=${++n}#/`);
    await evaluate(`new Promise(r => { let i = 0; const t = setInterval(() => { if (window.CODEX || ++i > 50) { clearInterval(t); r(); } }, 100); })`);
    out[name] = {};
    for (const route of ['#/', '#/book/1', '#/ch/1', '#/checklists', '#/checklists?t=trophy', '#/endings', '#/secrets', '#/codes', '#/wiki', '#/eggs', '#/settings',
      '#/checklists?t=chal', '#/checklists?t=progress', '#/tools', '#/tools/clock', '#/tools/stats', '#/tools/radio', '#/gold-weapons', '#/special-vehicles', '#/outfits', '#/collect-hub?t=flm', '#/updates']) {
      await evaluate(`location.hash = ${JSON.stringify(route)}`); await sleep(150);
      // 第一關標成完成、第一個清單項目打勾：完成狀態的顏色也要量到
      if (route === '#/book/1') await evaluate(`document.querySelector('.chkbtn[aria-pressed=false]')?.click(); document.querySelector('.toast')?.remove()`);
      if (route === '#/') await evaluate(`document.getElementById('offline').hidden = false`);
      await evaluate(frames);
      out[name][route] = await evaluate(LOW_CONTRAST);
      out[name][route].mutePicks = await evaluate(`[...document.querySelectorAll('[role=tab]:not([aria-selected])')].map(e => e.textContent)`); // 讀屏對 role=tab 只看 aria-selected，寫 aria-pressed 聽不出選了哪個
    }
  }
  await goto(`${origin}/style.css`); await evaluate('localStorage.clear()');
  return out;
};

const probeGta6Glide = async () => {
  const out = {};
  await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  for (const motion of ['no-preference', 'reduce']) {
    await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: motion }] });
    await goto(`${origin}/gta6/?n=${++n}#/book/1`); await sleep(500);
    out[motion] = await evaluate(`(async () => {
      const btn = [...document.querySelectorAll('.cta button')].find(b => b.textContent.trim() === '頂端');
      btn.scrollIntoView(); await new Promise(r => setTimeout(r, 300));
      const from = scrollY; btn.click(); await ${frames};
      const soon = scrollY; for (let i = 0; i < 50 && scrollY; i++) await new Promise(r => setTimeout(r, 100)); // 慢的電腦要多等一下才捲得完
      return { from, soon, end: scrollY };
    })()`);
  }
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });
  return out;
};

const probeGta6KeepFocus = async () => {
  const out = {};
  await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await goto(`${origin}/style.css`); await evaluate(`localStorage.clear(); localStorage.setItem('gta6.spoil', '"off"')`);
  const label = e => `(e => e.getAttribute('aria-label') || e.firstChild?.textContent || e.tagName)(${e})`;
  for (const [name, route, before, pick] of [
    ['密碼換章節', '#/codes', '', `document.querySelector('[data-cch="2"]')`],
    ['清單換章節', '#/checklists', '', `document.querySelector('[data-fch="2"]')`],
    ['只看未勾時打勾', '#/checklists', '只看未勾', `document.querySelectorAll('#view button.chk')[1]`],
    ['只看未開過時打勾', '#/codes', '未開過', `document.querySelectorAll('#view button.chk')[1]`],
    ['獎盃打勾', '#/checklists?t=trophy', '', `document.querySelectorAll('#view button.chk')[1]`],
    ['挑戰打勾', '#/checklists?t=chal', '', `document.querySelectorAll('#view button.chk')[1]`],
  ]) {
    await goto(`${origin}/gta6/?n=${++n}${route}`); await sleep(300);
    if (before) await evaluate(`[...document.querySelectorAll('#view .chip')].find(b => b.textContent === '${before}').click()`);
    const third = await evaluate(label(`document.querySelectorAll('#view button.chk')[2]`));
    const from = await evaluate(`(e => { e.focus(); return ${label('e')}; })(${pick})`);
    await key('Enter', 13); await evaluate(frames);
    out[name] = { from, third, gone: !!before, to: await evaluate(label('document.activeElement')) };
  }
  await goto(`${origin}/style.css`); await evaluate('localStorage.clear()');
  return out;
};

const out = { pages: {} };
let n = 0;
try {
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });
  for (const rel of PAGES) { errors.length = 0; out.pages[rel] = await probePage(rel); out.pages[rel].langSwitch = await probeLang(rel); out.pages[rel].theme = await probeTheme(rel); out.pages[rel].hold = await probeHold(rel); out.pages[rel].shift = await probeLightboxShift(rel); out.pages[rel].print = await probePrint(rel); out.pages[rel].navContrast = await probeNavContrast(rel); out.pages[rel].bigText = await probeBigText(rel); out.pages[rel].crops = await probeCrops(rel); out.pages[rel].zoom = await probeZoom(rel); out.pages[rel].stuckFonts = await probeStuckFonts(rel); out.pages[rel].stuckFontsNoJs = await probeStuckFontsNoJs(rel); out.pages[rel].browserZoom = await probeBrowserZoom(rel); out.pages[rel].brokenShot = await probeBrokenShot(rel); out.pages[rel].lightboxTree = await probeLightboxTree(rel); out.pages[rel].errors = [...errors]; }
  if (WITH_GTA6) { out.gta6 = await probeGta6(); out.gta6Back = await probeGta6Back(); out.gta6Layers = await probeGta6Layers(); out.gta6Contrast = await probeGta6Contrast(); out.gta6Glide = await probeGta6Glide(); out.gta6KeepFocus = await probeGta6KeepFocus(); out.gta6Fonts = await probeStuckFonts('gta6/index.html', `!!document.getElementById('view')?.innerText.trim()`); }
} finally {
  await close();
}
console.log(JSON.stringify(out));
