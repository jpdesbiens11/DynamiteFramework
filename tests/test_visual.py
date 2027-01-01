"""0.7.0 (D-F-050): the drawings of the interface -- small icons for what one clicks, models for what one looks at.

    python -m unittest tests.test_visual -v
"""
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "tools"))

import make_sketch_assets  # noqa: E402
import visual_models  # noqa: E402
import visual_site  # noqa: E402

STATIC = BASE_DIR / "static"
IMG = STATIC / "img"


def read(*parts):
    return STATIC.joinpath(*parts).read_text(encoding="utf-8")


class VisualTest(unittest.TestCase):
    def test_01_names_lie_on_their_plots(self):
        """The names of the map are links laid over the picture: a plot that moves in the drawing moves its name too."""
        block = re.search(r"const AT = \{(.*?)\};", read("js", "tools", "sitemap.js"), re.S).group(1)
        at = {k: (float(x), float(y)) for k, x, y in re.findall(r"(\w+): \[([\d.]+), ([\d.]+)\]", block)}
        drawn = visual_site.site_labels()
        self.assertEqual(set(at), set(drawn))
        for key, (x, y) in drawn.items():
            self.assertAlmostEqual(at[key][0], x / 10.3, delta=0.02, msg=key)
            self.assertAlmostEqual(at[key][1], y / 6, delta=0.02, msg=key)

    def test_02_every_drawing_exists_in_both_themes(self):
        sprites = [set(re.findall(r'id="i-([a-z]+)"', read("img", "icons" + tail + ".svg"))) for tail in ("", "-term")]
        self.assertEqual(*sprites)
        for tail in ("", "-term"):
            for key in visual_models.MODELS:
                self.assertTrue((IMG / ("marks" + tail) / (key + ".svg")).exists(), (tail, key))
            for icon in make_sketch_assets.SIGNS:
                self.assertIn(icon, sprites[0])
                self.assertTrue((IMG / ("marks" + tail) / ("sign-" + icon + ".svg")).exists(), (tail, icon))
            for name in ("hero", "site", "empty"):
                self.assertTrue((IMG / "sketch" / (name + tail + ".svg")).exists(), (tail, name))
        css = read("css", "visual.css")
        for url in re.findall(r'url\("(/img/[^"]+)"\)', css):
            self.assertTrue((STATIC / url.lstrip("/")).exists(), url)

    def test_03_every_icon_asked_for_exists(self):
        ids = set(re.findall(r'id="i-([a-z]+)"', read("img", "icons.svg")))
        pages = re.search(r"const PAGE_ICONS = \{(.*?)\n  \};", read("js", "tools", "sketch.js"), re.S).group(1)
        asked = set(re.findall(r': "([a-z]+)"', pages))
        self.assertGreater(len(asked), 30)
        for path in (STATIC / "js").rglob("*.js"):
            asked |= set(re.findall(r'DA\.icon\("([a-z]+)"\)', path.read_text(encoding="utf-8")))
        self.assertTrue(asked <= ids, asked - ids)
        shell = read("js", "diamond", "diamond.js").split("nav: [", 1)[1].split("\n    ],", 1)[0]
        views = set(re.findall(r'\["([a-z]+)", "', shell))
        mine = re.search(r"\n    diamond: \{(.*?)\}", pages, re.S).group(1)
        self.assertEqual(views, set(re.findall(r'(\w+): "', mine)))  # every page of Diamond has its icon (D-F-051)

    def test_04_drawings_follow_the_rules(self):
        """Well-formed, no word inside, nothing fetched, nothing the browser would have to run."""
        for path in IMG.rglob("*.svg"):
            text = path.read_text(encoding="utf-8")
            ET.fromstring(text)
            for banned in ("<text", "<script", "<style", "<image", "href=\"http", " on"):
                self.assertFalse(banned in text, (path.name, banned))

    def test_05_diamond_keeps_its_check_boxes(self):
        rules = re.findall(r'^[^\n/]*input\[type="checkbox"\][^{]*\{', read("css", "visual.css"), re.M)
        self.assertGreaterEqual(len(rules), 6)
        for rule in rules:
            self.assertIn(':not([data-module="diamond"])', rule)

    def test_06_figures_of_the_dashboard_have_a_model(self):
        signs = re.search(r"const SIGNS = \{(.*?)\};", read("js", "tools", "dashboard.js"), re.S).group(1)
        names = re.findall(r':\s*"([a-z-]+)"', signs)
        self.assertGreater(len(names), 9)
        for name in names:
            self.assertTrue((IMG / "marks" / (name + ".svg")).exists(), name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
