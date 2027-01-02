"""Paquet IA (0.60.144, D-O-157): a wiki page handed back as HTML (.html, .htm), read with the standard library (html.parser).

read(text, key, folder, files, base, lost) -> (title, markdown, images {path: (bytes, mime)}); lost: a dict that receives « named » (the
<title>, or the only <h1>) and « said » (what was left aside, in words)

Kept: h1-h6 (h4-h6 become level 3), p, div, br, b / strong, i / em, u / ins, s / del / strike, code, sup / sub, a href (web or platform),
ul / ol / li with their levels, table / tr / th / td (first row = header), blockquote, pre, hr, img. An image is a file of the
package (src relative to the page, or to the root of the .zip) or a data: URI (PNG, JPEG, GIF, WebP). Scripts, styles, forms and
everything else are left out: the page is rebuilt from text, never from the HTML itself. A [[CODE]] typed in the text is a link.
"""
import base64
import binascii
import posixpath
import re
from html.parser import HTMLParser

from . import signs, uploads
from .aipack_tree import Tree

SILENT = {"script", "style", "noscript", "template"}  # never read by a person
SKIP = {"script", "style", "noscript", "template", "svg", "math", "iframe", "object", "button", "select", "textarea", "form"}
INLINE = {"b": "bold", "strong": "bold", "i": "italic", "em": "italic", "u": "underline", "ins": "underline",
          "s": "strike", "del": "strike", "strike": "strike", "code": "code", "kbd": "code", "tt": "code"}
DATA = re.compile(r"^data:(image/(?:png|jpeg|gif|webp));base64,(.+)$", re.S | re.I)
MAX_DATA_IMAGES = 200


class _Html(HTMLParser):
    def __init__(self, key, folder, files, base):
        super().__init__(convert_charrefs=True)
        self.tree = Tree(key)
        self.folder, self.files, self.base = folder, files, base
        self.images = {}
        self.marks = []
        self.raised = []          # stack of « sup » / « sub »
        self.links = []
        self.lists = []           # stack of [« ol » / « ul », the item being read has its first paragraph]
        self.skip = []            # the tags left out that are open
        self.h1 = 0
        self.pre = None           # text of a <pre> being read
        self.heading = None
        self.quote = 0
        self.table = None         # rows being read
        self.row = None
        self.cell = False         # a cell is open
        self.outer = []           # the tables around this one: (rows, row, cell open, its text so far)
        self.title, self.in_title = "", False
        self.count = 0

    # ------------------------------------------------------------ helpers
    def _flush(self):
        if self.table is not None:
            if self.tree.inline and not self.tree.inline[-1]["text"].endswith(" "):
                self.tree.text(" ")  # two blocks of one cell are two words, not one
            return
        if self.lists:
            before = len(self.tree.items)
            self.tree.list_item(self.lists[-1][0] == "ol", len(self.lists) - 1, more=self.lists[-1][1])
            self.lists[-1][1] = self.lists[-1][1] or len(self.tree.items) > before
        elif self.heading:
            self.tree.paragraph("heading", self.heading)
        else:
            self.tree.paragraph("quote" if self.quote else "paragraph")

    def _end_cell(self):
        if self.cell:
            self.row.append(self.tree.take())
            self.cell = False

    def _end_row(self):
        self._end_cell()
        if self.row is not None:
            self.table.append(self.row)
            self.row = None

    def _end_table(self):
        self._end_row()
        rows = self.table
        if not self.outer:
            self.tree.paragraph()  # a text written outside the cells
            self.table = None
            self.tree.table(rows)
            return
        self.table, self.row, self.cell, before = self.outer.pop()  # a cell holds text only: the table inside it becomes its text
        self.tree.inline = before + [{"type": "text", "text": " "}]
        for nodes in (c for r in rows for c in r if c):
            self.tree.inline += nodes + [{"type": "text", "text": " "}]

    def _image(self, attrs):
        src, alt = (attrs.get("src") or "").strip(), attrs.get("alt") or attrs.get("title") or ""
        data = None
        m = DATA.match(src)
        if m and self.count < MAX_DATA_IMAGES:
            try:
                data = base64.b64decode(re.sub(r"\s+", "", m.group(2)), validate=True)
            except (binascii.Error, ValueError):
                data = None
            if data and uploads.sniff_image(data):
                self.count += 1
                src = "{}/image-{}.{}".format(self.folder, self.count, uploads.IMAGE_TYPES[uploads.sniff_image(data)][0])
                self.images[src] = (data, uploads.sniff_image(data))
            else:
                self.tree.lost["image(s) illisible(s)"] += 1
                return
        elif src and not src.startswith(("http://", "https://", "//", "data:")):
            path = posixpath.normpath(posixpath.join(self.base, src.split("?")[0].split("#")[0])).lstrip("./")
            src = path if path in self.files else src.lstrip("./")
        else:
            self.tree.lost["image(s) du web"] += 1
            return  # a picture of the web is never fetched (no outbound call)
        if self.table is not None:
            self.tree.text(" ({}) ".format(alt or "image"))
            return
        self._flush()
        self.tree.image(src, alt)

    # ------------------------------------------------------------ parser
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in SKIP:
            self.skip.append([tag, False])
            return
        if self.skip:
            return
        if tag == "title":
            self.in_title = True
        elif tag == "pre":
            self._flush()
            self.pre = []
        elif tag in INLINE:
            self.marks.append(INLINE[tag])
        elif tag in ("sup", "sub"):
            self.raised.append(tag)
        elif tag == "a":
            self.links.append(attrs.get("href") or None)
        elif tag == "br":
            self.handle_data(" " if self.pre is None else "\n")
        elif tag == "img":
            self._image(attrs)
        elif tag == "hr":
            self._flush()
            self.tree.rule()
        elif re.match(r"^h[1-6]$", tag):
            self._flush()
            self.heading = min(3, int(tag[1]))
            self.h1 += tag == "h1"
        elif tag in ("ul", "ol"):
            self._flush()
            self.lists.append([tag, False])
        elif tag == "li":
            self._flush()
            if self.lists:
                self.lists[-1][1] = False
        elif tag == "blockquote":
            self._flush()
            self.quote += 1
        elif tag == "table":
            self._flush()
            if self.table is not None:
                self.outer.append((self.table, self.row, self.cell, self.tree.inline))
                self.tree.inline = []
            self.table, self.row, self.cell = [], None, False
        elif tag in ("tr", "thead", "tbody", "tfoot") and self.table is not None:  # HTML lets </td> and </tr> out
            self._end_row()
            self.row = [] if tag == "tr" else None
        elif tag in ("td", "th") and self.table is not None:
            self._end_cell()
            self.tree.paragraph()  # a text written outside the cells
            self.row, self.cell = self.row if self.row is not None else [], True
        elif tag in ("p", "div", "section", "article", "dd", "dt", "figure", "figcaption", "header", "footer", "main"):
            self._flush()

    def handle_endtag(self, tag):
        if tag in SKIP:
            if self.skip:
                self.tree.lost["texte(s) de formulaire, de dessin ou de formule"] += self.skip.pop()[1]
            return
        if self.skip:
            return
        if tag == "title":
            self.in_title = False
        elif tag == "pre" and self.pre is not None:
            text, self.pre = "".join(self.pre), None
            self.tree.code(text)
        elif tag in INLINE and INLINE[tag] in self.marks:
            self.marks.reverse()
            self.marks.remove(INLINE[tag])
            self.marks.reverse()
        elif tag in ("sup", "sub") and self.raised:
            self.raised.pop()
        elif tag == "a" and self.links:
            self.links.pop()
        elif re.match(r"^h[1-6]$", tag):
            self._flush()
            self.heading = None
        elif tag in ("ul", "ol") and self.lists:
            self._flush()
            self.lists.pop()
            if not self.lists:
                self.tree.end_list()
        elif tag == "li":
            self._flush()
        elif tag == "blockquote":
            self._flush()
            self.quote = max(0, self.quote - 1)
        elif tag in ("td", "th") and self.table is not None:
            self._end_cell()
        elif tag == "tr" and self.table is not None:
            self._end_row()
        elif tag == "caption" and self.table is not None and not self.cell:
            self.tree.paragraph()  # above the table
        elif tag == "table" and self.table is not None:
            self._end_table()
        elif tag in ("p", "div", "section", "article", "dd", "dt", "figure", "figcaption", "header", "footer", "main"):
            self._flush()

    def handle_data(self, data):
        if self.skip:
            if data.strip() and not any(tag in SILENT for tag, _said in self.skip):
                self.skip[-1][1] = True
            return
        if self.in_title:
            self.title += data
            return
        if self.pre is not None:
            self.pre.append(signs.script(data, self.raised[-1], self.pre[-1] if self.pre else "") if self.raised else data)
            return
        text = re.sub(r"\s+", " ", data)
        if text:
            href = next((h for h in reversed(self.links) if h), None)
            if self.raised:
                self.tree.script(text, self.raised[-1], self.marks, href)
            else:
                self.tree.text(text, self.marks, href)


def read(text, key, folder, files=(), base="", lost=None):
    parser = _Html(key, folder, set(files), base)
    parser.feed(str(text or ""))
    parser.close()
    while parser.table is not None:
        parser._end_table()
    parser._flush()
    md = parser.tree.markdown()
    if lost is not None:
        lost.update(named=(parser.title.strip() or (parser.tree.title if parser.h1 == 1 else ""))[:200], said=parser.tree.said())
    return (parser.title.strip() or parser.tree.title)[:200], md, parser.images
