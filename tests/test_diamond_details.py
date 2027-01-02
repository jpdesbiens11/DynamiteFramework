"""Diamond, small things that gave a false or silent answer (0.7.6): a dimension rounded after one limit changed, an export that forgot
functions, a total without a price, a file refused without its reason."""
import csv
import io
import json
import re
import shutil
import sqlite3
import subprocess
import unittest
import urllib.request
import xml.dom.minidom
import zipfile
from unittest import mock

from core import db, pdf_doc, starter_diamond
from core.errors import ApiError
from modules.diamond import bot, char_export, char_spec, concept_cards, concept_sheet_render, costs_budget, costs_import, costs_prompt, rt
from modules.diamond import pdf_doc as diamond_pdf
from tests.diamond_data import LAMPE
from tests.server import BASE_DIR, ServerCase


class Values(unittest.TestCase):
    def test_a_limit_changed_alone_keeps_the_decimals_of_the_others(self):
        now = {"nominal": 2.05, "lsl": 1.8, "usl": 2.3, "decimals": 2, "unit": "mm"}
        self.assertEqual(char_spec.spec(dict(now, **char_spec.limits({"usl": "2,4"}, now))), "2,05 +0,35 / −0,25 mm")
        self.assertEqual(char_spec.spec(dict(now, **char_spec.limits({"tol": "0,3"}, now))), "2,05 ± 0,30 mm")
        every = char_spec.limits({"nominal": "2", "lsl": "1", "usl": "3"}, now)  # all typed again: the decimals are those typed
        self.assertEqual(every["decimals"], 0)

    def test_a_cpk_of_a_few_values_says_so(self):
        c = {"control": "spc", "cpk_text": "11,09", "cpk": 11.09, "n": 2, "short": True}
        self.assertEqual(char_export.cpk(c), "11,09 (2 valeurs, échantillon court)")
        self.assertEqual(char_export.cpk(dict(c, n=30, short=False)), "11,09")
        self.assertEqual(char_export.cpk({"control": "test100", "cpk_text": "essai 100 %", "cpk": None, "short": False}), "essai 100 %")

    def test_a_price_that_is_missing_is_counted(self):
        settings = {"volumes": [1, 2, 3], "proto_qty": 1, "labour_rate": 0, "contingency": 0, "currency": "CAD"}
        nre = lambda n, amount: {"number": n, "title": "Moule", "amount": amount, "category": "outillage", "phase": "", "basis": "soumission"}
        line = {"code": "P-1", "name": "Carte", "qty": 1, "proto_unit": None, "prod_1": None, "prod_2": None, "prod_3": None}
        got = costs_budget.budget(settings, [nre(1, 100.0), nre(2, 0.0)], [line], 0)
        self.assertEqual(got["missing"], {"proto": 1, "prod": 0, "nre": 1})
        self.assertTrue(any("NRE-2" in c for c in got["checks"]))
        self.assertEqual(costs_budget.budget(settings, [nre(1, 100.0)], [dict(line, proto_unit=2.0, prod_1=1, prod_2=1, prod_3=1)], 0)["missing"],
                         {"proto": 0, "prod": 0, "nre": 0})


class Files(unittest.TestCase):
    def test_a_zip_nobody_can_open_says_why(self):
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as z:
            z.writestr("CB-1.1.md", "# CB-1.1 — Essai\n" * 20)
        whole = out.getvalue()
        locked = bytearray(whole)
        for mark, at in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
            locked[whole.index(mark) + at] |= 1  # the flag of a password
        damaged = bytearray(whole)
        damaged[whole.index(b"Essai")] ^= 255
        for data in (locked, damaged):
            with self.assertRaises(ApiError) as caught:
                concept_cards.read_zip(bytes(data))
            self.assertEqual(caught.exception.status, 415)
            self.assertIn("Correctif", caught.exception.message)

    def sheet(self, **texts):
        sheet = dict({"title": "Feuille", "code": "CB-1.1", "concept_number": 1, "concept_name": "Brique"}, **texts)
        return concept_sheet_render.svg(concept_sheet_render.layout(sheet, {})).decode("utf-8")

    def test_a_concept_sheet_is_valid_and_says_what_it_cuts(self):
        xml.dom.minidom.parseString(self.sheet(title="Un\x02 titre", pros="Léger\x0b"))
        many = "\n".join("Une phrase assez longue pour tenir sur deux lignes de la colonne {}".format(i) for i in range(12))
        self.assertEqual(self.sheet(pros=many, cons=many, questions="Combien ?").count("…"), 1)
        self.assertNotIn("…", self.sheet(pros="Léger", cons="Cher", questions="Combien ?"))

    def test_the_sentence_and_the_mark_of_a_pdf_page_do_not_meet(self):
        for kit in (pdf_doc, diamond_pdf):
            for size in (kit.LETTER, kit.TABLOID):
                seen = []
                with mock.patch.object(kit.Writer, "text", lambda _w, x, y, s, font="R", s_size=10, *_a: seen.append((y, x, x + kit.width(kit.clean(s), font, s_size)))):
                    kit._decorate([], 1, 2, size, {"title": "Un titre très long " * 9, "subject": "Un Space au nom très long " * 5, "docno": "DM-AAA-X",
                                                   "doctype": "Diamond · " + "Un titre très long " * 9}, None)
                for i, (y, left, right) in enumerate(seen):
                    for y2, left2, right2 in seen[i + 1:]:
                        self.assertTrue(abs(y - y2) >= 5 or right <= left2 or right2 <= left, (kit.__name__, size, seen))


class Answers(unittest.TestCase):
    def test_a_code_given_as_a_list_is_refused_by_its_name(self):
        base = {"functions": [{"ref": "F1", "text": "Éclairer le plan", "type": "usage"}]}
        for extra, path in (({"risks": [{"title": "Retard", "function": ["F1"]}]}, "risks[0].function"), ({"flows": [{"src": {"a": 1}, "dst": "F1"}]}, "flows[0].src"),
                            ({"dfmea": [{"failure_mode": "x", "function": ["F1"]}]}, "dfmea[0].function"), ({"parts": [{"ref": "P", "name": "x", "functions": [["F1"]]}]}, "parts[0].functions"),
                            ({"functions": base["functions"] + [{"ref": "F2", "text": "x", "parent": ["F1"]}]}, "functions[1].parent"), ({"functions": 3}, "functions"),
                            ({"concepts": [{"name": "x", "functions": [{"ref": "F1"}]}]}, "concepts[0].functions")):
            with self.assertRaises(ApiError) as caught:
                starter_diamond.parse({"diamond": dict(base, **extra)})
            self.assertEqual(caught.exception.status, 400)
            self.assertIn(path, caught.exception.message)

    def test_a_sign_is_not_a_tag(self):
        text = lambda t: starter_diamond.parse({"diamond": {"functions": [{"ref": "F1", "text": t, "type": "usage"}]}})
        self.assertEqual(text("Garder la pression > 2 bars et < 5 bars")["functions"][0]["text"], "Garder la pression > 2 bars et < 5 bars")
        for bad in ("<b>Garder</b>", 'Voir <img src="x">', "<script>x"):
            with self.assertRaises(ApiError, msg=bad):
                text(bad)


class InASpace(ServerCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pid = cls.space("AAA")
        cls.base = "/api/diamond/p/{}".format(cls.pid)

    def ok(self, method, path, body=None):
        status, answer = self.admin(method, self.base + path, body)
        self.assertEqual(status, 200, answer)
        return answer

    def raw(self, path):
        with self.admin.opener.open(urllib.request.Request(self.admin.base + self.base + path)) as r:
            return r.read()

    def test_1_complete_never_refuses_what_the_space_holds(self):
        pid = self.space("BIG")
        with db.connect() as conn:
            for n in range(1, 131):
                conn.execute("INSERT INTO diamond_functions (project_id, number, text, ftype, is_primary, parent_id, position, created_at, updated_at) VALUES (?, ?, ?, 'usage', ?, NULL, ?, ?, ?)",
                             (pid, n, "Garder la pression > {} bars et < 500 bars".format(n), int(n == 1), n, db.utc_now(), db.utc_now()))
            conn.commit()
        doc = {"diamond": {"risks": [{"title": "Retard", "category": "delais", "probability": 3, "impact": 3}]}}
        status, answer = self.admin("POST", "/api/diamond/p/{}/import".format(pid), {"file": json.dumps(doc), "mode": "add"})
        self.assertEqual((status, answer.get("counts", {}).get("risks")), (200, 1), answer)
        doc["diamond"]["risks"][0]["function"] = ["F1"]
        self.assertEqual(self.admin("POST", "/api/diamond/p/{}/import".format(pid), {"file": json.dumps(doc), "mode": "replace", "dry": True})[0], 400)

    def test_2_a_branch_outside_the_tree_is_exported_whole(self):
        diamond = dict(LAMPE["diamond"], dfmea=[])
        self.ok("POST", "/import", {"file": json.dumps({"diamond": diamond})})
        functions = self.ok("GET", "/functions")["functions"]
        branch = next(f for f in functions if f["level"] == 2 and any(g["parent_id"] == f["id"] for g in functions))
        kids = [f for f in functions if f["parent_id"] == branch["id"]]
        for i, k in enumerate(kids):
            self.ok("PATCH", "/functions/{}".format(k["id"]), {"text": "Témoin {}".format(i)})
        self.ok("POST", "/functions/{}/move".format(branch["id"]), {"parent_id": None})
        drawing = self.raw("/export.drawio").decode("utf-8")
        with zipfile.ZipFile(io.BytesIO(self.raw("/export.pptx"))) as z:
            slides = " ".join(z.read(n).decode("utf-8") for n in z.namelist() if n.endswith(".xml"))
        for i in range(len(kids)):
            self.assertIn("Témoin {}".format(i), drawing)
            self.assertIn("Témoin {}".format(i), slides)

    def test_3_an_operation_whose_rows_are_withdrawn_can_be_deleted(self):
        line = self.ok("POST", "/process/lines", {"name": "Ligne 1"})["lines"][0]
        op = self.ok("POST", "/process/lines/{}/ops".format(line["id"]), {"name": "Coller"})["lines"][0]["operations"][0]
        row = self.ok("POST", "/pfmea/rows", {"operation_id": op["id"], "failure_mode": "Colle absente"})["rows"][0]
        self.assertEqual(self.admin("POST", self.base + "/process/ops/{}/delete".format(op["id"]))[0], 409)
        self.ok("POST", "/pfmea/rows/{}/review".format(row["id"]), {"state": "rejected"})
        self.ok("POST", "/process/ops/{}/delete".format(op["id"]))
        kept = self.ok("GET", "/pfmea")["rows"]
        self.assertEqual([(r["failure_mode"], r["state"], r["line_number"]) for r in kept], [("Colle absente", "rejected", None)])

    def test_4_the_prompt_of_the_costs_names_the_linked_tests(self):
        with db.connect() as conn:
            linked = {r["code"] for r in conn.execute("SELECT DISTINCT t.test_id AS code FROM diamond_dfmea d JOIN testing_tests t ON t.id = d.test_id JOIN projects p ON p.id = d.project_id WHERE p.key = 'DEMO'")}
            demo = conn.execute("SELECT id FROM projects WHERE key = 'DEMO'").fetchone()["id"]
            said = costs_prompt._tests(conn, demo)
        self.assertTrue(linked)
        self.assertEqual(set(re.findall(r"^- (\S+)", said, re.M)), linked)

    def test_5_the_dry_run_of_an_answer_holds_the_write_lock_before_it_reads(self):
        doc = {"risks": [{"code": "+R1", "title": "Retard", "probability": 3, "impact": 3}]}
        seen, real = [], rt._step

        def step(*args):
            other = sqlite3.connect(str(self.data / "dynamite_framework.db"), timeout=0)
            try:
                other.execute("BEGIN IMMEDIATE")
                seen.append("free")
            except sqlite3.OperationalError:
                seen.append("held")
            finally:
                other.close()
            return real(*args)
        with mock.patch.object(rt, "_step", step):
            self.ok("POST", "/rt/import", {"file": json.dumps(doc), "mode": "preview"})
        self.assertEqual(seen[:1], ["held"])

    def test_6_a_closed_risk_is_no_longer_to_act_on(self):
        for title in ("Fournisseur unique", "Norme changée"):
            self.ok("POST", "/risks", {"title": title, "probability": 5, "impact": 5})
        before = self.summary()
        closed = next(r for r in self.ok("GET", "/risks")["risks"] if r["title"] == "Fournisseur unique")
        self.ok("PATCH", "/risks/{}".format(closed["id"]), {"status": "closed"})
        after = self.summary()
        self.assertIn("Fournisseur unique", [r["title"] for r in before["risks_to_act_on"]])
        self.assertNotIn("Fournisseur unique", [r["title"] for r in after["risks_to_act_on"]])
        self.assertIn("Norme changée", [r["title"] for r in after["risks_to_act_on"]])
        self.assertEqual((after["figures"]["risks_high"], after["figures"]["risks"]), (before["figures"]["risks_high"] - 1, before["figures"]["risks"]))

    def summary(self):
        with db.connect() as conn:
            return bot.bot_summary(conn, self.pid, "AAA", lambda *a: "")

    def test_7_a_text_that_begins_like_a_formula_stays_a_text_in_every_csv(self):
        formula, list_ = '=HYPERLINK("http://exemple.invalid";"Voir")', "- un\n- deux"
        self.ok("POST", "/risks", {"title": formula, "action": "-3", "probability": 1, "impact": 1})
        row = self.ok("POST", "/dfmea/rows", {"failure_mode": formula, "cause": list_, "action": "+ serrer"})["rows"][-1]
        self.ok("POST", "/pfmea/rows", {"failure_mode": formula, "cause": "@ vérifier"})
        self.ok("POST", "/costs/nre", {"title": formula, "supplier": "+1 514 555-0100", "amount": "12,5"})
        self.ok("POST", "/costs/lines", {"name": "-vis-", "notes": list_, "proto_unit": "2"})
        texts = {name: self.raw("/" + name + "/export.csv").decode("utf-8-sig") for name in ("risks", "dfmea", "pfmea", "costs")}
        for name, text in texts.items():
            cells = [c for line in csv.reader(io.StringIO(text), delimiter=";") for c in line]
            self.assertIn("'" + formula, cells, name)
            self.assertEqual([c for c in cells if re.match(r"[=+@-](?![\d.,]+$)", c)], [], name)
        self.assertIn("-3", [r["Action"] for r in csv.DictReader(io.StringIO(texts["risks"]), delimiter=";")])  # an amount stays an amount
        # the same files, imported again: nothing changes
        for name in ("dfmea", "pfmea"):
            seen = self.ok("POST", "/{}/import".format(name), {"file": texts[name], "mode": "preview"})
            self.assertEqual((seen["counts"]["new"], seen["counts"]["update"], seen["counts"]["refused"]), (0, 0, 0), [e for e in seen["entries"] if e["kind"] != "same"])
        changed = texts["dfmea"].replace("'+ serrer", "'+ serrer fort")
        self.ok("POST", "/dfmea/import", {"file": changed, "mode": "apply"})
        now = next(r for r in self.ok("GET", "/dfmea")["rows"] if r["id"] == row["id"])
        self.assertEqual((now["failure_mode"], now["cause"], now["action"]), (formula, row["cause"], "+ serrer fort"))
        with db.connect() as conn:
            plan = costs_import._plan(conn, self.pid, costs_import.parse(texts["costs"]))
        self.assertNotIn("'" + formula, json.dumps(plan, ensure_ascii=False, default=str))
        bodies = costs_import.parse(texts["costs"])
        self.assertIn((formula, "+1 514 555-0100"), [(r["body"]["title"], r["body"]["supplier"]) for r in bodies["nre"]])
        self.assertIn("-vis-", [r["body"]["name"] for r in bodies["lines"]])


class NewPugh(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "needs Node")
    def test_a_long_column_is_cut_between_two_characters(self):
        done = subprocess.run(["node", str(BASE_DIR / "tests" / "js" / "pugh_columns.js")], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(done.stdout.strip(), "pugh columns OK", done.stderr)


if __name__ == "__main__":
    unittest.main()
