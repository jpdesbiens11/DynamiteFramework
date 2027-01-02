"""What the plans and the Word documents of Testing keep and say: a title is a text, a long one does not stop a document, a PDF that is
replaced can still be opened, and a verdict says what it rests on."""
import json
import unittest
import urllib.request

from modules.testing import word_doc
from tests.test_testing_judged import JudgedCase

PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj\n% WORDS\ntrailer<</Root 1 0 R>>\n%%EOF\n"


class RecordsTest(JudgedCase):
    test_criterion_changed_after_the_result = test_a_result_recorded_before_says_nothing = None  # those of the parent run there

    def send(self, rest, data, name, mime="application/pdf"):
        request = urllib.request.Request(self.admin.base + self.url(rest), data=data, method="POST", headers={
            "Content-Type": mime, "X-File-Name": name, "X-CSRF-Token": self.admin.csrf, "X-Requested-With": "fetch", "Origin": self.admin.base})
        with self.admin.opener.open(request) as resp:
            return json.loads(resp.read())

    def raw(self, path):
        with self.admin.opener.open(self.admin.base + path) as resp:
            return resp.read()

    def test_a_title_is_a_text_even_written_like_word(self):
        odd = '<w:p><w:r><w:instrText>INCLUDEPICTURE "x"</w:instrText></w:r></w:p>'
        self.assertNotIn("<w:instrText>", word_doc.table(["A"], [[odd]], [9000]))
        built = word_doc.table(["A"], [[word_doc.para("Un texte")]], [9000])
        self.assertIn("<w:p>", built)
        self.assertNotIn("&lt;w:p", built)

    def test_a_long_title_does_not_stop_the_documents(self):
        test = self.a_test("Titre long")
        code = self.ok("POST", "plans", {"title": "Campagne " + "x" * 185, "tests": [test], "location": self.place})["code"]
        self.ok("POST", "plans/%s/status" % code, {"status": "sent"})
        for name in ("plan.docx", "results-summary.docx"):
            self.assertIn("Campagne xxx", self.words("plans/%s/%s" % (code, name)))

    def test_a_typed_field_that_is_too_long_is_refused(self):
        with self.assertRaises(Exception) as said:
            word_doc.meta_from_query({"title": "y" * 500}, {})
        self.assertEqual(said.exception.status, 400)
        self.assertIn("500", str(said.exception.message if hasattr(said.exception, "message") else said.exception))

    def test_a_verdict_without_evidence_says_so(self):
        test = self.a_test("Sans preuve")
        plan, p1 = self.campaign(test, "P1")
        self.ok("PUT", p1, {"result": "passed"})
        said = self.requirement(test)
        self.assertEqual((said["verdict"], said["tests"][0]["no_evidence"]), ("verified", True))
        self.assertEqual([r["no_evidence"] for r in self.ok("GET", "tests/" + test)["executions"]], [True])
        self.send(plan + "/evidence", b"t;T\n0;20\n", "mesures.csv", "text/csv")
        proof = self.ok("GET", plan)["plan"]["evidence"][0]["id"]
        self.ok("PUT", p1, {"result": "passed", "evidence": [proof]})
        self.assertFalse(self.requirement(test)["tests"][0]["no_evidence"])

    def test_a_plan_back_to_draft_judges_nothing(self):
        test = self.a_test("Retour en Draft")
        plan, p1 = self.campaign(test, "P1")
        self.ok("PUT", p1, {"result": "passed"})
        self.assertEqual(self.requirement(test)["verdict"], "verified")
        self.ok("POST", plan + "/status", {"status": "draft"})
        self.assertEqual(self.requirement(test)["verdict"], "not_run")
        self.ok("POST", plan + "/status", {"status": "sent"})
        self.assertEqual(self.requirement(test)["verdict"], "verified")

    def test_a_replaced_results_pdf_can_still_be_opened(self):
        test = self.a_test("PDF remplacé")
        plan, _p1 = self.campaign(test, "P1")
        self.send(plan + "/results", PDF.replace(b"WORDS", b"ECHEC"), "rapport_signe.pdf")
        self.send(plan + "/results", PDF.replace(b"WORDS", b"REUSSI"), "rapport.pdf")
        self.assertIn(b"REUSSI", self.raw(self.url(plan + "/results.pdf")))
        kept = self.ok("GET", plan)["plan"]["evidence"]
        self.assertEqual([e["name"] for e in kept], ["rapport_signe.pdf"])
        self.assertIn(b"ECHEC", self.raw(self.url("%s/evidence/%d/file" % (plan, kept[0]["id"]))))
        self.assertIn("rapport.pdf", kept[0]["note"])

    def test_the_page_of_demo_judges_demo_alone(self):
        demo = next(p["id"] for p in self.admin("GET", "/api/me")[1]["projects"] if p["key"] == "DEMO")
        for pid in (self.pid, demo):
            status, answer = self.admin("POST", "/api/agile/p/%d/goldmine/requirements" % pid, {"title": "Un vrai", "statement": "Vrai.", "test_ref": "TST-PRO-03"})
            self.assertEqual(status, 200, answer)
        keys = [r["key"] for r in self.admin("GET", "/api/testing/verification?space=DEMO")[1]["requirements"]]
        self.assertEqual({k.split("-")[0] for k in keys}, {"DEMO"})

    def test_the_page_knows_who_may_write(self):
        test = self.a_test("Qui écrit")
        plan, _p1 = self.campaign(test, "P1")
        reader = self.person("lectrice", {self.pid: "reader"})
        self.assertTrue(self.ok("GET", plan)["can_edit"])
        self.assertFalse(reader("GET", self.url(plan))[1]["can_edit"])


if __name__ == "__main__":
    unittest.main()
