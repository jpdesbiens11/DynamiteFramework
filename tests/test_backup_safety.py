"""A Space's backup on another site, an older site, or written by someone else (DAT-5, 6, 11 to 15); what a deletion costs (AGI-17)."""
import hashlib
import io
import json
import types
import unittest
import zipfile

from core import backup, db, uploads
from core.errors import ApiError
from tests.server import ServerCase
from tools.api_client import ApiFailure, Client


class BackupSafetyCase(ServerCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.raw = Client("http://127.0.0.1:{}".format(cls.port))
        cls.raw.login("admin", "admin")
        cls.pid = cls.space("SAU")
        cls.anne = cls.person("anne", {cls.pid: "editor"})
        cls.bob = cls.person("bob", {cls.pid: "editor"})
        kinds = cls.admin("GET", "/api/agile/p/%d/meta" % cls.pid)[1]["types"]
        cls.anne("POST", "/api/agile/p/%d/issues" % cls.pid, {"type_id": kinds[0]["id"], "title": "Ticket d'Anne", "assignee_id": cls.anne.uid})
        cls.anne("POST", "/api/timesheet/entries", {"project_id": cls.pid, "work_date": "2026-12-07", "hours": 3, "description": "Essais"})
        cls.zip = cls.raw.raw_get("/api/admin/projects/%d/backup.zip" % cls.pid)[2]

    def rebuilt(self, change):
        """The same backup with another data.json or manifest.json, with a right checksum."""
        with zipfile.ZipFile(io.BytesIO(self.zip)) as z:
            files = {n: z.read(n) for n in z.namelist()}
        manifest, data = json.loads(files["manifest.json"]), json.loads(files["data.json"])
        change(manifest, data)
        raw = json.dumps(data, ensure_ascii=False).encode()
        manifest["sha256"] = hashlib.sha256(raw).hexdigest()
        files.update({"data.json": raw, "manifest.json": json.dumps(manifest).encode()})
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as z:
            for name, content in files.items():
                z.writestr(name, content)
        return out.getvalue()

    def restore(self, data, key):
        return self.raw.upload("/api/admin/restore?key=" + key, data, "application/zip", "s.zip")

    def refused(self, data, key):
        with self.assertRaises(ApiFailure) as ctx:
            self.restore(data, key)
        with db.connect() as conn:
            self.assertIsNone(conn.execute("SELECT 1 FROM projects WHERE key = ?", (key,)).fetchone())
        return str(ctx.exception)

    def test_people_are_found_by_name_on_another_site(self):
        def elsewhere(manifest, _data):  # there, number 1 to 99 are other people: Anne's number here belongs to Bob there
            names = {str(self.anne.uid): ["bob", "2001-01-01T00:00:00Z"], str(self.bob.uid): ["inconnue", "2001-01-01T00:00:00Z"]}
            manifest["users"] = {k: names.get(k, [v[0] + "x", "2001-01-01"]) for k, v in manifest["users"].items()}
        pid = self.restore(self.rebuilt(elsewhere), "AIL")["project"]["id"]
        with db.connect() as conn:
            row = conn.execute("SELECT assignee_id FROM agile_issues WHERE project_id = ?", (pid,)).fetchone()
        self.assertEqual(row[0], self.bob.uid)

        def unknown(manifest, _data):
            manifest["users"] = {k: ["personne-" + k, "2001-01-01"] for k in manifest["users"]}
        done = self.restore(self.rebuilt(unknown), "INC")
        with db.connect() as conn:
            self.assertIsNone(conn.execute("SELECT assignee_id FROM agile_issues WHERE project_id = ?", (done["project"]["id"],)).fetchone()[0])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM timesheet_entries WHERE project_id = ?", (done["project"]["id"],)).fetchone()[0], 0)

    def test_hours_follow_their_owner_who_never_opened_that_week(self):
        def elsewhere(manifest, data):  # Anne has an account there, under another number, and no week of May
            manifest["users"] = {"901": ["anne", "2001-01-01"]}
            manifest["weeks"] = {"902": [901, "2026-05-04"]}
            (data.get("tables") or data)["projects"][0]["created_at"] = "1999-01-01T00:00:00Z"
            for row in (data.get("tables") or data)["timesheet_entries"]:
                row.update(id=904, week_id=902, work_date="2026-05-04", created_at="2001-01-01T00:00:00Z")
        done = self.restore(self.rebuilt(elsewhere), "MAI")
        with db.connect() as conn:
            row = conn.execute("SELECT w.user_id, w.status, e.hours FROM timesheet_entries e JOIN timesheet_weeks w ON w.id = e.week_id WHERE e.project_id = ?",
                               (done["project"]["id"],)).fetchone()
        self.assertEqual(tuple(row), (self.anne.uid, "draft", 3))

    def test_an_old_backup_never_links_to_a_later_account(self):
        def old(manifest, _data):
            del manifest["users"], manifest["weeks"]
            manifest["created_at"] = "2020-01-01T00:00:00Z"
        done = self.restore(self.rebuilt(old), "VIE")
        with db.connect() as conn:
            self.assertIsNone(conn.execute("SELECT assignee_id FROM agile_issues WHERE project_id = ?", (done["project"]["id"],)).fetchone()[0])

    def test_a_newer_backup_is_refused_and_losses_are_counted(self):
        self.assertIn("migrations", self.refused(self.rebuilt(lambda m, d: m["migrations"].append(["agile", 9999])), "NEU"))

        def extra(_manifest, data):
            tables = data["tables"] if "tables" in data else data
            tables["agile_issues"][0]["futur"] = "valeur"
            tables["table_du_futur"] = [{"id": 1}]
        skipped = self.restore(self.rebuilt(extra), "PER")["skipped"]
        self.assertEqual((skipped["agile_issues.futur"], skipped["table_du_futur"]), (1, 1))

    def test_a_backup_writes_only_in_a_space(self):
        def evil(_manifest, data):
            tables = data["tables"] if "tables" in data else data
            tables["app_settings"] = [{"key": "pirate", "value": "1", "updated_at": "x"}]
        self.assertIn("app_settings", self.refused(self.rebuilt(evil), "PIR"))
        with db.connect() as conn:
            self.assertIsNone(conn.execute("SELECT 1 FROM app_settings WHERE key = 'pirate'").fetchone())
        for digest in ("../../../etc/x", "a" * 63, "A" * 64, "", None):
            with self.assertRaises(ApiError):
                uploads.file_path(self.data, 1, digest, "image/png")

    def test_a_large_space_can_be_sent(self):
        self.assertTrue(backup.api_restore_upload.transfer)

    def test_only_the_last_five_copies_before_an_import_are_kept(self):
        folder = self.data / "backups"
        for n in range(8):
            (folder / "SAU_2026010{}-000000_avant-import.zip".format(n + 1)).write_bytes(b"x")
            (folder / "SAU_2026010{}-000000_avant-suppression.zip".format(n + 1)).write_bytes(b"x")
        (folder / "SAUX_20260101-000000_avant-import.zip").write_bytes(b"x")
        with db.connect() as conn:
            user = conn.execute("SELECT * FROM users WHERE username = 'admin'").fetchone()
            name = backup.before_import(types.SimpleNamespace(conn=conn, data_dir=self.data, user=user), self.pid)
        kept = sorted(p.name for p in folder.glob("SAU_*_avant-import.zip"))
        self.assertEqual((len(kept), name in kept), (5, True))
        self.assertEqual(len(list(folder.glob("SAU_*_avant-suppression.zip"))), 8)
        self.assertTrue((folder / "SAUX_20260101-000000_avant-import.zip").exists())

    def test_the_reference_space_is_not_deleted_and_the_cost_is_told(self):
        with db.connect() as conn:
            conn.execute("UPDATE projects SET is_archived = 1 WHERE key = 'DEMO'")
        status, answer = self.admin("POST", "/api/admin/projects/1/delete", {"confirm_key": "DEMO"})
        self.assertEqual(status, 409)
        self.assertIn("Cacher pour tous", answer["error"])
        with db.connect() as conn:
            conn.execute("UPDATE projects SET is_archived = 0 WHERE key = 'DEMO'")
            conn.execute("UPDATE timesheet_entries SET task_key = 'INT-VAC' WHERE project_id = ?", (self.pid,))
            conn.execute("UPDATE timesheet_weeks SET status = 'approved'")
        try:
            self.assertEqual(self.admin("GET", "/api/admin/projects/%d/impact" % self.pid)[1]["leave"], {"hours": 3, "approved_weeks": 1})
        finally:
            with db.connect() as conn:
                conn.execute("UPDATE timesheet_weeks SET status = 'draft'")


if __name__ == "__main__":
    unittest.main()
