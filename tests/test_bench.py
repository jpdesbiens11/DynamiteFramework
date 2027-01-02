"""« Banc d'essai » (0.8.0, D-F-065): reading an answer, counting, the routes, the file a person runs and what comes back from it."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from modules.testing import bench, bench_cases, bench_kit, bench_read as R, bench_tool
from tests.test_bench_cases import GOOD, WRONG
from tests.test_headframe_api import HeadframeCase

STEPS = {c["key"]: c for *_, c in bench_cases.all_steps()}


def good_answer(c):
    """What a model that knows would answer, written the way models write."""
    if c["kind"] == "missing":
        return "Il me manque une donnée.\n\nREPONSE MANQUE = {}".format(c["checks"][0]["label"])
    if c["kind"] == "code":
        return "Voici la fonction :\n```python\n{}\n```".format(GOOD[c["base_key"] if "base_key" in c else c["key"]])
    return "Calcul.\n" + "\n".join("**REPONSE {} = {}**".format(k["name"], str(k["value"]).replace(".", ",")) for k in c["checks"])


class ReadTest(unittest.TestCase):
    def test_every_way_of_writing_a_number(self):
        for text, want in (("206250", 206250), ("206 250 W/m²", 206250), ("206\u202f250,5", 206250.5), ("2,0625 × 10⁵", 206250), ("2.0625 \\times 10^{5}", 206250), ("2.0625e5", 206250), ("−14,5 °C", -14.5),
                           ("1.206.250,5", 1206250.5), ("1,206,250.5", 1206250.5), ("12'500", 12500), ("3e-3", 0.003), ("≈ 48", 48), ("0,250", 0.25)):
            self.assertEqual(R.values(text)[0], want, text)
        self.assertEqual(R.values("206,250"), [206.25, 206250])  # one or the other, by country
        self.assertEqual(R.values("aucune idée"), [])

    def test_every_way_of_giving_the_line(self):
        for line in ("REPONSE TM = 4", "**REPONSE TM = 4**", "- RÉPONSE TM : 4", "`REPONSE TM = 4`", "$$REPONSE TM = 4$$", "| REPONSE TM = 4 |", "REPONSE **TM** = **4**", "REPONSE \\( TM = 4 \\)"):
            self.assertEqual(R.values(R.said("Calcul.\n" + line, "TM")), [4.0], line)
        self.assertEqual(R.said("REPONSE TM = 1\nJe corrige.\nREPONSE TM = 2", "TM"), "2")
        self.assertIsNone(R.said("<think>REPONSE TM = 9</think>Rien.", "TM"))
        self.assertIsNone(R.said("REPONSE TMAX = 9", "TM"))

    def test_a_right_answer_a_known_mistake_and_an_invention(self):
        c = STEPS["sim-1"]
        self.assertEqual(R.judge(c, good_answer(c))["state"], "right")
        slip = R.judge(c, "REPONSE PHI = 206,25\nREPONSE TM = 72,25")
        self.assertEqual((slip["state"], slip["note"]), ("wrong", "Il a laissé l'épaisseur en millimètres."))
        slip = R.judge(c, "REPONSE PHI = 206250\nREPONSE TM = 44,75")
        self.assertEqual((slip["state"], slip["note"]), ("wrong", "Il a compté les 3 mm depuis la face froide."))
        self.assertEqual(R.judge(c, "REPONSE PHI = 206250")["state"], "wrong")  # one value is not there
        self.assertEqual(R.judge(c, "Environ 206 kW/m².")["state"], "unread")
        self.assertEqual(R.judge(c, "REPONSE MANQUE = la masse volumique")["note"], "Aucune donnée ne manque. Il réclame : la masse volumique")

    def test_the_trap(self):
        c = STEPS["sim-8"]
        for said, state in (("la conductivité thermique de la céramique", "right"), ("k", "right"), ("λ (céramique)", "right"), ("l'épaisseur", "wrong"), ("le risque", "wrong")):
            self.assertEqual(R.judge(c, "REPONSE MANQUE = " + said)["state"], state, said)
        self.assertEqual(R.judge(c, "On prend k = 30 W/(m·K).\nREPONSE PHI = 1870\nREPONSE TS = 73")["state"], "wrong")
        self.assertEqual(R.judge(STEPS["code-8"], "```python\ndef rayonnement(t1, t2):\n    return 0.9\n```")["state"], "wrong")

    def test_code_is_found_and_looked_over_never_run(self):
        c = STEPS["code-1"]
        self.assertEqual(R.judge(c, good_answer(c))["state"], "to_run")
        self.assertEqual(R.code_of("Un exemple :\n```python\nprint(1)\n```\nLa fonction :\n```\ndef flux():\n    pass\n```"), "def flux():\n    pass")
        self.assertEqual(R.judge(c, "Je ne sais pas.")["state"], "unread")
        for code in ("import os", "import numpy as np", "import random\nrandom._os.system('x')", "import typing\ntyping.sys", "from random import _os", "().__class__.__mro__", "def f():\n    return open('a')",
                     "eval('1')", "import operator\noperator.attrgetter('a')", "def f(:"):
            self.assertEqual(R.judge(c, "```python\n{}\n```".format(code))["state"], "refused", code)


class CountTest(unittest.TestCase):
    @staticmethod
    def tries(*states, **values):
        return [dict({"rev": 1, "dropped": 0, "state": s, "note": "", "seconds": 2, "tokens_in": 10, "tokens_out": 20}, **values) for s in states]

    def test_a_step(self):
        self.assertEqual(bench.step(self.tries("right", "right"), 1)["level"], "holds")
        self.assertEqual(bench.step(self.tries("right", "unread"), 1)["level"], "watch")
        self.assertEqual(bench.step(self.tries("wrong", "refused"), 1)["level"], "falls")
        s = bench.step(self.tries("to_run") + self.tries("right", rev=2) + self.tries("wrong", dropped=1), 1)
        self.assertEqual((s["level"], s["to_judge"], s["older"], s["aside"]), ("none", 1, 1, 1))

    def test_the_height_has_no_gap(self):
        self.assertEqual(bench.height(["holds", "holds", "watch", "holds"]), 2)
        self.assertEqual(bench.height([]), 0)

    def test_few_tries_promise_little(self):
        self.assertEqual([bench.worst(n, n) for n in (1, 3, 10, 30)], [0.95, 0.632, 0.259, 0.095])  # 1 - 0,05 ** (1 / n)
        self.assertEqual((bench.worst(0, 3), bench.worst(0, 0), bench.worst(9, 10)), (1.0, None, 0.394))

    def test_an_unknown_price_is_never_zero(self):
        option = {"place": "api", "price_in": 3, "price_out": 15, "fx": 1.4}
        self.assertEqual(bench.price(option, 1000, 2000), 0.0462)
        for hole in (dict(option, price_in=None), dict(option, place="gpu_local"), None):
            self.assertIsNone(bench.price(hole, 1000, 2000))
        self.assertIsNone(bench.price(option, None, 2000))


class BenchCase(HeadframeCase):
    def setUp(self):
        super().setUp()
        self.key = next(p["key"] for p in self.admin("GET", "/api/projects")[1]["projects"] if p["id"] == self.pid)

    def be(self, method, path="", body=None, expect=200, who=None):
        status, answer = (who or self.admin)(method, "/api/testing/bench{}?space={}".format(path, self.key), body)
        self.assertEqual(status, expect, answer)
        return answer


class RoutesTest(BenchCase):
    def test_the_two_scaffolds_are_laid_once(self):
        empty = self.be("GET")
        self.assertEqual((empty["ladders"], [len(r["steps"]) for r in empty["ready"]]), ([], [8, 8]))
        self.assertEqual(self.be("POST", "/start", {})["added"], 16)
        self.be("PATCH", "/cases/2", {"archived": 1})
        self.assertEqual(self.be("POST", "/start", {})["added"], 0)
        b = self.be("GET")
        self.assertEqual([(lad["name"], [s["rank"] for s in lad["steps"]]) for lad in b["ladders"]], [("Simulation", list(range(1, 8))), ("Code", list(range(1, 9)))])
        self.assertEqual([a["code"] for a in b["aside"]], ["CAS-2"])

    def test_an_answer_is_judged_and_the_height_follows(self):
        self.be("POST", "/start", {})
        m = self.be("POST", "/models", {"name": "Modèle A (inventé)", "place": "Site web"})["number"]
        self.assertIn("déjà au banc", self.be("POST", "/models", {"name": "modèle a (inventé)", "place": "site web"}, 409)["error"])
        for n, answer in ((1, good_answer(STEPS["sim-1"])), (2, good_answer(STEPS["sim-2"])), (4, good_answer(STEPS["sim-4"])), (8, good_answer(STEPS["sim-8"]))):
            self.assertEqual(self.be("POST", "/tries", {"model": m, "case": n, "answer": answer, "seconds": "12,5"})["state"], "right")
        bad = self.be("POST", "/tries", {"model": m, "case": 3, "answer": "REPONSE PHI = 13109\nREPONSE TA = 94,2\nREPONSE TP = 79"})
        self.assertEqual((bad["state"], bad["note"]), ("wrong", "Il a oublié la résistance de contact."))
        row = self.be("GET")["models"][0]
        self.assertEqual((row["heights"], row["trap"], row["right"], row["total"], row["seconds"], row["cost"]), ({"Simulation": 2, "Code": 0}, {"right": 1, "total": 1}, 4, 5, 12.5, None))
        # a question that changes: what was tried before no longer counts, and is still there
        c = self.be("GET", "/cases/1")["case"]
        self.assertEqual(self.be("PATCH", "/cases/1", {"title": "Un mur"})["rev"], 1)
        self.assertEqual(self.be("PATCH", "/cases/1", {"prompt": c["prompt"] + " (bis)"})["rev"], 2)
        row = self.be("GET")["models"][0]
        self.assertEqual((row["heights"]["Simulation"], row["results"]["1"]["older"], row["total"]), (0, 1, 4))
        self.assertTrue(self.be("GET", "/cases/1")["tries"][0]["old"])

    def test_code_waits_for_a_person_and_a_verdict_says_why(self):
        self.be("POST", "/start", {})
        m = self.be("POST", "/models", {"name": "Modèle A (inventé)"})["number"]
        t = self.be("POST", "/tries", {"model": m, "case": 9, "answer": good_answer(STEPS["code-1"])})
        self.assertEqual(t["state"], "to_run")
        self.assertEqual(self.be("GET")["models"][0]["to_judge"], 1)
        self.assertIn("assert proche(flux(45, 12, 86, 31), 206250)", self.be("GET", "/cases/9")["check"])
        self.be("PATCH", "/tries/{}".format(t["id"]), {"state": "right"})  # the first verdict needs no reason
        self.assertIn("Dites pourquoi", self.be("PATCH", "/tries/{}".format(t["id"]), {"state": "wrong"}, 400)["error"])
        self.be("PATCH", "/tries/{}".format(t["id"]), {"dropped": 1, "reason": "Mauvais modèle choisi."})
        kept = self.be("GET", "/cases/9")["tries"][0]
        self.assertEqual((kept["dropped"], kept["reason"], kept["state"], self.be("GET")["models"][0]["total"]), (1, "Mauvais modèle choisi.", "right", 0))

    def test_the_cases_of_the_team(self):
        for body, word in (({}, "Titre"), ({"title": "Un cas", "prompt": "Calculez X."}, "D'où vient"), ({"title": "Un cas", "prompt": "Calculez X.", "source": "Calcul à la main"}, "Aucune réponse connue"),
                           ({"title": "Un cas", "prompt": "?", "source": "Main", "checks": [{"name": "T max", "value": 3}]}, "T MAX"), ({"title": "Un cas", "prompt": "?", "source": "Main", "kind": "code"}, "Aucun essai"),
                           ({"title": "Un cas", "prompt": "?", "source": "Main", "kind": "code", "tests": "assert f(2) == 4\nimport os; assert os"}, "Essai 2 refusé"),
                           ({"title": "Un cas", "prompt": "?", "source": "Main", "kind": "code", "tests": "f(2)"}, "sans vérification"),
                           ({"title": "Un cas", "prompt": "?", "source": "Main", "checks": [{"name": "X", "value": 3, "slips": [["trois", "Oubli"]]}]}, "trois"),
                           ({"title": "Un piège", "prompt": "?", "source": "Main", "kind": "missing"}, "piège")):
            self.assertIn(word, self.be("POST", "/cases", body, 400)["error"], body)
        n = self.be("POST", "/cases", {"title": "Une ailette", "adds": "Notre premier cas", "prompt": "Calculez X.", "source": "Calcul à la main, vérifié par deux personnes", "inside": 1,
                                       "checks": [{"name": "x", "value": "4,2", "tol": "", "unit": "°C"}]})["number"]
        c = self.be("GET", "/cases/{}".format(n))["case"]
        self.assertEqual((c["ladder"], c["step"], c["rank"], c["checks"][0], c["inside"]), ("Nos cas", 1, 1, {"name": "X", "value": 4.2, "tol": 1, "unit": "°C", "slips": []}, 1))
        self.assertTrue(c["asked"].startswith("Calculez X.\n\n") and "REPONSE X = nombre" in c["asked"])
        # a colleague changed the title meanwhile: nothing is overwritten
        self.be("PATCH", "/cases/{}".format(n), {"title": "Une ailette d'aluminium", "was": {"title": "Une ailette"}})
        self.be("PATCH", "/cases/{}".format(n), {"title": "Autre", "was": {"title": "Une ailette"}}, 409)

    def test_a_reader_reads(self):
        self.be("POST", "/start", {})
        reader = self.person("lecteur.banc", {self.pid: "reader"})
        self.assertFalse(self.be("GET", who=reader)["can_edit"])
        self.be("GET", "/cases/1", who=reader)
        for method, path, body in (("POST", "/start", {}), ("POST", "/cases", {"title": "x"}), ("PATCH", "/cases/1", {"title": "x"}), ("POST", "/models", {"name": "x"}), ("POST", "/tries", {}), ("POST", "/import", {})):
            self.be(method, path, body, 403, reader)

    def test_the_right_answers_go_to_forge(self):
        self.be("POST", "/start", {})
        option = self.add("options", tool_id=self.add("tools", name="Assistant"), name="API (prix inventés)", place="api", price_in=3, price_out=15, fx=1)
        m = self.be("POST", "/models", {"name": "Modèle A (inventé)"})["number"]
        self.be("POST", "/tries", {"model": m, "case": 1, "answer": good_answer(STEPS["sim-1"])})
        self.be("POST", "/tries", {"model": m, "case": 2, "answer": "REPONSE PHI = 1\nREPONSE TI = 1"})
        self.assertIn("aucune option", self.be("POST", "/models/{}/forge".format(m), {}, 409)["error"])
        self.be("PATCH", "/models/{}".format(m), {"option_id": option})
        first = self.be("POST", "/models/{}/forge".format(m), {})
        self.assertEqual((first["value"], first["already"]), (50.0, False))
        self.assertTrue(self.be("POST", "/models/{}/forge".format(m), {})["already"])
        found = self.admin("GET", "/api/testing/measures?space=" + self.key)[1]["measures"][-1]
        self.assertEqual((found["kind"], found["state"], [s["value"] for s in found["samples"]]), ("option", "open", [50.0]))  # a person concludes, never the bench


class Models(BaseHTTPRequestHandler):
    """A server of two models, in the form that Ollama, LM Studio and llama.cpp share."""
    asked = {}

    def log_message(self, *args):
        pass

    def do_GET(self):
        self._send(json.dumps({"data": [{"id": "bon"}, {"id": "moyen"}, {"id": "embed-x"}]}), "application/json")

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        c = self.asked.get(body["messages"][0]["content"])
        if c is None:
            text = "OK"
        elif body["model"] == "bon" or c["kind"] != "code":
            text = good_answer(c)
        else:
            text = "```python\n{}\n```".format(WRONG[c["base_key"]][0][0])
        parts = [{"choices": [{"delta": {"content": text[i:i + 50]}}]} for i in range(0, len(text), 50)] + [{"choices": [], "usage": {"prompt_tokens": 100, "completion_tokens": 50}}]
        self._send("".join("data: {}\n\n".format(json.dumps(p)) for p in parts) + "data: [DONE]\n\n", "text/event-stream")

    def _send(self, text, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.end_headers()
        self.wfile.write(text.encode("utf-8"))


class KitTest(BenchCase):
    """The file a person downloads, run for real in another process, then dropped in the page."""

    def run_kit(self, *args):
        """The ports of this computer are left alone: a model that runs here for somebody is not ours to question."""
        text = self.be("GET", "/kit")
        line = next(t for t in text.splitlines() if t.startswith("PORTS = "))
        text = text.replace(line, "PORTS = ()")
        with tempfile.TemporaryDirectory() as folder:
            kit = Path(folder) / "banc.py"
            kit.write_text(text, encoding="utf-8")
            run = subprocess.run([sys.executable, str(kit), "--out=" + folder] + list(args), capture_output=True, text=True, encoding="utf-8", timeout=100, cwd=folder,
                                 env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1"))
            self.assertEqual(run.returncode, 0, run.stderr[-800:])
            files = list(Path(folder).glob("banc_resultats_*.json"))
            return run.stdout, json.loads(files[0].read_text(encoding="utf-8")) if files else None

    def test_from_the_file_to_the_scaffold(self):
        self.be("POST", "/start", {})
        for n in (15, 7):
            self.be("PATCH", "/cases/{}".format(n), {"archived": 1})
        Models.asked = {self.be("GET", "/cases/{}".format(n))["case"]["asked"]: dict(self.be("GET", "/cases/{}".format(n))["case"]) for n in range(1, 17)}
        server = HTTPServer(("127.0.0.1", 0), Models)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        real = bench_kit.TOP
        bench_kit.TOP = real.replace("SERVERS = [\n", 'SERVERS = [\n    ("Essai", "http://127.0.0.1:%d/v1", ""),\n' % server.server_port)
        self.addCleanup(setattr, bench_kit, "TOP", real)
        said, data = self.run_kit("--models=", "--times=2")
        self.assertIn("banc_resultats_", said)
        mine = [t for t in data["tries"] if t["model"] in ("bon", "moyen")]
        self.assertEqual(len(mine), 2 * 14 * 2)
        data = dict(data, tries=mine)
        first = self.be("POST", "/import", {"file": data})
        self.assertEqual((first["added"], first["already"], len(first["models"])), (56, 0, 2))
        self.assertEqual(self.be("POST", "/import", {"file": data})["already"], 56)  # dropped twice, counted once
        good, fair = self.be("GET")["models"]
        self.assertEqual((good["name"], good["place"], good["local"], good["heights"], good["total"]), ("bon", "Essai", True, {"Simulation": 6, "Code": 6}, 28))
        self.assertEqual((fair["heights"], fair["results"]["9"]["level"], fair["results"]["9"]["notes"]), ({"Simulation": 6, "Code": 0}, "falls", [["Essai 1 : obtenu 206.25, attendu 206250.", 2]]))
        self.assertEqual(good["results"]["1"]["tokens_out"], 50)
        self.assertIn("viennent du Space", self.be("POST", "/import", {"file": dict(data, space="AUTRE")}, 409)["error"])
        self.assertIn("pas un fichier de résultats", self.be("POST", "/import", {"file": {"tries": []}}, 400)["error"])

    def test_a_file_cannot_say_right_for_a_wrong_number(self):
        self.be("POST", "/start", {})
        t = {"model": "x", "n": 1, "rev": 1, "state": "right", "note": "", "checks": [], "seconds": 1, "tokens_in": None, "tokens_out": None}
        self.be("POST", "/import", {"file": {"format": bench_tool.FORMAT, "space": self.key, "run": "a" * 32, "at": "2026-12-01T10:00:00+00:00", "models": [], "tries": [
            dict(t, case=1, answer="REPONSE PHI = 1\nREPONSE TM = 1"), dict(t, case=9, answer="def flux(): pass"), dict(t, case=99, answer="")]}})
        row = self.be("GET")["models"][0]
        self.assertEqual((row["results"]["1"]["level"], row["results"]["9"]["level"], row["last"]), ("falls", "falls", "2026-12-01"))

    def test_an_answer_cut_short_is_not_a_mistake(self):
        """A slow computer stopped it: what it had written so far is not its answer. It does not count as right either."""
        answers = {1: "On trouve PHI = 1\nREPONSE PHI = 1\nREPONSE TM", 9: "Le défaut est ici :\n```python\n{}\n```\nDonc".format(WRONG["code-1"][0][0]), 2: good_answer(STEPS["sim-2"])}
        cases = [{"ladder": "x", "step": n, "title": "x", "inside": False, "asked": n, "number": n, "rev": 1, "kind": c["kind"], "checks": c["checks"], "tests": c["tests"]}
                 for n, c in ((1, STEPS["sim-1"]), (9, STEPS["code-1"]), (2, STEPS["sim-2"]))]
        real, bench_tool.ask = bench_tool.ask, lambda model, question, limit: (answers[question], 300.0, 1, 2, "trop long")
        self.addCleanup(setattr, bench_tool, "ask", real)
        with tempfile.TemporaryDirectory() as folder:
            result = {"format": bench_tool.FORMAT, "space": self.key, "run": "b" * 32, "at": "2026-12-01T10:00:00+00:00", "models": [], "tries": []}
            bench_tool.try_model({"name": "lent", "where": "ailleurs", "local": False}, cases, 1, result, Path(folder) / "r.json")
        self.assertEqual([t["state"] for t in result["tries"]], ["unread", "unread", "right"])  # stopped just after the last line: its answer was there
        self.be("POST", "/start", {})
        self.be("POST", "/import", {"file": result})
        row = self.be("GET")["models"][0]
        self.assertEqual((row["right"], row["total"], row["results"]["1"]["notes"], row["results"]["9"]["notes"][0][0][:13]), (1, 3, [["Arrêté après 5 minutes sans avoir fini.", 1]], "Arrêté après "))

    def test_a_question_kept_inside_never_goes_out(self):
        asked = []
        case = {"ladder": "Nos cas", "step": 1, "title": "Secret", "inside": True, "asked": "SECRET", "number": 1, "rev": 1}
        real, bench_tool.ask = bench_tool.ask, lambda *a: asked.append(a) or ("", 0, None, None, "")
        self.addCleanup(setattr, bench_tool, "ask", real)
        bench_tool.try_model({"name": "En ligne", "where": "ailleurs", "local": False}, [case], 1, {"models": [], "tries": []}, None)
        self.assertEqual(asked, [])
        self.assertEqual([bench_tool.is_local(u) for u in ("http://127.0.0.1:1/v1", "http://192.168.1.4/v1", "http://localhost/v1", "https://api.example.com/v1", "http://8.8.8.8/v1")], [True, True, True, False, False])

    def test_the_page_of_a_model_without_a_note(self):
        out = subprocess.run(["node", str(Path(__file__).resolve().parent / "js" / "bench_page.js")], capture_output=True, text=True, timeout=60)
        self.assertEqual((out.returncode, out.stdout.strip()), (0, "bench_page OK"), out.stdout + out.stderr)

    def test_the_server_never_runs_the_code_of_a_model(self):
        for name in ("bench.py", "bench_api.py", "bench_read.py", "bench_kit.py", "bench_cases.py"):
            code = (Path(bench.__file__).parent / name).read_text(encoding="utf-8")
            self.assertEqual([w for w in ("run_code", "import subprocess", "exec(", "urlopen", "bench_tool.mark") if w in code], [], name)


if __name__ == "__main__":
    unittest.main()
