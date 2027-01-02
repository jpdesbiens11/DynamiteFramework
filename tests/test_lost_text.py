"""Text being typed is never lost without a word (0.7.4, D-F-055). The mechanism, the Source mode and Ctrl+Z run here on a small page; what each
screen does with them is read in the code, and was tried in a real browser when it was written."""
import re
import shutil
import subprocess
import unittest

from core.modules import MODULE_MANIFEST
from tests.server import BASE_DIR

JS = BASE_DIR / "static" / "js"


class LostText(unittest.TestCase):
    def read(self, name):
        return (JS / name).read_text("utf-8")

    def node(self, name, said):
        if not shutil.which("node"):
            self.skipTest("needs Node")
        done = subprocess.run(["node", str(BASE_DIR / "tests" / "js" / name)], capture_output=True, text=True, timeout=120)
        self.assertEqual(done.stdout.strip(), said, done.stderr)

    def test_the_mechanism(self):
        self.node("unsaved.js", "unsaved OK")

    def test_the_source_mode_gives_the_page_back(self):
        self.node("source_mode.js", "source mode OK")

    def test_ctrl_z_takes_back_what_was_just_done(self):
        self.node("undo.js", "undo OK")

    def test_the_router_keeps_the_text_of_a_page_it_draws_again(self):
        app, page = self.read("app.js"), (BASE_DIR / "static" / "index.html").read_text("utf-8")
        self.assertIn("DA.unsaved.wipe(", app)
        self.assertIn("DA.over.open(", app)
        self.assertLess(page.index("js/tools/unsaved.js"), page.index("js/app.js"))  # first to hear of a new address
        self.assertIn("DA.unsaved.sending(", self.read("api.js"))

    def test_a_screen_that_draws_itself_again_keeps_the_text(self):
        for name in ("agile/issue.js", "testing/testing_plans.js", "testing/testing_measures.js", "tools/dashboard.js", "tools/objectives.js",
                     "dynamite/comments.js", "dynamite/dynamite.js", "headframe/headframe.js", "timesheet/timesheet.js"):
            self.assertTrue("DA.unsaved.renew(" in self.read(name), name)
        self.assertTrue('"data-keep": "evaluation-" + it.id' in self.read("training/training.js"))  # the router draws this one again
        for name in ("tools/langswitch.js", "tools/prefs.js", "tools/spaces.js"):  # FR | EN, a preference, « Mes éléments »
            self.assertTrue("DA.unsaved.mayRedraw()" in self.read(name), name)

    def test_what_lives_in_the_script_is_declared(self):
        for name in ("agile/change_form.js", "agile/goldmine.js", "dynamite/editor.js", "headframe/headframe.js"):
            self.assertIn("DA.unsaved.hold(", self.read(name), name)
            self.assertIn("DA.unsaved.held(", self.read(name), name)

    def test_several_fields_alike_have_a_name(self):
        for name, mark in (("tools/objectives.js", '"goal-" + o.id'), ("tools/objectives_review.js", '"review-" + key'), ("tools/objectives_review.js", '"rating-" + k'),
                           ("agile/qa.js", '"qa-answer-" + q.id'), ("testing/testing_bundles.js", '"bundle-" + b.id'), ("timesheet/timesheet.js", '"range-" + e.id')):
            self.assertIn('"data-keep": ' + mark, self.read(name), name)

    def test_a_card_of_forge_asks_before_it_closes(self):
        forge, parts = self.read("headframe/headframe.js"), self.read("headframe/parts.js")
        self.assertIn("DA.unsaved.ask(", forge)
        self.assertGreaterEqual(parts.count("if (!ui.leave()) return;"), 2)

    def test_the_week_is_not_drawn_again_at_each_field(self):
        week = self.read("timesheet/timesheet.js")
        save = week.split("function save(e, changes, done) {")[1].split("\n    }\n")[0]
        self.assertNotIn("refresh()", save)
        self.assertIn("await saving;", week)  # the week leaves after the last line typed
        self.assertIn("if (refused.size)", week)

    def test_the_list_of_names_lets_go_of_the_caret(self):
        names = self.read("tools/mentions.js")
        self.assertIn('document.addEventListener("selectionchange", () => { if (!box.hidden && !follows()) close(); });', names)
        self.assertIn('document.execCommand("insertText", false, insert)', names)  # Ctrl+Z takes the name back
        self.assertIn('[...document.querySelectorAll(".modal-backdrop")].pop()', self.read("api.js"))  # Escape: the dialog on top, alone

    def test_diamond_stays_as_it_is(self):
        self.assertIn('getAttribute("data-module") === "diamond"', self.read("tools/unsaved.js"))
        for path in sorted((JS / "diamond").glob("*.js")):
            self.assertNotIn("DA.unsaved", path.read_text("utf-8"), path.name)

    def test_the_new_files_are_served_in_order(self):
        scripts = next(m for m in MODULE_MANIFEST if m["key"] == "dynamite")["scripts"]
        at = {s.rsplit("/", 1)[-1]: i for i, s in enumerate(scripts)}
        self.assertLess(at["syntax.js"], at["editor.js"])
        self.assertLess(at["undo.js"], at["editor.js"])

    def test_english_has_every_new_sentence(self):
        words = "".join(p.read_text("utf-8") for p in sorted((BASE_DIR / "static" / "i18n").glob("en_*.json")))
        for name in ("tools/unsaved.js", "tools/signin_over.js"):
            for text in re.findall(r'"([A-ZÀ-Ý][^"\n]{12,})"', self.read(name)):
                if " " in text:
                    self.assertIn('"%s":' % text, words, name)


if __name__ == "__main__":
    unittest.main()
