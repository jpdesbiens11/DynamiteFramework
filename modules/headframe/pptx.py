"""A PowerPoint file from the slides of deck.py (0.2.0, D-F-020), written with the standard library: real titles, real tables, real text
boxes and shapes -- the team can change every word in PowerPoint, LibreOffice Impress or Google Slides. No picture, no link.

  build(slides, words, meta) -> bytes      words: {French: other language} for an interface in English (the screen sends what it shows)
Sizes are in EMU (914400 an inch); `Sheet` keeps a cursor and lays the blocks one under the other, each one measuring itself first. When
they go past the foot of the page, they are drawn again with smaller letters (0.2.1, D-F-025).
"""
import io
import math
import re
import zipfile

from core import xmltext

IN = 914400
W, H = int(13.333 * IN), int(7.5 * IN)
LEFT, WIDE = int(0.6 * IN), W - int(1.2 * IN)
BOTTOM = int(6.95 * IN)
C = {"ink": "1B2733", "muted": "566473", "line": "CBD3DC", "soft": "EEF2F6", "paper": "FFFFFF", "blue": "257DE0", "orange": "D9561C",
     "good": "1E7F4F", "bad": "B3261E", "warn": "8A5A00", "mark": "FFF3C4"}
ACTOR = {"human": "257DE0", "both": "F47230", "ai": "00B894", "auto": "F2A600"}  # the validated set of the screen (D-F-010)
FONT = "Segoe UI"
OWN = {"builds": "Ce qu'on construit", "client": "Pour le client", "audience": "Présenté à", "more": "de plus dans l'outil"}  # the words the file adds
NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def esc(text):
    return xmltext.clean(str(text)).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _width(text, pt, bold=False):
    """Width of a line of text, in EMU: a fair guess for a sans serif, slightly wide on purpose."""
    return sum(0.33 if ch in " .,:;ilIjtf'’!|()" else 0.9 if ch in "mwMW%" else 0.68 if ch.isupper() or ch.isdigit() else 0.54 for ch in text) * pt * 12700 * (1.07 if bold else 1)


def lines(text, width, pt, bold=False):
    """How many lines the text takes in this width."""
    count, room = 1, 0.0
    for word in str(text).split() or [""]:
        w = _width(word + " ", pt, bold)
        if room and room + w > width:
            count, room = count + 1, 0.0
        count += int(w // width) if w > width else 0
        room += w
    return count


def _run(text, pt, color="ink", bold=False):
    return ('<a:r><a:rPr lang="fr-CA" sz="{}"{} dirty="0"><a:solidFill><a:srgbClr val="{}"/></a:solidFill></a:rPr><a:t>{}</a:t></a:r>'
            .format(int(pt * 100), ' b="1"' if bold else "", C.get(color, color), esc(text)))


def _para(runs, align="l", after=0):
    return '<a:p><a:pPr algn="{}"><a:spcBef><a:spcPts val="0"/></a:spcBef><a:spcAft><a:spcPts val="{}"/></a:spcAft></a:pPr>{}</a:p>'.format(align, after * 100, "".join(runs))


class Sheet:
    """One slide being drawn."""

    def __init__(self, words):
        self.words, self.shapes, self.n, self.y = words, [], 1, 0
        self.top, self.k = 0, 1.0  # under `top`, every height and every letter is multiplied by k; the widths stay

    def at(self, y):
        return int(self.top + (y - self.top) * self.k)

    def run(self, text, pt, color="ink", bold=False):
        return _run(text, pt * self.k, color, bold)

    def t(self, text):
        """The text in the language of the reader; a list « a · b » or a number inside a known sentence is the business of the screen."""
        return self.words.get(text, text)

    def _id(self):
        self.n += 1
        return self.n

    def text(self, x, y, w, h, paras, anchor="t", name="Texte", ph=""):
        i = self._id()
        self.shapes.append(
            '<p:sp><p:nvSpPr><p:cNvPr id="{0}" name="{1} {0}"/><p:cNvSpPr{2}/><p:nvPr>{3}</p:nvPr></p:nvSpPr><p:spPr><a:xfrm><a:off x="{4}" y="{5}"/><a:ext cx="{6}" cy="{7}"/></a:xfrm>'
            '{8}</p:spPr><p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="{9}"><a:normAutofit/></a:bodyPr><a:lstStyle/>{10}</p:txBody></p:sp>'.format(
                i, name, "" if ph else ' txBox="1"', '<p:ph type="{}"/>'.format(ph) if ph else "", int(x), self.at(y), int(w), int(h * self.k),
                "" if ph else '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/>', anchor, "".join(paras)))

    def box(self, x, y, w, h, fill=None, stroke=None, width=1.0, shape="rect", dash=False, name="Forme"):
        i = self._id()
        self.shapes.append(
            '<p:sp><p:nvSpPr><p:cNvPr id="{0}" name="{1} {0}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{2}" y="{3}"/><a:ext cx="{4}" cy="{5}"/></a:xfrm>'
            '<a:prstGeom prst="{6}"><a:avLst/></a:prstGeom>{7}{8}</p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="fr-CA"/></a:p></p:txBody></p:sp>'.format(
                i, name, int(x), self.at(y), max(1, int(w)), max(1, int(h * self.k)), shape, '<a:solidFill><a:srgbClr val="{}"/></a:solidFill>'.format(C.get(fill, fill)) if fill else "<a:noFill/>",
                '<a:ln w="{}"><a:solidFill><a:srgbClr val="{}"/></a:solidFill>{}</a:ln>'.format(int(width * 12700), C.get(stroke, stroke), '<a:prstDash val="dash"/>' if dash else "")
                if stroke else "<a:ln><a:noFill/></a:ln>"))

    def line(self, x1, y1, x2, y2, color="muted", width=1.5, dash=False):
        i = self._id()
        flip = ' flipV="1"' if (x2 - x1) * (y2 - y1) < 0 else ""
        self.shapes.append(
            '<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{0}" name="Trait {0}"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr><p:spPr><a:xfrm{1}><a:off x="{2}" y="{3}"/><a:ext cx="{4}" cy="{5}"/></a:xfrm>'
            '<a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:ln w="{6}"><a:solidFill><a:srgbClr val="{7}"/></a:solidFill>{8}</a:ln></p:spPr></p:cxnSp>'.format(
                i, flip, int(min(x1, x2)), int(min(y1, y2)), int(abs(x2 - x1)), int(abs(y2 - y1)), int(width * 12700), C.get(color, color), '<a:prstDash val="dash"/>' if dash else ""))

    # ---------------------------------------------------------------- the blocks; each one moves the cursor under itself
    def blocks(self, items):
        for b in items:
            if b["type"] in CONTENT:
                getattr(self, b["type"])(b)

    def heading(self, text):
        self.text(LEFT, self.y, WIDE, 0.3 * IN, [_para([self.run(self.t(text), 14, bold=True)])])
        self.y += int(0.36 * IN)

    def big(self, b):
        rows = [row for row in self.t(b["text"]).split("\n") if row.strip()]
        pt = 24 if len(b["text"]) < 180 and len(rows) < 3 else 18
        h = (sum(lines(row, WIDE - 0.5 * IN, pt, True) for row in rows) * pt * 1.3 + 5 * (len(rows) - 1)) * 12700 + 0.36 * IN
        self.box(LEFT, self.y, WIDE, h, "soft", name="Fond")
        self.box(LEFT, self.y, 0.08 * IN, h, "blue", name="Repère")
        self.text(LEFT + 0.3 * IN, self.y, WIDE - 0.5 * IN, h, [_para([self.run(row, pt, bold=True)], after=5 if row is not rows[-1] else 0) for row in rows], "ctr")
        self.y += int(h + 0.25 * IN)

    def tiles(self, b):
        items, per = b["items"], 3
        gap, h = 0.2 * IN, 1.2 * IN
        w = (WIDE - (per - 1) * gap) / per
        for k, item in enumerate(items):
            x, y = LEFT + (k % per) * (w + gap), self.y + (k // per) * (h + gap)
            self.box(x, y, w, h, "paper", "line", name="Carte")
            tone = item["tone"] if item["tone"] in ("good", "bad") else "ink"
            self.text(x + 0.18 * IN, y + 0.12 * IN, w - 0.36 * IN, h - 0.2 * IN, [
                _para([self.run(self.t(item["label"]), 12, "muted")], after=2), _para([self.run(self.t(item["value"]), 26, tone, True)], after=1), _para([self.run(self.t(item["sub"]), 11, "muted")])])
        self.y += int(math.ceil(len(items) / per) * (h + gap) + 0.08 * IN)

    def bars(self, b):
        if b.get("title"):
            self.heading(b["title"])
        label, room, h = 3.1 * IN, WIDE - 5.0 * IN, 0.3 * IN
        for item in b["items"]:
            self.text(LEFT, self.y, label - 0.15 * IN, h, [_para([self.run(self.t(item["label"]), 12.5)])], "ctr")
            if item["value"]:
                self.box(LEFT + label, self.y + 0.05 * IN, max(0.04 * IN, room * item["value"] / 100.0), h - 0.1 * IN, "blue", name="Barre")
            self.text(LEFT + label + room * item["value"] / 100.0 + 0.12 * IN, self.y, 1.7 * IN, h, [_para([self.run(self.t(item["text"]), 12.5, bold=True)])], "ctr")
            self.y += int(h + 0.04 * IN)
        self.y += int(0.2 * IN)

    def shares(self, b):
        self.heading(b["title"])
        label, room, h, seen = 1.7 * IN, WIDE - 3.3 * IN, 0.36 * IN, {}
        top = max(sum(p["value"] for p in r["parts"]) for r in b["rows"]) or 1
        for r in b["rows"]:
            x = LEFT + label
            self.text(LEFT, self.y, label - 0.1 * IN, h, [_para([self.run(self.t(r["label"]), 12.5)])], "ctr")
            for p in r["parts"]:
                w = room * p["value"] / top
                self.box(x, self.y + 0.04 * IN, max(0.03 * IN, w - 0.03 * IN), h - 0.08 * IN, ACTOR[p["key"]], name="Part")
                x += w
                seen[p["key"]] = p["label"]
            self.text(x + 0.1 * IN, self.y, 1.45 * IN, h, [_para([self.run(self.t(r["total"]), 12.5, bold=True)])], "ctr")
            self.y += int(h + 0.06 * IN)
        x = LEFT + label
        for key in ACTOR:
            if key in seen:
                word = self.t(seen[key])
                self.box(x, self.y + 0.1 * IN, 0.13 * IN, 0.13 * IN, ACTOR[key], name="Légende")
                self.text(x + 0.2 * IN, self.y, 2 * IN, 0.33 * IN, [_para([self.run(word, 11, "muted")])], "ctr")
                x += _width(word, 11) + 0.55 * IN
        self.y += int(0.5 * IN)

    def table(self, b):
        pt, pad = 12, 0.08 * IN
        total = float(sum(b["wide"]))
        cols = [int(WIDE * w / total) for w in b["wide"]]
        head = [self.t(h) for h in b["head"]]
        numeric = [all(r[i]["num"] for r in b["rows"]) for i in range(len(head))]
        after = [numeric[i] and i + 1 < len(head) and not numeric[i + 1] for i in range(len(head))]  # room between a number and the words that follow
        room = [w - 2.4 * pad - (0.22 * IN if after[i] else 0) for i, w in enumerate(cols)]

        def height(cells, bold=False, subs=()):
            under = [lines(t, room[i], 9.5) * 9.5 if t else 0 for i, t in enumerate(subs)] or [0] * len(cells)
            return max(lines(t, room[i], pt, bold) * pt + under[i] for i, t in enumerate(cells)) * 1.28 * 12700 + 1.5 * pad

        def cell(i, paras, fill="", rule="line"):
            edge = "".join('<a:{} w="0"><a:noFill/></a:{}>'.format(s, s) for s in ("lnL", "lnR", "lnT"))
            edge += '<a:lnB w="9525"><a:solidFill><a:srgbClr val="{}"/></a:solidFill></a:lnB>'.format(C[rule])
            return ('<a:tc><a:txBody><a:bodyPr/><a:lstStyle/>{}</a:txBody><a:tcPr marL="{p}" marR="{r}" marT="{q}" marB="{q}" anchor="ctr">{}{}</a:tcPr></a:tc>'.format(
                paras, edge, '<a:solidFill><a:srgbClr val="{}"/></a:solidFill>'.format(C[fill]) if fill else "<a:noFill/>", p=int(pad), q=int(pad * 0.6 * self.k),
                r=int(pad + (0.22 * IN if after[i] else 0))))
        out, heights = [], [height(head, True)]
        out.append('<a:tr h="{}">{}</a:tr>'.format(int(heights[0] * self.k), "".join(cell(i, _para([self.run(h, 11, "muted", True)], "r" if numeric[i] else "l"), rule="muted") for i, h in enumerate(head))))
        for n, r in enumerate(b["rows"]):
            texts = [(c["code"] + "  " if c["code"] else "") + self.t(c["text"]) for c in r]
            heights.append(height(texts, subs=[self.t(c["sub"]) for c in r]))
            marked = n in b.get("marked", ())
            out.append('<a:tr h="{}">{}</a:tr>'.format(int(heights[-1] * self.k), "".join(cell(i, _para(
                ([self.run(c["code"] + "  ", 10, "muted")] if c["code"] else []) + [self.run(self.t(c["text"]), pt, c["tone"] if c["tone"] in ("good", "bad", "warn") else "ink", marked or bool(c["tone"]))],
                "r" if numeric[i] else "l") + (_para([self.run(self.t(c["sub"]), 9.5, "muted")], "r" if numeric[i] else "l") if c["sub"] else ""), "mark" if marked else "") for i, c in enumerate(r))))
        i, h = self._id(), sum(heights)
        self.shapes.append(
            '<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{0}" name="Tableau {0}"/><p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
            '<p:xfrm><a:off x="{1}" y="{2}"/><a:ext cx="{3}" cy="{4}"/></p:xfrm><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table">'
            '<a:tbl><a:tblPr firstRow="1"/><a:tblGrid>{5}</a:tblGrid>{6}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>'.format(
                i, LEFT, self.at(self.y), sum(cols), int(h * self.k), "".join('<a:gridCol w="{}"/>'.format(c) for c in cols), "".join(out)))
        self.y += int(h + 0.25 * IN)

    def more(self, b):
        self.y -= int(0.12 * IN)
        self.text(LEFT, self.y, WIDE, 0.25 * IN, [_para([self.run("+ {} ".format(b["count"]), 11, "muted"), self.run(self.t(OWN["more"]), 11, "muted")])])
        self.y += int(0.36 * IN)

    def list(self, b):
        if b.get("title"):
            self.heading(b["title"])
        for item in b["items"]:
            text, label = self.t(item["text"]), self.t(item.get("label") or "")
            h = lines("  ".join((label, item["code"], text)), WIDE - 0.3 * IN, 13) * 13 * 1.3 * 12700 + 0.08 * IN
            self.box(LEFT + 0.02 * IN, self.y + 0.09 * IN, 0.07 * IN, 0.07 * IN, "blue", shape="ellipse", name="Puce")
            self.text(LEFT + 0.25 * IN, self.y, WIDE - 0.3 * IN, h, [_para(([self.run(label + "  ", 13, "muted")] if label else []) + ([self.run(item["code"] + "  ", 11, "muted", True)] if item["code"] else []) + [self.run(text, 13)])])
            self.y += int(h)
        self.y += int(0.18 * IN)

    def columns(self, b):
        """Columns side by side (0.3.0, D-F-027). « stairs »: the first line on the ground, each next one a step higher; « fence »: a dashed
        edge around a place apart."""
        gap, top, foot = 0.4 * IN, self.y, 0
        w = (WIDE - (len(b["columns"]) - 1) * gap) / len(b["columns"])
        for n, c in enumerate(b["columns"]):
            fence = 0.2 * IN if c["shape"] == "fence" else 0
            x, room, self.y = LEFT + n * (w + gap) + fence, w - 2 * fence, top + 0.8 * fence
            for text, more, pt, color, bold in ((self.t(c["title"]), "" if c["count"] is None else "  {}".format(c["count"]), 15, "ink", True), (self.t(c["lead"]), "", 12, "muted", False)):
                if text:
                    h = lines(text + more, room, pt, bold) * pt * 1.3 * 12700
                    self.text(x, self.y, room, h, [_para([self.run(text, pt, color, bold)] + ([self.run(more, pt, "muted", True)] if more else []))])
                    self.y += int(h + 0.04 * IN)
            self.y += int(0.08 * IN)
            (self._stairs if c["shape"] == "stairs" else self._lines)(c["items"], x, room)
            if c["more"]:
                self.text(x, self.y, room, 0.25 * IN, [_para([self.run("+ {} ".format(c["more"]), 11, "muted"), self.run(self.t(OWN["more"]), 11, "muted")])])
                self.y += int(0.27 * IN)
            if fence:
                self.y += int(0.6 * fence)
                self.box(x - fence, top, w, self.y - top, None, "orange", 1.5, dash=True, name="Clôture")
            foot = max(foot, self.y)
        self.y = int(foot + 0.22 * IN)

    def _lines(self, items, x, room):
        for i in items:
            text, label, after = self.t(i["text"]), self.t(i["label"]), self.t(i["sub"])
            h = lines("  ".join((label, i["code"], text, after)), room, 13) * 13 * 1.28 * 12700 + 0.07 * IN
            self.text(x, self.y, room, h, [_para(([self.run(label + "  ", 13, "muted")] if label else []) + ([self.run(i["code"] + "  ", 11, "muted", True)] if i["code"] else [])
                                                 + [self.run(text, 13, "bad" if i["tone"] == "bad" else "ink", bool(i["tone"]))] + ([self.run("  " + after, 11, "muted")] if after else []))])
            self.y += int(h)

    def _stairs(self, items, x, room):
        rise, gap, pad = min(0.55 * IN, 0.45 * room / max(1, len(items))), 0.07 * IN, 0.14 * IN
        heights = [lines("  ".join((i["code"], self.t(i["text"]))), room - k * rise - 2 * pad, 13) * 13 * 1.28 * 12700 + (0.2 * IN if i["sub"] else 0) + 0.24 * IN for k, i in enumerate(items)]
        self.y += int(sum(heights) + gap * len(items))
        y = self.y
        for k, (i, h) in enumerate(zip(items, heights)):
            y -= h + gap
            self.box(x + k * rise, y, room - k * rise, h, "soft", name="Marche")
            self.box(x + k * rise, y, room - k * rise, 0.06 * IN, {"good": "good", "now": "blue"}.get(i["tone"], "muted"), name="Dessus")
            self.text(x + k * rise + pad, y + 0.06 * IN, room - k * rise - 2 * pad, h - 0.06 * IN, [
                _para(([self.run(i["code"] + "  ", 11, "muted", True)] if i["code"] else []) + [self.run(self.t(i["text"]), 13, bold=i["tone"] == "now")])]
                + ([_para([self.run(self.t(i["sub"]), 11, "muted")])] if i["sub"] else []), "ctr")

    def scaffold(self, b):
        """The processes as a scaffold (D-F-006): one floor per function of the company, the first one on the ground; in a company with many
        functions, one line per function (scaffold.for_slide). A state is a colour and its word."""
        levels = b["scaffold"]["levels"]
        x0, x1, ground = 7.1 * IN, W - 0.6 * IN, 6.35 * IN
        floors, full = max(3, len(levels)), any(len(level["bays"]) > 2 for level in levels)
        h = min((1.6 if full else 1.25) * IN, (ground - 1.1 * IN) / floors)
        colors = {"done": "7FD1A6", "active": "FFC94D", "planned": "A9B7C6", "todo": "7C8B9B"}
        for k in range(floors):
            level = levels[k] if k < len(levels) else {"area": "", "bays": [], "state": "todo"}
            y = ground - k * h
            color = colors[level["state"]] if level["bays"] else "55636F"
            for x in (x0, x0 + 0.55 * IN, x1 - 0.55 * IN, x1):
                self.line(x, y - h, x, y, "8D9BA9" if level["bays"] else "55636F", 2.25, not level["bays"])
            for x in (x0, x1 - 0.55 * IN):
                self.line(x, y, x + 0.55 * IN, y - h, "66747F", 1)
                self.line(x, y - h, x + 0.55 * IN, y, "66747F", 1)
            self.box(x0 - 0.08 * IN, y - 0.05 * IN, x1 - x0 + 0.16 * IN, 0.1 * IN, color, name="Plancher")
            if level["bays"]:
                head = [_para([_run("{} · {}".format(self.t(level["area"]), self.t(level["word"])), 10.5, "B9C4CF")], after=1)] if level["area"] else []
                self.text(x0 + 0.65 * IN, y - h + 0.08 * IN, x1 - x0 - 1.3 * IN, h - 0.2 * IN, head + [
                    _para([_run(self.t(z["name"])[:60], 13, "FFFFFF", True)] + ([] if head else [_run("   " + self.t(z["word"]), 10.5, "B9C4CF")])) for z in level["bays"]], "b")


CONTENT = ("big", "tiles", "bars", "shares", "table", "more", "list", "columns")


def _slide(slide, words, number):
    s = Sheet(words)
    if slide["key"] == "cover":
        s.scaffold(slide["blocks"][0])
        s.box(LEFT, 1.15 * IN, 0.9 * IN, 0.09 * IN, "FFC94D", name="Repère")
        title = s.t(slide["title"])
        pt = 34 if len(title) < 70 else 27 if len(title) < 140 else 21
        s.text(LEFT, 1.45 * IN, 6.1 * IN, 2.6 * IN, [_para([_run(title, pt, "FFFFFF", True)])], name="Titre", ph="title")
        facts = [(label, value) for label, value in ((OWN["builds"], slide["lead"]), (OWN["client"], slide["client"]), (OWN["audience"], slide["audience"])) if value]
        s.text(LEFT, 4.35 * IN, 6.0 * IN, 2.0 * IN, [_para([_run(s.t(label) + "  ", 12, "B9C4CF"), _run(s.t(value), 15, "FFFFFF")], after=5) for label, value in facts]
               + [_para([_run(slide["date"], 12, "B9C4CF")])])
        return _sheet_xml(s, "1B2733")
    s.text(LEFT, 0.42 * IN, WIDE, 0.55 * IN, [_para([_run(s.t(slide["title"]), 28, bold=True)])], "b", "Titre", "title")
    s.y = int(1.1 * IN)
    if slide["lead"]:
        s.text(LEFT, s.y, WIDE, 0.36 * IN, [_para([_run(s.t(slide["lead"]), 14, "muted")])])
        s.y += int((0.3 * lines(s.t(slide["lead"]), WIDE, 14) + 0.2) * IN)
    s.top, drawn = s.y, len(s.shapes)
    s.blocks(slide["blocks"])
    end = s.y - 0.2 * IN  # the space under the last block may touch the foot
    if end > BOTTOM:
        s.k, s.y = (BOTTOM - s.top) / float(end - s.top), s.top
        del s.shapes[drawn:]
        s.blocks(slide["blocks"])
        s.k = 1.0
    foot = [_run(s.t(slide["note"]), 10.5, "muted")] if slide.get("note") else [_run("Dynamite Framework", 10.5, "muted")]
    s.text(LEFT, BOTTOM, WIDE - 0.8 * IN, 0.3 * IN, [_para(foot)], "ctr")
    s.text(W - LEFT - 0.6 * IN, BOTTOM, 0.6 * IN, 0.3 * IN, ['<a:p><a:pPr algn="r"/><a:fld id="{{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}}" type="slidenum"><a:rPr lang="fr-CA" sz="1050"/><a:t>{}</a:t></a:fld></a:p>'.format(number)], "ctr", "Numéro")
    return _sheet_xml(s)


def _sheet_xml(s, back=""):
    bg = '<p:bg><p:bgPr><a:solidFill><a:srgbClr val="{}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'.format(back) if back else ""
    return (HEAD + '<p:sld {}><p:cSld>{}<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>{}</p:spTree></p:cSld>'
            '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'.format(NS, bg, "".join(s.shapes)))


def _rels(items):
    return HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{}</Relationships>'.format(
        "".join('<Relationship Id="rId{}" Type="{}" Target="{}"/>'.format(n, kind, target) for n, (kind, target) in enumerate(items, start=1)))


def _theme():
    colors = (("dk1", C["ink"]), ("lt1", "FFFFFF"), ("dk2", "33414F"), ("lt2", C["soft"]), ("accent1", C["blue"]), ("accent2", "F47230"), ("accent3", "00B894"),
              ("accent4", "F2A600"), ("accent5", C["good"]), ("accent6", C["bad"]), ("hlink", C["blue"]), ("folHlink", C["muted"]))
    fill = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    return (HEAD + '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Dynamite Framework"><a:themeElements><a:clrScheme name="Dynamite">{}</a:clrScheme>'
            '<a:fontScheme name="Dynamite"><a:majorFont><a:latin typeface="{f}"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont><a:minorFont><a:latin typeface="{f}"/><a:ea typeface=""/>'
            '<a:cs typeface=""/></a:minorFont></a:fontScheme><a:fmtScheme name="Dynamite"><a:fillStyleLst>{s}{s}{s}</a:fillStyleLst><a:lnStyleLst>{l}{l}{l}</a:lnStyleLst>'
            '<a:effectStyleLst>{e}{e}{e}</a:effectStyleLst><a:bgFillStyleLst>{s}{s}{s}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>').format(
        "".join('<a:{0}><a:srgbClr val="{1}"/></a:{0}>'.format(k, v) for k, v in colors), f=FONT, s=fill, l='<a:ln w="9525">{}</a:ln>'.format(fill),
        e="<a:effectStyle><a:effectLst/></a:effectStyle>")


TREE = '<p:cSld{}><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>{}</p:spTree></p:cSld>'
TITLE = ('<p:sp><p:nvSpPr><p:cNvPr id="2" name="Titre"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr><p:spPr><a:xfrm><a:off x="{}" y="{}"/>'
         '<a:ext cx="{}" cy="{}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0" anchor="b"><a:normAutofit/></a:bodyPr>'
         '<a:lstStyle/><a:p><a:r><a:rPr lang="fr-CA"/><a:t>Titre</a:t></a:r></a:p></p:txBody></p:sp>').format(LEFT, int(0.42 * IN), WIDE, int(0.55 * IN))


def _master():
    level = '<a:lvl1pPr algn="l"><a:defRPr sz="{}"{}><a:solidFill><a:schemeClr val="tx1"/></a:solidFill><a:latin typeface="+mj-lt"/></a:defRPr></a:lvl1pPr>'
    return (HEAD + '<p:sldMaster {}>{}<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" '
            'accent6="accent6" hlink="hlink" folHlink="folHlink"/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle>{}</p:titleStyle>'
            '<p:bodyStyle>{}</p:bodyStyle><p:otherStyle/></p:txStyles></p:sldMaster>').format(
        NS, TREE.format("", TITLE).replace("<p:spTree>", '<p:bg><p:bgPr><a:solidFill><a:schemeClr val="bg1"/></a:solidFill><a:effectLst/></p:bgPr></p:bg><p:spTree>', 1),
        level.format(2800, ' b="1"'), level.format(1400, ""))


def build(slides, words=None, title="Stratégie", when="2026-01-01T00:00:00Z"):
    words = words or {}
    types = [("/ppt/presentation.xml", "presentationml.presentation.main"), ("/ppt/slideMasters/slideMaster1.xml", "presentationml.slideMaster"),
             ("/ppt/slideLayouts/slideLayout1.xml", "presentationml.slideLayout"), ("/ppt/theme/theme1.xml", "theme")]
    types += [("/ppt/slides/slide{}.xml".format(n), "presentationml.slide") for n in range(1, len(slides) + 1)]
    over = "".join('<Override PartName="{}" ContentType="application/vnd.openxmlformats-officedocument.{}+xml"/>'.format(p, t) for p, t in types)
    files = {
        "[Content_Types].xml": HEAD + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>{}<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>'.format(over),
        "_rels/.rels": _rels([(REL + "/officeDocument", "ppt/presentation.xml"), ("http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "docProps/core.xml")]),
        "docProps/core.xml": HEAD + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>{}</dc:title><dc:creator>Dynamite Framework</dc:creator>'
        '<dcterms:created xsi:type="dcterms:W3CDTF">{}</dcterms:created></cp:coreProperties>'.format(esc(title), re.sub(r"[^0-9TZ:-]", "", when)),
        "ppt/presentation.xml": HEAD + '<p:presentation {} saveSubsetFonts="1"><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst>{}</p:sldIdLst>'
        '<p:sldSz cx="{}" cy="{}"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>'.format(
            NS, "".join('<p:sldId id="{}" r:id="rId{}"/>'.format(256 + n, n + 2) for n in range(len(slides))), W, H),
        "ppt/_rels/presentation.xml.rels": _rels([(REL + "/slideMaster", "slideMasters/slideMaster1.xml")] + [(REL + "/slide", "slides/slide{}.xml".format(n)) for n in range(1, len(slides) + 1)]
                                                 + [(REL + "/theme", "theme/theme1.xml")]),
        "ppt/slideMasters/slideMaster1.xml": _master(),
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": _rels([(REL + "/slideLayout", "../slideLayouts/slideLayout1.xml"), (REL + "/theme", "../theme/theme1.xml")]),
        "ppt/slideLayouts/slideLayout1.xml": HEAD + '<p:sldLayout {} type="titleOnly" preserve="1">{}<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>'.format(NS, TREE.format(' name="Titre seul"', TITLE)),
        "ppt/slideLayouts/_rels/slideLayout1.xml.rels": _rels([(REL + "/slideMaster", "../slideMasters/slideMaster1.xml")]),
        "ppt/theme/theme1.xml": _theme(),
    }
    for n, slide in enumerate(slides, start=1):
        files["ppt/slides/slide{}.xml".format(n)] = _slide(slide, words, n)
        files["ppt/slides/_rels/slide{}.xml.rels".format(n)] = _rels([(REL + "/slideLayout", "../slideLayouts/slideLayout1.xml")])
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in files.items():
            z.writestr(name, text)
    return out.getvalue()
