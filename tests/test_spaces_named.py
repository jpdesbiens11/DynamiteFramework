"""A text that says whom to ask names somebody who can really do it: a new installation has only DEMO, an older one also has the Spaces
TESTING, TOOLS, TRAINING and INT. No text sends anybody to one of those four by its name; a message names the Space that is there."""
import ast
import json
import re
import sys
import unittest

from core import db, startup
from core.config import load_config
from modules.training import catalog, circle, quizzes
from tests.server import BASE_DIR, ServerCase

sys.path.insert(0, str(BASE_DIR / "tools"))
import i18n_missing  # noqa: E402

NAMED = re.compile(r"\b(?:TESTING|TRAINING|TOOLS|INT)\b(?!-)")  # INT-VAC is a time code of every Space
ALLOWED = ("function ranking: IND, IMP, INT, ACC",)


def python_texts(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docs = {ast.get_docstring(n, clean=False) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))}
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value not in docs and " " in node.value:
            yield node.value
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("_b", "_p", "_link"):  # a word of a page, on its own
            yield from (a.value for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, str))


class NamesTest(unittest.TestCase):
    def test_no_text_sends_to_a_space_that_may_not_exist(self):
        texts = [(p, t) for folder in ("modules", "core") for p in sorted((BASE_DIR / folder).rglob("*.py"))
                 if p.name != "spaces.py" for t in python_texts(p)]
        texts += [(p, t) for p in sorted((BASE_DIR / "static" / "js").rglob("*.js"))
                  for t in i18n_missing.literals(p.read_text(encoding="utf-8")) if " " in t or "/" in t]
        self.assertGreater(len(texts), 5000)
        bad = ["{}: {}".format(p.relative_to(BASE_DIR), t[:120]) for p, t in texts if NAMED.search(t) and not any(a in t for a in ALLOWED)]
        self.assertEqual(bad, [])

    def test_the_old_answers_are_only_kept_to_be_replaced(self):
        for code in quizzes.spaces.BEFORE:
            now, old = quizzes.default(code), catalog.UPGRADES[code][0]
            self.assertTrue(NAMED.search(old), code)
            self.assertFalse(NAMED.search(now), code)
            self.assertEqual(circle._shape(now), circle._shape(old), code)  # same questions, right answers at the same place


class AskTest(ServerCase):
    def whom(self, client):
        """The Space each refusal names, for somebody who may not do it."""
        out = [client("POST", "/api/testing/lists", {"kind": "location", "code": "LAB9", "label": "Labo"}),
               client("POST", "/api/testing/tests?space=EQP", {"space": "EQP", "title": "Essai", "subject": "env", "location": "NULLEPART"}),
               client("POST", "/api/training/topics", {"title": "Un topic"})]
        self.assertEqual([s for s, _ in out], [403, 400, 403], out)
        for _, answer in out:
            self.assertIn("administrateur", answer["error"])
            self.assertIn("Correctif : ", answer["error"])
        return [re.search(r"Admin du Space « (\w+) »", answer["error"]).group(1) for _, answer in out]

    def test_a_refusal_names_the_space_whose_admins_can(self):
        eqp = self.space("EQP")
        demo = next(p["id"] for p in self.admin("GET", "/api/admin/projects")[1]["projects"] if p["key"] == "DEMO")
        editor, keeper = self.person("editrice", {eqp: "editor"}), self.person("gardienne", {eqp: "editor", demo: "manager"})
        self.assertEqual(self.whom(editor), ["DEMO"] * 3)
        self.assertEqual(keeper("POST", "/api/testing/lists", {"kind": "location", "code": "LAB8", "label": "Labo"})[0], 200)
        self.assertEqual(keeper("POST", "/api/training/topics", {"title": "Un topic"})[0], 200)
        tools = editor("GET", "/api/tools/catalog")[1]
        self.assertEqual((tools["space"], editor("GET", "/api/training/topics")[1]["space"]), ("DEMO", "DEMO"))  # the links of the page follow
        self.assertEqual(editor("GET", "/api/dynamite/p/%d/pages/%d" % (demo, tools["hub_page"]))[0], 200)
        for key in ("TESTING", "TRAINING"):  # an older installation
            self.space(key)
        self.assertEqual(self.whom(editor), ["TESTING", "TESTING", "TRAINING"])


class RoundTest(ServerCase):
    def test_a_round_under_way_goes_on_with_the_new_words(self):
        with db.connect() as conn:
            topic = conn.execute("SELECT id FROM training_topics WHERE code = 'KB-03'").fetchone()[0]
            old, uid = catalog.UPGRADES["KB-03"][0], conn.execute("SELECT id FROM users ORDER BY id LIMIT 1").fetchone()[0]
            state = {"q": [2, 9], "round": 1, "first": 78, "sig": circle._sig(old)}
            conn.execute("UPDATE training_topics SET quiz_md = ? WHERE id = ?", (old, topic))
            conn.execute("UPDATE training_topics SET content = ? WHERE code = 'TL'", (quizzes.spaces.TL_BEFORE,))
            conn.execute("INSERT INTO training_items (topic_id, user_id, year, status, quiz_pending, quiz_score, created_at, updated_at) "
                         "VALUES (?, ?, 2026, 'in_progress', ?, 78, '', '')", (topic, uid, json.dumps(state)))
            conn.execute("UPDATE app_settings SET value = 'F0.5.0' WHERE key = ?", (catalog.QUIZ_SETTING,))
        startup.run(self.data, load_config(self.data))
        with db.connect() as conn:
            row = conn.execute("SELECT i.quiz_pending, t.quiz_md FROM training_items i JOIN training_topics t ON t.id = i.topic_id "
                               "WHERE t.id = ?", (topic,)).fetchone()
            heading = conn.execute("SELECT content FROM training_topics WHERE code = 'TL'").fetchone()[0]
        self.assertEqual(row["quiz_md"], quizzes.default("KB-03"))
        self.assertEqual(circle.pending(row), dict(state, sig=circle._sig(row["quiz_md"])))
        self.assertFalse(NAMED.search(heading))


if __name__ == "__main__":
    unittest.main()
