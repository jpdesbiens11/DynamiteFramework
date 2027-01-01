"""0.6.0 (D-F-037, JP: « comment décider dans ce cas sur quelle branche de fonctions prioriser les efforts et les outils coûteux ($$$) »): the branches
side by side. What is estimated, measured and proven never mix, an unknown is never a zero, and innovation has its own criteria."""
import csv
import io
import json
import urllib.request

from core import db, spacecopy
from modules.headframe import hooks, labels as L
from tests.test_headframe_versions import VersionCase


class BranchCase(VersionCase):
    def setUp(self):
        super().setUp()
        self.key = self.rows("SELECT key FROM projects WHERE id = ?", self.pid)[0]["key"]

    def process(self, name, hours=None, effort=None, **fields):
        """One process, one step, one activity. hours: (today, in the target)."""
        p = self.add("processes", name=name, **fields)
        s = self.add("steps", process_id=p, name="Étape de " + name, effort=effort)
        before, after = hours or (None, None)
        a = self.add("activities", step_id=s, name="Activité de " + name, actor_before="human", hours_before=before, actor_after="both", hours_after=after)
        return p, s, a

    def tool(self, name, *activities, today=False, **fields):
        t = self.add("tools", name=name, **fields)
        for a in activities:
            seen = next(r for r in self.model()["activities"] if r["id"] == a)
            self.call("PATCH", "/activities/{}".format(a), {"tools_before": seen["tools_before"] + [t] * today, "tools_after": seen["tools_after"] + [t]})
        return t

    def prove(self, kind, target, before, after):
        """A measure of Testing, its runs, and a person who concludes."""
        def ask(method, path, body):
            status, answer = self.admin(method, "/api/testing/measures{}?space={}".format(path, self.key), body)
            self.assertEqual(status, 200, answer)
            return answer
        code = ask("POST", "", {"kind": kind, "target": target})["code"]
        ask("PATCH", "/" + code, {"need": 1})
        for side, value in (("before", before), ("after", after)):
            ask("POST", "/{}/samples".format(code), {"side": side, "value": value, "date": "2026-12-01"})
        ask("POST", "/{}/state".format(code), {"state": "closed", "conclusion": "Chronométré par deux personnes."})
        return code

    def branches(self):
        return self.model()["branches"]

    def row(self, code):
        return next(r for r in self.branches()["rows"] if r["code"] == code)


class MoneyAndDelayTest(BranchCase):
    def test_the_money_of_a_branch_pays_its_tools_first(self):
        self.call("PUT", "/settings", {"hourly_rate": 100})
        _p, _s, a = self.process("Vérifier un solveur", (20, 5), 2, runs_per_year=10)
        _q, _t, b = self.process("Livrer une version", (10, 8), 1, runs_per_year=10)
        self.tool("Agent de vérification", a, b, kind="agent", annual_cost=1200, setup_cost=2400)  # two branches use it: each one pays half
        first, second = self.row("P-1"), self.row("P-2")
        self.assertEqual(first["hours"]["saved"], 15)
        self.assertEqual({k: first["year"][k] for k in ("runs", "today", "freed", "measured", "proven")}, {"runs": 10, "today": 200, "freed": 150, "measured": None, "proven": None})
        self.assertEqual(first["money"], {"time": 15000, "gains": None, "gross": 15000, "tools": 600, "net": 14400, "measured": None, "proven": None, "invest": 1200, "payback": 1.0})
        self.assertEqual((second["money"]["net"], second["money"]["payback"]), (1400, 10.3))
        self.assertEqual(self.branches()["tools"][0]["branches"], ["P-1", "P-2"])

    def test_estimated_measured_and_proven_stand_side_by_side(self):
        self.call("PUT", "/settings", {"hourly_rate": 100})
        _p, s, a = self.process("Vérifier un solveur", (20, 5), 2, runs_per_year=10)
        self.call("PATCH", "/activities/{}".format(a), {"hours_measured": 8})
        row = self.row("P-1")
        self.assertEqual((row["year"]["freed"], row["year"]["measured"], row["year"]["proven"]), (150, 120, None))
        self.assertEqual((row["money"]["net"], row["money"]["measured"], row["money"]["proven"], row["proof"]), (15000, 12000, None, []))
        code = self.prove("step", s, 20, 9)
        row = self.row("P-1")
        self.assertEqual((row["year"]["freed"], row["year"]["measured"], row["year"]["proven"]), (150, 120, 110))  # never added, never replaced
        self.assertEqual((row["money"]["net"], row["money"]["measured"], row["money"]["proven"], row["proof"]), (15000, 12000, 11000, [code]))

    def test_the_gains_and_the_investments_noted_count_where_they_belong(self):
        p, s, _a = self.process("Vérifier un solveur", (20, 5), 2, runs_per_year=10)
        pilot = self.add("pilots", name="Essai sur un cas", process_id=p)
        self.add("gains", title="Une étude de plus", kind="client_revenue", amount=1000, confidence=50, step_id=s)
        self.add("gains", title="Une licence rendue", kind="cost_avoided", amount=400, confidence=100, pilot_id=pilot)  # the pilot says which branch
        self.add("gains", title="Un poste de calcul", kind="investment", amount=900, step_id=s)
        self.add("gains", title="Un contrat, on ne sait où", kind="client_revenue", amount=7000, confidence=100)  # names nothing: belongs to no branch
        money = self.row("P-1")["money"]
        self.assertEqual((money["time"], money["gains"], money["gross"], money["invest"], money["payback"]), (None, 900, 900, 900, 12.0))  # no hourly rate: the hours have no price

    def test_the_delay_is_told_and_does_not_rank(self):
        a = self.process("Vérifier un solveur", (20, 5), 2, runs_per_year=10)[0]
        self.process("Livrer une version", (20, 5), 2, runs_per_year=10)
        self.assertEqual(self.row("P-1")["priority"], self.row("P-2")["priority"])
        self.call("PATCH", "/processes/{}".format(a), {"lead_before": 25, "lead_target": 12, "lead_measured": 14})
        row = self.row("P-1")
        self.assertEqual({k: row["lead"][k] for k in ("before", "target", "real", "proof")}, {"before": 25, "target": 12, "real": 14, "proof": ""})
        self.assertEqual(row["priority"], self.row("P-2")["priority"])
        code = self.prove("lead", a, 25, 13)
        self.assertEqual((self.row("P-1")["lead"]["real"], self.row("P-1")["lead"]["proof"]), (13, code))

    def test_the_gain_comes_back_beside_the_function(self):
        """What a person reads in the panel of Diamond is what Forge says: one calculation."""
        self.branch()
        self.make(self.f2, runs_per_year=10, lead_before=25)
        self.call("PUT", "/settings", {"hourly_rate": 100})
        m = self.model()
        act = next(a for a in m["activities"] if a["name"] == "Lancer les cas")
        self.call("PATCH", "/activities/{}".format(act["id"]), {"hours_before": 12, "hours_after": 4, "hours_measured": 5})
        code = self.prove("activity", act["id"], 12, 6)
        facts = self.call("GET", "/diamond")["functions"]
        branch, step, activity = (facts[str(f)]["fact"] for f in (self.f2, self.f3, self.f4))
        self.assertEqual((activity["hours"]["saved"], activity["hours"]["real"], activity["hours"]["saved_measured"], activity["proof"]), (8, 6, 6, [code]))  # a proof wins over a typed figure
        self.assertEqual((step["year"]["freed"], step["year"]["proven"], step["money"]["time"], step["money"]["proven"]), (80, 60, 8000, 6000))
        self.assertEqual((branch["year"]["freed"], branch["year"]["proven"], branch["money"]["net"], branch["money"]["proven"], branch["lead"]["before"]), (80, 60, 8000, 6000, 25))
        self.assertEqual({k: branch[k] for k in ("year", "money", "hours")}, {k: self.row("P-1")[k] for k in ("year", "money", "hours")})
        self.assertIn("hours", branch["missing"])  # two activities out of three still have no hours


class RankTest(BranchCase):
    def test_what_it_brings_for_the_effort_it_asks(self):
        self.call("PUT", "/settings", {"hourly_rate": 100})
        self.process("Beaucoup pour peu", (20, 5), 1, runs_per_year=10)
        self.process("Autant pour plus d'effort", (20, 5), 4, runs_per_year=10)
        self.process("Presque rien", (2, 1), 2, runs_per_year=10)
        rows = self.branches()["rows"]
        self.assertEqual([r["code"] for r in rows], ["P-1", "P-2", "P-3"])
        self.assertEqual([round(r["value"] / r["effort"], 1) for r in rows], [r["priority"] for r in rows])

    def test_a_branch_without_figures_is_not_the_last_one(self):
        self.process("Connue", (20, 5), 2, runs_per_year=10)
        self.process("Inconnue")
        self.add("processes", name="Vide")
        row = self.row("P-2")
        self.assertEqual((row["priority"], row["year"]["freed"], row["money"]["net"], row["hours"]["before"]), (None, None, None, None))
        self.assertEqual(row["missing"], ["runs", "hours", "effort"])
        self.assertEqual(self.row("P-3")["missing"], ["steps"])
        self.assertEqual(self.row("P-1")["missing"], ["rate"])  # the hours are there: a rate would turn them into money
        self.call("PATCH", "/steps/{}".format(self.model()["steps"][1]["id"]), {"effort": 3})  # an effort alone says nothing of what it brings
        self.assertIsNone(self.row("P-2")["priority"])

    def test_a_tool_without_a_price_is_said(self):
        _p, _s, a = self.process("Connue", (20, 5), 2, runs_per_year=10, hourly_rate=100)
        self.tool("Un outil sans prix", a)
        self.assertEqual(self.row("P-1")["missing"], ["prices"])
        self.assertEqual([(t["code"], t["annual"], t["share"]) for t in self.branches()["tools"]], [("O-1", None, None)])

    def test_what_is_in_diamond_only_is_shown_and_not_ranked(self):
        self.branch()
        other = self.function("Livrer une version", self.f1)
        self.assertEqual([(r["at"], r["code"], r["name"], r["priority"]) for r in self.branches()["rows"]], [
            ("diamond", "F2", "Vérifier un solveur", None), ("diamond", "F7", "Livrer une version", None)])
        self.make(self.f2)
        self.assertEqual([(r["at"], r["code"]) for r in self.branches()["rows"]], [("site", "P-1"), ("diamond", "F7")])
        self.call("POST", "/processes/{}/archive".format(self.model()["processes"][0]["id"]))
        self.assertEqual([r["code"] for r in self.branches()["rows"]], ["F2", "F7"])  # its version is gone: it waits again
        self.diamond("/functions/{}/archive".format(other), {})
        self.assertEqual([r["code"] for r in self.branches()["rows"]], ["F2"])

    def test_every_kind_of_work_is_there_even_with_nothing_in_it(self):
        """JP: « une compagnie de logiciel doit supporter ses produits existants, régler les change management, les améliorer, créer […], innover »."""
        self.process("Répondre aux clients", (4, 2), 1, runs_per_year=100, nature="support")
        self.process("Corriger une version", (10, 4), 1, runs_per_year=10, nature="support")
        self.process("Accepter un changement", nature="change")
        natures = {n["key"]: n for n in self.branches()["natures"]}
        self.assertEqual(list(natures), [k for k in L.NATURES if k] + [""])
        self.assertEqual({k: natures["support"][k] for k in ("count", "today", "freed", "blind")}, {"count": 2, "today": 500, "freed": 260, "blind": 0})
        self.assertEqual({k: natures["change"][k] for k in ("count", "today", "freed", "blind")}, {"count": 1, "today": None, "freed": None, "blind": 1})
        self.assertEqual((natures["create"]["count"], natures["create"]["today"]), (0, None))

    def test_innovation_is_judged_apart(self):
        self.call("PUT", "/settings", {"hourly_rate": 100})
        self.process("Répondre aux clients", (4, 2), 1, runs_per_year=100, nature="support")
        self.process("Essayer une autre physique", (30, 10), 1, runs_per_year=50, nature="innovate")
        pilot = self.add("pilots", name="Une petite équipe à part", mode="disruptive", hypothesis="Trois personnes livrent-elles un produit ?", budget=20000, end_date="2027-06-30", separate_team=True)
        self.add("criteria", pilot_id=pilot, name="Un client l'utilise", target=1, direction="up", measured=1)
        self.add("criteria", pilot_id=pilot, name="Semaines avant le premier essai", target=6, direction="down")
        self.add("pilots", name="Un pilote ordinaire", mode="sustaining")
        d = self.branches()
        self.assertEqual([(r["code"], r["priority"] is None) for r in d["rows"]], [("P-1", False), ("P-2", True)])  # worth ten times more, and not ranked
        self.assertEqual(d["apart"]["branches"], ["P-2"])
        self.assertEqual([(p["code"], p["question"], p["budget"], p["end"], p["met"], p["criteria"]) for p in d["apart"]["pilots"]], [
            ("PP-1", "Trois personnes livrent-elles un produit ?", 20000, "2027-06-30", 1, 2)])


class ToolTest(BranchCase):
    def trial(self, name="Agent"):
        return next(t["trial"] for t in self.branches()["tools"] if t["name"] == name)

    def test_only_a_new_tool_that_costs_something_asks_for_a_decision(self):
        _p, _s, a = self.process("Vérifier", (20, 5), 2, runs_per_year=10)
        self.tool("Déjà là", a, today=True, annual_cost=900)
        self.tool("Gratuit", a, annual_cost=0, setup_cost=0)
        self.tool("Abandonné", a, annual_cost=5000, status="dropped")
        self.tool("Cher", a, annual_cost=500, setup_cost=3000)
        self.tool("Moins cher", a, annual_cost=600)
        self.tool("Une idée sans usage ni prix")
        self.assertEqual([t["name"] for t in self.branches()["tools"]], ["Cher", "Moins cher"])

    def test_what_proves_that_it_is_worth_its_price(self):
        p, s, a = self.process("Vérifier", (20, 5), 2, runs_per_year=10)
        self.tool("Agent", a, kind="agent", annual_cost=1200)
        self.assertEqual(self.trial(), {"state": "none", "code": "", "page": "pilots"})
        pilot = self.add("pilots", name="Essai sur un cas", step_id=s)
        self.assertEqual(self.trial(), {"state": "planned", "code": "PP-1", "page": "pilots"})
        for change, state in (({"stage": "running"}, "running"), ({"stage": "done", "decision": "stop"}, "stopped"), ({"decision": "extend"}, "extended")):
            self.call("PATCH", "/pilots/{}".format(pilot), change)
            self.assertEqual(self.trial()["state"], state, change)
        code = self.prove("activity", a, 20, 5)
        self.assertEqual(self.trial(), {"state": "proven", "code": code, "page": "measures"})  # a figure of Testing wins over a decision
        self.assertEqual(set(L.TRIALS), {"proven", "extended", "running", "planned", "stopped", "none"})
        self.assertTrue(p)

    def test_a_measure_below_its_promise_is_no_proof(self):
        _p, _s, a = self.process("Vérifier", (20, 5), 2, runs_per_year=10)
        self.tool("Agent", a, kind="agent", annual_cost=1200)
        self.prove("activity", a, 20, 19)  # one hour instead of fifteen
        self.assertEqual(self.trial()["state"], "none")


class ElsewhereTest(BranchCase):
    def company(self):
        self.branch()
        self.brick("Agent de vérification", self.f4, kind="to_define", status="evaluating")
        self.diamond("/risks", {"title": "Une erreur passe", "function_id": self.f4, "probability": 3, "impact": 4})
        self.diamond("/dfmea/rows", {"function_id": self.f4, "failure_mode": "Un cas est oublié", "severity": 7})
        self.make(self.f2, nature="support", runs_per_year=10)
        self.waiting = self.function("Livrer une version", self.f1)

    def test_the_spreadsheet(self):
        self.company()
        status, text = self.admin("GET", self.base + "/export/branches.csv")
        self.assertEqual(status, 200)
        head, first, second = csv.reader(io.StringIO(text), delimiter=";")
        self.assertEqual({len(head)}, {len(first), len(second)})
        first, second = dict(zip(head, first)), dict(zip(head, second))
        self.assertEqual({k: first[k] for k in ("Rang", "Branche", "Où", "Nature du travail", "Fois par an", "Argent par an, outils payés", "Priorité")}, {
            "Rang": "", "Branche": "P-1", "Où": "Forge", "Nature du travail": "Soutenir les produits existants", "Fois par an": "10", "Argent par an, outils payés": "", "Priorité": ""})
        self.assertEqual(first["À noter"], "les heures, l'effort, le prix d'un outil")
        self.assertEqual({v for k, v in second.items() if k not in ("Branche", "Nom", "Où")}, {""})
        self.assertEqual((second["Branche"], second["Nom"], second["Où"]), ("F7", "Livrer une version", "Diamond"))

    def test_the_advice(self):
        self.company()
        self.process("Livrer autrement", (10, 2), 2, runs_per_year=5)
        said = lambda: [a for a in self.model()["advice"] if a["page"] == "branches"]  # noqa: E731
        words = json.dumps(said(), ensure_ascii=False)
        self.assertIn("P-2 : quelle nature de travail ?", words)
        self.assertIn("F7 : dans Diamond seulement.", words)
        self.assertNotIn("outil payant sans aucun essai", words)
        tool = self.model()["tools"][0]["id"]
        self.call("PATCH", "/tools/{}".format(tool), {"annual_cost": 500})
        self.assertIn("O-1 : outil payant sans aucun essai.", json.dumps(said(), ensure_ascii=False))
        self.add("pilots", name="Essai sur un cas", process_id=self.model()["processes"][0]["id"])
        self.assertNotIn("outil payant sans aucun essai", json.dumps(said(), ensure_ascii=False))

    def test_what_the_assistant_reads(self):
        self.company()
        with db.connect() as conn:
            seen = hooks.bot_summary(conn, self.pid, self.key, lambda path, code="", note="": "{}@{}".format(path, code))
        self.assertEqual([(b["code"], b["kind_of_work"], b["priority"], b["money_a_year"]) for b in seen["branches"]], [("P-1", "Soutenir les produits existants", None, None)])
        self.assertEqual(seen["branches"][0]["still_to_note"], ["les heures", "l'effort", "le prix d'un outil"])
        self.assertEqual([(f["code"], f["url"]) for f in seen["only_in_diamond"]], [("F7", "#/diamond/{}/ftree@F7".format(self.key))])

    def links(self, pid):
        """Everything that ties the two modules in a Space, in words: no id."""
        status, m = self.admin("GET", "/api/headframe/p/{}".format(pid))
        self.assertEqual(status, 200)
        return {key: [(r.get("name") or r.get("title") or r["failure_mode"], [d["code"] for d in r["diamond"]]) for r in m[key]] for key in ("processes", "steps", "activities", "tools", "risks", "fmea")}

    def windy(self):
        """A challenge with a fact, a question and answers of every kind; then what it says, in words (D-F-039)."""
        here = self.model()
        tool = here["tools"][0]["id"]
        made = self.add("challenges", title="On nous double", force=4, horizon="now", family="rivals", story="Trois personnes.", if_nothing="On perd.", opening="On livre avant.",
                        processes=[here["processes"][0]["id"]], steps=[here["steps"][0]["id"]], tools=[tool], pilots=[self.add("pilots", name="Un cas")], trainings=[self.add("trainings", title="Juger")])
        self.add("facts", challenge_id=made, text="Un concurrent livre chaque semaine.", level="read", source="Sa page", url="https://example.org/a", seen_on="2026-12-01")
        self.add("facts", challenge_id=made, question="Qui est parti ?")
        return self.winds(self.pid)

    def winds(self, pid):
        m = self.admin("GET", "/api/headframe/p/{}".format(pid))[1]
        names = {key: {r["id"]: r.get("name") or r.get("title") for r in m[key]} for key in ("processes", "steps", "pilots", "tools", "trainings")}
        return [[{k: c[k] for k in ("code", "title", "force", "horizon", "family", "story", "if_nothing", "opening")}, {key: [names[key][i] for i in c[key]] for key in names},
                 [[f[k] for k in ("text", "question", "level", "source", "url", "seen_on")] for f in m["facts"] if f["challenge_id"] == c["id"]]] for c in m["challenges"]]

    def copied(self, key, *parts):
        status, answer = self.admin("POST", "/api/admin/spacecopy", {"key": key, "name": "Copie", "parts": {p: self.key for p in parts}})
        self.assertEqual(status, 200, answer)
        return answer

    def test_a_copy_of_the_space_keeps_the_links(self):
        self.company()
        before = self.links(self.pid)
        self.assertEqual([[code for _name, code in before[key]] for key in ("processes", "tools", "risks", "fmea")], [[["F2"]], [["CB-1"]], [["R-1"]], [["F4"]]])
        winds = self.windy()
        self.assertEqual(([len(v) for v in winds[0][1].values()], len(winds[0][2])), ([1] * 5, 2))
        made = self.copied(self.key + "B", *spacecopy.PARTS)
        self.assertEqual(made["lost_links"], 0)
        self.assertEqual(self.links(made["project"]["id"]), before)
        self.assertEqual(self.winds(made["project"]["id"]), winds)
        other = self.rows("SELECT COUNT(*) AS n FROM headframe_functions l JOIN diamond_functions f ON f.id = l.function_id WHERE l.project_id = ? AND f.project_id != ?", made["project"]["id"], made["project"]["id"])
        self.assertEqual(other[0]["n"], 0)  # the links of a copy stay inside the copy
        self.assertEqual(self.links(self.pid), before)

    def test_a_copy_of_forge_alone_forgets_where_it_comes_from(self):
        self.company()
        winds = self.windy()
        made = self.copied(self.key + "B", "headframe", "testing")
        self.assertEqual(self.winds(made["project"]["id"]), winds)  # the challenges belong to Forge: they follow it
        after = self.links(made["project"]["id"])
        self.assertEqual({key: [name for name, _code in rows] for key, rows in after.items()}, {key: [name for name, _code in rows] for key, rows in self.links(self.pid).items()})
        self.assertEqual({tuple(code) for rows in after.values() for _name, code in rows}, {()})
        self.assertEqual(self.rows("SELECT COUNT(*) AS n FROM headframe_functions WHERE project_id = ?", made["project"]["id"])[0]["n"], 0)

    def test_a_copy_of_diamond_alone_can_start_its_own_site(self):
        self.company()
        made = self.copied(self.key + "B", "diamond")
        base = "/api/headframe/p/{}/diamond".format(made["project"]["id"])
        self.assertEqual(self.admin("GET", base)[1]["functions"], {})
        fid = self.rows("SELECT id FROM diamond_functions WHERE project_id = ? AND number = 2", made["project"]["id"])[0]["id"]
        self.assertEqual(self.admin("POST", "{}/{}".format(base, fid), {})[1]["added"]["processes"], 1)

    def test_a_deleted_space_comes_back_with_its_links(self):
        self.company()
        before, winds = self.links(self.pid), self.windy()
        with db.connect() as conn:
            conn.execute("UPDATE projects SET is_archived = 1 WHERE id = ?", (self.pid,))
        status, answer = self.admin("POST", "/api/admin/projects/{}/delete".format(self.pid), {"confirm_key": self.key})
        self.assertEqual(status, 200, answer)
        self.assertEqual(self.rows("SELECT COUNT(*) AS n FROM headframe_functions WHERE project_id = ?", self.pid)[0]["n"], 0)
        stored = next(b["name"] for b in self.admin("GET", "/api/admin/backups")[1]["backups"] if self.key in b["name"])
        status, answer = self.admin("POST", "/api/admin/backups/{}/restore".format(stored))
        self.assertEqual(status, 200, answer)
        self.assertEqual(self.links(answer["project"]["id"]), before)
        self.assertEqual(self.winds(answer["project"]["id"]), winds)

    def raw(self, method, path, data=None):
        request = urllib.request.Request(self.admin.base + path, method=method, data=data, headers={
            "Content-Type": "application/octet-stream", "X-Filename": "paquet.zip", "X-Requested-With": "fetch", "X-CSRF-Token": self.admin.csrf, "Origin": self.admin.base})
        with self.admin.opener.open(request) as resp:
            return resp.read()

    def test_a_package_carries_the_links_to_another_installation(self):
        def ask(method, path, body=None):
            status, answer = self.admin(method, path, body)
            self.assertEqual(status, 200, answer)
            return answer
        self.company()
        before, winds = self.links(self.pid), self.windy()
        made = ask("POST", "/api/data/export", {"spaces": [self.key], "passphrase": ""})
        token = json.loads(self.raw("POST", "/api/data/upload", self.raw("GET", "/api/data/export/" + made["token"])))["token"]
        for step in ask("POST", "/api/data/open", {"token": token, "passphrase": ""})["steps"]:
            path = "/api/data/review/{}/{}".format(token, step["n"])
            ask("GET", path)
            space = step["id"] == "space-" + self.key
            ask("POST", path, {"decision": "approve", "options": {"action": "new", "key": self.key + "C", "types": step["options"]["types"]} if space else {"action": "skip"}})
        done = ask("POST", "/api/data/apply/" + token)["spaces"]
        self.assertEqual([(s["key"], s["lost_links"]) for s in done], [(self.key + "C", 0)])
        pid = self.rows("SELECT id FROM projects WHERE key = ?", self.key + "C")[0]["id"]
        self.assertEqual(self.winds(pid), winds)
        self.assertEqual(self.links(pid), before)


if __name__ == "__main__":
    import unittest
    unittest.main()
