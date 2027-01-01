"""What a linked ticket and a guest may read, what a manager approves, what a report certifies (IDR-2, IDR-3, CON-4, CON-6, AGI-13)."""
import io
import json
import unittest
import zipfile
from concurrent.futures import ThreadPoolExecutor

from core import db
from modules.agile import qa_xlsx
from tests.server import Client, ServerCase

WEEK = "2026-12-07"


class SeesAndSignsCase(ServerCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.a, cls.b = cls.space("AAA"), cls.space("BBB")
        cls.both = cls.person("lesdeux", {cls.a: "editor", cls.b: "editor"})
        cls.only = cls.person("seul", {cls.a: "reader"})
        cls.emma = cls.person("emma", {cls.a: "editor"})

    def issue(self, pid, title):
        kinds = self.admin("GET", "/api/agile/p/%d/meta" % pid)[1]["types"]
        return self.both("POST", "/api/agile/p/%d/issues" % pid, {"type_id": kinds[0]["id"], "title": title})[1]["number"]

    def test_a_linked_ticket_of_a_closed_space_gives_its_key_only(self):
        here, there = self.issue(self.a, "Visible"), self.issue(self.b, "TITRE-SECRET")
        url = "/api/agile/p/%d/issues/%d" % (self.a, here)
        status, answer = self.both("POST", url + "/links", {"link_type": "relates", "target_key": "BBB-%d" % there})
        self.assertEqual(status, 200, answer)
        text = json.dumps(self.only("GET", url)[1])
        self.assertNotIn("TITRE-SECRET", text)
        link = self.only("GET", url)[1]["issue"]["links"][0]
        self.assertEqual((link["key"], link["status_name"]), ("BBB-%d" % there, ""))
        self.assertIn("TITRE-SECRET", json.dumps(self.both("GET", url)[1]))

    def submit(self, hours, text):
        with db.connect() as conn:
            conn.execute("DELETE FROM timesheet_entries WHERE week_id IN (SELECT id FROM timesheet_weeks WHERE user_id = ?)", (self.emma.uid,))
            conn.execute("UPDATE timesheet_weeks SET status = 'draft' WHERE user_id = ?", (self.emma.uid,))
        for body in ({"hours": hours, "description": text}, {"hours": 4, "description": "RENDEZ-VOUS MEDICAL", "task_key": "INT-SAN"}):
            status, answer = self.emma("POST", "/api/timesheet/entries", dict({"project_id": self.a, "work_date": WEEK}, **body))
            self.assertEqual(status, 200, answer)
        with db.connect() as conn:
            conn.execute("UPDATE timesheet_weeks SET status = 'submitted', submitted_at = ?, note = 'NOTE-PRIVEE' WHERE user_id = ?",
                         ("2026-12-12T10:00:0%d+00:00" % (hours % 10), self.emma.uid))

    def sheet(self, client):
        weeks = client("GET", "/api/timesheet/approvals?status=all")[1]["weeks"]
        return next(w for w in weeks if w["display_name"].lower() == "emma")

    def test_a_guest_reads_the_work_and_nothing_personal(self):
        self.submit(5, "Essais")
        self.assertEqual(self.admin("PUT", "/api/admin/guest", {"enabled": True, "projects": [self.a]})[0], 200)
        guest = Client(self.port)
        guest.csrf = guest("POST", "/api/login/guest")[1]["csrf"]
        sheet = self.sheet(guest)
        text = json.dumps(sheet)
        self.assertEqual([w for w in ("NOTE-PRIVEE", "MEDICAL", "leave", "INT-SAN") if w in text], [])
        self.assertEqual((sheet["total"], [e["description"] for e in sheet["entries"]]), (5, ["Essais"]))
        self.assertTrue({"leave"} <= set(self.sheet(self.admin)))

    def test_a_sheet_submitted_again_is_read_again(self):
        self.submit(5, "Essais")
        seen = self.sheet(self.admin)
        self.submit(7, "Divers")
        url = "/api/timesheet/weeks/%d/decision" % seen["id"]
        status, answer = self.admin("POST", url, {"action": "approve", "submitted_at": seen["submitted_at"]})
        self.assertEqual(status, 409, answer)
        self.assertEqual(self.sheet(self.admin)["status"], "submitted")
        status, answer = self.admin("POST", url, {"action": "approve", "submitted_at": self.sheet(self.admin)["submitted_at"]})
        self.assertNotIn("soumise de nouveau", json.dumps(answer, ensure_ascii=False))

    def report(self, status):
        url = self.admin.base + "/api/timesheet/report.docx?recipient=Fonds&from=2026-12-01&to=2026-12-31&status=" + status
        with self.admin.opener.open(url) as answer, zipfile.ZipFile(io.BytesIO(answer.read())) as z:
            return z.read("word/document.xml").decode()

    def test_only_approved_hours_are_certified(self):
        self.submit(5, "Essais")
        self.assertNotIn("Je certifie", self.report("all"))
        self.assertIn("ne vaut pas attestation", self.report("all"))
        with db.connect() as conn:
            conn.execute("UPDATE timesheet_weeks SET status = 'approved'")
        self.assertIn("Je certifie", self.report("approved"))

    def test_two_questions_asked_together_have_two_references(self):
        pid = self.space("QRS")
        base = "/api/agile/p/%d" % pid
        self.admin("POST", base + "/goldmine/setup", {})
        self.admin("GET", "/api/testing/tests?space=QRS")  # its Test Base
        status, made = self.admin("POST", base + "/goldmine/requirements", {"statement": "Le boîtier doit tenir 2 bar.", "test_ref": "TST-PRO-01"})
        self.assertEqual(status, 200, made)
        number = made["number"]
        clients = [Client(self.port) for _ in range(6)]
        for client in clients:
            client.login("admin", "admin")
        with ThreadPoolExecutor(6) as pool:
            done = list(pool.map(lambda n: clients[n % 6]("POST", base + "/issues/%d/qa" % number, {"direction": "team", "question": "Question %d ?" % n})[1]["ref"]
                                 if n < 6 else None, range(6)))
        self.assertEqual(len(set(done)), 6, done)
        with db.connect() as conn:  # a pair numbered by an older version: the client's answer goes to the right question, or nowhere
            conn.execute("UPDATE goldmine_qa SET seq = 1")
            texts = [r[0] for r in conn.execute("SELECT question FROM goldmine_qa ORDER BY id")]
            head = ["Réf.", "Requirement Key", "Question", "Réponse", "Commentaire / suivi", "Vos initiales"]
            plan = qa_xlsx.plan_import(conn, pid, {qa_xlsx.SHEET: [head, ["Qteam-001", "", texts[2], "6 bar", "", "MT"], ["Qteam-001", "", "", "-30", "", "MT"]]})
            want = conn.execute("SELECT id FROM goldmine_qa WHERE question = ?", (texts[2],)).fetchone()[0]
        self.assertEqual([(p["action"], p.get("qa_id")) for p in plan if p["action"] != "unchanged"], [("answer", want), ("refused", None)])


if __name__ == "__main__":
    unittest.main()
