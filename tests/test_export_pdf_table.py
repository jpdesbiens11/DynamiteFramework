"""The table of a page in PDF: an address longer than its column stays in it, and a cell taller than a page is printed to its end.

    python -m unittest tests.test_export_pdf_table -v
"""
import re
import sys
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from modules.dynamite import export_pdf as X  # noqa: E402
from modules.dynamite.export_pdf import width  # noqa: E402

URL = "https://www.example.org/normes/iso-16750-3-2023-vibrations"
TEXT = re.compile(rb"/F(\w+) ([\d.]+) Tf ([\d.-]+) ([\d.-]+) Td \((.*)\) Tj ET")


def drawn(pdf):
    """[(page, x, y, text, right end)] of every text drawn."""
    out = []
    for n, ops in enumerate(pdf.pages + [pdf.ops]):
        for op in ops:
            m = TEXT.search(op)
            if m:
                s, x = m[5].decode("cp1252"), float(m[3])
                out.append((n, x, float(m[4]), s, x + width(s.rstrip(), m[1].decode(), float(m[2]))))
    return out


def cell(text, **style):
    return [(text, style)]


class TableTest(unittest.TestCase):
    def test_a_long_address_stays_in_its_column(self):
        pdf = X.Pdf("pied")
        pdf.table(True, [[cell("Norme"), cell("Lien"), cell("Exigence"), cell("Date")],
                         [cell("ISO 16750-3"), cell("Voir " + URL + " avant", link=URL), cell("Huit heures par axe"), cell("2026-09-07")]])
        column = X.WIDTH / 4
        texts = drawn(pdf)
        for _page, x, _y, s, right in texts:
            edge = X.MARGIN + (int((x - X.MARGIN) / column) + 1) * column
            self.assertLessEqual(right, edge, s)
        second = "".join(s for _p, x, _y, s, _r in texts if X.MARGIN + column < x < X.MARGIN + 2 * column)
        self.assertEqual("LienVoir " + URL + " avant", second)

    def test_a_cell_taller_than_a_page_is_printed_to_its_end(self):
        words = ["mot{:04d}".format(n) for n in range(2000)]
        pdf = X.Pdf("pied")
        pdf.paragraph([("Avant", {})])
        pdf.table(True, [[cell("A"), cell("B")], [cell("court"), cell(" ".join(words))], [cell("après"), cell("fin")]])
        texts = drawn(pdf)
        self.assertEqual(words, [s.strip() for _p, _x, _y, s, _r in texts if s.startswith("mot")])
        self.assertGreaterEqual(min(y for _p, _x, y, _s, _r in texts), X.MARGIN + 10)  # above the footer
        self.assertEqual({"après", "fin"}, {t[3] for t in texts[-2:]})

    def test_a_line_of_code_without_a_space_stays_on_the_page(self):
        pdf = X.Pdf("pied")
        pdf.paragraph([("x" * 400, {"code": True})], 8.5)
        self.assertEqual("x" * 400, "".join(t[3] for t in drawn(pdf)))
        self.assertLessEqual(max(t[4] for t in drawn(pdf)), X.MARGIN + X.WIDTH + 0.1)

    def test_thirty_columns_end(self):
        pdf = X.Pdf("pied")
        pdf.table(True, [[cell("W" * 200)] * 60])
        self.assertEqual(200 * 60, sum(t[3].count("W") for t in drawn(pdf)))


if __name__ == "__main__":
    unittest.main()
