"""0.5.0 (D-F-035, D-F-036): DEMO's team is seen in Diamond too, and its proofs of concept say what they bring. 0.6.0 (D-F-037): the two are linked, and
two more kinds of work are there. Written once, in a new DEMO as in the one of an earlier version, and never over what a person wrote."""
import unittest

from core import db, startup
from core.config import load_config
from modules.help import demo_framework, demo_framework_branches as B, demo_framework_data as D, demo_framework_diamond as X, demo_framework_ideas as I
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
            conn.execute("DELETE FROM headframe_functions WHERE project_id = ?", (self.pid,))  # what the foreign keys, off here, would have done
            for table, col in (("tools", "concept_id"), ("risks", "diamond_risk_id"), ("fmea", "diamond_dfmea_id")):
                conn.execute("UPDATE headframe_{} SET {} = NULL WHERE project_id = ?".format(table, col), (self.pid,))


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
        self.assertEqual(len(hours), len(D.PROCESSES + B.PROCESSES))  # the hours come from the figures of Forge, never written twice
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


class LinkedDemoTest(DemoCase):
    """0.6.0: Diamond and Forge linked, and all the work of a software company there."""

    def links(self):
        d = self.get("/api/headframe/p/{}/diamond".format(self.pid))
        name = {f["id"]: f["text"] for f in self.get(self.base + "/functions")["functions"]}
        return d, {name[int(k)]: v for k, v in d["functions"].items()}

    def test_every_work_of_the_site_comes_from_a_function(self):
        m, (d, there) = self.get("/api/headframe/p/{}".format(self.pid)), self.links()
        for key in ("processes", "steps", "activities"):
            self.assertEqual([r["name"] for r in m[key] if not r["diamond"]], [])
        self.assertEqual((d["twins"], {v["state"] for v in there.values()}), ({}, {"live"}))
        self.assertEqual((there[X.REF]["code"], there[X.TOGETHER]["code"]), ("E-4", "E-4"))  # drawn twice in Diamond, as people do it and with an agent: one step
        self.assertTrue(all(t["diamond"] for t in m["tools"] if t["name"] == X.AGENT))
        self.assertEqual([r["name"] for r in m["branches"]["rows"] if r["at"] == "diamond"], [X.NEED, X.GUARD])  # left to try the button

    def test_all_the_work_of_a_software_company_is_there(self):
        m = self.get("/api/headframe/p/{}".format(self.pid))
        count = {n["key"]: n["count"] for n in m["branches"]["natures"]}
        self.assertEqual({k: count[k] for k in ("support", "change", "improve", "create")}, {"support": 2, "change": 1, "improve": 1, "create": 1})
        self.assertEqual(count["innovate"], 0)
        self.assertTrue(m["branches"]["apart"]["pilots"])  # innovation is a team apart, not a branch to rank
        self.assertFalse([r["code"] for r in m["branches"]["rows"] if r["at"] == "site" and r["priority"] is None])

    def test_no_box_of_the_drawing_covers_another(self):
        d = self.get(self.base + "/structure")
        for view in ("general", "detail"):
            at = [(p["x"], p["y"]) for p in d["positions"] if p["view"] == view and (p["port_id"] or view == "general" or
                                                                                    next(f for f in d["views"][view] if f["id"] == p["function_id"])["level"] == 3)]
            over = [(a, b) for i, a in enumerate(at) for b in at[:i] if abs(a[0] - b[0]) < 184 and abs(a[1] - b[1]) < 58]
            self.assertEqual(over, [])


class ExistingDemoTest(DemoCase):
    def demo_of_050(self):
        """DEMO as 0.5.0 left it: three processes, their Diamond, nothing linked."""
        self.empty_diamond()
        with db.connect() as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            for table in ("risks", "gains"):
                conn.execute("DELETE FROM headframe_{} WHERE project_id = ? AND step_id IN (SELECT s.id FROM headframe_steps s JOIN headframe_processes p ON p.id = s.process_id "
                             "WHERE p.name IN (?, ?))".format(table), (self.pid, B.CHANGE, B.CREATE))
            conn.execute("DELETE FROM headframe_processes WHERE project_id = ? AND name IN (?, ?)", (self.pid, B.CHANGE, B.CREATE))
            conn.execute("UPDATE headframe_processes SET nature = '' WHERE project_id = ?", (self.pid,))
        self.start_again(demo_framework.SETTING_DIAMOND)  # the fifth part only: the mark of the sixth is still there
        d = self.get(self.base + "/functions")["functions"]
        self.assertNotIn(B.CHANGE, [f["text"] for f in d])
        with db.connect() as conn:
            conn.execute("UPDATE diamond_functions SET notes = ? WHERE project_id = ? AND text IN (?, ?)", (B.SAID_050, self.pid, X.NEED, X.GUARD))
        return {f["text"]: f["id"] for f in d}

    def old_notes(self):
        return [f["text"] for f in self.get(self.base + "/functions")["functions"] if f["notes"] == B.SAID_050]

    def state(self):
        m = self.get("/api/headframe/p/{}".format(self.pid))
        functions = [f["text"] for f in self.get(self.base + "/functions")["functions"]]
        return [p["name"] for p in m["processes"]], functions, len(self.get("/api/headframe/p/{}/diamond".format(self.pid))["functions"]), m

    def test_a_demo_of_050_gets_the_two_branches_and_the_links(self):
        self.demo_of_050()
        self.assertEqual(self.state()[2], 0)
        self.start_again(demo_framework.SETTING_BRANCHES)
        processes, functions, linked, m = self.state()
        self.assertEqual(processes[-2:], [B.CHANGE, B.CREATE])
        self.assertTrue({B.CHANGE, B.IMPACT, B.WARN, B.CREATE, B.FIND, B.BUILD} <= set(functions))
        self.assertEqual({p["name"]: p["nature"] for p in m["processes"]}, dict(B.NATURES, **{B.CHANGE: "change", B.CREATE: "create"}))
        self.assertGreater(linked, 30)
        self.assertEqual(self.old_notes(), [])  # « il n'est pas au chantier » would be false once the button is tried
        self.assertEqual(self.get(self.base + "/structure")["checks"], [])
        self.start_again(demo_framework.SETTING_BRANCHES)  # even if the mark were lost: nothing twice
        self.assertEqual(self.state()[:3], (processes, functions, linked))

    def test_where_a_person_works_the_names_are_linked_and_nothing_is_added(self):
        for change in ("box", "function", "process"):
            with self.subTest(change):
                ids = self.demo_of_050()
                if change == "box":
                    self.assertEqual(self.admin("PUT", self.base + "/structure/position", {"view": "general", "node": {"type": "function", "id": ids[X.NEED]}, "x": 40, "y": 700})[0], 200)
                elif change == "function":
                    self.assertEqual(self.admin("POST", self.base + "/functions", {"text": "Notre fonction", "parent_id": ids[X.PRIMARY]})[0], 200)
                else:
                    self.assertEqual(self.admin("POST", "/api/headframe/p/{}/processes".format(self.pid), {"name": "Notre processus"})[0], 200)
                before = self.state()
                self.start_again(demo_framework.SETTING_BRANCHES)
                after = self.state()
                self.assertEqual(after[:2], before[:2])
                self.assertGreater(after[2], 20)  # the same names were linked
                self.assertEqual(self.old_notes(), [X.NEED, X.GUARD])
                self.assertEqual({p["nature"] for p in after[3]["processes"] if p["name"] in B.NATURES}, {"support", "improve"})
                if change == "process":
                    with db.connect() as conn:
                        conn.execute("DELETE FROM headframe_processes WHERE name = 'Notre processus'")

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
