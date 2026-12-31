"""Diamond inside Dynamite Framework (0.4.0, D-F-032): the module came back from DynamiteAgile 0.60.147 as it was -- its own tests
are the test_diamond_*.py files. Here, what is new around it: its codes beside those of Headframe, the package of the AI with
both modules, a Space of DynamiteAgile that comes in with its Diamond, a copy that takes the bricks, the sheets and their files,
the skills of the plan, the search and Bob, and an installation of 0.3.2 that receives it.

    python -m unittest tests.test_diamond_here -v
"""
import base64
import io
import json
import sys
import unittest
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from core import db, modules, startup  # noqa: E402
from core.config import load_config  # noqa: E402
from modules.training import quizzes  # noqa: E402
from tests.diamond_data import lamp, package, rover  # noqa: E402
from tests.server import ServerCase  # noqa: E402
from tests.test_space_roundtrip import fingerprint  # noqa: E402
from tools.api_client import ApiFailure, Client  # noqa: E402

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
PDF = b"%PDF-1.4\n1 0 obj << >> endobj\ntrailer << >>\n%%EOF\n"


def pack(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for name, data in files.items():
            z.writestr(name, data if isinstance(data, (bytes, str)) else json.dumps(data, ensure_ascii=False))
    return out.getvalue()


class DiamondHereTest(ServerCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.c = Client("http://127.0.0.1:{}".format(cls.port))
        cls.c.login("admin", "admin")
        cls.pid = rover()
        cls.base = "/api/diamond/p/{}".format(cls.pid)

    def rows(self, sql, args=()):
        with db.connect() as conn:
            return [dict(r) for r in conn.execute(sql, args)]

    def test_01_the_module_stands_after_goldmine(self):
        keys = [m["key"] for m in modules.nav_manifest()]
        self.assertEqual(keys[keys.index("goldmine") + 1], "diamond")
        diamond = next(m for m in modules.nav_manifest() if m["key"] == "diamond")
        self.assertEqual(diamond["requires"], ["agile", "tools"])
        for url in diamond["scripts"] + diamond["styles"]:
            self.assertTrue((BASE_DIR / "static" / url.lstrip("/")).is_file(), url)
        js = (BASE_DIR / "static/js/diamond/diamond.js").read_text("utf-8")
        for page in ("story", "ftree", "fstructure", "concepts", "csheets", "ideation", "pugh", "kt", "competencies", "prisk", "dfmea", "chars",
                     "process", "pfmea", "cplans", "prio", "costs", "nuggets", "dexport"):
            self.assertIn('["{}"'.format(page), js, page)

    def test_02_one_code_two_modules(self):
        """R-1 may name a process risk of Headframe and a project risk of Diamond: each is reached, from both sides."""
        step = self.c.post("/api/headframe/p/{}/processes".format(self.pid), {"name": "Monter le Rover"})["created"]
        self.c.post("/api/headframe/p/{}/risks".format(self.pid), {"title": "Risque de processus", "process_id": step, "probability": 2, "impact": 2})
        code = lambda q: self.c.get("/api/xref?space=ROVER&code=" + q)  # noqa: E731
        self.assertEqual(code("R-1")["href"], "#/headframe/ROVER/risks")
        self.assertEqual(code("diamond:R-1")["href"], "#/diamond/ROVER/prisk")
        self.assertEqual(code("R-1&from=diamond")["href"], "#/diamond/ROVER/prisk")
        self.assertEqual(code("headframe:R-1&from=diamond")["href"], "#/headframe/ROVER/risks")
        self.assertEqual(code("F1")["href"], "#/diamond/ROVER/ftree")  # a code of one module only keeps its plain form
        self.assertEqual(code("CB-1")["href"], "#/diamond/ROVER/concepts")

    def test_03_the_package_of_the_ai_carries_both(self):
        data = self.c.raw_get("/api/aipack/ROVER/export.zip")[2]
        names = zipfile.ZipFile(io.BytesIO(data)).namelist()
        for name in ("data/processes.json", "data/risks.json", "data/functions.json", "data/project_risks.json", "data/dfmea.json", "data/sheets.json"):
            self.assertIn(name, names)
        back = self.c.upload("/api/aipack/ROVER/import", data, "application/zip", "r.zip")  # unchanged: nothing to do
        self.assertEqual((back["counts"]["new"], back["counts"]["update"], back["counts"]["refused"]), (0, 0, 0), [e for e in back["entries"] if e["kind"] != "same"][:5])
        self.assertGreater(back["counts"]["same"], 200)
        answer = pack({"data/project_risks.json": [{"code": "+R1", "title": "Pièce retirée du catalogue", "category": "technique", "phase": "C",
                                                    "probability": 3, "impact": 3, "function": "F2"}],
                       "data/risks.json": [{"code": "+R9", "title": "Relecture sautée", "process": "P-1", "probability": 3, "impact": 4}],
                       "CB-4.1_croquis.png": PNG})
        view = self.c.upload("/api/aipack/ROVER/import", answer, "application/zip", "a.zip")
        self.assertEqual(view["counts"]["refused"], 0, view["entries"])
        self.assertEqual(len(view["sheets"]), 1)
        self.c.upload("/api/aipack/ROVER/import?mode=apply", answer, "application/zip", "a.zip")
        self.assertEqual(len(self.rows("SELECT id FROM diamond_risks WHERE project_id = ? AND title = 'Pièce retirée du catalogue'", (self.pid,))), 1)
        self.assertEqual(len(self.rows("SELECT id FROM headframe_risks WHERE project_id = ? AND title = 'Relecture sautée'", (self.pid,))), 1)
        self.assertFalse(self.rows("SELECT id FROM headframe_risks WHERE title = 'Pièce retirée du catalogue'"))

    def test_04_a_tree_built_from_an_empty_diamond(self):
        """0.60.145 (D-O-158): the first function without a parent becomes the primary, so the structure takes its functions."""
        pid = self.space("VIDE")
        answer = pack({"data/functions.json": [{"code": "+F1", "text": "Rouler seul"}, {"code": "+F2", "text": "Être prêt à rouler", "parent": "+F1"},
                                               {"code": "+F3", "text": "Recevoir l'énergie", "parent": "+F2"}, {"code": "+F4", "text": "Une idée hors arbre"}],
                       "data/ports.json": [{"code": "+IO1", "label": "Charge", "side": "in", "kind": "energy"}],
                       "data/parts.json": [{"code": "+P1", "name": "Battery 2S", "kind": "bought", "functions": ["+F3"]}]})
        view = self.c.upload("/api/aipack/VIDE/import", answer, "application/zip", "r.zip")
        self.assertEqual(0, view["counts"]["refused"], [e for e in view["entries"] if e["kind"] == "refused"])
        self.c.upload("/api/aipack/VIDE/import?mode=apply", answer, "application/zip", "r.zip")
        self.assertEqual(["Rouler seul"], [r["text"] for r in self.rows("SELECT text FROM diamond_functions WHERE project_id = ? AND is_primary = 1", (pid,))])
        self.assertEqual(1, len(self.rows("SELECT id FROM diamond_parts WHERE project_id = ?", (pid,))))

    def test_05_a_space_of_dynamiteagile_comes_in(self):
        """Admin → Update → Données: the package of a DynamiteAgile site brings its Diamond, competencies included (their catalogue is
        the one of the platform: recognised by its codes, never written twice)."""
        catalogue = len(self.rows("SELECT id FROM diamond_competencies"))
        token = self.c.upload("/api/data/upload", package(), "application/zip", "rover.zip")["token"]
        state = self.c.post("/api/data/open", {"token": token, "passphrase": ""})
        for step in state["steps"]:
            url = "/api/data/review/{}/{}".format(token, step["n"])
            one = self.c.get(url)["step"]
            options = dict(one["options"], action="new", key="RVR", types=[k for k in one["counts"] if k != "core"]) if one["kind"] == "space" else None
            self.c.post(url, {"decision": "approve", "comment": "", "options": options})
        done = self.c.post("/api/data/apply/" + token, {})
        self.assertEqual((done["spaces"][0]["key"], done["spaces"][0]["lost_links"]), ("RVR", 0))
        there = "/api/diamond/p/{}".format(done["spaces"][0]["id"])
        for page, part, n in (("/functions", "functions", 39), ("/structure", "flows", 62), ("/dfmea", "rows", 41), ("/concepts", "concepts", 14),
                              ("/characteristics", "items", 21), ("/pfmea", "rows", 14), ("/costs", "nre", 9)):
            self.assertEqual(len(self.c.get(there + page)[part]), n, page)
        self.assertTrue(any(ln["ratings"] for ln in self.c.get(there + "/competencies")["lines"]))
        self.assertEqual(len(self.rows("SELECT id FROM diamond_competencies")), catalogue)

    def test_06_a_space_comes_back_whole(self):
        """0.60.127 (D-O-140): saved as .zip, deleted, restored under its own key -- with a sheet, its sketch and its PDF."""
        pid = lamp(self.c, "LAMPE")
        base = "/api/diamond/p/{}".format(pid)
        brick = next(c for c in self.c.get(base + "/concepts")["concepts"] if not c["frozen"])
        fig = self.c.upload(base + "/sheets/upload", PNG, "image/png", "f.png")["id"]
        pdf = self.c.upload(base + "/sheets/upload", PDF, "application/pdf", "f.pdf")["id"]
        self.c.post(base + "/concepts/{}/sheets".format(brick["id"]), {"title": "Aller-retour", "badge": "sans outil", "questions": "? essai",
                                                                      "figure_id": fig, "pdf_id": pdf})
        before = fingerprint("LAMPE")
        data = self.c.raw_get("/api/admin/projects/{}/backup.zip".format(pid))[2]
        with db.connect() as conn:
            conn.execute("UPDATE projects SET is_archived = 1 WHERE id = ?", (pid,))
        self.c.post("/api/admin/projects/{}/delete".format(pid), {"confirm_key": "LAMPE"})
        back = self.c.upload("/api/admin/restore", data, "application/zip", "lampe.zip")["project"]["id"]
        self.assertEqual(before, fingerprint("LAMPE"))
        sheet = next(s for s in self.c.get("/api/diamond/p/{}/sheets".format(back))["sheets"] if s["title"] == "Aller-retour")
        self.assertTrue(self.c.raw_get("/api/diamond/p/{}/sheets/{}/file?which=pdf".format(back, sheet["id"]))[2].startswith(b"%PDF"))

    def test_07_a_copy_takes_the_bricks_the_sheets_and_the_team(self):
        """« Copier un Space » of DynamiteAgile left the bricks, their sheets and the competencies behind."""
        made = self.c.post("/api/admin/projects/{}/copy".format(self.pid), {"key": "RVC", "name": "Copie", "parts": ["diamond"]})["project"]["id"]
        a, b = (self.c.get("/api/diamond/p/{}/concepts".format(i))["concepts"] for i in (self.pid, made))
        self.assertEqual([(c["code"], c["name"], len(c["function_ids"])) for c in a], [(c["code"], c["name"], len(c["function_ids"])) for c in b])
        self.assertFalse({c["id"] for c in a} & {c["id"] for c in b})
        sheets = [sorted(s["title"] for s in self.c.get("/api/diamond/p/{}/sheets".format(i))["sheets"]) for i in (self.pid, made)]
        self.assertEqual(*sheets)
        grid = [[(ln["code"], ln["ratings"]) for ln in self.c.get("/api/diamond/p/{}/competencies".format(i))["lines"]] for i in (self.pid, made)]
        self.assertEqual(*grid)

    def test_08_the_skills_of_the_plan(self):
        """The plan proposes the words of the Space, then Diamond's competencies with their picture."""
        plan = self.c.get("/api/exploration/p/{}/plan".format(self.pid))
        skills = (plan.get("lists") or plan.get("fields") or plan)["skills"]
        codes = [s["code"] for s in skills]
        self.assertIn("PCB", codes)
        self.assertTrue(next(s for s in skills if s["code"] == "PCB")["icon"])

    def test_09_search_and_bob_find_a_function(self):
        hits = self.c.get("/api/search?q=F2&types=function")["results"]
        self.assertTrue(any(h["title"].startswith("F2") for h in hits), hits[:3])
        token = self.c.post("/api/admin/bot/tokens", {"name": "Bob — test", "spaces": ["ROVER"]})["token"]
        import urllib.request
        ask = lambda path: json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(  # noqa: E731
            urllib.request.Request("http://127.0.0.1:{}{}".format(self.port, path), headers={"Authorization": "Bearer " + token})).read())
        summary = ask("/api/bot/v1/summary?space=ROVER")
        self.assertEqual(summary["diamond"]["figures"]["dfmea"], 41)
        self.assertTrue(any(p["url"].endswith("/#/diamond/ROVER/ftree") for p in ask("/api/bot/v1/pages?space=ROVER")["pages"]))

    def test_10_exports_without_forbidden_characters(self):
        pid = self.space("CTL")
        self.c.post("/api/diamond/p/{}/functions".format(pid), {"text": "Mesurer\x01 la distance\x08 au mur", "ftype": "usage"})
        from tests.test_xml_text import well_formed
        for fmt in ("xlsx", "docx", "pptx", "drawio"):
            status, _h, data = self.c.raw_get("/api/diamond/p/{}/export.{}".format(pid, fmt))
            self.assertEqual((status, well_formed(data, single=fmt == "drawio")), (200, []), fmt)

    def test_11_the_reports_carry_the_name_of_this_product(self):
        for fmt in ("xlsx", "docx", "pptx", "drawio"):
            data = self.c.raw_get("{}/export.{}".format(self.base, fmt))[2]
            texts = [data] if fmt == "drawio" else [z.read(n) for z in [zipfile.ZipFile(io.BytesIO(data))] for n in z.namelist() if n.endswith(".xml")]
            for old in ("DynamiteAgile", "Dynamite | Agile", "K0E9A9AAgile"):
                self.assertFalse([1 for t in texts if old.encode("utf-8") in t], (fmt, old))

    def test_12_joining_the_demo_opens_the_process_side(self):
        made = self.c.post("/api/admin/users", {"username": "nouvelle", "display_name": "Nouvelle"})
        person = Client("http://127.0.0.1:{}".format(self.port))
        person.login("nouvelle", made["temp_password"], new_password="Procede-2026!")
        demo = next(p["id"] for p in self.c.get("/api/me")["projects"] if p["key"] == "DEMO")
        with self.assertRaises(ApiFailure):
            person.get("/api/diamond/p/{}/process".format(demo))
        person.post("/api/help/headlamp/join", {})
        person.get("/api/diamond/p/{}/process".format(demo))


class UpgradeTest(unittest.TestCase):
    def test_an_installation_of_0_3_2_receives_diamond(self):
        """No table of Diamond, no topic, no competency page: the next start-up makes them, and touches nothing else."""
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            cfg = load_config(data)
            before = [m for m in modules.registered_migrations() if m[0] != "diamond"]
            schema = "\n".join(m["module"].SCHEMA for m in modules.MODULE_MANIFEST if m["module"] is not None and m["key"] != "diamond")
            from core import auth
            db.init_db(data / "a.db", schema, before)
            with db.connect() as conn:
                self.assertFalse(conn.execute("SELECT 1 FROM sqlite_master WHERE name LIKE 'diamond_%'").fetchone())
                auth.ensure_initial_admin(conn, data, dev_password="admin")
            db.init_db(data / "a.db", modules.registered_schema(), modules.registered_migrations())
            startup.run(data, cfg)
            startup.run(data, cfg)
            with db.connect() as conn:
                self.assertGreater(conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name LIKE 'diamond_%'").fetchone()[0], 30)
                topics = {r["code"]: r["quiz_md"] for r in conn.execute("SELECT code, quiz_md FROM training_topics WHERE code LIKE 'DM-%'")}
                pages = conn.execute("SELECT COUNT(*) FROM dynamite_pages WHERE title LIKE 'Compétence — %'").fetchone()[0]
                self.assertEqual(pages, conn.execute("SELECT COUNT(*) FROM diamond_competencies").fetchone()[0])
            self.assertEqual({c: quizzes.default(c) for c in ("DM-01", "DM-02", "DM-03", "DM-04", "DM-05")}, topics)


if __name__ == "__main__":
    unittest.main()
