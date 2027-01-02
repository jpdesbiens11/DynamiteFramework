"""Pictograms of Forge (0.6.0, D-F-038, JP: « se faire un nouveau visuel inspiré de DynamiteAgile ou reprendre les icônes si elles portent
les mêmes idées, et bonifier »): the building site in small drawings -- its seven phases, who acts, the tools, where a model runs, what
may leave the company, the kinds of work, what is estimated, measured or proven.
An idea DynamiteAgile already draws keeps its drawing (S: tools/story_pictos.py, K: tools/competency_icons.py). Drawn once on a 24-unit
grid, written by tools/make_sketch_assets.py into two sprites with the same names (symbols « f-<key> »):
- static/img/forge.svg       pencil strokes + highlighter fills (Carnet);
- static/img/forge-term.svg  crisp strokes + light fills (Terminal).
Roles of a shape: « s » a stroke, « f:<colour> » a stroke and its fill, « h:<colour> » the highlighter alone, « i » solid ink (an eye).
No text inside the images: the word is HTML beside the drawing. tests/test_forge_pictos.py checks that every word of Forge has its drawing.
"""
import math

from competency_icons import ICONS as K
from sketch_rough import gear_points
from story_pictos import PICTOS as S
from story_pictos import _person

PI = math.pi


def _dot(x, y, r=0.9):
    return (("ellipse", x, y, r, r), "i")


def _star(x, y, r, role="f:yellow", thin=0.36):
    """The spark of an AI: four points."""
    pts = []
    for i in range(8):
        a, k = PI * i / 4 - PI / 2, r if i % 2 == 0 else r * thin
        pts.append((x + k * math.cos(a), y + k * math.sin(a)))
    return (("poly", pts, True), role)


def _check(x, y, s=3.0):
    return (("poly", [(x - s, y), (x - 0.25 * s, y + 0.8 * s), (x + s, y - 0.8 * s)], False), "s")


def _cross(x, y, s=2.4):
    return [(("line", x - s, y - s, x + s, y + s), "s"), (("line", x - s, y + s, x + s, y - s), "s")]


def _wings(x, y, a, s):
    return (("poly", [(x - s * math.cos(a + d), y - s * math.sin(a + d)) if d else (x, y) for d in (0.6, 0, -0.6)], False), "s")


def _arrow(x1, y1, x2, y2, s=3.0):
    return [(("line", x1, y1, x2, y2), "s"), _wings(x2, y2, math.atan2(y2 - y1, x2 - x1), s)]


def _turn(cx, cy, r, start, sweep, s=3.0):
    """An arc that ends with the head of an arrow."""
    end = start + sweep
    return [(("arc", cx, cy, r, r, start, sweep), "s"),
            _wings(cx + r * math.cos(end), cy + r * math.sin(end), end + (PI / 2 if sweep > 0 else -PI / 2), s)]


def _coin(x, y, r):
    """A coin: the sign is two strokes, never a letter of a font."""
    k = r / 8.5
    return [(("ellipse", x, y, r, r), "f:yellow"),
            (("curve", [(x + 2.8 * k, y - 3.4 * k), (x, y - 4.4 * k), (x - 2.6 * k, y - 3 * k), (x, y), (x + 2.8 * k, y + 2.6 * k), (x, y + 4.4 * k),
                        (x - 2.8 * k, y + 3.4 * k)], False), "s"), (("line", x, y - 6.2 * k, x, y + 6.2 * k), "s")]


def _lock(x, y, w, h, role, open_=False):
    arch = (("arc", x + w / 2, y, w * 0.3, h * 0.62, PI, PI), "s") if not open_ else \
        (("curve", [(x + w * 0.2, y), (x + w * 0.2, y - h * 0.5), (x + w * 0.48, y - h * 0.8), (x + w * 0.8, y - h * 0.62)], False), "s")
    return [arch, (("rect", x, y, w, h), role), _dot(x + w / 2, y + h * 0.42, 1.1), (("line", x + w / 2, y + h * 0.45, x + w / 2, y + h * 0.72), "s")]


def _shield(role):
    return (("curve", [(12, 2.5), (19.8, 5.2), (19.3, 13), (12, 21.6), (4.7, 13), (4.2, 5.2), (12, 2.5)], True), role)


def _robot(x, y, w, h, role="f:green"):
    """A head that one recognizes at twenty pixels: two eyes, a mouth, an antenna."""
    return [(("rect", x, y, w, h), role), _dot(x + w * 0.3, y + h * 0.42, 1.15), _dot(x + w * 0.7, y + h * 0.42, 1.15),
            (("line", x + w * 0.32, y + h * 0.74, x + w * 0.68, y + h * 0.74), "s"), (("line", x + w / 2, y, x + w / 2, y - 2.4), "s"),
            (("ellipse", x + w / 2, y - 3.2, 0.9, 0.9), "f:yellow")]


def _mouth(kind):
    face = [(("ellipse", 12, 12, 8.8, 8.8), {"happy": "f:green", "fine": "f:yellow", "sad": "f:orange"}[kind]), _dot(9, 10, 1.1), _dot(15, 10, 1.1)]
    return face + [{"happy": (("arc", 12, 12.6, 4.4, 3.6, 0.12 * PI, 0.76 * PI), "s"), "fine": (("line", 8.6, 15.6, 15.4, 15.6), "s"),
                    "sad": (("arc", 12, 18, 4.4, 3.4, 1.15 * PI, 0.7 * PI), "s")}[kind]]


def _card(x, y, w, h):
    """A graphics card: two fans and its bracket."""
    r = h * 0.3
    return [(("rect", x, y, w, h), "f:green"), (("ellipse", x + w * 0.3, y + h / 2, r, r), "s"), (("ellipse", x + w * 0.72, y + h / 2, r, r), "s"),
            (("line", x - 1.2, y - 1.4, x - 1.2, y + h + 1.6), "s")]


def _rack(n, x=5, w=14, top=3.2, each=5.6):
    out = []
    for i in range(n):
        y = top + i * (each + 0.6)
        out += [(("rect", x, y, w, each), "f:blue"), _dot(x + 2.4, y + each / 2), (("line", x + w * 0.45, y + each / 2, x + w - 2, y + each / 2), "s")]
    return out


def _sock(force):
    """A windsock, as on an airfield: the stronger the wind, the more of its five stripes stand out; the rest hangs. 0: nobody has judged it yet."""
    role = "f:red" if force >= 4 else "f:orange" if force == 3 else "f:yellow"
    edge = lambda i: (5.2 + 3.55 * i, 2.8 + 0.3 * i, 9.4 - 0.35 * i)  # x, top and bottom of the sleeve after i stripes
    out = [(("line", 3.4, 1.4, 3.4, 22.4), "s"), (("line", 3.4, 2.8, 5.2, 2.8), "s"), (("line", 3.4, 9.4, 5.2, 9.4), "s"), (("line", 1, 22.4, 6.2, 22.4), "s")]
    x, top, low = edge(force)
    if force < 5:  # what the wind does not carry: it falls from the last stripe
        n = 5 - force
        out.append((("curve", [(x, top), (x + 3, top + 2), (x + 3.6, low + 1.4), (x + 3.2, min(21, low + 2.5 * n)), (x + 0.9, min(21, low + 2.5 * n)), (x + 0.4, low + 1.4), (x, low)], True), "f:ice" if force else "s"))
    for i in range(force):
        (x1, t1, b1), (x2, t2, b2) = edge(i), edge(i + 1)
        out.append((("poly", [(x1, t1), (x2, t2), (x2, b2), (x1, b1)], True), role if i % 2 == 0 else "s"))
    return out


PICTOS = {
    # ---- who acts: one family, in the colours of « who acts »
    "human": _person(12, "f:pink", "f:blue"),
    # the jetpack (JP: « on veut leur faire des jetpacks »): the person in the middle, the AI on the back, and the fire under it
    "both": [(("curve", [(2.6, 14.6), (2.4, 8.4), (5.2, 5.4), (8, 8.4), (7.8, 14.6)], False), "f:orange"), (("line", 2.2, 14.6, 8.2, 14.6), "s"),
             (("curve", [(3.2, 15), (2.6, 18.4), (5.2, 23), (7.8, 18.4), (7.2, 15)], False), "f:yellow"), (("line", 5.2, 17, 5.2, 19), "s"),
             (("ellipse", 14.6, 5, 3, 3), "f:pink"), (("curve", [(9.6, 20.6), (9.8, 13), (14.6, 10), (19.4, 13), (19.6, 20.6)], False), "f:blue"), (("line", 8, 10.4, 11, 11.6), "s"),
             (("poly", [(20.2, 6.6), (22, 4.4), (23.6, 6.6)], False), "s"), (("line", 22, 4.6, 22, 10), "s")],
    "ai": _robot(5.2, 7, 13.6, 9.6) + [(("line", 3, 10, 3, 13.4), "s"), (("line", 21, 10, 21, 13.4), "s"),
                                      (("curve", [(7, 21.4), (8, 18.8), (12, 18.2), (16, 18.8), (17, 21.4)], False), "s")],
    "auto": [(("poly", gear_points(12, 12, 6.2, 4.7), True), "f:yellow"), (("ellipse", 12, 12, 1.9, 1.9), "s")] + _turn(12, 12, 9.6, -0.42 * PI, 0.62 * PI, 2.8)
        + _turn(12, 12, 9.6, 0.58 * PI, 0.62 * PI, 2.8),
    "none": [(("ellipse", 12, 12, 7, 7), "s"), (("line", 7.2, 16.8, 16.8, 7.2), "s")],

    # ---- the seven phases of the site
    "survey": [(("curve", [(3, 17), (2.8, 8.5), (5.5, 4.6), (11.5, 4.6), (14.6, 8.5), (14.6, 17), (3, 17)], True), "f:yellow"), (("ellipse", 8.8, 10.6, 3, 3), "s"),
               (("rect", 14.6, 13.6, 7, 3.4), "f:ice"), (("line", 16.6, 17, 16.6, 15.3), "s"), (("line", 18.9, 17, 18.9, 15.3), "s"), (("line", 21.8, 12.6, 21.8, 19.4), "s")],
    "plans": [(("poly", [(2.6, 5), (19, 5), (19, 18.6), (2.6, 18.6)], True), "f:blue"), (("poly", [(5.4, 15.8), (5.4, 8), (12.4, 8), (12.4, 11.4), (16, 11.4), (16, 15.8)], True), "s"),
              (("line", 9, 15.8, 9, 12.6), "s"), (("poly", [(13.6, 20.4), (20.2, 12.6), (22, 14.2), (15.4, 21.8), (13.2, 22.2)], True), "f:yellow")],
    "budget": [(("rect", 2.8, 5, 13.4, 14.4), "f:ice"), (("line", 2.8, 9, 16.2, 9), "s"), (("line", 6.4, 3, 6.4, 6.6), "s"), (("line", 12.6, 3, 12.6, 6.6), "s"),
               _dot(6.2, 12.2), _dot(9.6, 12.2), _dot(6.2, 15.8)] + _coin(16.4, 16, 5.6),
    "safety": [(("arc", 12, 15, 8.4, 9.6, PI, PI), "f:yellow"), (("line", 1.8, 15.4, 22.2, 15.4), "s"), (("curve", [(1.8, 15.4), (3.4, 18.2), (12, 19.2), (20.6, 18.2), (22.2, 15.4)], False), "f:orange"),
               (("line", 9.8, 5.8, 9.8, 12.4), "s"), (("line", 14.2, 5.8, 14.2, 12.4), "s")],
    "sample": [(("poly", [(8.4, 8.4), (14.6, 11.6), (8.4, 14.8), (2.2, 11.6)], True), "f:green"), (("poly", [(2.2, 11.6), (2.2, 18), (8.4, 21.4), (8.4, 14.8)], True), "f:green"),
               (("poly", [(14.6, 11.6), (14.6, 18), (8.4, 21.4)], False), "s"), (("ellipse", 16, 7.4, 4.9, 4.9), "f:ice"), (("line", 19.4, 11, 22.4, 14.6), "s"), _check(15.9, 7.3, 2.2)],
    "works": [(("line", 7.4, 21, 7.4, 3), "s"), (("line", 10, 21, 10, 6.4), "s"), (("line", 2.4, 6.4, 21.8, 6.4), "s"), (("line", 8.6, 3, 20.6, 6.4), "s"), (("line", 8.6, 3, 3.4, 6.4), "s"),
              (("line", 7.4, 10.4, 10, 13.4), "s"), (("line", 7.4, 16, 10, 13.4), "s"), (("rect", 2.2, 6.4, 3.4, 3.2), "f:orange"), (("line", 17.4, 6.4, 17.4, 11.6), "s"),
              (("rect", 14, 11.6, 6.8, 5), "f:orange"), (("line", 3, 21, 21, 21), "s")],
    "handover": [(("ellipse", 7.6, 8, 5.2, 5.2), "f:yellow"), (("ellipse", 6.4, 6.8, 1.5, 1.5), "s"), (("line", 11.2, 11.8, 20.8, 21.2), "s"), (("line", 13.4, 9.9, 21.6, 18), "s"),
                 (("line", 16.6, 17.2, 14.6, 19.2), "s"), (("line", 19.2, 19.8, 17.4, 21.6), "s"), (("line", 20.8, 21.2, 21.6, 18), "s")],

    # ---- the tools
    "software": [(("rect", 2.6, 4, 18.8, 16), "f:cyan"), (("line", 2.6, 8.2, 21.4, 8.2), "s"), _dot(5.2, 6.1, 0.8), _dot(7.8, 6.1, 0.8), (("line", 6, 11.8, 13.4, 11.8), "s"),
                 (("line", 6, 15.6, 10.4, 15.6), "s"), (("rect", 15, 12, 3.6, 4.6), "s")],
    "assistant": [(("curve", [(3, 10), (3.6, 4.4), (12, 2.8), (20.4, 4.4), (21, 10), (16.6, 16), (10.6, 16.2), (6.2, 21), (6.6, 15.4), (3, 10)], True), "f:green"), _star(12, 9.5, 4.6)],
    "agent": _robot(2.8, 6.4, 11.4, 8.4) + [(("curve", [(4.4, 20.6), (5.2, 17.4), (8.5, 16.8), (11.8, 17.4), (12.6, 20.6)], False), "s"), (("curve", [(12, 18), (15, 19), (17, 15.4)], False), "s"),
                                            (("poly", gear_points(18, 11.4, 4, 2.9, 7), True), "f:orange"), (("ellipse", 18, 11.4, 1.1, 1.1), "s")],
    "hardware": [(("rect", 3, 3, 9, 18), "f:violet"), (("line", 5.4, 6.4, 9.6, 6.4), "s"), (("line", 5.4, 9, 9.6, 9), "s"), _dot(7.5, 17.4, 1.1), (("rect", 14.4, 12.4, 7, 7), "f:green"),
                 (("line", 16.4, 12.4, 16.4, 10.4), "s"), (("line", 19.4, 12.4, 19.4, 10.4), "s"), (("line", 16.4, 19.4, 16.4, 21.4), "s"), (("line", 19.4, 19.4, 19.4, 21.4), "s")],

    # ---- where a model runs
    "web": [(("ellipse", 12, 12, 9, 9), "f:cyan"), (("ellipse", 12, 12, 4, 9), "s"), (("line", 3, 12, 21, 12), "s"), (("curve", [(4.6, 7), (12, 8.6), (19.4, 7)], False), "s"),
            (("curve", [(4.6, 17), (12, 15.4), (19.4, 17)], False), "s")],
    "api": [(("curve", [(5.4, 8), (18.6, 8), (18.4, 12.6), (15, 16), (9, 16), (5.6, 12.6), (5.4, 8)], True), "f:orange"), (("line", 9, 8, 9, 2.6), "s"), (("line", 15, 8, 15, 2.6), "s"),
            (("curve", [(12, 16), (12, 19.4), (15, 21.4), (21.4, 21.2)], False), "s")],
    "vps": _rack(3),
    "gpu_rent": _card(3.6, 4, 17, 8.6) + [(("ellipse", 16.6, 16.8, 5, 5), "f:yellow"), (("line", 16.6, 16.8, 16.6, 13.6), "s"), (("line", 16.6, 16.8, 19, 18), "s")],
    "gpu_local": [(("poly", [(1.6, 10.6), (12, 2.6), (22.4, 10.6)], False), "f:orange"), (("line", 3.8, 9.4, 3.8, 21), "s"), (("line", 20.2, 9.4, 20.2, 21), "s"), (("line", 3.8, 21, 20.2, 21), "s")]
        + _card(7, 12.2, 10.8, 5.8),
    "pc": S["ordinateur"],

    # ---- what may leave the company
    "keep": _lock(5, 10.4, 14, 10.4, "f:red"),
    "client": _person(7.6, "f:pink", "f:teal", 0.95) + _lock(12.6, 14, 9, 7.4, "f:red"),
    "pieces": [(("curve", [(3, 20.6), (3, 9.6), (6.2, 9.4), (5.8, 6.4), (8.2, 4.8), (10.6, 6.4), (10.2, 9.4), (13.6, 9.6), (13.6, 12.8), (16.6, 12.4), (18, 14.8), (16.6, 17.2),
                           (13.6, 16.8), (13.6, 20.6), (3, 20.6)], True), "f:orange")] + _arrow(15.4, 8.6, 21.4, 2.8, 3.2),
    "rule": [(("poly", [(4.4, 2.8), (15, 2.8), (19.6, 7.2), (19.6, 21.2), (4.4, 21.2)], True), "f:green"), (("poly", [(15, 2.8), (15, 7.2), (19.6, 7.2)], False), "s"), (("line", 7.4, 10, 14, 10), "s"),
             _check(11.8, 15.6, 3.2)],
    "unknown": S["question"],

    # ---- the kinds of work
    "support": [(("ellipse", 12, 12, 9.2, 9.2), "s"), (("ellipse", 12, 12, 4, 4), "s")] + [
        (("poly", [(12 + r * math.cos(a + d), 12 + r * math.sin(a + d)) for r, d in ((9.2, -0.36), (9.2, 0), (9.2, 0.36), (4, 0.42), (4, -0.42))], True), "f:red")
        for a in (PI / 4, 3 * PI / 4, 5 * PI / 4, 7 * PI / 4)],
    "change": [(("rect", 3.4, 4.8, 14, 4.4), "h:violet"), (("rect", 6.6, 14.8, 14, 4.4), "h:violet")] + _arrow(3, 7, 20.4, 7, 4) + _arrow(21, 17, 3.6, 17, 4),
    "improve": [(("rect", 3, 15.4, 4.2, 5.6), "f:green"), (("rect", 9.4, 12, 4.2, 9), "f:green"), (("rect", 15.8, 8.6, 4.2, 12.4), "f:green"), (("line", 1.8, 21, 22.2, 21), "s")] + _arrow(3.4, 10.6, 15.4, 2.8, 3.4),
    "create": [(("poly", [(10, 9), (17.4, 12.6), (10, 16.2), (2.6, 12.6)], True), "f:cyan"), (("poly", [(2.6, 12.6), (2.6, 18.2), (10, 22), (10, 16.2)], True), "f:cyan"),
               (("poly", [(17.4, 12.6), (17.4, 18.2), (10, 22)], False), "s"), _star(17.6, 5.6, 4.6)],
    "innovate": S["idee"] + [(("line", 12, 1, 12, 2.2), "s"), (("line", 3.2, 4.2, 4.6, 5.2), "s"), (("line", 20.8, 4.2, 19.4, 5.2), "s"), (("line", 1.8, 11, 3.6, 11), "s"), (("line", 22.2, 11, 20.4, 11), "s")],
    "run": [(("rect", 4.6, 3, 14.8, 18), "f:ice"), (("rect", 10, 16.2, 4, 4.8), "f:orange"), (("line", 2.4, 21, 21.6, 21), "s")] + [(("rect", x, y, 2, 2.2), "s") for y in (6, 10.8) for x in (7.2, 11, 14.8)],

    # ---- the five questions of « Où l'IA aide »
    "repeat": [(("ellipse", 12, 12, 5, 5), "h:teal")] + _turn(12, 12, 8.4, 1.08 * PI, 0.78 * PI, 3.6) + _turn(12, 12, 8.4, 0.08 * PI, 0.78 * PI, 3.6),
    "digital": [(("rect", 3, 3.6, 18, 12), "f:cyan"), (("line", 12, 15.6, 12, 19), "s"), (("line", 7.4, 20, 16.6, 20), "s"), (("line", 6, 7.4, 12.6, 7.4), "s"), (("line", 6, 11.2, 10, 11.2), "s")],
    "data": [(("curve", [(3.6, 5.8), (3.6, 18.6), (12, 21.6), (20.4, 18.6), (20.4, 5.8)], False), "f:blue"), (("ellipse", 12, 5.6, 8.4, 2.9), "f:ice"), (("arc", 12, 10, 8.4, 2.9, 0, PI), "s"),
             (("arc", 12, 14.4, 8.4, 2.9, 0, PI), "s")],
    "verify": [(("ellipse", 10.2, 10.2, 7.2, 7.2), "f:ice"), (("line", 15.4, 15.6, 21.4, 21.4), "s"), _check(10.1, 10, 3.2)],
    "undo": S["parachute"],

    # ---- time, money, weight
    "hours": S["horloge"],
    "money": S["argent"],
    "delay": [(("line", 5.4, 2.8, 18.6, 2.8), "s"), (("line", 5.4, 21.2, 18.6, 21.2), "s"), (("poly", [(7, 2.8), (17, 2.8), (17, 6), (12, 12), (7, 6)], True), "f:ice"),
              (("poly", [(12, 12), (17, 18), (17, 21.2), (7, 21.2), (7, 18)], True), "f:orange"), (("line", 12, 12, 12, 17), "s")],
    "invest": [(("poly", [(6.6, 15), (17.4, 15), (15.8, 21.4), (8.2, 21.4)], True), "f:orange"), (("line", 12, 15, 12, 7.4), "s"),
               (("curve", [(12, 10.6), (7.6, 10.6), (4.6, 7.4), (4.4, 4), (8.8, 4.6), (12, 10.6)], True), "f:green"), (("curve", [(12, 8), (15, 7.6), (18.6, 5), (19, 2), (14.6, 2.8), (12, 8)], True), "f:green")],
    "effort": [(("poly", [(6.4, 9.2), (17.6, 9.2), (21, 21), (3, 21)], True), "f:violet"), (("ellipse", 12, 5.8, 3, 3), "s"), (("line", 9, 15.4, 15, 15.4), "s")],
    "tag": [(("poly", [(3, 11.4), (11.4, 3), (20.8, 3.2), (21, 12.6), (12.6, 21)], True), "f:yellow"), (("ellipse", 17, 7, 1.5, 1.5), "s"), (("line", 8.6, 12, 13, 16.4), "s"), (("line", 11.4, 9.2, 15.4, 13.2), "s")],

    # ---- the challenges of the company: how strong the wind blows, when it arrives, and the newcomer that turns faster than the liner (D-F-039)
    **{"wind{}".format(n): _sock(n) for n in range(6)},
    "storm": S["pluie"], "horizon": S["montagne"],
    "cloud": [(("curve", [(4.6, 16.4), (2.2, 13), (4.4, 9.6), (7.4, 9.2), (9.6, 5), (14.8, 4.8), (17, 8.2), (20.6, 9), (21.8, 13), (19.2, 16.4), (4.6, 16.4)], True), "f:ice")] + _arrow(17.4, 20.4, 6.6, 20.4, 3),
    "speedboat": [(("poly", [(1.6, 11.6), (22.4, 9.8), (17.6, 16.8), (4.4, 16.8)], True), "f:red"), (("poly", [(8, 11), (11.4, 6.4), (14, 10.6)], False), "f:ice"),
                  (("curve", [(1.4, 20.4), (4.8, 18.8), (8.2, 20.4), (11.6, 18.8), (15, 20.4), (18.4, 18.8), (22, 20.4)], False), "s")],

    # ---- estimated, measured, proven: three words that never mix, three drawings
    "estimate": [(("curve", [(4.6, 15), (2.4, 11.4), (4.6, 8), (7.4, 7.6), (9.4, 3.8), (14.6, 3.4), (17, 6.6), (20.6, 7.4), (21.6, 11.6), (19, 15), (4.6, 15)], True), "f:ice"),
                 (("curve", [(7.6, 10.6), (9.8, 8.8), (12, 10.4), (14.2, 11.8), (16.6, 10)], False), "s"), (("ellipse", 7, 18, 1.5, 1.3), "s"), (("ellipse", 4.2, 21, 0.9, 0.8), "s")],
    "measure": [(("ellipse", 12, 13.6, 7.9, 7.9), "f:cyan"), (("line", 9.6, 2.8, 14.4, 2.8), "s"), (("line", 12, 2.8, 12, 5.6), "s"), (("line", 18.4, 5.6, 19.8, 7), "s"), (("line", 12, 13.6, 15.4, 9.8), "s"), _dot(12, 13.6, 1.1)],
    "proof": [(("poly", [(8.4, 14.6), (6.4, 22.2), (10, 20.2), (12, 22.4), (12.4, 16)], True), "f:blue"), (("poly", [(15.6, 14.6), (17.6, 22.2), (14, 20.2), (12, 22.4)], False), "s"),
              (("poly", gear_points(12, 9.4, 8, 6.9, 9), True), "f:green"), _check(12, 9.4, 3.4)],

    # ---- risks and their control
    "risk": S["danger"],
    "shield_ok": [_shield("f:green"), _check(12, 11.4, 3.8)],
    "shield_todo": [_shield("f:yellow"), (("line", 12, 6.8, 12, 12.6), "s"), _dot(12, 15.6, 1.2)],
    "shield_no": [_shield("f:red")] + _cross(12, 11, 3),
    "shield_none": [_shield("s"), (("line", 6.4, 18.8, 18.8, 4), "s")],
    "fence": [(("rect", 2, 7, 20, 5.4), "f:orange"), (("line", 5.4, 12.4, 8.4, 7), "s"), (("line", 10.4, 12.4, 13.4, 7), "s"), (("line", 15.4, 12.4, 18.4, 7), "s"), (("line", 5.6, 12.4, 4, 21.2), "s"),
              (("line", 5.6, 12.4, 8, 21.2), "s"), (("line", 18.4, 12.4, 16, 21.2), "s"), (("line", 18.4, 12.4, 20, 21.2), "s"), (("line", 5.4, 7, 5.4, 4.4), "s"), (("line", 18.6, 7, 18.6, 4.4), "s")],

    # ---- the people of a change
    "employee": [(("ellipse", 12, 7.4, 2.9, 3), "f:pink"), (("curve", [(6.6, 21.4), (7.2, 14.8), (12, 12), (16.8, 14.8), (17.4, 21.4)], False), "f:orange"),
                 (("arc", 12, 5.8, 4.2, 4, PI, PI), "f:yellow"), (("line", 6.4, 5.9, 17.6, 5.9), "s"), (("line", 12, 14, 12, 21), "s")],
    "customer": _person(8.6, "f:yellow", "f:teal", 0.98) + [(("poly", [(18, 10.6), (22.4, 12.8), (18, 15), (13.6, 12.8)], True), "f:cyan"), (("poly", [(13.6, 12.8), (13.6, 17.4), (18, 19.8), (22.4, 17.4), (22.4, 12.8)], False), "s"),
                                                            (("line", 18, 15, 18, 19.8), "s")],
    "team": S["groupe"],
    "rocket": [(("curve", [(12, 1.8), (16.6, 6.6), (16.4, 15.4), (12, 17), (7.6, 15.4), (7.4, 6.6), (12, 1.8)], True), "f:ice"), (("ellipse", 12, 8.4, 2, 2), "f:cyan"),
               (("poly", [(7.5, 11), (3.6, 15.4), (4, 19), (8.2, 15.8)], True), "f:red"), (("poly", [(16.5, 11), (20.4, 15.4), (20, 19), (15.8, 15.8)], True), "f:red"),
               (("poly", [(9.6, 17), (12, 22.6), (14.4, 17)], False), "f:yellow")],
    "happy": _mouth("happy"), "fine": _mouth("fine"), "sad": _mouth("sad"),

    # ---- to learn
    "learn": [(("poly", [(12, 4), (23, 9.2), (12, 14.4), (1, 9.2)], True), "f:violet"), (("curve", [(5.6, 11.6), (5.6, 16.6), (12, 19.2), (18.4, 16.6), (18.4, 11.6)], False), "s"), (("line", 22.4, 9.4, 22.4, 16), "s"),
              (("ellipse", 22.2, 17, 0.8, 1.2), "f:yellow")],
    "lesson": S["notice"],
    "screen_show": [(("rect", 2.6, 3.6, 18.8, 12.4), "f:cyan"), (("poly", [(10, 6.8), (15, 9.8), (10, 12.8)], True), "f:yellow"), (("line", 12, 16, 12, 18.6), "s"), (("line", 7.4, 21, 12, 18.6), "s"), (("line", 16.6, 21, 12, 18.6), "s")],
    "workbench": S["atelier"],

    # ---- the functions of the company, and what the other lists need
    "strategy": [(("ellipse", 12, 12, 9.2, 9.2), "f:ice"), (("poly", [(16.6, 7.4), (13.4, 13.4), (10.6, 10.6)], True), "f:red"), (("poly", [(7.4, 16.6), (10.6, 10.6), (13.4, 13.4)], True), "s"), _dot(12, 12)],
    "sales": [(("poly", [(3, 9.4), (8, 9), (17, 4), (17, 19), (8, 14.4), (3, 14)], True), "f:orange"), (("line", 8, 9, 8, 14.4), "s"), (("poly", [(5.6, 14.4), (6.8, 20.4), (9.8, 20.4), (8.8, 15)], False), "s"),
              (("arc", 17, 11.6, 4.6, 5, -0.36 * PI, 0.72 * PI), "s")],
    "research": K["flask"],
    "code": K["code"],
    "tests": [(("rect", 4, 4, 16, 17.4), "f:green"), (("rect", 9, 2.4, 6, 3.4), "f:yellow"), _check(8.6, 10.4, 1.7), _check(8.6, 16, 1.7), (("line", 12.4, 10.4, 17, 10.4), "s"), (("line", 12.4, 16, 17, 16), "s")],
    "quality": K["cert"],
    "factory": K["factory"],
    "headset": [(("arc", 12, 12, 8.4, 8.8, PI, PI), "s"), (("rect", 2.2, 11.4, 4, 6.8), "f:blue"), (("rect", 17.8, 11.4, 4, 6.8), "f:blue"), (("curve", [(19.8, 18.2), (19, 21.2), (13.6, 21.4)], False), "s"),
                (("ellipse", 12.4, 21.3, 1.3, 1), "f:orange")],
    "calculator": [(("rect", 4.6, 2.8, 14.8, 18.6), "f:yellow"), (("rect", 7.2, 5.4, 9.6, 3.8), "f:ice")] + [_dot(x, y, 1) for y in (12.6, 15.6, 18.6) for x in (8.4, 12, 15.6)],
    "kept": S["coeur"],
    "saved": [(("curve", [(3.4, 13), (5.4, 8.6), (11, 6.8), (16.4, 8), (19.4, 11), (21.4, 11.4), (21.4, 15), (19, 15.8), (16.6, 18.6), (7.6, 18.6), (4, 16.4), (3.4, 13)], True), "f:pink"),
              (("line", 7.8, 18.6, 7.8, 21.4), "s"), (("line", 16, 18.6, 16, 21.4), "s"), _dot(17, 11.8), (("line", 9.6, 10, 13.4, 9.8), "s"), (("ellipse", 11.4, 3.6, 2.3, 2.3), "f:yellow"),
              (("curve", [(3.4, 12.4), (1.6, 11.6), (2, 9.8)], False), "s")],
    "target": S["cible"],
    "flag": S["drapeau"],
    "link": [(("ellipse", 7.6, 12, 5.2, 3.6), "f:blue"), (("ellipse", 16.4, 12, 5.2, 3.6), "f:blue"), (("line", 9, 12, 15, 12), "s")],
    "wrench": [(("curve", [(20.8, 6.4), (17.4, 9), (14.8, 6.6), (17, 3), (12.6, 3.4), (10.8, 7.4), (11.6, 10.2), (3.4, 18.2), (5.8, 20.8), (13.8, 12.6), (17.8, 12.8), (21, 10.2), (20.8, 6.4)], True), "f:orange")],
    "branch": [(("line", 4, 21.4, 4, 2.6), "s"), (("line", 4, 6.4, 10, 6.4), "s"), (("line", 4, 12.4, 10, 12.4), "s"), (("line", 4, 18.4, 10, 18.4), "s"), (("rect", 10, 4, 11.4, 4.6), "f:green"),
               (("rect", 10, 10.2, 7.6, 4.6), "f:cyan"), (("rect", 10, 16.2, 4.6, 4.6), "f:orange")],
    "stairs": [(("poly", [(2.4, 21), (2.4, 16.2), (8.4, 16.2), (8.4, 11.4), (14.4, 11.4), (14.4, 6.6), (21, 6.6), (21, 21)], True), "f:cyan"), (("line", 17.6, 6.6, 17.6, 1.6), "s"), (("poly", [(17.6, 1.8), (22.4, 3), (17.6, 4.4)], False), "f:red")],
    "tree": [(("rect", 2, 9.4, 5.6, 5.2), "f:yellow"), (("rect", 11.4, 3, 10, 4.4), "f:cyan"), (("rect", 11.4, 9.8, 10, 4.4), "f:cyan"), (("rect", 11.4, 16.6, 10, 4.4), "f:cyan"), (("line", 7.6, 12, 11.4, 12), "s"),
             (("poly", [(11.4, 5.2), (9.5, 5.2), (9.5, 18.8), (11.4, 18.8)], False), "s")],
    "balance": [(("line", 12, 3, 12, 20.4), "s"), (("line", 7.4, 20.8, 16.6, 20.8), "s"), (("line", 3.8, 7.6, 20.2, 5), "s"), (("curve", [(0.8, 14.4), (3.8, 17.4), (6.8, 14.4)], False), "f:orange"), (("line", 0.8, 14.4, 6.8, 14.4), "s"),
                (("line", 3.8, 7.6, 1.2, 14.2), "s"), (("line", 3.8, 7.6, 6.4, 14.2), "s"), (("curve", [(17.2, 11.6), (20.2, 14.6), (23.2, 11.6)], False), "f:green"), (("line", 17.2, 11.6, 23.2, 11.6), "s"),
                (("line", 20.2, 5, 17.6, 11.4), "s"), (("line", 20.2, 5, 22.8, 11.4), "s")],
}


def sprite(pen_cls, hl, term=False, pictos=None, name="forge"):
    """The two sprites (of Forge, or of tools/bench_pictos.py): pencil (fills then strokes) or crisp (light fills, clean strokes). Symbols are « f-<key> »."""
    out = ['<svg xmlns="http://www.w3.org/2000/svg" style="display:none">']
    for key, shapes in (pictos or PICTOS).items():
        pen = pen_cls(("t" if term else "") + name + "-" + key, jitter=0 if term else 0.09, passes=1)  # 0.7.0: one line that closes
        body = [pen.fill(shape, hl[role[2:]], 0.3 if term else 0.72, 0 if term else 0.5, 0 if term else 0.35) for shape, role in shapes if role[:2] in ("f:", "h:")]
        body += [pen.stroke(shape, width=1.5 if term else 1.7) for shape, role in shapes if role == "s" or role.startswith("f:")]
        body += [pen.fill(shape, "currentColor", 1, 0, 0) for shape, role in shapes if role == "i"]
        out.append('<symbol id="f-{}" viewBox="0 0 24 24">{}</symbol>'.format(key, "".join(body)))
    out.append("</svg>")
    return "\n".join(out) + "\n"
