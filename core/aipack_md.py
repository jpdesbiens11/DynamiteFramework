"""Markdown read back into a Dynamite page body, for the AI package of a Space (0.60.144, D-O-157). The inverse of
core/aipack_mdout.py, with its markers ([[CODE]], > [!NOTE], {{ticket:…}}, {{status:…}}, ++…++, {{color:…|…}}).

The result is a plain JSON tree that modules/dynamite/content.py validates like any page saved from the editor: nothing here is
trusted, the page route still refuses what the whitelist refuses. HTML is never read (it stays text).
  parse(md, key, resolve, image) -> body
    key       the Space key (links [[CODE]] become #/xref/<KEY>/<CODE>)
    resolve   resolve(code) -> the code to write (a « +F1 » of the package becomes the real F12), or the code itself
    image     image(src, alt) -> an image block, or None (the line stays a paragraph with its text)
    loose     a list that receives (src, text) of each image a title or a table cell cannot show: its text only is kept
"""
import re
from itertools import groupby

from .aipack_md_inline import Inline, image_at, images, map_images, merge, node, pairs_of  # noqa: F401 (images, map_images: core/aipack_read.py)

LIST = re.compile(r"^( *)([-*+]|\d{1,3}[.)])(?: +|$)(.*)$")
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
CLOSING = re.compile(r"(?:^|\s)#+$")  # « ## Titre ## »; the sign of « Langage C# » stays
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})\s*([\w+#.\-]{0,20})")
FENCED = re.compile(r"^((?:[\s>]|[-*+]\s|\d{1,3}[.)]\s)*)(`{3,}|~{3,})")  # the same, inside a list or a quote
RULE = re.compile(r"^ {0,3}([-*_])( *\1){2,} *$")
SEPARATOR = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
CALLOUT = re.compile(r"^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*(.*)$", re.I)
PANELS = {"NOTE": "note", "TIP": "success", "IMPORTANT": "info", "WARNING": "warning", "CAUTION": "warning"}
SPECIAL = re.compile(r"^\{\{(toc|children|ticket:([A-Z][A-Z0-9]{1,9}-\d+))\}\}\s*$")
TASK = re.compile(r"^\[([ xX])\]\s+")
MAX_NEST = 24  # blocks inside blocks


class _Blocks:
    def __init__(self, key, resolve, image, loose=None):
        self.inline = Inline(key, resolve)
        self.image = image
        self.loose = loose if loose is not None else []
        self.depth = 0

    def words(self, text):
        """The text of a title or of a cell: an image has no place there, its text stays."""
        nodes = self.inline.run(text)
        self.loose += [(n["src"], n["alt"]) for n in nodes if n["type"] == "image"]
        return merge([node(n["alt"] or n["src"], (), None, None) if n["type"] == "image" else n for n in nodes])

    def paras(self, text):
        """The paragraph, cut where an image stands: an image is a block of its own."""
        if not self.image:
            return [{"type": "paragraph", "content": self.words(text.strip())}]
        out = []
        for is_image, nodes in groupby(self.inline.run(text.strip()), key=lambda n: n["type"] == "image"):
            nodes = list(nodes)
            if is_image:
                out += [self.image(n["src"], n["alt"]) or {"type": "paragraph", "content": [node(n["alt"] or n["src"], (), None, None)]} for n in nodes]
            elif any(n["text"].strip() for n in nodes):
                nodes[0] = dict(nodes[0], text=nodes[0]["text"].lstrip())
                nodes[-1] = dict(nodes[-1], text=nodes[-1]["text"].rstrip())
                out.append({"type": "paragraph", "content": [n for n in nodes if n["text"]]})
        return out or [{"type": "paragraph", "content": []}]

    def parse(self, lines):
        if self.depth > MAX_NEST:  # a page refuses it far before: no need to go to the bottom
            return [{"type": "paragraph", "content": [node(" ".join(lines).strip(), (), None, None)]}]
        self.depth += 1
        try:
            return self._read(lines)
        finally:
            self.depth -= 1

    def _read(self, lines):
        out, i = [], 0
        while i < len(lines):
            line = lines[i]
            if not line.strip():
                i += 1
                continue
            fence = FENCE.match(line)
            if fence:
                body, i = [], i + 1
                while i < len(lines) and not _ends(lines[i], fence.group(1)):
                    body.append(lines[i])
                    i += 1
                out.append({"type": "code", "text": "\n".join(body), "lang": fence.group(2)})
                i += 1
                continue
            special = SPECIAL.match(line.strip())
            if special:
                kind = special.group(1)
                out.append({"type": "ticket", "key": special.group(2)} if special.group(2) else {"type": kind})
                i += 1
                continue
            head = HEADING.match(line)
            if head:
                out.append({"type": "heading", "level": min(3, len(head.group(1))), "content": self.words(CLOSING.sub("", head.group(2).strip()))})
                i += 1
                continue
            if RULE.match(line):
                out.append({"type": "rule"})
                i += 1
                continue
            if line.lstrip().startswith(">"):
                inner = []
                while i < len(lines) and lines[i].lstrip().startswith(">"):
                    text = lines[i].lstrip()[1:]
                    inner.append(text[1:] if text.startswith(" ") else text)
                    i += 1
                call = CALLOUT.match(inner[0].strip()) if inner else None
                if call:
                    rest = ([call.group(2)] if call.group(2).strip() else []) + inner[1:]
                    out.append({"type": "panel", "kind": PANELS[call.group(1).upper()], "content": self.parse(rest)})
                else:
                    out.append({"type": "quote", "content": self.parse(inner)})
                continue
            if line.lstrip().startswith("|") and i + 1 < len(lines) and SEPARATOR.match(lines[i + 1].strip()):
                i = self._table(lines, i, out)
                continue
            if LIST.match(line):
                i = self._list(lines, i, out)
                continue
            text = [line.strip()]
            i += 1
            while i < len(lines) and lines[i].strip() and not _starts_block(lines, i):
                text.append(lines[i].strip())
                i += 1
            out += self.paras(" ".join(text))
        return out

    def _table(self, lines, i, out):
        rows = []
        head = _cells(lines[i])
        i += 2
        while i < len(lines) and lines[i].lstrip().startswith("|"):
            rows.append(_cells(lines[i]))
            i += 1
        width = max([len(head)] + [len(r) for r in rows]) or 1
        has_head = any(c.strip() for c in head)
        table = ([head] if has_head else []) + rows
        if not table:
            table = [[""] * width]
        out.append({"type": "table", "header": has_head,
                    "rows": [[self.words(c.strip()) for c in (r + [""] * width)[:width]] for r in table]})
        return i

    def _list(self, lines, i, out):
        first = LIST.match(lines[i])
        indent, ordered = len(first.group(1)), first.group(2)[0].isdigit()
        items, number = [], 0
        while i < len(lines):
            m = LIST.match(lines[i])
            if m and len(m.group(1)) == indent and m.group(2)[0].isdigit() == ordered:
                number = int(m.group(2)[:-1]) if ordered else 0
                pad = m.start(3) if m.group(3) else len(lines[i])
                body = [TASK.sub(lambda t: "☑ " if t.group(1).strip() else "☐ ", m.group(3))]
                i += 1
                while i < len(lines):
                    line = lines[i]
                    if not line.strip():
                        nxt = next((k for k in range(i + 1, len(lines)) if lines[k].strip()), None)
                        if nxt is not None and LIST.match(lines[nxt]) and _lead(lines[nxt]) >= indent + 2:
                            pad = min(pad, _lead(lines[nxt]))  # « 1. » then « - » two spaces in: a list of that step
                        if nxt is not None and _lead(lines[nxt]) >= pad:
                            body += [""] * (nxt - i)
                            i = nxt
                            continue
                        nxt = self._next_step(lines, nxt, indent, number) if ordered else None
                        if nxt is None:
                            break
                        body += lines[i:nxt]
                        i = nxt
                        break
                    if LIST.match(line) and _lead(line) >= indent + 2:
                        pad = min(pad, _lead(line))
                    if _lead(line) >= pad:
                        body.append(line[pad:])
                        i += 1
                        continue
                    if body[-1].strip() and not _starts_block(lines, i) and not LIST.match(line):
                        body.append(line.strip())  # a lazy continuation of the item's sentence
                        i += 1
                        continue
                    break
                items.append(self.parse(body) or [{"type": "paragraph", "content": []}])
                continue
            break
        out.append({"type": "ordered_list" if ordered else "bullet_list", "items": items})
        return i

    def _next_step(self, lines, i, indent, number):
        """After a blank line, the index of the next step of the same numbered list: its number goes on (a list that starts again at
        1 is another list). A block of code written between the two belongs to the step above it."""
        fence = FENCE.match(lines[i]) if i is not None else None
        if fence:
            i = next((k for k in range(i + 1, len(lines)) if _ends(lines[k], fence.group(1))), len(lines)) + 1
            i = next((k for k in range(i, len(lines)) if lines[k].strip()), None)
        m = LIST.match(lines[i]) if i is not None else None
        return i if m and len(m.group(1)) == indent and m.group(2)[0].isdigit() and int(m.group(2)[:-1]) > number else None


def _ends(line, mark):
    """The line closes the block of code opened by `mark` (« ``` », « ~~~~ »…)."""
    return line.strip().startswith(mark) and not line.strip().strip(mark[0])


def _spaces(text):
    """The lines, each tab written as four spaces, except in the text of a block of code."""
    out, mark, tabs = [], None, False
    for line in text.split("\n"):
        inside = mark is not None and not _ends(line.lstrip("> \t"), mark)
        if not inside:
            found = FENCED.match(line) if mark is None else None
            mark, tabs = (found.group(2), "\t" in found.group(1)) if found else (None, False)
        out.append(line if inside and not tabs else line.replace("\t", "    "))
    return out


def _lone(line):
    """The line is one image and nothing else."""
    line = line.strip()
    got = image_at(line, 0, pairs_of(line), set()) if line.startswith("![") else None
    return bool(got) and got[2] == len(line)


def _lead(line):
    return len(line) - len(line.lstrip(" "))


def _cells(line):
    """The cells of a table row: « | » splits, except escaped (\\|) or inside [[…]] and {{…}}."""
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|") and not text.endswith("\\|"):
        text = text[:-1]
    cells, cur, i, depth = [], [], 0, 0
    while i < len(text):
        two = text[i:i + 2]
        if text[i] == "\\" and i + 1 < len(text):
            cur.append("|" if text[i + 1] == "|" else two)
            i += 2
            continue
        if two in ("[[", "{{"):
            depth += 1
        elif two in ("]]", "}}") and depth:
            depth -= 1
        if text[i] == "|" and not depth:
            cells.append("".join(cur))
            cur = []
        else:
            cur.append(text[i])
        i += 1
    cells.append("".join(cur))
    return cells


def _starts_block(lines, i):
    line = lines[i]
    return bool(FENCE.match(line) or HEADING.match(line) or RULE.match(line) or line.lstrip().startswith(">")
                or LIST.match(line) or SPECIAL.match(line.strip()) or _lone(line)
                or (line.lstrip().startswith("|") and i + 1 < len(lines) and SEPARATOR.match(lines[i + 1].strip())))


def parse(md, key="", resolve=None, image=None, loose=None):
    """The page body ({type: doc, content}) of a Markdown text, and the codes its [[…]] links name."""
    reader = _Blocks(key, resolve, image, loose)
    body = {"type": "doc", "content": reader.parse(_spaces(str(md or "").replace("\r\n", "\n").replace("\r", "\n")))}
    return body, list(dict.fromkeys(reader.inline.codes))
