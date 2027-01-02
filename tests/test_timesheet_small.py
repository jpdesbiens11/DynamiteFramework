"""The hours: a deleted Budget Line stays deleted, a range on a closed Space can still be corrected, a copy never empties a week,
the decision of a week is the one of the version shown, and the export counts people and never its own cell."""
import datetime as dt
import io
import re
import unittest
import zipfile

from core import db, startup
from core.config import load_config
from tests.server import ServerCase

MONDAY = dt.date.today() - dt.timedelta(days=dt.date.today().weekday())
WEEK = lambda n: (MONDAY + dt.timedelta(days=7 * n)).isoformat()  # noqa: E731


def book(raw):
    """{sheet name: [(cell, formula or None, text)]}."""
    z = zipfile.ZipFile(io.BytesIO(raw))
    names = re.findall(r'<sheet name="([^"]+)"', z.read("xl/workbook.xml").decode())
    out = {}
    for i, name in enumerate(names[:-1], 1):  # the last one is the revision page every export carries
        xml = z.read("xl/worksheets/sheet{}.xml".format(i)).decode()
        out[name] = [(ref, (re.search(r"<f>(.*?)</f>", body) or [None, None])[1], re.sub(r"<f>.*?</f>|<[^>]+>", "", body))
                     for ref, body in re.findall(r'<c r="([A-Z]+\d+)"[^>]*?(?:/>|>(.*?)</c>)', xml, re.S)]
    return out


class TimesheetSmall(ServerCase):
    def entry(self, who, pid, day, hours=8, **more):
        status, answer = who("POST", "/api/timesheet/entries", dict({"project_id": pid, "work_date": day, "hours": hours, "description": "Travail fait"}, **more))
        self.assertEqual(status, 200, answer)
        return answer["entry"]

    def leave(self, who, pid):
        status, answer = self.admin("DELETE", "/api/admin/projects/{}/members/{}".format(pid, who.uid))
        self.assertEqual(status, 200, answer)

    def week(self, who, start):
        return who("GET", "/api/timesheet/week?start=" + start)[1]

    def export(self, query):
        with self.admin.opener.open(self.admin.base + "/api/timesheet/export.xlsx?" + query) as resp:
            return book(resp.read())

    def test_deleted_budget_line_stays_deleted_after_a_restart(self):
        with db.connect() as conn:
            line = conn.execute("SELECT id, code FROM timesheet_budget_lines WHERE code NOT IN (SELECT task_key FROM timesheet_entries) "
                                "ORDER BY id DESC LIMIT 1").fetchone()
        status, answer = self.admin("DELETE", "/api/timesheet/budget/lines/{}".format(line["id"]))
        self.assertEqual(status, 200, answer)
        startup.run(self.data, load_config(self.data))
        with db.connect() as conn:
            self.assertIsNone(conn.execute("SELECT id FROM timesheet_budget_lines WHERE code = ?", (line["code"],)).fetchone())

    def test_range_on_a_closed_space_keeps_its_place_and_is_corrected(self):
        gone, open_ = self.space("TSA"), self.space("TSB")
        who = self.person("tsa", {gone: "editor", open_: "editor"})
        e = self.entry(who, gone, WEEK(0))
        self.leave(who, gone)
        path = "/api/timesheet/entries/{}".format(e["id"])
        status, answer = who("PATCH", path, {"description": "Mieux dit", "hours": 7, "project_id": gone, "task_key": e["task_key"]})
        self.assertEqual(status, 200, answer)
        self.assertEqual([(x["description"], x["hours"]) for x in self.week(who, WEEK(0))["entries"]], [("Mieux dit", 7)])
        self.assertEqual(who("PATCH", path, {"task_key": "INVENTE"})[0], 400)
        self.assertEqual(who("POST", "/api/timesheet/entries", {"project_id": gone, "work_date": WEEK(0), "hours": 1, "description": "x"})[0], 400)
        self.assertEqual(who("PATCH", path, {"project_id": open_})[0], 200)

    def test_copy_replace_never_empties_the_week(self):
        gone, open_ = self.space("TSC"), self.space("TSD")
        who = self.person("tsc", {gone: "editor", open_: "editor"})
        self.entry(who, gone, WEEK(-1))
        self.entry(who, open_, WEEK(0), 5)
        self.leave(who, gone)
        for mode in ("replace", "add"):
            status, answer = who("POST", "/api/timesheet/copy/week", {"start": WEEK(0), "source": WEEK(-1), "mode": mode})
            self.assertEqual(status, 400, answer)
            self.assertIn("TSC", answer["error"])
        self.assertEqual([x["hours"] for x in self.week(who, WEEK(0))["entries"]], [5])

    def test_week_sent_again_has_no_decision_yet(self):
        pid = self.space("TSE")
        who = self.person("tse", {pid: "editor"})
        self.entry(who, pid, WEEK(-2))
        who("POST", "/api/timesheet/week/submit", {"start": WEEK(-2)})
        wid = self.week(who, WEEK(-2))["week"]["id"]
        status, answer = self.admin("POST", "/api/timesheet/weeks/{}/decision".format(wid), {"action": "return", "note": "Précisez."})
        self.assertEqual(status, 200, answer)
        with db.connect() as conn:
            self.assertIsNotNone(conn.execute("SELECT decided_by FROM timesheet_weeks WHERE id = ?", (wid,)).fetchone()[0])
        self.assertEqual(who("POST", "/api/timesheet/week/submit", {"start": WEEK(-2)})[0], 200)
        with db.connect() as conn:
            self.assertEqual(tuple(conn.execute("SELECT status, decided_by, decided_at FROM timesheet_weeks WHERE id = ?", (wid,)).fetchone()),
                             ("submitted", None, None))

    def test_a_year_typed_wrong_is_named(self):
        status, answer = self.admin("GET", "/api/timesheet/week?start=0202-01-11")
        self.assertEqual(status, 400)
        self.assertIn("1900", answer["error"])
        self.assertEqual(self.admin("GET", "/api/timesheet/week?start=9999-12-31")[0], 400)

    def test_empty_export_adds_up_no_cell_of_its_own(self):
        sheets = self.export("from=2001-01-01&to=2001-01-31&status=all")
        for name, cells in sheets.items():
            for ref, formula, _text in cells:
                for column, first, last in re.findall(r"([A-Z]+)(\d+):[A-Z]+(\d+)", formula or ""):
                    self.assertFalse(re.match(column + r"\d+$", ref) and int(first) <= int(ref[len(column):]) <= int(last), (name, ref, formula))

    def test_two_people_of_the_same_name_stay_two_people(self):
        pid = self.space("TSF")
        for name, hours in (("homonyme.a", 5), ("homonyme.b", 3)):
            who = self.person(name, {pid: "editor"})
            self.assertEqual(self.admin("PATCH", "/api/admin/users/{}".format(who.uid), {"display_name": "Meme Nom"})[0], 200)
            self.entry(who, pid, WEEK(-3), hours)
        sheets = self.export("from={}&to={}&status=all&projects=TSF".format(WEEK(-3), WEEK(-3)))
        people = [text for _ref, _f, text in sheets["Sommaire"] if text.startswith("Meme Nom")]
        self.assertEqual(people, ["Meme Nom (homonyme.a)", "Meme Nom (homonyme.b)"])
        rows = dict((ref, text) for ref, _f, text in sheets["Budget Lines"])
        self.assertEqual(rows["D3"], "2")  # the column « Employés »

    def test_approvals_say_when_the_list_is_cut(self):
        from modules.timesheet import manage
        pid = self.space("TSG")
        who = self.person("tsg", {pid: "editor"})
        for n in (-4, -5, -6):
            self.entry(who, pid, WEEK(n))
        kept, manage.MAX_WEEKS = manage.MAX_WEEKS, 2
        try:
            answer = self.admin("GET", "/api/timesheet/approvals?status=all")[1]
            self.assertEqual((len(answer["weeks"]), answer["cut_at"]), (2, 2))
        finally:
            manage.MAX_WEEKS = kept
        self.assertIsNone(self.admin("GET", "/api/timesheet/approvals?status=all")[1]["cut_at"])


if __name__ == "__main__":
    unittest.main()
