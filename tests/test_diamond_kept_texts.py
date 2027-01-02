"""Diamond: what a person already wrote is not replaced, emptied or misread by an import, a deletion or a decision."""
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
