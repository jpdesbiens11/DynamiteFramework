"""Diamond: what a person already wrote is not replaced, emptied or misread by an import, a deletion or a decision."""
import json

from core import db
from tests.server import ServerCase


class KeptTextsTest(ServerCase):
    def setUp(self):
        KeptTextsTest.count = getattr(KeptTextsTest, "count", 0) + 1
        self.pid = self.space("KT{}".format(self.count))
        self.base = "/api/diamond/p/{}".format(self.pid)

    def get(self, path):
        status, answer = self.admin("GET", self.base + path)
        self.assertEqual(status, 200, answer)
        return answer

    def post(self, path, body=None, method="POST"):
        status, answer = self.admin(method, self.base + path, body)
        self.assertEqual(status, 200, answer)
        return answer

    def refused(self, path, body, method="POST"):
        status, answer = self.admin(method, self.base + path, body)
        self.assertEqual(status, 400, answer)
        self.assertIn("Correctif", answer["error"])
        return answer["error"]

    def line(self, name, *ops):
        lid = self.post("/process/lines", {"name": name})["created"]
        return lid, [self.post("/process/lines/{}/ops".format(lid), {"name": op})["created"] for op in ops]

    # ------------------------------------------------------------ the letters of a file
    def test_a_text_that_lost_its_accents_is_refused_by_every_import(self):
        lid, (op,) = self.line("Ligne", "Collage")
        plan = self.post("/cplans/plans", {"scope": "assembly", "line_id": lid, "title": "Plan"})["created"]
        self.post("/cplans/plans/{}/items".format(plan), {"operation_id": op, "char_label": "température", "control_method": "Relevé"})
        self.post("/pn/bom", {"file": "PN;Révision;Désignation\nX-1;C;Équerre", "mode": "apply"})
        part = self.post("/characteristics", {"label": "Cote", "nominal": "2", "tol": "1"})["created_id"]
        lost = lambda text: text.encode("cp1252").decode("utf-8", "replace")  # noqa: E731  what a wrong reading makes of it
        for path, body in (("/cplans/import", {"file": lost(self.get("/cplans/export.csv")), "mode": "apply"}),
                           ("/pn/bom", {"file": lost("PN;Révision;Désignation\nX-1;C;Équerre"), "mode": "apply"}),
                           ("/costs/import", {"file": lost("Budget du projet;CAD\nPièce;Désignation\n;Boîte"), "apply": True}),
                           ("/cplans/measures", {"characteristic_id": part, "values": lost("2,05;2026-01-02;lot été")})):
            self.assertIn("\ufffd", self.refused(path, body), path)
        self.assertEqual(self.get("/cplans")["plans"][0]["items"][0]["char_label"], "température")
        self.assertEqual([(b["rev"], b["designation"]) for b in self.get("/pn")["bom"]], [("C", "Équerre")])

    # ------------------------------------------------------------ a row of a file finds its own row
    def dfmea(self):
        return {r["failure_mode"]: r for r in self.get("/dfmea")["rows"]}

    def test_the_dfmea_csv_finds_its_rows_after_a_deletion_or_a_move(self):
        for mode, s in (("Trop faible", 5), ("Ne s'allume pas", 8), ("Brûle", 10), ("Clignote", 4)):
            self.post("/dfmea/rows", {"failure_mode": mode, "severity": s})
        csv = self.get("/dfmea/export.csv")
        before = self.dfmea()
        self.post("/dfmea/rows/{}/delete".format(before["Trop faible"]["id"]))
        self.post("/dfmea/rows/{}/move".format(before["Clignote"]["id"]), {"index": 0})
        seen = self.post("/dfmea/import", {"file": csv})
        self.assertEqual(seen["counts"], {"new": 0, "update": 0, "same": 3, "refused": 1})
        self.assertIn("Correctif", next(e for e in seen["entries"] if e["kind"] == "refused")["reason"])
        self.post("/dfmea/import", {"file": csv.replace("Brûle;;10", "Brûle la main;;10"), "mode": "apply"})
        after = self.dfmea()
        self.assertEqual({k: r["severity"] for k, r in after.items()}, {"Clignote": 4, "Ne s'allume pas": 8, "Brûle la main": 10})
        self.assertEqual(after["Brûle la main"]["id"], before["Brûle"]["id"])

    def test_the_code_of_a_deleted_dfmea_row_is_not_given_again(self):
        gone = self.post("/dfmea/rows", {"failure_mode": "Première"})["created"]
        csv = self.get("/dfmea/export.csv")
        self.post("/dfmea/rows/{}/delete".format(gone))
        self.post("/dfmea/rows", {"failure_mode": "Seconde"})
        self.assertEqual(self.post("/dfmea/import", {"file": csv, "mode": "apply"})["counts"]["refused"], 1)
        self.assertEqual(list(self.dfmea()), ["Seconde"])

    def test_a_dfmea_row_with_an_empty_line_is_still_a_new_one(self):
        self.post("/dfmea/rows", {"failure_mode": "Modèle", "severity": 5})
        head, row = self.get("/dfmea/export.csv").splitlines()[:2]
        copy = ";" + row.split(";", 1)[1].replace("Modèle", "Copie")  # a row copied in the spreadsheet, its « Ligne » emptied
        self.assertEqual(self.post("/dfmea/import", {"file": "\n".join((head, row, copy)), "mode": "apply"})["applied"], {"new": 1, "update": 0})
        self.assertEqual(sorted(self.dfmea()), ["Copie", "Modèle"])

    def test_the_pfmea_csv_tells_two_lines_with_the_same_code_apart(self):
        for name in ("Prototype", "Production"):
            _lid, (op,) = self.line(name, "Vissage")
            self.post("/pfmea/rows", {"operation_id": op, "failure_mode": "Mode " + name})
        rows = lambda: [(r["code"], r["line_number"], r["failure_mode"], r["cause"]) for r in self.get("/pfmea")["rows"]]  # noqa: E731
        before = rows()
        self.assertEqual([r[0] for r in before], ["PF-10.1", "PF-10.1"])
        csv = self.get("/pfmea/export.csv")
        self.assertEqual(self.post("/pfmea/import", {"file": csv})["counts"], {"new": 0, "update": 0, "same": 2, "refused": 0})
        self.post("/pfmea/import", {"file": csv.replace("Mode Production;;", "Mode Production;;Vis usée"), "mode": "apply"})
        self.assertEqual(rows(), [before[0], before[1][:3] + ("Vis usée",)])
        for bad in (csv.replace("PF-10.1;L1", "PF-10.1;L2"),  # two rows of the file for one row of the PFMEA
                    csv.replace("PF-10.1;L1", "PF-10.1;").replace("PF-10.1;L2", "PF-10.1;")):  # no line: which one?
            self.assertEqual(self.post("/pfmea/import", {"file": bad, "mode": "apply"})["counts"]["refused"], 2)

    def test_a_control_plan_row_takes_a_free_number_when_its_operation_changes(self):
        lid, (op10, op20) = self.line("Ligne", "Vissage", "Collage")
        plan = self.post("/cplans/plans", {"scope": "assembly", "line_id": lid})["created"]
        for op, label in ((op10, "couple"), (op20, "temps")):
            self.post("/cplans/plans/{}/items".format(plan), {"operation_id": op, "char_label": label})
        items = lambda: [(i["code"], i["char_label"]) for i in self.get("/cplans")["plans"][0]["items"]]  # noqa: E731
        second = self.get("/cplans")["plans"][0]["items"][1]["id"]
        self.post("/cplans/items/{}".format(second), {"operation_id": op10}, "PATCH")
        self.assertEqual(items(), [("CP-10.1", "couple"), ("CP-10.2", "temps")])
        self.post("/cplans/items/{}".format(second), {"operation_id": op10, "sample": "5"}, "PATCH")  # the same operation: the same number
        self.assertEqual(items()[1][0], "CP-10.2")
        # two rows that already carry one code: the file cannot say which is which, nothing is written
        with db.connect() as conn:
            conn.execute("UPDATE diamond_cp_items SET seq = 1 WHERE id = ?", (second,))
        csv = self.get("/cplans/export.csv")
        self.assertEqual(self.post("/cplans/import", {"file": csv, "mode": "apply"})["counts"]["refused"], 2)
        self.assertEqual([label for _code, label in items()], ["couple", "temps"])

    def test_cost_lines_with_the_same_name_keep_their_own_price(self):
        for price in (10, 99):
            self.post("/costs/lines", {"name": "Visserie", "proto_unit": price})
        self.post("/costs/lines", {"name": "Boîte", "proto_unit": 3})
        prices = lambda: [(ln["name"], ln["proto_unit"]) for ln in self.get("/costs")["lines"]]  # noqa: E731
        csv = self.get("/costs/export.csv")
        seen = self.post("/costs/import", {"file": csv, "apply": False})["preview"]
        self.assertEqual((seen["lines_new"], seen["lines_updated"], seen["problems"]), (0, 0, []))
        edited = csv.replace("99", "98")
        done = self.post("/costs/import", {"file": edited, "apply": True})
        self.assertEqual(len(done["problems"]), 1)
        self.assertEqual(prices(), [("Visserie", 10), ("Visserie", 99), ("Boîte", 3)])
        twice = csv.replace("\n;Boîte;", "\n;Boîte;1;7;;;;;;\n;Boîte;")  # one line on the page, two in the file
        self.assertEqual(len(self.post("/costs/import", {"file": twice, "apply": True})["problems"]), 1)
        self.assertEqual(prices()[-1], ("Boîte", 3))

    # ------------------------------------------------------------ what a withdrawal takes with it is said
    def test_a_retired_characteristic_is_named_where_rows_cite_it(self):
        lid, (op,) = self.line("Ligne", "Vissage")
        char = self.post("/characteristics", {"label": "Couple", "nominal": "2", "tol": "1", "unit": "N.m"})["created_id"]
        self.post("/pfmea/rows", {"operation_id": op, "failure_mode": "Vis desserrée", "characteristic_id": char})
        plan = self.post("/cplans/plans", {"scope": "assembly", "line_id": lid})["created"]
        self.post("/cplans/plans/{}/items".format(plan), {"operation_id": op, "characteristic_id": char})
        named = lambda: [any("C-01" in text for text in self.get(page)["checks"]) for page in ("/pfmea", "/cplans")]  # noqa: E731
        self.assertEqual(named(), [False, False])
        one = self.get("/characteristics")["items"][0]
        self.assertEqual((one["pfmea_refs"], one["cp_refs"]), (["PF-10.1"], ["PC-1 CP-10.1"]))  # what the confirmation names
        self.post("/characteristics/{}/archive".format(char), {"archived": True})
        self.assertEqual(named(), [True, True])
        for page in ("/pfmea", "/cplans"):  # the exported cell is empty: reading the file back keeps the link
            csv = self.get(page + "/export.csv")
            self.assertEqual(self.post(page + "/import", {"file": csv, "mode": "apply"})["counts"]["same"], 1)
        self.post("/characteristics/{}/archive".format(char), {"archived": False})
        self.assertEqual(named(), [False, False])

    def test_deleting_a_part_says_what_goes_and_keeps_its_number(self):
        for name in ("Vis", "Moteur"):
            self.post("/structure/parts", {"name": name})
        motor = self.get("/structure")["parts"][1]
        self.assertEqual((motor["number"], motor["cost"], motor["pns"]), (2, None, []))
        self.post("/costs/lines", {"part_id": motor["id"], "proto_unit": 480, "supplier": "Acme"})
        self.post("/pn/bom", {"file": "PN;Révision\nX-1;C", "mode": "apply"})
        self.post("/pn/parts/{}".format(motor["id"]), {"pn_ids": [self.get("/pn")["bom"][0]["id"]]}, "PUT")
        motor = self.get("/structure")["parts"][1]
        self.assertEqual((motor["cost"]["proto_unit"], motor["pns"]), (480, ["X-1 C"]))  # what the confirmation names
        self.post("/structure/parts/{}/delete".format(motor["id"]))
        with db.connect() as conn:
            kept = json.loads(conn.execute("SELECT details FROM audit_log WHERE action = 'diamond_part_delete' ORDER BY id DESC").fetchone()[0])
        self.assertEqual((kept["cost"]["proto_unit"], kept["cost"]["supplier"], kept["pns"]), (480, "Acme", ["X-1 C"]))
        self.post("/structure/parts", {"name": "Aimant"})
        self.assertEqual([(p["number"], p["name"]) for p in self.get("/structure")["parts"]], [(1, "Vis"), (3, "Aimant")])

    def test_a_bom_without_all_its_columns_keeps_the_others(self):
        self.post("/pn/bom", {"file": "PN;Révision;Désignation;Fournisseur;Matière\nX-1;C;Équerre;Acme;Alu\nX-2;B;Aimant;Acme;NdFeB", "mode": "apply"})
        seen = self.post("/pn/bom", {"file": "PN;Désignation\nX-1;Équerre\nX-2;Aimant rond\nX-3;Cale"})
        self.assertEqual(seen["counts"], {"new": 1, "changed": 1, "same": 1})
        self.assertEqual(seen["plan"][1]["changes"], {"designation": "Aimant rond"})
        self.assertEqual(seen["plan"][1]["supplier"], "Acme")  # the preview shows what will be kept
        self.post("/pn/bom", {"file": "PN;Désignation;Matière\nX-1;Équerre;\nX-2;Aimant rond;NdFeB", "mode": "apply"})
        self.assertEqual([(b["pn"], b["rev"], b["designation"], b["supplier"], b["material"]) for b in self.get("/pn")["bom"]],
                         [("X-1", "C", "Équerre", "Acme", ""), ("X-2", "B", "Aimant rond", "Acme", "NdFeB")])

    # ------------------------------------------------------------ figures that say what was entered
    def measured(self, values, **fields):
        cid = self.post("/characteristics", dict({"label": "Cote", "nominal": "10", "tol": "1"}, **fields))["created_id"]
        return cid, self.post("/cplans/measures", {"characteristic_id": cid, "values": values})

    def test_the_cpk_does_not_depend_on_how_the_dates_are_written(self):
        days = [(11, d) for d in range(1, 29)] + [(12, d) for d in range(1, 15)]
        values = ["{:.3f}".format(9.8 + 0.01 * i + 0.005 * (i % 2)) for i in range(len(days))]
        found = []
        for form in ("2026-{0:02d}-{1:02d}", "{1:02d}/{0:02d}/2026", "{1:02d}/{0:02d}/2026 14:05", "2026-{0:02d}-{1:02d}T14:05:00"):
            _cid, res = self.measured("\n".join("{};{}".format(v, form.format(*d)) for v, d in zip(values, days)))
            self.assertEqual(res["measurements"][0]["taken_at"], form.format(12, 14))  # kept as typed, the latest first
            found.append(res["stats"]["cpk"])
        self.assertEqual(len(set(found)), 1, found)

    def test_a_date_nobody_can_read_is_refused_and_nothing_is_added(self):
        cid, _res = self.measured("10,0;01/11/2026")
        for bad in ("12/22/2026", "hier", "22/12/26"):
            self.assertIn(bad, self.refused("/cplans/measures", {"characteristic_id": cid, "values": "10,1;02/11/2026\n10,2;" + bad}))
        self.assertEqual(self.get("/cplans/measures/{}".format(cid))["stats"]["n"], 1)
        for plain in ("Valeur;Lot\n10,1;lot 12", "Lot;Valeur\nlot 12;10,1", "Valeur;Date;Lot\n10,1;;lot 12"):  # no date given: the moment of the entry
            res = self.post("/cplans/measures", {"characteristic_id": cid, "values": plain})
            self.assertEqual((res["added"], res["measurements"][0]["sample"]), (1, "lot 12"))

    # ------------------------------------------------------------ one concept sheet retained per brick
    def test_a_second_pugh_decision_replaces_the_first_one(self):
        self.post("/functions", {"text": "Alimenter le produit"})
        fid = self.get("/functions")["functions"][0]["id"]
        brick = self.post("/concepts", {"name": "Batterie", "function_ids": [fid]})["concepts"][0]["id"]
        for title in ("Pile", "Lithium"):
            self.post("/concepts/{}/sheets".format(brick), {"title": title, "kind": "digital"})
        state = lambda: ((self.get("/concepts")["concepts"][0]["selected_sheet"] or {}).get("code"),  # noqa: E731
                         [s["status"] for s in self.get("/sheets")["sheets"]])
        first = self.post("/pugh", {"title": "Énergie", "concepts": ["CB-1.1", "CB-1.2"], "concept_ids": [brick]})
        option = lambda answer, name: next(c["id"] for c in answer["concepts"] if c["name"] == name)  # noqa: E731
        decide = lambda answer, name: self.post("/pugh/{}".format(answer["matrix"]["id"]),  # noqa: E731
                                                {"status": "decided", "decision_concept_id": option(answer, name)}, "PATCH")
        reopen = lambda answer: self.post("/pugh/{}".format(answer["matrix"]["id"]), {"status": "draft"}, "PATCH")  # noqa: E731
        decide(first, "CB-1.2")
        self.assertEqual(state(), ("CB-1.2", ["open", "selected"]))
        second = self.post("/pugh/{}/round".format(first["matrix"]["id"]), {"datum_id": option(first, "CB-1.1")})
        decide(second, "CB-1.1")
        self.assertEqual(state(), ("CB-1.1", ["selected", "open"]))
        reopen(second)
        self.assertEqual(state(), (None, ["open", "open"]))
        decide(second, "CB-1.2")  # both rounds now say the same: reopening one keeps what the other decided
        reopen(second)
        self.assertEqual(state(), ("CB-1.2", ["open", "selected"]))

    def test_accepting_the_drafts_shown_leaves_the_other_line_alone(self):
        for name in ("A", "B"):
            _lid, (op,) = self.line(name, "Visser")
            for mode in ("Mode 1 " + name, "Mode 2 " + name):
                self.post("/pfmea/rows", {"operation_id": op, "failure_mode": mode})
        rows = self.get("/pfmea")["rows"]
        for r in rows:
            self.post("/pfmea/rows/{}/review".format(r["id"]), {"state": "draft"})
        shown = [r["id"] for r in rows if r["line_number"] == rows[0]["line_number"]]
        seen = self.post("/pfmea/accept-all", {"ids": shown})
        self.assertEqual((len(shown), seen["accepted"]), (2, 2))
        self.assertEqual({r["id"] for r in seen["rows"] if r["state"] == "accepted"}, set(shown))
        self.assertEqual(self.post("/pfmea/accept-all", {"ids": []})["accepted"], 0)
        self.refused("/pfmea/accept-all", {"ids": "tous"})
