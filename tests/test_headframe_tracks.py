"""0.3.0 through the routes: the team apart beside the waves (D-F-027), and what may leave the company at a step (D-F-028)."""
import json
import unittest

from tests.test_headframe_ai_api import GOOD, AiCase

APART = {"name": "Un produit simple", "mode": "disruptive", "separate_team": True}


class TracksTest(AiCase):
    def slide(self, key):
        return next((s for s in self.call("GET", "/strategy")["slides"] if s["key"] == key), None)

    def test_a_team_apart_does_not_wait_for_the_waves_and_says_its_fences(self):
        self.tree()
        pilot = self.add("pilots", **APART)
        self.assertTrue(self.one("pilots", pilot)["apart"])
        self.assertIn("PP-1 n'attend pas les vagues : écrivez ses clôtures", self.advice("pilots"))
        self.call("PATCH", "/pilots/{}".format(pilot), {"fences": "Aucune donnée d'un client."})
        self.assertNotIn("clôtures", self.advice("pilots"))
        for change in ({"separate_team": False}, {"separate_team": True, "mode": "sustaining"}, {"mode": "disruptive", "stage": "done"}):
            self.call("PATCH", "/pilots/{}".format(pilot), change)
            self.assertFalse(self.one("pilots", pilot)["apart"], change)

    def test_a_sustaining_pilot_owes_nothing_to_the_book(self):
        pilot = self.add("pilots", name="Mieux vérifier", mode="sustaining")
        self.assertEqual(self.one("pilots", pilot)["rules"], [])

    def test_the_slide_shows_the_stair_and_the_team(self):
        """What the team has not written yet is said, never hidden."""
        self.add("waves", name="Vérifier plus vite"), self.add("waves", name="Écrire plus vite")
        self.add("pilots", **APART, partner="Une petite écurie", pace="Une version par semaine")
        self.add("pilots", name="Un autre produit", mode="disruptive", separate_team=True)
        ways, team = self.slide("tracks")["blocks"][0]["columns"]
        self.assertEqual([(i["code"], i["text"], i["sub"]) for i in ways["items"]], [("V-1", "Vérifier plus vite", "Planifiée"), ("V-2", "Écrire plus vite", "Planifiée")])
        self.assertEqual((ways["shape"], team["shape"]), ("stairs", "fence"))
        said = {i["label"]: (i["text"], i["tone"]) for i in team["items"]}
        self.assertEqual(said["Premier client"], ("Une petite écurie", ""))
        self.assertEqual(said["Rythme"], ("Une version par semaine", ""))
        self.assertEqual(said["Protégée par"], ("à écrire", "bad"))
        self.assertEqual(said["Aussi à part"][0], "PP-2 Un autre produit")

    def test_the_summary_names_the_near_proof_and_the_team_apart(self):
        """Two tracks, two lines: the pilot that proves the next wave is not the one that builds what comes next."""
        self.add("pilots", **APART)
        said = lambda: [(i["label"], i["code"]) for i in self.slide("essential")["blocks"][-1]["items"]]
        self.assertEqual(said(), [("Une équipe à part bâtit", "PP-1")])
        self.add("pilots", name="Mieux vérifier", mode="sustaining")
        self.assertEqual(said(), [("On le prouve par", "PP-2"), ("Une équipe à part bâtit", "PP-1")])

    def test_every_pilot_shows_a_criterion_when_one_has_a_long_list(self):
        for name, criteria in (("Un pilote mesuré de près", 6), ("Un autre", 2), ("Un troisième", 1)):
            pilot = self.add("pilots", name=name)
            for n in range(criteria):
                self.add("criteria", pilot_id=pilot, name="Critère {}".format(n + 1))
        blocks = self.slide("proof")["blocks"]
        self.assertEqual([(row[0]["sub"], row[0]["code"]) for row in blocks[1]["rows"]], [("PP-1", "K-1"), ("PP-1", "K-2"), ("PP-2", "K-7"), ("PP-2", "K-8"), ("PP-3", "K-9")])
        self.assertEqual(blocks[2], {"type": "more", "count": 4})

    def test_the_stair_counts_what_it_has_no_room_for(self):
        for n in range(8):
            self.add("waves", name="Vague {}".format(n))
        self.add("pilots", **APART)
        ways = self.slide("tracks")["blocks"][0]["columns"][0]
        self.assertEqual((len(ways["items"]), ways["more"]), (5, 3))


class KeepsTest(AiCase):
    def ground(self, actor="both"):
        """A step where an AI outside the company takes part: (step, tool, activity)."""
        p, s, a = self.tree()
        tool = self.add("tools", name="Assistant", kind="assistant")
        self.call("PATCH", "/activities/{}".format(a), {"tools_after": [tool], "actor_after": actor})
        self.web(tool)
        return p, s, tool, a

    def gate(self):
        return self.model()["rollout"]["steps"][0]["phases"]["plans"]

    def test_an_ai_outside_asks_what_may_leave(self):
        _p, s, _tool, _a = self.ground()
        self.assertEqual((self.one("steps", s)["outside"], self.one("steps", s)["leak"]), (["O-1"], "undecided"))
        self.assertIn("E-1 : une IA externe y aide. Dites ce qui peut sortir", self.advice("fit"))
        self.call("PATCH", "/steps/{}".format(s), {"leaves": "rule"})
        self.assertNotIn("sortir", self.advice("fit"))

    def test_nothing_leaves_a_step_that_the_experts_keep(self):
        _p, s, tool, _a = self.ground()
        self.call("PATCH", "/steps/{}".format(s), dict(GOOD, leaves="nothing"))
        self.assertIn("rien ne doit sortir, mais un outil envoie les données dehors", self.advice("fit"))
        self.assertEqual((self.gate()["state"], self.gate()["page"]), ("stop", "fit"))
        self.assertEqual(self.one("steps", s)["ground"]["help"], "assistant")
        inside = self.web(tool, name="Un poste avec GPU", place="gpu_local", purchase=5000, life_years=3)
        self.call("POST", "/options/{}/choose".format(inside))  # the option kept stays in the company
        self.assertEqual(self.one("steps", s)["leak"], "")
        self.assertNotIn("rien ne doit sortir", self.advice("fit"))
        self.assertNotEqual(self.gate()["state"], "stop")

    def test_an_ai_alone_never_does_what_the_experts_keep(self):
        _p, s, _tool, a = self.ground(actor="ai")
        self.call("PATCH", "/steps/{}".format(s), {"leaves": "nothing"})
        self.assertEqual(self.one("steps", s)["leak"], "alone")
        self.assertIn("Remettez-y une personne", self.advice("fit"))
        self.call("PATCH", "/activities/{}".format(a), {"actor_after": "human"})
        self.assertEqual(self.one("steps", s)["leak"], "outside")

    def test_pieces_that_leave_ask_for_the_test_that_puts_them_back_together(self):
        p, s, _tool, _a = self.ground()
        self.call("PATCH", "/steps/{}".format(s), {"leaves": "pieces"})
        self.assertIn("TST-PRO-14", self.advice("risks"))
        risk = self.high_risk(s, p)
        self.call("PUT", "/risks/{}/tests".format(risk), {"tests": ["TST-PRO-14"]})
        self.assertNotIn("TST-PRO-14", self.advice("risks"))

    def test_the_slide_sorts_the_steps_and_says_how_many_wait(self):
        p, s, _tool, _a = self.ground()
        for n, choice in enumerate(("nothing", "nothing", "rule", "")):
            self.add("steps", process_id=p, name="Étape {}".format(n), leaves=choice)
        self.call("PATCH", "/steps/{}".format(s), {"leaves": "pieces"})
        slide = next(x for x in self.call("GET", "/strategy")["slides"] if x["key"] == "keeps")
        self.assertEqual([c["count"] for c in slide["blocks"][0]["columns"]], [2, 1, 1])
        self.assertEqual(slide["blocks"][0]["columns"][0]["lead"], "Les experts le gardent.")
        self.assertEqual(slide["note"], "Étapes encore à décider\u00a0: 1.")
        self.assertEqual(slide["blocks"][1]["type"], "list")  # the three rules of a piece, only when pieces leave

    def test_nothing_leaves_for_two_reasons_and_the_slide_says_which(self):
        """The management may change its mind on what the experts keep; on what belongs to the client, only the client may."""
        p, s, _a = self.tree()
        lead = lambda: next(x for x in self.call("GET", "/strategy")["slides"] if x["key"] == "keeps")["blocks"][0]["columns"][0]  # noqa: E731
        self.call("PATCH", "/steps/{}".format(s), {"leaves": "client"})
        self.assertEqual((lead()["count"], lead()["lead"], lead()["items"][0]["sub"]), (1, "Cela appartient au client.", "au client"))
        self.add("steps", process_id=p, name="Choisir la méthode", leaves="nothing")
        self.assertEqual((lead()["count"], lead()["lead"]), (2, "Gardées par les experts\u00a0: 1. Au client\u00a0: 1."))
        self.assertEqual([i["sub"] for i in lead()["items"]], ["", "au client"])  # what the experts keep comes first

    def test_everything_new_comes_back_from_an_assistant(self):
        _p, s, _a = self.tree()
        self.call("PATCH", "/steps/{}".format(s), {"leaves": "pieces"})
        words = {"pace": "Chaque semaine", "borrows": "Un expert", "skips": "Les vagues", "fences": "Aucune donnée d'un client"}
        self.add("pilots", **APART, **words)
        doc = self.call("GET", "/rt/export")
        same = self.call("POST", "/rt/import", {"file": json.dumps(doc), "mode": "preview"})["counts"]
        self.assertEqual({k: v for k, v in same.items() if v}, {"same": 5})
        self.setUp()  # an empty Space
        applied = self.call("POST", "/rt/import", {"file": json.dumps(doc), "mode": "apply"})
        self.assertEqual(applied["refused"], 0, applied)
        m = self.model()
        self.assertEqual((m["steps"][0]["leaves"], {k: m["pilots"][0][k] for k in words}), ("pieces", words))

    def test_the_ground_as_csv_says_what_may_leave(self):
        _p, s, _a = self.tree()
        self.call("PATCH", "/steps/{}".format(s), {"leaves": "nothing"})
        head, row = [line.split(";") for line in self.call("GET", "/export/fit.csv").strip().splitlines()]
        self.assertEqual((head[-1], row[-1]), ("Peut sortir", "Rien : les experts le gardent"))


if __name__ == "__main__":
    unittest.main()
