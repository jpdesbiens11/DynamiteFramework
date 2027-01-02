"""Two people with the same form open: nobody's work is erased without a word (core/edits.py, CON-1)."""
import shutil
import subprocess
import unittest

from core import db, edits
from tests.server import BASE_DIR, ServerCase


class EditsCase(ServerCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pid = cls.space("EDI")
        cls.anne, cls.bob = (cls.person(name, {cls.pid: "editor"}) for name in ("anne", "bob"))
        cls.anne("GET", "/api/testing/tests?space=EDI")  # the Test Base of the Space is copied at its first opening
        with db.connect() as conn:
            cls.tid = conn.execute("SELECT test_id FROM testing_tests WHERE project_id = ? ORDER BY test_id", (cls.pid,)).fetchone()[0]
            cls.location = conn.execute("SELECT code FROM testing_lists WHERE kind = 'location' AND active = 1").fetchone()[0]

    def both(self, verb, url, read, mine, theirs, same):
        """Anne changes `mine`, Bob (page opened before) changes `theirs`: both stay. Bob changes `same`, which Anne just changed: 409."""
        old = read()
        self.assertEqual(self.anne(verb, url, dict(mine, was={k: old[k] for k in mine}))[0], 200)
        status, answer = self.bob(verb, url, dict(theirs, was={k: old[k] for k in theirs}))
        self.assertEqual(status, 200, answer)
        now = read()
        self.assertEqual({k: now[k] for k in dict(mine, **theirs)}, dict(mine, **theirs))
        status, answer = self.bob(verb, url, dict(same, was={k: old[k] for k in same}))
        self.assertEqual(status, 409, answer)
        self.assertIn("Correctif", answer["error"])
        self.assertEqual({k: read()[k] for k in mine}, mine)
        return answer["error"]

    def test_a_result_keeps_what_the_other_person_typed(self):
        code = self.anne("POST", "/api/testing/plans?space=EDI", {"title": "Campagne", "tests": [self.tid], "location": self.location})[1]["code"]
        plan = "/api/testing/plans/" + code + "%s?space=EDI"
        self.assertEqual(self.anne("POST", plan % "/status", {"status": "sent"})[0], 200)
        bundle = self.anne("POST", plan % "/bundles", {"proto": "P1"})[1]["id"]
        url = plan % "/bundles/{}/results/{}".format(bundle, self.tid)

        def result():
            return self.anne("GET", plan % "")[1]["plan"]["bundles"][0]["results"].get(self.tid) or {"result": "", "note": "", "evidence": []}

        self.assertEqual(self.anne("PUT", url, {"result": "failed", "note": "Fuite au joint"})[0], 200)
        self.assertEqual(self.bob("PUT", url, {"evidence": [], "was": {"evidence": []}})[0], 200)  # Bob's page shows no result yet
        self.assertEqual((result()["result"], result()["note"]), ("failed", "Fuite au joint"))
        status, answer = self.bob("PUT", url, {"result": "passed", "was": {"result": ""}})
        self.assertEqual(status, 409)
        self.assertEqual(result()["result"], "failed")
        self.both("PATCH", plan % "", lambda: self.anne("GET", plan % "")[1]["plan"],
                  {"purpose": "Qualifier le joint"}, {"docno": "DOC-12"}, {"purpose": "Autre but"})

    def test_a_test_record(self):
        url = "/api/testing/tests/%s?space=EDI" % self.tid
        error = self.both("PATCH", url, lambda: self.anne("GET", url)[1]["test"], {"acceptance": "Aucune fuite à 2 bar"},
                          {"notes": "Banc réservé"}, {"acceptance": "3 bar"})
        self.assertIn("Une autre personne a modifié", error)  # Bob wrote last, another field: he is not told that he did it
        self.assertEqual(self.anne("PATCH", url, {"notes": "Banc libre", "was": {"notes": "ancienne"}})[0], 409)
        self.assertIn("Bob a modifié", self.anne("PATCH", url, {"notes": "Banc libre", "was": {"notes": "ancienne"}})[1]["error"])
        # a script that sends no « was » writes as before
        self.assertEqual(self.bob("PATCH", url, {"acceptance": "3 bar"})[0], 200)

    def test_an_exploration_task(self):
        base = "/api/exploration/p/%d" % self.pid
        task = self.admin("POST", base + "/tasks", {"title": "Essai de fuite", "owner_id": self.anne.uid, "duration_weeks": 2})[1]["id"]
        url = "%s/tasks/%d" % (base, task)
        read = lambda: next(t for t in self.anne("GET", base + "/plan")[1]["tasks"] if t["id"] == task)
        old = read()
        self.assertEqual(self.anne("PATCH", url, {"progress": 80, "was": {"progress": old["progress"]}})[0], 200)
        status, answer = self.admin("PATCH", url, {"duration_weeks": 3, "costs": [{"category": "MAT", "label": "Joint", "amount": 5, "country": ""}],
                                                   "was": {"duration_weeks": old["duration_weeks"], "costs": old["costs"]}})
        self.assertEqual(status, 200, answer)
        now = read()
        self.assertEqual((now["progress"], now["duration_weeks"], len(now["costs"])), (80, 3, 1))
        self.assertEqual(self.admin("PATCH", url, {"costs": [], "was": {"costs": old["costs"]}})[0], 409)  # a line was added since
        self.assertEqual(self.admin("PATCH", url, {"progress": 10, "was": {"progress": old["progress"]}})[0], 409)

    def test_a_requirement_and_a_measure(self):
        self.admin("POST", "/api/agile/p/%d/goldmine/setup" % self.pid, {})
        status, made = self.anne("POST", "/api/agile/p/%d/goldmine/requirements" % self.pid, {"statement": "Le boîtier doit tenir 2 bar.", "test_ref": self.tid})
        self.assertEqual(status, 200, made)
        issue = "/api/agile/p/%d/issues/%d" % (self.pid, made["number"])
        old = self.anne("GET", issue)[1]["issue"]["requirement"]
        self.assertEqual(self.anne("PUT", issue + "/requirement", {"acceptance_criteria": "30 min", "was": {"acceptance_criteria": old["acceptance_criteria"]}})[0], 200)
        status, answer = self.admin("PUT", issue + "/requirement", {"rationale": "Client", "was": {"rationale": old["rationale"]}})
        self.assertEqual(status, 200, answer)
        now = self.anne("GET", issue)[1]["issue"]["requirement"]
        self.assertEqual((now["acceptance_criteria"], now["rationale"]), ("30 min", "Client"))
        self.assertEqual(self.admin("PUT", issue + "/requirement", {"acceptance_criteria": "1 h", "was": {"acceptance_criteria": old["acceptance_criteria"]}})[0], 409)
        process = self.anne("POST", "/api/headframe/p/%d/processes" % self.pid, {"name": "Achats"})[1]["created"]
        code = self.anne("POST", "/api/testing/measures?space=EDI", {"kind": "process", "target": process})[1]["code"]
        self.both("PATCH", "/api/testing/measures/%s?space=EDI" % code,
                  lambda: next(m for m in self.anne("GET", "/api/testing/measures?space=EDI")[1]["measures"] if m["code"] == code),
                  {"goal": 12}, {"notes": "Le matin"}, {"goal": 20})

    def test_a_promised_change_stays_positive_when_only_the_kind_changes(self):
        gain = self.anne("POST", "/api/headframe/p/%d/gains" % self.pid, {"title": "Ventes", "kind": "client_kept"})[1]["created"]
        code = self.anne("POST", "/api/testing/measures?space=EDI", {"kind": "gain", "target": gain})[1]["code"]  # hours never take « one side »
        url = "/api/testing/measures/%s?space=EDI" % code
        self.assertEqual(self.anne("PATCH", url, {"compare": 0, "goal": -5})[0], 200)
        self.assertEqual(self.anne("PATCH", url, {"compare": 1, "was": {"compare": 0}})[0], 400)

    def test_the_other_forms_of_the_same_kind(self):
        """Touched items of an ECN, lists of the Test Base, Codex reference, settings of a plan."""
        self.admin("POST", "/api/agile/p/%d/goldmine/setup" % self.pid, {})
        types = self.admin("GET", "/api/agile/p/%d/meta" % self.pid)[1]["types"]
        ecn = next(t["id"] for t in types if "ECN" in t["name"])
        number = self.admin("POST", "/api/agile/p/%d/issues" % self.pid, {"type_id": ecn, "title": "Joint"})[1]["number"]
        url = "/api/agile/p/%d/issues/%d/change/items" % (self.pid, number)

        def line(n):
            return {"item_type": "piece", "item_number": n, "item_title": "Joint", "rev_from": "A", "rev_to": "B", "disposition": "na"}
        status, made = self.admin("PUT", url, {"items": [line("DWG-1")], "was": {"items": []}})
        self.assertEqual(status, 200, made)
        self.assertEqual(self.admin("PUT", url, {"items": [line("DWG-9")], "was": {"items": []}})[0], 409)
        self.assertEqual(self.admin("PUT", url, {"items": [line("DWG-1"), line("DWG-2")], "was": {"items": made["items"]}})[0], 200)
        item = next(i for i in self.admin("GET", "/api/testing/lists")[1]["items"] if i["kind"] == "equipment")
        url = "/api/testing/lists/%d" % item["id"]
        self.assertEqual(self.admin("PATCH", url, {"label": "Banc A", "was": {"label": item["label"]}})[0], 200)
        self.assertEqual(self.admin("PATCH", url, {"label": "Banc B", "was": {"label": item["label"]}})[0], 409)
        self.assertEqual(self.admin("PATCH", url, {"category": "Essais", "details": {"notes": "x"}, "was": {"category": item["category"], "details": item["details"]}})[0], 200)
        url = "/api/exploration/p/%d/plan/settings" % self.pid
        self.assertEqual(self.admin("PUT", url, {"hourly_rate": "80", "was": {"hourly_rate": 0}})[0] in (200, 409), True)
        self.assertEqual(self.admin("PUT", url, {"hourly_rate": "90", "was": {"hourly_rate": 12345}})[0], 409)

    def test_the_same_value_written_differently_is_no_conflict(self):
        for a, b in ((None, ""), (5, 5.0), (5, "5"), (True, 1), (False, 0), (["T1", "T3"], "T1, T3"), ("a\r\nb", "a\nb ")):
            self.assertEqual(edits._plain(a), edits._plain(b), (a, b))
        self.assertNotEqual(edits._plain(None), edits._plain(0))  # unknown is not zero

    @unittest.skipUnless(shutil.which("node"), "needs Node")
    def test_the_screen_sends_what_changed(self):
        done = subprocess.run(["node", str(BASE_DIR / "tests" / "js" / "edits.js")], capture_output=True, text=True)
        self.assertEqual(done.stdout.strip(), "edits OK", done.stderr)


if __name__ == "__main__":
    unittest.main()
