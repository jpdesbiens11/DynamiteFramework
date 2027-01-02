"""Forge: the arithmetic (modules/headframe/compute.py, fmea_ap.py), without a database."""
import unittest

from modules.headframe import compute as C
from modules.headframe import fmea_ap


def activity(before="human", after="both", h0=None, h1=None, measured=None, aid=1, step=1):
    return {"id": aid, "step_id": step, "actor_before": before, "actor_after": after, "hours_before": h0, "hours_after": h1, "hours_measured": measured}


class HoursTest(unittest.TestCase):
    def test_only_known_pairs_count(self):
        h = C.step_hours([activity(h0=10, h1=4), activity(h0=5), activity(h1=3)])
        self.assertEqual((h["known"], h["total"], h["saved"]), (1, 3, 6))

    def test_an_activity_that_disappears_frees_all_its_hours(self):
        self.assertEqual(C.step_hours([activity(after="none", h0=8)])["saved"], 8)

    def test_a_new_activity_costs_its_hours(self):
        self.assertEqual(C.step_hours([activity(before="none", h1=2)])["saved"], -2)

    def test_measured_is_kept_apart_from_the_estimate(self):
        h = C.step_hours([activity(h0=10, h1=4, measured=7)])
        self.assertEqual((h["saved"], h["saved_measured"], h["measured"]), (6, 3, 1))

    def test_no_rate_no_money(self):
        self.assertEqual(C.yearly(6, 10, None), (60, None))
        self.assertEqual(C.yearly(6, 10, 90), (60, 5400))
        self.assertEqual(C.yearly(6, None, 90), (None, None))


class MoneyTest(unittest.TestCase):
    def test_confidence_then_measure(self):
        gain = {"kind": "client_revenue", "amount": 48000, "confidence": 50, "measured": None}
        self.assertEqual(C.gain_value(gain), (24000, False))
        self.assertEqual(C.gain_value(dict(gain, measured=30000)), (30000, True))
        self.assertEqual(C.gain_value({"kind": "recurring_cost", "amount": 100, "confidence": 100, "measured": None}), (-100, False))
        self.assertEqual(C.gain_value(dict(gain, amount=None)), (None, False))  # nobody wrote an amount: unknown, not 0
        self.assertEqual(C.gain_value(dict(gain, amount=0)), (0, False))

    def test_the_cost_of_a_tool_is_split_between_its_steps(self):
        tools = [{"id": 1, "annual": 900, "status": "adopted"}, {"id": 2, "annual": 500, "status": "dropped"},
                 {"id": 3, "annual": 700, "status": "adopted"}]
        acts = [activity(aid=1, step=1), activity(aid=2, step=2), activity(aid=3, step=2)]
        links = [{"state": "after", "activity_id": a, "tool_id": 1} for a in (1, 2, 3)]
        links += [{"state": "after", "activity_id": 1, "tool_id": 2}, {"state": "before", "activity_id": 1, "tool_id": 3},
                  {"state": "after", "activity_id": 1, "tool_id": 3}]
        self.assertEqual(C.tool_shares(tools, acts, links), {1: 450, 2: 450})  # the dropped tool and the one already paid cost nothing


class RankTest(unittest.TestCase):
    WEIGHTS = {"time": 30, "money": 40, "employees": 15, "customers": 15}

    def step(self, sid, hours, money, emp=0, cust=0, effort=1):
        return {"id": sid, "hours_year": hours, "money_year": money, "employee_effect": emp, "customer_effect": cust, "effort": effort}

    def ranked(self, sid, area, value, effort):
        return {"id": sid, "number": sid, "area": area, "open": True, "value": value, "effort": effort, "priority": value / effort, "hours_year": 1, "money_year": 10}

    def test_value_over_effort(self):
        r = C.rank([self.step(1, 100, 1000, 2, 2, 4), self.step(2, 50, 500, 0, 0, 1)], self.WEIGHTS)
        self.assertEqual((r[1]["value"], r[1]["priority"]), (100, 25))
        self.assertEqual((r[2]["value"], r[2]["priority"]), (35, 35))  # half the value, a quarter of the effort: first

    def test_no_effort_is_not_ranked(self):
        self.assertIsNone(C.rank([self.step(1, 100, 1000, effort=None)], self.WEIGHTS)[1]["priority"])

    def test_a_step_nothing_is_known_of_has_no_value_and_no_rank(self):
        r = C.rank([self.step(1, None, None, None, None), self.step(2, 50, None, None, None), self.step(3, None, None, 0, None), self.step(4, 0, None, None, None)], self.WEIGHTS)
        self.assertEqual([(r[n]["value"], r[n]["priority"]) for n in (1, 2, 3, 4)], [(None, None), (30, 30), (0, 0), (0, 0)])  # a zero that somebody gave is known
        known, unknown = self.ranked(1, "A", 40, 2), dict(self.ranked(2, "B", 0, 1), value=None, priority=None)
        self.assertEqual([g["area"] for g in C.rank_areas([known, unknown], 3)], ["A"])

    def test_people_who_lose_pull_a_step_down(self):
        good, bad = self.step(1, 100, 1000), self.step(2, 100, 1000, emp=-2, cust=-1)
        r = C.rank([good, bad], self.WEIGHTS)
        self.assertGreater(r[1]["priority"], r[2]["priority"])

    def test_weights_are_relative(self):
        steps = [self.step(1, 100, 1000), self.step(2, 50, 100)]
        double = {k: v * 2 for k, v in self.WEIGHTS.items()}
        self.assertEqual(C.rank(steps, self.WEIGHTS), C.rank(steps, double))

    def test_functions_are_ranked_on_their_open_steps(self):
        steps = [self.ranked(1, "A", 40, 2), self.ranked(2, "B", 30, 1), dict(self.ranked(3, "A", 99, 1), open=False)]
        self.assertEqual([g["area"] for g in C.rank_areas(steps, 3)], ["B", "A"])

    def test_a_function_is_ranked_on_the_wave_it_would_start_with(self):
        """0.2.1 (D-F-024): the value and the effort are those of its best steps, the hours and the money those of the whole function."""
        steps = [self.ranked(1, "A", 60, 2), self.ranked(2, "A", 40, 2), self.ranked(3, "A", 10, 5)]
        self.assertEqual([(g["steps"], g["value"], g["effort"], g["priority"], g["hours_year"], g["money_year"]) for g in C.rank_areas(steps, 2)], [([1, 2, 3], 100, 4, 25, 3, 30)])

    def test_one_more_small_step_never_changes_the_rank_of_a_function(self):
        steps = [self.ranked(1, "A", 60, 2), self.ranked(2, "B", 50, 2)]
        before = [(g["area"], g["priority"]) for g in C.rank_areas(steps, 1)]
        for n in range(3, 9):
            steps.append(self.ranked(n, "B", 5, 1))
        self.assertEqual([(g["area"], g["priority"]) for g in C.rank_areas(steps, 1)], before)

    def test_a_wave_takes_the_best_priorities_then_the_order_of_the_steps(self):
        steps = [self.ranked(3, "A", 20, 1), self.ranked(1, "A", 20, 1), self.ranked(2, "A", 30, 1)]
        self.assertEqual([s["id"] for s in C.next_wave(steps, 2)], [2, 1])


class ProofTest(unittest.TestCase):
    def test_a_risk_is_controlled_by_its_tests_only(self):
        self.assertEqual(C.control([]), "none")
        self.assertEqual(C.control(["passed", "not_run"]), "todo")
        self.assertEqual(C.control(["passed", "failed"]), "failed")
        self.assertEqual(C.control(["passed", "derogation"]), "passed")

    def test_action_priority(self):
        self.assertEqual(fmea_ap.action_priority(9, 5, 6), "H")
        self.assertEqual(fmea_ap.action_priority(9, 1, 1), "L")
        self.assertEqual(fmea_ap.action_priority(1, 10, 10), "L")
        self.assertEqual(fmea_ap.rpn(9, 5, 6), 270)

    def test_action_priority_never_falls_when_a_rating_rises(self):
        order = {"L": 0, "M": 1, "H": 2}
        for s in range(1, 11):
            for o in range(1, 11):
                for d in range(1, 11):
                    here = order[fmea_ap.action_priority(s, o, d)]
                    for worse in ((s + 1, o, d), (s, o + 1, d), (s, o, d + 1)):
                        if max(worse) <= 10:
                            self.assertGreaterEqual(order[fmea_ap.action_priority(*worse)], here, (s, o, d, worse))


class PeopleTest(unittest.TestCase):
    def test_three_yes_propose_disruptive_and_the_person_decides(self):
        p = {"q1": 1, "q2": 1, "q3": 1, "q4": None, "q5": 0, "mode": ""}
        self.assertEqual((C.pilot_mode(p)["proposed"], C.pilot_mode(p)["mode_now"]), ("disruptive", "disruptive"))
        self.assertEqual(C.pilot_mode(dict(p, mode="sustaining"))["mode_now"], "sustaining")
        self.assertEqual(C.pilot_mode(dict(p, q2=None, q3=None))["proposed"], "")

    def test_a_disruptive_pilot_says_which_rules_of_the_book_it_keeps(self):
        """0.3.0 (D-F-027): a rule is kept once its fields are filled; the resources AND the habits left behind make one rule; 0 $ is a limit too."""
        p = {"separate_team": 1, "partner": "Une petite écurie", "criteria": [], "budget": 0, "sponsor": "", "borrows": "Un expert", "skips": "", "fences": ""}
        kept = lambda p: [r["kept"] for r in C.dilemma(p)]
        self.assertEqual(kept(p), [True, True, False, True, False, False, False])
        self.assertEqual(kept(dict(p, criteria=[1], sponsor="Direction", skips="Les vagues", fences="Aucune donnée d'un client")), [True] * 7)
        self.assertEqual(kept(dict(p, budget=None))[3], False)

    def test_criterion(self):
        self.assertIsNone(C.criterion_met({"measured": None, "target": 2, "direction": "down"}))
        self.assertTrue(C.criterion_met({"measured": 2, "target": 2, "direction": "down"}))
        self.assertFalse(C.criterion_met({"measured": 1, "target": 2, "direction": "up"}))

    def test_satisfaction_is_weighted_by_the_answers(self):
        def pulse(n, phase, score, answers, date):
            return {"number": n, "audience": "employees", "phase": phase, "score": score, "responses": answers, "date": date}
        s = C.satisfaction([pulse(1, "before", 6, 1, "2026-01-01"), pulse(2, "before", 8, 3, "2026-01-02"), pulse(3, "during", 6.5, 5, "2026-02-01")])
        self.assertEqual(s["employees"]["phases"]["before"]["score"], 7.5)
        self.assertEqual(s["employees"]["change"], -1.0)
        self.assertIsNone(s["customers"]["change"])

    def test_satisfaction_shows_the_mark_that_its_change_compares(self):
        def sat(*rows):
            s = C.satisfaction([{"number": n, "audience": "employees", "phase": phase, "score": score, "responses": 10, "date": "2026-01-0{}".format(n), "process_id": place} for n, (phase, score, place) in enumerate(rows, 1)])["employees"]
            return s["now"], s["change"]
        self.assertEqual(sat(("before", 7, None), ("during", 4, None), ("during", 8, None)), (6, -1))  # « 8 / 10, −1 »: two different things
        self.assertEqual(sat(("before", 9, 1), ("before", 4, 2), ("during", 5, 2)), (5, 1))  # the only one asked again is happier
        self.assertEqual(sat(("before", 4, 1), ("during", 9, 2)), (9, None))  # two different processes say nothing of each other
        self.assertEqual(sat(("before", 6, 1), ("during", 5, 1), ("after", 8, 1)), (8, 2))
        self.assertEqual((sat(("before", 6, 1)), sat()), ((6, None), (None, None)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
