"""0.2.0 through the routes, on a real server: the option that is kept, the lessons, the phases of the site, the advice, the exports, the slides
for the management and their PowerPoint file, the round trip of « ↔ IA »."""
import io
import json
import re
import unittest
import zipfile
from pathlib import Path
from xml.dom import minidom

from tests.server import PASSWORD, Client
from tests.test_headframe_api import HeadframeCase

GOOD = {"fit_repeat": 2, "fit_digital": 2, "fit_data": 2, "fit_check": 2, "fit_error": 1}
QUIZ = "# Quiz : Juger un résultat\npass: 60\n## Qui signe ?\n- [ ] L'agent\n- [x] Une personne\n## Combien de cas refaire ?\n- [x] Un sur dix\n- [ ] Aucun\n"


class AiCase(HeadframeCase):
    def web(self, tool=None, **more):
        return self.add("options", **dict({"name": "Abonnement web", "place": "web", "tool_id": tool, "seats": 5, "seat_month": 20, "data_ok": "yes",
                                           "source": "https://exemple.test/prix", "price_date": "2026-12-01"}, **more))

    def one(self, table, item_id):
        return next(r for r in self.model()[table] if r["id"] == item_id)

    def key(self):
        return next(p["key"] for p in self.admin("GET", "/api/projects")[1]["projects"] if p["id"] == self.pid)

    def advice(self, page):
        return " | ".join(a["text"] for a in self.model()["advice"] if a["page"] == page)


class UnknownIsNotZeroTest(AiCase):
    def test_a_sum_of_nothing_is_unknown(self):
        t = self.model()["totals"]
        self.assertEqual([t[k] for k in ("tool_cost_year", "investment", "client_year", "money_year", "balance_year", "payback_months")], [None] * 6)
        self.add("tools", name="Outil gratuit", annual_cost=0)
        t = self.model()["totals"]
        self.assertEqual((t["tool_cost_year"], t["investment"], t["balance_year"]), (0, None, None))  # free, and known to be; what it brings is not

    def test_a_gain_without_an_amount_waits_for_one(self):
        self.tree()
        g = self.add("gains", title="Un contrat gardé", kind="client_kept", evidence="À demander")
        m = self.model()
        self.assertEqual((m["gains"][0]["value"], m["totals"]["client_year"], m["totals"]["balance_year"]), (None, None, None))
        self.assertIn("montant à chiffrer", self.advice("gains"))
        slide = next(s for s in self.call("GET", "/strategy")["slides"] if s["key"] == "gains")
        self.assertIn("à chiffrer", json.dumps(slide, ensure_ascii=False))
        self.assertIn("Un contrat gardé", self.call("GET", "/export/gains.csv"))
        self.call("PATCH", "/gains/{}".format(g), {"amount": 1000, "confidence": 40})
        self.assertEqual((self.model()["totals"]["client_year"], "montant à chiffrer" in self.advice("gains")), (400, False))


class CompareFunctionsTest(AiCase):
    def test_one_function_has_nothing_to_be_compared_with(self):
        _p, s, _a = self.tree()
        self.assertNotIn("Une seule fonction", self.advice("fit"))  # its own five questions come first
        self.call("PATCH", "/steps/{}".format(s), GOOD)
        self.assertIn("Une seule fonction", self.advice("fit"))
        other = self.add("processes", name="Répondre à un client", area="Livraison et support client")
        self.add("steps", process_id=other, name="Trier les demandes", **GOOD)
        self.assertNotIn("Une seule fonction", self.advice("fit"))


class OptionTest(AiCase):
    def test_the_option_kept_gives_its_cost_to_the_tool(self):
        self.call("PUT", "/settings", {"hourly_rate": 100})
        tool = self.add("tools", name="Assistant", kind="assistant")
        first, second = self.web(tool, setup_hours=3), self.web(tool, name="Autre", seat_month=30)
        self.assertTrue(self.call("POST", "/options/{}/choose".format(first))["cost_known"])
        self.assertEqual((self.one("tools", tool)["annual"], self.one("tools", tool)["setup"]), (1200, 300))
        self.call("POST", "/options/{}/choose".format(second))  # one at a time: the first goes back to the comparison
        self.assertEqual([self.one("options", i)["status"] for i in (first, second)], ["idea", "chosen"])
        self.assertEqual((self.one("tools", tool)["annual"], self.one("tools", tool)["annual_cost"]), (1800, None))  # 0.7.3: read where it stands, never copied

    def test_neither_the_form_nor_the_rule_on_data_can_be_bypassed(self):
        self.tree()
        tool = self.add("tools", name="Assistant", kind="assistant")
        o = self.web(tool, status="chosen")
        self.assertEqual(self.one("options", o)["status"], "idea")
        self.call("PATCH", "/options/{}".format(o), {"data_ok": "no"})
        self.assertIn("Correctif", self.call("POST", "/options/{}/choose".format(o), expect=409)["error"])
        self.assertIn("la règle sur les données l'interdit", self.advice("options"))
        self.assertIn("Correctif", self.call("POST", "/options/{}/status".format(o), {"status": "chosen"}, expect=400)["error"])
        self.call("POST", "/options/{}/status".format(o), {"status": "dropped"})
        self.assertNotIn("la règle sur les données l'interdit", self.advice("options"))

    def test_an_unknown_cost_is_never_written_as_free(self):
        self.tree()
        tool = self.add("tools", name="Assistant", kind="assistant")
        o = self.add("options", name="API sans prix", place="api", tool_id=tool, data_ok="yes")
        self.assertFalse(self.call("POST", "/options/{}/choose".format(o))["cost_known"])
        self.assertIsNone(self.one("tools", tool)["annual"])
        self.assertIn("le coût reste inconnu", self.advice("options"))

    def test_only_what_answers_the_same_need_is_compared(self):
        a, b = self.add("tools", name="Assistant", kind="assistant"), self.add("tools", name="Agent", kind="agent")
        self.web(a), self.web(a, name="Moins cher", seat_month=10), self.web(b, name="Autre besoin", seat_month=1)
        groups = {g["tool_id"]: g for g in self.model()["compared"]}
        self.assertEqual([x["code"] for x in groups[a]["leaders"]["1"]], ["M-2"])
        self.assertEqual((len(groups[b]["options"]), groups[b]["leaders"]["1"]), (1, []))

    def test_an_old_price_is_said(self):
        self.tree()
        self.web(price_date="2025-01-01")
        self.assertIn("prix vérifié il y a plus de 90 jours", self.advice("options"))


class LessonTest(AiCase):
    def lesson(self, **more):
        _p, s, _a = self.tree()
        f = self.add("trainings", **dict({"title": "Juger un résultat", "step_id": s, "people": 4, "hours": 2}, **more))
        self.call("POST", "/trainings/{}/topic".format(f), {"content": "Une page qui dit quoi regarder.", "quiz_md": QUIZ})
        return f

    def test_a_lesson_lives_in_training_with_its_test(self):
        self.call("PUT", "/settings", {"hourly_rate": 50})
        t = self.one("trainings", self.lesson())
        self.assertEqual((t["hours_total"], t["cost"], t["left"], t["topic"]["code"], t["topic"]["questions"]), (8, 400, 4, "F-1", 2))
        self.assertEqual((t["topic"]["started"], t["topic"]["passed"]), (None, None))  # fewer than three people: hidden
        seen = self.admin("GET", "/api/training/topics")[1]
        self.assertNotIn("Juger un résultat", [x["title"] for x in seen["topics"]])  # not a topic of the whole company
        mine = next(s for s in seen["lessons"] if s["space"] == self.key())
        self.assertEqual([x["title"] for x in mine["topics"]], ["Juger un résultat"])

    def test_a_person_adds_the_lesson_to_their_own_plan(self):
        f = self.lesson()
        self.call("POST", "/trainings/{}/plan".format(f))
        self.assertEqual(self.admin("POST", self.base + "/trainings/{}/plan".format(f))[0], 409)  # already there
        empty = self.add("trainings", title="Sans contenu")
        self.assertIn("n'a pas encore de contenu", self.call("POST", "/trainings/{}/plan".format(empty), expect=409)["error"])

    def test_a_stranger_cannot_reach_the_lesson(self):
        f = self.lesson()
        topic = self.one("trainings", f)["topic"]["id"]
        name = "curieux{}".format(self.pid)
        made = self.admin("POST", "/api/admin/users", {"username": name, "display_name": "Curieux"})[1]
        stranger, first = Client(self.port), made.get("temp_password") or "admin"
        self.assertEqual(stranger.login(name, first), 200)
        stranger("POST", "/api/me/password", {"old_password": first, "new_password": PASSWORD})
        self.assertIn(stranger("POST", self.base + "/trainings/{}/plan".format(f))[0], (403, 404))
        self.assertNotIn(self.key(), [s["space"] for s in stranger("GET", "/api/training/topics")[1]["lessons"]])
        status, answer = stranger("POST", "/api/training/plan/{}/items".format(made["user"]["id"]), {"topic_id": topic})
        self.assertEqual((status, "introuvable" in str(answer)), (400, True), answer)  # its existence is not told

    def test_the_answers_of_a_test_are_not_shown_to_who_only_reads(self):
        f, name = self.lesson(), "lecteur{}".format(self.pid)
        made = self.admin("POST", "/api/admin/users", {"username": name, "display_name": "Lecteur"})[1]
        self.assertEqual(self.admin("PUT", "/api/admin/projects/{}/members/{}".format(self.pid, made["user"]["id"]), {"role": "reader"})[0], 200)
        reader, first = Client(self.port), made.get("temp_password") or "admin"
        self.assertEqual(reader.login(name, first), 200)
        reader("POST", "/api/me/password", {"old_password": first, "new_password": PASSWORD})
        seen = next(t for t in reader("GET", self.base)[1]["trainings"] if t["id"] == f)["topic"]
        self.assertEqual((seen["content"], seen["questions"], seen["quiz_md"]), ("Une page qui dit quoi regarder.", 2, ""))
        for address in ("/rt/export?sections=trainings", "/rt/prompt?mode=review&sections=trainings"):
            status, answer = reader("GET", self.base + address)
            self.assertEqual((status, "Une page qui dit" in str(answer), "Combien de cas refaire" in str(answer)), (200, True, False), address)
        self.assertIn("Combien de cas refaire", self.one("trainings", f)["topic"]["quiz_md"])  # who writes it keeps it
        self.assertEqual(reader("POST", self.base + "/trainings/{}/plan".format(f))[0], 200)  # and a reader learns too

    def test_a_broken_quiz_is_refused_with_its_line(self):
        f = self.add("trainings", title="Avec un test")
        answer = self.call("POST", "/trainings/{}/topic".format(f), {"quiz_md": "# Quiz\n## Une question sans réponse\n"}, expect=400)
        self.assertIn("Correctif", answer["error"])
        self.assertIn("Rien à enregistrer", self.call("POST", "/trainings/{}/topic".format(f), {}, expect=400)["error"])


class RolloutTest(AiCase):
    """The seven phases of the building site (0.4.0, D-F-033). A phase holds the checks that the other pages settle."""
    def row(self):
        return self.model()["rollout"]["steps"][0]

    def checks(self):
        return {k: c["state"] for k, c in self.row()["checks"].items()}

    def phases(self):
        return [p["state"] for p in self.row()["phases"].values()]

    def test_a_step_goes_through_the_site_in_order(self):
        p, s, a = self.tree()
        self.assertEqual(list(self.row()["phases"]), ["survey", "plans", "budget", "safety", "sample", "works", "handover"])
        self.assertEqual((self.phases(), self.row()["next"], self.row()["settled"]), (["ok", "todo", "todo", "todo", "todo", "todo", "todo"], "plans", 1))
        self.call("PATCH", "/steps/{}".format(s), dict(GOOD, leaves="rule"))
        self.assertEqual((self.phases()[1], self.row()["phases"]["plans"]["text"]), ("doing", "A-1 : avec quel outil\u00a0?"))
        tool = self.add("tools", name="Agent", kind="agent")
        self.call("PATCH", "/activities/{}".format(a), {"tools_after": [tool]})
        o = self.web(tool)
        self.assertEqual((self.phases()[1:3], self.row()["phases"]["budget"]["page"]), (["ok", "doing"], "options"))
        self.call("POST", "/options/{}/choose".format(o))
        self.assertEqual(self.row()["phases"]["budget"], {"state": "doing", "text": "Dans aucune vague", "page": "priorities", "focus": "E-1"})  # the tool is kept, the schedule is not
        wave = self.add("waves", name="Vague 1")
        self.call("PUT", "/steps/{}/wave".format(s), {"wave_id": wave})
        self.assertEqual((self.row()["phases"]["budget"]["state"], self.row()["phases"]["budget"]["text"], self.row()["next"]), ("ok", "O-1 · V-1", "safety"))
        self.add("risks", title="Petit risque", probability=1, impact=2, step_id=s)
        pilot = self.add("pilots", name="Un cas", step_id=s, stage="running")
        self.assertEqual((self.phases()[3:5], self.row()["next"]), (["ok", "doing"], "sample"))
        self.call("PATCH", "/pilots/{}".format(pilot), {"stage": "done", "decision": "extend"})
        self.add("trainings", title="Juger", step_id=s, status="done")
        self.assertEqual((self.phases()[4:6], self.row()["phases"]["works"]["text"]), (["ok", "doing"], "V-1 : planifiée"))  # people are trained, the wave has not started
        self.high_risk(s, p)
        self.assertEqual((self.phases()[3], self.row()["next"]), ("todo", "safety"))  # high, and no test: the site goes back to its safety

    def test_the_survey_asks_for_the_hours_of_today(self):
        """Before anything changes: what is done, how long it takes, how often."""
        p = self.add("processes", name="Répondre")
        s = self.add("steps", process_id=p, name="Trier")
        survey = lambda: [self.row()["phases"]["survey"][k] for k in ("state", "text", "page")]
        self.assertEqual(survey(), ["todo", "Activités à décrire", "tree"])
        a = self.add("activities", step_id=s, name="Lire", actor_before="human", actor_after="human")
        self.assertEqual(survey(), ["doing", "A-1 : heures d'aujourd'hui à donner", "compare"])
        self.call("PATCH", "/activities/{}".format(a), {"hours_before": 1, "hours_after": 1})
        self.assertEqual(survey(), ["doing", "P-1 : combien de fois par an\u00a0?", "tree"])
        self.call("PATCH", "/processes/{}".format(p), {"runs_per_year": 12})
        self.assertEqual(survey(), ["ok", "1 activité(s) et leurs heures", "compare"])

    def test_the_plans_stop_on_an_ai_that_nobody_checks(self):
        _p, s, a = self.tree()
        self.call("PATCH", "/steps/{}".format(s), GOOD)
        self.call("PATCH", "/activities/{}".format(a), {"checkpoint": ""})
        self.assertEqual((self.row()["phases"]["plans"]["state"], self.row()["phases"]["plans"]["text"], self.row()["next"]), ("stop", "A-1 : personne ne vérifie l'IA", "plans"))

    def test_a_step_that_nobody_described_is_not_said_to_need_nothing(self):
        """0.2.1 (D-F-026): without an activity, it read « no new tool, no AI, nothing to learn », and the slide counted it as settled."""
        p = self.add("processes", name="Répondre")
        s = self.add("steps", process_id=p, name="Trier")
        said = lambda: [[self.row()["checks"][k][x] for x in ("state", "text", "page")] for k in ("tool", "pilot", "people")]
        self.assertEqual(said(), [["todo", "Activités à décrire", "tree"]] * 3)
        self.assertEqual([c["skip"] + c["ok"] for c in self.model()["rollout"]["counts"].values()], [0] * 7)
        self.add("activities", step_id=s, name="Lire la demande", actor_before="human", actor_after="human")
        self.assertEqual([self.checks()[k] for k in ("tool", "pilot", "people")], ["skip"] * 3)  # described: nothing changes, and it is known
        self.assertEqual(self.row()["phases"]["sample"]["state"], "skip")

    def test_the_budget_names_the_tool_left_to_choose(self):
        _p, _s, a = self.tree()
        priced, free, unknown = self.add("tools", name="Assistant", kind="assistant"), self.add("tools", name="Libre", annual_cost=0), self.add("tools", name="Sans prix")
        self.call("PATCH", "/activities/{}".format(a), {"tools_after": [priced, free, unknown]})
        o = self.web(priced)
        gate = lambda: self.row()["checks"]["tool"]
        self.assertEqual((gate()["text"], gate()["focus"]), ("O-1 : 1 option(s) à comparer", "M-1"))
        self.assertEqual(self.model()["totals"]["tools_unpriced"], ["O-1", "O-3"])
        self.call("POST", "/options/{}/choose".format(o))
        self.assertEqual((gate()["text"], gate()["focus"]), ("Comparez les options de O-3", "O-3"))
        self.call("PATCH", "/tools/{}".format(unknown), {"status": "pilot"})
        self.assertEqual((gate()["text"], gate()["state"]), ("À essayer ou à adopter : O-2", "todo"))
        self.call("PATCH", "/tools/{}".format(free), {"status": "adopted"})
        self.assertEqual(gate()["state"], "ok")

    def test_a_no_blocks_the_step_and_is_the_next_thing_to_do(self):
        _p, s, _a = self.tree()
        self.call("PATCH", "/steps/{}".format(s), dict(GOOD, fit_data=0))
        self.call("POST", "/pilots", {"name": "Un cas", "step_id": s, "stage": "done", "decision": "extend"})
        self.assertEqual((self.phases()[1], self.phases()[4], self.row()["next"]), ("stop", "ok", "plans"))  # further phases are done: the blocked one speaks first
        self.assertIn("Préparez les données", self.advice("fit"))

    def test_of_two_demonstrations_the_most_advanced_speaks(self):
        _p, s, _a = self.tree()
        self.add("pilots", name="Arrêté", step_id=s, stage="done", decision="stop")
        self.assertEqual(self.checks()["pilot"], "stop")
        self.add("pilots", name="En cours", step_id=s, stage="running")
        self.assertEqual(self.checks()["pilot"], "doing")
        self.add("pilots", name="Étendu", step_id=s, stage="done", decision="extend")
        self.assertEqual(self.checks()["pilot"], "ok")


class StrategyTest(AiCase):
    def file(self, lang, words=None):
        """The .pptx as bytes (the client of the tests reads text only)."""
        import urllib.request
        request = urllib.request.Request(self.admin.base + self.base + "/strategy.pptx", method="POST", data=json.dumps({"lang": lang, "words": words or {}}).encode("utf-8"), headers={
            "Content-Type": "application/json", "X-Requested-With": "fetch", "X-CSRF-Token": self.admin.csrf, "Origin": self.admin.base})
        with self.admin.opener.open(request) as resp:
            return resp.headers["Content-Disposition"], zipfile.ZipFile(io.BytesIO(resp.read()))

    def full(self):
        p, s, a = self.tree()
        self.call("PATCH", "/steps/{}".format(s), GOOD)
        self.call("PUT", "/settings", {"hourly_rate": 100, "message": "Commencer par les essais : tout s'y vérifie.", "decision": "Approuver la vague 1.", "audience": "Direction"})
        tool = self.add("tools", name="Agent <local>", kind="agent")
        self.call("PATCH", "/activities/{}".format(a), {"tools_after": [tool]})
        self.web(tool), self.web(tool, name="Autre & plus cher", seat_month=30)
        pilot = self.add("pilots", name="Un cas thermique", step_id=s)
        self.add("criteria", pilot_id=pilot, name="Heures", target=5, unit="h")
        self.add("trainings", title="Juger un résultat", step_id=s, people=4, hours=2)
        self.high_risk(s, p)
        self.add("waves", name="Vague 1")
        self.add("challenges", title="De petites équipes livrent plus vite", force=4, processes=[p])
        self.call("PATCH", "/steps/{}".format(s), {"leaves": "pieces"})
        self.add("pilots", name="Un produit simple", mode="disruptive", separate_team=True, partner="Une petite écurie", fences="Aucune donnée d'un client.")

    def test_a_slide_without_data_is_not_shown_and_the_page_says_what_is_missing(self):
        deck = self.call("GET", "/strategy")
        self.assertEqual([s["key"] for s in deck["slides"]], ["cover", "essential"])
        self.assertEqual([m["page"] for m in deck["missing"]], ["challenges", "fit", "tree", "options", "priorities", "risks", "pilots", "training", "gains", "strategy"])
        self.add("pilots", name="Un produit simple", mode="disruptive")
        self.add("tools", name="Assistant", kind="assistant")
        asked = [m["key"] for m in self.call("GET", "/strategy")["missing"]]
        self.assertEqual([k for k in asked if k in ("tracks", "keeps")], ["tracks", "keeps"])  # 0.3.0: asked for only once the company needs them

    def test_every_slide_once_the_data_is_there(self):
        self.full()
        deck = self.call("GET", "/strategy?lang=fr")
        self.assertEqual([s["key"] for s in deck["slides"]], ["cover", "essential", "winds", "tracks", "where", "change", "keeps", "models", "deploy", "risks", "proof", "learn", "gains", "decision"])
        self.assertEqual(deck["missing"], [])
        self.assertEqual(deck["slides"][0]["title"], "Commencer par les essais\u00a0: tout s'y vérifie.")
        self.assertIn("150\u00a0h", json.dumps(deck, ensure_ascii=False))
        self.assertIn("$15,000", json.dumps(self.call("GET", "/strategy?lang=en"), ensure_ascii=False))

    def test_before_the_first_hour_the_slide_counts_the_activities(self):
        p = self.add("processes", name="Vérifier", runs_per_year=12, lead_before=10)
        s = self.add("steps", process_id=p, name="Comparer")
        self.add("activities", step_id=s, name="Lancer", actor_before="human", actor_after="auto")
        self.add("activities", step_id=s, name="Expliquer", actor_before="human", actor_after="both", checkpoint="Une personne essaie l'explication sur un petit cas.")
        slide = next(x for x in self.call("GET", "/strategy")["slides"] if x["key"] == "change")
        table, shares, kept = slide["blocks"]
        self.assertEqual([c["text"] for c in table["rows"][0]], ["Vérifier", "12", "à mesurer", "10 → à fixer"])
        self.assertEqual([(r["total"], [(x["key"], x["value"]) for x in r["parts"]]) for r in shares["rows"]], [("2 activité(s)", [("human", 2)]), ("2 activité(s)", [("both", 1), ("auto", 1)])])
        self.assertEqual([i["text"] for i in kept["items"]], ["Une personne essaie l'explication sur un petit cas."])

    def test_with_one_function_the_slide_compares_its_steps(self):
        p = self.add("processes", name="Vérifier", area="Validation et essais")
        for name, answers in (("Préparer", GOOD), ("Comparer", dict(GOOD, fit_repeat=1))):
            self.call("PATCH", "/steps/{}".format(self.add("steps", process_id=p, name=name, customer_effect=1)), answers)
        where = lambda: next(x for x in self.call("GET", "/strategy")["slides"] if x["key"] == "where")["blocks"]
        bars, table = where()
        self.assertEqual((bars["title"], [i["label"] for i in bars["items"]], len(table["head"])), ("Avantage de l'IA par étape, sur 100", ["Préparer", "Comparer"], 3))
        q = self.add("processes", name="Répondre", area="Livraison et support client")
        self.call("PATCH", "/steps/{}".format(self.add("steps", process_id=q, name="Trier", customer_effect=1)), GOOD)
        bars, table = where()
        self.assertEqual((bars["title"], len(bars["items"]), len(table["head"])), ("Avantage de l'IA par fonction, sur 100", 2, 4))

    def test_the_requests_to_the_management_keep_their_lines(self):
        self.call("PUT", "/settings", {"decision": "1. Garder les équations.\n2. Mesurer avant de changer."})
        blocks = next(x for x in self.call("GET", "/strategy")["slides"] if x["key"] == "decision")["blocks"]
        self.assertEqual(blocks[0]["text"], "1. Garder les équations.\n2. Mesurer avant de changer.")

    def test_more_options_than_a_room_can_read_make_one_slide_per_tool(self):
        a, b = self.add("tools", name="Assistant", kind="assistant"), self.add("tools", name="Dépôt")
        for n in range(4):
            self.web(a, name="A{}".format(n), seat_month=n), self.web(b, name="B{}".format(n), seat_month=n * 2)
        models = [x for x in self.call("GET", "/strategy")["slides"] if x["key"] == "models"]
        self.assertEqual([x["title"] for x in models], ["Où et à quel prix · Assistant", "Où et à quel prix · Dépôt"])
        self.assertEqual([[r[0]["text"] for r in x["blocks"][0]["rows"]] for x in models], [["A0", "A1", "A2", "A3"], ["B0", "B1", "B2", "B3"]])
        self.assertEqual([len(x["blocks"][0]["head"]) for x in models], [7, 6])  # « good answers » is asked of an AI only
        self.assertIsNone(self.file("fr")[1].testzip())

    def test_the_powerpoint_file_says_what_the_screen_says(self):
        self.full()
        name, deck = self.file("fr")
        self.assertRegex(name, r"_Strategie\S*\.pptx")
        self.assertIsNone(deck.testzip())
        slides = sorted(n for n in deck.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n))
        self.assertEqual(len(slides), 14)
        for part in deck.namelist():
            if part.endswith((".xml", ".rels")):
                minidom.parseString(deck.read(part))  # every part is well-formed, « < » and « & » included
        text = "".join(deck.read(n).decode("utf-8") for n in slides)
        self.assertIn("Autre &amp; plus cher", text)
        self.assertIn("<a:tbl>", text)  # real tables, that a person can change

    def test_the_english_file_uses_the_words_of_the_screen(self):
        self.full()
        name, deck = self.file("en", {"L'essentiel en une page": "The essentials on one page"})
        self.assertRegex(name, r"_Strategy\S*\.pptx")
        self.assertIn("The essentials on one page", deck.read("ppt/slides/slide2.xml").decode("utf-8"))
        self.assertIn("Correctif", self.call("POST", "/strategy.pptx", {"lang": "en", "words": ["non"]}, expect=400)["error"])

    def test_the_words_the_file_adds_have_their_english(self):
        """0.2.1: « + 4 de plus dans l'outil » stayed in French on an English slide; the screen did not know the file wrote it."""
        self.full()
        own = self.call("GET", "/strategy")["own"]
        english = json.loads((Path(__file__).resolve().parents[1] / "static" / "i18n" / "en_7.json").read_text(encoding="utf-8"))
        self.assertEqual([w for w in own if w not in english], [])
        for i in range(8):
            self.add("risks", title="Risque {}".format(i), probability=4, impact=4)

        def text(words):
            made = self.file("en", words)[1]
            return "".join(made.read(n).decode("utf-8") for n in made.namelist() if n.startswith("ppt/slides/slide"))
        self.assertIn("de plus dans l'outil", text({}))
        self.assertNotIn("de plus dans l'outil", text({w: english[w] for w in own}))


class ExportAndRoundTripTest(AiCase):
    def test_the_new_tables_leave_as_csv(self):
        _p, s, _a = self.tree()
        self.call("PATCH", "/steps/{}".format(s), GOOD)
        self.web()
        self.add("trainings", title="Juger", step_id=s, people=2, hours=1.5)
        for what, words in (("fit", "Bon terrain"), ("options", "Abonnement web"), ("curves", "M-1 Abonnement web"), ("training", "Juger"), ("rollout", "5. Pièce témoin")):
            self.assertIn(words, self.call("GET", "/export/{}.csv".format(what)), what)

    def test_everything_new_comes_back_from_an_assistant(self):
        """Settings, fit answers, options and lessons: exported, sent to another Space, read again without a loss."""
        _p, s, _a = self.tree()
        self.call("PATCH", "/steps/{}".format(s), GOOD)
        self.call("PUT", "/settings", {"message": "Un message.", "decision": "Une décision."})
        o = self.web()
        self.call("POST", "/options/{}/choose".format(o))
        f = self.add("trainings", title="Juger", step_id=s, people=2, hours=1.5)
        self.call("POST", "/trainings/{}/topic".format(f), {"content": "Une leçon.\n\nDeux paragraphes.", "quiz_md": QUIZ})
        doc = self.call("GET", "/rt/export")
        same = self.call("POST", "/rt/import", {"file": json.dumps(doc), "mode": "preview"})["counts"]
        self.assertEqual({k: v for k, v in same.items() if v}, {"same": 6})
        self.setUp()  # an empty Space
        applied = self.call("POST", "/rt/import", {"file": json.dumps(doc), "mode": "apply"})
        self.assertEqual((applied["refused"], applied["applied"]["new"]), (0, 5), applied)
        m = self.model()
        self.assertEqual((m["settings"]["message"], m["steps"][0]["ground"]["score"], m["options"][0]["name"]), ("Un message.", 90, "Abonnement web"))
        self.assertEqual(m["options"][0]["status"], "idea")  # an import never decides
        self.assertEqual((m["trainings"][0]["topic"]["content"], m["trainings"][0]["topic"]["questions"]), ("Une leçon.\n\nDeux paragraphes.", 2))

    def test_the_survey_asks_the_five_questions(self):
        prompt = self.call("GET", "/rt/prompt?mode=survey")["prompt"]
        for words in ("cinq questions", "jamais", "```json"):
            self.assertIn(words, prompt)


class DemoSecondPartTest(HeadframeCase):
    def test_the_demo_shows_every_new_page(self):
        status, m = self.admin("GET", "/api/headframe/p/1")
        self.assertEqual(status, 200)
        self.assertEqual((len(m["options"]), len(m["trainings"])), (4, 3))
        self.assertTrue(all("inventés" in o["name"] for o in m["options"]))  # an invented price says so
        self.assertTrue(m["totals"]["proven_year"] > 0)
        self.assertEqual({r["control"] for r in m["risks"]} >= {"passed"}, True)
        deck = self.admin("GET", "/api/headframe/p/1/strategy")[1]
        self.assertEqual((len(deck["slides"]), deck["missing"]), (15, []))
        self.assertEqual([len([r for r in p["rules"] if not r["kept"]]) for p in m["pilots"] if p["apart"]], [0, 0])  # 0.3.0: both teams apart keep the seven rules
        self.assertEqual([e["code"] for e in m["steps"] if e["leak"]], [])


if __name__ == "__main__":
    unittest.main()
