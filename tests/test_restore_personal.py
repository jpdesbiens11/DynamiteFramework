"""A Space restored beside the original never counts the hours or the lessons of a person twice (core/personal_rows.py, DAT-2)."""
import unittest

from core import db
from tests.server import ServerCase

START = "2026-12-07"  # a Monday


class RestorePersonalCase(ServerCase):
    def total(self):
        return self.admin("GET", "/api/timesheet/week?start=" + START)[1]["total"]

    def plan(self):
        with db.connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM training_items").fetchone()[0]

    def prepare(self, key):
        pid = self.space(key)
        for day, text in ((START, "Essais"), (START, "Essais"), ("2026-12-08", "Rapport " + key)):  # two identical lines are two lines
            status, answer = self.admin("POST", "/api/timesheet/entries", {"project_id": pid, "work_date": day, "hours": 2, "description": text})
            self.assertEqual(status, 200, answer)
        with db.connect() as conn:
            now, uid = db.utc_now(), conn.execute("SELECT id FROM users WHERE username = 'admin'").fetchone()[0]
            tid = conn.execute("INSERT INTO training_topics (project_id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                               (pid, "Relire " + key, now, now)).lastrowid
            item = conn.execute("INSERT INTO training_items (topic_id, user_id, year, created_at, updated_at) VALUES (?, ?, 2026, ?, ?)",
                                (tid, uid, now, now)).lastrowid
            conn.execute("INSERT INTO training_attempts (item_id, score, right_count, total, created_at) VALUES (?, 100, 1, 1, ?)", (item, now))
        return pid

    def test_hours_deleted_since_do_not_come_back_while_the_space_is_here(self):
        before = self.total()
        pid = self.prepare("RET")
        self.assertEqual(self.admin("POST", "/api/admin/restore-points", {"note": "y"})[0], 200)
        point = self.admin("GET", "/api/admin/restore-points")[1]["points"][0]["name"]
        with db.connect() as conn:
            conn.execute("DELETE FROM timesheet_entries WHERE project_id = ? AND description = 'Rapport RET'", (pid,))
            conn.execute("DELETE FROM training_items WHERE topic_id IN (SELECT id FROM training_topics WHERE project_id = ?)", (pid,))
        plan = self.plan()
        status, done = self.admin("POST", "/api/admin/restore-points/%s/space" % point, {"key": "RET", "new_key": "RETB"})
        self.assertEqual(status, 200, done)
        self.assertEqual((self.total(), self.plan()), (before + 4, plan))
        with db.connect() as conn:
            conn.execute("DELETE FROM timesheet_entries WHERE project_id = ?", (pid,))

    def test_hours_and_lessons_are_not_doubled(self):
        pid = self.prepare("HRS")
        self.assertEqual((self.total(), self.plan()), (6, 1))
        self.assertEqual(self.admin("POST", "/api/admin/restore-points", {"note": "x"})[0], 200)
        point = self.admin("GET", "/api/admin/restore-points")[1]["points"][0]["name"]
        status, done = self.admin("POST", "/api/admin/restore-points/%s/space" % point, {"key": "HRS", "new_key": "HRSB"})
        self.assertEqual(status, 200, done)
        self.assertEqual((self.total(), self.plan()), (6, 1))
        self.assertEqual((done["skipped"]["timesheet_entries"], done["skipped"]["training_items"]), (3, 1))
        # the original goes: its hours come back with the Space, once, however many times it is restored
        self.admin("PATCH", "/api/admin/projects/%d" % pid, {"is_archived": True})
        backup = self.admin("POST", "/api/admin/projects/%d/delete" % pid, {"confirm_key": "HRS"})[1]["backup"]
        self.assertEqual((self.total(), self.plan()), (0, 0))
        for key in ("HRS", "HRSC"):
            status, done = self.admin("POST", "/api/admin/backups/%s/restore" % backup, {"key": key})
            self.assertEqual(status, 200, done)
            self.assertEqual((self.total(), self.plan()), (6, 1), key)


if __name__ == "__main__":
    unittest.main()
