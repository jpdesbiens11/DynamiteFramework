"""What was right when it was entered stays accepted; links follow a restored Space (AGI-16, AGI-18, DAT-9, JSA-11)."""
import csv
import io
import json
import unittest

from core import db
from tests.server import ServerCase
from tools.api_client import Client


class KeptValuesCase(ServerCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pid = cls.space("GAR")
        cls.base = "/api/agile/p/%d" % cls.pid
        cls.raw = Client("http://127.0.0.1:{}".format(cls.port))
        cls.raw.login("admin", "admin")
        cls.kind = cls.admin("GET", cls.base + "/meta")[1]["types"][0]["id"]

    def test_an_export_never_changed_comes_back(self):
        gone = self.person("partie", {self.pid: "editor"})
        number = self.admin("POST", self.base + "/issues", {"type_id": self.kind, "title": "Ticket", "assignee_id": gone.uid})[1]["number"]
        with db.connect() as conn:
            now = db.utc_now()
            cols = {r[1] for r in conn.execute("PRAGMA table_info(agile_sprints)")}
            values = {k: v for k, v in {"project_id": self.pid, "name": "Sprint 1", "state": "closed", "created_at": now, "updated_at": now}.items() if k in cols}
            sprint = conn.execute("INSERT INTO agile_sprints ({}) VALUES ({})".format(",".join(values), ",".join("?" * len(values))), list(values.values())).lastrowid
            conn.execute("UPDATE agile_issues SET sprint_id = ? WHERE project_id = ? AND number = ?", (sprint, self.pid, number))
            conn.execute("DELETE FROM memberships WHERE user_id = ?", (gone.uid,))
        text = self.raw.raw_get(self.base + "/export/tickets")[2].decode("utf-8-sig")
        report = self.admin("POST", self.base + "/import/tickets", {"csv": text})[1]
        self.assertNotIn("introuvable", json.dumps(report, ensure_ascii=False))
        rows = list(csv.DictReader(io.StringIO(text), delimiter=";" if ";" in text.split("\n")[0] else ","))
        self.assertEqual(next(r["sprint"] for r in rows if r["title"] == "Ticket"), "Sprint 1")
        with db.connect() as conn:
            row = conn.execute("SELECT sprint_id, assignee_id FROM agile_issues WHERE project_id = ? AND number = ?", (self.pid, number)).fetchone()
        self.assertEqual(tuple(row), (sprint, gone.uid))

    def test_hours_on_a_line_turned_off_since_can_be_submitted(self):
        status, made = self.admin("POST", "/api/timesheet/entries", {"project_id": self.pid, "work_date": "2026-11-02", "hours": 2, "description": "Essais"})
        self.assertEqual(status, 200, made)
        with db.connect() as conn:
            code = conn.execute("SELECT task_key FROM timesheet_entries WHERE project_id = ?", (self.pid,)).fetchone()[0]
            conn.execute("UPDATE timesheet_budget_lines SET active = 0 WHERE code = ?", (code,))
        status, answer = self.admin("POST", "/api/timesheet/week/submit", {"start": "2026-11-02"})
        self.assertEqual(status, 200, answer)
        status, _a = self.admin("POST", "/api/timesheet/entries", {"project_id": self.pid, "work_date": "2026-11-09", "hours": 2, "description": "x", "task_key": code})
        self.assertEqual(status, 400)

    def test_page_links_follow_a_restored_space(self):
        pid = self.space("LIE")
        pages = "/api/dynamite/p/%d/pages" % pid
        a, b = (self.admin("POST", pages, {"title": t, "body": []})[1]["id"] for t in "AB")
        text = "Voir [[PG-%d]] puis [[PG-%d|la suite]], pas [[PG-999999]]" % (a, b)
        with db.connect() as conn:
            conn.execute("UPDATE dynamite_versions SET body = ? WHERE page_id = ?", (json.dumps([{"type": "paragraph", "content": [{"text": text}]}]), a))
        data = self.raw.raw_get("/api/admin/projects/%d/backup.zip" % pid)[2]
        done = self.raw.upload("/api/admin/restore?key=LIEB", data, "application/zip", "s.zip")
        with db.connect() as conn:
            new = {r["title"]: r["id"] for r in conn.execute("SELECT id, title FROM dynamite_pages WHERE project_id = ?", (done["project"]["id"],))}
            body = conn.execute("SELECT body FROM dynamite_versions WHERE page_id = ?", (new["A"],)).fetchone()[0]
        self.assertIn("Voir [[PG-%d]] puis [[PG-%d|la suite]], pas [[PG-999999]]" % (new["A"], new["B"]), body)

    def test_a_date_being_typed_is_refused(self):
        number = self.admin("POST", self.base + "/issues", {"type_id": self.kind, "title": "Daté"})[1]["number"]
        url = self.base + "/issues/%d" % number
        self.assertEqual(self.admin("PATCH", url, {"due_date": "0007-02-02"})[0], 400)
        self.assertEqual(self.admin("PATCH", url, {"due_date": "2027-03-15"})[0], 200)


if __name__ == "__main__":
    unittest.main()
