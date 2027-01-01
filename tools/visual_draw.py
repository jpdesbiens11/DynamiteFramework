"""Geometry of the drawings of the interface (0.7.0, D-F-050): SVG path -> cubic curves, hand-drawn warp, colours. Standard library only.

One drawing is written once, as plain SVG path data on a 24-unit grid. Everything else is computed:
- `warp`  : a smooth displacement of the whole sheet (strokes bow a little, joints stay closed);
- `place` : scale + move, for the large marks;
- `Scene.on` (visual_models.py) : the same path laid on a face of an object in volume.
"""
import math
import re

INK = "#26323f"       # graphite of the notebook theme
PAPER = "#fcfbf7"     # its paper
HL = {"yellow": "#ffd23f", "orange": "#ff8a3d", "cyan": "#3ec6e0", "green": "#5fd08a", "pink": "#ff6f91", "violet": "#9b7bff",
      "blue": "#4d8dff", "teal": "#2ec4b6", "red": "#ff5a4f", "ice": "#7cc4ff", "lime": "#b8e04a", "white": "#ffffff", "ink": INK}
K = 0.5522847498

_TOKEN = re.compile(r"[MmLlHhVvCcSsQqAaZz]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?")
_ARC_FLAG = re.compile(r"\s*,?\s*([01])")


def num(v):
    text = "%.2f" % v
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return "0" if text in ("-0", "") else text


def _tokens(d):
    """Path data to tokens; the two flags of an arc may be glued to the next number (« 0 015.8 »)."""
    out, i, cmd, count = [], 0, None, 0
    while i < len(d):
        if cmd in ("A", "a") and count % 7 in (3, 4):
            m = _ARC_FLAG.match(d, i)
            if m:
                out.append(m.group(1))
                count += 1
                i = m.end()
                continue
        m = _TOKEN.search(d, i)
        if not m:
            break
        t = m.group(0)
        if t.isalpha():
            cmd, count = t, 0
        else:
            count += 1
        out.append(t)
        i = m.end()
    return out


def _arc(x1, y1, rx, ry, phi, large, sweep, x2, y2):
    """Endpoint arc -> list of cubics (SVG 1.1, appendix F.6)."""
    if rx == 0 or ry == 0 or (x1 == x2 and y1 == y2):
        return [((x1, y1), (x2, y2), (x2, y2))]
    phi = math.radians(phi)
    c, s = math.cos(phi), math.sin(phi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    xp, yp = c * dx + s * dy, -s * dx + c * dy
    rx, ry = abs(rx), abs(ry)
    lam = (xp / rx) ** 2 + (yp / ry) ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    top = max(0.0, (rx * ry) ** 2 - (rx * yp) ** 2 - (ry * xp) ** 2)
    k = math.sqrt(top / ((rx * yp) ** 2 + (ry * xp) ** 2)) * (-1 if large == sweep else 1)
    cxp, cyp = k * rx * yp / ry, -k * ry * xp / rx
    cx, cy = c * cxp - s * cyp + (x1 + x2) / 2, s * cxp + c * cyp + (y1 + y2) / 2
    a1 = math.atan2((yp - cyp) / ry, (xp - cxp) / rx)
    da = math.atan2((-yp - cyp) / ry, (-xp - cxp) / rx) - a1
    if sweep and da < 0:
        da += 2 * math.pi
    if not sweep and da > 0:
        da -= 2 * math.pi
    n = max(1, math.ceil(abs(da) / (math.pi / 2) - 1e-9))
    step, out = da / n, []
    t = 4 / 3 * math.tan(step / 4)
    for i in range(n):
        a, b = a1 + i * step, a1 + (i + 1) * step
        pts = [(math.cos(a) - t * math.sin(a), math.sin(a) + t * math.cos(a)),
               (math.cos(b) + t * math.sin(b), math.sin(b) - t * math.cos(b)), (math.cos(b), math.sin(b))]
        out.append(tuple((c * rx * x - s * ry * y + cx, s * rx * x + c * ry * y + cy) for x, y in pts))
    return out


def parse(d):
    """Path data -> [(start, [(c1, c2, end, straight)], closed)] in absolute cubics."""
    t, i, subs = _tokens(d), 0, []
    x = y = 0.0
    start, segs, cmd, last = None, [], None, None

    def flush(closed):
        if start is not None and segs:
            subs.append((start, list(segs), closed))
        segs.clear()

    def line(nx, ny):
        nonlocal x, y
        segs.append(((x + (nx - x) / 3, y + (ny - y) / 3), (x + 2 * (nx - x) / 3, y + 2 * (ny - y) / 3), (nx, ny), True))
        x, y = nx, ny

    def read(n):
        nonlocal i
        vals = [float(v) for v in t[i:i + n]]
        i += n
        return vals

    while i < len(t):
        if t[i].isalpha():
            cmd = t[i]
            i += 1
        rel, c = cmd.islower(), cmd.upper()
        ox, oy = (x, y) if rel else (0.0, 0.0)
        if c == "Z":
            if (x, y) != start:
                line(*start)
            flush(True)
            last = None
            continue
        if c == "M":
            flush(False)
            a, b = read(2)
            x, y = ox + a, oy + b
            start = (x, y)
            cmd = "l" if rel else "L"
        elif c == "L":
            a, b = read(2)
            line(ox + a, oy + b)
        elif c == "H":
            line(ox + read(1)[0], y)
        elif c == "V":
            line(x, oy + read(1)[0])
        elif c in "CS":
            if c == "C":
                v = read(6)
                c1 = (ox + v[0], oy + v[1])
                v = v[2:]
            else:
                v = read(4)
                c1 = (2 * x - last[0], 2 * y - last[1]) if last else (x, y)
            c2, end = (ox + v[0], oy + v[1]), (ox + v[2], oy + v[3])
            segs.append((c1, c2, end, False))
            x, y = end
            last = c2
            continue
        elif c == "A":
            rx, ry, phi, large, sweep, a, b = read(7)
            for c1, c2, end in _arc(x, y, rx, ry, phi, int(large), int(sweep), ox + a, oy + b):
                segs.append((c1, c2, end, False))
            x, y = ox + a, oy + b
        last = None
    flush(False)
    return subs


def transform(d, fn, straight=True):
    """Every point of a path through fn(x, y) -> (X, Y). straight=True keeps lines as « L » (fn is affine)."""
    out = []
    for start, segs, closed in parse(d):
        out.append("M{} {}".format(*map(num, fn(*start))))
        for c1, c2, end, is_line in segs:
            if is_line and straight:
                out.append("L{} {}".format(*map(num, fn(*end))))
            else:
                out.append("C{} {} {} {} {} {}".format(*map(num, fn(*c1) + fn(*c2) + fn(*end))))
        if closed:
            out.append("Z")
    return "".join(out)


def place(d, s, dx, dy):
    return transform(d, lambda x, y: (x * s + dx, y * s + dy))


def warp(d, amount=0.2, seed=0.0, scale=1.0):
    """The hand: two slow waves move the sheet; points that touch keep touching."""
    a, w = amount, 1 / scale

    def fn(x, y):
        return (x + a * (math.sin(0.43 * w * y + seed) + 0.6 * math.sin(0.71 * w * x + 1.7 * seed + 1)),
                y + a * (math.sin(0.39 * w * x + 2.3 * seed + 2) + 0.6 * math.sin(0.66 * w * y + 0.7 * seed)))
    return transform(d, fn, straight=False)


# ------------------------------------------------------------------ shapes as path data
def rr(x, y, w, h, r=1.0):
    """Rounded rectangle."""
    return "M{} {}h{}a{r} {r} 0 0 1 {r} {r}v{}a{r} {r} 0 0 1 -{r} {r}h-{}a{r} {r} 0 0 1 -{r} -{r}v-{}a{r} {r} 0 0 1 {r} -{r}z".format(
        num(x + r), num(y), num(w - 2 * r), num(h - 2 * r), num(w - 2 * r), num(h - 2 * r), r=num(r))


def circ(cx, cy, r, ry=None):
    ry = r if ry is None else ry
    return "M{} {}a{r} {q} 0 1 0 {d} 0a{r} {q} 0 1 0 -{d} 0z".format(num(cx - r), num(cy), r=num(r), q=num(ry), d=num(2 * r))


def gear(cx, cy, r_out, r_in, teeth=8, tip=0.19, root=0.27):
    pts = []
    for i in range(teeth):
        a = 2 * math.pi * i / teeth - math.pi / 2
        for r, da in ((r_in, -root), (r_out, -tip), (r_out, tip), (r_in, root)):
            pts.append((cx + r * math.cos(a + da), cy + r * math.sin(a + da)))
    return "M" + "L".join("{} {}".format(num(x), num(y)) for x, y in pts) + "Z"


def poly(points, closed=True):
    return "M" + "L".join("{} {}".format(num(x), num(y)) for x, y in points) + ("Z" if closed else "")


# ------------------------------------------------------------------ colours
def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    """a towards b by t (0..1)."""
    return "#" + "".join("%02x" % round(x + (y - x) * t) for x, y in zip(rgb(a), rgb(b)))


def colour(name, accent):
    """« a » accent, « l » light, « d » deep, « w » paper, « k » ink, or a highlighter name."""
    return {"a": accent, "l": mix(accent, "#ffffff", 0.55), "d": mix(accent, INK, 0.3), "w": "#ffffff", "k": INK}.get(name) or HL[name]


# ------------------------------------------------------------------ SVG elements
def path(d, fill="none", stroke=None, width=None, extra=""):
    s = '<path d="{}" fill="{}"'.format(d, fill)
    if stroke:
        s += ' stroke="{}" stroke-width="{}" stroke-linecap="round" stroke-linejoin="round"'.format(stroke, num(width))
    return s + extra + "/>"


def svg(body, w, h, size=None):
    wh = ' width="{}" height="{}"'.format(*size) if size else ""
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {} {}"{} aria-hidden="true">{}</svg>'.format(num(w), num(h), wh, body)
