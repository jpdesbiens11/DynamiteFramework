"""A deleted Space's number is never given to another one (core/space_ids.py, DAT-1)."""
import unittest

from core import db
from tests.server import Client, ServerCase


class SpaceIdCase(ServerCase):
    def delete(self, pid, key):
        self.assertEqual(self.admin("PATCH", "/api/admin/projects/%d" % pid, {"is_archived": True})[0], 200)
        status, answer = self.admin("POST", "/api/admin/projects/%d/delete" % pid, {"confirm_key": key})
        self.assertEqual(status, 200, answer)
        return answer["backup"]

    def test_a_new_space_gets_neither_the_number_nor_the_guests(self):
        old = self.space("SEC")
        keep = self.space("PUB")
        late = self.space("LATE")
        self.assertEqual(self.admin("PUT", "/api/admin/guest", {"enabled": True, "projects": [keep, late]})[0], 200)
        backup = self.delete(late, "LATE")
        new = self.space("PRV")
        self.assertGreater(new, late)
        guest = Client(self.port)
        status, me = guest("POST", "/api/login/guest")
        self.assertEqual(status, 200)
        self.assertEqual(self.admin("GET", "/api/admin/guest")[1]["guest"], {"enabled": True, "projects": [keep]})
        guest.csrf = me["csrf"]
        self.assertIn(guest("GET", "/api/agile/p/%d/issues" % new)[0], (403, 404))
        # the three ways to create a Space: here, a restored backup (also after the last Space went away)
        self.delete(new, "PRV")
        status, answer = self.admin("POST", "/api/admin/backups/%s/restore" % backup, {"key": "LATE"})
        self.assertEqual(status, 200, answer)
        self.assertGreater(answer["project"]["id"], new)
        self.assertGreater(keep, old)

    def test_the_last_guest_space_deleted_closes_the_guest_access(self):
        only = self.space("ONLY")
        self.assertEqual(self.admin("PUT", "/api/admin/guest", {"enabled": True, "projects": [only]})[0], 200)
        self.delete(only, "ONLY")
        self.assertEqual(self.admin("GET", "/api/admin/guest")[1]["guest"], {"enabled": False, "projects": []})

    def test_a_space_deleted_before_this_rule_keeps_its_number_too(self):
        gone = self.space("AVANT")
        self.delete(gone, "AVANT")
        with db.connect() as conn:
            conn.execute("DELETE FROM app_settings WHERE key = 'last_space_id'")
        self.assertGreater(self.space("APRES"), gone)


if __name__ == "__main__":
    unittest.main()
