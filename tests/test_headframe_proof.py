"""What proves that a risk is under control, and what does not (FGA-2, FGA-4, FGA-14)."""
import json

from tests.test_headframe_api import HeadframeCase


class ProofTest(HeadframeCase):
    def measured(self, kind, target, after=(6, 7, 5, 6, 6), goal=None, test=None):
        key = next(p["key"] for p in self.admin("GET", "/api/projects")[1]["projects"] if p["id"] == self.pid)

        def me(path, body):
            status, answer = self.admin("POST", "/api/testing/measures{}?space={}".format(path, key), body)
            self.assertEqual(status, 200, answer)
            return answer
        code = me("", {"kind": kind, "target": target})["code"]
        if goal is not None or test:
            one_side = {"goal": goal, "need": 1} if goal is not None else {}
            status, answer = self.admin("PATCH", "/api/testing/measures/{}?space={}".format(code, key), dict(one_side, **({"test_id": test} if test else {})))
            self.assertEqual(status, 200, answer)
        for side, values in (("before", (20, 22, 18, 20, 20)), ("after", after)) if goal is None else (("after", (goal + 10,)),):
            for v in values:
                me("/{}/samples".format(code), {"side": side, "value": v, "date": "2026-12-01"})
        me("/{}/state".format(code), {"state": "closed", "conclusion": "Mesuré."})
        return code

    def risk(self, rid):
        return next(r for r in self.model()["risks"] if r["id"] == rid)

    def test_a_measure_proves_only_what_it_measured(self):
        p, s1, _a = self.tree()
        s2 = self.add("steps", process_id=p, name="Autre étape", effort=2)
        a2 = self.add("activities", step_id=s2, name="Autre", actor_before="human", hours_before=20, actor_after="both", hours_after=5, checkpoint="Oui.")
        other = self.add("processes", name="Acheter", area="Achats")
        risks = {"s1": self.high_risk(s1, p), "s2": self.high_risk(s2, p), "process": self.high_risk(None, p), "other": self.high_risk(None, other),
                 "none": self.high_risk(None, None)}
        for rid in risks.values():
            self.call("PUT", "/risks/%d/tests" % rid, {"tests": ["TST-PRO-05"]})
        self.measured("activity", a2)
        self.assertEqual({k: self.risk(rid)["control"] for k, rid in risks.items()},
                         {"s1": "todo", "s2": "passed", "process": "passed", "other": "todo", "none": "passed"})

    def places(self):
        """A risk on a step, on its process, and nowhere, all linked to the test of the models."""
        p, s, a = self.tree()
        risks = {"step": self.high_risk(s, p), "process": self.high_risk(None, p), "none": self.high_risk(None, None)}
        for rid in risks.values():
            self.call("PUT", "/risks/%d/tests" % rid, {"tests": ["TST-PRO-01"]})
        return s, a, risks

    def states(self, risks):
        return {k: self.risk(rid)["control"] for k, rid in risks.items()}

    def test_a_model_used_nowhere_proves_no_step(self):
        _s, a, risks = self.places()
        tool = self.add("tools", name="Clavardage", kind="assistant", status="pilot", data_rule="Rien du client")
        option = self.add("options", name="Petit modèle", place="web", tool_id=tool)
        code = self.measured("option", option, goal=50)
        self.assertEqual(self.states(risks), {"step": "todo", "process": "todo", "none": "passed"})
        self.assertEqual([self.risk(r)["tests"][0]["elsewhere"] for r in risks.values()], [[code], [code], []])
        self.call("PATCH", "/activities/%d" % a, {"tools_after": [tool]})  # now it works in that step
        self.assertEqual(self.states(risks), {"step": "passed", "process": "passed", "none": "passed"})
        self.assertEqual(self.risk(risks["step"])["tests"][0]["elsewhere"], [])

    def test_a_model_without_a_tool_proves_no_step(self):
        _s, _a, risks = self.places()
        self.measured("option", self.add("options", name="Modèle seul", place="web"), goal=50)
        self.assertEqual(self.states(risks), {"step": "todo", "process": "todo", "none": "passed"})

    def test_a_pilot_proves_the_step_it_names(self):
        s, _a, risks = self.places()
        pilot = self.add("pilots", name="Essai court", hypothesis="Plus vite")
        self.measured("criterion", self.add("criteria", pilot_id=pilot, name="Délai", unit="h", direction="up", baseline=0, target=50), goal=50, test="TST-PRO-01")
        self.assertEqual(self.states(risks), {"step": "todo", "process": "todo", "none": "passed"})
        self.call("PATCH", "/pilots/%d" % pilot, {"step_id": s})
        self.assertEqual(self.states(risks), {"step": "passed", "process": "passed", "none": "passed"})

    def test_a_step_gone_since_proves_nothing_more(self):
        _s, _a, risks = self.places()
        other = self.add("steps", process_id=self.add("processes", name="Acheter", area="Achats"), name="Commander", effort=1)
        self.measured("step", other, test="TST-PRO-01")
        self.assertEqual(self.states(risks), {"step": "todo", "process": "todo", "none": "passed"})
        self.call("POST", "/steps/%d/archive" % other)
        self.assertEqual(self.states(risks), {"step": "todo", "process": "todo", "none": "passed"})

    def test_two_people_link_tests_to_the_same_risk(self):
        p, s, _a = self.tree()
        rid = self.high_risk(s, p)
        for code in ("TST-PRO-05", "TST-PRO-01"):  # each screen sends only its own test
            self.call("PUT", "/risks/%d/tests" % rid, {"add": code})
        self.assertEqual([t["test_id"] for t in self.risk(rid)["tests"]], ["TST-PRO-01", "TST-PRO-05"])
        self.call("PUT", "/risks/%d/tests" % rid, {"remove": "TST-PRO-01"})
        self.assertEqual([t["test_id"] for t in self.risk(rid)["tests"]], ["TST-PRO-05"])

    def test_a_failure_mode_never_rated_is_not_low(self):
        _p, s, a = self.tree()
        self.add("fmea", activity_id=a, failure_mode="Mauvaise courbe")
        m = self.model()
        self.assertEqual(m["fmea"][0]["ap"], "")
        self.assertIn("D-1 : jamais coté", json.dumps(m["advice"], ensure_ascii=False))
        self.assertIn("D-1 à coter", json.dumps(m["rollout"], ensure_ascii=False))

    def test_a_risk_left_unrated_is_not_called_medium(self):
        answer = self.call("POST", "/risks", {"title": "L'IA invente une norme", "probability": "", "impact": ""}, expect=400)
        self.assertIn("Probabilité et Impact", answer["error"])
        self.assertEqual(self.model()["risks"], [])


class MoneyTest(HeadframeCase):
    def test_what_is_to_invest_is_what_the_target_adds(self):
        _p, _s, a = self.tree()
        old, new, idle = (self.add("tools", name=n, setup_cost=c) for n, c in (("Déjà là", 1000), ("Neuf", 300), ("Pas retenu", 7000)))
        self.call("PATCH", "/activities/%d" % a, {"tools_before": [old], "tools_after": [old, new]})
        self.assertEqual(self.model()["totals"]["investment"], 300)
        self.assertTrue(idle)

    def test_a_step_that_loses_money_goes_down(self):
        from modules.headframe import compute
        weights = {"time": 50, "money": 50, "employees": 0, "customers": 0}

        def step(i, hours, money):
            return {"id": i, "hours_year": hours, "money_year": money, "employee_effect": 0, "customer_effect": 0, "effort": 1}
        value = {k: v["value"] for k, v in compute.rank([step(1, 100, -5000), step(2, 90, 0)], weights).items()}
        self.assertEqual(value, {1: 0, 2: 45})
        value = {k: v["value"] for k, v in compute.rank([step(1, 100, -50000), step(2, 50, 1000)], weights).items()}
        self.assertEqual(value, {1: 0, 2: 75})

    def test_hours_are_measured_in_hours(self):
        _p, s, _a = self.tree()
        key = next(p["key"] for p in self.admin("GET", "/api/projects")[1]["projects"] if p["id"] == self.pid)
        code = self.admin("POST", "/api/testing/measures?space=" + key, {"kind": "step", "target": s})[1]["code"]
        status, answer = self.admin("PATCH", "/api/testing/measures/%s?space=%s" % (code, key), {"unit": "min"})
        self.assertEqual(status, 400)
        self.assertIn("convertissez", answer["error"])
        self.assertEqual(self.admin("PATCH", "/api/testing/measures/%s?space=%s" % (code, key), {"unit": "h", "notes": "ok"})[0], 200)
