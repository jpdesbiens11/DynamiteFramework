"""What a guest, or a member without the access, still received by a side door (IDR-4, IDR-6, IDR-7, SEC-5, DIA-5)."""
import json
import unittest

from core import db
from tests.server import Client, ServerCase


class GuestLimitsCase(ServerCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pid = cls.space("PUB")
        cls.member = cls.person("personne.secrete", {cls.pid: "editor"})
        with db.connect() as conn:
            conn.execute("UPDATE users SET title = 'Experte du joint' WHERE id = ?", (cls.member.uid,))

    def open_to(self, *pids):
        self.assertEqual(self.admin("PUT", "/api/admin/guest", {"enabled": True, "projects": list(pids)})[0], 200)
        guest = Client(self.port)
        status, me = guest("POST", "/api/login/guest")
        self.assertEqual(status, 200)
        guest.csrf = me["csrf"]
        return guest

    def test_an_archived_space_is_closed_to_guests(self):
        gone = self.space("FINI")
        guest = self.open_to(self.pid, gone)
        path = "/api/agile/p/%d/issues" % gone
        self.assertEqual(guest("GET", path)[0], 200)
        self.admin("PATCH", "/api/admin/projects/%d" % gone, {"is_archived": True})
        self.assertEqual(guest("GET", path)[0], 404)
        self.assertEqual(guest("GET", "/api/agile/p/%d/issues" % self.pid)[0], 200)

    def test_a_guest_finds_no_account(self):
        self.admin("POST", "/api/ui-audit", {"kind": "bug", "page": "#/home", "page_title": "Accueil", "description": "OBSERVATION interne"})
        guest = self.open_to(self.pid)
        for path in ("/api/search?q=secrete", "/api/search?q=OBSERVATION", "/api/directory", "/api/agile/p/%d/meta" % self.pid,
                     "/api/exploration/p/%d/plan" % self.pid, "/api/exploration/p/%d/people" % self.pid):
            status, answer = guest("GET", path)
            self.assertEqual(status, 200, path)
            self.assertNotIn("personne.secrete", json.dumps(answer), path)
            self.assertNotIn("OBSERVATION interne", json.dumps(answer), path)
        self.assertIn("personne.secrete", json.dumps(self.member("GET", "/api/search?q=secrete")[1]))
        self.assertIn("Experte du joint", json.dumps(self.member("GET", "/api/directory")[1]))

    def test_revisions_name_no_space(self):
        self.space("RACHAT", "Rachat de la société X")
        status, made = self.admin("POST", "/api/baselines", {"title": "Juin", "note": ""})
        self.assertEqual(status, 200, made)
        status, answer = self.member("GET", "/api/baselines")
        self.assertEqual(status, 200)
        self.assertNotIn("RACHAT", json.dumps(answer))
        self.assertGreater(answer["baselines"][0]["space_count"], 1)
        self.assertIn("RACHAT", json.dumps(self.admin("GET", "/api/baselines")[1]))

    def test_changes_hide_the_process_side(self):
        base = "/api/diamond/p/%d" % self.pid
        line = self.admin("POST", base + "/process/lines", {"name": "LIGNE-SECRETE"})[1]["created"]
        op = self.admin("POST", base + "/process/lines/%d/ops" % line, {"name": "OPERATION-SECRETE"})[1]["created"]
        self.admin("POST", base + "/pfmea/rows", {"operation_id": op, "failure_mode": "DEFAILLANCE-SECRETE", "effect": "Fuite", "cause": "Buse"})
        self.admin("POST", base + "/risks", {"title": "Surchauffe visible", "probability": 3, "impact": 4})
        path = "/api/changes?space=PUB&since=all"
        for who in (self.member, self.open_to(self.pid)):
            status, answer = who("GET", path)
            self.assertEqual(status, 200)
            self.assertNotIn("SECRETE", json.dumps(answer))
            self.assertIn("Surchauffe visible", json.dumps(answer))
        self.assertIn("LIGNE-SECRETE", json.dumps(self.admin("GET", path)[1]))


if __name__ == "__main__":
    unittest.main()
