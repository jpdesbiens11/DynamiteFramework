"""0.7.3 (D-F-054): a number keeps its sign, its exponent and its fraction, in a PDF and when a Word or HTML page comes in."""
import unittest

from core import aipack_docx, aipack_html, signs
from modules.dynamite import export_pdf
from tests import docx_sample


class PdfTest(unittest.TestCase):
    def test_a_sign_the_font_has_not_is_said_another_way(self):
        for text, want in (("10⁶ Pa", "10^6 Pa"), ("10⁻³ m", "10^-3 m"), ("10⁻¹⁰", "10^-10"), ("10¹⁰", "10^10"), ("xⁿ⁺¹", "x^(n+1)"), ("5 m² ; 3 m³ ; 10¹²", "5 m² ; 3 m³ ; 10¹²"),
                           ("−40 °C", "-40 °C"), ("2,0 +0,3 / −0,2 mm", "2,0 +0,3 / -0,2 mm"), ("TST‑PRO‑01", "TST-PRO-01"), ("x ≠ 0", "x != 0"), ("≮ ≉", "!< !~"),
                           ("⅓ et 1⅔, ½", "1/3 et 1 2/3, ½"), ("CO₂, H₂O", "CO2, H2O"), ("10₂, xₙ₊₁, Tᵢ", "10_2, x_(n+1), T_i"), ("½″ et 3′", "½\" et 3'"),
                           ("ΔT = 5, 2πr², ρgh, σ₁ < 200", "Delta T = 5, 2 pi r², rho gh, sigma1 < 200"), ("αβ", "alpha beta"), ("√2 ; √(a+b) ; +∞", "sqrt(2) ; sqrt(a+b) ; +inf"),
                           ("5 × 10 µA, 3 Ω, 3 Ωm", "5 x 10 uA, 3 Ohm, 3 Ohm m"), ("☐ ☑ ✔ ⚠️", "[ ] [x] v (!)"), ("Łódź, Dvořák, 25℃", "Lódz, Dvorák, 25°C"),
                           ("1\u202f000", "1 000"), ("œuvre, 5 €, « ça »", "œuvre, 5 €, « ça »"), ("日", "?"), ("plain 10^6", "plain 10^6")):
            self.assertEqual(signs.for_pdf(text), want)
            self.assertEqual(signs.for_pdf(want), want)  # the writers of the PDF call it twice on the same text

    def test_every_pdf_uses_it(self):
        self.assertIs(export_pdf.clean, signs.for_pdf)
        self.assertEqual(export_pdf.pdf_string("10⁶ (−5)"), b"(10^6 \\(-5\\))")
        self.assertEqual([round(export_pdf.width(c, "R", 1000)) for c in "½²"], [834, 333])


class RunTest(unittest.TestCase):
    def test_a_raised_or_lowered_run(self):
        for before, text, side, want in (("10", "6", "sup", "⁶"), ("10", "-3", "sup", "⁻³"), ("10", "−3", "sup", "⁻³"), ("x", "n+1", "sup", "ⁿ⁺¹"), ("10", "-3,5", "sup", "^(-3,5)"), ("e", "x", "sup", "^x"),
                                         ("CO", "2", "sub", "₂"), ("T", "max", "sub", "_max"), ("a", "i,j", "sub", "_(i,j)"), ("m", " 2 ", "sup", " ² "), ("", "", "sup", ""),
                                         ("1", "er", "sup", "er"), ("2", "e", "sup", "e"), ("3", "rd", "sup", "rd"), ("n", "o", "sup", "o"), ("M", "me", "sup", "me"), ("X", "TM", "sup", "TM"), ("5", "°", "sup", "°")):
            self.assertEqual(signs.script(text, side, before), want, (before, text))


class ImportTest(unittest.TestCase):
    def test_word(self):
        run = lambda text, side="": '<w:r><w:rPr>{}</w:rPr><w:t xml:space="preserve">{}</w:t></w:r>'.format('<w:vertAlign w:val="{}"/>'.format(side) if side else "", text)
        up, down = "superscript", "subscript"
        runs = [run("Module : 5 × 10"), run("6", up), run(" Pa ; pas : 10"), run("-", up), run("3", up), run(" m ; CO"), run("2", down), run(" ; T"), run("max", down), run(" ; 1"), run("er", up),
                run(" essai à "), "<w:r><w:noBreakHyphen/></w:r>", run("40 °C"), run(" fin", "baseline")]
        page = aipack_docx.read(docx_sample.docx(docx_sample.para("", runs="".join(runs))), "AAA", "files/pages/x")[1]
        self.assertEqual(page.strip(), "Module : 5 × 10⁶ Pa ; pas : 10⁻³ m ; CO₂ ; T_max ; 1er essai à -40 °C fin")

    def test_html(self):
        page = aipack_html.read("<p>5 × 10<sup>6</sup> Pa, 10<sup>-3</sup> m, H<sub>2</sub>O, <b>x<sup>n+1</sup></b>, T<sub>max</sub>, 2<sup>e</sup></p><pre>a = 10<sup>6</sup></pre>"
                                "<table><tr><td>m<sup>4</sup></td></tr></table>", "AAA", "files/pages/x")[1]
        for kept in ("5 × 10⁶ Pa, 10⁻³ m, H₂O, **xⁿ⁺¹**, T_max, 2e", "a = 10⁶", "m⁴"):
            self.assertIn(kept, page)


if __name__ == "__main__":
    unittest.main()
