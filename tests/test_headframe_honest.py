"""What Forge says when something is not known, given up, or proven another way: on the pages, in the guide, in the exports and on the slides."""
import csv
import io
import unittest

from tests.test_headframe_ai_api import AiCase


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


if __name__ == "__main__":
    unittest.main()
