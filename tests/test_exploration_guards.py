"""What the plan of exploration refuses or reads right: a date that cannot be one, a percentage of a spreadsheet, a cost that names its
country, and a person of the plan, whose number is not the number of a Space."""
import unittest

from core import db
from modules.exploration import gantt_pdf, transfer, xlsx
from tests.server import ServerCase

PERCENT = 5  # the style « 0 % » of xlsx.write


class PlanGuardsTest(ServerCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pid = cls.space("GAR")
        cls.base = "/api/exploration/p/%d" % cls.pid

    def start(self):
        return self.admin("GET", self.base + "/plan")[1]["start_date"]

    def test_a_date_that_cannot_be_one_is_refused(self):
        self.assertEqual(self.admin("PUT", self.base + "/plan", {"start_date": "2027-01-04"})[0], 200)
        for day in ("9999-12-31", "1026-10-05"):
            status, answer = self.admin("PUT", self.base + "/plan", {"start_date": day})
            self.assertEqual(status, 400, day)
            self.assertIn(day, answer["error"])
            self.assertEqual(self.admin("POST", self.base + "/tasks", {"title": "T", "start_date": day})[0], 400, day)
            self.assertEqual(self.admin("GET", "/api/timesheet/week?start=" + day)[0], 400, day)
        self.assertEqual(self.start(), "2027-01-04")

    def test_a_date_kept_from_before_no_longer_closes_the_plan(self):
        with db.connect() as conn:
            conn.execute("UPDATE exploration_plans SET start_date = '9999-12-31' WHERE project_id = ?", (self.pid,))
        status, plan = self.admin("GET", self.base + "/plan")
        self.assertEqual(status, 200)
        self.assertLess(plan["start_date"], "2200")

    def test_a_person_of_the_plan_shows_in_their_own_space(self):
        other = self.space("VOI")
        for i in range(other + 1):  # the numbers of these people go past the numbers of both Spaces
            self.assertEqual(self.admin("POST", "/api/exploration/p/%d/people" % other, {"name": "Personne %d" % i, "email": "p%d@exemple.test" % i})[0], 200)

        def lines(key):
            return [x for x in self.admin("GET", "/api/changes?space=%s&since=all" % key)[1]["lines"] if "_person_" in x["action"]]
        self.assertEqual(lines("GAR"), [])
        self.assertTrue(lines("VOI"))


class ReadRightTest(unittest.TestCase):
    def progress(self, *cells):
        sheet = xlsx.Sheet("Plan")
        sheet.add("Code", "Task", "Avancement (%)")
        for i, cell in enumerate(cells):
            sheet.add("T%d" % i, "Essai", cell)
        rows = transfer.read_file(xlsx.write([sheet]), "plan.xlsx")[0]
        return [transfer._progress(values["progress"]) for _line, values in rows]

    def test_a_percentage_of_a_spreadsheet(self):
        self.assertEqual(self.progress((1, PERCENT), (0.25, PERCENT), (0.005, PERCENT), 1, 25, "0.5 %", "75%"), [100, 25, 0.5, 1, 25, 0.5, 75])

    def test_a_cost_is_paid_by_the_country_it_names(self):
        task = {"code": "A", "country": "CA, FR", "effort": 0, "effort_hours": 0, "duration_weeks": 1, "non_hr": 1300,
                "costs": [{"category": "MAT", "label": "Banc", "country": "FR", "amount": 1000}, {"category": "MAT", "label": "Vis", "country": "", "amount": 300}]}
        rates = {"hourly_rate": 0, "hours_per_week": 40.0, "contingency_pct": 0, "cost_contingency_pct": 0, "currency": "CAD", "country_rates": {}}
        said = {c: gantt_pdf.totals([task], rates, c, "fr").replace("\u202f", " ").replace("\xa0", " ") for c in ("CA", "FR")}
        self.assertIn("1 150 $", said["FR"])
        self.assertIn("150 $", said["CA"])
        self.assertNotIn("650 $", said["CA"] + said["FR"])


if __name__ == "__main__":
    unittest.main()
