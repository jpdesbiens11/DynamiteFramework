"""0.6.0 (D-F-037): the tree of a whole company. Its secondary functions only gather processes, and each tertiary one is a process: everything goes down
one level. And the hybrid functions that a person drew in Diamond beside the ones they improve: one work of the site, counted once."""
import csv
import io

from core import db
from modules.headframe import hooks
from tests.test_headframe_branches import BranchCase


class CompanyCase(BranchCase):
    """A bike workshop, invented. F2 and F9 gather processes; F3, F7, F10 and F12 are the processes; F4, F5, F8 and F11 their steps; F6 is a hybrid."""

    def company(self):
        self.f1 = self.function("Garder les vélos du quartier sur la route", primary=True)
        self.f2 = self.function("Accueillir les clients", self.f1)
        self.f3 = self.function("Répondre à une demande", self.f2, notes="Au comptoir.")
        self.f4 = self.function("Noter le problème", self.f3, ftype="technique")
        self.f5 = self.function("Donner un prix", self.f3, ftype="technique", notes="De tête.")
        self.f6 = self.function("Hybride · proposer un prix depuis la photo", self.f3, ftype="technique")
        self.f7 = self.function("Rendre un vélo", self.f2)
        self.f8 = self.function("Expliquer la réparation", self.f7, ftype="technique")
        self.f9 = self.function("Réparer", self.f1)
        self.f10 = self.function("Réparer une roue", self.f9)
        self.f11 = self.function("Démonter la roue", self.f10, ftype="technique")
        self.f12 = self.function("Commander des pièces", self.f9)

    def risk(self, title, function, **more):
        return self.diamond("/risks", dict({"title": title, "function_id": function, "probability": 4, "impact": 5}, **more))["created"]

    def ask(self, fid, first=None, expect=200):
        return self.call("GET", "/diamond/{}{}".format(fid, "?first={}".format(first) if first else ""), expect=expect)

    def seen(self):
        return self.call("GET", "/diamond")

    def made(self, said):
        return tuple(said["count"][k] for k in ("processes", "steps", "activities"))


class WhichLevelTest(CompanyCase):
    def test_the_first_time_a_person_says_which_function_is_the_process(self):
        self.company()
        said = self.ask(self.f2)
        self.assertEqual(said["first"], {"level": 2, "ask": True, "top": {"code": "F2", "text": "Accueillir les clients"},
                                         "under": [{"code": "F3", "text": "Répondre à une demande"}, {"code": "F7", "text": "Rendre un vélo"}]})
        self.assertEqual((said["state"], self.made(said)), ("free", (1, 2, 3)))
        said = self.ask(self.f2, 3)
        self.assertEqual((said["state"], said["first"]["level"], self.made(said)), ("gather", 3, (2, 3, 3)))
        self.assertEqual([[g["code"] for g in said["new"][k]] for k in ("processes", "steps", "activities")], [["F3", "F7"], ["F4", "F5", "F8"], []])
        self.assertEqual(self.seen()["functions"], {})  # a question writes nothing

    def test_each_tertiary_function_becomes_a_process(self):
        self.company()
        before = self.original()
        self.make(self.f2, first=3, area="Service après-vente", nature="support")
        m = self.model()
        self.assertEqual([(p["name"], p["purpose"], p["notes"], p["area"], p["nature"]) for p in m["processes"]],
                         [("Répondre à une demande", "Accueillir les clients", "Au comptoir.", "Service après-vente", "support"), ("Rendre un vélo", "Accueillir les clients", "", "Service après-vente", "support")])
        self.assertEqual([(s["name"], s["process_id"], s["description"]) for s in m["steps"]], [("Noter le problème", m["processes"][0]["id"], ""), ("Donner un prix", m["processes"][0]["id"], "De tête."),
                                                                                               ("Expliquer la réparation", m["processes"][1]["id"], "")])
        self.assertEqual([(a["name"], a["step_id"]) for a in m["activities"]], [(s["name"], s["id"]) for s in m["steps"]])  # a step that nobody described further
        self.assertEqual([[d["code"] for d in r["diamond"]] for r in m["processes"]], [["F3"], ["F7"]])
        self.assertEqual(self.original(), before)
        family = self.seen()["functions"][str(self.f2)]
        self.assertEqual((family["state"], [(i["code"], i["name"]) for i in family["items"]], family["todo"]), ("gather", [("P-1", "Répondre à une demande"), ("P-2", "Rendre un vélo")], 0))
        self.make(self.f2)  # pressed twice, it adds nothing
        self.assertEqual([len(self.model()[k]) for k in ("processes", "steps", "activities")], [2, 3, 3])

    def test_what_is_at_the_site_answers_for_the_rest(self):
        self.company()
        self.make(self.f3, first=3, runs_per_year=300, lead_before=2)
        m = self.model()
        self.assertEqual([(p["name"], p["runs_per_year"], p["lead_before"]) for p in m["processes"]], [("Répondre à une demande", 300, 2)])
        self.assertEqual([(s["name"]) for s in m["steps"]], ["Noter le problème", "Donner un prix"])
        said = self.ask(self.f7)  # same branch: no question
        self.assertEqual((said["first"]["level"], said["first"]["ask"], self.made(said)), (3, False, (1, 1, 1)))
        said = self.ask(self.f9)  # another branch: the answer is proposed, and a person may change it
        self.assertEqual((said["first"]["level"], said["first"]["ask"], self.made(said)), (3, True, (2, 1, 1)))
        self.assertEqual(self.made(self.ask(self.f9, 2)), (1, 2, 2))
        self.assertIn("les fonctions tertiaires de F2 y sont des processus", self.ask(self.f2, 2, expect=409)["error"])
        self.assertEqual([(r["code"], r["at"]) for r in m["branches"]["rows"]], [("P-1", "site"), ("F7", "diamond"), ("F9", "diamond")])
        self.make(self.f2)
        self.assertEqual(self.names("processes"), ["Répondre à une demande", "Rendre un vélo"])

    def test_a_step_brings_its_process_and_not_the_function_that_gathers(self):
        self.company()
        self.make(self.f4, first=3)
        self.assertEqual([self.names(k) for k in ("processes", "steps", "activities")], [["Répondre à une demande"], ["Noter le problème"], ["Noter le problème"]])
        self.assertEqual(self.seen()["functions"][str(self.f2)]["todo"], 3)  # the other step, the other process and its step

    def test_a_secondary_function_with_nothing_under_it_is_a_process(self):
        self.company()
        alone = self.function("Tenir les comptes", self.f1)
        self.make(self.f2, first=3)
        said = self.ask(alone)
        self.assertEqual((said["first"]["level"], said["first"]["ask"], self.made(said)), (2, False, (1, 0, 0)))
        self.assertIn("first « 3 » impossible", self.ask(alone, 3, expect=400)["error"])
        self.make(alone)
        self.assertEqual(self.names("processes")[-1], "Tenir les comptes")
        for wrong in ("4", "x"):
            self.assertIn("Correctif", self.ask(self.f9, wrong, expect=400)["error"])

    def test_what_is_true_of_one_process_is_not_written_on_several(self):
        self.company()
        said = self.make(self.f2, expect=400, first=3, runs_per_year=300)["error"]
        self.assertTrue("il y en aurait 2" in said and "Correctif" in said, said)
        self.assertEqual(self.model()["processes"], [])

    def test_the_risk_of_the_whole_branch_stays_in_diamond(self):
        self.company()
        self.risk("Un client part ailleurs", self.f2)
        self.risk("Le prix est faux", self.f5)
        self.diamond("/dfmea/rows", {"failure_mode": "Personne au comptoir", "function_id": self.f2})
        said = self.ask(self.f2, 3)
        self.assertEqual((said["count"]["risks"], said["left"]["gather"], said["left"]["whole"]), (1, 1, 1))
        self.make(self.f2, first=3)
        m = self.model()
        self.assertEqual([(r["title"], r["step_id"], r["process_id"]) for r in m["risks"]], [("Le prix est faux", m["steps"][1]["id"], m["processes"][0]["id"])])
        self.assertEqual(self.ask(self.f2)["todo"], 0)

    def test_the_same_names_are_linked_one_level_lower(self):
        self.company()
        p = self.add("processes", name="Répondre à une demande")
        self.add("steps", process_id=p, name="Donner un prix")
        q = self.add("processes", name="Commander des pièces")
        self.assertEqual({k: v["code"] for k, v in self.seen()["twins"].items()}, {str(self.f3): "P-1", str(self.f5): "E-1", str(self.f12): "P-2"})
        self.assertEqual(self.call("POST", "/diamond/match")["matched"]["functions"], 3)
        there = self.seen()["functions"]
        self.assertEqual([(there[str(f)]["state"], [i["code"] for i in there[str(f)]["items"]]) for f in (self.f2, self.f9)], [("gather", ["P-1"]), ("gather", ["P-2"])])
        self.assertEqual(self.ask(self.f2)["new"]["processes"], [{"code": "F7", "text": "Rendre un vélo"}])
        self.assertEqual({d["code"] for r in self.model()["processes"] for d in r["diamond"]}, {"F3", "F12"})
        self.call("POST", "/processes/{}/archive".format(q))  # set aside on purpose: the button of the whole branch does not bring it back
        self.assertNotIn(str(self.f9), self.seen()["functions"])

    def test_the_list_offers_both_levels_until_the_site_answers(self):
        self.company()
        p = self.add("processes", name="Le comptoir")
        kinds = lambda: [self.seen()["tree"][str(f)][2] for f in (self.f2, self.f3, self.f4)]  # noqa: E731
        self.assertEqual(kinds(), [["processes"], ["steps", "processes"], ["activities", "steps"]])
        self.call("POST", "/diamond/{}/link".format(self.f3), {"table": "processes", "id": p})
        self.assertEqual(kinds(), [[], ["processes"], ["steps"]])
        said = self.call("POST", "/diamond/{}/link".format(self.f2), {"table": "processes", "id": p}, expect=400)["error"]
        self.assertIn("F2 rassemble des processus", said)
        self.assertEqual(self.ask(self.f4)["new"], {"processes": [], "steps": [{"code": "F4", "text": "Noter le problème"}], "activities": []})

    def test_a_function_that_leaves_its_place_asks_for_its_link(self):
        self.company()
        self.make(self.f9, first=3)
        self.diamond("/functions/{}".format(self.f12), {"ftype": "technique"}, method="PATCH")
        self.diamond("/functions/{}/move".format(self.f12), {"parent_id": self.f10})  # a process can not hang under another one
        self.assertEqual(self.seen()["functions"][str(self.f12)]["state"], "moved")
        self.assertEqual(self.ask(self.f9)["aside"], ["F12"])
        self.assertIn("a changé de place", self.ask(self.f12, expect=409)["error"])


class LargeBranchTest(CompanyCase):
    def figures(self, name, before, after, runs, effort):
        m = self.model()
        p = next(p for p in m["processes"] if p["name"] == name)
        self.call("PATCH", "/processes/{}".format(p["id"]), {"runs_per_year": runs})
        steps = [s for s in m["steps"] if s["process_id"] == p["id"]]
        for s in steps:
            self.call("PATCH", "/steps/{}".format(s["id"]), {"effort": effort})
            for a in m["activities"]:
                if a["step_id"] == s["id"]:
                    self.call("PATCH", "/activities/{}".format(a["id"]), {"hours_before": before, "hours_after": after})

    def test_what_a_large_branch_brings_is_the_sum_of_its_processes(self):
        self.company()
        self.call("PUT", "/settings", {"hourly_rate": 50})
        self.make(self.f2, first=3)
        self.make(self.f9, first=3)
        self.figures("Répondre à une demande", 1, 0.5, 300, 4)   # two steps: 300 h a year
        self.figures("Rendre un vélo", 1, 0, 400, 1)             # one step: 400 h a year
        self.figures("Réparer une roue", 2, 1.5, 100, 2)         # one step: 50 h a year
        d = self.branches()
        self.assertEqual([(g["code"], g["processes"], g["year"]["freed"], g["money"]["net"], g["blind"]) for g in d["groups"]],
                         [("F2", ["P-2", "P-1"], 700, 35000, 0), ("F9", ["P-3", "P-4"], 50, 2500, 1)])  # its processes too, the best first; the one without hours is said
        self.assertGreater(d["groups"][0]["priority"], d["groups"][1]["priority"])
        self.assertEqual({r["code"]: r["group"] for r in d["rows"]}, {"P-1": "F2", "P-2": "F2", "P-3": "F9", "P-4": "F9"})
        seen = self.seen()["functions"][str(self.f2)]["fact"]
        self.assertEqual((seen["year"], seen["money"]), (d["groups"][0]["year"], d["groups"][0]["money"]))  # one calculation, in the panel and on the page
        self.call("PATCH", "/processes/{}".format(next(p["id"] for p in self.model()["processes"] if p["name"] == "Rendre un vélo")), {"nature": "innovate"})
        after = self.branches()["groups"][0]
        self.assertEqual((after["code"], after["year"]["freed"]), ("F2", 700))
        self.assertLess(after["priority"], d["groups"][0]["priority"])  # what innovates is counted, and does not rank

    def test_the_spreadsheet_and_the_assistant_know_them(self):
        self.company()
        self.make(self.f2, first=3)
        rows = list(csv.DictReader(io.StringIO(self.admin("GET", self.base + "/export/branches.csv")[1]), delimiter=";"))
        self.assertEqual([(r["Branche"], r["Grande branche"], r["Où"]) for r in rows], [("P-1", "F2", "Forge"), ("P-2", "F2", "Forge"), ("F9", "", "Diamond")])
        with db.connect() as conn:
            seen = hooks.bot_summary(conn, self.pid, self.key, lambda path, code="", note="": "{}@{}".format(path, code))
        self.assertEqual([(g["code"], g["processes_best_first"], g["priority"], g["url"]) for g in seen["large_branches"]], [("F2", ["P-1", "P-2"], None, "#/diamond/{}/ftree@F2".format(self.key))])

    def test_without_them_the_page_does_not_speak_of_it(self):
        self.branch()
        self.make(self.f2)
        self.assertEqual(self.branches()["groups"], [])


class HybridTest(CompanyCase):
    def test_a_hybrid_function_shares_the_version_of_the_one_it_improves(self):
        self.company()
        self.make(self.f2, first=3)
        self.assertNotIn("Hybride · proposer un prix depuis la photo", self.names("steps"))
        there = self.seen()["functions"]
        self.assertEqual([(there[str(f)]["code"], there[str(f)]["of"], there[str(f)]["todo"]) for f in (self.f5, self.f6)], [("E-2", "", 0), ("E-2", "F5", 0)])
        self.assertEqual([d["code"] for d in self.model()["steps"][1]["diamond"]], ["F5", "F6"])
        self.assertIn("Correctif", self.call("POST", "/diamond/{}/unlink".format(self.f6), expect=404)["error"])  # no link to undo: its name says it

    def test_the_button_on_a_hybrid_makes_the_version_of_the_one_it_improves(self):
        self.company()
        said = self.ask(self.f6, 3)
        self.assertEqual((said["function"]["code"], [g["code"] for g in said["new"]["steps"]]), ("F5", ["F5"]))
        self.make(self.f6, first=3)
        self.assertEqual((self.names("steps"), self.seen()["functions"][str(self.f6)]["code"]), (["Donner un prix"], "E-1"))

    def test_its_tool_serves_the_new_way_only_and_its_risk_comes_along(self):
        self.company()
        self.brick("Calculette", self.f5, kind="existing")
        self.brick("Assistant IA de prix", self.f6, kind="existing")
        self.risk("L'IA se trompe de prix", self.f6)
        self.make(self.f2, first=3)
        m = self.model()
        name, act = {t["id"]: t["name"] for t in m["tools"]}, next(a for a in m["activities"] if a["name"] == "Donner un prix")
        self.assertEqual(([name[t] for t in act["tools_before"]], sorted(name[t] for t in act["tools_after"])), (["Calculette"], ["Assistant IA de prix", "Calculette"]))
        self.assertEqual((act["actor_before"], act["actor_after"]), ("human", "both"))
        self.assertEqual([(r["title"], r["step_id"]) for r in m["risks"]], [("L'IA se trompe de prix", act["step_id"])])
        self.assertEqual(self.ask(self.f2)["todo"], 0)

    def test_linked_by_hand_it_stands_alone_and_undone_it_shares_again(self):
        self.company()
        self.make(self.f2, first=3)
        self.call("POST", "/diamond/{}/link".format(self.f6), {"table": "steps", "id": self.model()["steps"][0]["id"]})
        self.assertEqual([self.seen()["functions"][str(self.f6)][k] for k in ("code", "of")], ["E-1", ""])
        self.call("POST", "/diamond/{}/unlink".format(self.f6))
        self.assertEqual([self.seen()["functions"][str(self.f6)][k] for k in ("code", "of")], ["E-2", "F5"])

    def test_a_hybrid_process_is_not_one_more_branch(self):
        self.company()
        self.function("Hybride · rendre un vélo avec son historique", self.f2)
        self.make(self.f2, first=3)
        self.assertEqual(self.names("processes"), ["Répondre à une demande", "Rendre un vélo"])
        self.assertEqual([r["code"] for r in self.branches()["rows"] if r["at"] == "diamond"], ["F9"])
        self.assertEqual([i["code"] for i in self.seen()["functions"][str(self.f2)]["items"]], ["P-1", "P-2"])

    def test_only_the_name_says_it(self):
        self.branch()
        first = self.function("Hybride sans originale", self.f1, index=0)  # nothing before it: a function like the others
        self.function("Hybrider deux maillages", self.f3, ftype="technique")  # a verb
        self.make(self.f2)
        self.assertEqual(self.names("activities")[:3], ["Lancer les cas", "Lire les écarts", "Hybrider deux maillages"])
        self.make(first)
        self.assertEqual(self.names("processes"), ["Vérifier un solveur", "Hybride sans originale"])
