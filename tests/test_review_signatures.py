"""The yearly review keeps what each person signed, wrote and gave (HON-4, HON-5, DAT-16)."""
import unittest

from core import db
from tests.server import ServerCase

YEAR = 2026


class ReviewSignaturesCase(ServerCase):
    def pair(self, name, kind="employee"):
        """(employee, manager): the manager is chosen in the employee's settings."""
        boss, person = self.person("chef-" + name), self.person(name)
        self.assertEqual(person("PUT", "/api/me/prefs", {"manager_id": boss.uid})[0], 200)
        if kind == "intern":
            self.assertEqual(boss("PATCH", "/api/profile/%d" % person.uid, {"kind": "intern"})[0], 200)
        return person, boss, "/api/reviews/%d/%d" % (person.uid, YEAR)

    def started(self, person, boss, base):
        status, made = person("POST", "/api/objectives/%d/%d" % (person.uid, YEAR), {"kind": "annual", "title": "Livrer 10 modules"})
        self.assertEqual(status, 200, made)
        for who in (person, boss):
            self.assertEqual(who("POST", base + "/sign/start")[0], 200)
        return made["id"]

    def phases(self, who, person):
        return who("GET", "/api/reviews/%d?year=%d" % (person.uid, YEAR))[1]["phases"]

    def test_a_signature_falls_when_the_manager_changes_the_text(self):
        person, boss, base = self.pair("lea")
        oid = self.started(person, boss, base)
        item = {"phase": "mid", "item_type": "objective", "item_id": oid}
        self.assertEqual(person("PUT", base + "/item", dict(item, employee_comment="À 60 %"))[0], 200)
        self.assertEqual(boss("PUT", base + "/item", dict(item, manager_comment="Bon rythme"))[0], 200)
        self.assertEqual(person("POST", base + "/sign/mid")[0], 200)
        for path, body in (("/item", dict(item, manager_comment="Insuffisant")), ("/phase/mid", {"manager_comment": "Année insuffisante"})):
            self.assertEqual(boss("PUT", base + path, body)[0], 200)
            self.assertIsNone(self.phases(boss, person)["mid"]["employee_signed_at"], path)
            with db.connect() as conn:
                told = conn.execute("SELECT excerpt FROM mentions WHERE user_id = ? ORDER BY id DESC", (person.uid,)).fetchone()[0]
            self.assertIn("après votre signature", told)
            self.assertEqual(person("POST", base + "/sign/mid")[0], 200)
        self.assertEqual(boss("POST", base + "/sign/mid")[0], 200)
        self.assertTrue(self.phases(boss, person)["mid"]["signed"])

    def test_signed_objectives_do_not_change(self):
        person, boss, base = self.pair("zoe")
        oid = self.started(person, boss, base)
        self.assertEqual(person("PATCH", "/api/objectives/item/%d" % oid, {"title": "Livrer 2 modules"})[0], 409)
        self.assertEqual(person("POST", "/api/objectives/%d/%d" % (person.uid, YEAR), {"kind": "annual", "title": "Autre"})[0], 409)
        self.assertEqual(person("PATCH", "/api/objectives/item/%d" % oid, {"title": "Livrer 10 modules", "progress": 40})[0], 200)
        self.assertEqual(boss("POST", base + "/reopen/start")[0], 200)
        self.assertEqual(person("PATCH", "/api/objectives/item/%d" % oid, {"title": "Livrer 8 modules"})[0], 200)

    def test_an_example_keeps_the_score(self):
        person, boss, base = self.pair("paul", "intern")
        self.started(person, boss, base)
        with db.connect() as conn:  # « Mi-stage » signed by both: « Évaluation finale » is open
            conn.execute("INSERT INTO review_phases (user_id, year, phase, employee_signed_at, manager_signed_at) VALUES (?, ?, 'mid', 'x', 'x')",
                         (person.uid, YEAR))
        for body in ({"score": 3}, {"comment": "A trouvé la fuite seul"}):
            self.assertEqual(boss("PUT", base + "/rating", dict(body, criterion="technique"))[0], 200)
        rating = boss("GET", "/api/reviews/%d?year=%d" % (person.uid, YEAR))[1]["ratings"]["technique"]
        self.assertEqual(rating, {"score": 3, "comment": "A trouvé la fuite seul"})
        self.assertEqual(boss("PUT", base + "/rating", {"criterion": "technique", "score": ""})[0], 200)  # taken back on purpose
        self.assertEqual(boss("PUT", base + "/rating", {"criterion": "technique"})[0], 400)

    def test_a_comment_goes_to_the_right_person(self):
        anne, chief, _base = self.pair("anne")
        bruno, boss, base = self.pair("bruno")
        topic = bruno("GET", "/api/training/topics")[1]["topics"][5]["id"]
        for who in (anne, bruno):
            self.started(who, {anne: chief, bruno: boss}[who], "/api/reviews/%d/%d" % (who.uid, YEAR))
        plan = "/api/training/plan/%d/items?year={}".format(YEAR)
        item = anne("POST", plan % anne.uid, {"topic_id": topic, "year": YEAR})[1]["id"]
        body = {"phase": "mid", "item_type": "training", "item_id": item}
        self.assertEqual(chief("PUT", "/api/reviews/%d/%d/item" % (anne.uid, YEAR), dict(body, manager_comment="Pour Anne"))[0], 200)
        with db.connect() as conn:  # removed by an older version, which left the comment behind
            conn.execute("DELETE FROM training_items WHERE id = ?", (item,))
        again = bruno("POST", plan % bruno.uid, {"topic_id": topic, "year": YEAR})[1]["id"]
        self.assertEqual(again, item, "the database gave the number again")
        self.assertEqual(boss("PUT", base + "/item", dict(body, manager_comment="Pour Bruno"))[0], 200)
        seen = bruno("GET", "/api/reviews/%d?year=%d" % (bruno.uid, YEAR))[1]["reviews"]
        self.assertEqual(seen["training:%d" % item]["mid"]["manager_comment"], "Pour Bruno")
        self.assertNotIn("Pour Bruno", str(anne("GET", "/api/reviews/%d?year=%d" % (anne.uid, YEAR))[1]["reviews"]))
        self.assertEqual(bruno("DELETE", "/api/training/items/%d" % item)[0], 200)
        with db.connect() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM review_items WHERE item_type = 'training'").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
