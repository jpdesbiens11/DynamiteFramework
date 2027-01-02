"""Paquet IA (0.60.144, D-O-157): a wiki page handed back as a Word document (.docx), read with the standard library.

read(data, key, folder, lost=None) -> (title, markdown, images {path: (bytes, mime)}); lost: a dict that receives « named » (the
title in the « Title » style) and « said » (what was left aside, in words)

What a page of Dynamite can hold is kept: headings (Title, Heading 1-9 by the name of their style, so « Titre 1 » of a French Word
too), paragraphs, bold / italic / underline / strike, superscripts and subscripts (written 10⁶, CO₂, T_max), links to the web or to the platform, bullet and numbered lists with their
levels (numbering.xml), tables (first row = header; merged cells left empty), quotes (« Quote » styles), code (« Code » styles),
page breaks and rules, and the pictures (word/media, PNG, JPEG, GIF, WebP) where they stand. A [[CODE]] typed in the text is a link.
Comments, headers and footers and tracked deletions are left out; an equation, a footnote, a text box or a picture in another format
too, and they are counted (« said »). A macro document is refused.
"""
import io
import posixpath
import re
import zipfile
import zlib
from xml.etree import ElementTree as ET

from . import uploads
from .aipack_tree import MAX_COLS, Tree
from .errors import ApiError

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
V = "{urn:schemas-microsoft-com:vml}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
DC = "{http://purl.org/dc/elements/1.1/}"
MAX_XML = 40 * 1048576
MAX_IMAGE, MAX_IMAGES = 20 * 1048576, 120 * 1048576  # a picture, all the pictures of one document
HEADING = re.compile(r"^(?:heading|titre|überschrift|titulo|título)\s*(\d)$", re.I)


def _xml(z, name):
    try:
        info = z.getinfo(name)
    except KeyError:
        return None
    if info.file_size > MAX_XML:
        raise ApiError(413, "Document Word trop gros ({} : plus de {} Mo de texte). Correctif : coupez-le en deux documents.".format(
            name, MAX_XML // 1048576))
    try:
        return ET.fromstring(z.read(info))
    except ET.ParseError:
        return None


def _on(el, tag):
    """A Word toggle (w:b, w:i…): present and not switched off."""
    node = el.find(W + tag) if el is not None else None
    return node is not None and node.get(W + "val", "true").lower() not in ("0", "false", "off", "none")


# « Insertion, Symbole »: the character codes of the fonts Symbol and Wingdings (0xF0xx), in Unicode
SYMBOL = dict(zip(range(0x41, 0x5B), "ΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡΣΤΥςΩΞΨΖ"))
SYMBOL.update(zip(range(0x61, 0x7B), "αβχδεφγηιϕκλμνοπθρστυϖωξψζ"))
SYMBOL.update(zip(range(0xA3, 0xC0), "≤⁄∞ƒ♣♦♥♠↔←↑→↓°±″≥×∝∂•÷≠≡≈…⏐⎯↵"))
SYMBOL.update({0x22: "∀", 0x24: "∃", 0x27: "∋", 0x2D: "−", 0x40: "≅", 0x5C: "∴", 0x5E: "⊥", 0x7E: "∼", 0xC6: "∅", 0xC7: "∩", 0xC8: "∪", 0xCE: "∈", 0xCF: "∉",
               0xD0: "∠", 0xD1: "∇", 0xD5: "∏", 0xD6: "√", 0xD7: "⋅", 0xD8: "¬", 0xD9: "∧", 0xDA: "∨", 0xDB: "⇔", 0xDC: "⇐", 0xDE: "⇒", 0xE5: "∑", 0xF2: "∫"})
WINGDINGS = {0x6C: "●", 0x6E: "■", 0x6F: "□", 0xA7: "▪", 0xA8: "☐", 0xDF: "←", 0xE0: "→", 0xE1: "↑", 0xE2: "↓", 0xFB: "✗", 0xFC: "✓", 0xFD: "☒", 0xFE: "☑"}


def _symbol(el):
    """The sign of a w:sym, or None when its font is not known here."""
    try:
        code = int(el.get(W + "char") or "", 16)
    except ValueError:
        return None
    low = code - 0xF000 if 0xF000 <= code <= 0xF0FF else code
    table = {"symbol": SYMBOL, "wingdings": WINGDINGS}.get((el.get(W + "font") or "").lower())
    if table is not None:
        return table.get(low) or (chr(low) if table is SYMBOL and 0x20 <= low < 0x40 else None)
    return None if 0xE000 <= code <= 0xF8FF or not 0x20 <= code <= 0x10FFFF or 0xD800 <= code <= 0xDFFF else chr(code)


def _inside(parent, tag):
    """The children `tag` of parent, those held by a content control too."""
    for el in parent:
        if el.tag == tag:
            yield el
        elif el.tag == W + "sdt":
            content = el.find(W + "sdtContent")
            if content is not None:
                yield from _inside(content, tag)


class _Doc:
    def __init__(self, z, key, folder):
        self.z, self.folder = z, folder
        self.tree = Tree(key)
        self.images = {}
        self.image_bytes = 0
        self.in_table = False
        self.rels = {}
        rels = _xml(z, "word/_rels/document.xml.rels")
        for rel in (rels if rels is not None else []):
            self.rels[rel.get("Id")] = (rel.get("Target") or "", rel.get("TargetMode") or "")
        self.styles = {}
        styles = _xml(z, "word/styles.xml")
        for st in (styles.iter(W + "style") if styles is not None else []):
            name = st.find(W + "name")
            self.styles[st.get(W + "styleId")] = (name.get(W + "val") if name is not None else st.get(W + "styleId") or "").lower()
        self.numbers = self._numbering()

    def _numbering(self):
        """{numId: {level: ordered}} of numbering.xml."""
        root = _xml(self.z, "word/numbering.xml")
        if root is None:
            return {}
        abstract = {}
        for ab in root.iter(W + "abstractNum"):
            levels = {}
            for lvl in ab.iter(W + "lvl"):
                fmt = lvl.find(W + "numFmt")
                levels[int(lvl.get(W + "ilvl", "0"))] = (fmt.get(W + "val") if fmt is not None else "bullet") not in ("bullet", "none")
            abstract[ab.get(W + "abstractNumId")] = levels
        out = {}
        for num in root.iter(W + "num"):
            ref = num.find(W + "abstractNumId")
            out[num.get(W + "numId")] = abstract.get(ref.get(W + "val") if ref is not None else None, {})
        return out

    # ------------------------------------------------------------ blocks
    def body(self, parent):
        for el in parent:
            if el.tag == W + "p":
                self.paragraph(el)
            elif el.tag == W + "tbl":
                self.table(el)
            elif el.tag == W + "sdt":
                content = el.find(W + "sdtContent")
                if content is not None:
                    self.body(content)

    def _style(self, ppr):
        node = ppr.find(W + "pStyle") if ppr is not None else None
        sid = node.get(W + "val") if node is not None else ""
        return self.styles.get(sid, (sid or "").lower())

    def paragraph(self, p):
        ppr = p.find(W + "pPr")
        style = self._style(ppr)
        self.runs(p)
        num = ppr.find(W + "numPr") if ppr is not None else None
        head = HEADING.match(style)
        outline = ppr.find(W + "outlineLvl") if ppr is not None else None
        if style in ("title", "titre"):
            self.tree.named = self.tree.named or "".join(n["text"] for n in self.tree.inline).strip()
            self.tree.paragraph("heading", 1)
        elif head or (outline is not None and outline.get(W + "val", "9").isdigit() and int(outline.get(W + "val")) < 3):
            self.tree.paragraph("heading", int(head.group(1)) if head else int(outline.get(W + "val")) + 1)
        elif num is not None and num.find(W + "numId") is not None and num.find(W + "numId").get(W + "val") != "0":
            nid = num.find(W + "numId").get(W + "val")
            ilvl = num.find(W + "ilvl")
            level = int(ilvl.get(W + "val", "0")) if ilvl is not None else 0
            self.tree.list_item(self.numbers.get(nid, {}).get(level, False), level)
        elif "list" in style and ("number" in style or "numéro" in style):
            self.tree.list_item(True, 0)
        elif "list" in style and ("bullet" in style or "puce" in style):
            self.tree.list_item(False, 0)
        elif "quote" in style or "citation" in style:
            self.tree.paragraph("quote")
        elif "code" in style or "preformatted" in style:
            text = "".join(n["text"] for n in self.tree.take())
            self.tree.code(text)
        else:
            self.tree.paragraph()

    def runs(self, parent, href=None):
        for el in parent:
            tag = el.tag
            if tag == W + "r":
                self.run(el, href)
            elif tag == W + "hyperlink":
                target, mode = self.rels.get(el.get(R + "id"), ("", ""))
                link = target if mode == "External" or target.startswith(("http://", "https://", "#/")) else None
                self.runs(el, link or href)
            elif tag in (W + "ins", W + "moveTo", W + "smartTag", W + "fldSimple", W + "customXml"):
                self.runs(el, href)
            elif tag == W + "sdt":
                content = el.find(W + "sdtContent")
                if content is not None:
                    self.runs(content, href)
            elif tag in (M + "oMath", M + "oMathPara"):
                count = max(1, len(el.findall(M + "oMath"))) if tag == M + "oMathPara" else 1
                self.tree.lost["équation(s)"] += count
                self.tree.text(" (équation non reprise) ")

    def run(self, r, href):
        rpr = r.find(W + "rPr")
        marks = [m for m, tags in (("bold", ("b",)), ("italic", ("i",)), ("strike", ("strike", "dstrike"))) if any(_on(rpr, t) for t in tags)]
        u = rpr.find(W + "u") if rpr is not None else None
        if u is not None and u.get(W + "val", "single") != "none" and not href:
            marks.append("underline")
        font = rpr.find(W + "rFonts") if rpr is not None else None
        if font is not None and any("mono" in (font.get(W + k) or "").lower() or "courier" in (font.get(W + k) or "").lower()
                                    or "consolas" in (font.get(W + k) or "").lower() for k in ("ascii", "hAnsi")):
            marks.append("code")
        raised = rpr.find(W + "vertAlign") if rpr is not None else None
        side = {"superscript": "sup", "subscript": "sub"}.get(raised.get(W + "val")) if raised is not None else None
        for el in r:
            if el.tag == W + "t" and side:
                self.tree.script(el.text, side, marks, href)
            elif el.tag == W + "t":
                self.tree.text(el.text or "", marks, href)
            elif el.tag == W + "noBreakHyphen":  # the minus of « -40 °C » that Word keeps on one line
                self.tree.text("-", marks, href)
            elif el.tag == W + "sym":
                sign = _symbol(el)
                if sign is None:
                    self.tree.lost["symbole(s) d'une police que la page n'a pas"] += 1
                self.tree.text(sign or "�", marks, href)
            elif el.tag in (W + "footnoteReference", W + "endnoteReference"):
                self.tree.lost["note(s) de bas de page"] += 1
            elif el.tag == MC + "AlternateContent" and next(el.iter(W + "txbxContent"), None) is not None:
                self.tree.lost["zone(s) de texte"] += 1
            elif el.tag in (W + "tab", W + "br", W + "cr"):
                if el.tag == W + "br" and el.get(W + "type") == "page":
                    continue
                self.tree.text(" ", marks, href)
            elif el.tag in (W + "drawing", W + "pict", W + "object"):
                self.picture(el)

    def picture(self, el):
        alt = ""
        for prop in el.iter():
            if prop.tag.endswith("}docPr"):
                alt = prop.get("descr") or prop.get("title") or prop.get("name") or ""
                break
        ids = [b.get(R + "embed") for b in el.iter(A + "blip")] + [b.get(R + "id") for b in el.iter(V + "imagedata")]
        for rid in [i for i in ids if i][:1]:
            target = self.rels.get(rid, ("", ""))[0]
            name = posixpath.normpath(target.lstrip("/") if target.startswith(("/", "word/")) else "word/" + target)
            try:
                info = self.z.getinfo(name)
            except KeyError:
                self.tree.lost["image(s) absente(s) du fichier Word"] += 1
                continue
            if info.file_size > MAX_IMAGE or self.image_bytes + info.file_size > MAX_IMAGES:
                self.tree.text(" ({} : image trop grosse, laissée de côté) ".format(alt or name.rsplit("/", 1)[-1]))
                continue
            data = self.z.read(info)
            self.image_bytes += len(data)
            mime = uploads.sniff_image(data)
            if not mime:
                self.tree.lost["image(s) EMF, WMF ou d'un autre format"] += 1  # not a picture a page shows
                self.tree.text(" ({} : image non reprise) ".format(alt or name.rsplit("/", 1)[-1]))
                continue
            if self.in_table:  # a table cell of a page holds text only
                self.tree.text(" ({}) ".format(alt or "image"))
                continue
            path = "{}/{}".format(self.folder, name.rsplit("/", 1)[-1])
            self.images[path] = (data, mime)
            self.tree.image(path, alt)  # the text before it stays a paragraph above the picture

    def table(self, tbl):
        self.in_table, outer = True, self.in_table
        try:
            self._table(tbl)
        finally:
            self.in_table = outer

    def _table(self, tbl):
        rows = []
        for tr in _inside(tbl, W + "tr"):
            cells = []
            for tc in _inside(tr, W + "tc"):
                merge = tc.find(W + "tcPr/" + W + "vMerge")
                keep = self.tree.inline
                self.tree.inline = []
                if merge is None or merge.get(W + "val") == "restart":
                    for k, p in enumerate(tc.iter(W + "p")):
                        if k:
                            self.tree.text(" ")
                        self.runs(p)
                cells.append(self.tree.take())
                self.tree.inline = keep
                span = tc.find(W + "tcPr/" + W + "gridSpan")
                cells += [[] for _ in range(min(int(span.get(W + "val", "1")[:6]), MAX_COLS) - 1 if span is not None and span.get(W + "val", "1").isdigit() else 0)]
            rows.append(cells)
        self.tree.table(rows)


def read(data, key, folder, lost=None):
    try:
        return _read(data, key, folder, lost if lost is not None else {})
    except (zipfile.BadZipFile, zlib.error, EOFError, OSError, RuntimeError, NotImplementedError, ValueError, KeyError, MemoryError):
        raise ApiError(415, "Document Word illisible. Correctif : enregistrez-le en .docx (Word 2007 et plus), ou en .md.")


def _read(data, key, folder, lost):
    z = zipfile.ZipFile(io.BytesIO(data))
    names = z.namelist()
    if any(n.lower().endswith("vbaproject.bin") for n in names):
        raise ApiError(400, "Document Word avec macros refusé. Correctif : enregistrez-le en .docx sans macros.")
    root = _xml(z, "word/document.xml")
    if root is None or root.find(W + "body") is None:
        raise ApiError(415, "Ce n'est pas un document Word (.docx). Correctif : enregistrez-le en .docx, ou en .md.")
    doc = _Doc(z, key, folder)
    doc.body(root.find(W + "body"))
    title = ""
    core = _xml(z, "docProps/core.xml")
    if core is not None and core.find(DC + "title") is not None:
        title = (core.find(DC + "title").text or "").strip()
    md = doc.tree.markdown()
    lost.update(named=doc.tree.named[:200], said=doc.tree.said())
    return (title or doc.tree.title)[:200], md, doc.images
