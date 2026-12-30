"""0.60.23: a redraw keeps the page where the person was looking (Headframe redraws, the router in the same tab and Space)."""
import sys
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))


class ScrollKeepTest(unittest.TestCase):
    def test_01_wiring(self):
        js = lambda rel: (BASE_DIR / "static" / "js" / rel).read_text("utf-8")  # noqa: E731
        self.assertIn("DA.keepScroll = function", js("tools/scrollkeep.js"))
        self.assertIn('<script src="/js/tools/scrollkeep.js" defer></script>', (BASE_DIR / "static" / "index.html").read_text("utf-8"))
        self.assertIn("DA.keepScroll(() => draw(holder, ui))", js("headframe/headframe.js"))
        self.assertIn("DA.placeHold(location.hash)", js("app.js"))
        self.assertIn("DEPTH = { headframe: 3 }", js("tools/scrollkeep.js"))  # 0.2.0: another page of Headframe opens at the top


if __name__ == "__main__":
    unittest.main()
