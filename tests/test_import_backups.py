"""Every import applied to a Space takes its backup first; the CSV of Goldmine obeys the checks of the ticket page (DAT-10, AGI-4)."""
import csv
import io
import unittest

from core import db
from tests.server import ServerCase
from tools.api_client import Client


class ImportBackupsCase(ServerCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pid = cls.space("IMP")
        cls.raw = Client("http://127.0.0.1:{}".format(cls.port))
        cls.raw.login("admin", "admin")

    def saved(self):
        return len(list((self.data / "backups").glob("IMP_*_avant-import.zip"))) if (self.data / "backups").exists() else 0

    def clear(self):
        for path in (self.data / "backups").glob("IMP_*") if (self.data / "backups").exists() else ():
            path.unlink()

    def test_a_backup_before_each_import(self):
        base = "/api/agile/p/%d" % self.pid
        self.admin("GET", "/api/testing/tests?space=IMP")
        self.clear()
        rows = "test_id,title\nTST-PRO-01,Nouveau titre\n"
        self.assertEqual(self.admin("POST", "/api/testing/import?space=IMP", {"csv": rows, "mode": "preview"})[0], 200)
        self.assertEqual(self.saved(), 0)
        status, answer = self.admin("POST", "/api/testing/import?space=IMP", {"csv": rows, "mode": "apply"})
        self.assertEqual((status, self.saved()), (200, 1), answer)
        self.clear()
        status, answer = self.admin("POST", base + "/import/tickets", {"csv": "key,title,type,parent_key,description,priority,status,assignee,labels,sprint,version,points,due_date,updated_at\n,Un ticket,Task,,,,,,,,,,,\n"})
        self.assertEqual((status, self.saved()), (200, 1), answer)
        self.clear()
        plan = "/api/exploration/p/%d" % self.pid
        status, _h, data = self.raw.raw_get(plan + "/export.csv")
        self.assertEqual(status, 200)
        self.raw.upload(plan + "/import?dry_run=1", data, "text/csv", "plan.csv")
        self.assertEqual(self.saved(), 0)
        done = self.raw.upload(plan + "/import?dry_run=0", data, "text/csv", "plan.csv")
        self.assertEqual((done["applied"], self.saved()), (True, 1), done)

    def test_the_csv_obeys_the_checks_of_the_ticket_page(self):
        base = "/api/agile/p/%d" % self.pid
        self.admin("POST", base + "/goldmine/setup", {})
        self.admin("GET", "/api/testing/tests?space=IMP")
        made = self.admin("POST", base + "/goldmine/requirements", {"statement": "Le boîtier doit tenir 2 bar.", "test_ref": "TST-PRO-01"})[1]
        issue = base + "/issues/%d" % made["number"]
        self.admin("POST", issue + "/qa", {"direction": "team", "question": "Quelle pression ?"})
        with db.connect() as conn:
            names = {r["name"]: r["id"] for r in conn.execute("SELECT s.id, s.name FROM agile_statuses s JOIN agile_issue_types t ON t.workflow_id = s.workflow_id "
                                                               "WHERE t.project_id = ? AND t.is_requirement = 1", (self.pid,))}
            conn.execute("UPDATE agile_issues SET status_id = ? WHERE project_id = ? AND number = ?", (names["Customer Clarification"], self.pid, made["number"]))
        out = io.StringIO()
        csv.writer(out).writerows([["key", "statement", "status"], ["IMP-%d" % made["number"], "Le boîtier doit tenir 2 bar.", "In Analysis"]])
        status, answer = self.admin("POST", base + "/import/requirements", {"csv": out.getvalue(), "mode": "apply"})
        self.assertEqual(status, 200, answer)
        self.assertIn("question(s) encore ouverte(s)", str(answer))
        with db.connect() as conn:
            self.assertEqual(conn.execute("SELECT status_id FROM agile_issues WHERE project_id = ? AND number = ?", (self.pid, made["number"])).fetchone()[0],
                             names["Customer Clarification"])


if __name__ == "__main__":
    unittest.main()
