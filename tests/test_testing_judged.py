"""What a verdict rests on: the last campaign, whatever is completed in an older one; and the criterion it was judged with, which a
later change never replaces."""
import io
import re
import unittest
import zipfile

from core import db
from modules.testing import verification
from tests.server import ServerCase

OLD, NEW = "Sous 80 °C après 20 min", "Sous 60 °C après 60 min"


class JudgedCase(ServerCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pid = cls.space("JUG")
        cls.url = staticmethod(lambda rest: "/api/testing/%s?space=JUG" % rest)
        cls.place = cls.admin("GET", cls.url("plans"))[1]["locations"][0]["code"]

    def ok(self, method, rest, body=None):
        status, answer = self.admin(method, self.url(rest), body)
        self.assertEqual(status, 200, answer)
        return answer

    def a_test(self, title, acceptance=OLD):
        test = self.ok("POST", "tests", {"title": title, "subject": "therm", "acceptance": acceptance})["test_id"]
        status, answer = self.admin("POST", "/api/agile/p/%d/goldmine/requirements" % self.pid,
                                    {"title": title, "statement": "Le moteur reste froid.", "test_ref": test})
        self.assertEqual(status, 200, answer)
        return test

    def campaign(self, test, *protos):
        """The address of the plan, and of the result of `test` for each prototype."""
        code = self.ok("POST", "plans", {"title": "Campagne", "tests": [test], "location": self.place})["code"]
        self.ok("POST", "plans/%s/status" % code, {"status": "sent"})
        ids = [self.ok("POST", "plans/%s/bundles" % code, {"proto": p})["id"] for p in protos]
        return ["plans/" + code] + ["plans/%s/bundles/%d/results/%s" % (code, i, test) for i in ids]

    def words(self, rest):
        with self.admin.opener.open(self.admin.base + self.url(rest)) as resp:
            raw = resp.read()
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", zipfile.ZipFile(io.BytesIO(raw)).read("word/document.xml").decode("utf-8")))

    def requirement(self, test):
        return next(r for r in self.ok("GET", "verification")["requirements"] if r["tests"][0]["test_id"] == test)

    def test_criterion_changed_after_the_result(self):
        test = self.a_test("Échauffement")
        plan, p1, p2 = self.campaign(test, "P1", "P2")
        self.assertIn(OLD, self.words(plan + "/plan.docx"))
        self.ok("PUT", p1, {"result": "passed", "note": "78 °C"})
        self.assertFalse(self.requirement(test)["tests"][0]["criterion_changed"])
        self.ok("PATCH", "tests/" + test, {"acceptance": NEW})
        self.ok("PUT", p1, {"note": "78 °C, sonde au stator"})  # a note is not a new judgement
        card = self.ok("GET", "tests/" + test)
        self.assertEqual([(r["criterion"], r["criterion_changed"]) for r in card["executions"]], [(OLD, True)])
        self.assertEqual([(h["old_value"], h["new_value"]) for h in card["history"] if h["field"] == "acceptance criteria"], [(OLD, NEW)])
        said = self.requirement(test)
        self.assertEqual((said["verdict"], said["tests"][0]["criterion_changed"]), ("verified", True))
        text = self.words(plan + "/plan.docx")
        self.assertRegex(text, "applied to P1 +" + OLD)
        self.assertRegex(text, "Criteria today +" + NEW)
        self.assertIn(OLD, self.words(plan + "/results-summary.docx"))
        self.ok("PUT", p2, {"result": "failed", "note": "78 °C"})
        self.ok("PUT", p1, {"result": "failed"})  # judged again: against the criterion of today
        self.assertEqual({r["criterion"] for r in self.ok("GET", "tests/" + test)["executions"]}, {NEW})
        self.assertNotIn(OLD, self.words(plan + "/plan.docx"))

    def test_a_result_recorded_before_says_nothing(self):
        test = self.a_test("Ancien résultat")
        plan, p1 = self.campaign(test, "P1")
        self.ok("PUT", p1, {"result": "passed"})
        with db.connect() as conn:
            conn.execute("UPDATE testing_results SET criterion = NULL WHERE test_id = ?", (test,))
            conn.commit()
        self.ok("PUT", p1, {"note": "note ajoutée"})
        run = self.ok("GET", "tests/" + test)["executions"][0]
        self.assertEqual((run["criterion"], run["criterion_changed"]), (None, False))
        self.assertIn("not recorded with the result", self.words(plan + "/plan.docx"))

    def test_a_note_added_to_an_old_campaign_does_not_bring_its_result_back(self):
        test = self.a_test("Deux campagnes")
        _plan, first = self.campaign(test, "P1")
        self.ok("PUT", first, {"result": "passed"})
        _plan, second = self.campaign(test, "p1")
        self.ok("PUT", second, {"result": "failed", "note": "92 °C"})
        self.age(test, 2)
        self.ok("PUT", first, {"note": "rapport du laboratoire au dossier"})
        self.assertEqual(self.requirement(test)["verdict"], "failed")
        card = self.ok("GET", "tests/" + test)
        self.assertEqual((card["verdict"], [r["result"] for r in card["executions"]]), ("failed", ["failed", "passed"]))  # newest first
        self.ok("PUT", second, {"result": "abandoned"})  # a test given up proves nothing: the first campaign stands
        self.assertEqual(self.requirement(test)["verdict"], "verified")

    def age(self, test, minutes):
        """As if the results were recorded some minutes ago (the clock has one second)."""
        with db.connect() as conn:
            conn.execute("UPDATE testing_results SET updated_at = strftime('%Y-%m-%dT%H:%M:%S+00:00', updated_at, ?) WHERE test_id = ?",
                         ("-%d minutes" % minutes, test))
            conn.commit()


class OrderTest(unittest.TestCase):
    def row(self, rank, at, result):
        return dict({"test_id": "T", "proto": "Pompe", "at": at, "result": result}, **({"plan_rank": rank} if rank else {}))

    def verdict(self, rows):
        return verification.verdicts(verification.in_order(rows))

    def test_a_measure_stays_at_its_date_among_the_plans(self):
        order = [(1, "9", "passed"), (2, "3", "failed"), (None, "5", "derogation")]  # plan 1 touched last
        for rows in (order, order[::-1]):
            self.assertEqual(self.verdict([self.row(*r) for r in rows]), {"T": "derogation"})
        self.assertEqual(self.verdict([self.row(*r) for r in order[:2]]), {"T": "failed"})
        self.assertEqual(self.verdict([self.row(None, "2", "failed"), self.row(3, "4", "passed")]), {"T": "passed"})


if __name__ == "__main__":
    unittest.main()
