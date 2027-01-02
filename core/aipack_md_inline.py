"""The words of a line of Markdown, for core/aipack_md.py: bold, italic, code, links, [[CODE]], statuses, colours, images.

A sign that nothing closes is looked for once, not again at each place it stands: the time grows with the length of the text, not with
its square. A page comes from outside, and may be made of thousands of « * ».
"""
import re
from itertools import groupby

from .aipack_mdout import target

AFTER_ANGLE = re.compile(r'\s*(?:"[^"]*")?\s*\)')
LINK_OK = re.compile(r"^(https?://[^\s\"<>]+|#/[\w/.\-]*)$")
XREF = re.compile(r"\[\[(?:([a-z_]+):)?([+\w.\-]{1,40})(\||\]\])")
STATUS = re.compile(r"\{\{status:([^|}]{1,40})\|(gr[ae]y|blue|green|yellow|red)\}\}")
COLOR = re.compile(r"\{\{color:(red|orange|green|blue|purple|gray)\|")
PUNCT = set("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")
MAX_NEST = 40  # a link inside a link inside a link…: text from there on


class Inline:
    def __init__(self, key, resolve):
        self.key, self.resolve, self.codes, self.depth = key, resolve or (lambda c: c), [], 0

    def run(self, s):
        out = []
        self._parse(s, frozenset(), None, None, out)
        return merge(out)

    def _text(self, out, text, marks, link, color):
        if text:
            out.append(node(text, marks, link, color))

    def _parse(self, s, marks, link, color, out):
        if self.depth > MAX_NEST:
            self._text(out, s, marks, link, color)
            return
        self.depth += 1
        try:
            self._read(s, marks, link, color, out)
        finally:
            self.depth -= 1

    def _read(self, s, marks, link, color, out):
        buf, i, n = [], 0, len(s)
        pairs, dead = pairs_of(s), set()  # dead: the signs that nothing closes further on, never looked for twice

        def flush():
            self._text(out, "".join(buf), marks, link, color)
            buf.clear()
        while i < n:
            ch = s[i]
            if ch == "\\" and i + 1 < n and s[i + 1] in PUNCT:
                buf.append(s[i + 1])
                i += 2
                continue
            if ch == "`":
                ticks, close = _code(s, i, dead)
                if close != -1:
                    code = s[i + ticks:close]
                    if ticks > 1 and code.startswith(" ") and code.endswith(" ") and code.strip():
                        code = code[1:-1]
                    flush()
                    self._text(out, code, marks | {"code"}, link, color)
                    i = close + ticks
                    continue
                buf.append("`" * ticks)
                i += ticks
                continue
            m = XREF.match(s, i) if ch == "[" else None
            close = _find(s, "]]", m.end() - 2 if m.group(3) == "]]" else m.end(), dead) if m else -1
            if close != -1:
                flush()
                kind, code, label = m.group(1), m.group(2), s[m.end():close]
                real = self.resolve(code) or code
                self.codes.append(real)
                href = "#/xref/{}/{}{}".format(self.key, real, "/" + kind if kind else "")
                if real.startswith("+"):  # an item of the package not created yet: the text stays, the link comes later
                    href = link
                    label = label or s[i:close + 2]
                self._text(out, label.strip() or real, marks, href, color)
                i = close + 2
                continue
            m = (STATUS.match(s, i) or COLOR.match(s, i)) if ch == "{" else None
            close = _find(s, "}}", m.end(), dead) if m and m.re is COLOR else -1
            if m and m.re is STATUS:
                flush()
                out.append({"type": "status", "text": m.group(1).strip() or "?", "color": m.group(2).replace("grey", "gray")})
                i = m.end()
                continue
            if close != -1:
                flush()
                self._parse(s[m.end():close], marks, link, m.group(1), out)
                i = close + 2
                continue
            if s.startswith("![", i):
                got = image_at(s, i, pairs, dead)
                if got:
                    flush()
                    out.append({"type": "image", "alt": got[0], "src": got[1]})  # _Blocks gives it its place
                    i = got[2]
                    continue
            if ch == "[" and not s.startswith("[[", i):
                end = pairs.get(i, -1)
                if end != -1 and end + 1 < n and s[end + 1] == "(":
                    href, close = _target(s, end + 1, pairs, dead)
                    if close != -1 and " " not in href:
                        flush()
                        self._parse(s[i + 1:end], marks, href if LINK_OK.match(href) else link, color, out)
                        i = close
                        continue
            if ch == "<" and s.startswith(("<http://", "<https://"), i):
                close = _find(s, ">", i, dead)
                href = s[i + 1:close] if close != -1 else ""
                if href and LINK_OK.match(href):
                    flush()
                    self._text(out, href, marks, href, color)
                    i = close + 1
                    continue
            hit = self._delim(s, i, marks, dead) if ch in "*_~+" else None
            if hit:
                mark, size, close = hit
                flush()
                self._parse(s[i + size:close], marks | {mark}, link, color, out)
                i = close + size
                continue
            buf.append(ch)
            i += 1
        flush()

    def _delim(self, s, i, marks, dead):
        for token, mark in (("**", "bold"), ("__", "bold"), ("~~", "strike"), ("++", "underline"), ("*", "italic"), ("_", "italic")):
            if not s.startswith(token, i) or mark in marks or token in dead:
                continue
            if token == "*" and s.startswith("**", i):
                continue
            after = s[i + len(token):i + len(token) + 1]
            if not after or after.isspace():
                continue
            if token in ("_", "__") and i > 0 and (s[i - 1].isalnum()):
                continue
            close = _close(s, i + len(token), token)
            if close != -1:
                return mark, len(token), close
            dead.add(token)
        return None


def _close(s, start, token):
    """Index of the delimiter that closes `token`, skipping escapes and code spans; -1 if none."""
    i, n, dead = start, len(s), set()
    alone = False  # inside « ** », an « * » is open: « ***b*** » closes the italic first
    while i < n:
        if s[i] == "\\":
            i += 2
            continue
        if s[i] == "`":
            ticks, end = _code(s, i, dead)
            i = (end if end != -1 else i) + ticks
            continue
        hugs = i > start and not s[i - 1].isspace()
        if s[i] == "*" and token in ("*", "**"):
            run = _run_of(s, i)
            if run == 1 and token == "*":
                if hugs:
                    return i
            elif token == "*":
                if run > 2 and hugs:  # « *a***b** »: the italic ends where the bold begins
                    return i
                nxt = -1 if "**" in dead else _close(s, i + 2, "**")
                if nxt != -1:
                    i = nxt + 2
                    continue
                dead.add("**")
                if hugs:  # « *a**`b`* »: two italics that touch
                    return i
            elif run > 1 and hugs:
                return i + 1 if run > 2 and alone else i
            elif run % 2 and (hugs or not s[i + run:i + run + 1].isspace()):
                alone = not alone
            i += run
            continue
        if s.startswith(token, i) and hugs:
            if token in ("_", "__") and i + len(token) < n and s[i + len(token)].isalnum():
                i += 1
                continue
            return i
        i += 1
    return -1


def _find(s, sign, start, dead):
    """s.find(sign, start); a sign not found is not looked for again."""
    at = -1 if sign in dead else s.find(sign, start)
    if at == -1:
        dead.add(sign)
    return at


def _run_of(s, i):
    """How many times the sign at i is repeated."""
    j = i + 1
    while j < len(s) and s[j] == s[i]:
        j += 1
    return j - i


def _code(s, i, dead):
    """(size of the run of « ` » at i, index of the run of that size that closes it, or -1)."""
    ticks = _run_of(s, i)
    close = -1 if ticks in dead else s.find("`" * ticks, i + ticks)
    while close != -1:
        run = _run_of(s, close)
        if run == ticks:
            return ticks, close
        close = s.find("`" * ticks, close + run)
    dead.add(ticks)
    return ticks, -1


def pairs_of(s):
    """{index of each « [ » or « ( »: index of the sign that closes it}, escapes and code spans left out."""
    out, opened, dead, i = {}, {"]": [], ")": []}, set(), 0
    if "[" not in s:
        return out
    while i < len(s):
        ch = s[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "`":
            ticks, end = _code(s, i, dead)
            i = (end if end != -1 else i) + ticks
            continue
        if ch in "[(":
            opened["]" if ch == "[" else ")"].append(i)
        elif ch in "])" and opened[ch]:
            out[opened[ch].pop()] = i
        i += 1
    return out


def _target(s, i, pairs, dead):
    """(address, index after the « ) ») of the « (address "title") » that opens at i; the address may hold spaces and parentheses, or
    stand between « < » and « > ». ("", -1) if nothing closes it."""
    first = i + 1
    while first < len(s) and s[first] == " ":
        first += 1
    if s.startswith("<", first):
        end = _find(s, ">", first, dead)
        m = AFTER_ANGLE.match(s, end + 1) if end != -1 else None
        if m:
            return s[first + 1:end].strip(), m.end()
    close = pairs[i] if i in pairs else _find(s, ")", i, dead)
    if close == -1:
        return "", -1
    inner = s[i + 1:close].strip()
    quote = inner.rfind('"', 0, -1) if inner.endswith('"') else -1
    if quote > 0 and inner[quote - 1].isspace():
        inner = inner[:quote].strip()
    return inner.strip("<>"), close + 1


def image_at(s, i, pairs, dead):
    """(text, address, index after it) of the image written at i (« ![text](address) »), or None."""
    end = pairs.get(i + 1)
    if end is None or s[end + 1:end + 2] != "(":
        return None
    src, after = _target(s, end + 1, pairs, dead)
    return (re.sub(r"\\([\[\]\\])", r"\1", s[i + 2:end]), src, after) if src and "\n" not in src else None


def map_images(text, change):
    """The Markdown `text`, the address of each image replaced by change(address)."""
    out = []
    for line in text.split("\n"):
        i = line.find("![")
        if i != -1:
            pairs, dead, part, done = pairs_of(line), set(), [], 0
            while i != -1:
                got = image_at(line, i, pairs, dead)
                src = change(got[1]) if got else None
                if got and src != got[1]:
                    part.append(line[done:pairs[i + 1]] + "](" + target(src) + ")")
                    done = got[2]
                i = line.find("![", got[2] if got else i + 2)
            line = "".join(part) + line[done:]
        out.append(line)
    return "\n".join(out)


def images(text):
    """The addresses of the images of a Markdown text."""
    found = []
    map_images(text, lambda src: found.append(src) or src)
    return found


def node(text, marks, link, color):
    order = [m for m in ("bold", "italic", "underline", "strike", "code") if m in marks]
    out = list(order)
    if link:
        out.append({"type": "link", "href": link})
    if color:
        out.append({"type": "color", "color": color})
    return {"type": "text", "text": text, "marks": out} if out else {"type": "text", "text": text}


def merge(nodes):
    out = []
    for (kind, _marks), same in groupby(nodes, key=lambda n: (n.get("type"), n.get("marks"))):
        same = list(same)
        out += [dict(same[0], text="".join(n["text"] for n in same))] if kind == "text" and len(same) > 1 else same
    return out
