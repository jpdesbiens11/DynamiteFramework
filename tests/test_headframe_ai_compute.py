"""0.2.0, the arithmetic without a server: where an AI helps (fit), what an option costs (costs), what is proven (reality), the slides' numbers;
0.2.1: a slide holds on its page (scaffold.for_slide, pptx)."""
import io
import re
import unittest
import zipfile

from modules.headframe import costs, deck, fit, keeps, pptx, reality, scaffold


def answers(repeat, digital, data, check, error):
    return {"fit_repeat": repeat, "fit_digital": digital, "fit_data": data, "fit_check": check, "fit_error": error}


class GroundTest(unittest.TestCase):
    def test_nothing_is_said_before_the_five_answers(self):
        g = fit.ground(answers(2, 2, 2, 2, None))
        self.assertEqual((g["score"], g["answered"], g["verdict"]), (None, 4, ""))

    def test_a_no_to_data_check_or_error_stops_whatever_the_total(self):
        for values, first in (((2, 2, 0, 2, 2), "fit_data"), ((2, 2, 2, 0, 2), "fit_check"), ((2, 2, 2, 2, 0), "fit_error")):
            g = fit.ground(answers(*values))
            self.assertEqual((g["score"], g["verdict"], g["blocked"], g["help"]), (80, "blocked", [first], "human"))

    def test_the_verdict_and_the_form_of_the_help(self):
        for values, score, verdict, form in (((2, 2, 2, 2, 1), 90, "good", "agent"), ((1, 2, 2, 2, 2), 90, "good", "assistant"), ((2, 2, 1, 1, 1), 70, "good", "assistant"),
                                             ((1, 1, 1, 1, 1), 50, "careful", "assistant"), ((0, 0, 1, 1, 1), 30, "low", "human")):
            g = fit.ground(answers(*values))
            self.assertEqual((g["score"], g["verdict"], g["help"]), (score, verdict, form), values)

    def test_what_the_experts_keep_is_never_done_alone(self):
        """0.3.0 (D-F-028): the ground may be ready for an agent; the expertise stays with the people."""
        ready = answers(2, 2, 2, 2, 1)
        self.assertEqual([fit.ground(dict(ready, leaves=k))["help"] for k in ("", "pieces", "rule", "client", "nothing")], ["agent"] * 4 + ["assistant"])

    def test_the_advantage_is_value_times_ground(self):
        steps = [dict(answers(2, 2, 2, 2, 0), id=1, value=40), dict(answers(1, 2, 2, 2, 1), id=2, value=20), dict(answers(None, 2, 2, 2, 2), id=3, value=30)]
        fit.advantages(steps)
        self.assertEqual([(s["relative"], s["advantage"]) for s in steps], [(100, None), (50, 40), (75, None)])

    def test_an_unknown_value_is_not_the_smallest_one(self):
        step = lambda sid, area, value: dict(answers(2, 2, 2, 2, 2), id=sid, value=value, area=area, hours={"before": None})
        steps = [step(1, "Essais", 20), step(2, "Achats", None), step(3, "Support", 0)]
        fit.advantages(steps)
        self.assertEqual([(s["relative"], s["advantage"]) for s in steps], [(100, 100), (None, None), (0, 0)])
        self.assertEqual([(f["area"], f["advantage"]) for f in fit.functions(steps, {}, 1)], [("Essais", 100), ("Support", 0), ("Achats", None)])

    def test_functions_the_most_advantageous_first(self):
        steps = [dict(answers(2, 2, 2, 2, 2), id=1, value=10, area="Support", effort=1, hours={"before": 2}),
                 dict(answers(2, 2, 2, 2, 2), id=2, value=20, area="Essais", effort=2, hours={"before": 5}),
                 dict(answers(2, 2, 0, 2, 2), id=3, value=20, area="Essais", effort=2, hours={"before": None}),
                 dict(answers(None, None, None, None, None), id=4, value=20, area="Ventes", effort=2, hours={"before": 9})]
        fit.advantages(steps)
        out = fit.functions(steps, {1: 10, 2: 10, 4: None}, 3)  # three steps a wave: the two that a function does not have count for nothing
        self.assertEqual([(f["area"], f["advantage"], f["rated"], f["blocked"], f["hours"]) for f in out],
                         [("Essais", 33, 2, 1, 50), ("Support", 17, 1, 0, 20), ("Ventes", 0, 0, 0, None)])

    def test_a_function_described_more_finely_stays_where_it_was(self):
        """0.2.1 (D-F-024): eight small steps never beat three good ones."""
        step = lambda sid, area, value: dict(answers(2, 2, 2, 2, 2), id=sid, value=value, area=area, effort=1, hours={"before": None})
        steps = [step(n, "Essais", 40) for n in (1, 2, 3)] + [step(n, "Support", 30) for n in (4, 5, 6)]
        marks = lambda: [(f["area"], f["advantage"]) for f in fit.functions(steps, {}, 3)]
        fit.advantages(steps)
        before = marks()
        self.assertEqual(before, [("Essais", 100), ("Support", 75)])
        steps += [step(n, "Support", 25) for n in range(7, 15)]
        fit.advantages(steps)
        self.assertEqual(marks(), before)


class KeepsTest(unittest.TestCase):
    """0.3.0 (D-F-028): what leaves the company, and what contradicts the choice."""

    def data(self, leaves, places, actor="both", kind="assistant"):
        return {"steps": [{"id": 1, "leaves": leaves}], "tools": [{"id": 7, "code": "O-1", "kind": kind, "status": "idea"}], "activities": [{"step_id": 1, "actor_after": actor, "tools_after": [7]}],
                "options": [{"tool_id": 7, "status": status, "data_place": place if place in ("vendor", "rented", "inside") else "", "place": place} for status, place in places]}

    def leak(self, *args, **more):
        d = self.data(*args, **more)
        keeps.attach(d)
        return d["steps"][0]["outside"], d["steps"][0]["leak"]

    def test_the_option_kept_decides_then_all_those_compared(self):
        out, inside, rented = ("idea", "vendor"), ("idea", "inside"), ("chosen", "rented")
        self.assertEqual(self.leak("", [out]), (["O-1"], "undecided"))
        self.assertEqual(self.leak("", [out, inside]), ([], ""))  # one option keeps the data here: nothing is decided against it
        self.assertEqual(self.leak("", [out, inside, rented]), (["O-1"], "undecided"))
        self.assertEqual(self.leak("", [out, ("chosen", "inside")]), ([], ""))
        self.assertEqual(self.leak("", [("dropped", "vendor")]), ([], ""))
        self.assertEqual(self.leak("", []), ([], ""))  # no option: nothing is known, nothing is said
        self.assertEqual([self.leak("", [("idea", place)])[1] for place in ("web", "api", "vps", "gpu_rent", "gpu_local", "pc")], ["undecided"] * 4 + ["", ""])  # not typed: the place says it
        self.assertEqual(self.leak("", [out], kind="script"), ([], ""))  # an ordinary tool follows its own rule

    def test_what_contradicts_the_choice(self):
        out = [("idea", "vendor")]
        self.assertEqual([self.leak(k, out)[1] for k in ("nothing", "client", "pieces", "rule")], ["outside", "outside", "", ""])
        self.assertEqual(self.leak("nothing", [("idea", "inside")]), ([], ""))
        self.assertEqual(self.leak("nothing", [("idea", "inside")], actor="ai"), ([], "alone"))
        self.assertEqual(self.leak("client", [("idea", "inside")], actor="ai"), ([], ""))  # inside, with what belongs to the client: the experts keep nothing there
        self.assertEqual(self.leak("pieces", out, actor="ai"), (["O-1"], ""))

    def test_an_ai_that_runs_by_itself_is_an_ai(self):
        """« Automatisé » with an agent as its tool: the same checks as « IA ». With a script, none."""
        inside = [("idea", "inside")]
        self.assertEqual([self.leak("nothing", inside, actor="auto", kind=kind)[1] for kind in ("agent", "assistant", "automation", "software")], ["alone", "alone", "", ""])


FIELDS = ("seats seat_month requests_month tokens_in tokens_out price_in price_out fixed_month hour_price hours_month purchase life_years power_w power_price "
          "setup_hours admin_hours fx memory_gb memory_need price_date").split()


def option(place, number=1, **values):
    o = dict({f: None for f in FIELDS}, place=place, number=number, code="M-{}".format(number), status="idea", data_ok="yes", source="")
    o.update(values)
    return o


def priced(place, number=1, rate=None, **values):
    o = option(place, number, **values)
    o["cost"] = costs.cost(o, rate, "2026-12-30")
    return o


class CostTest(unittest.TestCase):
    def test_a_seat_in_another_currency(self):
        c = costs.cost(option("web", seats=5, seat_month=20, fx=1.4), None)
        self.assertEqual((c["month"], c["first"], c["year1"], c["year3"], c["per_request"]), (140, 0, 1680, 5040, None))

    def test_a_graphics_card_by_the_hour(self):
        c = costs.cost(option("gpu_rent", hour_price=2, hours_month=100), None)
        self.assertEqual((c["month"], c["first"], c["year1"], c["year3"], c["curves"]["1"]), (200, 0, 2400, 7200, [[0, 0], [36, 7200]]))

    def test_a_machine_in_another_currency_its_electricity_bought_here(self):
        c = costs.cost(option("gpu_local", purchase=3000, life_years=3, fx=1.4, power_w=1000, hours_month=100, power_price=0.1), None)
        self.assertEqual((c["first"], c["month"], c["year1"], c["year3"]), (4200, 10, 4320, 4560))

    def test_the_work_of_people_over_three_years(self):
        c = costs.cost(option("vps", fixed_month=10, setup_hours=10, admin_hours=2), 100)
        self.assertEqual((c["year1"], c["year3"], c["curves"]["1"]), (1000 + 12 * 210, 1000 + 36 * 210, [[0, 1000], [36, 8560]]))

    def test_tokens(self):
        c = costs.cost(option("api", requests_month=1000, tokens_in=10000, tokens_out=1000, price_in=2, price_out=10), None)
        self.assertEqual((c["fixed"], c["usage"], c["per_request"], c["year3"]), (0, 30, 0.03, 1080))

    def test_a_machine_is_bought_again_at_the_end_of_its_life(self):
        c = costs.cost(option("gpu_local", purchase=3000, life_years=1.5, power_w=500, hours_month=100, power_price=0.1), None)
        self.assertEqual((c["month"], c["first"], c["renewals"], c["year1"], c["year3"]), (5, 3000, 2, 3060, 6180))
        self.assertEqual(c["curves"]["1"], [[0, 3000], [18, 3090], [18, 6090], [36, 6180]])

    def test_a_missing_field_is_named_and_never_read_as_free(self):
        for place, values, lacks in (("api", {"requests_month": 10, "tokens_in": 1, "tokens_out": 1, "price_in": 1}, ["price_out"]), ("web", {}, ["seats", "seat_month"]),
                                     ("gpu_rent", {}, ["fixed_month"]), ("gpu_rent", {"hour_price": 1}, ["hours_month"]), ("vps", {}, ["fixed_month"]),
                                     ("gpu_local", {"purchase": 10, "life_years": 3, "power_w": 300}, ["hours_month", "power_price"])):
            c = costs.cost(option(place, **values), None)
            self.assertEqual((c["missing"], c["month"], c["year3"], c["curves"]), (lacks, None, None, None), (place, values))
        self.assertEqual(costs.cost(option("pc"), None)["year3"], 0)  # the machine is there already: nothing is missing

    def test_the_work_of_people_becomes_money_only_with_a_rate(self):
        o = option("pc", setup_hours=10, admin_hours=2)
        with_rate, without = costs.cost(o, 100), costs.cost(o, None)
        self.assertEqual((with_rate["people_first"], with_rate["people_month"], with_rate["year1"], with_rate["people_counted"]), (1000, 200, 3400, True))
        self.assertEqual((without["year1"], without["people_counted"], without["hours"]), (0, False, {"admin": 2, "setup": 10}))

    def test_an_old_price_asks_to_be_checked(self):
        old = costs.cost(option("vps", fixed_month=20, price_date="2026-09-01", source="x"), None, "2026-12-30")
        new = costs.cost(option("vps", fixed_month=20, price_date="2026-12-01", source="x"), None, "2026-12-30")
        self.assertEqual(((old["stale"], old["sourced"]), (new["stale"], new["sourced"])), ((True, True), (False, True)))
        self.assertFalse(costs.cost(option("vps", fixed_month=20, source="x"), None)["sourced"])  # a price without its date has no source
        self.assertFalse(costs.cost(option("web", seats=2, seat_month=0), None)["sourced"])  # « free » is a price: it is read somewhere too
        self.assertTrue(costs.cost(option("pc"), None)["sourced"])  # no price was typed: there is nothing to source

    def test_the_cheapest_changes_with_the_months_and_with_the_use(self):
        api = priced("api", 1, requests_month=1000, tokens_in=0, tokens_out=10000, price_in=0, price_out=10)  # 100 a month
        gpu = priced("gpu_local", 2, purchase=1000, life_years=4, power_w=1000, hours_month=200, power_price=0.1)  # 1000, then 20 a month
        self.assertEqual(costs.leaders([api, gpu]), [{"code": "M-1", "start": 0, "ties": []}, {"code": "M-2", "start": 13, "ties": []}])
        self.assertEqual([(x["code"], x["start"]) for x in costs.leaders([api, gpu], 5)], [("M-1", 0), ("M-2", 3)])

    def test_options_that_cost_the_same_are_named_together(self):
        free, here, paid = priced("web", 1, seats=2, seat_month=0), priced("pc", 2), priced("vps", 3, fixed_month=20)
        self.assertEqual(costs.leaders([free, here, paid]), [{"code": "M-1", "start": 0, "ties": ["M-2"]}])
        self.assertEqual(costs.leaders([free, dict(here, status="chosen"), paid]), [{"code": "M-2", "start": 0, "ties": ["M-1"]}])
        buy = priced("gpu_local", 4, purchase=120, life_years=4)  # as much as « paid » in the sixth month only: no tie
        self.assertEqual(costs.leaders([paid, buy]), [{"code": "M-3", "start": 0, "ties": []}, {"code": "M-4", "start": 7, "ties": []}])

    def test_what_is_not_allowed_never_leads(self):
        api = priced("api", 1, requests_month=1000, tokens_in=0, tokens_out=1000, price_in=0, price_out=1, data_ok="no")
        small = priced("gpu_local", 2, purchase=10, life_years=4, memory_gb=24, memory_need=40)
        web, vps = priced("web", 3, seats=1, seat_month=50), priced("vps", 4, fixed_month=60)
        self.assertEqual(costs.leaders([api, small, web, vps]), [{"code": "M-3", "start": 0, "ties": []}])
        self.assertEqual(costs.leaders([api, web]), [])  # one option left: nothing to compare


def proof(change, state="closed", after=1):
    return {"code": "ME", "state": state, "change": change, "after": after}


class ProvenTest(unittest.TestCase):
    def data(self, process=None, steps=(None, None), activities=(None, None)):
        return {"processes": [{"id": 1, "proof": process, "runs_per_year": 10, "hourly_rate": None}],
                "steps": [{"id": i + 1, "process_id": 1, "proof": p, "measured_year": None} for i, p in enumerate(steps)],
                "activities": [{"id": i + 1, "step_id": i + 1, "proof": p} for i, p in enumerate(activities)], "gains": [], "settings": {"hourly_rate": 100}}

    def test_an_hour_is_never_counted_twice(self):
        for made, hours in ((self.data(proof(30), (proof(10), proof(8)), (proof(1), None)), 300), (self.data(None, (proof(10), None), (proof(9), proof(2))), 120),
                            (self.data(None, (None, None), (proof(9), None)), 90), (self.data(proof(30, "open"), (proof(10), None)), 100)):
            out = reality.proven(made)
            self.assertEqual((out["proven_year"], out["proven_money"]), (hours, hours * 100))

    def test_nothing_proven_is_unknown_and_a_loss_stays_a_loss(self):
        self.assertIsNone(reality.proven(self.data())["proven_year"])
        self.assertEqual(reality.proven(self.data(proof(-2)))["proven_year"], -20)


class SlideNumbersTest(unittest.TestCase):
    def test_numbers_are_written_as_the_reader_writes_them(self):
        fr, en = deck.Numbers("fr", "CAD"), deck.Numbers("en", "CAD")
        self.assertEqual([fr.num(1610.4, 0), fr.money(-13484), fr.hours(65.6), fr.percent(90)], ["1\u202f610", "−13\u202f484\u00a0$", "65,6\u00a0h", "90\u00a0%"])
        self.assertEqual([en.num(1610.4, 0), en.money(-13484), en.hours(65.6), en.percent(90)], ["1,610", "−$13,484", "65.6\u00a0h", "90%"])
        self.assertEqual([fr.num(None), fr.money(None), fr.hours(None)], ["—"] * 3)

    def test_a_half_goes_up_as_on_the_screen(self):
        fr, en = deck.Numbers("fr", "CAD"), deck.Numbers("en", "CAD")
        self.assertEqual([fr.num(0.5, 0), fr.num(2.5, 0), fr.num(3.25), fr.num(2.25), fr.num(1.005, 2), fr.num(-2.25), fr.num(7)], ["1", "3", "3,3", "2,3", "1,01", "−2,3", "7"])
        self.assertEqual([fr.num(-0.04), fr.money(-0.3), en.money(-0.3), en.money(-0.5)], ["0", "0\u00a0$", "$0", "−$1"])

    def test_a_long_text_is_cut_between_two_words(self):
        self.assertEqual(deck._cut("un cas pour chaque erreur que rien ne voit", 24), "un cas pour chaque…")
        self.assertEqual(deck._cut("un cas pour chaque erreur", 19), "un cas pour chaque…")  # the limit falls right after a word
        self.assertEqual((deck._cut(" court  et\nsimple "), deck._cut("x" * 30, 10)), ("court et simple", "x" * 9 + "…"))
        self.assertEqual(deck._cut("un poste déjà là, ou une carte louée", 26), "un poste déjà là…")  # 0.5.0: never after « ou une »
        self.assertEqual((deck._cut("du code en C++ à relire", 18), deck._cut("de la à la de la", 9)), ("du code en C++…", "de…"))

    def test_every_function_of_a_large_company_stands_on_the_cover(self):
        """0.2.1 (D-F-025): up to four floors, the processes; past that, one bay per function -- and nobody is left out."""
        bay = lambda name, state: {"code": name, "name": name, "state": state, "steps": 2, "done": 1, "open_risks": 0}
        level = lambda n, *states: {"area": "Fonction {}".format(n), "state": states[0], "open_risks": 1, "bays": [bay("P-{}{}".format(n, i), s) for i, s in enumerate(states)]}
        few = scaffold.for_slide({"client": "", "levels": [level(1, *["done"] * 5), level(2, "todo", "done"), level(3, "active", "todo")]})["levels"]
        self.assertEqual([(f["area"], len(f["bays"]), f["word"]) for f in few], [("Fonction 1", 4, "En place"), ("Fonction 1", 1, "En place"), ("Fonction 2", 2, "Prévu"), ("Fonction 3", 2, "En cours")])
        many = scaffold.for_slide({"client": "", "levels": [level(n, "planned", "todo") for n in range(1, 11)]})["levels"]
        self.assertEqual([[b["name"] for b in f["bays"]] for f in many], [["Fonction {}".format(n) for n in row] for row in ((1, 2, 3, 4), (5, 6, 7, 8), (9, 10))])
        self.assertEqual({(b["area"], b["word"], b["steps"], b["done"], b["open_risks"]) for f in many for b in f["bays"]}, {("2 processus", "Prévu", 4, 2, 1)})

    def test_a_slide_too_full_gets_smaller_letters_and_stays_above_its_foot(self):
        table = lambda rows: {"type": "table", "head": ["Quoi", "Pourquoi"], "wide": [1, 1], "rows": [[deck._cell("Une ligne"), deck._cell("Des mots qui passent à la ligne. " * 6)]] * rows}
        asked = {"type": "big", "text": "1. Garder les équations.\n2. Mesurer avant.\n3. Libérer cinq personnes."}
        page = lambda key, *blocks: {"key": key, "title": "Un titre", "lead": "Une phrase.", "note": "", "blocks": list(blocks)}
        with zipfile.ZipFile(io.BytesIO(pptx.build([page("risks", table(2)), page("risks", table(6), table(5)), page("decision", asked)]))) as z:
            light, full, decision = [z.read("ppt/slides/slide{}.xml".format(n)).decode("utf-8") for n in (1, 2, 3)]
        size = lambda xml: max(int(n) for n in re.findall(r'<a:rPr lang="[^"]+" sz="(\d+)"', re.search(r"<a:tbl>.*</a:tbl>", xml, re.S).group()))
        feet = lambda xml: [int(y) + int(h) for y, h in re.findall(r'<p:xfrm><a:off x="\d+" y="(\d+)"/><a:ext cx="\d+" cy="(\d+)"/>', xml)]
        self.assertEqual((len(feet(light)), len(feet(full))), (1, 2))
        self.assertLessEqual(max(feet(full)), pptx.BOTTOM)
        self.assertLess(size(full), size(light))
        for line in ("1. Garder les équations.", "2. Mesurer avant.", "3. Libérer cinq personnes."):
            self.assertIn("<a:t>{}</a:t>".format(line), decision)  # one paragraph per request

    def test_two_tracks_written_at_length_hold_on_their_page(self):
        """0.3.0 (D-F-027): each wave stands one step higher than the one before it, and the fence goes around the whole team."""
        words = "Des mots écrits au long par une équipe qui ne compte pas ses phrases. " * 4
        pilot = {"apart": True, "stage": "running", "kind": "external", "number": 3, "code": "PP-3", "name": words, "mode_now": "disruptive"}
        pilot.update(dict.fromkeys(("partner", "team", "sponsor", "pace", "borrows", "skips", "fences"), words))
        waves = [{"code": "V-{}".format(n), "name": words, "status": status, "position": n, "number": n} for n, status in ((3, "planned"), (1, "done"), (4, "planned"), (2, "active"), (5, "planned"), (6, "planned"))]
        slide = deck._tidy(deck.tracks({"pilots": [pilot, dict(pilot, number=1, code="PP-1")], "waves": waves}, deck.Numbers("fr", "CAD")))
        with zipfile.ZipFile(io.BytesIO(pptx.build([slide]))) as z:
            xml = z.read("ppt/slides/slide1.xml").decode("utf-8")
        shape = lambda name: [tuple(int(v) for v in found) for found in re.findall(r'name="{}[^"]*"/>.*?<a:off x="(\d+)" y="(\d+)"/><a:ext cx="(\d+)" cy="(\d+)"/>'.format(name), xml)]
        steps, (fence,) = shape("Marche"), shape("Clôture")
        self.assertEqual(len(steps), 5)
        self.assertEqual(steps, sorted(steps, key=lambda s: (s[0], -s[1])))  # to the right and up
        self.assertEqual(sorted({s[1] for s in steps}, reverse=True), [s[1] for s in steps])
        self.assertLessEqual(max(y + h for _x, y, _w, h in steps + [fence]), pptx.BOTTOM)
        self.assertEqual([i["tone"] for i in slide["blocks"][0]["columns"][0]["items"]], ["good", "now", "", "", ""])

    def test_nothing_is_left_out_in_silence(self):
        """0.2.1: a slide showed three gains out of five and five checks out of ten, and nothing said so."""
        self.assertEqual([deck._list("Titre", list("abc"), n) for n in (3, 2)], [[{"type": "list", "title": "Titre", "items": list("abc")}],
                                                                                 [{"type": "list", "title": "Titre", "items": list("ab")}, {"type": "more", "count": 1}]])
        self.assertEqual(deck._list("Titre", [], 3), [])
        totals = dict(dict.fromkeys(("hours_year", "measured_year", "proven_year", "estimated_money", "measured_money", "proven_money", "proven_gains", "tool_cost_year")),
                      tools_unpriced=[], activities=1, activities_counted=1)
        gain = lambda i: {"code": "G-{}".format(i), "title": "Un gain", "kind": next(iter(deck.L.GAIN_KINDS)), "value": None, "sign": 1, "evidence": ""}
        for hours, gains, blocks in ((None, 5, [("table", 5)]), (None, 8, [("table", 6), ("more", 2)]), (40, 5, [("bars", 3), ("table", 3), ("more", 2)])):
            made = deck.gains({"totals": dict(totals, hours_year=hours), "gains": [gain(i) for i in range(gains)]}, deck.Numbers("fr", "CAD"))
            self.assertEqual([(b["type"], b.get("count") or len(b.get("rows") or b["items"])) for b in made["blocks"]], blocks)

    def test_no_line_starts_with_a_colon(self):
        self.assertEqual(deck._tidy({"a": ["Un : deux", "« trois » ?"]}), {"a": ["Un\u00a0: deux", "«\u00a0trois\u00a0»\u00a0?"]})


if __name__ == "__main__":
    unittest.main()
