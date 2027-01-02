"""A Word specification grouped by function describes every item, whatever the central list of functions holds."""
import io
import unittest
import zipfile

from modules.agile import goldmine_docx
from modules.testing import docx_tests
from tests.server import ServerCase


class WordGroupsCase(ServerCase):
    def word(self, path):
        with self.admin.opener.open(self.admin.base + path) as resp:
            return zipfile.ZipFile(io.BytesIO(resp.read())).read("word/document.xml").decode("utf-8")

    def test_a_requirement_whose_function_is_not_listed_is_described(self):
        pid = self.space("WRD")
        made = [self.admin("POST", "/api/agile/p/%d/goldmine/requirements" % pid,
                           {"statement": "Énoncé numéro %d." % n, "external_id": "SYS-%d" % n, "functions": functions, "test_ref": "TST-CUS-01"})
                for n, functions in enumerate(("F1", "F2", ""), 1)]
        self.assertEqual([status for status, _answer in made], [200] * 3, made)
        doc = self.word("/api/agile/p/%d/export/requirements.docx?group=function" % pid)
        for n in (1, 2, 3):
            self.assertIn("SYS-%d - Requirement - " % n, doc)  # its description, not its line of the annex

    def test_each_code_makes_a_group_with_the_label_of_the_list_when_there_is_one(self):
        items = [{"functions": "F1, F77"}, {"functions": "F78"}, {"functions": ""}]
        for groups in (goldmine_docx._groups(items, "function", {"F1": "Chauffer", "F2": "Mesurer"}),
                       docx_tests._groups(items, "function", {"function": {"F1": "Chauffer", "F2": "Mesurer"}})):
            self.assertEqual(groups, {"F1 - Chauffer": items[:1], "F77": items[:1], "F78": items[1:2], None: items[2:]})


if __name__ == "__main__":
    unittest.main()
