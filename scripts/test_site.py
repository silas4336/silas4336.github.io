"""用法：py -3 -m unittest discover -s scripts -p "test_*.py"（唯讀，只用標準函式庫）

1. scripts/check_i18n.py 各條規則的單元測試（用暫存資料夾的假頁面）
2. 主站 12 頁（中英 index.html、work-*.html）的本機連結與圖片都找得到檔案
3. sitemap.xml 列的網址都對得到檔案，主站每一頁也都在 sitemap 裡
4. math-logic/、neko/、gta6/、preview-*/ 每頁都有 noindex
5. gta6/ 攻略 PWA：data.js 結構與內容完整性、離線檔案清單、不在 sitemap；
   scripts/oplay_parse.py（oplay 頁面解析）與 scripts/build_gta6.py（遊民解析、合併）的規則
"""
import contextlib
import glob
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import build_gta6  # noqa: E402
import clean_tw  # noqa: E402
import oplay_parse  # noqa: E402
import check_i18n  # noqa: E402

PAGE = """<!doctype html><html><head><title>2024 標題 99</title><style>.a{{width:42px}}</style></head>
<body>{body}<script>var x = 77;</script></body></html>"""


def write(root, rel, body):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(PAGE.format(body=body))
    return path


def run_main(root):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = check_i18n.main(root)
    return code, out.getvalue()


class ParseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_ignores_head_script_style_and_years(self):
        p = write(self.root, "a.html", "<p>2025.10 上線，3 個專案，1,200 位使用者</p>")
        digits, words, imgs, links, to_parent = check_i18n.parse(p)
        self.assertEqual(dict(digits), {"3": 1, "1,200": 1})

    def test_english_number_words(self):
        p = write(self.root, "a.html", "<p>Eight agents and three reviewers</p>")
        _, words, _, _, _ = check_i18n.parse(p)
        self.assertEqual(dict(words), {"8": 1, "3": 1})

    def test_images_drop_lang_suffix_and_links_to_work_pages(self):
        p = write(self.root, "a.html", '<img src="assets/x-en.webp"><img src="../assets/y.jpg">'
                                       '<a href="work-crm.html#top">crm</a><a href="https://e.com">e</a>')
        _, _, imgs, links, _ = check_i18n.parse(p)
        self.assertEqual(dict(imgs), {"x.webp": 1, "y.jpg": 1})
        self.assertEqual(dict(links), {"work-crm.html": 1})

    def test_parent_links_except_language_switch(self):
        p = write(self.root, "a.html", '<a href="../work-crm.html">中文</a><a href="../" hreflang="zh-Hant">中</a>')
        *_, to_parent = check_i18n.parse(p)
        self.assertEqual(to_parent, ["../work-crm.html"])

    def test_root_absolute_links_to_chinese_pages(self):
        """之前只抓 ../ 開頭，/work-crm.html 或完整網址連回中文頁會漏掉。"""
        p = write(self.root, "a.html",
                  '<a href="/work-crm.html">x</a><a href="/">x</a><a href="https://silas4336.github.io/work-side.html#a">x</a>'
                  '<a href="/en/work-crm.html">ok</a><a href="https://silas4336.github.io/en/">ok</a>'
                  '<a href="/assets/cv.pdf">ok</a><a href="//cdn.example.com/x.html">ok</a>'
                  '<a href="/work-crm.html" hreflang="zh-Hant">中文</a>')
        *_, to_parent = check_i18n.parse(p)
        self.assertEqual(to_parent, ["/work-crm.html", "/", "https://silas4336.github.io/work-side.html#a"])

    def test_num_diff_rules(self):
        C = check_i18n.Counter
        self.assertEqual(check_i18n.num_diff(C({"8": 1}), C(), C({"8": 1})), [])  # eight 對上 8
        self.assertEqual(check_i18n.num_diff(C(), C(), C({"1": 2})), [])  # 英文 one 而中文寫「一」
        self.assertEqual(len(check_i18n.num_diff(C({"5": 1}), C({"6": 1}), C())), 2)
        self.assertEqual(len(check_i18n.num_diff(C(), C({"5": 1}), C())), 1)  # 英文多出數字

    def test_version_numbers_do_not_crash(self):
        """之前排序用 float()，頁面出現 1.2.3 會整支當掉。"""
        C = check_i18n.Counter
        out = check_i18n.num_diff(C({"1.2.3": 1, "10": 1}), C({"1.2.3": 1, "2": 1}), C())
        self.assertEqual(out, ["2（中 0／英 1）", "10（中 1／英 0）"])

    def test_main_reports_mismatch_and_missing_english(self):
        write(self.root, "index.html", "<p>3 個專案</p>")
        write(self.root, "en/index.html", "<p>three projects</p>")
        write(self.root, "work-a.html", '<p>5 頁</p><img src="assets/a.webp">')
        write(self.root, "en/work-a.html", '<p>6 pages</p><a href="../index.html">zh</a>')
        write(self.root, "work-b.html", "<p>沒有英文版</p>")
        code, out = run_main(self.root)
        self.assertEqual(code, 1)
        self.assertIn("✓ index.html", out)
        self.assertIn("✗ work-a.html", out)
        self.assertIn("圖片", out)
        self.assertIn("英文頁連到中文頁", out)
        self.assertIn("✗ work-b.html: 沒有英文版", out)
        self.assertIn("2 頁不一致", out)

    def test_main_passes_when_consistent(self):
        write(self.root, "index.html", '<p>3 個</p><img src="assets/a-zh.webp">')
        write(self.root, "en/index.html", '<p>3 items</p><img src="assets/a-en.webp">')
        code, out = run_main(self.root)
        self.assertEqual(code, 0, out)


class Refs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("a", "img", "link", "script", "source"):
            for key in ("href", "src"):
                if a.get(key):
                    self.refs.append(a[key])
        if a.get("srcset"):
            self.refs += [part.strip().split()[0] for part in a["srcset"].split(",") if part.strip()]


def main_pages():
    pages = []
    for base in ("", "en"):
        pages.append(os.path.join(ROOT, base, "index.html"))
        pages += sorted(glob.glob(os.path.join(ROOT, base, "work-*.html")))
    return pages


class SiteTest(unittest.TestCase):
    def test_main_pages_exist(self):
        self.assertEqual(len(main_pages()), 12)
        for p in main_pages():
            self.assertTrue(os.path.exists(p), p)

    def test_local_links_and_images_exist(self):
        missing = []
        for page in main_pages():
            r = Refs()
            with open(page, encoding="utf-8") as f:
                r.feed(f.read())
            for ref in r.refs:
                if re.match(r"^(https?:|mailto:|tel:|data:|#|//)", ref):
                    continue
                rel = ref.split("#")[0].split("?")[0]
                if not rel:
                    continue
                if rel.startswith("/"):
                    target = os.path.join(ROOT, rel.lstrip("/"))
                else:
                    target = os.path.join(os.path.dirname(page), rel)
                target = os.path.normpath(target)
                if os.path.isdir(target):
                    target = os.path.join(target, "index.html")
                if not os.path.exists(target):
                    missing.append(f"{os.path.relpath(page, ROOT)} → {ref}")
        self.assertEqual(missing, [], "找不到的連結／圖片")

    def test_previous_and_next_project_links_agree(self):
        """作品頁底部：A 的「下一個專案」是 B 時，B 的「上一個專案」要回到 A，而且照首頁的排列順序"""
        for folder in ("", "en/"):
            def read(name):
                with open(os.path.join(ROOT, folder + name), encoding="utf-8") as f:
                    return f.read()
            order = list(dict.fromkeys(re.findall(r'<a class="card" href="(work-[a-z]+\.html)', read("index.html"))))
            found = 0
            for page in order:
                pager = re.search(r'<nav class="pager".*?</nav>', read(page), re.S)[0]
                for href, text in re.findall(r'<a (?:class="r" )?href="(work-[a-z]+\.html)"><small>([^<]*)</small>', pager):
                    found += 1
                    step = -1 if "←" in text else 1
                    with self.subTest(page=folder + page, link=text):
                        self.assertEqual(href, order[order.index(page) + step])
            self.assertEqual(found, 8)

    def test_sitemap_matches_main_pages(self):
        with open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8") as f:
            xml = f.read()
        locs = re.findall(r"<loc>https://silas4336\.github\.io/([^<]*)</loc>", xml)
        files = set()
        for loc in locs:
            rel = loc + "index.html" if loc == "" or loc.endswith("/") else loc
            self.assertTrue(os.path.exists(os.path.join(ROOT, rel)), "sitemap 列了不存在的頁面 " + loc)
            files.add(os.path.normpath(os.path.join(ROOT, rel)))
        self.assertEqual(files, {os.path.normpath(p) for p in main_pages()}, "sitemap 和主站頁面不一致")
        for lastmod in re.findall(r"<lastmod>([^<]*)</lastmod>", xml):
            self.assertRegex(lastmod, r"^\d{4}-\d{2}-\d{2}$")

    def test_no_cache_or_env_files_tracked(self):
        """整個 repo 都會發佈到 GitHub Pages：快取、瀏覽器暫存與 .env 要被 .gitignore 擋掉，也不能已經在版控裡。"""
        with open(os.path.join(ROOT, ".gitignore"), encoding="utf-8") as f:
            rules = f.read().split()
        for rule in ("__pycache__/", "*.pyc", ".playwright-cli/", ".env", ".env.*"):
            self.assertIn(rule, rules)
        r = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        bad = [f for f in r.stdout.splitlines()
               if "__pycache__/" in f or f.endswith(".pyc")
               or f == ".playwright-cli" or f.startswith(".playwright-cli/") or "/.playwright-cli/" in f
               or re.search(r"(^|/)\.env(\.|$)", f)]
        self.assertEqual(bad, [])

    def test_robots_points_to_sitemap(self):
        with open(os.path.join(ROOT, "robots.txt"), encoding="utf-8") as f:
            self.assertIn("Sitemap: https://silas4336.github.io/sitemap.xml", f.read())

    def test_hidden_sections_are_noindex(self):
        """robots.txt 刻意不擋 math-logic/、neko/、gta6/、preview-*/，所以每個 html 都要自己帶 noindex。"""
        pages = [p for pat in ("math-logic/**/*.html", "neko/**/*.html", "gta6/**/*.html", "preview-*/**/*.html")
                 for p in glob.glob(os.path.join(ROOT, pat), recursive=True)]
        self.assertTrue(pages)
        bad = []
        for p in pages:
            with open(p, encoding="utf-8") as f:
                if not re.search(r'<meta name="robots" content="noindex', f.read()):
                    bad.append(os.path.relpath(p, ROOT))
        self.assertEqual(bad, [], "缺少 noindex 的頁面")

    def test_no_preview_leftovers(self):
        """移除 preview-* 設計預覽頁後，不該殘留目錄或任何公開頁面的斷鏈引用。"""
        self.assertEqual(glob.glob(os.path.join(ROOT, "preview-*")), [])
        for rel in ("sitemap.xml", "robots.txt"):
            with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
                self.assertNotIn("preview-", f.read(), rel)
        for p in main_pages():
            with open(p, encoding="utf-8") as f:
                self.assertNotIn("preview-", f.read(), os.path.relpath(p, ROOT))

    def test_seo_meta_anchors_and_lightbox_a11y(self):
        """主站 12 頁 SEO/OG/canonical/hreflang 完整一致、站內錨點有效、作品頁燈箱是有名字的原生 dialog（焦點鎖定由瀏覽器負責）。"""
        class PageCheck(HTMLParser):
            def __init__(self):
                super().__init__()
                self.metas, self.links, self.anchors, self.ids = {}, [], [], set()
                self.lb_attrs = None

            def handle_starttag(self, tag, attrs):
                a = dict(attrs)
                if a.get("id"):
                    self.ids.add(a["id"])
                if a.get("id") == "lb":
                    self.lb_attrs = {**a, "tag": tag}
                if tag == "meta":
                    k = a.get("name") or a.get("property")
                    if k:
                        self.metas[k] = a.get("content", "")
                elif tag == "link":
                    self.links.append(a)
                elif tag == "a" and a.get("href"):
                    self.anchors.append(a["href"])

        parsed = {}
        for p in main_pages():
            rel = os.path.relpath(p, ROOT).replace("\\", "/")
            pc = PageCheck()
            with open(p, encoding="utf-8") as f:
                raw = f.read()
            pc.feed(raw)
            parsed[rel] = (pc, raw)

        for rel, (pc, raw) in parsed.items():
            expected = "https://silas4336.github.io/" + ("" if rel == "index.html" else "en/" if rel == "en/index.html" else rel)
            canon = [l.get("href") for l in pc.links if l.get("rel") == "canonical"]
            self.assertEqual(canon, [expected], rel + " canonical 不符")
            hreflangs = {l.get("hreflang"): l.get("href") for l in pc.links if l.get("rel") == "alternate"}
            self.assertEqual(set(hreflangs.keys()), {"zh-Hant", "en", "x-default"}, rel + " hreflang 不完整")
            for req in ("description", "og:title", "og:description", "og:image", "og:url", "twitter:card"):
                self.assertTrue(pc.metas.get(req, "").strip(), f"{rel} 缺少 {req}")
            self.assertEqual(pc.metas["og:url"], expected, rel + " og:url 不符")
            self.assertEqual(pc.metas.get("og:locale"), "en_US" if rel.startswith("en/") else "zh_TW", rel + " og:locale")
            for req in ("og:image:alt", "twitter:image:alt"):
                self.assertIn("Silas Chen", pc.metas.get(req, ""), f"{rel} 缺少 {req}")
                self.assertEqual(bool(re.search(r"[一-鿿]", pc.metas[req])), not rel.startswith("en/"), f"{rel} {req} 語言不對")
            og_img = pc.metas["og:image"]
            if og_img.startswith("https://silas4336.github.io/"):
                self.assertTrue(os.path.exists(os.path.join(ROOT, og_img[len("https://silas4336.github.io/"):])), rel + " og:image 檔案不存在")
            if "work-" in rel:
                self.assertIsNotNone(pc.lb_attrs, rel + " 缺少 #lb")
                self.assertEqual(pc.lb_attrs["tag"], "dialog", rel + " #lb 要用原生 dialog")
                self.assertTrue(pc.lb_attrs.get("aria-label"), rel + " #lb 沒有名字")
                self.assertRegex(raw, r'<script src="(\.\./)?site\.js" defer>', rel + " 沒有載入 site.js")
            for href in pc.anchors:
                if "#" not in href or re.match(r"^(https?:|mailto:|tel:|//)", href):
                    continue
                path_part, frag = href.split("#", 1)
                if not frag:
                    continue
                target = rel if not path_part else os.path.normpath(os.path.join(os.path.dirname(rel), path_part)).replace("\\", "/")
                self.assertIn(target, parsed, f"{rel} 錨點目標不存在：{href}")
                self.assertIn(frag, parsed[target][0].ids, f"{rel} 找不到錨點 #{frag} 於 {target}")


def load_gta6_data():
    with open(os.path.join(ROOT, "gta6", "data.js"), encoding="utf-8") as f:
        text = f.read()
    return json.loads(text[text.index("{"):text.rindex("}") + 1])


def load_gta6_codex():
    with open(os.path.join(ROOT, "gta6", "codex.js"), encoding="utf-8") as f:
        text = f.read()
    return json.loads(text[text.index("{"):text.rindex("}") + 1])


def load_gta6_extras():
    with open(os.path.join(ROOT, "gta6", "extras.js"), encoding="utf-8") as f:
        text = f.read()
    return json.loads(text[text.index("{"):text.rindex("}") + 1])


class LinkAndStructuredDataTest(unittest.TestCase):
    """2026-12-10 第三輪：主站另開分頁的連結都要 noopener noreferrer；中英首頁有可解析的 Person 結構化資料。"""

    def test_blank_target_links_have_noopener_noreferrer(self):
        bad = []
        for p in main_pages():
            with open(p, encoding="utf-8") as f:
                for tag in re.findall(r"<a\b[^>]*>", f.read()):
                    if re.search(r'target="_blank"', tag):
                        rel = (re.search(r'rel="([^"]*)"', tag) or [None, ""])[1].split()
                        if not {"noopener", "noreferrer"} <= set(rel):
                            bad.append(os.path.relpath(p, ROOT) + " " + tag[:80])
        self.assertEqual(bad, [])

    def test_home_pages_have_person_json_ld_matching_canonical(self):
        for rel in ("index.html", "en/index.html"):
            with self.subTest(page=rel):
                with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
                    raw = f.read()
                blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', raw, re.S)
                self.assertEqual(len(blocks), 1)
                data = json.loads(blocks[0])
                self.assertEqual(data["@type"], "Person")
                canonical = re.search(r'<link rel="canonical" href="([^"]+)"', raw)[1]
                self.assertEqual(data["url"], canonical)
                self.assertIn("https://github.com/silas4336", data["sameAs"])
                linkedin = set(re.findall(r'href="(https://www\.linkedin\.com/[^"]+)"', raw))
                self.assertEqual(linkedin, {u for u in data["sameAs"] if "linkedin.com" in u}, "sameAs 要和頁面上的 LinkedIn 連結一致")
                self.assertIn("Silas Chen", (data["name"], data["alternateName"]))


class HomeNavTest(unittest.TestCase):
    def test_home_nav_scrolls_in_place(self):
        """首頁網址是 / 與 /en/，導覽列寫 index.html#work 會變成另一個網址而整頁重新載入"""
        for rel in ("index.html", "en/index.html"):
            with self.subTest(page=rel), open(os.path.join(ROOT, rel), encoding="utf-8") as f:
                nav = re.search(r"<nav\b.*?</nav>", f.read(), re.S)[0]
                self.assertEqual([h for h in re.findall(r'href="([^"]+)"', nav) if "#" in h], ["#work", "#side", "#experience"])


class A11yTest(unittest.TestCase):
    """2026-12-09：主站 12 頁要有 <main id="main"> 地標與「跳到主要內容」連結；手機觸控目標至少 44px"""

    def test_main_landmark_and_skip_link(self):
        for path in main_pages():
            rel = os.path.relpath(path, ROOT)
            with open(path, encoding="utf-8") as f:
                src = f.read()
            with self.subTest(page=rel):
                self.assertEqual(src.count('<main class="wrap" id="main" tabindex="-1">'), 1, "缺少 <main> 地標")
                self.assertEqual(src.count("</main>"), 1)
                self.assertLess(src.index('<main class="wrap" id="main" tabindex="-1">'), src.index("</main>"))
                self.assertLess(src.index("</main>"), src.index("<footer>"), "</main> 要在 footer 前面")
                body = src[src.index("<body>") + len("<body>"):].lstrip()
                self.assertTrue(body.startswith('<a class="skip" href="#main">'), "跳過連結要是 body 第一個元素")
                label = "Skip to content" if rel.startswith("en") else "跳到主要內容"
                self.assertIn(f'<a class="skip" href="#main">{label}</a>', src)

    def test_language_link_has_full_accessible_name(self):
        """語言鈕畫面上只有「EN」「中」，螢幕閱讀器要念得出是哪個語言版本"""
        for p in main_pages():
            rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
            with self.subTest(page=rel), open(p, encoding="utf-8") as f:
                tag = re.search(r"<a\b[^>]*\bhreflang=[^>]*>", f.read())[0]
                self.assertIn('aria-label="中文版"' if rel.startswith("en/") else 'aria-label="English version"', tag)

    def test_lightbox_close_button_visible_on_white_screenshot(self):
        """寬截圖會延伸到關閉鈕底下；白色叉叉要有夠深的底，疊在純白圖上對比仍 ≥ 4.5"""
        with open(os.path.join(ROOT, "style.css"), encoding="utf-8") as f:
            rule = re.search(r"\.lb-x\{([^}]*)\}", f.read())[1]
        bg = re.search(r"background:rgba\(0,0,0,([\d.]+)\)", rule)
        self.assertIsNotNone(bg, "關閉鈕沒有深色底")
        self.assertNotIn("opacity", rule)
        v = 1 - float(bg[1])  # 疊在白色上的灰階值
        lum = v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
        self.assertGreaterEqual(1.05 / (lum + .05), 4.5)

    def test_css_skip_link_and_touch_targets(self):
        with open(os.path.join(ROOT, "style.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertRegex(css, r"\.skip\{[^}]*position:absolute")
        self.assertRegex(css, r"\.skip:focus\{[^}]*(top|left):")
        coarse = re.search(r"@media screen and \(pointer:coarse\)\{(.*?)\n\}", css, re.S)
        self.assertIsNotNone(coarse, "缺少觸控裝置的點擊範圍規則")
        rules = coarse.group(1)
        self.assertRegex(rules, r"\.top nav a,\.top \.icon-btn,\.brand\{[^}]*min-height:44px")
        self.assertRegex(rules, r"\.top nav a,\.top \.icon-btn\{[^}]*min-width:44px")
        self.assertIn("::after", rules)


class MotionHeadlessTest(unittest.TestCase):
    """2026-12-10：真的開無頭 Chrome／Edge（scripts/motion_probe.mjs，零依賴、不連網）量主站 12 頁：
    系統開「減少動態效果」時全頁（含 ::before／::after）沒有轉場與動畫、不平滑捲動；沒開時維持原本效果；
    實按 Tab 第一個焦點是跳過連結且有焦點框；觸控 320／360px 的頂部列、Tab 巡檢、跳過連結與燈箱。需要 node 與本機 Chrome／Edge（或 CHROME_PATH）。"""

    @classmethod
    def setUpClass(cls):
        rels = [os.path.relpath(p, ROOT).replace(os.sep, "/") for p in main_pages()]
        r = subprocess.run(["node", os.path.join(HERE, "motion_probe.mjs"), *rels], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", timeout=300)
        if r.returncode != 0:
            raise AssertionError(f"motion_probe.mjs 失敗（{r.returncode}）：{r.stderr.strip()}")
        cls.rels, cls.data = rels, json.loads(r.stdout)

    def test_all_pages_measured(self):
        self.assertEqual(sorted(self.data), sorted(self.rels))
        self.assertEqual(len(self.rels), 12)

    def test_reduced_motion_disables_transitions_animations_and_smooth_scroll(self):
        for rel in self.rels:
            r = self.data[rel]["reduce"]
            with self.subTest(page=rel):
                self.assertTrue(r["mq"], "沒吃到模擬的減少動態效果")
                self.assertLessEqual(r["tr"], 0.001, f"{r['trAt']} 仍有 {r['tr']}s 轉場")
                self.assertLessEqual(r["an"], 0.001, f"{r['anAt']} 仍有 {r['an']}s 動畫")
                self.assertEqual(r["scroll"], "auto")
                self.assertEqual(r["errors"], [])

    def test_without_preference_motion_is_kept(self):
        """確認上一項不是量不到：沒開減少動態效果時每頁都量得到轉場，且維持平滑捲動"""
        for rel in self.rels:
            r = self.data[rel]["no-preference"]
            with self.subTest(page=rel):
                self.assertFalse(r["mq"])
                self.assertGreaterEqual(r["tr"], 0.1)
                self.assertEqual(r["scroll"], "smooth")
                self.assertEqual(r["errors"], [])

    def test_first_tab_focuses_skip_link_with_visible_outline(self):
        for rel in self.rels:
            for motion in ("reduce", "no-preference"):
                f = self.data[rel][motion]["focus"]
                with self.subTest(page=rel, motion=motion):
                    self.assertIsNotNone(f, "按 Tab 沒有元素拿到焦點")
                    self.assertEqual(f["cls"], "skip")
                    self.assertTrue(f["fv"])
                    self.assertEqual(f["outline"], "solid")
                    self.assertGreaterEqual(float(f["width"].rstrip("px")), 2)

    def test_top_bar_fits_narrow_phones_with_44px_buttons(self):
        """英文導覽列較長，320px 曾經左右各超出 15px、「中」「EN」鈕只有 35～40px 寬"""
        for rel in self.rels:
            for width, nav in self.data[rel]["touch"]["nav"].items():
                with self.subTest(page=rel, width=width):
                    self.assertTrue(nav["coarse"], "沒吃到模擬的觸控裝置")
                    self.assertEqual(nav["vw"], int(width))
                    self.assertLessEqual(nav["overflow"], nav["vw"], "整頁出現橫向捲動")
                    self.assertGreaterEqual(nav["left"], 0)
                    self.assertLessEqual(nav["right"], nav["vw"])
                    self.assertGreaterEqual(len(nav["items"]), 5)
                    for it in nav["items"]:
                        self.assertGreaterEqual(round(it["w"], 1), 44, it)
                        self.assertGreaterEqual(round(it["h"], 1), 44, it)
                        self.assertGreaterEqual(it["l"], nav["left"], it)
                        self.assertLessEqual(it["r"], nav["right"], it)

    def test_tab_stops_are_not_hidden_behind_top_bar(self):
        """往回走（Shift+Tab）時元素停在畫面上緣，最容易被黏著的頂部列蓋住"""
        for rel in self.rels:
            t = self.data[rel]["touch"]
            with self.subTest(page=rel):
                self.assertGreaterEqual(len(t["stops"]), 8)
                self.assertLess(len(t["stops"]), 80, "Tab 走不完整頁")
                self.assertEqual([s for s in t["stops"] if s["covered"]], [])
                self.assertGreaterEqual(len(t["stopsBack"]), 8)
                self.assertEqual([s for s in t["stopsBack"] if s["covered"]], [])
                self.assertEqual(t["errors"], [])

    def test_skip_link_moves_focus_into_main(self):
        for rel in self.rels:
            with self.subTest(page=rel):
                self.assertEqual(self.data[rel]["touch"]["skipTo"], "main")
                self.assertTrue(self.data[rel]["touch"]["nextInMain"])

    def test_lightbox_keyboard_and_close_button(self):
        boxes = {rel: self.data[rel]["touch"]["lightbox"] for rel in self.rels}
        self.assertEqual(sum(b is not None for b in boxes.values()), 10)
        for rel, b in boxes.items():
            if b is None:
                continue
            with self.subTest(page=rel):
                for k in ("open", "onClose", "trapped", "closed", "restored"):
                    self.assertTrue(b[k], k)
                self.assertGreaterEqual(min(b["w"], b["h"]), 44)
                self.assertEqual((b["outline"], b["width"], b["color"]), ("solid", "2px", "rgb(255, 255, 255)"))


class InteractionHeadlessTest(unittest.TestCase):
    """2026-12-11：開無頭 Chrome／Edge（scripts/interaction_probe.mjs）實按 Tab 走完主站 12 頁、比對語系文字、
    解析 JSON-LD，並在 gta6 搜尋與篩選欄位貼入近 5000 字含 HTML 的字串。需要 node 與本機 Chrome／Edge（或 CHROME_PATH）。"""

    @classmethod
    def setUpClass(cls):
        rels = [os.path.relpath(p, ROOT).replace(os.sep, "/") for p in main_pages()]
        r = subprocess.run(["node", os.path.join(HERE, "interaction_probe.mjs"), *rels, "gta6"], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", timeout=300)
        if r.returncode != 0:
            raise AssertionError(f"interaction_probe.mjs 失敗（{r.returncode}）：{r.stderr.strip()}")
        cls.rels, cls.data = rels, json.loads(r.stdout)

    def test_tab_visits_every_control_in_dom_order_with_visible_outline(self):
        self.assertEqual(sorted(self.data["pages"]), sorted(self.rels))
        for rel, r in self.data["pages"].items():
            with self.subTest(page=rel):
                self.assertGreater(r["tab"]["count"], 5)
                self.assertEqual([s["i"] for s in r["stops"]], list(range(r["tab"]["count"])))
                self.assertEqual(r["tab"]["positive"], [], "不要用正的 tabindex")
                self.assertTrue(r["tab"]["skipTarget"])
                self.assertEqual(r["back"], r["tab"]["count"] - 2, "Shift+Tab 要回到前一個")
                for s in r["stops"]:
                    self.assertTrue(s["fv"] and s["outline"] == "solid" and s["width"] >= 2, f"{s['at']} 焦點框不明顯：{s}")
                self.assertEqual(r["errors"], [])

    def test_texts_match_page_language_and_json_ld_parses(self):
        for rel, r in self.data["pages"].items():
            t = r["texts"]
            with self.subTest(page=rel):
                en = rel.startswith("en/")
                self.assertEqual(t["lang"], "en" if en else "zh-Hant")
                self.assertTrue(t["title"].strip())
                self.assertIsNot(r.get("lightboxOpen"), False, "燈箱按 Enter 沒打開")
                for a in t["attrs"]:
                    if a["attr"] != "alt":
                        self.assertTrue(a["value"].strip(), f"空的 {a['attr']}（{a['tag']}）")
                    if en and a["lang"] == "en":
                        self.assertNotRegex(a["value"], r"[一-鿿]", f"英文頁的 {a['attr']} 還有中文")
                for ld in t["ld"]:
                    self.assertTrue(ld["ok"], ld.get("error"))
                    self.assertEqual(ld["context"], "https://schema.org")
                    self.assertTrue(ld["type"])

    def test_language_switch_keeps_section_and_works_without_js(self):
        """切換語言要停在同一段（中英頁 id 相同），頁首不帶 hash；沒有 JS 時是一般連結"""
        for rel, r in self.data["pages"].items():
            en = rel.startswith("en/")
            path = "/" + (rel[3:] if en else "en/" + rel).replace("index.html", "")
            lang = r["langSwitch"]
            with self.subTest(page=rel):
                self.assertEqual(lang["ids"], self.data["pages"][rel[3:] if en else "en/" + rel]["langSwitch"]["ids"], "中英頁段落 id 不同")
                self.assertEqual((lang["top"]["path"], lang["top"]["hash"]), (path, ""))
                for sec, got in lang["byHash"].items():
                    self.assertEqual((got["path"], got["hash"], got["visible"]), (path, "#" + sec, True))
                if lang["scrolled"]:
                    self.assertEqual(lang["scrolled"]["hash"], "#" + lang["ids"][-1], "捲到別段後還帶著舊的 hash")
                self.assertTrue(lang["noJsHref"].endswith(path), lang["noJsHref"])

    def test_language_switch_on_portrait_tablet_stays_on_section(self):
        """768×1024 看得到短段落和下一段的開頭，切換語言仍要停在點的那一段，不能每切一次就往下跳一段"""
        for rel, r in self.data["pages"].items():
            tablet = r["langSwitch"]["tablet"]
            with self.subTest(page=rel):
                self.assertEqual({sec: got["hash"] for sec, got in tablet.items()}, {sec: "#" + sec for sec in r["langSwitch"]["ids"]})

    def test_language_switch_after_scrolling_back_up(self):
        """點過第二段又往上捲回第一段，切換語言要到第一段（或頁首），不是網址上那段"""
        for rel, r in self.data["pages"].items():
            lang = r["langSwitch"]
            if len(lang["ids"]) > 1:
                with self.subTest(page=rel):
                    self.assertIn(lang["scrolledUp"]["hash"], ("", "#" + lang["ids"][0]))

    def test_every_work_page_section_can_be_linked(self):
        """語言鈕靠段落 id 停在同一段；作品頁有段落沒寫 id，切換語言就會跳回頁首"""
        for p in main_pages():
            rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
            if "work-" in rel:
                with self.subTest(page=rel), open(p, encoding="utf-8") as f:
                    self.assertEqual(re.findall(r"<section(?![^>]*\bid=)[^>]*>", f.read()), [])

    def test_theme_follows_choice_made_on_another_page_or_tab(self):
        for rel, r in self.data["pages"].items():
            t = r["theme"]
            with self.subTest(page=rel):
                self.assertEqual(t["path"], "/" + rel)
                self.assertTrue(t["back"]["alive"], "沒有走到 bfcache 還原，這項等於沒測")
                self.assertNotEqual(t["before"]["theme"], t["set"]["theme"])
                self.assertEqual((t["back"]["theme"], t["back"]["icon"]), (t["set"]["theme"], t["set"]["icon"]), "按上一頁後還是舊主題")
                self.assertEqual((t["otherTab"]["theme"], t["otherTab"]["icon"]), (t["before"]["theme"], t["before"]["icon"]), "別的分頁換主題沒跟上")

    def test_theme_color_matches_page_background(self):
        """手機瀏覽器網址列的顏色要跟著頁面底色，淺色主題不能還是黑的"""
        for rel, r in self.data["pages"].items():
            for step in ("before", "set", "back", "otherTab"):
                with self.subTest(page=rel, step=step):
                    s = r["theme"][step]
                    self.assertEqual("rgb({}, {}, {})".format(*bytes.fromhex(s["color"][1:])), s["bg"])

    def test_holding_enter_does_not_flicker_lightbox(self):
        held = {rel: r["hold"] for rel, r in self.data["pages"].items() if r["hold"]}
        self.assertEqual(len(held), 10)
        for rel, h in held.items():
            with self.subTest(page=rel):
                self.assertEqual(h["open"], [True] * 5)
                self.assertEqual(h["close"], [False] * 5)

    def test_opening_lightbox_does_not_shift_page_sideways(self):
        """桌機開燈箱會藏起捲軸，頁面變寬，背景內容不可跟著往右移"""
        moved = {rel: r["shift"] for rel, r in self.data["pages"].items() if r["shift"]}
        self.assertEqual(len(moved), 10)
        for rel, s in moved.items():
            with self.subTest(page=rel):
                self.assertGreater(s["before"]["bar"], 0, "這個瀏覽器沒有佔寬度的捲軸，這項等於沒測")
                self.assertEqual([s[k]["open"] for k in ("before", "open", "closed")], [False, True, False])
                self.assertEqual({s[k]["x"] for k in ("before", "open", "closed")}, {s["before"]["x"]})

    def test_closing_lightbox_keeps_scroll_position(self):
        """點只露出一半的截圖，關掉燈箱後要停在原本的位置，不可為了對焦把頁面捲走"""
        for rel, r in self.data["pages"].items():
            if r["shift"]:
                with self.subTest(page=rel):
                    self.assertGreater(r["shift"]["before"]["y"], 0)
                    self.assertEqual(r["shift"]["closed"]["y"], r["shift"]["before"]["y"])

    def test_without_js_no_control_pretends_to_work(self):
        for rel, r in self.data["pages"].items():
            with self.subTest(page=rel):
                self.assertEqual(r["langSwitch"]["noJsDead"], {"toggle": "none", "zoom": 0})

    def test_print_hides_floating_nav_and_uses_light_colors(self):
        for rel, r in self.data["pages"].items():
            with self.subTest(page=rel):
                self.assertEqual(r["print"], {"theme": "dark", "bg": "rgb(255, 255, 255)", "ink": "rgb(0, 0, 0)", "floating": []})

    def test_nav_text_readable_over_any_screenshot(self):
        for page, r in self.data["pages"].items():
            with self.subTest(page=page):
                self.assertEqual(len(r["navContrast"]), 4)
                self.assertGreaterEqual(min(r["navContrast"].values()), 4.5, r["navContrast"])

    def test_large_browser_font_keeps_nav_on_screen(self):
        for page, r in self.data["pages"].items():
            with self.subTest(page=page):
                b = r["bigText"]
                self.assertEqual((b["body"], b["big"]), (16, 32), "內文要跟著瀏覽器字級變大")
                self.assertEqual(b["off"], [], "頂部列有按鈕跑出畫面")
                self.assertLessEqual(b["bar"], .35, "頂部列佔掉太多畫面")
                self.assertLessEqual(b["scrollW"], b["vw"])
                self.assertGreaterEqual(b["gap"], 0, "頁尾被頂部列蓋住")
                self.assertLessEqual(b["skip"], 0, "還沒按 Tab，跳過連結就在頁首露出一截")

    def test_cropped_screenshots_show_content(self):
        self.assertTrue(self.data["pages"]["index.html"]["crops"] and self.data["pages"]["work-crm.html"]["crops"])
        for page, r in self.data["pages"].items():
            for name, rows in r["crops"].items():
                with self.subTest(page=page, image=name):
                    self.assertGreaterEqual(rows, 15, "縮圖露出來的那一塊幾乎是空白")

    def test_lightbox_really_enlarges_on_phones(self):
        """手機點開截圖要比頁面上的大（裁切顯示的除外，那是為了看全圖）；直放與摺疊機展開時關閉鈕不蓋住圖"""
        seen = 0
        for rel, r in self.data["pages"].items():
            for way, shots in r["zoom"].items():
                for s in shots:
                    seen += 1
                    with self.subTest(page=rel, way=way, src=s["src"]):
                        if not s["cropped"]:
                            self.assertGreater(s["big"], s["page"])
                        if way != "landscape":
                            self.assertFalse(s["covered"], "關閉鈕蓋住截圖")
        self.assertEqual(seen, 132)

    def test_page_shows_while_external_hosts_are_stuck(self):
        """外部主機連不上或很慢時，內容照樣畫出來、主題鈕能按；主站改用系統字型後不該再等任何外部樣式"""
        for rel, r in self.data["pages"].items():
            with self.subTest(page=rel):
                self.assertEqual(r["stuckFonts"], {"painted": True, "toggled": True, "sheets": 0, "applied": False})

    def test_page_shows_while_external_hosts_are_stuck_without_js(self):
        """關掉 JavaScript 又連不上外部主機：內容照樣先出現"""
        for rel, r in self.data["pages"].items():
            with self.subTest(page=rel):
                f = r["stuckFontsNoJs"]
                self.assertEqual((f["painted"], f["sheets"]), (True, 0), f)

    def test_top_bar_does_not_cover_text_when_zoomed(self):
        """1280×720 放大到 400% 只剩 320×180、200% 剩 640×360：頂部列留在頁首，往下讀時不黏在內文上"""
        for rel, r in self.data["pages"].items():
            with self.subTest(page=rel):
                z = r["browserZoom"]
                self.assertTrue(z["200"]["fits"] and z["400"]["fits"], z)
                for zoom in ("200", "400"):
                    self.assertFalse(z[zoom]["covers"], "頂部列壓在頁首內容上")
                    self.assertGreater(z[zoom]["top"], 0)
                    self.assertEqual(z[zoom]["reading"], 0)

    def test_lightbox_alt_text_readable_when_image_fails(self):
        """截圖載不到時燈箱只剩替代文字，兩種主題都要看得清楚"""
        shots = {rel: r["brokenShot"] for rel, r in self.data["pages"].items() if r["brokenShot"]}
        self.assertEqual(len(shots), 10)
        for rel, r in shots.items():
            for theme in ("dark", "light"):
                with self.subTest(page=rel, theme=theme):
                    self.assertTrue(r[theme]["shown"], r)
                    self.assertGreaterEqual(r[theme]["contrast"], 4.5)

    def test_gta6_shows_while_font_host_is_stuck(self):
        f = self.data["gta6Fonts"]
        self.assertEqual((f["painted"], f["sheets"], f["applied"]), (True, 1, True))

    def test_screen_reader_stays_inside_open_lightbox(self):
        """燈箱開著時背景要退出無障礙樹，關掉後恢復"""
        trees = {rel: r["lightboxTree"] for rel, r in self.data["pages"].items() if r["lightboxTree"]}
        self.assertEqual(len(trees), 10)
        for rel, t in trees.items():
            with self.subTest(page=rel):
                self.assertEqual(t["open"], ["button Close" if rel.startswith("en/") else "button 關閉"])
                self.assertGreater(len(t["before"]), 5)
                self.assertEqual(t["closed"], t["before"])
                self.assertTrue(t["focusBack"])

    def test_gta6_back_closes_enlarged_screenshot(self):
        """放大截圖時按上一頁：燈箱跟著關掉，不蓋在換掉的頁面上"""
        b = self.data["gta6Back"]
        self.assertEqual((b["open"]["lb"], b["open"]["lock"]), (1, True), b)
        self.assertNotEqual(b["back"]["hash"], b["open"]["hash"])
        self.assertEqual((b["back"]["lb"], b["back"]["lock"]), (0, False), b)

    def test_gta6_layers_keep_keyboard_focus_inside(self):
        """鍵盤開啟彈出層：焦點進去、Tab 不跑到背後那頁、左右鍵不換背後的關卡，Esc 關掉後焦點回到開啟它的按鈕"""
        layers = self.data["gta6Layers"]
        self.assertEqual(len(layers), 5)
        for name, r in layers.items():
            with self.subTest(layer=name):
                self.assertTrue(r["focusable"], "鍵盤到不了")
                self.assertEqual(r["start"], "in")
                self.assertNotIn("out", r["stops"])  # body＝走出網頁到瀏覽器自己的按鈕，正常
                self.assertIn("in", r["stops"])
                self.assertTrue(r["still"])
                self.assertEqual((r["end"], r["back"], r["inert"]), ("closed", True, 0))

    def test_gta6_small_text_readable_in_every_theme(self):
        """gta6 的標籤、按鈕等小字在深色、淺色、跟著系統的淺色下對比都要夠"""
        themes = self.data["gta6Contrast"]
        self.assertEqual(len(themes), 3)
        for theme, routes in themes.items():
            for route, r in routes.items():
                with self.subTest(theme=theme, route=route):
                    self.assertGreater(r["measured"], 10)
                    self.assertEqual(r["low"], {})

    def test_gta6_filter_buttons_announce_which_one_is_selected(self):
        """分類鈕選了哪一個，讀屏要聽得出來（role=tab 沒有 aria-selected 就不會念）"""
        for route, r in self.data["gta6Contrast"]["深色"].items():
            with self.subTest(route=route):
                self.assertEqual(r["mutePicks"], [])

    def test_gta6_scroll_buttons_follow_reduced_motion(self):
        """減少動態效果時按「頂端」直接到頂，不可一路捲過去；沒設定的人照常平滑捲動"""
        g = self.data["gta6Glide"]
        for motion, r in g.items():
            with self.subTest(motion=motion):
                self.assertGreater(r["from"], 1000)
                self.assertEqual(r["end"], 0)
        self.assertEqual(g["reduce"]["soon"], 0)
        self.assertGreater(g["no-preference"]["soon"], 0)

    def test_gta6_keyboard_position_survives_redraw(self):
        """鍵盤按章節鈕、打勾後清單重畫：焦點留在原位，項目被收掉時移到下一項，不掉回頁首"""
        rows = self.data["gta6KeepFocus"]
        self.assertEqual(len(rows), 6)
        for name, r in rows.items():
            with self.subTest(action=name):
                self.assertEqual(r["to"].removeprefix("取消完成：").removeprefix("標記完成："),
                                 (r["third"] if r["gone"] else r["from"]).removeprefix("標記完成："))

    def test_gta6_search_fields_cap_and_escape_pasted_text(self):
        g = self.data["gta6"]
        self.assertEqual(len(g), 7)
        for route, r in g.items():
            with self.subTest(route=route):
                self.assertIsNotNone(r, "找不到搜尋欄位")
                self.assertTrue(r["label"])
                self.assertEqual((r["max"], r["valueLen"]), (100, 100))
                self.assertIsNone(r["xss"])
                self.assertEqual((r["injectedImg"], r["injectedB"]), (0, 0))
                self.assertTrue(r["still"])
                self.assertLessEqual(r["scrollW"], r["vw"], "版面被撐破")
                self.assertEqual(r["errors"], [])


class ProbeServerPortTest(unittest.TestCase):
    """2026-12-26：ServiceWorkerHeadlessTest 偶爾整組 ERROR（caches is not defined）。系統配的隨機埠剛好是瀏覽器拒連的埠
    （5060、6000…），測試頁開不成，停在瀏覽器的錯誤頁。"""

    def test_probe_server_skips_ports_browsers_refuse(self):
        script = """
          const { listenOnUsablePort, BLOCKED_PORTS } = await import(process.argv[1]);
          const wrong = []; // 名單要和 Node 內建 fetch（同一份規格）實際拒連的一致；拒連的埠不會真的連線
          for (const p of [...BLOCKED_PORTS]) { const why = await fetch(`http://127.0.0.1:${p}/`).then(() => '', e => e.cause?.message); if (why !== 'bad port') wrong.push([p, why]); }
          const free = [...BLOCKED_PORTS], tried = [];
          const next = () => { const p = tried.length < 3 ? free[free.length - 1 - tried.length] : 0; tried.push(p); return p; };
          const server = await listenOnUsablePort((req, res) => res.end('ok'), next);
          const { port } = server.address();
          console.log(JSON.stringify({ wrong, tried: tried.length, blocked: BLOCKED_PORTS.has(port), body: await (await fetch(`http://127.0.0.1:${port}/`)).text() }));
          server.close(); server.closeAllConnections();
        """
        url = "file:///" + os.path.join(HERE, "cdp.mjs").replace(os.sep, "/").lstrip("/")
        r = subprocess.run(["node", "--input-type=module", "-e", script, url], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), {"wrong": [], "tried": 4, "blocked": False, "body": "ok"})


class ServiceWorkerHeadlessTest(unittest.TestCase):
    """2026-12-22：gta6/、neko/ 與 xmas-play-2026/ 同一個 origin，caches 共用。真的在無頭瀏覽器安裝兩支 sw.js
    （scripts/sw_probe.mjs），activate 只能清自己的舊快取，不能動別的 App；斷線後兩個 App 都要開得起來。"""

    @classmethod
    def setUpClass(cls):
        r = subprocess.run(["node", os.path.join(HERE, "sw_probe.mjs")], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", timeout=120)
        if r.returncode != 0:
            raise AssertionError(f"sw_probe.mjs 失敗（{r.returncode}）：{r.stderr.strip()}")
        cls.data = json.loads(r.stdout)
        cls.cache = {}
        for app in ("gta6", "neko"):
            with open(os.path.join(ROOT, app, "sw.js"), encoding="utf-8") as f:
                cls.cache[app] = re.search(r'const CACHE = "([^"]+)"', f.read())[1]

    def test_activate_removes_only_own_old_caches(self):
        self.assertEqual(self.data["afterGta6"], sorted(
            [self.cache["gta6"], "gta6-images-v2", "neko-app-v1", "neko-app-v4", "xmas-play-v20"]))
        self.assertEqual(self.data["afterNeko"], sorted(
            [self.cache["gta6"], "gta6-images-v2", self.cache["neko"], "xmas-play-v20"]))

    def test_every_app_still_works_offline(self):
        off = self.data["offline"]
        for app, title in (("gta6", "GTA"), ("neko", "貓咪數獨")):
            with self.subTest(app=app):
                self.assertTrue(off[app]["controlled"])
                self.assertIn(title, off[app]["title"])
                self.assertGreater(off[app]["text"], 50)
                self.assertEqual(off[app]["errors"], [])
        self.assertEqual(off["xmas"], "xmas-play-v20")

    def test_server_error_page_never_replaces_cached_app(self):
        """GitHub Pages 暫時回 503 時，裝過的 App 要用快取開，不能整頁變成錯誤頁"""
        self.assertIn("GTA", self.data["serverError"]["gta6"])
        self.assertIn("貓咪數獨", self.data["serverError"]["neko"])

    def test_gta6_screenshot_recovers_after_image_host_error(self):
        """圖床出錯時存到的錯誤頁不能一直占著：圖床恢復後自己補回來，之後離線也看得到"""
        img = self.data["images"]
        self.assertEqual((img["down"], img["recovered"], img["fromCache"]), ("失敗", "看得到", "看得到"), img)
        self.assertEqual([k for k in img["keys"] if "?" in k], [])


class Gta6HeadlessTest(unittest.TestCase):
    """2026-12-26：scripts/gta6_probe.mjs 在無頭瀏覽器裡實測 gta6 的進度儲存、焦點與列印。"""

    @classmethod
    def setUpClass(cls):
        r = subprocess.run(["node", os.path.join(HERE, "gta6_probe.mjs")], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", timeout=120)
        if r.returncode != 0:
            raise AssertionError(f"gta6_probe.mjs 失敗（{r.returncode}）：{r.stderr.strip()}")
        cls.data = json.loads(r.stdout)

    def test_keyboard_focus_stays_on_download_and_retry(self):
        """按「離線截圖」時與下載完，焦點都留在鈕上；圖片重試後焦點留在那張圖（失敗是重試鈕，成功是圖）"""
        f = self.data["focus"]
        self.assertTrue(f["found"], "沒有出現重試鈕")
        self.assertIn("下載中", f["busy"]["text"])
        self.assertTrue(f["busy"]["here"])
        self.assertTrue(f["download"]["here"])
        self.assertEqual(f["retryFails"], {"inside": True, "label": "圖片載入失敗，點一下重試"})
        self.assertEqual(f["retryWorks"], {"inside": True, "label": "放大任務流程截圖"})


    def test_damaged_storage_still_opens(self):
        """儲存的進度被改壞（null、數字、物件、清單裡混了別的、不是 JSON）：攻略照樣開得起來"""
        rows = self.data["badData"]
        self.assertEqual(len(rows), 5)
        for name, r in rows.items():
            with self.subTest(data=name):
                self.assertEqual(r["errors"], [])
                self.assertGreater(r["text"], 500)


    def test_broken_backup_code_keeps_current_progress(self):
        """備份碼壞掉（某一項型別不對）：說無效，原本的進度原封不動"""
        r = self.data["restore"]
        self.assertEqual((r["before"], len(r["tries"])), ("1", 3))
        for name, t in r["tries"].items():
            with self.subTest(code=name):
                self.assertTrue(t["toast"].startswith("備份碼無效"), t)
                self.assertEqual(t["after"], "1")


    def test_failed_save_is_reported(self):
        """瀏覽器空間滿了或擋住儲存：筆記與打勾都要說存不進去，不能照樣說「已儲存」"""
        f = self.data["full"]
        self.assertEqual(f["saved"], "{}")
        self.assertIn("存不進去", f["memo"])
        self.assertIn("存不進去", f["done"])


    def test_two_tabs_do_not_overwrite_each_other(self):
        """兩個分頁各改各的：任務與筆記都要留著，先開的那頁也看得到另一頁剛勾的"""
        self.assertEqual(self.data["tabs"], {"done": 2, "memos": ["乙頁", "甲頁"], "shownInA": 2})


    def test_print_is_readable_without_floating_bars(self):
        """不管選哪個主題，列印時頂欄、導覽、時間軸不印，白底深字，還沒捲到的區塊也印得出來"""
        rows = self.data["print"]
        self.assertEqual(len(rows), 6)
        for route, r in rows.items():
            with self.subTest(route=route):
                self.assertEqual((r["fixed"], r["invisible"], r["bg"], r["left"]), ([], 0, "rgb(255, 255, 255)", 0))
                self.assertGreater(r["ink"], 10)


    def test_search_summary_shows_and_marks_the_match(self):
        """搜尋「1200」「$1,200」時，每一筆的摘要都看得到那個數字；標亮的字就是搜尋的字，不會偏掉"""
        rows = self.data["search"]
        self.assertEqual(len(rows), 5)
        for q, r in rows.items():
            with self.subTest(q=q):
                self.assertGreater(r["hits"], 0)
                self.assertEqual((r["unmarked"], r["wrong"]), (0, []))


    def test_page_zoom_leaves_room_to_read(self):
        """桌機放大到 200%、400%：頁首的列互不重疊、不蓋住標題、不用左右捲；400% 往下讀時固定的列不可蓋住內文"""
        z = self.data["zoom"]
        for level, r in z.items():
            with self.subTest(zoom=level):
                self.assertEqual((r["apart"], r["titleClear"], r["sideways"]), (True, True, False))
        self.assertLess(z["200%"]["covered"], 0.5)
        self.assertEqual(z["400%"]["covered"], 0)


class Gta6FusionTest(unittest.TestCase):
    """2026-12-28：GTA6 v14 併入無障礙、列印、離線、存檔修正後，兩邊都不能少。scripts/gta6_dom_probe.mjs 把整個 App 跑在
    自寫的迷你 DOM（scripts/mini_dom.mjs、mini_css.mjs），只要 node，不用瀏覽器；畫面與真正的列印仍靠 Gta6HeadlessTest。"""

    @classmethod
    def setUpClass(cls):
        groups = (["paint"], ["search", "sw"], ["pages", "names", "badData", "full", "tabs", "backup", "focus", "retry", "clock", "flamingo"])
        jobs = [subprocess.Popen(["node", os.path.join(HERE, "gta6_dom_probe.mjs"), os.path.join(ROOT, "gta6", "index.html"), *g], cwd=ROOT,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8") for g in groups]
        cls.data = {}
        for job in jobs:
            out, err = job.communicate(timeout=180)
            if job.returncode != 0:
                raise AssertionError(f"gta6_dom_probe.mjs 失敗（{job.returncode}）：{err.strip()}")
            cls.data.update(json.loads(out))

    def test_every_v14_page_shows_all_of_its_data(self):
        """v14 的每一頁都開得起來，畫面上的列數和資料檔的筆數相同，沒有因為合併少掉"""
        rows = dict(self.data["pages"])
        self.assertEqual(rows.pop("errors"), [])
        self.assertEqual(len(rows), 14)
        for name, (shown, total) in rows.items():
            with self.subTest(page=name):
                self.assertEqual(shown, total)

    def test_small_text_readable_in_every_theme_and_on_paper(self):
        """深色、淺色、跟著系統的淺色與列印：含 v14 新頁、已展開的結局、防雷警告、倒數歸零，小字對比都要夠"""
        self.assertEqual(len(self.data["paint"]["contrast"]), 4)
        for theme, r in self.data["paint"]["contrast"].items():
            with self.subTest(theme=theme):
                self.assertGreater(r["measured"], 5000)
                self.assertEqual(r["low"], {})

    def test_nothing_floats_over_text_when_printed_or_at_400_percent(self):
        """v14 新頁印出來沒有固定的列蓋著；1280×720 放大到 400% 時頂欄與五個分頁跟著頁面捲走"""
        for how in ("print", "zoom"):
            self.assertEqual(len(self.data["paint"][how]), 18)
            for route, floating in self.data["paint"][how].items():
                with self.subTest(how=how, route=route):
                    self.assertEqual(floating, [])

    def test_damaged_v14_storage_still_opens(self):
        """進階收集、紅鶴、能力分配、倒數計時的儲存內容被改壞：照樣開得起來，不會冒出 NaN"""
        self.assertEqual(len(self.data["badData"]), 6)
        for name, r in self.data["badData"].items():
            with self.subTest(data=name):
                self.assertEqual(r, {"errors": [], "short": 0, "junk": False})

    def test_failed_save_is_reported_on_v14_pages(self):
        self.assertEqual(len(self.data["full"]), 4)
        for name, toast in self.data["full"].items():
            with self.subTest(page=name):
                self.assertIn("存不進去", toast)

    def test_two_tabs_keep_each_others_v14_progress(self):
        """兩個分頁各勾各的金武／服裝、各加各的紅鶴、各分配各的能力：都要留著"""
        t = self.data["tabs"]
        self.assertEqual((t["exCol"], t["flamingo"], t["stat"], t["shownInA"], t["errors"]), (2, 6, ["j", "l"], 2, []))

    def test_v3_backup_round_trip_and_old_codes(self):
        """v3 備份碼還原後再匯出要一模一樣；v1、v2 照樣能還原；壞掉的碼說無效，原本的進度（含進階收集）不動"""
        b = self.data["backup"]
        self.assertEqual((b["v"], b["toast"], b["same"], b["filled"], b["errors"]), (3, "已還原進度", True, [3, 2, 5, 1, 1], []))
        self.assertLessEqual({"exCol", "flamingo", "statAlloc", "memos", "pcounts", "pos"}, set(b["keys"]))
        self.assertEqual((b["v1"], b["v2"]), (["已還原進度", 1, 2, 3],) * 2)
        self.assertEqual(len(b["tries"]), 4)
        for name, (toast, untouched) in b["tries"].items():
            with self.subTest(code=name):
                self.assertTrue(toast.startswith("備份碼無效"), toast)
                self.assertTrue(untouched)

    def test_v14_buttons_announce_choice_and_purpose(self):
        """分類鈕選了哪一個讀屏要念得出來（role=tab 沒有 aria-selected 就不會念）；「已達成」「+1」這種鈕要說得出是哪一項"""
        names = dict(self.data["names"])
        sim, flm = names.pop("sim"), names.pop("flm")
        self.assertEqual(len(names), 26)
        for route, r in names.items():
            with self.subTest(route=route):
                self.assertEqual(r, {"mute": [], "nameless": []})
        self.assertEqual(len(set(sim)), 4, sim)
        self.assertEqual(flm, ["紅鶴 -1 隻", "紅鶴 +1 隻", "紅鶴 +5 隻"])

    def test_countdown_tells_state_once(self):
        """感情倒數：開始、到期時讀屏念得到，數字每 0.25 秒更新但狀態不重念；離開再回來還在數；時段滑桿念得出幾點"""
        c = self.data["clock"]
        self.assertEqual((c["status"], c["running"], c["rewrites"], c["kept"], c["slider"]), (True, "計時中・離開遊戲或切頁仍持續", 0, True, "2 時"))
        self.assertEqual((c["zero"][0], c["zero"][2]), ("00:00", True))
        self.assertIn("已達 18 分鐘", c["zero"][1])

    def test_keyboard_position_survives_v14_redraws(self):
        """v14 的分類鈕、打勾、模擬器、隱藏獎盃、二段防雷按下去會重畫：焦點留在原位或下一項，不掉回頁首"""
        rows = self.data["focus"]
        self.assertEqual(len(rows), 11)
        for name, r in rows.items():
            with self.subTest(action=name):
                self.assertEqual(r["got"], r["want"])
        self.assertEqual(rows["展開結局"]["rows"], 13)

    def test_other_tab_ticking_keeps_place_on_long_v14_lists(self):
        """正在看很長的載具清單時，另一個分頁打了勾：這頁更新內容，但捲動位置與焦點不動"""
        self.assertEqual(self.data["tabs"]["stay"], {"y": 1200, "focus": True, "redrawn": True})

    def test_v14_search_fields_cap_and_escape_pasted_text(self):
        """電台、金武、特殊載具的欄位也一樣：貼長文只留 100 字、當純文字，網址帶進來的長字串也截斷"""
        fields = self.data["search"]["fields"]
        self.assertEqual(len(fields), 8)
        for route, r in fields.items():
            with self.subTest(route=route):
                self.assertEqual(r, {"max": 100, "len": 100, "label": True, "html": 0, "still": True})

    def test_search_marks_v14_entries_and_never_leaks_endings(self):
        """金武、紅鶴、電台、漏洞的搜尋結果都看得到標亮的字，沒有標偏；13 種結局的內容一律搜不到"""
        s = self.data["search"]
        self.assertEqual((len(s["marks"]), s["errors"]), (8, []))
        for q, r in s["marks"].items():
            with self.subTest(q=q):
                self.assertGreater(r["hits"], 0)
                self.assertEqual((r["unmarked"], r["wrong"]), (0, []))
        self.assertEqual(len(s["spoil"]), 13)
        self.assertEqual({k: n for k, n in s["spoil"].items() if n}, {})

    def test_collection_search_results_open_the_right_tab(self):
        """搜到紅鶴、收藏卡、壁畫，點進去要停在對的分頁（以前一律停在壁畫）"""
        for tab, links in self.data["search"]["tabs"].items():
            with self.subTest(tab=tab):
                self.assertIn("#/collect-hub?t=" + tab, links)
                self.assertLessEqual(set(links), {"#/collect-hub?t=" + t for t in ("1010", "cards", "flm")})

    def test_data_file_failure_can_be_retried(self):
        """extras.js、codex.js 第一次沒抓到（剛好斷線）：說明原因；恢復後再點一次就有，不用重新整理"""
        r = self.data["retry"]
        self.assertIn("載入失敗", r["down"])
        self.assertEqual(r["codexDown"], 0)
        self.assertEqual((r["gate"]["focus"], r["gate"]["text"]), (True, "步驟 2：展開 12+1 結局完整劇情與後記"))
        self.assertIn("請重試", r["gate"]["toast"])
        self.assertEqual((r["gateBack"], r["back"], r["codexBack"]), (13, 220, 55))

    def test_flamingo_count_agrees_on_both_pages(self):
        """總表加 3 隻、收集頁減 2 隻，兩邊都要是 1 隻"""
        self.assertEqual(self.data["flamingo"], {"hubAfterTable": "3 / 125", "hub": "1 / 125", "table": "1/100"})

    def test_service_worker_serves_extras_offline_and_spares_other_apps(self):
        """跑真的 sw.js：只清 gta6 自己的舊快取；伺服器回 503 或斷線時，extras.js 拿得到快取的那份，不是錯誤頁"""
        sw = self.data["sw"]
        with open(os.path.join(ROOT, "gta6", "sw.js"), encoding="utf-8") as f:
            current = re.search(r'const CACHE = "([^"]+)"', f.read())[1]
        self.assertEqual(sw["left"], sorted([current, "gta6-images-v2", "neko-app-v4", "xmas-play-v20"]))
        for net in ("通", "壞", "斷"):
            for name in ("extras.js", "data.js", "index.html"):
                with self.subTest(net=net, file=name):
                    self.assertEqual(sw[net][name], "新的 " + name)


class Gta6DataTest(unittest.TestCase):
    """gta6/data.js 與 gta6/codex.js 是 scripts/build_gta6.py 產生的，頁面直接用它們，結構壞了整頁就空白。"""

    def test_structure_and_unique_ids(self):
        d = load_gta6_data()
        self.assertEqual([c["no"] for c in d["chapters"]], [1, 2, 3, 4, 5])
        ids = [m["id"] for c in d["chapters"] for m in c["missions"]]
        self.assertEqual(len(ids), len(set(ids)), "任務 ID 重複")
        id_set = set(ids)
        types = {"主線", "支線", "搶劫", "陌生人", "可選", "額外"}
        for c in d["chapters"]:
            for m in c["missions"]:
                self.assertIn(m["type"], types, m["id"])
                self.assertTrue(m["name"], m["id"])
                self.assertTrue(m.get("steps") or m.get("blocks"), "任務沒有任何內容：" + m["id"])
                if "see" in m:
                    self.assertIn(m["see"], id_set, "see 指向不存在的任務：" + m["id"])
                for cid in m.get("covers", []):
                    self.assertIn(cid, id_set, "covers 指向不存在的任務：" + m["id"])

    def test_every_oplay_mission_has_steps_and_link(self):
        """第 2～5 章的最後一個任務曾經因為截斷邏輯漏掉連結，這裡確保 oplay 的任務都有逐步文字與原站連結。"""
        d = load_gta6_data()
        oplay = [m for c in d["chapters"] for m in c["missions"] if m["id"].startswith("p-")]
        self.assertGreaterEqual(len(oplay), 130)
        for m in oplay:
            self.assertTrue(m.get("steps"), m["id"])    # 「重點」有幾個任務原站本來就沒寫，不強求
            self.assertTrue(m["url"].startswith("https://oplay.cc/gta6/chapters/"), m["id"])

    def test_inline_markers_are_balanced(self):
        """**粗體** 與 ⟦按鍵⟧ 沒成對，頁面渲染會整段變粗體或按鍵框。"""
        d = load_gta6_data()

        def texts(blocks):
            for b in blocks or []:
                if isinstance(b, str):
                    yield b
                elif isinstance(b, dict):
                    for key in ("ol", "ul"):
                        yield from b.get(key, [])
                    for row in b.get("tb", []):
                        yield from row
                    if "h" in b:
                        yield b["h"]

        bad = []
        for c in d["chapters"]:
            pool = [t for m in c["missions"] for t in list(m.get("keys", [])) + list(texts(m.get("steps")))]
            pool += [x for sec in c["info"] for r in sec["rows"] for x in (r.get("a", ""), r.get("k", ""))] + [c["lead"]]
            for n in d["notes"] if c["no"] == 1 else []:
                pool += list(texts(n["blocks"]))
            for t in pool:
                if t.count("**") % 2 or t.count("⟦") != t.count("⟧"):
                    bad.append(t[:40])
        self.assertEqual(bad, [])

    def test_notes_structure(self):
        d = load_gta6_data()
        self.assertEqual(len(d["notes"]), 40)
        cats = {c["id"] for c in d["noteCats"]}
        slugs = [n["slug"] for n in d["notes"]]
        self.assertEqual(len(slugs), len(set(slugs)))
        for n in d["notes"]:
            self.assertIn(n["cat"], cats)
            self.assertRegex(n["slug"], r"^[a-z0-9-]+$")
            self.assertTrue(n["title"] and n["blocks"], n["slug"])
            self.assertIsInstance(n.get("minCh"), int, n["slug"])
            self.assertIn(n["minCh"], range(0, 7), n["slug"])

    def test_ending_guide_and_secrets_integrity(self):
        """無劇透結局指南不含劇情爆雷關鍵字，且擴充後的特別互動彩蛋、世界彩蛋與圖文截圖節點完整。"""
        d = load_gta6_data()
        c = load_gta6_codex()
        eg = d.get("endingGuide")
        self.assertIsInstance(eg, dict)
        self.assertEqual(len(eg.get("pillars", [])), 3)
        self.assertEqual(len(eg.get("prep", [])), 7)
        self.assertEqual(len(eg.get("routes", [])), 8)
        r_ids = [r["id"] for r in eg["routes"]]
        self.assertEqual(len(r_ids), len(set(r_ids)))
        # 確保無劇透結局指南不會透漏角色生死、角色名劇透或橋／沼澤／監獄橋段
        eg_text = json.dumps(eg, ensure_ascii=False)
        spoiler_re = re.compile(r"門德茲|Méndez|Tomás|Tomas|兒子|坐牢|出獄|監獄|鱷魚|頭骨|(?<!身陷)沼澤|被殺|死亡|槍殺|開槍打死|殉情")
        self.assertIsNone(spoiler_re.search(eg_text), "無劇透結局指南洩漏了劇情劇透詞！")

        secs = d.get("secrets", [])
        self.assertGreaterEqual(len(secs), 16)
        s_ids = [s["id"] for s in secs]
        self.assertEqual(len(s_ids), len(set(s_ids)))
        for s in secs:
            self.assertTrue(s["id"].startswith("sec."), s["id"])
            self.assertIn(s["ch"], (1, 2, 3), s["id"])
            self.assertTrue(s.get("title") and s.get("steps"), s["id"])
            ks = [st["k"] for st in s["steps"]]
            self.assertEqual(len(ks), len(set(ks)), f"{s['id']} 步驟 key 重複")
        vc = next(s for s in secs if s["id"] == "sec.vc2002")
        self.assertEqual(len(vc["steps"]), 14, "2002 Vice City 應含起點＋12 座變電站＋傳送門共 14 步")

        egg_items = [it for g in c.get("eggs", []) for it in g.get("items", [])]
        self.assertGreaterEqual(len(egg_items), 190, "世界彩蛋應已補齊超過 190 則")
        egg_ids = {it["id"] for it in egg_items}
        for req_id in ("egg.vice-city-portal", "egg.satan-hell", "egg.radio-vault", "egg.radio-laperle", "egg.four-horsemen-room", "egg.scarface-chainsaw-motel"):
            self.assertIn(req_id, egg_ids)

        img_nodes = sum(
            1 for ch in d["chapters"] for m in ch["missions"]
            if any(isinstance(b, dict) and "i" in b for b in m.get("blocks", []))
        )
        self.assertGreaterEqual(img_nodes, 100, "第 1～3 章圖文攻略節點應達 100 個以上")

    def test_only_safe_urls_and_images(self):
        d = load_gta6_data()
        for c in d["chapters"]:
            for m in c["missions"]:
                if "url" in m:
                    self.assertTrue(m["url"].startswith("https://oplay.cc/"), m["url"])
                for b in m.get("blocks", []):
                    if isinstance(b, dict):
                        self.assertRegex(b["i"], r"^[\w./-]+$", "圖片路徑只能是 img 網域下的相對路徑")
                        self.assertNotIn("..", b["i"])
                        self.assertTrue(isinstance(b.get("w"), int) and isinstance(b.get("h"), int), "圖片要帶寬高才能預留版面：" + b["i"])
        self.assertEqual(d["imgBase"], "https://img1.gamersky.com/")

    def test_aliases_point_to_real_missions(self):
        d = load_gta6_data()
        ids = {m["id"] for c in d["chapters"] for m in c["missions"]}
        for old, new in d["aliases"].items():
            self.assertIn(new, ids)
            self.assertNotIn(old, ids, "舊 ID 不該還在")

    def test_trophies_point_to_real_places(self):
        d = load_gta6_data()
        by_id = {m["id"]: m for c in d["chapters"] for m in c["missions"]}
        for x in d["trophies"] + d["optionals"]:
            if "ch" in x:       # oplay 章節「獎盃」區塊
                self.assertIn(x["ch"], [c["no"] for c in d["chapters"]])
            else:
                self.assertIsInstance(by_id[x["m"]]["blocks"][x["p"]], str)

    def test_progress_and_codex_integrity(self):
        d = load_gta6_data()
        self.assertIn("progress", d)
        self.assertGreaterEqual(len(d["progress"]["rows"]), 40)

        c = load_gta6_codex()
        self.assertEqual(len(c["cards"]), 23)
        total_cards = sum(len(v) for v in c["cards"].values())
        self.assertGreaterEqual(total_cards, 1200)
        tr = c["cards"]["trophy"]
        self.assertEqual(len(tr), 55)
        tier_cnt = {}
        for t in tr:
            tier_cnt[t["tier"]] = tier_cnt.get(t["tier"], 0) + 1
        self.assertEqual(tier_cnt, {"白金": 1, "金": 2, "銀": 6, "銅": 46})

        ch = c["cards"]["challenge"]
        self.assertEqual(len(ch), 80)
        ch_cats = {}
        for x in ch:
            ch_cats[x["cat"]] = ch_cats.get(x["cat"], 0) + 1
        self.assertEqual(ch_cats, {"戰鬥": 10, "犯罪": 10, "探索": 10, "健身": 10, "購物": 10, "運動": 10, "生存": 10, "載具": 10})

        self.assertGreaterEqual(sum(len(g["items"]) for g in c["eggs"]), 60)
        self.assertGreaterEqual(sum(len(g["items"]) for g in c["hud"]), 25)
        self.assertGreaterEqual(sum(len(x["items"]) for x in c["updates"]), 10)
        self.assertTrue(any("01.003.001" in (x.get("ver") or "") for x in c["updates"]))
        for slug, items in c["cards"].items():
            for it in items:
                self.assertTrue(it.get("n"), slug)
                self.assertNotIn("img", it, "不應複製原站圖鑑圖片：" + slug)
                for ukey in ("url", "map"):
                    if ukey in it:
                        self.assertTrue(it[ukey].startswith("https://oplay.cc/"), it[ukey])
                for tkey in ("n", "a", "how"):
                    val = it.get(tkey, "")
                    self.assertEqual(val.count("**") % 2, 0, val[:40])
                    self.assertEqual(val.count("⟦"), val.count("⟧"), val[:40])

    def test_pwa_files_exist_and_not_in_sitemap(self):
        base = os.path.join(ROOT, "gta6")
        with open(os.path.join(base, "sw.js"), encoding="utf-8") as f:
            sw = f.read()
        self.assertGreaterEqual(int(re.search(r'const CACHE = "gta6-guide-v(\d+)"', sw)[1]), 31, "快取版號不能比已上線的 v14 與修正分支的 v30 舊")
        files = re.search(r"const FILES = \[(.*?)\];", sw, re.S).group(1)
        rels = re.findall(r'"\./([^"]*)"', files)
        self.assertIn("codex.js", rels)
        self.assertIn("extras.js", rels)
        for rel in rels:
            self.assertTrue(os.path.exists(os.path.join(base, rel or "index.html")), rel)
        with open(os.path.join(base, "manifest.webmanifest"), encoding="utf-8") as f:
            manifest = json.load(f)
        for icon in manifest["icons"]:
            self.assertTrue(os.path.exists(os.path.join(base, icon["src"])), icon["src"])
        with open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8") as f:
            self.assertNotIn("gta6", f.read())

    def test_checklists_and_clean_tw_integrity(self):
        """必做清單與任務提醒參照完整，且產出的 data.js / codex.js 不含第三方站名與常見陸詞。"""
        d = load_gta6_data()
        c = load_gta6_codex()
        mission_ids = {m["id"] for ch in d["chapters"] for m in ch["missions"]}

        groups = d.get("checklists", [])
        self.assertEqual([g["ch"] for g in groups], [1, 2, 3, 4, 5, 0])
        chk_ids = []
        for g in groups:
            self.assertTrue(g.get("title") and g.get("items"))
            for it in g["items"]:
                self.assertTrue(it["id"].startswith("chk."), it["id"])
                self.assertIn(it["cat"], {"miss", "prep", "do", "end"}, it["id"])
                self.assertTrue(it.get("title"), it["id"])
                if "m" in it:
                    self.assertIn(it["m"], mission_ids, "清單項目指向不存在任務：" + it["id"])
                chk_ids.append(it["id"])
        self.assertEqual(len(chk_ids), len(set(chk_ids)), "清單 ID 重複")
        self.assertGreaterEqual(len(chk_ids), 50)
        chk_set = set(chk_ids)
        by_id = {m["id"]: m for ch in d["chapters"] for m in ch["missions"]}
        for ch in d["chapters"]:
            ponr = ch.get("ponr")
            self.assertIsInstance(ponr, dict, f"第 {ch['no']} 章缺少 ponr")
            self.assertIn(ponr["m"], by_id, f"第 {ch['no']} 章 ponr 指向不存在任務")
            self.assertEqual(by_id[ponr["m"]].get("ponr"), 1, f"{ponr['m']} 缺少 ponr=1")
            for m in ch["missions"]:
                for tid in m.get("todo", []):
                    self.assertIn(tid, chk_set, f"{m['id']} 的 todo 指向不存在清單：{tid}")

        codes = d.get("codes", [])
        self.assertGreaterEqual(len(codes), 70)
        code_ids = []
        for it in codes:
            self.assertTrue(it["id"].startswith("code."), it["id"])
            self.assertIn(it["ch"], (1, 2, 3, 4), it["id"])
            self.assertTrue(it.get("code") and it.get("name"), it["id"])
            if "m" in it:
                self.assertIn(it["m"], mission_ids, "密碼指向不存在任務：" + it["id"])
            code_ids.append(it["id"])
        self.assertEqual(len(code_ids), len(set(code_ids)), "密碼 ID 重複")

        skip_keys = {"url", "map", "imgBase", "i", "id", "slug", "tick", "m", "see", "covers", "todo", "aliases", "items", "code"}
        site_re = re.compile(
            r"PowerPyx|Output\s*Lag|GamesRadar|GTABase|MetaForge|4Gamers|Game8|Gameriv|thegameswiki|"
            r"oplay\.cc|遊民星空|本站未實測|還沒核到|一家說|兩說",
            re.I,
        )
        cn_re = re.compile(r"路書|圖標|手柄|鎖屏|視頻|便利店|公交|作弊碼|僵立停|飛車兄弟|(?<!水上)摩托車|通關(?!密語)")

        def walk(obj, path=""):
            if isinstance(obj, str):
                if site_re.search(obj):
                    leaks.append(("site", path, obj[:60]))
                if cn_re.search(obj):
                    leaks.append(("cn", path, obj[:60]))
            elif isinstance(obj, list):
                for idx, val in enumerate(obj):
                    walk(val, f"{path}[{idx}]")
            elif isinstance(obj, dict):
                for k, v in obj.items():
                    if k in skip_keys:
                        continue
                    walk(v, f"{path}.{k}")

        leaks = []
        walk(d, "data")
        walk(c, "codex")
        self.assertEqual(leaks, [], f"發現外站名或陸詞殘留：{leaks[:5]}")

    def test_extras_and_v14_integrity(self):
        """v14 extras.js 各資料庫筆數、標記配對、無陸詞外站殘留與無殘缺空白片語。"""
        d = load_gta6_data()
        c = load_gta6_codex()
        e = load_gta6_extras()

        self.assertGreaterEqual(len(e["goldWeapons"]), 200)
        self.assertGreaterEqual(len(e["specialVehicles"]), 280)
        self.assertGreaterEqual(len(e["outfits"]), 16)
        self.assertEqual(len(e["radio"]), 24)
        self.assertGreaterEqual(sum(len(s.get("songs", [])) for s in e["radio"]), 800)
        self.assertEqual(len(e["endingVariants"]), 13)
        self.assertGreaterEqual(len(e["glitches"]), 25)
        self.assertEqual(len(e["challengeCheats"]), 17)
        self.assertEqual(len(e["statAlloc"]), 9)
        self.assertEqual(len(e["timeWindows"]), 10)
        self.assertGreaterEqual(len(e["maps"]), 8)

        cg = e["collectGuides"]
        self.assertEqual(len(cg["murals1010"]["murals"]), 5)
        self.assertEqual(cg["flamingos"]["total"], 125)
        self.assertEqual(len(cg["cardSets"]), 18)

        self.assertGreaterEqual(len(d.get("secrets", [])), 20)
        img_nodes = sum(
            1 for ch in d["chapters"] for m in ch["missions"]
            if any(isinstance(b, dict) and "i" in b for b in m.get("blocks", []))
        )
        self.assertGreaterEqual(img_nodes, 115)

        skip_keys = {"id", "en", "songs", "oplay", "gta6map", "link", "url", "map"}
        site_re = re.compile(
            r"PowerPyx|Output\s*Lag|GamesRadar|GTABase|MetaForge|4Gamers|Game8|Gameriv|thegameswiki|"
            r"oplay\.cc|遊民星空|本站未實測|還沒核到|一家說|兩說",
            re.I,
        )
        cn_re = re.compile(r"路書|圖標|手柄|鎖屏|視頻|便利店|公交|作弊碼|僵立停|飛車兄弟|(?<!水上)摩托車|通關(?!密語)")
        broken_re = re.compile(r"只有一家|以下以\s*的|總表與\s*都")

        bad = []
        broken = []

        def scan(obj, path="", check_leaks=True):
            if isinstance(obj, str):
                if broken_re.search(obj):
                    broken.append((path, obj[:60]))
                if check_leaks:
                    if site_re.search(obj):
                        bad.append(("site", path, obj[:60]))
                    if cn_re.search(obj):
                        bad.append(("cn", path, obj[:60]))
                    if obj.count("**") % 2 or obj.count("⟦") != obj.count("⟧"):
                        bad.append(("mark", path, obj[:60]))
            elif isinstance(obj, list):
                for idx, val in enumerate(obj):
                    scan(val, f"{path}[{idx}]", check_leaks)
            elif isinstance(obj, dict):
                for k, v in obj.items():
                    if check_leaks and k in skip_keys:
                        scan(v, f"{path}.{k}", False)
                    else:
                        scan(v, f"{path}.{k}", check_leaks)

        scan(e, "extras", True)
        self.assertEqual(bad, [], f"extras.js 發現外站名／陸詞／不成對標記：{bad[:5]}")

        for name, bundle in (("data", d), ("codex", c), ("extras", e)):
            scan(bundle, name, False)
        self.assertEqual(broken, [], f"發現殘缺空白片語：{broken[:5]}")

        with open(os.path.join(ROOT, "gta6", "index.html"), encoding="utf-8") as f:
            html = f.read()
        self.assertIn("注意：絕對不索引 E.endingVariants", html)
        self.assertLessEqual(len(re.findall(r"\.innerHTML\b", html)), 3)


def node(nid, label, title, tag, body):
    tags = (f'<div class="reader-node-card__tags"><div class="reader-node-card__tag"><span class="reader-node-card__tag-text">'
            f'<img src="https://img1b.gamersky.com/icon.png" class="reader-node-card__tag-icon">'
            f'<span class="reader-node-card__tag-name">{tag}</span></span></div></div>') if tag else ""
    return (f'<article id="reader-node-{nid}" class="reader-node-card is-expanded"><div class="reader-node-card__header">'
            f'<span class="reader-node-card__node-id">{label}</span><h3 class="reader-node-card__title">{title}</h3></div>{tags}'
            f'<div class="reader-node-card__content"><div class="reader-rich-content">{body}</div></div>'
            f'<div class="reader-node-card__actions"><svg><path d="M0"/></svg></div></article>')


def img(src, w=600, h=338):
    return f'<p class="GsImageLabel"><a href="x"><img class="picact reader-content-image" src="{src}" width="{w}" height="{h}"></a></p>'


YOUMIN = ('<html><head><meta name="description" content="我是游民星空攻略组的Agent，本次制作"></head><body>'
          '<nav>2026-11-24 20:18:47 <span>導覽不該被當成任務</span></nav>'
          + node("111", "A1", "序幕", "主線任務",
                 "<p>公告</p><p>大家好，我是作者</p><p>※須知</p><p>開始主線任務【序幕】</p>" + img("https://img1.gamersky.com/a/1_S.jpg")
                 + '<p><img class="reader-content-image" src="https://evil.example/x.png"></p>')
          + node("222", "A2", "支线-女鄰居", "支線任務", "<p>獎盃【甲】在這裡</p>")
          + node("333", "A3", "垂釣（和卡爾）", "主線任務", "<p>主線任務【垂釣】</p><p>第二<br>行</p>")
          + node("444", "A4", "偷戰鬥機", "主線任務", "<p>只是技巧</p>")
          + node("555", "D2", "正在推第2章", "", "<p>25號開更。</p>")
          + '<script>var x = "<article id=\'reader-node-999\'>";</script></body></html>')


def oplay_chapters():
    def m(slug, n, en, k="用傑森", a="獎勵", body=("步驟",)):
        return {"slug": "story." + slug, "n": n, "en": en, "k": k, "a": a, "keys": ["重點"], "body": list(body), "stuck": [],
                "url": f"https://oplay.cc/gta6/chapters/1/{slug}"}
    return [{"no": 1, "sub": "Paradise", "lead": "第一章", "sections": [{"title": "會錯過", "count": "", "rows": []}], "missions": [
                m("prologue", "序章", "Prologue", "用露西亞・常卡"), m("gone-fishing", "出門獵魚", "Gone Fishing"),
                m("extra-one", "額外一", "Extra One (Sub Title)"), m("hit-bank", "搶銀行", "Hit Bank")]},
            {"no": 2, "sub": "", "lead": "", "sections": [], "missions": [m("whats-next", "下一章", "What's Next?")]}]


class OplayParseTest(unittest.TestCase):
    def test_inline_markers(self):
        self.assertEqual(oplay_parse.inline('<strong>粗</strong>字<kbd class="pad">L2</kbd>／LT<br>下一行&amp;'), "**粗**字⟦L2⟧／LT 下一行&")

    def test_prose_blocks(self):
        html = ("<h2>標題</h2><p>段落 <b>粗</b></p><ul><li>甲<ul><li>子項</li></ul></li><li>乙</li></ul>"
                "<ol><li><strong>步驟。</strong> 按 <kbd>L2</kbd></li></ol>"
                '<figure><img src="x"><figcaption>地圖</figcaption></figure><details><summary>來源</summary>不收</details>'
                "<table><thead><tr><th>欄</th></tr></thead><tbody><tr><td>值</td></tr></tbody></table>")
        self.assertEqual(oplay_parse.to_blocks(html), [
            {"h": "標題", "l": 2}, "段落 **粗**", {"ul": ["甲", "↳ 子項", "乙"]}, {"ol": ["**步驟。** 按 ⟦L2⟧"]},
            {"tb": [["欄"], ["值"]], "hd": 1}])

    def test_parse_row(self):
        html = ('<li><button type="button" class="g6-tick" data-g6tick="miss.a" data-g6tick-name="甲">v</button>'
                '<button type="button" class="g6-row g6-row--till" data-g6card="miss.a" data-kind="miss"> '
                '<span class="g6-n"><span>甲名稱</span><span class="g6-en" lang="en">Alpha</span></span>'
                '<span class="g6-k">會錯過</span> <span class="g6-a">第一章結束；<b>要先做</b></span> </button></li>')
        row = oplay_parse.parse_row(next(oplay_parse.ROW.finditer(html)))
        self.assertEqual(row, {"n": "甲名稱", "en": "Alpha", "k": "會錯過", "a": "第一章結束；**要先做**", "id": "miss.a", "tick": "miss.a"})

    def test_parse_chapter_including_last_mission(self):
        def mission(slug, name, en, last=False):
            return (f'<li id="m-story.{slug}" class="g6-tk"><button class="g6-tick" data-g6tick="story.{slug}">v</button>'
                    f'<button type="button" class="g6-row" data-g6walk="w-{slug}" data-kind="story"> '
                    f'<span class="g6-n"><span>{name}</span><span class="g6-en" lang="en">{en}</span></span>'
                    f'<span class="g6-k">用傑森・常卡</span> <span class="g6-a">$100</span> </button>'
                    f'<div class="g6w" id="w-{slug}" hidden><div class="g6w-in"><ul class="g6w-keys"><li>重點<b>一</b></li></ul> '
                    f'<div class="g6w-body"><ol><li><strong>步驟。</strong> 按 <kbd>L2</kbd></li></ol><p>收尾</p></div> '
                    f'<section class="g6w-rel"><h3>卡關</h3><ul class="g6-rows"><li><button type="button" class="g6-row" '
                    f'data-g6card="stuck.x" data-kind="stuck"> <span class="g6-n"><span>被抓</span></span>'
                    f'<span class="g6-a">劇情</span> </button></li></ul></section>'
                    f'<div class="g6w-acts"><a href="/gta6/chapters/1/{slug}">自己一頁</a></div></div></div></li>')
        page = ("<html><h1>第一章攻略</h1><p>導覽 第一章（礁島群）有 2 個主線任務，從〈甲〉到〈乙〉。這章有 1 件事。</p>"
                '<section><div><h2>主線順序</h2><span class="g6-cnt">2 個任務</span></div> <div class="g6-grp-b"><ol class="g6-rows g6c-seq">'
                + mission("a", "甲", "Alpha") + mission("b", "乙", "Beta (Sub)", last=True)
                + "</ol></div> </section>"
                '<section><div><h2>賺錢方法</h2><span class="g6-cnt">這章新開放 1</span></div><div class="g6-grp-b"><ul class="g6-rows"><li>'
                '<button type="button" class="g6-row" data-g6card="money.x" data-kind="money"> <span class="g6-n"><span>搶店</span></span> '
                '<span class="g6-a">少</span> </button></li></ul></div></section>'
                '<section><div><h2>之前就開放、現在還能做</h2></div><div class="g6-grp-b"><ul class="g6-rows"><li>'
                '<button type="button" class="g6-row" data-g6card="old.x" data-kind="x"> <span class="g6-n"><span>重複</span></span> </button>'
                "</li></ul></div></section></html>")
        ch = oplay_parse.parse_chapter(page, 1)
        self.assertEqual((ch["title"], ch["sub"]), ("第一章攻略", "礁島群"))
        self.assertTrue(ch["lead"].startswith("導覽 第一章（礁島群）有 2 個") or ch["lead"].startswith("第一章（礁島群）有 2 個"))
        self.assertEqual([m["slug"] for m in ch["missions"]], ["story.a", "story.b"])
        for m in ch["missions"]:   # 最後一個任務（乙）以前會被截掉卡關與連結
            self.assertEqual(m["keys"], ["重點**一**"])
            self.assertEqual(m["body"], [{"ol": ["**步驟。** 按 ⟦L2⟧"]}, "收尾"])
            self.assertEqual(m["stuck"], [{"n": "被抓", "a": "劇情", "id": "stuck.x"}])
            self.assertEqual(m["url"], "https://oplay.cc/gta6/chapters/1/" + m["slug"].split(".")[1])
        self.assertEqual((ch["missions"][1]["n"], ch["missions"][1]["en"], ch["missions"][1]["k"]), ("乙", "Beta (Sub)", "用傑森・常卡"))
        self.assertEqual([x["title"] for x in ch["sections"]], ["賺錢方法"])   # 「之前就開放」略過
        self.assertEqual(ch["sections"][0]["rows"], [{"n": "搶店", "a": "少", "id": "money.x"}])

    def test_notes(self):
        index = ('<section class="gh-row" id="cat-a"><h2><span class="baloo gh-hb-n">分類甲</span></h2>'
                 '<a class="gh-it tool" href="/gta6/hud"><b>工具</b></a>'
                 '<a class="gh-it gh-it--heavy" href="/gta6/notes/missables" data-card> <b>會錯過什麼</b> <i class="gh-bd gh-bd--big">大改</i>'
                 ' <span class="gh-sb">只有三件事</span> </a></section>')
        cats = oplay_parse.parse_notes_index(index)
        self.assertEqual(cats, [{"id": "a", "title": "分類甲", "notes": [{"slug": "missables", "title": "會錯過什麼", "sub": "只有三件事", "badge": "大改"}]}])
        page = ('<h1>會錯過什麼</h1><p class="gart-stamp tnum"><span>更新於 2026/11/24</span><span aria-hidden="true">・</span><span>首發版</span></p>'
                '<div class="prose"><h2>先存檔</h2><p>內文</p><div class="inner"><p>巢狀 div 也要收</p></div></div><div>之外</div>')
        note = oplay_parse.parse_note(page)
        self.assertEqual(note["title"], "會錯過什麼")
        self.assertEqual(note["blocks"], [{"h": "先存檔", "l": 2}, "內文", "巢狀 div 也要收"])
        with self.assertRaises(SystemExit):
            oplay_parse.parse_note("<h1>x</h1>")

    def test_parse_cards_index_and_card_page_variants(self):
        idx_html = (
            '<section class="dxh-fam"><h2 class="dxb-h">收集<em class="tnum">277</em></h2><ul class="dxh-grid">'
            '<li><a class="ui-card dxh-tile" href="/gta6/cards/vehicle" data-k="vehicle"><strong>載具</strong><em class="tnum">208</em><span class="dxh-s">跑車…</span></a></li>'
            '<li><a class="ui-card dxh-tile" href="/gta6/eggs" data-k="egg"><strong>彩蛋</strong><em class="tnum">62</em><span class="dxh-s">UFO…</span></a></li>'
            '</ul></section>'
        )
        groups = oplay_parse.parse_cards_index(idx_html)
        self.assertEqual(groups, [{"group": "收集", "cats": [
            {"slug": "vehicle", "name": "載具", "count": 208, "preview": "跑車…"},
            {"slug": "egg", "name": "彩蛋", "count": 62, "preview": "UFO…", "egg": 1},
        ]}])

        # 同時包含 <tr data-d>（有評分）與 <li data-d>（未排行）、以及 img 被剔除
        veh_html = (
            '<div data-unit="台" data-common="掃描就算"><ul class="dx-seg"><li><button>速度</button></li><li><button>耐久</button></li></ul>'
            '<table><tbody><tr data-d="{&quot;id&quot;:&quot;vehicle.a&quot;,&quot;zh&quot;:&quot;甲車&quot;,&quot;cat&quot;:&quot;跑車&quot;,'
            '&quot;img&quot;:{&quot;src&quot;:&quot;/img/x.webp&quot;},&quot;map&quot;:&quot;/gta6/map?at=1,2,3&quot;,'
            '&quot;st&quot;:{&quot;v&quot;:{&quot;速度&quot;:8.3}}}"></tr></tbody></table>'
            '<ul><li data-d="{&quot;id&quot;:&quot;vehicle.b&quot;,&quot;zh&quot;:&quot;乙車&quot;,&quot;edition&quot;:&quot;終極版&quot;}"></li></ul></div>'
        )
        veh = oplay_parse.parse_card_page(veh_html, "vehicle")
        self.assertEqual(veh["unit"], "台")
        self.assertEqual(veh["common"], "掃描就算")
        self.assertEqual(veh["stats"], ["速度", "耐久"])
        self.assertEqual(len(veh["items"]), 2)
        self.assertNotIn("img", veh["items"][0])
        self.assertEqual(veh["items"][0]["map"], "https://oplay.cc/gta6/map?at=1,2,3")
        self.assertEqual(veh["items"][0]["st"], {"速度": 8.3})
        self.assertEqual(veh["items"][1], {"id": "vehicle.b", "n": "乙車", "ed": "終極版"})

        # dxc-card（地圖卡）＋ dxa-row（清單，含空欄位與最後一列）
        mix_html = (
            '<div data-unit="則"><ul>'
            '<li data-c="幫派據點"><a class="ui-card dxc-card" href="/gta6/c/gang.a"><span class="dxc-map"><img src="/x.webp"><em class="tg tg--cat">幫派據點</em></span>'
            '<span class="dxc-b"><strong>小屋</strong><span class="dxc-a"></span><span class="dxc-f"><span class="dx-tags"><em class="tg tg--where">礁島</em></span><b class="dxc-val">$5,000</b></span></span></a></li>'
            '<li data-c="飛機"><a class="dxa-row dxa-row--noic" href="#c-place.air1"><span class="dxa-t"><strong>機場</strong><small>Airfield</small></span>'
            '<span class="dx-tags"><em class="tg">第一章起</em></span><span class="dxa-a">按 <b>L2</b> 起飛</span></a></li>'
            '</ul></div>'
        )
        mix = oplay_parse.parse_card_page(mix_html, "place")
        self.assertEqual(len(mix["items"]), 2)
        self.assertEqual(mix["items"][0], {"n": "小屋", "onMap": 1, "id": "gang.a", "cat": "幫派據點", "where": "礁島", "val": "$5,000", "url": "https://oplay.cc/gta6/c/gang.a"})
        self.assertEqual(mix["items"][1], {"n": "機場", "id": "place.air1", "en": "Airfield", "cat": "飛機", "tags": ["第一章起"], "a": "按 **L2** 起飛"})

    def test_parse_eggs_hud_updates_progress(self):
        eggs_html = (
            '<section class="ui-card dxe-reg"><h2 class="g6e-reg-n">礁島群<em>1</em></h2><a href="/gta6/map?at=1,2,3">地圖</a>'
            '<ul class="dxa"><li data-c="傳說"><a class="dxa-row" href="/gta6/c/egg.ufo"><i class="dxa-no">7</i>'
            '<span class="dxa-t"><strong>UFO</strong><small>UFO</small></span><span class="dx-tags"><em class="tg tg--gift">加耐力</em></span>'
            '<span class="dxa-a">晚上出現</span></a></li></ul></section>'
            '<section class="dxb-sec"><h2>不用找，玩著會遇到<em>1</em></h2>'
            '<div class="dxb-sec"><h3>主線裡<em>1</em></h3><ul class="dxa"><li data-c="致敬"><a class="dxa-row dxa-row--noic" href="/gta6/c/egg.sam">'
            '<span class="dxa-t"><strong>小山姆</strong></span><span class="dx-tags"></span><span class="dxa-a">路過</span></a></li></ul></div></section>'
        )
        eggs = oplay_parse.parse_eggs(eggs_html)
        self.assertEqual(len(eggs), 2)
        self.assertEqual(eggs[0]["region"], "礁島群")
        self.assertEqual(eggs[0]["map"], "https://oplay.cc/gta6/map?at=1,2,3")
        self.assertEqual(eggs[0]["items"][0]["gift"], "加耐力")
        self.assertEqual(eggs[1]["region"], "不用找・主線裡")
        self.assertEqual(eggs[1]["items"][0]["n"], "小山姆")

        hud_html = (
            '<section class="g6-grp"><h2>左上角三條</h2><ul class="hud-rows">'
            '<li><button class="hud-row" data-g6card="hud.o2"><span class="hud-n">氧氣條<em class="hud-pend">還沒確認</em></span>'
            '<span class="hud-say">剩多少氣</span><span class="hud-do"><b>按 × 浮上來</b></span></button></li></ul></section>'
        )
        hud = oplay_parse.parse_hud(hud_html)
        self.assertEqual(hud, [{"title": "左上角三條", "items": [{"n": "氧氣條", "id": "hud.o2", "tag": "還沒確認", "say": "剩多少氣", "do": "**按 × 浮上來**"}]}])

        upd_html = (
            '<section class="up-day"><p class="up-d"><b>11/26</b><span>週四</span><span>2026</span></p>'
            '<ul><li data-t="地圖"><a href="/gta6/map"><span class="up-t">新點 5 個</span></a></li></ul></section>'
        )
        upd = oplay_parse.parse_updates(upd_html)
        self.assertEqual(upd, [{"date": "11/26", "dow": "週四", "year": "2026", "items": [{"tag": "地圖", "text": "新點 5 個", "url": "https://oplay.cc/gta6/map"}]}])

        prog_html = '<script type="application/json" id="ppData">{"secs":["劇情"],"rows":[{"id":"main","name":"主線","sec":"劇情","type":"cards","unit":"個","goals":["100"],"need":130,"total":130,"ico":"<svg/>","items":["story.a"]}]}</script>'
        prog = oplay_parse.parse_progress(prog_html)
        self.assertEqual(prog, {"secs": ["劇情"], "rows": [{"id": "main", "name": "主線", "sec": "劇情", "type": "cards", "unit": "個", "goals": ["100"], "need": 130, "total": 130, "items": ["story.a"]}]})


class BuildGta6Test(unittest.TestCase):
    def test_parse_youmin(self):
        conv = lambda t: t.replace("线", "線")  # 測試用的簡轉繁
        meta, intro, notices, ms = build_gta6.parse_youmin(YOUMIN, conv)
        self.assertEqual(meta, {"author": "Agent", "updated": "2026-11-24 20:18:47"})
        self.assertEqual(intro, ["大家好，我是作者", "※須知"])
        self.assertEqual([(m["node"], m["type"], m["name"], m["note"]) for m in ms],
                         [("111", "主線", "序幕", ""), ("222", "支線", "女鄰居", ""), ("333", "主線", "垂釣", "和卡爾"),
                          ("444", "額外", "偷戰鬥機", "")])
        # 公告被丟掉、外站圖與標籤圖示不收、圖片帶寬高、<br> 變空白
        self.assertEqual(ms[0]["blocks"], ["開始主線任務【序幕】", {"i": "a/1_S.jpg", "w": 600, "h": 338}])
        self.assertEqual(ms[2]["blocks"], ["主線任務【垂釣】", "第二 行"])
        self.assertEqual(notices, [{"title": "正在推第2章", "text": "25號開更。"}])

    def test_tagless_node_with_image_and_one_to_many_merge(self):
        """漏標標籤但有截圖的節點（如 D7、D9）不能誤判為作者預告；一對多對應要產生 covers 與 see，且不覆蓋主線類型。"""
        html = (
            '<html><body>'
            + node("101", "D6", "買槍、理髮", "可選任務", "<p>先買槍再理髮</p>" + img("https://img1.gamersky.com/a/d6_S.jpg"))
            + node("102", "D7", "付房錢", "", "<p>回旅館付錢</p>" + img("https://img1.gamersky.com/a/d7_S.jpg"))
            + node("103", "D10", "正在推第2章", "", "<p>預告</p>")
            + '</body></html>'
        )
        _, _, notices, ms = build_gta6.parse_youmin(html)
        self.assertEqual([m["name"] for m in ms], ["買槍、理髮", "付房錢"])
        self.assertEqual(notices, [{"title": "正在推第2章", "text": "預告"}])
        old_map = dict(build_gta6.YOUMIN_TO_SLUG)
        build_gta6.YOUMIN_TO_SLUG.clear()
        build_gta6.YOUMIN_TO_SLUG.update({"買槍、理髮": ("prologue", "gone-fishing"), "付房錢": "extra-one"})
        try:
            chapters, aliases = build_gta6.merge(ms, oplay_chapters())
        finally:
            build_gta6.YOUMIN_TO_SLUG.clear()
            build_gta6.YOUMIN_TO_SLUG.update(old_map)
        by_id = {m["id"]: m for m in chapters[0]["missions"]}
        self.assertEqual(by_id["p-prologue"]["type"], "主線")
        self.assertEqual(by_id["p-prologue"]["covers"], ["p-gone-fishing"])
        self.assertEqual(by_id["p-gone-fishing"]["see"], "p-prologue")
        self.assertEqual(by_id["p-gone-fishing"]["seeLabel"], "買槍、理髮")
        self.assertEqual(by_id["p-extra-one"]["type"], "主線")
        self.assertEqual(aliases["y-101"], "p-prologue")
        self.assertEqual(aliases["y-102"], "p-extra-one")

    def _merge(self, youmin_html=YOUMIN):
        _, _, _, ms = build_gta6.parse_youmin(youmin_html, lambda t: t.replace("线", "線"))
        old_map, old_legacy = dict(build_gta6.YOUMIN_TO_SLUG), dict(build_gta6.LEGACY_Y_IDS)
        build_gta6.YOUMIN_TO_SLUG.clear()
        build_gta6.YOUMIN_TO_SLUG.update({"序幕": "prologue", "垂釣": "gone-fishing"})
        build_gta6.LEGACY_Y_IDS.clear()
        build_gta6.LEGACY_Y_IDS.update({"222": "y-女鄰居", "444": "y-偷戰鬥機"})
        try:
            return build_gta6.merge(ms, oplay_chapters())
        finally:
            build_gta6.YOUMIN_TO_SLUG.clear()
            build_gta6.YOUMIN_TO_SLUG.update(old_map)
            build_gta6.LEGACY_Y_IDS.clear()
            build_gta6.LEGACY_Y_IDS.update(old_legacy)

    def test_merge_uses_oplay_order_and_attaches_youmin(self):
        chapters, aliases = self._merge()
        self.assertEqual([c["no"] for c in chapters], [1, 2])
        ch1 = [(m["id"], m["name"]) for m in chapters[0]["missions"]]
        # oplay 的順序為骨架；遊民獨有的任務插在它前一個已對上的任務後面
        self.assertEqual(ch1, [("p-prologue", "序章"), ("y-222", "女鄰居"), ("p-gone-fishing", "出門獵魚"), ("y-444", "偷戰鬥機"),
                               ("p-extra-one", "額外一"), ("p-hit-bank", "搶銀行")])
        first, fishing, extra, bank = (chapters[0]["missions"][i] for i in (0, 2, 4, 5))
        self.assertEqual((first["aka"], first["en"], first["who"], first["hard"]), ("序幕", "Prologue", "露西亞", 1))
        self.assertEqual(first["blocks"], ["開始主線任務【序幕】", {"i": "a/1_S.jpg", "w": 600, "h": 338}])  # 遊民圖文掛上去
        self.assertEqual(fishing["blocks"], ["主線任務【垂釣】", "第二 行"])
        self.assertEqual(first["steps"], ["步驟"])
        self.assertEqual((extra["en"], extra["note"]), ("Extra One", "Sub Title"))
        self.assertNotIn("blocks", extra)             # 遊民沒寫的任務只有 oplay 的文字
        self.assertEqual(bank["type"], "搶劫")          # hit- 開頭的是搶案
        self.assertEqual(chapters[1]["missions"][0]["id"], "p-whats-next")
        self.assertEqual(chapters[0]["info"], [{"title": "會錯過", "count": "", "rows": []}])
        # 舊 ID 對照：遊民獨有任務改用節點編號、已對上的任務舊的 y- ID 轉成 p- ID
        self.assertEqual(aliases, {"y-111": "p-prologue", "y-333": "p-gone-fishing", "y-女鄰居": "y-222", "y-偷戰鬥機": "y-444"})

    def test_name_without_english_title_prefers_youmin(self):
        """oplay 有些任務的名稱不像標題（例如「第一章〈身陷沼澤〉之後的任務」），要改用遊民的名字。"""
        chapters = oplay_chapters()
        chapters[0]["missions"][1]["en"] = ""
        chapters[0]["missions"][1]["n"] = "第一章〈某某〉之後的任務"
        _, _, _, ms = build_gta6.parse_youmin(YOUMIN, lambda t: t.replace("线", "線"))
        old = dict(build_gta6.YOUMIN_TO_SLUG)
        build_gta6.YOUMIN_TO_SLUG.clear()
        build_gta6.YOUMIN_TO_SLUG.update({"序幕": "prologue", "垂釣": "gone-fishing"})
        try:
            out, _ = build_gta6.merge(ms, chapters)
        finally:
            build_gta6.YOUMIN_TO_SLUG.clear()
            build_gta6.YOUMIN_TO_SLUG.update(old)
        fishing = next(m for m in out[0]["missions"] if m["id"] == "p-gone-fishing")
        self.assertEqual((fishing["name"], fishing["aka"]), ("垂釣", "第一章〈某某〉之後的任務"))

    def test_collect_index(self):
        chapters = [{"no": 1, "missions": [{"id": "a", "blocks": ["x 獎盃【甲】", {"i": "1.webp"}, "可選任務【乙】"]}],
                     "info": [{"title": "獎盃", "rows": [{"n": "丙", "a": "做某事"}]}, {"title": "地點", "rows": [{"n": "丁"}]}]}]
        self.assertEqual(build_gta6.collect_index(chapters),
                         ([{"name": "甲", "m": "a", "p": 0}, {"name": "丙", "ch": 1, "a": "做某事"}], [{"name": "乙", "m": "a", "p": 2}]))


class CleanTwTest(unittest.TestCase):
    def test_strips_third_party_sites_and_normalizes_tw_terms(self):
        raw = "PowerPyx 寫這段要騎摩托車配水上摩托車（本站未實測），按手柄圖標輸入通關密語後即可通關並領僵立停與作弊碼〈暫譯〉。"
        out = clean_tw.clean_text(raw)
        for bad in ("PowerPyx", "本站未實測", "手柄", "圖標", "作弊碼", "僵立停", "暫譯"):
            self.assertNotIn(bad, out)
        self.assertIn("騎機車", out)
        self.assertIn("水上摩托車", out)
        self.assertIn("手把圖示", out)
        self.assertIn("通關密語", out)
        self.assertIn("破關", out)
        self.assertIn("喪必斯", out)
        self.assertIn("秘技", out)
        self.assertEqual(out.count("**") % 2, 0)

    def test_unbalanced_bold_recovered_after_cleanup(self):
        out = clean_tw.clean_text("**PowerPyx 說重點**保留這裡")
        self.assertEqual(out.count("**") % 2, 0)
        self.assertNotIn("PowerPyx", out)
        self.assertIn("保留這裡", out)


if __name__ == "__main__":
    unittest.main()
