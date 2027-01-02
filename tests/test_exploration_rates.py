"""0.7.3 (D-F-054, HON-7): hours without an hourly rate have no cost. They are never worth 0 $, and the totals say how many they leave out."""
import csv
import datetime as dt
import io
import re
import unittest

from modules.exploration import critical, gantt_pdf, pdf_synthesis
from tests.server import BASE_DIR, ServerCase

START = dt.date(2027, 1, 4)


def task(code, hours, country="", costs=(), **more):
    lines = [dict({"category": "MAT", "label": "Banc", "country": ""}, amount=a) for a in costs]
    return dict({"code": code, "effort_hours": hours, "duration_weeks": 1, "country": country, "start": "2027-01-04", "end": "2027-01-08", "costs": lines, "non_hr": sum(costs)}, **more)


def settings(rate=0.0, **countries):
    return {"hourly_rate": rate, "hours_per_week": 40.0, "contingency_pct": 0.0, "cost_contingency_pct": 15.0, "currency": "CAD", "country_rates": countries}


class SummaryTest(unittest.TestCase):
    def figures(self, tasks, rates):
        sm = critical.summary(tasks, START, rates)
        return sm, [sm[k] for k in ("cost", "unrated", "program", "cost_total")], {g["code"]: (g["rate"], g["cost"], g["unrated"], g["total"]) for g in sm["by_country"]}

    def tiles(self, sm, rates, lang="fr"):
        return {t[0]: (t[1].replace("\u202f", " ").replace("\xa0", " "), t[2].replace("\u202f", " ").replace("\xa0", " ")) for g in pdf_synthesis.groups(sm, rates, lang) for t in g.get("tiles") or []}

    def test_material_alone_does_not_price_the_work(self):
        rates, tasks = settings(), [task("A", 200, costs=(5000,))]
        sm, totals, by = self.figures(tasks, rates)
        self.assertEqual((totals, by), ([None, 200, 5000, 5750], {"": (None, None, 200, 5000)}))
        self.assertEqual((tasks[0]["cost"], tasks[0]["rate"], tasks[0]["unrated"]), (None, None, 200))
        tiles = self.tiles(sm, rates)
        self.assertEqual(tiles["Coût RH"], ("—", "Saisissez les taux horaires (par pays)"))
        self.assertEqual(tiles["Sans pays"], ("—", "200 h sans taux horaire · 1 task(s)"))
        self.assertEqual(tiles["Coût du programme"], ("5 000 $", "RH — + non-RH 5 000 $ · 200 h sans taux horaire"))
        self.assertEqual(tiles["Coût total avec contingence"], ("5 750 $", "200 h sans taux horaire"))

    def test_a_country_without_a_rate(self):
        rates, tasks = settings(CA=110.0), [task("A", 100, "CA"), task("B", 200, "CH"), task("C", 80, "CA, CH")]
        sm, totals, by = self.figures(tasks, rates)
        self.assertEqual(totals, [140 * 110, 240, 140 * 110, round(140 * 110 * 1.15, 2)])
        self.assertEqual(by, {"CA": (110, 140 * 110, 0, 140 * 110), "CH": (None, None, 240, None)})
        self.assertEqual([(t["cost"], t["unrated"]) for t in tasks], [(11000, 0), (None, 200), (4400, 40)])
        tiles = self.tiles(sm, rates, "en")
        self.assertEqual(tiles["HR Cost"], ("$15,400", "CA 110 CAD/h · 240 h without an hourly rate"))
        self.assertEqual(tiles["Switzerland"][0], "—")
        card = pdf_synthesis._card_lines(next(g for g in sm["by_country"] if g["code"] == "CH"), sm, "CAD", "fr")
        self.assertEqual([x[:3] for x in card], [("hr", "Coût RH", "—"), ("hint", "240 h sans taux horaire", ""), ("nonhr", "Non-RH", "—")])
        self.assertIn("240 h sans taux horaire", gantt_pdf.totals(tasks, rates, "", "fr"))
        self.assertNotIn("sans taux", gantt_pdf.totals(tasks, rates, "CA", "fr"))
        self.assertTrue(gantt_pdf.values(dict(tasks[2], title="C", status="todo", owner_name="", skill=""), rates, "fr")["cost"][0].endswith("+ ?"))

    def test_nothing_is_known(self):
        rates = settings()
        sm, totals, _by = self.figures([task("A", 40)], rates)
        self.assertEqual((totals, sm["cost_contingency"], sm["priced"]), ([None, 40, None, None], None, False))
        self.assertTrue(self.tiles(sm, rates)["Coût du programme"][1].startswith("RH — + non-RH"))

    def test_a_rate_of_zero_written_for_a_country_is_a_rate(self):
        sm, totals, by = self.figures([task("A", 40, "CA"), task("FIN", 0, "CH")], settings(CA=0.0))
        self.assertEqual((totals, by["CA"], sm["priced"]), ([0, 0, 0, 0], (0, 0, 0, 0), True))

    def test_every_rate_given_changes_nothing(self):
        rates = settings(100.0, CH=160.0)
        sm, totals, by = self.figures([task("A", 10, "CA"), task("B", 20, "CH", costs=(50,))], rates)
        self.assertEqual((totals, by["CH"]), ([4200, 0, 4250, 4887.5], (160, 3200, 0, 3250)))
        self.assertNotIn("sans taux", str(pdf_synthesis.groups(sm, rates, "fr")))


class ExportTest(ServerCase):
    def test_an_unknown_cost_leaves_the_cell_empty(self):
        base = "/api/exploration/p/{}".format(self.space("RTE"))
        for body in ({"code": "A", "title": "Calcul", "duration_weeks": 1, "effort_hours": 10, "country": "CA"}, {"code": "B", "title": "Essai", "duration_weeks": 1, "effort_hours": 20, "country": "CH"}):
            status, answer = self.admin("POST", base + "/tasks", body)
            self.assertIn(status, (200, 201), answer)
        self.assertEqual(self.admin("PUT", base + "/plan/settings", {"country_rates": {"CA": 110}})[0], 200)
        plan = self.admin("GET", base + "/plan")[1]
        mine = {t["code"]: t["cost"] for t in plan["tasks"] if t["code"] in "AB"}
        self.assertEqual((mine, plan["summary"]["unrated"]), ({"A": 1100, "B": None}, 20))
        rows = {r["ID"]: r["HR Cost"] for r in csv.DictReader(io.StringIO(self.admin("GET", base + "/export.csv")[1].lstrip("\ufeff")))}
        self.assertEqual((float(rows["A"]), rows["B"]), (1100, ""))


class NumberFieldsTest(unittest.TestCase):
    def test_no_field_refuses_a_value_the_server_keeps(self):
        """The server keeps two decimals of a duration, an effort, an amount, a rate; a progress is a whole number. A wider step
        in the browser blocks the whole form."""
        steps = [(path.name, line.strip()[:60], step) for path in (BASE_DIR / "static" / "js" / "exploration").glob("*.js")
                 for line in path.read_text(encoding="utf-8").splitlines() for step in re.findall(r"\bstep: \"?([^,\" }]+)", line)]
        self.assertGreater(len(steps), 5)
        self.assertEqual([s for s in steps if s[2] != "any" and not (s[2] == "1" and "const progress" in s[1])], [])


if __name__ == "__main__":
    unittest.main()
