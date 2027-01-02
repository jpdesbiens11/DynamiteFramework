"""What Forge says elsewhere than on its pages: the journal, the search, the spreadsheets, the presentation, Bob le mineur."""
import csv
import io
import json

from core import db
from modules.headframe import hooks
from tests.test_headframe_api import HeadframeCase


class SaysCase(HeadframeCase):
    def key(self):
        with db.connect() as conn:
            return conn.execute("SELECT key FROM projects WHERE id = ?", (self.pid,)).fetchone()[0]

    def journal(self, word):
        with db.connect() as conn:
            return [(r[0], json.loads(r[1])) for r in conn.execute("SELECT action, details FROM audit_log WHERE project_id = ? AND action LIKE ? ORDER BY id", (self.pid, word))]

    def sheet(self, what):
        return list(csv.DictReader(io.StringIO(self.call("GET", "/export/{}.csv".format(what)).lstrip("\ufeff")), delimiter=";"))

    def bob(self):
        with db.connect() as conn:
            return hooks.bot_summary(conn, self.pid, self.key(), lambda *where: " ".join(map(str, where)))


class JournalTest(SaysCase):
    def test_the_tools_of_an_activity_leave_a_line(self):
        _p, _s, a = self.tree()
        tool = self.add("tools", name="Assistant")
        before = len(self.journal("headframe_activities_update"))
        self.call("PATCH", "/activities/{}".format(a), {"tools_after": [tool]})
        lines = self.journal("headframe_activities_update")[before:]
        self.assertEqual([(d["code"], d["changes"]) for _a, d in lines], [("A-1", {"tools_after": [[], ["O-1"]]})])
        self.call("PATCH", "/activities/{}".format(a), {"tools_after": [tool]})
        self.assertEqual(len(self.journal("headframe_activities_update")), before + 1, "nothing changed, nothing written")

    def test_a_new_order_leaves_a_line(self):
        for name in ("Un", "Deux"):
            p = self.add("processes", name=name)
        self.call("POST", "/processes/{}/move".format(p), {"direction": "up"})
        self.assertEqual([(d["code"], d["changes"]) for _a, d in self.journal("headframe_processes_order")], [("P-2", {"position": [2, 1]})])
        self.call("POST", "/processes/{}/move".format(p), {"direction": "up"})
        self.assertEqual(len(self.journal("headframe_processes_order")), 1, "already first")


class ArchivedAboveTest(SaysCase):
    def test_what_is_under_an_archive_is_neither_found_nor_restored_alone(self):
        p, s, a = self.tree()
        for table, item, name in (("processes", p, "Zinguer la pièce"), ("steps", s, "Zinguer à chaud"), ("activities", a, "Zinguer le bord")):
            self.call("PATCH", "/{}/{}".format(table, item), {"name": name})
        self.add("fmea", activity_id=a, failure_mode="Zinguer trop mince", severity=9)
        found = lambda: {r["title"].split()[0] for r in self.admin("GET", "/api/search?q=zinguer&space=" + self.key())[1]["results"] if r["project"] == self.key()}
        self.assertEqual(found(), {"P-1", "E-1", "A-1", "D-1"})
        self.call("POST", "/steps/{}/archive".format(s))
        self.assertEqual(found(), {"P-1"})
        self.call("POST", "/processes/{}/archive".format(p))
        self.assertEqual(found(), set())
        error = self.call("POST", "/steps/{}/restore".format(s), expect=409)["error"]
        self.assertIn("P-1", error.split("Correctif")[1])
        self.call("POST", "/processes/{}/restore".format(p))
        self.call("POST", "/steps/{}/restore".format(s))
        self.assertEqual(found(), {"P-1", "E-1", "A-1", "D-1"})


del HeadframeCase, SaysCase
