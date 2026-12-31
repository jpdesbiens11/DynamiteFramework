"""0.5.0 (D-F-035, D-F-036): DEMO's team is seen in Diamond too, and its proofs of concept say what they bring. Written once, in a new DEMO as in the
one of an earlier version, and never over what a person wrote."""
import unittest

from core import db, startup
from core.config import load_config
from modules.help import demo_framework, demo_framework_data as D, demo_framework_diamond as X, demo_framework_ideas as I
from tests.server import ServerCase

TABLES = ("diamond_dfmea", "diamond_risks", "diamond_flows", "diamond_positions", "diamond_ports", "diamond_concept_sheets", "diamond_concept_functions", "diamond_concepts",
          "diamond_functions")


class DemoCase(ServerCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pid = next(p["id"] for p in cls.admin("GET", "/api/projects")[1]["projects"] if p["key"] == "DEMO")
        cls.base = "/api/diamond/p/{}".format(cls.pid)

    def get(self, path):
        status, answer = self.admin("GET", path)
        self.assertEqual(status, 200, answer)
        return answer

    def start_again(self, *forget):
        """The next start-up; forget: the parts of DEMO that an earlier version did not have."""
        with db.connect() as conn:
            conn.execute("DELETE FROM app_settings WHERE key IN ({})".format(", ".join("?" * len(forget))), forget)
        startup.run(self.data, load_config(self.data))

    def empty_diamond(self):
        with db.connect() as conn:
            conn.execute("PRAGMA foreign_keys = OFF")
            names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            for table in TABLES:
                if table in names and "project_id" in {r[1] for r in conn.execute("PRAGMA table_info({})".format(table))}:
                    conn.execute("DELETE FROM {} WHERE project_id = ?".format(table), (self.pid,))


class DiamondOfDemoTest(DemoCase):
    def test_the_same_team_by_its_functions(self):
        functions = {f["text"]: f for f in self.get(self.base + "/functions")["functions"]}
        model = self.get("/api/headframe/p/{}".format(self.pid))
        for row in model["processes"] + model["steps"] + model["activities"]:
            self.assertIn(row["name"], functions)  # what Forge renovates is in Diamond, under the same name
        for row in model["processes"] + model["steps"]:
            self.assertIn(row["code"] + " du chantier dans Forge", functions[row["name"]]["notes"])
        primary = [f for f in functions.values() if f["is_primary"]]
        self.assertEqual([f["text"] for f in primary], [X.PRIMARY])
        self.assertEqual(functions[X.TOGETHER]["parent_id"], functions[X.REF]["parent_id"])  # the co-intelligence version stands beside the original
        self.assertIn("L'originale ne bouge pas", functions[X.TOGETHER]["notes"])

    def test_the_structure_follows_the_method_and_every_box_has_its_place(self):
        d = self.get(self.base + "/structure")
        self.assertEqual(d["checks"], [])
        placed = {(p["view"], p["function_id"], p["port_id"]) for p in d["positions"]}
        for view in ("general", "detail"):
            boxes = [(view, f["id"], None) for f in d["views"][view] if view == "general" or f["level"] == 3] + [(view, None, p["id"]) for p in d["ports"]]
            self.assertEqual([b for b in boxes if b not in placed], [])
        at = [(p["view"], p["x"], p["y"]) for p in d["positions"]]
        self.assertEqual(len(at), len(set(at)))
        hours = {fl["label"] for fl in d["flows"] if fl["kind"] == "energy" and fl["view"] == "general"}
        self.assertEqual(len(hours), len(D.PROCESSES))  # the hours come from the figures of Forge, never written twice
        self.assertTrue(all(h.endswith(" h") for h in hours), hours)

    def test_the_tools_are_the_bricks_and_the_agent_is_still_to_define(self):
        bricks = self.get(self.base + "/concepts")["concepts"]
        self.assertTrue(all(b["initial_name"] for b in bricks))
        self.assertLessEqual({b["name"] for b in bricks}, {t[1] for t in D.TOOLS})
        new = [b for b in bricks if b["kind"] == "to_define"]
        self.assertEqual([(b["name"], b["status"], b["sheets"]) for b in new], [(X.AGENT, "evaluating", len(X.SHEETS))])

    def test_a_project_risk_opens_its_row_of_the_dfmea(self):
        risks = {r["title"]: r for r in self.get(self.base + "/risks")["risks"]}
        d = self.get(self.base + "/dfmea")
        self.assertEqual((len(risks), len(d["rows"])), (len(X.RISKS), len(X.DFMEA)))
        rows = {r["failure_mode"]: r for r in d["rows"]}
        for name, test, risk, fields in X.DFMEA:
            row = rows[fields["failure_mode"]]
            self.assertEqual((row["function_text"], row["test_code"], row["risk_id"]), (name, test, risks[risk]["id"] if risk else None))
        self.assertEqual({t for _n, _t, t, _f in X.DFMEA if t}, {t for t, r in risks.items() if r["to_dfmea"]})
        self.assertFalse([c for c in d["checks"] if "Depuis les risques" in c])

    def test_nothing_is_written_twice(self):
        def counts():
            return [len(self.get(self.base + p)[k]) for p, k in (("/functions", "functions"), ("/concepts", "concepts"), ("/risks", "risks"), ("/structure", "flows"))]
        before = counts()
        self.start_again()
        self.assertEqual(counts(), before)
        self.start_again(demo_framework.SETTING_DIAMOND)  # even if the mark were lost: Diamond is not empty
        self.assertEqual(counts(), before)


class ExistingDemoTest(DemoCase):
    def test_a_demo_of_an_earlier_version_is_completed_and_a_person_s_work_stays(self):
        self.empty_diamond()
        self.start_again(demo_framework.SETTING_DIAMOND)
        self.assertGreater(len(self.get(self.base + "/functions")["functions"]), 30)
        self.empty_diamond()
        self.assertEqual(self.admin("POST", self.base + "/functions", {"text": "Notre fonction", "primary": True, "ftype": "usage"})[0], 200)
        self.start_again(demo_framework.SETTING_DIAMOND)
        self.assertEqual([f["text"] for f in self.get(self.base + "/functions")["functions"]], ["Notre fonction"])

    def test_the_ideas_fill_only_what_nobody_wrote(self):
        forge = "/api/headframe/p/{}".format(self.pid)
        pilots = self.get(forge)["pilots"]
        self.assertEqual({p["name"]: {k: p[k] for k in ("benefits", "tooling", "hardware")} for p in pilots}, I.IDEAS)
        first, second, third = pilots
        self.admin("PATCH", "{}/pilots/{}".format(forge, first["id"]), {"benefits": "Nos mots.", "tooling": "", "hardware": ""})
        self.admin("PATCH", "{}/pilots/{}".format(forge, second["id"]), {"name": "Notre étude", "benefits": "", "tooling": "", "hardware": ""})
        self.start_again(demo_framework.SETTING_IDEAS)
        first, second, third = self.get(forge)["pilots"]
        self.assertEqual((first["benefits"], first["tooling"]), ("Nos mots.", I.IDEAS[first["name"]]["tooling"]))
        self.assertEqual((second["name"], second["benefits"], second["tooling"], second["hardware"]), ("Notre étude", "", "", ""))
        self.assertEqual(third["benefits"], I.IDEAS[third["name"]]["benefits"])


if __name__ == "__main__":
    unittest.main()
