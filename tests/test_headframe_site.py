"""0.4.0 (D-F-033): Headframe is a building site, and its phases are said once. The menu, « Débuter », the guide, the module sheet, the slides and the
advice all follow labels.SITE; Diamond, which studies what exists, opens the survey."""
import json
import re
import shutil
import subprocess
import tempfile
import unittest

from core import db, modules, startup
from core.config import load_config
from modules.headframe import labels as L
from modules.headframe.deck import SLIDES
from modules.help import module_docs_framework
from modules.training import catalog, quizzes
from tests.server import BASE_DIR, ServerCase
from tests.test_headframe_api import HeadframeCase

JS = BASE_DIR / "static" / "js"
NAMES = [name for _key, name, *_ in L.SITE]


def read(path):
    return (JS / path).read_text(encoding="utf-8")


class OneOrderTest(unittest.TestCase):
    def test_the_menu_is_the_site(self):
        text = read("headframe/headframe.js")
        block = text[text.index("const SITE = ["):text.index("];", text.index("const SITE = ["))]
        menu = [(key, name, re.findall(r'\["([a-z]*)", "([^"]+)"', items)) for key, name, items in re.findall(r'^\s+\["([a-z]+)", "([^"]+)", \[(.+)\]\],$', block, re.M)]
        self.assertEqual([(key, name, tuple(v for v, _label in items if v)) for key, name, items in menu], [(key, name, pages) for key, name, _short, _text, pages in L.SITE])
        self.assertEqual(menu[0][2][0], ("", "Étude dans Diamond"))  # the study of what exists comes first
        self.assertIn('"#/diamond/{KEY}/ftree"', block)
        self.assertNotIn("Diamond", block[block.index("tree"):].split("\n", 1)[1])

    def test_every_page_stands_in_one_phase(self):
        pages = {v for f in (JS / "headframe").glob("*.js") for v in re.findall(r'H\.page\("([a-z]+)"', f.read_text(encoding="utf-8"))}
        self.assertEqual(pages, set(L.PHASE_OF) | {"overview"})
        self.assertEqual(len(L.PHASE_OF), sum(len(pages) for *_, pages in L.SITE))  # no page twice

    def test_debuter_and_the_guide_tell_the_same_phases(self):
        start = read("tools/debuter_content.js")
        self.assertEqual(re.findall(r'kicker: "Phase (\d)", title: "([^"]+)"', start), [(str(n), name) for n, name in enumerate(NAMES, 1)])
        guide = read("help/content_path.js")
        self.assertEqual(re.findall(r'\["(\d)\. ([^"]+)", "', guide), [(str(n), name) for n, name in enumerate(NAMES, 1)])

    def test_the_module_sheet_keeps_the_order_in_both_languages(self):
        sheet = module_docs_framework.entry(lambda *args, **kw: kw, lambda *args, **kw: kw)
        for lang in ("fr", "en"):
            phases = [int(title.split(" · ")[0]) for title, _text in sheet[lang]["steps"] if re.match(r"\d · ", title)]
            self.assertEqual((phases, set(phases)), (sorted(phases), set(range(1, 8))), lang)

    def test_the_slides_follow_the_site(self):
        phase = {"where": "plans", "change": "plans", "keeps": "plans", "models": "budget", "deploy": "budget", "risks": "safety", "proof": "sample", "learn": "works", "gains": "handover"}
        rank = {key: n for n, (key, *_) in enumerate(L.SITE)}
        told = [rank[phase[key]] for key, *_ in SLIDES if key in phase]
        self.assertEqual((told, len(told)), (sorted(told), len(phase)))
        self.assertEqual((SLIDES[0][0], SLIDES[-1][0]), ("cover", "decision"))


class SiteTest(HeadframeCase):
    @unittest.skipUnless(shutil.which("node"), "node absent")
    def test_every_page_draws_from_an_empty_space_to_a_full_one(self):
        """The Strategy page of an incomplete Space stayed blank while 0.4.0 was written: its list of what is missing read the menu with the former shape."""
        scripts = next(m["scripts"] for m in modules.MODULE_MANIFEST if m["key"] == "headframe")
        spaces = [{"key": "EMPTY", "model": self.model(), "deck": self.call("GET", "/strategy")}]
        self.tree()
        spaces.append({"key": "BEGUN", "model": self.model(), "deck": self.call("GET", "/strategy")})
        spaces.append({"key": "DEMO", "model": self.admin("GET", "/api/headframe/p/1")[1], "deck": self.admin("GET", "/api/headframe/p/1/strategy")[1]})
        with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8") as file:
            json.dump({"scripts": scripts, "spaces": spaces}, file)
            file.flush()
            run = subprocess.run(["node", str(BASE_DIR / "tests" / "js" / "driver" / "headframe_pages.js"), file.name], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        said = json.loads(run.stdout)
        self.assertEqual(said["failures"], [])
        self.assertEqual(set(said["pages"]), set(L.PHASE_OF) | {"overview"})
        order = ["overview"] + [page for *_, pages in L.SITE for page in pages]
        self.assertEqual({page: said["walk"][page] for page in order[1:]}, {page: [before, after] for before, page, after in zip(order, order[1:], order[2:] + ["priorities"])})  # the foot of a page: before and after, then the next wave

    def test_the_advice_goes_by_urgency_then_by_phase(self):
        p, s, _a = self.tree()
        self.high_risk(s, p)
        self.add("tools", name="Agent", kind="agent")
        rows = self.model()["advice"]
        order = {"stop": 0, "do": 1, "tip": 2, "ok": 3}
        self.assertEqual([(order[a["level"]], a["phase"]) for a in rows], sorted((order[a["level"]], a["phase"]) for a in rows))
        phase = {a["text"]: a["phase"] for a in rows}
        self.assertEqual({n for text, n in phase.items() if text.startswith("Mesurez la satisfaction")}, {1})  # before anything changes: it belongs to the survey
        self.assertEqual({a["phase"] for a in rows if a["page"] == "risks"}, {4})
        self.assertEqual([x["key"] for x in self.model()["labels"]["site"]], [key for key, *_ in L.SITE])


class PaperTest(unittest.TestCase):
    def test_a_slide_is_a_page_and_paper_is_white(self):
        """Printing gave one page more than there are slides (the links at the foot), and dark pages from Terminal."""
        css = (BASE_DIR / "static" / "css" / "headframe_ai.css").read_text(encoding="utf-8")
        paper = css[css.index("@media print"):]
        self.assertIn(".hf-walk { display: none; }", paper)
        dark = re.search(r"html\[data-term\] \.hf-slides \{([^}]*)\}", paper)
        self.assertTrue(dark, "the slides printed from Terminal keep its dark page")
        self.assertLessEqual({"--ink:", "--surface:", "--muted:"}, set(re.findall(r"--[a-z-]+:", dark.group(1))))


class LessonTest(ServerCase):
    def test_a_lesson_that_nobody_changed_learns_the_phases(self):
        """An installation of 0.3.2 taught « the seven gates »: its text and its test follow, unless somebody wrote in them."""
        def state(content=None, quiz=None):
            with db.connect() as conn:
                if content:
                    conn.execute("UPDATE training_topics SET content = ?, quiz_md = ? WHERE code = 'HF-05'", (content, quiz))
                    conn.execute("UPDATE app_settings SET value = 'F0.3.0' WHERE key = ?", (catalog.QUIZ_SETTING,))
                    conn.commit()
                    startup.run(self.data, load_config(self.data))
                return tuple(conn.execute("SELECT content, quiz_md FROM training_topics WHERE code = 'HF-05'").fetchone())
        fresh = state()
        self.assertIn("sept phases du chantier", fresh[0])
        self.assertEqual(state(catalog.OLD_TEXTS["HF-05"], quizzes.hf_b.HF_05_V1), fresh)
        mine = ("Notre façon de faire.", quizzes.hf_b.HF_05_V1 + "## Et chez nous ?\n- [x] a\n- [ ] b\n")
        self.assertEqual(state(*mine), mine)


if __name__ == "__main__":
    unittest.main()
