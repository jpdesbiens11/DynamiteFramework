"""What Forge says when something is not known, given up, or proven another way: on the pages, in the guide, in the exports and on the slides."""
import csv
import io
import unittest

from core import db
from tests.test_headframe_ai_api import GOOD, AiCase


class HonestCase(AiCase):
    def slide(self, key):
        return next(s for s in self.call("GET", "/strategy")["slides"] if s["key"] == key)

    def block(self, key, kind):
        return [b for b in self.slide(key)["blocks"] if b["type"] == kind]

    def check(self, name, step=0):
        return self.model()["rollout"]["steps"][step]["checks"][name]

    def sheet(self, what):
        head, *rows = csv.reader(io.StringIO(self.call("GET", "/export/{}.csv".format(what)).lstrip("\ufeff")), delimiter=";")
        return [dict(zip(head, r)) for r in rows]

    def prove(self, kind, target, before=(), after=(), conclude=True):
        base = "/api/testing/measures{}?space=" + self.key()
        code = self.admin("POST", base.format(""), {"kind": kind, "target": target, "need": 1})[1]["code"]
        for side, values in (("before", before), ("after", after)):
            for v in values:
                self.assertEqual(self.admin("POST", base.format("/{}/samples".format(code)), {"side": side, "value": v, "date": "2026-12-01"})[0], 200)
        if conclude:
            self.assertEqual(self.admin("POST", base.format("/{}/state".format(code)), {"state": "closed", "conclusion": "Chronométré par deux personnes."})[0], 200)
        return code

    def start(self, step):
        wave = self.add("waves", name="Vague")
        self.call("PUT", "/steps/{}/wave".format(step), {"wave_id": wave})
        self.call("PUT", "/waves/{}/status".format(wave), {"status": "active"})
        return wave


class AnAiIsAnAiTest(HonestCase):
    def test_an_agent_behind_automatic_has_the_checks_of_an_ai(self):
        _p, s, a = self.tree()
        agent, script = self.add("tools", name="Agent", kind="agent", data_rule="Code public"), self.add("tools", name="Script", kind="automation")
        self.call("PATCH", "/steps/{}".format(s), {"leaves": "nothing"})

        def told(actor, tool):
            self.call("PATCH", "/activities/{}".format(a), {"actor_after": actor, "tools_after": [tool], "checkpoint": ""})
            m = self.model()
            checks = m["rollout"]["steps"][0]["checks"]
            return m["activities"][0]["ai_acts"], m["steps"][0]["leak"], checks["target"]["state"], checks["pilot"]["state"], "personne ne vérifie" in self.advice("compare")
        self.assertEqual(told("ai", agent), (True, "alone", "stop", "todo", True))
        self.assertEqual(told("auto", agent), told("ai", agent))
        self.assertEqual(told("auto", script), (False, "", "ok", "skip", False))  # a test bench is no AI
        self.call("PATCH", "/activities/{}".format(a), {"actor_after": "auto", "tools_after": [agent], "checkpoint": "Une personne relit un cas sur dix."})
        self.assertEqual(self.block("change", "list")[0]["items"][0]["code"], "A-1")


class GivenUpTest(HonestCase):
    def test_a_tool_given_up_is_to_be_replaced(self):
        _p, _s, a = self.tree()
        tool = self.add("tools", name="Assistant", kind="assistant", annual_cost=5000, data_rule="Code public")
        self.call("PATCH", "/activities/{}".format(a), {"tools_after": [tool]})
        self.call("PATCH", "/tools/{}".format(tool), {"status": "adopted"})
        self.assertEqual((self.check("tool")["state"], "abandonné" in self.advice("compare")), ("ok", False))
        hours = self.model()["totals"]["hours_year"]
        self.call("PATCH", "/tools/{}".format(tool), {"status": "dropped"})
        left = self.check("tool")
        self.assertEqual((left["state"], left["page"], left["focus"], "O-1" in left["text"]), ("todo", "compare", "A-1", True))
        self.assertIn("A-1 : compte sur un outil abandonné", self.advice("compare"))
        self.assertEqual(self.model()["totals"]["hours_year"], hours)  # the figures are those a person typed: they are not changed for them
        self.call("PATCH", "/activities/{}".format(a), {"tools_before": [tool]})  # given up, in use today: the target still counts on it
        self.assertEqual(self.check("tool")["state"], "todo")

    def test_a_gain_of_a_pilot_that_stopped_is_said(self):
        pilot = self.add("pilots", name="Essai")
        g = self.add("gains", title="Une étude de plus", kind="client_revenue", amount=50000, confidence=100, evidence="Devis", pilot_id=pilot)
        self.tree()
        said = lambda: "G-1 : relié à un projet pilote arrêté" in self.advice("gains")
        self.assertFalse(said())
        self.call("PATCH", "/pilots/{}".format(pilot), {"stage": "done", "decision": "stop"})
        self.assertEqual((said(), self.model()["totals"]["balance_year"]), (True, 50000))
        self.prove("gain", g, after=(48000,))
        self.assertFalse(said())  # it came all the same


class UnknownValueTest(HonestCase):
    def test_an_unknown_value_has_no_rank(self):
        for name, area in (("Acheter", "Achats"), ("Essayer", "Essais")):
            p = self.add("processes", name=name, area=area)
            s = self.add("steps", process_id=p, name=name, effort=1, **GOOD)
        m = self.model()
        self.assertEqual(([e["value"] for e in m["steps"]], m["areas"], [f["advantage"] for f in m["functions"]]), ([None, None], [], [None, None]))
        said = self.advice("priorities")
        self.assertEqual(("E-1, E-2 : valeur inconnue" in said, "ommencez par" in said), (True, False))
        self.assertEqual({i["text"] for i in self.block("where", "bars")[0]["items"]}, {"à chiffrer"})
        self.assertEqual([(r["Rang"], r["Valeur"]) for r in self.sheet("priorities")], [("", "")] * 2)
        self.assertEqual([(r["Valeur (%)"], r["Avantage"]) for r in self.sheet("fit")], [("", "")] * 2)
        self.assertIn("Correctif", self.call("POST", "/waves/suggest", {}, expect=409)["error"])
        self.call("PATCH", "/steps/{}".format(s), {"employee_effect": 1})
        m = self.model()
        self.assertEqual(([a["area"] for a in m["areas"]], [f["area"] for f in m["functions"]], m["steps"][0]["relative"]), (["Essais"], ["Essais", "Achats"], None))


class ProvenSomewhereTest(HonestCase):
    def test_a_gain_or_a_delay_is_a_proof_of_the_step(self):
        for kind in ("gain", "lead"):
            p, s, _a = self.tree()
            self.call("PATCH", "/processes/{}".format(p), {"lead_before": 20, "lead_target": 10})
            g = self.add("gains", title="Un contrat", kind="client_kept", amount=50000, step_id=s, evidence="Devis")
            code = self.prove(kind, g if kind == "gain" else p, () if kind == "gain" else (20,), (50000,) if kind == "gain" else (10,), conclude=False)
            row = next(r for r in self.model()["rollout"]["steps"] if r["id"] == s)["checks"]["gain"]
            self.assertEqual((row["state"], row["focus"]), ("doing", code))
            self.assertEqual(self.admin("POST", "/api/testing/measures/{}/state?space={}".format(code, self.key()), {"state": "closed", "conclusion": "Vu avec la facture."})[0], 200)
            row = next(r for r in self.model()["rollout"]["steps"] if r["id"] == s)["checks"]["gain"]
            self.assertEqual((row["state"], row["focus"]), ("ok", code))
            self.call("PUT", "/waves/{}/status".format(self.start(s)), {"status": "done"})
        self.assertNotIn("aucun gain n'est prouvé", self.advice("rollout"))

    def test_a_delay_under_its_promise_is_said(self):
        p, _s, _a = self.tree()
        self.call("PATCH", "/processes/{}".format(p), {"lead_before": 20, "lead_target": 10})
        code = self.prove("lead", p, (20,), (19,))
        self.assertEqual((self.check("gain")["state"], code + " : le gain mesuré reste sous la promesse" in self.advice("gains")), ("stop", True))

    def test_the_guide_and_the_exports_read_what_is_proven(self):
        _p, s, a = self.tree()
        self.start(s)
        g = self.add("gains", title="Un contrat", kind="client_kept", amount=50000)
        self.assertIn("notez les heures réelles de A-1", self.advice("compare"))
        self.assertIn("sur quoi s'appuie ce montant", self.advice("gains"))
        self.prove("activity", a, (20,), (4,))
        self.prove("gain", g, after=(48000,))
        self.assertNotIn("notez les heures réelles", self.advice("compare"))
        self.assertNotIn("sur quoi s'appuie ce montant", self.advice("gains"))
        self.assertEqual((self.sheet("compare")[0]["Heures mesurées"], self.sheet("gains")[0]["Mesuré"]), ("4", "48000"))

    def test_a_step_timed_as_a_whole_does_not_ask_for_its_activities(self):
        _p, s, _a = self.tree()
        self.start(s)
        self.prove("step", s, (20,), (5,))
        self.assertNotIn("notez les heures réelles", self.advice("compare"))


class SlidesTest(HonestCase):
    def test_no_cheapest_option_while_the_work_of_people_has_no_price(self):
        tool = self.add("tools", name="Agent", kind="agent")
        self.add("options", name="Modèle local", place="pc", tool_id=tool, setup_hours=200, admin_hours=40, data_ok="yes")
        self.web(tool, seats=1)
        slide, row = self.slide("models"), lambda: next(r for r in self.block("models", "table")[0]["rows"] if r[0]["code"] == "M-1")
        self.assertEqual([c["sub"].replace("\xa0", " ").replace("\u202f", " ") for c in row()[2:5]], ["+ 40 h", "+ 200 h", "+ 1 640 h"])
        self.assertEqual(([b["type"] for b in slide["blocks"]], "non compté" in slide["note"]), (["table"], True))
        self.call("PUT", "/settings", {"hourly_rate": 100})
        slide = self.slide("models")
        self.assertEqual((slide["blocks"][1]["items"][0]["code"], "non compté" in slide["note"], {c["sub"] for c in row()[2:5]}), ("M-2", False, {""}))

    def test_a_date_and_a_source_are_said_of_all_the_prices_or_counted(self):
        first = self.web()
        self.add("options", name="Poste déjà là", place="pc")  # no price: nothing to check
        self.assertIn("2026-12-01", self.slide("models")["note"])
        self.web(price_date="", source="")
        self.assertIn("Prix datés : 1 sur 2 · Sources notées : 1 sur 2", self.slide("models")["note"].replace("\xa0", " "))
        self.call("PATCH", "/options/{}".format(first), {"source": ""})
        self.assertIn("Sources notées : 0 sur 2", self.slide("models")["note"].replace("\xa0", " "))

    def test_the_hours_of_training_say_what_they_leave_out(self):
        f = self.add("trainings", title="Juger une réponse", people=10, hours=2)
        hours = lambda: next(i for i in self.block("learn", "tiles")[0]["items"] if i["label"] == "Heures de formation")["sub"]
        self.assertEqual(hours(), "pour tous")
        self.add("trainings", title="Écrire une demande", people=50)
        self.assertEqual(hours(), "1 formation(s) chiffrée(s) sur 2")
        left = lambda **change: (self.call("PATCH", "/trainings/{}".format(f), change), self.one("trainings", f)["left"])[1]
        self.assertEqual([left(status="planned"), left(status="running"), left(trained=4), left(trained=0)], [10, None, 6, 10])  # begun, and nobody counted: unknown

    def test_who_does_the_work_adds_up_over_a_year(self):
        processes = []
        for name, runs, hours, actor in (("Étude annuelle", 1, 100, "human"), ("Réponse au client", 1000, 1, "ai")):
            p = self.add("processes", name=name, runs_per_year=runs)
            s = self.add("steps", process_id=p, name=name)
            self.add("activities", step_id=s, name=name, actor_before="human", hours_before=hours, actor_after=actor, hours_after=hours, checkpoint="Une personne relit.")
            processes.append(p)

        def target():
            b = self.block("change", "shares")[0]
            return "par an" in b["title"], {p["key"]: p["value"] for p in b["rows"][1]["parts"]}
        self.assertEqual(target(), (True, {"human": 100, "ai": 1000}))
        self.call("PATCH", "/processes/{}".format(processes[0]), {"runs_per_year": None})
        self.assertEqual(target(), (False, {"human": 100, "ai": 1}))  # a year is unknown: one run of each, and the title says so


class FewPeopleTest(HonestCase):
    def test_fewer_than_three_who_passed_stay_hidden(self):
        f = self.add("trainings", title="Juger", people=5)
        topic = self.call("POST", "/trainings/{}/topic".format(f), {"content": "Une page."})["topic"]
        people = [self.person("apprenti{}".format(n)).uid for n in range(4)]
        seen = lambda: [self.one("trainings", f)["topic"][k] for k in ("started", "passed")]
        for passed, want in ((0, 0), (1, None), (2, None), (3, 3)):
            with db.connect() as conn:
                conn.execute("DELETE FROM training_items WHERE topic_id = ?", (topic,))
                conn.executemany("INSERT INTO training_items (user_id, topic_id, year, quiz_passed, created_at, updated_at) VALUES (?, ?, 2026, ?, '', '')", [(u, topic, int(n < passed)) for n, u in enumerate(people)])
            self.assertEqual(seen(), [4, want])


if __name__ == "__main__":
    unittest.main()
