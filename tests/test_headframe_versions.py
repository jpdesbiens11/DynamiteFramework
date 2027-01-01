"""0.6.0 (D-F-037, JP: « Relier Diamond à Forge »): the version in co-intelligence of a function of Diamond. The original never changes, nothing is
guessed, pressing the button twice adds nothing, and what a person set aside stays aside."""
import json

from core import db
from tests.server import PASSWORD, Client
from tests.test_headframe_api import HeadframeCase


class VersionCase(HeadframeCase):
    """A small team as Diamond draws it. F1 primary → F2 (secondary) → F3 (tertiary: F4, F5 technical) and F6 (tertiary, nothing under it)."""

    def diamond(self, path, body, expect=200, method="POST"):
        status, answer = self.admin(method, "/api/diamond/p/{}{}".format(self.pid, path), body)
        self.assertEqual(status, expect, answer)
        return answer

    def function(self, text, parent=None, **more):
        self.diamond("/functions", dict({"text": text, "parent_id": parent}, **more))
        return self.rows("SELECT id FROM diamond_functions WHERE project_id = ? AND text = ?", self.pid, text)[0]["id"]

    def brick(self, name, *functions, **more):
        return self.diamond("/concepts", dict({"name": name, "function_ids": list(functions)}, **more))["created"]

    def rows(self, sql, *args):
        with db.connect() as conn:
            return [dict(r) for r in conn.execute(sql, args)]

    def branch(self):
        self.f1 = self.function("Fournir un calcul juste", primary=True)
        self.f2 = self.function("Vérifier un solveur", self.f1, notes="Trois personnes y touchent.")
        self.f3 = self.function("Comparer aux références", self.f2, notes="Un cas à la fois.")
        self.f4 = self.function("Lancer les cas", self.f3, ftype="technique")
        self.f5 = self.function("Lire les écarts", self.f3, ftype="technique", notes="À la main.")
        self.f6 = self.function("Signer le rapport", self.f2)

    def make(self, fid, expect=200, **body):
        return self.call("POST", "/diamond/{}".format(fid), body, expect)

    def plan(self, fid, expect=200):
        return self.call("GET", "/diamond/{}".format(fid), expect=expect)

    def names(self, key):
        return [r["name"] for r in self.model()[key]]

    def original(self):
        """Everything Diamond keeps for the Space, row by row."""
        with db.connect() as conn:
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'diamond_%' ORDER BY name")]
            return {t: [tuple(r) for r in conn.execute("SELECT * FROM {}".format(t))] for t in tables}


class CreateTest(VersionCase):
    def test_a_branch_becomes_a_process_with_its_steps_and_its_activities(self):
        self.branch()
        before = self.original()
        said = self.plan(self.f2)
        self.assertEqual((said["state"], said["todo"], said["count"]["processes"], said["count"]["steps"], said["count"]["activities"]), ("free", 5, 1, 2, 3))
        answer = self.make(self.f2, area="Validation et essais", nature="support", runs_per_year=10, lead_before=25)
        self.assertTrue(answer["created"])
        m = self.model()
        p = m["processes"][0]
        self.assertEqual((p["name"], p["purpose"], p["notes"], p["area"], p["nature"], p["runs_per_year"], p["lead_before"]),
                         ("Vérifier un solveur", "Fournir un calcul juste", "Trois personnes y touchent.", "Validation et essais", "support", 10, 25))
        self.assertEqual([(s["name"], s["description"]) for s in m["steps"]], [("Comparer aux références", "Un cas à la fois."), ("Signer le rapport", "")])
        self.assertEqual([(a["name"], a["notes"]) for a in m["activities"]], [("Lancer les cas", ""), ("Lire les écarts", "À la main."), ("Signer le rapport", "")])
        self.assertEqual([[r["code"] for r in x["diamond"]] for x in (p, m["steps"][0], m["activities"][0], m["activities"][2])], [["F2"], ["F3"], ["F4"], []])
        self.assertEqual(self.original(), before)  # the original does not move

    def test_nothing_is_guessed(self):
        self.branch()
        self.make(self.f2)
        m = self.model()
        self.assertEqual({(a["hours_before"], a["hours_after"], a["hours_measured"], a["actor_before"], a["actor_after"]) for a in m["activities"]}, {(None, None, None, "human", "human")})
        p = m["processes"][0]
        self.assertEqual((p["runs_per_year"], p["lead_before"], p["lead_target"], p["hourly_rate"], p["area"], p["nature"]), (None, None, None, None, "", ""))
        fact = self.call("GET", "/diamond")["functions"][str(self.f2)]["fact"]
        self.assertEqual((fact["hours"]["before"], fact["hours"]["saved"], fact["year"]["today"], fact["money"]["net"], fact["lead"]["before"]), (None, None, None, None, None))

    def test_pressed_twice_it_adds_nothing(self):
        self.branch()
        self.make(self.f2)
        counts = [len(self.model()[k]) for k in ("processes", "steps", "activities")]
        self.assertEqual(self.plan(self.f2)["todo"], 0)
        again = self.make(self.f2)
        self.assertEqual((again["created"], again["todo"]), (False, 0))
        self.assertEqual([len(self.model()[k]) for k in ("processes", "steps", "activities")], counts)

    def test_a_function_added_later_is_completed(self):
        self.branch()
        self.make(self.f2)
        self.function("Décrire la cause", self.f3, ftype="technique")
        self.assertEqual(self.call("GET", "/diamond")["functions"][str(self.f2)]["todo"], 1)
        self.assertEqual(self.plan(self.f2)["new"], {"processes": [], "steps": [], "activities": [{"code": "F7", "text": "Décrire la cause"}]})
        self.make(self.f2)
        m = self.model()
        self.assertEqual([a["name"] for a in m["activities"] if a["step_id"] == m["steps"][0]["id"]], ["Lancer les cas", "Lire les écarts", "Décrire la cause"])

    def test_a_technical_function_brings_what_holds_it_and_nothing_else(self):
        self.branch()
        said = self.plan(self.f5)
        self.assertEqual([len(said["new"][k]) for k in ("processes", "steps", "activities")], [1, 1, 1])
        self.make(self.f5)
        self.assertEqual([self.names(k) for k in ("processes", "steps", "activities")], [["Vérifier un solveur"], ["Comparer aux références"], ["Lire les écarts"]])
        self.make(self.f2)  # then the whole branch: only what is missing
        self.assertEqual([len(self.names(k)) for k in ("processes", "steps", "activities")], [1, 2, 3])

    def test_what_a_person_archived_stays_aside_until_it_is_asked_for(self):
        self.branch()
        self.make(self.f2)
        step = self.model()["steps"][0]["id"]
        self.call("POST", "/steps/{}/archive".format(step))
        state = self.call("GET", "/diamond")["functions"]
        self.assertEqual((state[str(self.f3)]["state"], state[str(self.f4)]["state"], state[str(self.f2)]["todo"]), ("aside", "aside", 0))
        self.assertEqual(self.plan(self.f2)["aside"], ["F3"])
        self.make(self.f2)
        self.assertEqual(self.names("steps"), ["Signer le rapport"])
        self.make(self.f3)  # by name: a new step, with its activities
        self.assertEqual(self.names("steps"), ["Signer le rapport", "Comparer aux références"])
        self.assertEqual(len(self.names("activities")), 3)

    def test_an_archived_process_can_start_again(self):
        self.branch()
        self.make(self.f2)
        self.call("POST", "/processes/{}/archive".format(self.model()["processes"][0]["id"]))
        self.assertNotIn(str(self.f2), self.call("GET", "/diamond")["functions"])
        self.make(self.f2)
        self.assertEqual([p["code"] for p in self.model()["processes"]], ["P-2"])

    def test_the_primary_and_what_is_outside_the_tree_are_refused_with_the_fix(self):
        self.branch()
        alone = self.function("Idée à placer")
        for fid in (self.f1, alone):
            self.assertIn("Correctif : choisissez une fonction secondaire", self.plan(fid, expect=409)["error"])
            self.make(fid, expect=409)
        self.assertIn("Correctif", self.plan(99999, expect=404)["error"])
        self.assertEqual(self.model()["processes"], [])

    def test_a_wrong_value_is_refused_and_nothing_is_written(self):
        self.branch()
        self.assertIn("Correctif", self.make(self.f2, expect=400, nature="autre")["error"])
        self.assertIn("Correctif", self.make(self.f2, expect=400, runs_per_year=-3)["error"])
        self.assertEqual((self.model()["processes"], self.call("GET", "/diamond")["functions"]), ([], {}))

    def test_a_function_moved_to_another_level_asks_for_its_link(self):
        self.branch()
        self.make(self.f2)
        self.diamond("/functions/{}".format(self.f6), {"ftype": "technique"}, method="PATCH")
        self.diamond("/functions/{}/move".format(self.f6), {"parent_id": self.f3})  # a tertiary function becomes a technical one
        self.assertEqual(self.call("GET", "/diamond")["functions"][str(self.f6)]["state"], "moved")
        self.assertIn("a changé de place", self.make(self.f6, expect=409)["error"])
        self.assertEqual((self.plan(self.f2)["todo"], self.plan(self.f2)["aside"]), (0, ["F6"]))
        self.call("POST", "/diamond/{}/unlink".format(self.f6))
        self.assertEqual(self.plan(self.f2)["count"]["activities"], 1)

    def test_an_archived_function_leaves_its_version_at_the_site(self):
        self.branch()
        self.make(self.f2)
        self.diamond("/functions/{}/archive".format(self.f5), {})
        m = self.model()
        self.assertEqual([a["diamond"] for a in m["activities"] if a["name"] == "Lire les écarts"], [[]])
        self.assertEqual(self.plan(self.f2)["todo"], 0)


class BrickTest(VersionCase):
    def test_a_brick_becomes_a_tool(self):
        self.branch()
        self.brick("Banc d'essai", self.f4, kind="existing", description="Rejoue les cas.", reference="Dépôt interne")
        self.brick("Agent de lecture", self.f5, kind="to_define")
        self.brick("Assistant IA de rédaction", self.f6, kind="existing")
        self.make(self.f2)
        m = self.model()
        tools = {t["name"]: t for t in m["tools"]}
        self.assertEqual([(tools[n]["kind"], tools[n]["status"], tools[n]["annual_cost"], tools[n]["setup_cost"]) for n in ("Banc d'essai", "Agent de lecture", "Assistant IA de rédaction")],
                         [("software", "adopted", None, None), ("agent", "idea", None, None), ("assistant", "adopted", None, None)])
        self.assertEqual((tools["Banc d'essai"]["use"], tools["Banc d'essai"]["notes"], tools["Banc d'essai"]["diamond"]), ("Rejoue les cas.", "Dépôt interne", [{"code": "CB-1", "text": "Banc d'essai"}]))
        acts = {a["name"]: a for a in m["activities"]}
        self.assertEqual([(acts[n]["actor_before"], acts[n]["actor_after"], len(acts[n]["tools_before"]), len(acts[n]["tools_after"])) for n in ("Lancer les cas", "Lire les écarts", "Signer le rapport")],
                         [("human", "human", 1, 1), ("human", "both", 0, 1), ("both", "both", 1, 1)])
        text = json.dumps(m["advice"], ensure_ascii=False)
        self.assertIn("quelles données peut-on lui donner", text)  # an AI tool waits for its rule: asked, never invented

    def test_the_brick_of_a_branch_covers_what_hangs_under_it(self):
        self.branch()
        self.brick("Banc d'essai", self.f2, kind="existing")
        self.brick("Script de lecture", self.f5)
        self.make(self.f2)
        m = self.model()
        code = {t["id"]: t["name"] for t in m["tools"]}
        self.assertEqual({a["name"]: [code[t] for t in a["tools_after"]] for a in m["activities"]},
                         {"Lancer les cas": ["Banc d'essai"], "Lire les écarts": ["Script de lecture"], "Signer le rapport": ["Banc d'essai"]})
        self.assertEqual({t["name"]: t["kind"] for t in m["tools"]}, {"Banc d'essai": "software", "Script de lecture": "automation"})

    def test_a_tool_of_the_same_name_is_used_again(self):
        self.branch()
        tool = self.add("tools", name="banc d'essai", kind="software", annual_cost=1500)
        self.brick("Banc d'essai", self.f4, kind="existing")
        said = self.plan(self.f2)
        self.assertEqual((said["count"]["tools"], said["count"]["reused"], said["tools"][0]["tool"]), (0, 1, "O-1"))
        self.make(self.f2)
        m = self.model()
        self.assertEqual([(t["id"], t["annual_cost"], t["diamond"][0]["code"]) for t in m["tools"]], [(tool, 1500, "CB-1")])
        self.assertEqual(next(a for a in m["activities"] if a["name"] == "Lancer les cas")["tools_after"], [tool])

    def test_a_brick_added_later_is_completed_and_a_tool_set_aside_is_not_brought_back(self):
        self.branch()
        self.make(self.f2)
        self.brick("Agent de lecture", self.f5)
        self.assertEqual((self.plan(self.f2)["todo"], self.plan(self.f2)["count"]["tools"]), (1, 1))
        self.make(self.f2)
        m = self.model()
        act = next(a for a in m["activities"] if a["name"] == "Lire les écarts")
        self.assertEqual((act["tools_after"], act["actor_after"]), ([m["tools"][0]["id"]], "human"))  # who acts in an activity already there is a person's choice
        self.call("POST", "/tools/{}/archive".format(m["tools"][0]["id"]))
        said = self.plan(self.f2)
        self.assertEqual((said["todo"], said["aside"]), (0, ["O-1"]))

    def test_a_long_description_is_kept_whole(self):
        self.branch()
        text = "Une phrase qui se répète. " * 40
        self.brick("Banc d'essai", self.f4, description=text)
        self.make(self.f2)
        tool = self.model()["tools"][0]
        self.assertTrue(tool["use"].endswith("…") and len(tool["use"]) <= 600)
        self.assertIn(text.strip(), tool["notes"])


class RiskTest(VersionCase):
    def risk(self, title, function, **more):
        return self.diamond("/risks", dict({"title": title, "function_id": function, "probability": 4, "impact": 5}, **more))["created"]

    def line(self, mode, function, **more):
        return self.diamond("/dfmea/rows", dict({"failure_mode": mode, "function_id": function}, **more))["created"]

    def test_the_open_risks_come_along_and_say_where_from(self):
        self.branch()
        person = self.rows("SELECT id FROM users LIMIT 1")[0]["id"]
        self.risk("On perd l'expertise", self.f2, category="equipe", action="Relire à deux", response="reduire", owner_id=person, due_date="2027-01-15", residual_p=2, residual_i=5)
        self.risk("Un écart passe inaperçu", self.f5, category="technique", cause="Trop de cas", consequence="Une étude fausse")
        self.risk("Déjà réglé", self.f3, status="closed")
        said = self.plan(self.f2)
        self.assertEqual((said["count"]["risks"], said["left"]["closed"]), (2, 1))
        self.make(self.f2)
        m = self.model()
        first, second = m["risks"]
        self.assertEqual((first["title"], first["category"], first["score"], first["action"], first["response"], first["residual_p"], first["step_id"]),
                         ("On perd l'expertise", "humain", 20, "Relire à deux", "reduire", 2, None))
        self.assertEqual((first["owner_id"], first["due_date"]), (None, ""))  # the same action is not asked twice
        self.assertEqual((second["category"], second["cause"], second["consequence"], second["step_id"]), ("qualite", "Trop de cas", "Une étude fausse", m["steps"][0]["id"]))
        self.assertEqual([r["diamond"] for r in m["risks"]], [[{"code": "R-1", "text": "On perd l'expertise"}], [{"code": "R-2", "text": "Un écart passe inaperçu"}]])
        self.assertIn("Repris du risque R-1 de Diamond", first["notes"])
        self.assertEqual(self.plan(self.f2)["todo"], 0)

    def test_a_risk_set_aside_is_not_brought_back_and_a_new_one_is(self):
        self.branch()
        self.risk("On perd l'expertise", self.f2)
        self.make(self.f2)
        self.call("POST", "/risks/{}/archive".format(self.model()["risks"][0]["id"]))
        self.assertEqual(self.plan(self.f2)["todo"], 0)
        self.risk("Le délai glisse", self.f6, category="delais")
        self.make(self.f2)
        self.assertEqual([(r["title"], r["category"]) for r in self.model()["risks"]], [("Le délai glisse", "delais")])

    def test_the_dfmea_of_an_activity_comes_with_its_key_test(self):
        self.branch()
        self.diamond("/dfmea", None, method="GET")
        test = self.rows("SELECT id, test_id FROM testing_tests WHERE project_id = ? ORDER BY test_id LIMIT 1", self.pid)
        self.assertTrue(test)
        self.line("Un écart est lu de travers", self.f5, requirement="Écart sous 1 %", effect="Une étude fausse", cause="Fatigue", severity=9, occurrence=4, detection=6, prevention="Relecture",
                  detection_ctrl="Deuxième lecture", action="Marquer les écarts", test_id=test[0]["id"])
        self.line("La comparaison manque", self.f3, severity=8)  # it speaks of two activities: which one is a person's choice
        self.line("Rien à signaler (RAS)", self.f4)
        said = self.plan(self.f2)
        self.assertEqual((said["count"]["fmea"], said["left"]["whole"]), (1, 1))
        self.make(self.f2)
        m = self.model()
        self.assertEqual(len(m["fmea"]), 1)
        d = m["fmea"][0]
        self.assertEqual((d["failure_mode"], d["effect"], d["cause"], d["severity"], d["occurrence"], d["detection"], d["prevention"], d["current_control"], d["action"]),
                         ("Un écart est lu de travers", "Une étude fausse", "Fatigue", 9, 4, 6, "Relecture", "Deuxième lecture", "Marquer les écarts"))
        self.assertEqual(d["activity_id"], next(a["id"] for a in m["activities"] if a["name"] == "Lire les écarts"))
        self.assertIn("Exigence : Écart sous 1 %", d["notes"])
        self.assertEqual([t["test_id"] for t in d["tests"]], [test[0]["test_id"]])
        self.assertEqual(d["diamond"][0]["code"], "F5")
        self.assertEqual(self.plan(self.f2)["todo"], 0)

    def test_a_tertiary_function_alone_carries_its_dfmea(self):
        self.branch()
        self.line("Le rapport part sans signature", self.f6, severity=8)
        self.make(self.f6)
        m = self.model()
        self.assertEqual([(d["failure_mode"], d["activity_id"]) for d in m["fmea"]], [("Le rapport part sans signature", m["activities"][0]["id"])])


class LinkTest(VersionCase):
    def test_what_is_at_the_site_already_is_linked_by_hand(self):
        self.branch()
        p, s, a = self.tree()
        self.call("POST", "/diamond/{}/link".format(self.f2), {"table": "processes", "id": p})
        self.call("POST", "/diamond/{}/link".format(self.f3), {"table": "steps", "id": s})
        self.call("POST", "/diamond/{}/link".format(self.f4), {"id": a})
        there = self.call("GET", "/diamond")["functions"]
        self.assertEqual([there[str(f)]["code"] for f in (self.f2, self.f3, self.f4)], ["P-1", "E-1", "A-1"])
        self.assertEqual(there[str(self.f2)]["fact"]["hours"]["saved"], 15)
        self.assertEqual([x["diamond"][0]["code"] for x in (self.model()["processes"][0], self.model()["steps"][0], self.model()["activities"][0])], ["F2", "F3", "F4"])
        self.make(self.f2)  # and the button completes it: one step and two activities were missing
        self.assertEqual([len(self.names(k)) for k in ("processes", "steps", "activities")], [1, 2, 3])

    def test_two_functions_may_share_a_step(self):
        self.branch()
        p, s, _a = self.tree()
        for f in (self.f3, self.f6):
            self.call("POST", "/diamond/{}/link".format(f), {"id": s})
        self.assertEqual([r["code"] for r in self.model()["steps"][0]["diamond"]], ["F3", "F6"])

    def test_a_link_that_can_not_be_is_refused_with_the_fix(self):
        self.branch()
        p, s, _a = self.tree()
        self.assertIn("une fonction de niveau 2", self.call("POST", "/diamond/{}/link".format(self.f2), {"table": "steps", "id": s}, expect=400)["error"])
        for wrong in (99999, "x", None):
            self.assertIn("Correctif", self.call("POST", "/diamond/{}/link".format(self.f2), {"id": wrong}, expect=404)["error"])
        self.call("POST", "/diamond/{}/link".format(self.f2), {"id": p})
        self.assertIn("a déjà sa version : P-1", self.call("POST", "/diamond/{}/link".format(self.f2), {"id": p}, expect=409)["error"])
        self.assertIn("Correctif", self.call("POST", "/diamond/{}/unlink".format(self.f3), expect=404)["error"])

    def test_undoing_a_link_leaves_both_sides(self):
        self.branch()
        self.make(self.f2)
        before = self.original()
        self.call("POST", "/diamond/{}/unlink".format(self.f2))
        self.assertNotIn(str(self.f2), self.call("GET", "/diamond")["functions"])
        self.assertEqual((self.names("processes"), self.original() == before), (["Vérifier un solveur"], True))

    def test_the_same_names_are_linked_at_once(self):
        self.branch()
        self.brick("Banc d'essai", self.f4)
        self.diamond("/risks", {"title": "L'agent conclut à tort", "function_id": self.f3})
        self.diamond("/dfmea/rows", {"failure_mode": "Un cas limite manque", "function_id": self.f5})
        p = self.add("processes", name="vérifier un  Solveur")
        s = self.add("steps", process_id=p, name="Comparer aux références")
        a = self.add("activities", step_id=s, name="Lire les écarts")
        other = self.add("steps", process_id=self.add("processes", name="Autre chose"), name="Signer le rapport")  # the same name, in another process
        self.add("tools", name="Banc d'essai", kind="software")
        self.high_risk(s, p)
        self.add("fmea", activity_id=a, failure_mode="Un cas limite manque")
        self.assertEqual({k: v["code"] for k, v in self.call("GET", "/diamond")["twins"].items()}, {str(self.f2): "P-1", str(self.f3): "E-1", str(self.f5): "A-1"})
        answer = self.call("POST", "/diamond/match")
        self.assertEqual((answer["matched"], answer["twins"]), ({"functions": 3, "tools": 1, "risks": 1, "fmea": 1}, {}))
        m = self.model()
        self.assertEqual([m[k][0]["diamond"][0]["code"] for k in ("processes", "steps", "activities", "tools", "risks", "fmea")], ["F2", "F3", "F5", "CB-1", "R-1", "F5"])
        self.assertEqual(next(x for x in m["steps"] if x["id"] == other)["diamond"], [])
        self.assertEqual(self.call("POST", "/diamond/match")["matched"], {"functions": 0, "tools": 0, "risks": 0, "fmea": 0})

    def test_a_copy_of_a_process_is_not_the_version(self):
        self.branch()
        self.make(self.f2, nature="support")
        self.call("POST", "/processes/{}/duplicate".format(self.model()["processes"][0]["id"]))
        self.assertEqual([(p["nature"], [d["code"] for d in p["diamond"]]) for p in self.model()["processes"]], [("support", ["F2"]), ("support", [])])


class RightsTest(VersionCase):
    def test_a_reader_reads_and_another_space_stays_closed(self):
        self.branch()
        name = "lect{}".format(self.pid)
        made = self.admin("POST", "/api/admin/users", {"username": name, "display_name": "Lecture"})[1]
        self.assertEqual(self.admin("PUT", "/api/admin/projects/{}/members/{}".format(self.pid, made["user"]["id"]), {"role": "reader"})[0], 200)
        reader, first = Client(self.port), made.get("temp_password") or "admin"
        self.assertEqual(reader.login(name, first), 200)
        reader("POST", "/api/me/password", {"old_password": first, "new_password": PASSWORD})
        self.assertEqual(reader("GET", self.base + "/diamond")[0], 200)
        self.assertEqual(reader("GET", self.base + "/diamond/{}".format(self.f2))[0], 200)
        for path in ("/diamond/{}".format(self.f2), "/diamond/{}/link".format(self.f2), "/diamond/{}/unlink".format(self.f2), "/diamond/match"):
            self.assertEqual(reader("POST", self.base + path)[0], 403, path)
        self.assertEqual(self.model()["processes"], [])
        other = self.space("O{}".format(self.pid))
        for method in ("GET", "POST"):
            self.assertEqual(self.admin(method, "/api/headframe/p/{}/diamond/{}".format(other, self.f2))[0], 404)
        self.assertEqual(reader("GET", "/api/headframe/p/{}/diamond".format(other))[0], 404)  # a Space one has no right to does not even say that it exists

    def test_every_write_leaves_a_line_in_the_journal(self):
        self.branch()
        self.make(self.f2)
        self.call("POST", "/diamond/{}/unlink".format(self.f2))
        self.call("POST", "/diamond/match")
        lines = self.rows("SELECT action, details FROM audit_log WHERE project_id = ? ORDER BY id", self.pid)
        said = [r["action"] for r in lines]
        for action in ("headframe_processes_create", "headframe_steps_create", "headframe_activities_create", "headframe_processes_unlink", "headframe_functions_match"):
            self.assertIn(action, said)
        self.assertIn("F2", next(r["details"] for r in lines if r["action"] == "headframe_processes_unlink"))
