"""Agile and its files: a slip in a CSV never breaks the numbering, an unreadable file is explained, answers come in once, the names an
administrator chose stay, a type shows in one tab, and a list that is cut says so."""
import datetime as dt
import os
import time
import unittest

from core import db, startup
from core.config import load_config
from modules.agile import csv_io, issues
from tests.server import ServerCase

HEAD = ",".join(csv_io.TICKET_FIELDS)
ASKED = ",".join(csv_io.QUESTION_FIELDS)


class AgileSmall(ServerCase):
    def setUp(self):
        AgileSmall.n = getattr(AgileSmall, "n", 0) + 1
        self.key = "AG" + chr(64 + self.n)
        self.pid = self.space(self.key)
        self.base = "/api/agile/p/{}".format(self.pid)
        self.types = {t["name"]: t for t in self.meta()["types"]}

    def meta(self):
        return self.admin("GET", self.base + "/meta")[1]

    def ok(self, method, path, body=None):
        status, answer = self.admin(method, self.base + path, body)
        self.assertEqual(status, 200, answer)
        return answer

    def ticket(self, title, kind="Task"):
        return self.ok("POST", "/issues", {"type_id": self.types[kind]["id"], "title": title})["number"]

    def tickets(self, *rows, end="\r\n"):
        """Import of tickets given as (key, title)."""
        lines = ["{},,Task,{}".format(key, title) + "," * (len(csv_io.TICKET_FIELDS) - 4) for key, title in rows]
        return self.admin("POST", self.base + "/import/tickets", {"csv": end.join([HEAD] + lines)})

    # ---------- the numbering ----------
    def test_key_far_above_the_numbering_is_refused(self):
        self.ticket("Un")
        for wrong in ("120000", str(2 ** 63 - 2), "9" * 5000):
            status, answer = self.tickets(("{}-{}".format(self.key, wrong), "Faux"), ("", "Suivant"))
            self.assertEqual([r["status"] for r in answer["report"]], ["refusée", "créée"], (status, answer))
            self.assertTrue(answer["report"][0]["fix"])
        self.assertEqual(self.ticket("Deux"), 5)
        status, answer = self.tickets(("{}-40".format(self.key), "Voulu"))
        self.assertEqual((answer["report"][0]["status"], self.ticket("Trois")), ("créée", 41))

    # ---------- the file itself ----------
    def test_unreadable_file_is_explained(self):
        status, answer = self.tickets(("", "Mac un"), ("", "Mac deux"), end="\r")
        self.assertEqual((status, [r["status"] for r in answer["report"]]), (200, ["créée", "créée"]))
        status, answer = self.admin("POST", self.base + "/import/tickets", {"csv": "{}\r\n,,Task,Bon{}\r\n,,Task,\"{}".format(
            HEAD, "," * (len(csv_io.TICKET_FIELDS) - 4), "x" * 140000)})
        self.assertEqual(status, 400, answer)
        self.assertIn("ligne 3", answer["error"])
        self.assertIn("Correctif", answer["error"])
        status, answer = self.admin("POST", self.base + "/import/tickets", {"csv": '"' + "x" * 140000})
        self.assertEqual(status, 400, answer)

    def test_answers_imported_twice_come_in_once(self):
        n = self.ticket("Capot")
        self.ok("POST", "/issues/{}/comments".format(n), {"body": "Quelle couleur ?", "is_question": True})
        asked = self.ok("GET", "/issues/{}".format(n))["issue"]["comments"][0]["id"]
        send = lambda who, text: self.ok("POST", "/import/questions", {"csv": "{}\r\n{}-{},,{},,{},non,{},".format(  # noqa: E731
            ASKED, self.key, n, asked, who, text)})["report"][0]["status"]
        self.assertEqual([send("Ana", "Bleu"), send("Ana", "Bleu"), send("Ana", "Gris"), send("Luc", "Bleu"), send("", "Bleu"), send("", "Bleu")],
                         ["ajoutée", "ignorée", "ajoutée", "ajoutée", "ajoutée", "ignorée"])
        self.assertEqual(len(self.ok("GET", "/issues/{}".format(n))["issue"]["comments"]), 5)

    # ---------- the settings ----------
    def restart(self):
        startup.run(self.data, load_config(self.data))

    def test_french_names_chosen_by_an_administrator_stay(self):
        wf = self.types["Task"]["workflow_id"]
        names = lambda w: [s["name"] for s in self.meta()["statuses"] if s["workflow_id"] == w]  # noqa: E731
        sid = lambda name, w: next(s["id"] for s in self.meta()["statuses"] if s["workflow_id"] == w and s["name"] == name)  # noqa: E731
        self.ok("PATCH", "/statuses/{}".format(sid("To Do", wf)), {"name": "À faire"})
        self.ok("PATCH", "/types/{}".format(self.types["Task"]["id"]), {"name": "Tâche"})
        with db.connect() as conn:  # an old database: never translated, one default still in French beside the chosen names
            conn.execute("DELETE FROM app_settings WHERE key = 'agile_english_names'")
            conn.execute("UPDATE agile_statuses SET name = 'Terminé' WHERE id = ?", (sid("Done", wf),))
        self.restart()
        self.assertEqual(names(wf), ["À faire", "In Progress", "In Review", "Done"])
        self.assertIn("Tâche", [t["name"] for t in self.meta()["types"]])
        self.ok("PATCH", "/statuses/{}".format(sid("Done", wf)), {"name": "Terminé"})
        rwf = self.types["Requirement"]["workflow_id"]
        with db.connect() as conn:  # a Space restored from an old backup: the status that carries a check gets its name back
            conn.execute("UPDATE agile_statuses SET name = 'Vérifiée' WHERE id = ?", (sid("Verified", rwf),))
        self.restart()
        self.assertEqual(names(wf), ["À faire", "In Progress", "In Review", "Terminé"])
        self.assertIn("Verified", names(rwf))

    def test_type_marked_requirement_shows_in_one_tab(self):
        def seen(n):
            agile = [i["number"] for i in self.ok("GET", "/issues?category=open")["issues"]]
            gold = [i["number"] for i in self.ok("GET", "/issues?bucket=goldmine")["issues"]]
            return n in agile, n in gold
        story = self.types["Story"]
        n = self.ticket("Un récit", "Story")
        self.assertEqual(seen(n), (True, False))
        for ticked, where in ((True, (False, True)), (False, (True, False))):
            self.ok("PATCH", "/types/{}".format(story["id"]), {"is_requirement": ticked})
            self.assertEqual(seen(n), where)
        with db.connect() as conn:  # a type left in neither tab is put back at the next start
            conn.execute("UPDATE agile_issue_types SET bucket = 'goldmine' WHERE id = ?", (story["id"],))
        self.restart()
        self.assertEqual(seen(n), (True, False))
        new = self.ok("POST", "/types", {"name": "Norme", "workflow_id": story["workflow_id"], "is_requirement": True})["id"]
        self.assertEqual(next(t["bucket"] for t in self.meta()["types"] if t["id"] == new), "goldmine")

    # ---------- the lists ----------
    def test_cut_list_keeps_the_top_of_the_backlog_and_says_so(self):
        first, _second, third = self.ticket("Un"), self.ticket("Deux"), self.ticket("Trois")
        self.ok("PATCH", "/backlog/rank", {"number": third, "after_number": first})
        kept, issues.MAX_LISTED = issues.MAX_LISTED, 2
        try:
            for path in ("/issues?category=open&sort=rank", "/board"):
                answer = self.ok("GET", path)
                self.assertEqual(([i["number"] for i in answer["issues"]], answer["cut_at"]), ([first, third], 2), path)
        finally:
            issues.MAX_LISTED = kept
        self.assertIsNone(self.ok("GET", "/board")["cut_at"])

    # ---------- the day ----------
    def test_sprint_starts_on_the_day_people_are_living(self):
        before = os.environ.get("TZ")
        os.environ["TZ"] = "Etc/GMT+12" if dt.datetime.now(dt.timezone.utc).hour < 12 else "Etc/GMT-14"  # where it is another day than in Greenwich
        time.tzset()
        try:
            sid = self.ok("POST", "/sprints", {})["id"]
            self.ok("POST", "/sprints/{}/start".format(sid))
            self.ok("POST", "/sprints/{}/close".format(sid))
            sprint = next(s for s in self.meta()["sprints"] if s["id"] == sid)
            self.assertEqual([sprint["start_date"], sprint["end_date"]], [dt.date.today().isoformat()] * 2)
            self.assertNotEqual(dt.date.today(), dt.datetime.now(dt.timezone.utc).date())
        finally:
            os.environ.pop("TZ") if before is None else os.environ.update(TZ=before)
            time.tzset()


if __name__ == "__main__":
    unittest.main()
