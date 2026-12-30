"""0.2.0 through the routes, on a real server: the option that is kept, the lessons, the gates of the rollout, the advice, the exports, the slides
for the management and their PowerPoint file, the round trip of « ↔ IA »."""
import io
import json
import re
import unittest
import zipfile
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
        self.assertEqual((t["tool_cost_year"], t["investment"], t["balance_year"]), (0, None, 0))  # free, and known to be


class OptionTest(AiCase):
    def test_the_option_kept_gives_its_cost_to_the_tool(self):
        self.call("PUT", "/settings", {"hourly_rate": 100})
        tool = self.add("tools", name="Assistant", kind="assistant")
        first, second = self.web(tool, setup_hours=3), self.web(tool, name="Autre", seat_month=30)
        self.assertTrue(self.call("POST", "/options/{}/choose".format(first))["cost_written"])
        self.assertEqual((self.one("tools", tool)["annual_cost"], self.one("tools", tool)["setup_cost"]), (1200, 300))
        self.call("POST", "/options/{}/choose".format(second))  # one at a time: the first goes back to the comparison
        self.assertEqual([self.one("options", i)["status"] for i in (first, second)], ["idea", "chosen"])
        self.assertEqual(self.one("tools", tool)["annual_cost"], 1800)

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
        self.assertFalse(self.call("POST", "/options/{}/choose".format(o))["cost_written"])
        self.assertIsNone(self.one("tools", tool)["annual_cost"])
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
    def gates(self):
        return {k: g["state"] for k, g in self.model()["rollout"]["steps"][0]["gates"].items()}

    def test_the_gates_open_one_after_the_other(self):
        p, s, a = self.tree()
        self.assertEqual(self.gates(), {"fit": "todo", "tool": "skip", "pilot": "todo", "risk": "todo", "people": "todo", "wave": "todo", "gain": "todo"})
        self.assertEqual(self.model()["rollout"]["steps"][0]["next"], "fit")
        self.call("PATCH", "/steps/{}".format(s), GOOD)
        tool = self.add("tools", name="Agent", kind="agent")
        self.call("PATCH", "/activities/{}".format(a), {"tools_after": [tool]})
        o = self.web(tool)
        self.assertEqual((self.gates()["fit"], self.gates()["tool"]), ("ok", "doing"))
        self.call("POST", "/options/{}/choose".format(o))
        pilot = self.add("pilots", name="Un cas", step_id=s, stage="running")
        self.add("trainings", title="Juger", step_id=s, status="done")
        self.add("risks", title="Petit risque", probability=1, impact=2, step_id=s)
        g = self.gates()
        self.assertEqual((g["tool"], g["pilot"], g["risk"], g["people"]), ("ok", "doing", "ok", "ok"))
        self.call("PATCH", "/pilots/{}".format(pilot), {"stage": "done", "decision": "extend"})
        self.assertEqual(self.gates()["pilot"], "ok")
        self.high_risk(s, p)
        self.assertEqual(self.gates()["risk"], "todo")  # high, and no test

    def test_a_no_blocks_the_step_and_is_the_next_thing_to_do(self):
        _p, s, _a = self.tree()
        self.call("PATCH", "/steps/{}".format(s), dict(GOOD, fit_data=0))
        step = self.model()["rollout"]["steps"][0]
        self.assertEqual((step["gates"]["fit"]["state"], step["next"]), ("stop", "fit"))
        self.assertIn("Préparez les données", self.advice("fit"))

    def test_of_two_demonstrations_the_most_advanced_speaks(self):
        _p, s, _a = self.tree()
        self.add("pilots", name="Arrêté", step_id=s, stage="done", decision="stop")
        self.assertEqual(self.gates()["pilot"], "stop")
        self.add("pilots", name="En cours", step_id=s, stage="running")
        self.assertEqual(self.gates()["pilot"], "doing")
        self.add("pilots", name="Étendu", step_id=s, stage="done", decision="extend")
        self.assertEqual(self.gates()["pilot"], "ok")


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

    def test_a_slide_without_data_is_not_shown_and_the_page_says_what_is_missing(self):
        deck = self.call("GET", "/strategy")
        self.assertEqual([s["key"] for s in deck["slides"]], ["cover", "essential"])
        self.assertEqual([m["page"] for m in deck["missing"]], ["fit", "tree", "options", "training", "pilots", "risks", "priorities", "gains", "strategy"])

    def test_every_slide_once_the_data_is_there(self):
        self.full()
        deck = self.call("GET", "/strategy?lang=fr")
        self.assertEqual([s["key"] for s in deck["slides"]], ["cover", "essential", "where", "change", "models", "learn", "proof", "risks", "deploy", "gains", "decision"])
        self.assertEqual(deck["missing"], [])
        self.assertEqual(deck["slides"][0]["title"], "Commencer par les essais\u00a0: tout s'y vérifie.")
        self.assertIn("150\u00a0h", json.dumps(deck, ensure_ascii=False))
        self.assertIn("$15,000", json.dumps(self.call("GET", "/strategy?lang=en"), ensure_ascii=False))

    def test_the_powerpoint_file_says_what_the_screen_says(self):
        self.full()
        name, deck = self.file("fr")
        self.assertRegex(name, r"_Strategie\S*\.pptx")
        self.assertIsNone(deck.testzip())
        slides = sorted(n for n in deck.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n))
        self.assertEqual(len(slides), 11)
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


class ExportAndRoundTripTest(AiCase):
    def test_the_new_tables_leave_as_csv(self):
        _p, s, _a = self.tree()
        self.call("PATCH", "/steps/{}".format(s), GOOD)
        self.web()
        self.add("trainings", title="Juger", step_id=s, people=2, hours=1.5)
        for what, words in (("fit", "Bon terrain"), ("options", "Abonnement web"), ("curves", "M-1 Abonnement web"), ("training", "Juger"), ("rollout", "Preuve de concept")):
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
        self.assertEqual((len(deck["slides"]), deck["missing"]), (11, []))


if __name__ == "__main__":
    unittest.main()
