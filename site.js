/* 全站共用：深淺色切換、切換語言時停在同一段、截圖燈箱、捲動進場、目前段落標示。沒有 JS 時頁面內容照樣完整可讀。 */
(function () {
  var doc = document.documentElement;
  var en = doc.lang === "en";
  var reduce = matchMedia("(prefers-reduced-motion: reduce)");

  /* 深淺色：順序是 localStorage.theme → 系統設定。按鈕名稱說的是「按下去會變成什麼」 */
  var btn = document.getElementById("themeToggle");
  function paint() {
    if (!btn) return;
    var dark = doc.dataset.theme !== "light";
    btn.setAttribute("aria-label", en ? (dark ? "Switch to light theme" : "Switch to dark theme")
                                      : (dark ? "切換成淺色" : "切換成深色"));
    btn.setAttribute("title", btn.getAttribute("aria-label"));
    var bg = getComputedStyle(doc).getPropertyValue("--bg").trim();
    if (bg) Array.prototype.forEach.call(document.querySelectorAll('meta[name="theme-color"]'), function (m) { m.content = bg; });
  }
  paint();
  var mq = matchMedia("(prefers-color-scheme: light)");
  if (mq.addEventListener) mq.addEventListener("change", function () {
    var s; try { s = localStorage.getItem("theme"); } catch (e) {}
    if (!s) { doc.dataset.theme = mq.matches ? "light" : "dark"; paint(); }
  });
  /* 按上一頁回來（瀏覽器直接還原整頁，不會重跑程式）或在別的分頁換了主題，都要跟上已存的選擇 */
  function follow() {
    var s; try { s = localStorage.getItem("theme"); } catch (e) {}
    if (s && s !== doc.dataset.theme) { doc.dataset.theme = s; paint(); }
  }
  addEventListener("pageshow", function (e) { if (e.persisted) follow(); });
  addEventListener("storage", function (e) { if (e.key === "theme") follow(); });
  if (btn) btn.addEventListener("click", function () {
    var next = doc.dataset.theme === "light" ? "dark" : "light";
    function apply() { doc.dataset.theme = next; paint(); }
    try { localStorage.setItem("theme", next); } catch (e) {}
    if (document.startViewTransition && !reduce.matches) document.startViewTransition(apply); else apply();
  });

  /* 切換語言時停在同一段：中英兩頁的段落 id 相同，點下去才把目前看到的段落接在網址後面；沒有 JS 就是一般連結 */
  var lang = document.querySelector("a.lang");
  if (lang) {
    var base = lang.getAttribute("href");
    lang.addEventListener("click", function () {
      var bar = document.querySelector(".top"), under = bar ? Math.max(0, bar.getBoundingClientRect().bottom) : 0; /* 頂部列底下才看得到內容 */
      var secs = document.querySelectorAll("main section[id]"), pad = secs[0] ? parseFloat(getComputedStyle(secs[0]).scrollMarginTop) || 0 : 0; /* 點章節連結時會停在離上緣這麼遠的地方 */
      var line = Math.max(innerHeight * .4, pad + 24), cur = "", first = false, want = location.hash.slice(1), keep = false;
      var atEnd = scrollY + innerHeight > doc.scrollHeight - 100;
      Array.prototype.forEach.call(secs, function (e) {
        var r = e.getBoundingClientRect();
        if (scrollY > 100 && r.top < line && !first) { cur = e.id; first = r.top > under - 20; } /* 還在頁首就不帶；平板上同時看得到兩段開頭時以上面那段為準，不然每切一次就往下跳一段 */
        if (atEnd && e.id === want && r.top < innerHeight && r.bottom > line) keep = true; /* 頁尾的段落捲不到頂，還看得到就以網址上的為準 */
      });
      if (keep) cur = want;
      lang.setAttribute("href", base + (cur ? "#" + cur : ""));
    });
  }

  /* 截圖燈箱：用原生 <dialog>，焦點會留在裡面、Esc 關閉、關閉後回到原本那張圖。沒有 JS 時連結直接開原圖 */
  var dlg = document.getElementById("lb");
  if (dlg && dlg.showModal) {
    var big = dlg.querySelector("img"), cap = dlg.querySelector(".lb-cap"), last = null;
    /* 按住 Enter 不放會一直重複觸發：焦點剛移到關閉鈕就又被關掉，畫面一直閃 */
    var noRepeat = function (e) { if (e.repeat && (e.key === "Enter" || e.key === " ")) e.preventDefault(); };
    Array.prototype.forEach.call(document.querySelectorAll("[data-zoom]"), function (b) {
      b.addEventListener("click", function (e) {
        if (e.metaKey || e.ctrlKey || e.shiftKey) return;
        e.preventDefault();
        var img = b.querySelector("img");
        last = b;
        big.src = b.getAttribute("href");
        big.alt = img ? img.alt : "";
        if (cap) cap.textContent = img ? img.alt : "";
        dlg.showModal();
      });
      b.addEventListener("keydown", noRepeat);
    });
    dlg.addEventListener("keydown", noRepeat);
    dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });
    dlg.addEventListener("close", function () { if (dlg.open) return; big.removeAttribute("src"); if (last) last.focus({ preventScroll: true }); }); /* 點只露出一半的截圖，關掉時不要把頁面捲走 */
  }

  /* 捲動進場：只有支援 IntersectionObserver、使用者沒關掉動態效果時才加，避免內容被藏住 */
  if ("IntersectionObserver" in window && !reduce.matches) {
    var items = document.querySelectorAll(".reveal");
    doc.classList.add("js-reveal");
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } });
    }, { rootMargin: "0px 0px -8% 0px" });
    Array.prototype.forEach.call(items, function (el) { io.observe(el); });
  }

  /* 目前段落：首頁的頂部選單與作品頁的目錄，捲到哪一段就標示哪一段 */
  var links = document.querySelectorAll("[data-spy] a[href*='#']");
  if (links.length && "IntersectionObserver" in window) {
    var map = {};
    Array.prototype.forEach.call(links, function (a) {
      var id = a.getAttribute("href").split("#")[1], t = id && document.getElementById(id);
      if (t) { (map[id] = map[id] || []).push(a); }
    });
    var spy = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (!e.isIntersecting) return;
        Array.prototype.forEach.call(links, function (a) { a.removeAttribute("aria-current"); });
        (map[e.target.id] || []).forEach(function (a) { a.setAttribute("aria-current", "true"); });
      });
    }, { rootMargin: "-30% 0px -60% 0px" });
    Object.keys(map).forEach(function (id) { spy.observe(document.getElementById(id)); });
  }
})();
