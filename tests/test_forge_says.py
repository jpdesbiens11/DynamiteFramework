"""What Forge says elsewhere than on its pages: the journal, the search, the spreadsheets, the presentation, Bob le mineur."""
import csv
import io
import json

from core import db
from modules.headframe import hooks
from tests.test_headframe_api import HeadframeCase


class SaysCase(HeadframeCase):
    def key(self):
        with db.connect() as conn:
            return conn.execute("SELECT key FROM projects WHERE id = ?", (self.pid,)).fetchone()[0]

    def journal(self, word):
        with db.connect() as conn:
            return [(r[0], json.loads(r[1])) for r in conn.execute("SELECT action, details FROM audit_log WHERE project_id = ? AND action LIKE ? ORDER BY id", (self.pid, word))]

    def sheet(self, what):
        return list(csv.DictReader(io.StringIO(self.call("GET", "/export/{}.csv".format(what)).lstrip("\ufeff")), delimiter=";"))

    def bob(self):
        with db.connect() as conn:
            return hooks.bot_summary(conn, self.pid, self.key(), lambda *where: " ".join(map(str, where)))


class JournalTest(SaysCase):
    def test_the_tools_of_an_activity_leave_a_line(self):
        _p, _s, a = self.tree()
        tool = self.add("tools", name="Assistant")
        before = len(self.journal("headframe_activities_update"))
        self.call("PATCH", "/activities/{}".format(a), {"tools_after": [tool]})
        lines = self.journal("headframe_activities_update")[before:]
        self.assertEqual([(d["code"], d["changes"]) for _a, d in lines], [("A-1", {"tools_after": [[], ["O-1"]]})])
        self.call("PATCH", "/activities/{}".format(a), {"tools_after": [tool]})
        self.assertEqual(len(self.journal("headframe_activities_update")), before + 1, "nothing changed, nothing written")

    def test_the_answers_of_a_challenge_leave_a_line(self):
        p, _s, _a = self.tree()
        c = self.add("challenges", title="Un concurrent livre en deux jours")
        before = len(self.journal("headframe_challenges_update"))
        self.call("PATCH", "/challenges/{}".format(c), {"processes": [p]})
        self.assertEqual([(d["code"], d["changes"]) for _a, d in self.journal("headframe_challenges_update")[before:]], [("CH-1", {"processes": [[], ["P-1"]]})])

    def test_a_new_order_leaves_a_line(self):
        for name in ("Un", "Deux"):
            p = self.add("processes", name=name)
        self.call("POST", "/processes/{}/move".format(p), {"direction": "up"})
        self.assertEqual([(d["code"], d["changes"]) for _a, d in self.journal("headframe_processes_order")], [("P-2", {"position": [2, 1]})])
        self.call("POST", "/processes/{}/move".format(p), {"direction": "up"})
        self.assertEqual(len(self.journal("headframe_processes_order")), 1, "already first")


class ArchivedAboveTest(SaysCase):
    def test_what_is_under_an_archive_is_neither_found_nor_restored_alone(self):
        p, s, a = self.tree()
        for table, item, name in (("processes", p, "Zinguer la pièce"), ("steps", s, "Zinguer à chaud"), ("activities", a, "Zinguer le bord")):
            self.call("PATCH", "/{}/{}".format(table, item), {"name": name})
        self.add("fmea", activity_id=a, failure_mode="Zinguer trop mince", severity=9)
        found = lambda: {r["title"].split()[0] for r in self.admin("GET", "/api/search?q=zinguer&space=" + self.key())[1]["results"] if r["project"] == self.key()}
        self.assertEqual(found(), {"P-1", "E-1", "A-1", "D-1"})
        self.call("POST", "/steps/{}/archive".format(s))
        self.assertEqual(found(), {"P-1"})
        self.call("POST", "/processes/{}/archive".format(p))
        self.assertEqual(found(), set())
        error = self.call("POST", "/steps/{}/restore".format(s), expect=409)["error"]
        self.assertIn("P-1", error.split("Correctif")[1])
        self.call("POST", "/processes/{}/restore".format(p))
        self.call("POST", "/steps/{}/restore".format(s))
        self.assertEqual(found(), {"P-1", "E-1", "A-1", "D-1"})


class SheetTest(SaysCase):
    def test_a_negative_number_is_a_number(self):
        _p, _s, a = self.tree()
        self.call("PATCH", "/activities/{}".format(a), {"hours_before": 1, "hours_after": 3})
        self.assertEqual(self.sheet("priorities")[0]["Heures par an"], "-20")
        self.call("PATCH", "/activities/{}".format(a), {"name": "-1+1"})
        self.assertEqual(self.sheet("compare")[0]["Nom"], "'-1+1", "a typed text is never a formula")

    def test_a_proven_gain_says_so_in_the_sheet_and_in_the_prompt(self):
        g = self.add("gains", title="Contrat", kind="client_kept", amount=1234567, confidence=50)
        self.add("gains", title="Autre", kind="client_kept")
        key = self.key()
        ask = lambda path, body: self.admin("POST", "/api/testing/measures{}?space={}".format(path, key), body)
        code = ask("", {"kind": "gain", "target": g})[1]["code"]
        row = lambda: [self.sheet("gains")[0][k] for k in ("Prouvé dans Testing", "Mesure dans Testing")]
        ask("/{}/samples".format(code), {"side": "after", "date": "2026-12-01", "value": 1234567})
        self.assertEqual(row(), ["", code], "nobody has concluded yet")
        self.assertEqual(ask("/{}/state".format(code), {"state": "closed", "conclusion": "Facture vue."})[0], 200)
        self.assertEqual(row(), ["1234567", code])
        self.assertEqual(self.sheet("gains")[1]["Prouvé dans Testing"], "")
        prompt = json.dumps(self.call("GET", "/rt/prompt?sections=gains"))
        self.assertIn("1234567", prompt)
        self.assertNotIn("e+06", prompt)


class DeckTest(SaysCase):
    def slides(self, key):
        return [s for s in self.call("GET", "/strategy")["slides"] if s["key"] == key]

    def test_the_target_never_claims_a_check_nobody_wrote(self):
        _p, _s, a = self.tree()
        self.assertIn("toujours une personne qui vérifie", self.slides("change")[0]["lead"])
        self.call("PATCH", "/activities/{}".format(a), {"checkpoint": ""})
        lead = self.slides("change")[0]["lead"]
        self.assertNotIn("toujours", lead)
        self.assertRegex(lead, r"sans contrôle humain écrit\s: 1\b")
        self.call("PATCH", "/activities/{}".format(a), {"actor_after": "human"})
        self.assertNotIn("vérifie", self.slides("change")[0]["lead"])

    def test_the_tools_compared_without_a_slide_are_named(self):
        for letter in "ABCDE":
            tool = self.add("tools", name="Outil " + letter, kind="assistant")
            for n in (1, 2):
                self.add("options", name="Option {}{}".format(letter, n), place="web", tool_id=tool)
        slides = self.slides("models")
        shown, last = " ".join(s["title"] for s in slides), json.dumps(slides[-1]["blocks"], ensure_ascii=False)
        self.assertEqual(len(slides), 3)
        for letter in "ABCDE":
            self.assertIn("Outil " + letter, shown + last)
        status, _file = self.admin("POST", self.base + "/strategy.pptx", {})
        self.assertEqual(status, 200)


    def test_a_revision_gives_its_own_powerpoint_and_stays_read_only(self):
        self.tree()
        person = self.person("vue{}".format(self.pid), {self.pid: "editor"})
        label = self.admin("POST", "/api/baselines", {"title": "Avant"})[1]["baseline"]["label"]
        self.assertEqual(person("POST", "/api/baselines/view", {"label": label})[0], 200)
        status, file = person("POST", self.base + "/strategy.pptx", {})
        self.assertEqual((status, file[:2]), (200, "PK"))
        self.assertEqual(person("POST", self.base + "/processes", {"name": "Non"})[0], 409)


class BobTest(SaysCase):
    def test_bob_reads_every_action_late_first(self):
        me = self.model()["members"][0]["id"]
        self.add("risks", title="Faible", probability=2, impact=2, owner_id=me, due_date="2026-01-05", action="Relire")
        self.add("risks", title="Plus tard", probability=2, impact=2, owner_id=me, due_date="2099-01-05", action="Trier")
        self.add("risks", title="Fini", probability=2, impact=2, owner_id=me, action="Classer", action_status="done")
        self.assertEqual([(a["code"], a["late"]) for a in self.bob()["actions"]], [("R-1", True), ("R-2", False)])

    def test_an_unknown_amount_is_not_zero(self):
        self.add("gains", title="Contrat gardé", kind="client_kept")
        kind = self.bob()["figures"]["kinds"]["client_kept"]
        self.assertEqual((kind["count"], kind["estimated"], kind["measured"]), (1, None, None))
        self.add("gains", title="Autre", kind="client_kept", amount=1000, confidence=50)
        self.assertEqual(self.bob()["figures"]["kinds"]["client_kept"]["estimated"], 500)

    def test_the_month_of_a_model_counts_the_people_as_the_page_does(self):
        tool = self.add("tools", name="Agent", kind="agent", data_rule="Rien du client")
        option = self.add("options", name="Local", place="web", tool_id=tool, seats=1, seat_month=50, admin_hours=40, data_ok="yes")
        self.call("POST", "/options/{}/choose".format(option))
        month = lambda: [self.bob()["models_kept"][0][k] for k in ("month", "month_without_people", "people_counted")]
        self.assertEqual(month(), [50, 50, False])
        self.call("PUT", "/settings", {"hourly_rate": 100})
        self.assertEqual(month(), [4050, 50, True])


del HeadframeCase, SaysCase
