"""0.5.0 (D-F-035): a proof of concept says what it should bring and what it is set up with: on its card, in the slides, in the advice, in the
search, and through « ↔ IA » both ways."""
import json
import sqlite3
import unittest

from modules.headframe import schema
from tests import test_headframe_ai_api as ai

NEW = {"benefits": "Deux jours plutôt que huit, et un client de plus.", "tooling": "L'assistant déjà payé et le dépôt.", "hardware": "Un poste avec un GPU, loué."}


class IdeasTest(ai.AiCase):
    def slide(self, key="ideas"):
        return next((s for s in self.call("GET", "/strategy")["slides"] if s["key"] == key), None)

    def test_an_older_base_keeps_its_pilots(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("PRAGMA foreign_keys = OFF")
        for number, script in schema.MIGRATIONS:
            if number == 4:
                conn.execute("INSERT INTO headframe_pilots (project_id, number, name, created_at, updated_at) VALUES (1, 1, 'Ancien', '', '')")
            conn.executescript(script)
        self.assertEqual(conn.execute("SELECT name, benefits, tooling, hardware FROM headframe_pilots").fetchall(), [("Ancien", "", "", "")])
        conn.close()

    def test_what_it_brings_and_what_it_needs_are_kept(self):
        p = self.add("pilots", name="Assistant de support", **NEW)
        self.assertEqual({k: self.one("pilots", p)[k] for k in NEW}, NEW)
        self.call("PATCH", "/pilots/{}".format(p), {"hardware": ""})
        self.assertEqual({k: self.one("pilots", p)[k] for k in NEW}, dict(NEW, hardware=""))
        error = self.call("POST", "/pilots", {"name": "Trop long", "hardware": "x" * 401}, expect=400)["error"]
        self.assertIn("Matériel", error)
        self.assertIn("Correctif", error)

    def test_the_slide_shows_the_ideas_first_and_says_what_is_not_written(self):
        self.assertIsNone(self.slide())
        running = self.add("pilots", name="En marche", stage="running", team="Deux personnes", budget=5000, **NEW)
        self.add("pilots", name="Une idée")
        self.call("POST", "/criteria", {"pilot_id": running, "name": "Heures", "baseline": 8, "target": 2})
        self.assertEqual([s["key"] for s in self.call("GET", "/strategy")["slides"]].index("ideas") + 1,
                         [s["key"] for s in self.call("GET", "/strategy")["slides"]].index("proof"))
        rows = self.slide()["blocks"][0]["rows"]
        self.assertEqual([r[0]["text"] for r in rows], ["Une idée", "En marche"])  # what waits for an answer comes first
        self.assertEqual([c["text"] for c in rows[0]][1:4], ["à écrire", "à écrire", "à nommer"])
        self.assertEqual([c["text"] for c in rows[1]][1:4], [NEW["benefits"], NEW["tooling"], "Deux personnes"])
        self.assertEqual(rows[1][2]["sub"], NEW["hardware"])
        self.assertIn("5", rows[1][4]["text"])
        self.assertNotIn("0", rows[0][4]["text"])  # an unknown budget is not zero
        made = ai.StrategyTest.file(self, "fr")[1]
        self.assertIn("Les idées à prouver", "".join(made.read(n).decode("utf-8") for n in made.namelist() if n.startswith("ppt/slides/slide")))

    def test_many_ideas_stay_on_one_slide(self):
        self.add("pilots", name="Un poste suffit", hardware=NEW["hardware"])
        self.assertEqual([(c["text"], c["sub"]) for c in self.slide()["blocks"][0]["rows"][0]][2], (NEW["hardware"], ""))
        long = "Une étude de convergence en deux jours plutôt qu'en huit, et les erreurs vues avant la livraison."
        self.add("pilots", name="La plus longue", benefits=long + " " + long[:60])
        self.assertTrue(self.slide()["blocks"][0]["rows"][1][1]["text"].endswith(long[:60]))  # a few: whole sentences
        for n in range(6):
            self.add("pilots", name="Idée {}".format(n))
        table, more = self.slide()["blocks"]
        self.assertEqual((len(table["rows"]), more["count"]), (6, 2))  # what has no room is counted, never left out in silence
        self.assertTrue(table["rows"][1][1]["text"].endswith("…"))

    def test_no_slide_when_no_pilot_says_it(self):
        self.add("pilots", name="Une idée")
        self.assertIsNone(self.slide())  # the framework of an earlier version keeps its slides as they were
        self.add("pilots", name="Finie", stage="done", **NEW)
        self.assertIsNone(self.slide())  # and what is proven is on the next one

    def test_the_advice_asks_for_it_once(self):
        self.tree()
        p = self.add("pilots", name="Une idée")
        self.assertIn("PP-1 ne dit pas ce qu'il rapporterait", self.advice("pilots"))
        self.call("PATCH", "/pilots/{}".format(p), {"benefits": NEW["benefits"]})
        self.assertNotIn("ne dit pas ce qu'il rapporterait", self.advice("pilots"))
        q = self.add("pilots", name="Une autre")
        self.assertIn("PP-2 ne dit pas ce qu'il rapporterait", self.advice("pilots"))
        for kind in ("recurring_cost", "investment"):
            self.add("gains", title="Un serveur", kind=kind, amount=1200, pilot_id=q)
        self.assertIn("PP-2 ne dit pas ce qu'il rapporterait", self.advice("pilots"))  # what it costs is not what it brings
        self.add("gains", title="Un contrat de plus", kind="client_revenue", pilot_id=q)
        self.assertNotIn("ne dit pas ce qu'il rapporterait", self.advice("pilots"))  # a gain says it as well

    def test_an_assistant_reads_it_and_gives_it_back(self):
        self.add("pilots", name="Assistant de support", **NEW)
        doc = self.call("GET", "/rt/export")
        self.assertIn(NEW["tooling"], json.dumps(doc, ensure_ascii=False))
        self.setUp()  # an empty Space
        applied = self.call("POST", "/rt/import", {"file": json.dumps(doc), "mode": "apply"})
        self.assertEqual((applied["refused"], {k: self.model()["pilots"][0][k] for k in NEW}), (0, NEW))
        older = json.loads(json.dumps(doc))  # a file written before 0.5.0 says nothing of the three: they stay
        for rows in older["sections"].values() if isinstance(older.get("sections"), dict) else [older.get("pilots", [])]:
            for row in rows if isinstance(rows, list) else []:
                for k in NEW:
                    row.pop(k, None)
        self.assertNotIn(NEW["tooling"], json.dumps(older, ensure_ascii=False))
        self.assertEqual(self.call("POST", "/rt/import", {"file": json.dumps(older), "mode": "apply"})["refused"], 0)
        self.assertEqual({k: self.model()["pilots"][0][k] for k in NEW}, NEW)

    def test_the_search_finds_it_by_its_tool(self):
        self.add("pilots", name="Assistant de support", tooling="Un modèle nommé Zirconium")
        status, found = self.admin("GET", "/api/search?q=Zirconium")
        self.assertEqual(status, 200)
        self.assertIn("Assistant de support", json.dumps(found, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
