"""« Banc d'essai » (0.8.0, D-F-065) in DEMO, in the search and in « Changements »: an invented model says so, and nothing a person did there is touched."""
import json

from core import db
from modules.help import demo_framework
from tests.test_demo_diamond import DemoCase

WHERE = "/api/testing/bench"


class BenchOfDemoTest(DemoCase):
    def board(self, ladder=None):
        return self.get(WHERE + "?space=DEMO" + ("&ladder=" + ladder if ladder else ""))

    def empty_bench(self):
        with db.connect() as conn:
            conn.execute("DELETE FROM testing_bench_tries WHERE case_id IN (SELECT id FROM testing_bench_cases WHERE project_id = ?)", (self.pid,))
            for table in ("models", "cases"):
                conn.execute("DELETE FROM testing_bench_{} WHERE project_id = ?".format(table), (self.pid,))

    def test_1_three_invented_models_that_say_so(self):
        b = self.board()
        self.assertEqual([lad["name"] for lad in b["ladders"]], ["Simulation", "Code"])
        self.assertEqual(len(b["models"]), 3)
        for m in b["models"]:
            self.assertIn("(inventé)", m["name"])
            self.assertIn("inventés", m["note"])
        heights = {m["name"].split(" ")[0]: [m["heights"][lad] for lad in ("Simulation", "Code")] for m in b["models"]}
        self.assertEqual(heights["Grand"][0], 6)  # an example that shows the three states, and a tower that stops
        self.assertGreater(heights["Grand"][0], heights["Modèle"][0])
        self.assertGreater(heights["Modèle"][0], heights["Petit"][0])
        for n in range(1, 4):  # an answer of the example never passes for the answer of a real model
            for t in self.get("{}/cases/{}?space=DEMO".format(WHERE, n))["tries"]:
                self.assertIn("Exemple fictif", t["answer"])

    def test_2_a_demo_of_an_earlier_version_receives_it_once(self):
        self.empty_bench()
        self.start_again(demo_framework.SETTING_BENCH)
        self.assertEqual(len(self.board()["models"]), 3)
        self.start_again()
        self.assertEqual(len(self.board()["models"]), 3)

    def test_3_what_a_person_did_there_stays(self):
        self.empty_bench()
        status, answer = self.admin("POST", WHERE + "/models?space=DEMO", {"name": "Notre modèle", "place": "Site web"})
        self.assertEqual(status, 200, answer)
        self.start_again(demo_framework.SETTING_BENCH)
        b = self.board()
        self.assertEqual(([m["name"] for m in b["models"]], b["ladders"]), (["Notre modèle"], []))
        self.empty_bench()
        self.start_again(demo_framework.SETTING_BENCH)

    def test_4_found_by_the_search_and_linked_from_the_journal(self):
        hits = self.get("/api/search?q=rayonnement%20plaque")["results"]
        self.assertIn("#/testing/DEMO/bench/case/5", [h["href"] for h in hits])
        hits = self.get("/api/search?q=Petit%20mod%C3%A8le")["results"]
        self.assertTrue([h for h in hits if h["href"].startswith("#/testing/DEMO/bench/model/")])
        status, answer = self.admin("PATCH", WHERE + "/cases/3?space=DEMO", {"archived": 1})
        self.assertEqual(status, 200, answer)
        self.assertIn('"#/testing/DEMO/bench/case/3"', json.dumps(self.get("/api/changes?space=DEMO&since=all")["lines"]))
        self.admin("PATCH", WHERE + "/cases/3?space=DEMO", {"archived": 0})
