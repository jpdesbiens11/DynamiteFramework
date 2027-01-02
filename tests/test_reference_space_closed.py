"""The reference Space closed to somebody (archived, or not among the guest's Spaces): no error 500, nothing of it shown, no role given."""
import unittest

from core import db
from tests.server import Client, ServerCase

PAGES = ("/api/testing/tests", "/api/testing/measures", "/api/testing/plans", "/api/testing/options")


class ReferenceSpaceCase(ServerCase):
    def setUp(self):
        self.demo = next(p["id"] for p in self.admin("GET", "/api/admin/projects")[1]["projects"] if p["key"] == "DEMO")

    def role(self, username):
        with db.connect() as conn:
            row = conn.execute("SELECT m.role FROM memberships m JOIN users u ON u.id = m.user_id WHERE u.username = ? AND m.project_id = ?",
                               (username, self.demo)).fetchone()
        return row and row["role"]

    def check(self, client, key):
        for url in PAGES:
            status, answer = client("GET", url)
            self.assertEqual(status, 404, url)
            self.assertIn("Correctif", answer["error"])
            self.assertEqual(client("GET", url + "?space=" + key)[0], 200, url)
        for _ in range(2):  # the first visit used to work, and to break the next ones
            status, tools = client("GET", "/api/tools/catalog")
            self.assertEqual(status, 200)
            self.assertTrue(tools["methods"])
            self.assertEqual({(m["page_id"], m["faq_id"]) for m in tools["methods"]} | {(tools["hub_page"], None)}, {(None, None)})

    def test_archived(self):
        pid = self.space("ARC")
        member, newcomer = self.person("membre", {pid: "editor"}), self.person("nouveau", {pid: "editor"})
        self.assertEqual(member("GET", "/api/testing/tests")[0], 200)
        self.assertTrue(member("GET", "/api/tools/catalog")[1]["hub_page"])
        self.assertEqual(self.role("membre"), "editor")
        self.assertEqual(self.admin("PATCH", "/api/admin/projects/%d" % self.demo, {"is_archived": True})[0], 200)
        try:
            self.check(member, "ARC")
            self.check(newcomer, "ARC")
            self.assertEqual(newcomer("POST", "/api/help/headlamp/join", {})[0], 404)
            self.assertIsNone(self.role("nouveau"))
        finally:
            self.admin("PATCH", "/api/admin/projects/%d" % self.demo, {"is_archived": False})
        self.assertEqual(newcomer("GET", "/api/testing/tests")[0], 200)  # open again: at home like before
        self.assertEqual(self.role("nouveau"), "editor")

    def test_guest_without_it(self):
        pid = self.space("INV")
        self.assertEqual(self.admin("PUT", "/api/admin/guest", {"enabled": True, "projects": [pid]})[0], 200)
        guest = Client(self.port)
        guest.csrf = guest("POST", "/api/login/guest")[1]["csrf"]
        self.check(guest, "INV")
        self.assertIsNone(self.role("invite"))
        from modules.help import reference
        with db.connect() as conn:  # what every start-up does
            reference.enrol_everyone(conn, self.demo)
        self.assertIsNone(self.role("invite"))


if __name__ == "__main__":
    unittest.main()
