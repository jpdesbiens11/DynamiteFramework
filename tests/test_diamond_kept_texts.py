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
