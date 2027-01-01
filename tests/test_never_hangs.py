"""A document or a click that kept the server busy for ever, or filled its memory (FUZ-3, AIP-7, CON-5)."""
import io
import time
import tracemalloc
import types
import unittest
import zipfile

from core import aipack_docx, db, pdf_doc
from modules.dynamite import pages
from tests.server import ServerCase

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


class NeverHangsCase(ServerCase):
    def test_a_long_word_is_cut_at_once(self):
        start = time.monotonic()
        for text in ("a" * 1500, "W" * 7 + " " + "i" * 1000, "mot " * 50, "x"):
            lines = pdf_doc.Writer.wrap(text, "R", 10, 90)
            self.assertEqual("".join(lines).replace(" ", ""), text.replace(" ", ""))
            self.assertTrue(all(pdf_doc.width(line, "R", 10) <= 90.01 for line in lines))
        self.assertLess(time.monotonic() - start, 1)

    def test_a_cell_as_wide_as_a_bomb(self):
        body = ('<w:document {}><w:body><w:tbl><w:tr><w:tc><w:tcPr><w:gridSpan w:val="3000000"/></w:tcPr><w:p><w:r><w:t>Cellule</w:t></w:r></w:p></w:tc>'
                '</w:tr></w:tbl></w:body></w:document>').format(W)
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as z:
            z.writestr("word/document.xml", body)
        tracemalloc.start()
        try:
            aipack_docx.read(out.getvalue(), "PAG", self.data)
            self.assertLess(tracemalloc.get_traced_memory()[1], 20e6)
        finally:
            tracemalloc.stop()

    def test_two_pages_under_each_other_still_open(self):
        pid = self.space("PAG")
        base = "/api/dynamite/p/%d/pages" % pid
        a, b = (self.admin("POST", base, {"title": t, "body": []})[1]["id"] for t in "AB")
        with db.connect() as conn:  # made by two moves at the same moment, before the lock
            conn.execute("UPDATE dynamite_pages SET parent_id = CASE id WHEN ? THEN ? ELSE ? END WHERE id IN (?, ?)", (a, b, a, a, b))
        # asked without the server: a request that never ends would keep the whole test run waiting
        reads = []

        class Counted:
            def execute(self, *args):
                reads.append(1)
                if len(reads) > 100:
                    raise AssertionError("the walk up the pages never ends")
                return conn.execute(*args)
        with db.connect() as conn:
            user = conn.execute("SELECT * FROM users WHERE username = 'admin'").fetchone()
            page = pages.api_get(types.SimpleNamespace(conn=Counted(), user=user, params={"pid": pid, "page": a}))
        self.assertEqual([c["title"] for c in page["crumbs"]], ["B"])
        self.assertEqual(self.admin("PATCH", base + "/%d/move" % a, {"parent_id": None})[0], 200)  # and can be taken apart


if __name__ == "__main__":
    unittest.main()
