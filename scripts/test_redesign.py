"""改版後的靜態檢查（只用標準函式庫，不必裝東西）：

1. 每頁：一個 h1、跳到主要內容的連結、lang、說明、canonical 與 hreflang、分享預覽圖存在且是 1200×630
2. 圖片：都有 alt、width、height；srcset 裡的檔案都在
3. 不載入外部字型；JSON-LD 解析得了；id 不重複；頁內 #錨點 都對得到
4. 用了 data-zoom 的頁面要有 <dialog id="lb">；深淺色按鈕有名稱
5. 配色：style.css 深淺兩組的文字與背景對比都達 WCAG AA（一般文字 4.5:1）
6. 404.html：noindex、不在 sitemap、絕對路徑的資源都存在
7. RedesignFusionTest：burn 分支的主站無障礙修正在新版型上仍然有效（用 node 跑 site_dom_probe.mjs，不用瀏覽器）

執行：py -3 -m unittest discover -s scripts -p "test_*.py"
"""
import json
import os
import re
import struct
import subprocess
import unittest
from html.parser import HTMLParser

from test_site import ROOT, main_pages

SITE = "https://silas4336.github.io/"


class Doc(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []      # (tag, attrs)
        self.ld = []
        self._ld = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append((tag, a))
        if tag == "script" and a.get("type") == "application/ld+json":
            self._ld = []

    def handle_data(self, d):
        if self._ld is not None:
            self._ld.append(d)

    def handle_endtag(self, tag):
        if tag == "script" and self._ld is not None:
            self.ld.append("".join(self._ld))
            self._ld = None

    def find(self, tag, **want):
        return [a for t, a in self.tags if t == tag and all(a.get(k) == v for k, v in want.items())]


def load(path):
    d = Doc()
    with open(path, encoding="utf-8") as f:
        d.feed(f.read())
    return d


def jpeg_size(path):
    with open(path, "rb") as f:
        data = f.read()
    i = 2
    while i < len(data):
        marker, size = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h
        i += 2 + size
    return None


def rel(page):
    return os.path.relpath(page, ROOT)


class PageTest(unittest.TestCase):
    def test_one_h1_skip_link_and_main(self):
        for p in main_pages():
            d = load(p)
            self.assertEqual(len(d.find("h1")), 1, rel(p))
            self.assertTrue(d.find("a", href="#main"), rel(p) + " 少了跳到主要內容")
            self.assertTrue(d.find("main", id="main"), rel(p) + " 少了 <main id=main>")

    def test_lang_description_canonical_hreflang(self):
        for p in main_pages():
            d = load(p)
            en = rel(p).startswith("en" + os.sep)
            self.assertEqual(d.find("html")[0].get("lang"), "en" if en else "zh-Hant", rel(p))
            desc = d.find("meta", name="description")
            self.assertTrue(desc and len(desc[0]["content"]) > 20, rel(p))
            canon = d.find("link", rel="canonical")[0]["href"]
            self.assertTrue(canon.startswith(SITE + ("en/" if en else "")), rel(p))
            langs = {a["hreflang"] for a in d.find("link", rel="alternate")}
            self.assertEqual(langs, {"zh-Hant", "en", "x-default"}, rel(p))
            og_url = d.find("meta", property="og:url")[0]["content"]
            self.assertEqual(og_url, canon, rel(p))

    def test_share_images_exist_and_are_1200x630(self):
        for p in main_pages():
            d = load(p)
            img = d.find("meta", property="og:image")[0]["content"]
            self.assertTrue(img.startswith(SITE), img)
            path = os.path.join(ROOT, img[len(SITE):])
            self.assertTrue(os.path.exists(path), rel(p) + " 的分享圖不存在")
            self.assertEqual(jpeg_size(path), (1200, 630), path)
            self.assertEqual(d.find("meta", name="twitter:image")[0]["content"], img)

    def test_images_have_alt_and_size_and_srcset_files(self):
        for p in main_pages():
            for a in load(p).find("img"):
                if "src" not in a:  # 燈箱裡的空 img
                    continue
                self.assertIn("alt", a, rel(p) + " " + a["src"])
                self.assertTrue(a.get("width") and a.get("height"), rel(p) + " 缺尺寸：" + a["src"])
                for part in (a.get("srcset") or "").split(","):
                    if part.strip():
                        f = os.path.normpath(os.path.join(os.path.dirname(p), part.split()[0]))
                        self.assertTrue(os.path.exists(f), rel(p) + " srcset 檔案不存在：" + part)

    def test_no_external_fonts_and_one_stylesheet(self):
        for p in main_pages():
            with open(p, encoding="utf-8") as f:
                html = f.read()
            self.assertNotIn("fonts.googleapis", html, rel(p))
            self.assertNotIn("fonts.gstatic", html, rel(p))
            sheets = [a["href"] for a in load(p).find("link", rel="stylesheet")]
            self.assertEqual([os.path.basename(s) for s in sheets], ["style.css"], rel(p))

    def test_json_ld_parses(self):
        for p in main_pages():
            d = load(p)
            self.assertTrue(d.ld, rel(p) + " 沒有 JSON-LD")
            for block in d.ld:
                data = json.loads(block)
                self.assertEqual(data["@context"], "https://schema.org")

    def test_ids_unique_and_anchors_resolve(self):
        for p in main_pages():
            d = load(p)
            ids = [a["id"] for _, a in d.tags if "id" in a]
            self.assertEqual(len(ids), len(set(ids)), rel(p) + " 有重複 id")
            for _, a in d.tags:
                h = a.get("href") or ""
                if h.startswith("#") and len(h) > 1:
                    self.assertIn(h[1:], ids, rel(p) + " 錨點對不到：" + h)
                m = re.match(r"^([\w\-./]+\.html)#([\w\-]+)$", h)
                if m:
                    target = os.path.normpath(os.path.join(os.path.dirname(p), m.group(1)))
                    tids = [x["id"] for _, x in load(target).tags if "id" in x]
                    self.assertIn(m.group(2), tids, rel(p) + " 連到不存在的段落：" + h)

    def test_zoom_pages_have_dialog_and_toggle_has_name(self):
        for p in main_pages():
            d = load(p)
            if [a for _, a in d.tags if "data-zoom" in a]:
                self.assertTrue(d.find("dialog", id="lb"), rel(p))
            btn = d.find("button", id="themeToggle")
            self.assertTrue(btn and btn[0].get("aria-label"), rel(p))


def lum(hexcolor):
    h = hexcolor.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


class ColorTest(unittest.TestCase):
    PAIRS = [("ink", "bg"), ("ink", "surface"), ("ink", "surface-2"), ("muted", "bg"), ("muted", "surface"),
             ("muted", "surface-2"), ("accent", "bg"), ("accent", "surface"), ("accent-ink", "accent"), ("ink", "accent-soft")]

    def tokens(self):
        with open(os.path.join(ROOT, "style.css"), encoding="utf-8") as f:
            css = f.read()
        light = re.search(r":root\{(.*?)\}", css, re.S).group(1)
        dark = re.search(r':root\[data-theme="dark"\]\{(.*?)\}', css, re.S).group(1)
        get = lambda block: dict(re.findall(r"--([\w-]+):(#[0-9A-Fa-f]{6})", block))
        return {"light": get(light), "dark": get(dark)}

    def test_text_contrast_meets_aa(self):
        for mode, t in self.tokens().items():
            for fg, bg in self.PAIRS:
                r = ratio(t[fg], t[bg])
                self.assertGreaterEqual(r, 4.5, f"{mode}：{fg} 在 {bg} 上只有 {r:.2f}:1")


class AssetLinkTest(unittest.TestCase):
    def test_parent_asset_links_are_not_chinese_pages(self):
        import check_i18n
        self.assertFalse(check_i18n.to_zh_page("../assets/crm_contacts.webp"))
        self.assertFalse(check_i18n.to_zh_page("../assets/thumb/x.webp#a"))
        self.assertTrue(check_i18n.to_zh_page("../index.html"))
        self.assertTrue(check_i18n.to_zh_page("../"))
        self.assertTrue(check_i18n.to_zh_page("../work-crm.html#line"))


class NotFoundTest(unittest.TestCase):
    def test_404_is_noindex_and_assets_exist(self):
        path = os.path.join(ROOT, "404.html")
        d = load(path)
        self.assertTrue(d.find("meta", name="robots"))
        self.assertIn("noindex", d.find("meta", name="robots")[0]["content"])
        for t, a in d.tags:
            ref = a.get("href") or a.get("src") or ""
            if ref.startswith("/") and not ref.startswith("//"):
                target = os.path.join(ROOT, ref.lstrip("/"))
                if os.path.isdir(target):
                    target = os.path.join(target, "index.html")
                self.assertTrue(os.path.exists(target), "404.html → " + ref)
        with open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8") as f:
            self.assertNotIn("404", f.read())


class RedesignFusionTest(unittest.TestCase):
    """2026-12-28：全站改版與 burn 的無障礙修正融合後，不用瀏覽器也能重現的部分（scripts/site_dom_probe.mjs，需要 node）。
    同一支探測對還沒補修正的改版分支跑，除了「版面本來就有的」以外每一項都會失敗。"""

    @classmethod
    def setUpClass(cls):
        r = subprocess.run(["node", os.path.join(ROOT, "scripts", "site_dom_probe.mjs")], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", timeout=120)
        if r.returncode != 0:
            raise AssertionError(f"site_dom_probe.mjs 失敗（{r.returncode}）：{r.stderr.strip()}")
        cls.pages = json.loads(r.stdout)

    def each(self, need=None):
        """need 是那一頁要有的欄位（404 沒有語言鈕，首頁沒有燈箱）"""
        return [(rel, r) for rel, r in self.pages.items() if need is None or r[need]]

    def test_every_page_runs_without_errors(self):
        self.assertEqual(len(self.pages), 13)
        for rel, r in self.each():
            with self.subTest(page=rel):
                self.assertEqual(r["errors"], [])

    def test_skip_link_target_takes_focus_and_csp_is_set(self):
        for rel, r in self.each():
            with self.subTest(page=rel):
                self.assertEqual(r["main"], [["main", "-1"]], "跳過連結要能把焦點移進 main")
                self.assertEqual(r["csp"], "object-src 'none'; base-uri 'self'")

    def test_language_switch_stays_on_the_section_being_read(self):
        """手機、直放平板、桌機、小手機橫放、放大到 400%：切換語言都停在同一段，還在頁首就不帶段落"""
        seen = 0
        for rel, r in self.each("lang"):
            with self.subTest(page=rel):
                lang = r["lang"]
                twin = rel[3:] if rel.startswith("en/") else "en/" + rel
                self.assertEqual(lang["ids"], self.pages[twin]["lang"]["ids"], "中英頁段落 id 不同")
                for screen, s in lang["screens"].items():
                    with self.subTest(screen=screen):
                        seen += 1
                        self.assertEqual(s["top"], "")
                        self.assertEqual(s["byHash"], {i: i for i in lang["ids"]})
                        self.assertEqual(s["scrolled"], lang["ids"][-1], "捲到別段後還帶著舊的段落")
                        self.assertIn(s["scrolledUp"], ("", lang["ids"][0]))
        self.assertEqual(seen, 12 * 5)

    def test_theme_follows_other_page_and_other_tab(self):
        for rel, r in self.each():
            with self.subTest(page=rel):
                t = r["theme"]
                self.assertEqual([t[k]["theme"] for k in ("before", "click", "back", "otherTab")], ["dark", "light", "dark", "light"])
                self.assertEqual(t["click"]["saved"], "light")
                self.assertEqual(t["back"]["name"], t["before"]["name"], "主題換了，按鈕名稱也要跟著換")
                self.assertTrue(all(t[k]["same"] for k in ("before", "click", "back", "otherTab")), "瀏覽器頂色要等於頁面底色")

    def test_lightbox_keyboard(self):
        boxes = [r["lightbox"] for r in self.pages.values() if r["lightbox"]]
        self.assertEqual((len(boxes), sum(b["all"] for b in boxes)), (10, 44))
        for rel, r in self.each("lightbox"):
            with self.subTest(page=rel):
                b = r["lightbox"]
                self.assertEqual((b["tag"], b["opened"], b["errors"]), ("dialog", b["all"], []))
                self.assertTrue(b["label"] and b["close"] and b["modal"] and b["focusInside"], b)
                self.assertEqual(b["hold"], [True] * 5, "按住 Enter 不放，燈箱會一直開開關關")
                self.assertEqual(b["release"], [False] * 5, "按住 Enter 關掉後又被打開")
                self.assertTrue(b["back"], "關掉後焦點要回到原圖")
                self.assertTrue(b["preventScroll"], "關掉時不要為了對焦把頁面捲走")

    def test_lightbox_readable_on_any_screenshot(self):
        for rel, r in self.each("lightbox"):
            with self.subTest(page=rel):
                for theme in ("dark", "light"):
                    self.assertGreaterEqual(r["lightbox"][theme]["x"], 4.5, "白底截圖上看不見關閉鈕")
                    self.assertGreaterEqual(r["lightbox"][theme]["alt"], 4.5, "圖片載不到時替代文字看不清楚")

    def test_text_contrast_on_screen_and_paper(self):
        for rel, r in self.each():
            with self.subTest(page=rel):
                for part in (*r["contrast"].values(), r["print"]):
                    self.assertGreater(part["measured"], 5)
                    self.assertEqual(part["low"], {})
                self.assertGreaterEqual(min(r["bar"].values()), 4.5, "捲到黑底或白底截圖上時，頂部列的字看不清楚")

    def test_print_has_nothing_floating(self):
        for rel, r in self.each():
            with self.subTest(page=rel):
                self.assertEqual((r["print"]["floating"], r["print"]["bg"]), ([], "#fff"))

    def test_top_bar_scrolls_away_when_the_screen_is_short(self):
        for rel, r in self.each():
            with self.subTest(page=rel):
                self.assertEqual(r["barAt"], {"phone": "sticky", "desktop": "sticky", "wideLandscape": "sticky", "zoom400": "relative", "landscapePhone": "relative"})

    def test_touch_targets_are_44px(self):
        for rel, r in self.each():
            with self.subTest(page=rel):
                self.assertEqual([t for t in r["touch"] if min(t[1:]) < 44], [])
                self.assertEqual(r["smallLinks"], [], "內文小連結沒有擴大點擊範圍")

    def test_theme_button_hidden_without_js(self):
        for rel, r in self.each():
            with self.subTest(page=rel):
                self.assertEqual((r["jsToggle"], r["noJsToggle"]), (True, False))

    def test_focus_ring_is_not_cut_off(self):
        """外框有 overflow:hidden 時，畫在外面的焦點框會被切掉看不見"""
        self.assertEqual({c for r in self.pages.values() for c in r["clipped"]}, {".case-hero .zoom"})
        with open(os.path.join(ROOT, "style.css"), encoding="utf-8") as f:
            self.assertRegex(f.read(), r"\.case-hero \.zoom:focus-visible\{outline-offset:-\d+px\}")

    def test_layout_follows_browser_font_size(self):
        """瀏覽器字級設大時內文要跟著變大；跳過連結藏的距離、錨點留白也要跟著字級走"""
        with open(os.path.join(ROOT, "style.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertRegex(css, r"body\{[^}]*font:1rem/")
        self.assertRegex(css, r"\.skip\{[^}]*top:-\d+rem")
        self.assertEqual(re.findall(r"scroll-margin-top:[\d.]+px", css), [])
        self.assertIsNone(re.search(r"\{[^}]*scroll-padding-top:", re.sub(r"/\*.*?\*/", "", css, flags=re.S)), "Tab 到頂部列的按鈕時整頁會往上跳")
        self.assertNotIn("overflow-x:auto", css, "頂部列放不下時要換行，不要藏在看不見的橫向捲動裡")
        self.assertEqual(re.findall(r"grid-template-columns:1fr[;}]", css), [], "單欄要寫 minmax(0,1fr)，不然長單字會把整頁撐寬")


if __name__ == "__main__":
    unittest.main()
