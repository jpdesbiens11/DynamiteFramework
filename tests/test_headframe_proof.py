"""What proves that a risk is under control, and what does not (FGA-2, FGA-4, FGA-14)."""
import json

from tests.test_headframe_api import HeadframeCase


class ProofTest(HeadframeCase):
    def measured(self, kind, target, after=(6, 7, 5, 6, 6)):
        key = next(p["key"] for p in self.admin("GET", "/api/projects")[1]["projects"] if p["id"] == self.pid)

        def me(path, body):
            status, answer = self.admin("POST", "/api/testing/measures{}?space={}".format(path, key), body)
            self.assertEqual(status, 200, answer)
            return answer
        code = me("", {"kind": kind, "target": target})["code"]
        for side, values in (("before", (20, 22, 18, 20, 20)), ("after", after)):
            for v in values:
                me("/{}/samples".format(code), {"side": side, "value": v, "date": "2026-12-01"})
        me("/{}/state".format(code), {"state": "closed", "conclusion": "Mesuré."})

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
