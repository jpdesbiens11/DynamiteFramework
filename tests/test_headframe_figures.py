"""0.7.3 (D-F-054): figures that misled. What is estimated stays estimated, a cost is read where it stands, and a total says what it leaves out."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from modules.headframe import compute as C, options
from tests.test_headframe_compute import activity
from tests.test_headframe_ai_api import AiCase


class ArithmeticTest(unittest.TestCase):
    def test_the_two_sides_that_compare_hold_the_same_activities(self):
        h = C.step_hours([activity(h0=10, h1=9), activity(h0=40), activity(h0=20), activity(h1=5), activity(after="none", h0=3)])
        self.assertEqual((h["before"], h["target"]), (73, 14))  # all that was noted: « Où l'IA aide » reads the hours of today
        self.assertEqual((h["known_before"], h["known_target"], h["saved"], h["known"], h["total"]), (13, 9, 4, 2, 5))

    def test_a_concluded_measure_has_its_own_before(self):
        self.assertEqual([C.won(10, 5), C.won(10, 5, 1), C.won(None, 5), C.won(None, 5, 1), C.won(10, None), C.won(10, 5, 0)], [5, 1, None, 1, None, 0])
        h = C.step_hours([dict(activity(h0=10, h1=4, measured=5), change=1), activity(h0=8, h1=6, measured=6)])
        self.assertEqual((h["measured"], h["saved_measured"]), (2, 3))

    def test_an_estimate_does_not_look_at_what_was_measured(self):
        gain = lambda kind, amount, confidence, measured=None: {"kind": kind, "amount": amount, "confidence": confidence, "measured": measured}
        self.assertEqual(C.estimate([gain("client_revenue", 100000, 50, 20000), gain("recurring_cost", 1000, 100), gain("client_value", 9000, 100), gain("cost_avoided", None, 50, 700)]), 49000)
        self.assertIsNone(C.estimate([gain("client_revenue", None, 50, 20000)]))  # measured, and never estimated

    def test_the_cost_of_a_tool_is_that_of_the_option_kept(self):
        cost = lambda month, people=0: {"month": month, "people_month": people, "first": 200, "people_first": 50}
        data = {"options": [{"code": "M-1", "status": "chosen", "tool_id": 1, "cost": cost(100, 20)}, {"code": "M-2", "status": "idea", "tool_id": 2, "cost": cost(1)},
                            {"code": "M-3", "status": "chosen", "tool_id": 3, "cost": dict(cost(None))}, {"code": "M-4", "status": "chosen", "tool_id": None, "cost": cost(9)}],
                "tools": [{"id": n, "annual_cost": 700, "setup_cost": None} for n in (1, 2, 3)]}
        options.price(data)
        self.assertEqual([(t["cost_of"], t["annual"], t["setup"], t["annual_cost"]) for t in data["tools"]], [("M-1", 1440, 250, 700), ("", 700, None, 700), ("M-3", None, None, 700)])


class FiguresTest(AiCase):
    def slide(self, key):
        return next(s for s in self.call("GET", "/strategy")["slides"] if s["key"] == key)

    def bars(self):
        return {b["title"]: [i["text"].replace("\u202f", " ").replace("\xa0", " ") for i in b["items"]] for b in self.slide("gains")["blocks"] if b["type"] == "bars"}

    def tiles(self, key="essential"):
        return {i["label"]: i["sub"] for b in self.slide(key)["blocks"] if b["type"] == "tiles" for i in b["items"]}

    def work(self, *hours, runs=10):
        """One process, one step, its activities: [(today, in the target)]."""
        p = self.add("processes", name="Étude", runs_per_year=runs)
        s = self.add("steps", process_id=p, name="Calculer", effort=1)
        return p, s, [self.add("activities", step_id=s, name="Activité {}".format(n), actor_before="human", hours_before=b, actor_after="both", hours_after=t, checkpoint="Une personne relit.")
                      for n, (b, t) in enumerate(hours, 1)]

    def measured(self, target, before, after):
        key = self.key()
        ask = lambda path, body: self.assertEqual(self.admin("POST", "/api/testing/measures{}?space={}".format(path, key), body)[0], 200)
        code = self.admin("POST", "/api/testing/measures?space=" + key, {"kind": "activity", "target": target})[1]["code"]
        for side, value in [("before", before)] * 5 + [("after", after)] * 5:
            ask("/{}/samples".format(code), {"side": side, "value": value, "date": "2026-12-01"})
        ask("/{}/state".format(code), {"state": "closed", "conclusion": "Cinq études chronométrées de chaque côté."})
        return code

    def test_an_hour_nobody_gave_is_not_an_hour_won(self):
        """JSA-9: « 75 → 9 » in front of the management, for one hour won."""
        self.work((10, 9), (40, None), (20, None), (5, None))
        h = self.model()["processes"][0]["hours"]
        self.assertEqual((h["before"], h["known_before"], h["known_target"]), (75, 10, 9))
        table, who = self.slide("change")["blocks"][:2]
        self.assertEqual((table["rows"][0][2]["text"], table["rows"][0][2]["sub"]), ("10 → 9", "1 activité chiffrée sur 4"))
        self.assertIn("1 activité chiffrée sur 4", who["title"])
        self.assertEqual([r["total"].replace("\xa0", " ") for r in who["rows"]], ["100 h", "90 h"])  # ten times a year
        row = self.model()["branches"]["rows"][0]
        self.assertEqual((row["hours"]["before"], row["hours"]["target"], row["hours"]["today"], row["year"]["today"]), (10, 9, 75, 750))  # the panel of Diamond reads the first two

    def test_nothing_is_said_when_nothing_is_missing(self):
        self.call("PUT", "/settings", {"hourly_rate": 100})
        self.work((10, 9), (4, 2))
        said = json.dumps(self.call("GET", "/strategy"), ensure_ascii=False)
        self.assertNotIn("chiffrée", said)
        self.assertNotIn("sans le coût", said)

    def test_the_estimate_keeps_its_figure_once_the_gain_is_measured(self):
        """FGA-1, first case: 100 000 $ hoped for, 20 000 $ measured."""
        self.add("gains", title="Une étude de plus", kind="client_revenue", amount=100000, confidence=100, measured=20000)
        t = self.model()["totals"]
        self.assertEqual((t["estimated_money"], t["measured_money"], t["balance_year"]), (100000, 20000, 20000))
        self.assertEqual(self.bars(), {"Argent par an": ["100 000 $", "20 000 $", "—"]})
        self.assertEqual(self.tiles()["Solde par an, une fois déployé"], "le taux horaire reste à donner" if t["hours_year"] else "les heures restent à mesurer")

    def test_the_three_bars_leave_the_tools_out_together(self):
        """FGA-1, second case, and FGA-11: the hours promised are the hours proven, whatever « before » was typed."""
        self.call("PUT", "/settings", {"hourly_rate": 100})
        _p, _s, (a,) = self.work((10, 0))
        self.call("PATCH", "/activities/{}".format(a), {"tools_after": [self.add("tools", name="Agent", kind="agent", annual_cost=9000)]})
        self.measured(a, 12, 2)
        t = self.model()["totals"]
        self.assertEqual((t["estimated_money"], t["measured_money"], t["proven_money"], t["balance_year"]), (10000, 10000, 10000, 1000))
        self.assertEqual(self.bars(), {"Heures par an": ["100 h"] * 3, "Argent par an, avant le coût des outils": ["10 000 $"] * 3})

    def test_measured_and_proven_come_from_the_same_measure(self):
        """FGA-11: 10 h estimated, 6 h measured before, 5 h after: one hour won, not five."""
        self.call("PUT", "/settings", {"hourly_rate": 100})
        p, _s, (a,) = self.work((10, 4))
        self.call("PATCH", "/activities/{}".format(a), {"hours_measured": 3})
        self.assertEqual(self.model()["totals"]["measured_year"], 70)  # noted by hand: the only « before » is the one typed
        self.measured(a, 6, 5)
        m = self.model()
        self.assertEqual([m["totals"][k] for k in ("hours_year", "measured_year", "proven_year", "measured_money", "proven_money")], [60, 10, 10, 1000, 1000])
        self.assertEqual((m["steps"][0]["hours"]["saved_measured"], m["branches"]["rows"][0]["hours"]["saved_measured"]), (1, 1))

    def test_the_cost_follows_the_option_kept(self):
        """FGA-6: the cost was copied once; ten people became forty, and the balance went on with ten."""
        self.call("PUT", "/settings", {"hourly_rate": 100})
        _p, _s, (a,) = self.work((20, 10))
        tool = self.add("tools", name="Assistant", kind="assistant", annual_cost=500)
        self.call("PATCH", "/activities/{}".format(a), {"tools_after": [tool]})
        o = self.web(tool, seats=10, seat_month=50)
        now = lambda: tuple(self.one("tools", tool)[k] for k in ("annual_cost", "annual", "cost_of")) + (self.model()["totals"]["tool_cost_year"], self.model()["totals"]["balance_year"])
        self.assertEqual(now(), (500, 500, "", 500, 9500))
        self.assertTrue(self.call("POST", "/options/{}/choose".format(o))["cost_known"])
        self.assertEqual(now(), (500, 6000, "M-1", 6000, 4000))  # what was typed on the card is still there
        self.call("PATCH", "/options/{}".format(o), {"seats": 40})
        self.assertEqual(now(), (500, 24000, "M-1", 24000, -14000))
        self.call("PATCH", "/options/{}".format(o), {"seat_month": None})
        self.assertEqual(now(), (500, None, "M-1", None, 10000))
        self.assertEqual(self.model()["totals"]["tools_unpriced"], ["O-1"])
        self.call("POST", "/options/{}/status".format(o), {"status": "dropped"})
        self.assertEqual(now(), (500, 500, "", 500, 9500))

    def test_a_balance_names_the_tools_it_does_not_count(self):
        """FGA-9: « 10 000 $ par an, outils payés », and O-2 had no price."""
        self.call("PUT", "/settings", {"hourly_rate": 100})
        _p, s, (a,) = self.work((20, 10))
        free, dear = self.add("tools", name="Git", annual_cost=0), self.add("tools", name="Agent", kind="agent")
        self.call("PATCH", "/activities/{}".format(a), {"tools_after": [free, dear]})
        self.add("gains", title="Un contrat", kind="client_kept", amount=10000, confidence=100, step_id=s)
        self.assertEqual(self.one("steps", s)["tools_unpriced"], ["O-2"])
        self.assertEqual(self.tiles()["Solde par an, une fois déployé"], "estimé, temps libéré compris · sans le coût de O-2")
        self.assertIn("Argent par an, avant le coût des outils", self.bars())
        self.call("PATCH", "/gains/{}".format(self.model()["gains"][0]["id"]), {"measured": 8000})
        self.assertEqual(self.tiles()["Solde par an, une fois déployé"], "estimé, sauf ce qui est mesuré, temps libéré compris · sans le coût de O-2")
        self.call("PATCH", "/tools/{}".format(dear), {"annual_cost": 100})
        self.assertEqual((self.one("steps", s)["tools_unpriced"], "sans le coût" in json.dumps(self.call("GET", "/strategy"), ensure_ascii=False)), ([], False))

    def test_the_time_freed_says_how_much_of_the_work_it_counts(self):
        """FGA-9: one activity out of ten had its hours, and the year showed 60 h without a word. Neither does a process without « fois par an » count."""
        self.call("PUT", "/settings", {"hourly_rate": None})
        self.work((8, 2), *[(None, None)] * 9)
        self.work((5, 1), runs=None)
        t = self.model()["totals"]
        self.assertEqual((t["hours_year"], t["activities_counted"], t["activities_known"], t["activities"], t["hours_unrated"]), (60, 1, 2, 11, 60))
        self.assertEqual(self.tiles()["Temps libéré par an"], "estimé · 1 activité chiffrée sur 11")
        self.assertIn("Heures par an · 1 activité chiffrée sur 11", self.bars())


class ScreenTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_what_the_screens_say(self):
        out = subprocess.run(["node", str(Path(__file__).resolve().parent / "js" / "forge_figures.js")], capture_output=True, text=True, timeout=60)
        self.assertEqual((out.returncode, out.stdout.strip()), (0, "forge_figures OK"), out.stdout + out.stderr)


if __name__ == "__main__":
    unittest.main()
