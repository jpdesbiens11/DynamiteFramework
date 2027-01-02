"""« Verified » on a requirement whose test is « Failed » in Testing: asked for a written reason, kept, and shown in « Vérification »."""
import unittest

from tests.server import ServerCase

TEST = "TST-PRO-02"


class VerifiedOverFailed(ServerCase):
    def ok(self, method, path, body=None):
        status, answer = self.admin(method, path, body)
        self.assertEqual(status, 200, answer)
        return answer

    def requirement(self, key, result):
        """A requirement ready for « Verified », whose test has this result in a plan that was sent."""
        self.pid = self.space(key)
        self.base = "/api/agile/p/{}".format(self.pid)
        self.ok("GET", "/api/testing/tests?space=" + key)
        self.n = self.ok("POST", self.base + "/goldmine/requirements", {
            "title": "Coupure", "statement": "Le produit coupe la charge au-delà de 55 degrés.", "verification_method": "T", "test_ref": TEST,
            "acceptance_criteria": "Coupure sous 55,5 sur 3 essais", "external_id": "SYS-1"})["number"]
        q = "?space=" + key
        place = self.ok("GET", "/api/testing/plans" + q)["locations"][0]["code"]
        plan = self.ok("POST", "/api/testing/plans" + q, {"title": "Campagne", "tests": [TEST], "location": place})["code"]
        self.ok("POST", "/api/testing/plans/{}/status{}".format(plan, q), {"status": "sent"})
        bundle = self.ok("POST", "/api/testing/plans/{}/bundles{}".format(plan, q), {"proto": "A"})["id"]
        self.ok("PUT", "/api/testing/plans/{}/bundles/{}/results/{}{}".format(plan, bundle, TEST, q), {"result": result, "note": "Noté", "evidence": []})
        for name in ("In Analysis", "Accepted", "Allocated", "Implemented", "In Verification"):
            self.assertEqual(self.step(name)[0], 200, name)
        self.ok("PUT", "{}/issues/{}/requirement".format(self.base, self.n), {"verification_ref": plan})

    def issue(self):
        return self.ok("GET", "{}/issues/{}".format(self.base, self.n))["issue"]

    def step(self, name, **more):
        to = next(t for t in self.issue()["transitions"] if t["to_name"] == name)
        return self.admin("POST", "{}/issues/{}/transition".format(self.base, self.n), dict(more, transition_id=to["id"]))

    def test_failed_test_asks_for_a_reason(self):
        self.requirement("GVA", "failed")
        self.assertEqual(self.issue()["failed_tests"], [TEST])
        status, answer = self.step("Verified")
        self.assertEqual(status, 409, answer)
        self.assertIn(TEST, answer["error"])
        line = self.ok("POST", self.base + "/import/requirements", {"csv": "external_id,statement,status\nSYS-1,{},Verified".format(
            "Le produit coupe la charge au-delà de 55 degrés.")})["report"][0]
        self.assertEqual(line["status"], "refusée", line)
        self.assertEqual(self.step("Verified", reason="   ")[0], 409)
        self.assertEqual(self.step("Verified", reason="Repris au laboratoire externe, rapport R-12")[0], 200)
        said = [h["new_value"] for h in self.issue()["history"] if h["field"] == "verified_despite"]
        self.assertEqual(len(said), 1)
        self.assertIn("rapport R-12", said[0])
        row = self.ok("GET", "/api/testing/verification?space=GVA")["requirements"][0]
        self.assertEqual((row["status"], row["verdict"]), ("Verified", "failed"))

    def test_passed_test_asks_nothing(self):
        self.requirement("GVB", "passed")
        self.assertEqual(self.issue()["failed_tests"], [])
        self.assertEqual(self.step("Verified", reason="inutile")[0], 200)
        self.assertEqual([h for h in self.issue()["history"] if h["field"] == "verified_despite"], [])


if __name__ == "__main__":
    unittest.main()
