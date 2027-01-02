"""« Mesures » of Testing (0.2.0, D-F-019): the arithmetic, then the routes, and what Forge and Verification read of a concluded measure."""
import unittest

from core import db
from modules.testing import measures
from tests.server import PASSWORD, Client
from tests.test_headframe_api import HeadframeCase


def measure(**values):
    return dict({"direction": "down", "compare": 1, "need": 2, "goal": None, "share": 70}, **values)


def runs(before=(), after=()):
    return [{"side": "before", "value": v} for v in before] + [{"side": "after", "value": v} for v in after]


class FiguresTest(unittest.TestCase):
    def test_a_promise_kept_and_a_promise_missed(self):
        good = measures.figures(measure(goal=40), runs((60, 64), (30, 34)))
        self.assertEqual((good["change"], good["percent"], good["reach"], good["overlap"], good["verdict"]), (30, 48.4, 75, False, "passed"))
        self.assertEqual(measures.figures(measure(goal=60), runs((60, 64), (30, 34)))["verdict"], "failed")  # better, but half of the promise

    def test_without_a_promise_the_right_way_is_enough(self):
        self.assertEqual(measures.figures(measure(), runs((10, 10), (9, 9)))["verdict"], "passed")
        self.assertEqual(measures.figures(measure(), runs((10, 10), (11, 11)))["verdict"], "failed")
        self.assertEqual(measures.figures(measure(direction="up"), runs((10, 10), (11, 11)))["change"], 1)

    def test_too_few_runs_say_nothing(self):
        f = measures.figures(measure(goal=1), runs((10, 10), (5,)))
        self.assertEqual((f["ready"], f["verdict"], f["change"]), (False, "todo", 5))
        self.assertIsNone(measures.figures(measure(), runs((), (5, 5)))["change"])

    def test_ranges_that_overlap_are_said(self):
        self.assertTrue(measures.figures(measure(), runs((10, 20), (5, 12)))["overlap"])
        self.assertTrue(measures.figures(measure(direction="up"), runs((10, 20), (15, 30)))["overlap"])

    def test_one_side_against_a_value(self):
        cost = measure(compare=0, need=1, goal=100)
        self.assertEqual([measures.figures(cost, runs((), (v,)))["verdict"] for v in (100, 101)], ["passed", "failed"])  # a cost has no tolerance
        gain = measure(compare=0, need=1, goal=100, direction="up")
        self.assertEqual([measures.figures(gain, runs((), (v,)))["verdict"] for v in (70, 69)], ["passed", "failed"])
        self.assertEqual(measures.figures(measure(compare=0, need=1), runs((), (5,)))["verdict"], "todo")  # no value to reach

    def test_almost_enough_is_not_enough(self):
        """69.6 % was written « 70 % », and passed."""
        f = lambda after, **m: (lambda x: (x["reach"], x["verdict"]))(measures.figures(measure(need=1, **m), runs((20,), (after,))))
        self.assertEqual([f(13.04, goal=10), f(13, goal=10), f(20.3, goal=10)], [(69, "failed"), (70, "passed"), (-3, "failed")])
        self.assertEqual(f(0.2 - 0.07, goal=0.1, direction="up")[1], "failed")
        self.assertEqual(measures.figures(measure(need=1, goal=0.1), runs((0.3,), (0.23,)))["reach"], 70)  # 0.3 − 0.23 is 0.06999… for the machine
        self.assertEqual(f(100.4, goal=100, compare=0), (101, "failed"))  # a cost over its limit never reads « 100 % »

    def test_a_tiny_promise_stops_nothing(self):
        for m in (measure(need=1, goal=1e-310), measure(need=1, goal=1e-310, compare=0)):
            self.assertIsNone(measures.figures(m, runs((10,), (5,)))["reach"])

    def test_an_after_dated_before_the_before(self):
        run = lambda side, date: {"side": side, "date": date}
        told = lambda *rows, **m: measures.backwards(measure(**m), [run(*r) for r in rows])
        self.assertEqual([told(("before", "2026-05-01"), ("after", "2026-04-01")), told(("before", "2026-05-01"), ("after", "2026-05-01")), told(("after", "2026-05-01")), told(("after", "2026-04-01"), compare=0)], [True, False, False, False])


class MeasureRoutesTest(HeadframeCase):
    def setUp(self):
        super().setUp()
        self.key = next(p["key"] for p in self.admin("GET", "/api/projects")[1]["projects"] if p["id"] == self.pid)

    def me(self, method, path, body=None, expect=200):
        status, answer = self.admin(method, "/api/testing/measures{}?space={}".format(path, self.key), body)
        self.assertEqual(status, expect, answer)
        return answer

    def sql(self, text, values):
        with db.connect() as conn:
            conn.execute(text, values)

    def fill(self, code, before=(), after=()):
        for side, values in (("before", before), ("after", after)):
            for v in values:
                self.me("POST", "/{}/samples".format(code), {"side": side, "value": v, "date": "2026-12-01"})

    def test_how_often_the_work_comes_back_is_told(self):
        p, s, a = self.tree()  # ten times a year
        g = self.add("gains", title="Un contrat", kind="client_kept")
        for kind, target in (("process", p), ("lead", p), ("step", s), ("activity", a), ("gain", g)):
            self.me("POST", "", {"kind": kind, "target": target})
        self.assertEqual([m["per_year"] for m in self.me("GET", "")["measures"]], [10, 10, 10, 10, None])

    def test_from_the_estimate_to_the_proof_and_back(self):
        _p, s, _a = self.tree()
        self.call("PUT", "/settings", {"hourly_rate": 100})
        code = self.me("POST", "", {"kind": "step", "target": s})["code"]
        self.assertTrue(self.me("POST", "", {"kind": "step", "target": s})["existing"])  # one open measure per artefact
        m = self.me("GET", "")["measures"][0]
        self.assertEqual((m["code"], m["unit"], m["goal"], m["need"], m["test_id"]), (code, "h", 15, 5, "TST-PRO-05"))
        self.assertIn("Correctif", self.me("POST", "/{}/state".format(code), {"state": "closed", "conclusion": "Trop tôt."}, expect=409)["error"])
        self.fill(code, (20, 22, 18, 20, 20), (6, 7, 5, 6, 6))
        self.assertEqual(self.model()["steps"][0]["proof"]["state"], "open")
        self.assertIsNone(self.model()["totals"]["proven_year"])  # the runs are there, nobody has concluded
        self.me("POST", "/{}/state".format(code), {"state": "closed", "conclusion": "Cinq vérifications de chaque côté."})
        model = self.model()
        self.assertEqual((model["totals"]["proven_year"], model["totals"]["proven_money"], model["steps"][0]["proof"]["verdict"]), (140, 14000, "passed"))
        gate = model["rollout"]["steps"][0]["phases"]["handover"]
        self.assertEqual((gate["state"], gate["focus"]), ("ok", code))
        self.assertIn("Correctif", self.me("POST", "/{}/samples".format(code), {"side": "after", "value": 1, "date": "2026-12-02"}, expect=409)["error"])
        self.me("POST", "/{}/state".format(code), {"state": "open"})
        self.assertIsNone(self.model()["totals"]["proven_year"])

    def test_a_concluded_measure_is_a_result_of_its_test(self):
        p, s, _a = self.tree()
        risk = self.high_risk(s, p)
        self.call("PUT", "/risks/{}/tests".format(risk), {"tests": ["TST-PRO-05"]})
        control = lambda: next(r for r in self.model()["risks"] if r["id"] == risk)["control"]  # noqa: E731
        self.assertEqual(control(), "todo")
        code = self.me("POST", "", {"kind": "step", "target": s})["code"]
        self.me("PATCH", "/" + code, {"need": 1})
        self.fill(code, (20,), (19,))
        self.assertIn("Correctif", self.me("POST", "/{}/state".format(code), {"state": "closed", "conclusion": ""}, expect=409)["error"])  # a failure needs a reason
        self.me("POST", "/{}/state".format(code), {"state": "closed", "conclusion": "Une heure au lieu de quinze."})
        self.assertEqual(control(), "failed")

    def test_a_criterion_and_a_gain_read_their_measure(self):
        _p, s, _a = self.tree()
        pilot = self.add("pilots", name="Essai sur un cas", step_id=s)
        k = self.add("criteria", pilot_id=pilot, name="Heures par étude", target=8, direction="down", unit="h")
        g = self.add("gains", title="Une étude de plus", kind="client_revenue", amount=1000, confidence=50)
        for kind, target, value in (("criterion", k, 7), ("gain", g, 1200)):
            code = self.me("POST", "", {"kind": kind, "target": target})["code"]
            self.fill(code, (), (value,))
            self.me("POST", "/{}/state".format(code), {"state": "closed", "conclusion": "Vérifié avec la facture et le journal."})
        m = self.model()
        self.assertEqual((m["criteria"][0]["real"], m["gains"][0]["real"], m["gains"][0]["value"], m["totals"]["proven_gains"]), (7, 1200, 1200, 1200))

    def test_hours_and_delays_are_measured_on_both_sides(self):
        p, s, a = self.tree()
        for kind, target in (("process", p), ("lead", p), ("step", s), ("activity", a)):
            self.assertIn("Correctif", self.me("POST", "", {"kind": kind, "target": target, "compare": 0}, expect=400)["error"])
            code = self.me("POST", "", {"kind": kind, "target": target})["code"]
            self.assertIn("sans l'avant", self.me("PATCH", "/" + code, {"compare": 0}, expect=400)["error"])
        g = self.add("gains", title="Un contrat", kind="client_kept", amount=10)
        self.me("PATCH", "/" + self.me("POST", "", {"kind": "gain", "target": g})["code"], {"compare": 1})

    def test_a_measure_opened_with_one_side_proves_nothing(self):
        """Opened before the rule: it still opens, it cannot be concluded, and Forge does not read it as a proof."""
        _p, s, _a = self.tree()
        code = self.me("POST", "", {"kind": "step", "target": s})["code"]
        self.me("PATCH", "/" + code, {"need": 1})
        self.fill(code, (), (6,))
        gate = lambda: self.model()["rollout"]["steps"][0]["phases"]["handover"]
        self.sql("UPDATE testing_measures SET compare = 0 WHERE project_id = ?", (self.pid,))
        self.assertIn("Correctif", self.me("POST", "/{}/state".format(code), {"state": "closed", "conclusion": "Six heures, comme promis."}, expect=409)["error"])
        self.sql("UPDATE testing_measures SET closed_at = '2026-12-02', verdict = 'passed' WHERE project_id = ?", (self.pid,))
        self.assertEqual((gate()["state"], "sans l'avant" in gate()["text"]), ("doing", True))
        self.assertEqual(self.model()["steps"][0]["proof"]["proves"], False)

    def test_a_value_that_cannot_be_is_refused(self):
        _p, s, _a = self.tree()
        o = self.add("options", name="Modèle", place="web")
        step, model = (self.me("POST", "", {"kind": kind, "target": target})["code"] for kind, target in (("step", s), ("option", o)))
        run = lambda code, expect, **body: self.me("POST", "/{}/samples".format(code), dict({"side": "after", "value": 1, "date": "2026-12-01"}, **body), expect=expect)
        for code, body in ((step, {"value": -50}), (model, {"value": 250}), (model, {"value": -1}), (step, {"date": "2999-01-01"})):
            self.assertIn("Correctif", run(code, 400, **body)["error"])
        for code, value in ((step, 0), (model, 0), (model, 100), (step, 5000)):
            run(code, 200, value=value)
        g = self.add("gains", title="Un contrat", kind="client_kept", amount=10)
        run(self.me("POST", "", {"kind": "gain", "target": g})["code"], 200, value=-50)  # money can be lost
        run(step, 200, side="before", date="2026-12-20")
        self.assertEqual([m["backwards"] for m in self.me("GET", "")["measures"]], [True, False, False])

    def test_a_tiny_promise_is_refused_and_an_old_one_can_be_repaired(self):
        _p, s, _a = self.tree()
        code = self.me("POST", "", {"kind": "step", "target": s})["code"]
        self.assertIn("Correctif", self.me("PATCH", "/" + code, {"goal": 1e-310}, expect=400)["error"])
        self.fill(code, (20,), (6,))
        self.sql("UPDATE testing_measures SET goal = 1e-310 WHERE project_id = ?", (self.pid,))
        self.assertEqual(self.model()["steps"][0]["proof"]["code"], code)
        self.me("PATCH", "/" + code, {"goal": 20})
        self.assertEqual(self.me("GET", "")["measures"][0]["figures"]["reach"], 70)

    def test_words_that_help(self):
        _p, s, _a = self.tree()
        code = self.me("POST", "", {"kind": "step", "target": s})["code"]
        for path, body, words in (("/{}/samples".format(code), {"side": "before", "value": "abc", "date": "2026-12-01"}, "ex. 12,5"),
                                  ("/{}/samples".format(code), {"side": "ailleurs", "value": 1, "date": "2026-12-01"}, "before (avant)"),
                                  ("/{}/samples".format(code), {"side": "before", "value": 1, "date": "hier"}, "Correctif")):
            self.assertIn(words, self.me("POST", path, body, expect=400)["error"])
        self.assertIn("Correctif", self.me("PATCH", "/" + code, {"goal": -4}, expect=400)["error"])
        self.assertIn("Correctif", self.me("PATCH", "/" + code, {"test_id": "TST-NON-99"}, expect=400)["error"])
        self.assertIn("Correctif", self.me("POST", "", {"kind": "rêve", "target": 1}, expect=400)["error"])

    def test_a_reader_reads_and_a_stranger_sees_nothing(self):
        _p, s, _a = self.tree()
        code = self.me("POST", "", {"kind": "step", "target": s})["code"]
        people = {}
        for name in ("lina", "marc"):
            made = self.admin("POST", "/api/admin/users", {"username": name + str(self.pid), "display_name": name})[1]
            if name == "lina":
                self.admin("PUT", "/api/admin/projects/{}/members/{}".format(self.pid, made["user"]["id"]), {"role": "reader"})
            people[name], first = Client(self.port), made.get("temp_password") or "admin"
            self.assertEqual(people[name].login(name + str(self.pid), first), 200)
            people[name]("POST", "/api/me/password", {"old_password": first, "new_password": PASSWORD})
        path = "/api/testing/measures{}?space=" + self.key
        self.assertEqual(people["marc"]("GET", path.format(""))[0], 404)
        status, seen = people["lina"]("GET", path.format(""))
        self.assertEqual((status, seen["can_edit"], len(seen["measures"])), (200, False, 1))
        self.assertEqual(people["lina"]("POST", path.format("/{}/samples".format(code)), {"side": "before", "value": 1, "date": "2026-12-01"})[0], 403)


if __name__ == "__main__":
    unittest.main()
