"""« Paquet IA »: what an assistant writes is read whole, or what is left out is said (0.7.6) -- steps, signs, pictures, encodings,
small mistakes of the answer, titles, and the time a long text takes."""
import json
import re
import shutil
import subprocess
import time
import unittest
import urllib.error
import urllib.request

from core import aipack_docx, aipack_html, aipack_md, aipack_mdout, aipack_read, aipack_zip
from tests.docx_sample import docx, image, para, table
from tests.server import BASE_DIR, ServerCase
from tests.test_aipack import pack, png


def body(md):
    return aipack_md.parse(md, "AAA", resolve=lambda c: c, image=lambda s, a: {"type": "image", "id": 0, "alt": a, "src": s})[0]


def words(node):
    if isinstance(node, dict):
        return node.get("text", "") if node.get("type") in ("text", "code") else "".join(words(v) for k, v in node.items() if k != "type")
    return "".join(words(n) for n in node) if isinstance(node, list) else ""


class Steps(unittest.TestCase):
    def test_steps_apart_stay_one_list(self):
        for md, items in (("1. Ouvrir\n\n2. Attendre\n\n3. Fermer\n", 3), ("1. Lancer :\n\n```\nrun\n```\n\n2. Lire\n", 2), ("1. Un\n  - a\n  - b\n2. Deux\n", 2)):
            content = body(md)["content"]
            self.assertEqual([(b["type"], len(b["items"])) for b in content], [("ordered_list", items)], md)
        self.assertEqual(len(body("1. Un\n\n1. Autre liste\n")["content"]), 2)

    def test_the_browser_reads_them_the_same(self):
        if not shutil.which("node"):
            self.skipTest("needs Node")
        done = subprocess.run(["node", str(BASE_DIR / "tests" / "js" / "steps.js")], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(done.stdout.strip(), "steps OK", done.stderr)


class Words(unittest.TestCase):
    def test_a_word_document_keeps_its_signs_or_says_what_is_left(self):
        sym = lambda font, code: '<w:r><w:sym w:font="{}" w:char="{}"/></w:r>'.format(font, code)
        t = lambda s: '<w:r><w:t xml:space="preserve">{}</w:t></w:r>'.format(s)
        xml = para("", runs=t("Tolérance ") + sym("Symbol", "F0B1") + t(" 5 %, angle ") + sym("Symbol", "F061"))
        xml += para("", runs='<w:moveTo w:id="1" w:author="a">' + t("texte déplacé") + "</w:moveTo>")
        xml += para("", runs=t("Selon ") + '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"><m:r><m:t>x</m:t></m:r></m:oMath>' + t(" donc"))
        xml += table([["c{}".format(n) for n in range(40)]])
        lost = {}
        _title, md, _images = aipack_docx.read(docx(xml), "AAA", "files", lost)
        self.assertIn("Tolérance ± 5 %, angle α", md)
        self.assertIn("texte déplacé", md)
        self.assertIn("équation", md)
        self.assertRegex(lost["said"], "équation")
        self.assertRegex(lost["said"], "10 colonne")

    def test_a_picture_word_alone_can_draw_is_said(self):
        data = docx(image())  # its file is not in the document
        lost = {}
        aipack_docx.read(data, "AAA", "files", lost)
        self.assertRegex(lost["said"], "image")

    def test_an_html_page_without_its_closing_tags(self):
        lost = {}
        _t, md, _i = aipack_html.read("<table><tr><td>a<td>b<tr><td>c<td>d</table><p>x</p><form><input></form>", "AAA", "files", lost=lost)
        rows = next(b for b in body(md)["content"] if b["type"] == "table")["rows"]
        self.assertEqual([[words(c) for c in r] for r in rows], [["a", "b"], ["c", "d"]])

    def test_the_encoding_of_a_file(self):
        said = []
        self.assertEqual(aipack_read.decode("Débit 5 °C".encode("utf-8"), "a", said), "Débit 5 °C")
        self.assertEqual(aipack_read.decode("Débit".encode("utf-16"), "a", said), "Débit")
        self.assertEqual(aipack_read.decode(b'<meta charset="windows-1252">' + "Débit".encode("cp1252"), "a", said)[-5:], "Débit")
        self.assertEqual(said, [])
        self.assertEqual(aipack_read.decode("Débit 5 °C".encode("cp1252"), "a", said), "Débit 5 °C")
        self.assertEqual(len(said), 1)


class Prompt(unittest.TestCase):
    def test_the_colours_given_to_the_assistant_are_those_of_a_page(self):
        from modules.dynamite import content
        said = re.search(r"pastille ; couleurs ([^)]*)\)", (BASE_DIR / "core" / "aipack_prompt.py").read_text("utf-8")).group(1)
        self.assertEqual(set(said.split(", ")), set(content.STATUS_COLORS))
        self.assertEqual([n.get("color") for n in body("{{status:VU|grey}}")["content"][0]["content"]], ["gray"])


class RoundTrip(unittest.TestCase):
    def test_what_is_written_is_read_back_the_same(self):
        T = lambda s: {"type": "text", "text": s}
        P = lambda *c: {"type": "paragraph", "content": [T(x) if isinstance(x, str) else x for x in c]}
        link = lambda s, href: {"type": "text", "text": s, "marks": [{"type": "link", "href": href}]}
        blocks = [P(link("Forge [1]", "https://exemple.test/a_(b)")), P("voir [[PG-1]](texte)"), {"type": "heading", "level": 2, "content": [T("Langage C#")]},
                  {"type": "code", "lang": "", "text": "```js\nx\n```\n~~~"}, {"type": "quote", "content": [P("[!NOTE] cité")]},
                  {"type": "code", "lang": "", "text": "a\n\n\tb"}]
        for b in blocks:
            doc = {"type": "doc", "content": [b]}
            once = aipack_mdout.render(doc, lambda i: "x")
            back = body(once)
            self.assertEqual(words(back), words(doc), once)
            self.assertEqual(aipack_mdout.render(back, lambda i: "x"), once)

    def test_a_long_text_of_open_signs_is_read_at_once(self):
        start = time.time()
        for sign in ("*a ", "**a ", "`a ", "[a ", "[[", "{{", "![a](", "_a ", "~~a ", "<a "):
            body((sign * 70000)[:120000])
        self.assertLess(time.time() - start, 20)


class Answer(unittest.TestCase):
    def test_the_json_of_an_answer_that_holds_a_block_of_code(self):
        doc = {"pages": [{"title": "Procédure", "body": "Lancer :\n\n```\nrun\n```\n"}]}
        for text in ("Voici :\n\n```json\n" + json.dumps(doc, indent=1) + "\n```\n\nBonne lecture.", json.dumps(doc), "```json\n" + json.dumps(doc) + "```"):
            self.assertEqual(aipack_read.read_text(text)["doc"]["pages"][0]["body"], doc["pages"][0]["body"])

    def test_one_object_is_a_list_of_one(self):
        self.assertEqual(aipack_read.read_text('{"tests": {"title": "Chute"}}')["doc"]["tests"], [{"title": "Chute"}])
        got = aipack_read.read_zip(pack({"data/tests.json": {"title": "Chute", "requirements": ["CB-1"]}}), "AAA", {"tests", "requirements"})
        self.assertEqual(got["doc"]["tests"], [{"title": "Chute", "requirements": ["CB-1"]}])

    def test_a_section_that_is_neither_is_said(self):
        self.assertTrue(any("tests" in w for w in aipack_read.read_text('{"tests": "trois", "pages": [{"title": "A", "body": "b"}]}')["warnings"]))

    def test_the_title_of_a_page(self):
        for title in ('Guide "express"', '"Cité"', "Étape 1 : préparation # notes", "\\ barre"):
            text = aipack_zip.front("PG-1", title, "") + "texte\n"
            self.assertEqual(aipack_read.page_file("pages/PG-1 x.md", text)["title"], title)
        kept = aipack_read.page_file("pages/PG-67 Procédure dessai de vibration banc n 2 a.md", "Texte seul\n")
        self.assertNotIn("title", kept)  # a page that exists keeps the title it has
        rule = aipack_read.page_file("pages/Bilan.md", "---\nLa pompe fuit : arrêter.\n\n---\n\nSuite\n")
        self.assertIn("La pompe fuit", rule["body"])


class InTheSpace(ServerCase):
    """The preview of a real Space."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pid = cls.space("AAA")

    def send(self, data, mode="preview"):
        request = urllib.request.Request(self.admin.base + "/api/aipack/AAA/import?mode=" + mode + "&confirm=1", method="POST", data=data, headers={
            "Content-Type": "application/zip", "X-File-Name": "r.zip", "X-Requested-With": "fetch", "X-CSRF-Token": self.admin.csrf, "Origin": self.admin.base})
        try:
            with self.admin.opener.open(request) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as err:
            with err:
                self.fail(err.read().decode("utf-8"))

    def test_a_picture_is_found_however_its_name_is_written(self):
        pic = png()
        names = {"Un": ("files/mon banc.png", "files/mon%20banc.png"), "Deux": ("files/vue (1).png", "files/vue (1).png"), "Trois": ("files/été.png", "files/%C3%A9t%C3%A9.png")}
        files = {n: pic for n, _ in names.values()}
        files.update({"pages/{}.md".format(t): "Avant\n\n![Banc](" + src + ")\n" for t, (_n, src) in names.items()})
        got = self.send(pack(files), "apply")
        self.assertEqual(got["warnings"], [])
        pages = {p["title"]: p["id"] for p in self.admin("GET", "/api/dynamite/p/{}/pages".format(self.pid))[1]["pages"]}
        for title in names:
            self.assertIn('"image"', json.dumps(self.admin("GET", "/api/dynamite/p/{}/pages/{}".format(self.pid, pages[title]))[1]), title)

    def test_a_picture_the_page_cannot_show_is_said(self):
        got = self.send(pack({"files/a.png": png(), "pages/A.md": "| A |\n|---|\n| ![Banc](files/a.png) |\n\n![Autre](files/absent.png)\n"}))
        self.assertTrue(any("files/a.png" in w for w in got["warnings"]), got["warnings"])
        self.assertTrue(any("files/absent.png" in w for w in got["warnings"]), got["warnings"])

    def test_the_preview_refuses_what_the_import_refuses(self):
        heavy = png() + b"\0" * (11 * 1048576)
        got = self.send(pack({"files/a.png": heavy, "pages/A.md": "![Banc](files/a.png)\n"}))
        self.assertEqual(got["counts"]["refused"], 1)

    def test_a_field_nobody_knows_is_said(self):
        got = self.send(json.dumps({"pages": [{"title": "Champs", "body": "x", "titre_court": "y"}, "pas un objet"]}).encode("utf-8"))
        self.assertTrue(any("titre_court" in w for w in got["warnings"]), got["warnings"])

    def test_a_long_block_of_code_is_whole(self):
        code = "x = 1\n" * 5000 + "FIN"
        self.send(pack({"pages/Long.html": "<pre>" + code + "</pre>"}), "apply")
        page = next(p["id"] for p in self.admin("GET", "/api/dynamite/p/{}/pages".format(self.pid))[1]["pages"] if p["title"] == "Long")
        self.assertIn("FIN", json.dumps(self.admin("GET", "/api/dynamite/p/{}/pages/{}".format(self.pid, page))[1]))


if __name__ == "__main__":
    unittest.main()
