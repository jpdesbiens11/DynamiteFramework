"""Visual assets of the default theme (« croquis d'ingénieur », D-B-087): icons, module marks, illustrations.

    python tools/make_sketch_assets.py

Writes (all local, no text inside the images, docs/DESIGN.md):
- static/img/icons.svg            sprite of functional icons (<symbol id="i-…">, stroke = currentColor);
- static/img/marks/<key>.svg      colored module marks (left panel of each tool);
- static/img/sketch/<name>.svg    illustrations (sign-in page, empty states);
- static/img/icons-term.svg, static/img/marks-term/<key>.svg   crisp geometric set of the « Terminal R&D » theme (D-B-088);
- static/img/{story,competencies,forge}[-term].svg   the coloured pictograms of Diamond and of Forge (tools/*_pictos.py, competency_icons.py).
Shapes are defined once on a 24-unit grid and drawn with tools/sketch_rough.Pen (pencil strokes + highlighter fills).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sketch_rough import Pen, gear_points  # noqa: E402
import story_pictos  # noqa: E402  (0.60.51, D-O-060: pictograms of the Diamond Storyline)
import competency_icons  # noqa: E402  (0.60.116, D-O-129: icons of the competencies of Diamond)
import forge_pictos  # noqa: E402  (0.6.0, D-F-038: pictograms of Forge)

ROOT = Path(__file__).resolve().parent.parent / "static" / "img"
INK = "#26323f"
HL = {"yellow": "#ffd23f", "orange": "#ff8a3d", "cyan": "#3ec6e0", "green": "#5fd08a", "pink": "#ff6f91",
      "violet": "#9b7bff", "blue": "#4d8dff", "teal": "#2ec4b6", "red": "#ff5a4f", "ice": "#7cc4ff", "lime": "#b8e04a"}
PI = math.pi


def bolt(x, y, s=1.0):
    return ("poly", [(x + 1.2 * s, y), (x - 1.6 * s, y + 4.2 * s), (x + 0.4 * s, y + 4.2 * s), (x - 0.8 * s, y + 8 * s),
                     (x + 2.4 * s, y + 3.2 * s), (x + 0.3 * s, y + 3.2 * s)], True)


# ---------------------------------------------------------------- icons (24-unit grid): [(shape, role)]
# role: "s" = stroke only, "f:<color>" = highlighter fill used by the colored marks only
ICONS = {
    "dashboard": [(("arc", 12, 15, 8.5, 8.5, PI, PI), "s"), (("line", 12, 15, 16.2, 9.6), "s"),
                  (("ellipse", 12, 15, 1.3, 1.3), "f:blue"), (("line", 4.5, 19.5, 19.5, 19.5), "s"),
                  (("line", 6.2, 9.3, 7.3, 10.3), "s"), (("line", 12, 6.8, 12, 8.2), "s"), (("line", 17.8, 9.3, 16.7, 10.3), "s")],
    "home": [(("poly", [(3, 11.5), (12, 4), (21, 11.5)], False), "s"), (("rect", 5.5, 11, 13, 9.5), "f:yellow"),
             (("rect", 10.2, 14.5, 3.6, 6), "s")],
    "goldmine": [(("rect", 5, 4.5, 14, 17), "f:yellow"), (("rect", 9, 2.8, 6, 3.2), "s"),
                 (("poly", [(7.8, 10.2), (9.3, 11.7), (11.8, 8.9)], False), "s"), (("line", 13, 10.6, 16.5, 10.6), "s"),
                 (("poly", [(7.8, 15.2), (9.3, 16.7), (11.8, 13.9)], False), "s"), (("line", 13, 15.6, 16.5, 15.6), "s")],
    "dynamite": [(("curve", [(3, 6.5), (7.5, 4.8), (12, 6.5)], False), "s"), (("line", 12, 6.5, 12, 20), "s"),
                 (("curve", [(3, 19.5), (7.5, 17.8), (12, 20)], False), "s"), (("line", 3, 6.5, 3, 19.5), "s"),
                 (("curve", [(12, 6.5), (16.5, 4.8), (21, 6.5)], False), "s"), (("line", 21, 6.5, 21, 19.5), "s"),
                 (("curve", [(12, 20), (16.5, 17.8), (21, 19.5)], False), "s"), (("line", 5.5, 10, 9.5, 10), "s"),
                 (("line", 5.5, 13, 9, 13), "s"), (("line", 14.5, 10, 18.5, 10), "s"), (("rect", 14, 12.5, 5, 4.5), "f:orange")],
    "agile": [(("rect", 3, 4, 18, 16), "s"), (("line", 9, 4.5, 9, 19.5), "s"), (("line", 15, 4.5, 15, 19.5), "s"),
              (("rect", 4.4, 7, 3.2, 2.6), "f:blue"), (("rect", 10.4, 7, 3.2, 2.6), "f:blue"),
              (("rect", 10.4, 11.4, 3.2, 2.6), "f:yellow"), (("rect", 16.4, 7, 3.2, 2.6), "f:green")],
    "testing": [(("rect", 3, 4.5, 18, 12), "s"),
                (("curve", [(5, 11), (6.5, 7), (8.5, 11), (10.5, 14.5), (12.5, 10.5), (14.5, 7.5), (16.5, 11), (19, 11)], False), "s"),
                (("line", 7, 16.8, 6, 20.2), "s"), (("line", 17, 16.8, 18, 20.2), "s"), (("line", 4.5, 20.5, 19.5, 20.5), "s"),
                (("rect", 3.6, 5.2, 16.8, 10.6), "f:green")],
    "exploration": [(("line", 3.5, 3.5, 3.5, 20.5), "s"), (("line", 3.5, 20.5, 20.5, 20.5), "s"),
                    (("rect", 5, 5, 8, 2.8), "f:violet"), (("rect", 9, 10.2, 9, 2.8), "f:violet"),
                    (("rect", 14, 15.4, 6, 2.8), "f:pink"), (("line", 13, 7.8, 13, 10.2), "s")],
    "tools": [(("line", 12, 4.5, 6, 20.5), "s"), (("line", 12, 4.5, 18, 20.5), "s"), (("ellipse", 12, 4.2, 1.7, 1.7), "s"),
              (("arc", 12, 12, 6.5, 6.5, 0.35 * PI, 0.3 * PI), "s"), (("rect", 4, 20.2, 16, 1.6), "f:cyan")],
    "training": [(("curve", [(9.2, 17), (8.8, 14.2), (6.6, 11.6), (7.2, 6.8), (12, 4.2), (16.8, 6.8), (17.4, 11.6), (15.2, 14.2), (14.8, 17)], False), "s"),
                 (("line", 9.2, 17, 14.8, 17), "s"), (("line", 9.8, 19.6, 14.2, 19.6), "s"), (bolt(12.2, 7.4, 0.95), "f:yellow")],
    "timesheet": [(("ellipse", 12, 12.5, 8.3, 8.3), "f:teal"), (("line", 12, 12.5, 12, 7.5), "s"), (("line", 12, 12.5, 15.8, 14.4), "s"),
                  (("line", 9.5, 2.8, 14.5, 2.8), "s")],
    "help": [(("ellipse", 12, 12, 9, 9), "f:yellow"),
             (("curve", [(9.2, 9.6), (10, 7.4), (12.2, 7.1), (14.6, 8.4), (14.3, 10.7), (12.1, 12.3), (12, 14.2)], False), "s"),
             (("ellipse", 12, 17, 0.6, 0.6), "s")],
    "search": [(("ellipse", 10.5, 10.5, 6.2, 6.2), "f:cyan"), (("line", 15.2, 15.2, 20.5, 20.5), "s")],
    "audit": [(("line", 3.5, 6, 12, 6), "s"), (("line", 3.5, 10, 10, 10), "s"), (("line", 3.5, 14, 8, 14), "s"),
              (("ellipse", 15, 15, 4.3, 4.3), "f:orange"), (("line", 18.2, 18.2, 21, 21), "s")],
    "auditlist": [(("poly", [(3.5, 7), (5, 8.5), (7.5, 5.8)], False), "s"), (("line", 10, 7, 20.5, 7), "s"),
                  (("poly", [(3.5, 12.5), (5, 14), (7.5, 11.3)], False), "s"), (("line", 10, 12.5, 20.5, 12.5), "s"),
                  (("ellipse", 5.5, 18.3, 1.6, 1.6), "s"), (("line", 10, 18.3, 17, 18.3), "s")],
    "admin": [(("poly", gear_points(12, 12, 8.6, 6.8), True), "f:blue"), (("ellipse", 12, 12, 2.8, 2.8), "s")],
    "mine": [(("ellipse", 12, 8.2, 3.6, 3.6), "f:pink"), (("curve", [(5, 20), (6.2, 15), (12, 13.6), (17.8, 15), (19, 20)], False), "s")],
    "mention": [(("ellipse", 12, 12, 3.6, 3.6), "s"),
                (("curve", [(15.6, 12), (15.8, 15.6), (19.2, 15.4), (20.2, 11.5), (18.4, 5.6), (12, 3.6), (5.2, 6.4), (3.8, 13.2), (7.4, 19.2), (13.8, 20.4)], False), "s")],
    "generator": [(("rect", 5.5, 3, 13, 18), "s"), (("line", 8.5, 7.5, 15.5, 7.5), "s"), (("line", 8.5, 10.5, 13.5, 10.5), "s"),
                  (("ellipse", 14.5, 16.5, 2.8, 2.8), "f:red"), (("line", 8.5, 13.5, 11, 13.5), "s")],
    "bolt": [(bolt(12.5, 3, 2.1), "f:yellow")],
    # 0.60.11: « Diamond » -- a cut stone: table, crown facets and the pavilion down to the culet
    "diamond": [(("poly", [(7, 4.5), (17, 4.5), (21, 9.5), (12, 21), (3, 9.5)], True), "f:ice"),
                (("line", 3, 9.5, 21, 9.5), "s"), (("poly", [(7, 4.5), (9.5, 9.5), (12, 4.5), (14.5, 9.5), (17, 4.5)], False), "s"),
                (("line", 9.5, 9.5, 12, 21), "s"), (("line", 14.5, 9.5, 12, 21), "s")],
    # 0.5.0 (D-F-034): « Forge » -- the anvil: its horn to the left, the face where the work is struck, the waist and the foot; three
    # sparks above. The key keeps the former name of the module, like its files (core/address.py)
    "headframe": [(("poly", [(2.4, 9.4), (7.4, 8.4), (20.8, 8.4), (20.8, 11.6), (16.4, 12.8), (15, 15), (16.6, 17.4), (18.8, 18), (18.8, 20.8),
                             (6.4, 20.8), (6.4, 18), (8.6, 17.4), (10.2, 15), (8.8, 12.8), (5.4, 12)], True), "f:lime"),
                  (("line", 7.6, 11.4, 20.2, 11.4), "s"), (("line", 13.6, 5.8, 13.6, 2.6), "s"), (("line", 10.6, 6, 8.8, 3.8), "s"),
                  (("line", 16.6, 6, 18.4, 3.8), "s")],
    "debuter": [(bolt(12.5, 3, 2.1), "f:yellow")],  # 0.60.08: « Débuter », same spark as « bolt »
    "plus": [(("line", 12, 5, 12, 19), "s"), (("line", 5, 12, 19, 12), "s")],
    "spaces": [(("rect", 3.5, 3.5, 7.5, 7.5), "f:yellow"), (("rect", 13, 3.5, 7.5, 7.5), "s"),
               (("rect", 3.5, 13, 7.5, 7.5), "s"), (("rect", 13, 13, 7.5, 7.5), "f:blue")],
    # 0.60.01: « About » -- an idea (light bulb) over the notebook line
    "about": [(("curve", [(9.4, 15.5), (8.9, 12.8), (6.8, 10.4), (7.3, 6.4), (12, 3.8), (16.7, 6.4), (17.2, 10.4), (15.1, 12.8), (14.6, 15.5)], False), "f:yellow"),
              (("line", 9.4, 15.5, 14.6, 15.5), "s"), (("line", 10, 18, 14, 18), "s"), (("line", 10.8, 20.4, 13.2, 20.4), "s"),
              (("poly", [(10.4, 12.6), (11.2, 9.2), (12, 11.6), (12.8, 9.2), (13.6, 12.6)], False), "s"),
              (("line", 2.8, 8.5, 4.6, 8.5), "s"), (("line", 21.2, 8.5, 19.4, 8.5), "s"), (("line", 5.2, 2.8, 6.4, 4), "s"),
              (("line", 18.8, 2.8, 17.6, 4), "s")],
    # 0.60.29: « Partager » -- three nodes linked, the usual share sign
    "share": [(("line", 8.4, 10.8, 15.6, 6.8), "s"), (("line", 8.4, 13.2, 15.6, 17.2), "s"),
              (("ellipse", 17.6, 5.6, 2.6, 2.6), "f:cyan"), (("ellipse", 6.4, 12, 2.6, 2.6), "f:yellow"),
              (("ellipse", 17.6, 18.4, 2.6, 2.6), "f:pink")],
}

# module marks: icon, accent, doodles
MARKS = {
    "dashboard": ("dashboard", "blue"), "goldmine": ("goldmine", "yellow"), "dynamite": ("dynamite", "orange"),
    "agile": ("agile", "blue"), "testing": ("testing", "green"), "exploration": ("exploration", "violet"),
    "tools": ("tools", "cyan"), "training": ("training", "pink"), "timesheet": ("timesheet", "teal"),
    "generator": ("generator", "red"), "headframe": ("headframe", "lime"), "diamond": ("diamond", "ice"), "search": ("search", "cyan"), "help": ("help", "yellow"), "about": ("about", "yellow"),
}


def scaled(shape, s, dx, dy):
    kind = shape[0]
    t = lambda x, y: (x * s + dx, y * s + dy)  # noqa: E731
    if kind == "line":
        return ("line", *t(shape[1], shape[2]), *t(shape[3], shape[4]))
    if kind in ("poly", "curve"):
        return (kind, [t(x, y) for x, y in shape[1]], shape[2])
    if kind == "rect":
        x, y = t(shape[1], shape[2])
        return ("rect", x, y, shape[3] * s, shape[4] * s)
    if kind == "ellipse":
        x, y = t(shape[1], shape[2])
        return ("ellipse", x, y, shape[3] * s, shape[4] * s)
    if kind == "arc":
        x, y = t(shape[1], shape[2])
        return ("arc", x, y, shape[3] * s, shape[4] * s, shape[5], shape[6])
    raise ValueError(kind)


def icon_symbol(name, shapes):
    pen = Pen("icon-" + name, jitter=0.28, passes=2)
    body = "".join(pen.stroke(shape, width=1.75) for shape, _role in shapes)
    return '<symbol id="i-{}" viewBox="0 0 24 24">{}</symbol>'.format(name, body)


def mark_svg(key, icon, accent):
    pen = Pen("mark-" + key, jitter=1.1, passes=2)
    parts = []
    # paper tab and highlighter blob behind the drawing
    parts.append(pen.fill(("poly", pen.ellipse_pts(80, 62, 58, 44, 12), True), HL[accent], 0.42, 0, 0))
    for i in range(3):  # quick marker hatching
        y = 26 + i * 7 + pen.j(1)
        parts.append(pen.stroke(("line", 26 + pen.j(3), y + 60, 52 + pen.j(3), y + 52), color=HL[accent], width=3.2))
    s, dx, dy = 4.1, 80 - 12 * 4.1, 60 - 12 * 4.1
    for shape, role in ICONS[icon]:
        big = scaled(shape, s, dx, dy)
        if role.startswith("f:"):
            parts.append(pen.fill(big, HL[role[2:]], 0.62, 3, 2.5))
        parts.append(pen.stroke(big, color=INK, width=3.1, factor=1.0))
    # doodles: a small bolt and sparks, the electric notebook signature
    parts.append(pen.fill(scaled(bolt(12, 3, 1.0), 2.2, 118, 6), HL["yellow"], 0.9, 1.5, 1))
    parts.append(pen.stroke(scaled(bolt(12, 3, 1.0), 2.2, 118, 6), color=INK, width=2.2))
    for x, y in ((24, 20), (30, 102)):
        parts.append(pen.stroke(("line", x - 4, y, x + 4, y), color=INK, width=1.6))
        parts.append(pen.stroke(("line", x, y - 4, x, y + 4), color=INK, width=1.6))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 124" role="img" aria-hidden="true">{}</svg>'
            .format("".join(parts)))


# ---------------------------------------------------------------- illustrations
def hero_svg():
    """Sign-in page (0.1.0, D-F-006): the scaffolding of the processes around what is being built -- gear, circuit, code --, a
    headframe on top, and on the right the customer it is built for. No text in the image."""
    pen = Pen("hero", jitter=1.3, passes=2)
    p = []

    def draw(shape, width=2.4):
        p.append(pen.stroke(shape, color=INK, width=width))

    ground, left, right, top = 348, 60, 372, 132
    floors, posts = (ground - 72, ground - 144, ground - 216), (left, 146, 286, right)
    # what is being built: three blocks, the two lower ones already filled
    for k, (color, alpha) in enumerate((("green", 0.5), ("green", 0.5), ("ice", 0.25))):
        y = ground - 72 * (k + 1)
        p.append(pen.fill(("rect", 166, y + 2, 100, 68), HL[color], alpha, 3, 2))
        draw(("rect", 166, y + 2, 100, 68), 2.8)
    draw(("poly", gear_points(216, ground - 35, 24, 18), True))
    draw(("ellipse", 216, ground - 35, 7, 7), 2)
    draw(("rect", 200, ground - 124, 32, 32))
    for d in (-9, 0, 9):
        draw(("line", 216 + d, ground - 124, 216 + d, ground - 133), 1.8)
        draw(("line", 216 + d, ground - 92, 216 + d, ground - 83), 1.8)
    draw(("poly", [(204, ground - 194), (190, ground - 180), (204, ground - 166)], False))
    draw(("poly", [(228, ground - 194), (242, ground - 180), (228, ground - 166)], False))
    draw(("line", 221, ground - 198, 211, ground - 162))
    # the scaffold: posts, platforms, rails, braces, a ladder
    for x in posts:
        draw(("line", x, ground, x, top - (6 if x in (left, right) else 0)), 3)
    for n, y in enumerate(floors):
        for a, b, color in ((posts[0], posts[1], "yellow"), (posts[2], posts[3], "orange")):
            p.append(pen.fill(("rect", a - 8, y - 4, b - a + 16, 8), HL[color], 0.85, 1, 1))
            draw(("rect", a - 8, y - 4, b - a + 16, 8), 2)
            draw(("line", a, y - 26, b, y - 26), 1.6)
            flip = n % 2 == 0
            draw(("line", a if flip else b, y + 70, b if flip else a, y + 6), 1.4)
    for x in (left + 14, left + 34):
        draw(("line", x, ground, x + 8, floors[0] - 14), 2)
    for k in range(6):
        draw(("line", left + 15 + k, ground - 12 - 12 * k, left + 35 + k, ground - 12 - 12 * k), 1.6)
    # the headframe that lifts: legs, wheel, cable, hook
    draw(("line", 150, top, 204, 56), 3.4)
    draw(("line", 282, top, 228, 56), 3.4)
    draw(("line", 172, 101, 260, 101), 2)
    draw(("line", 130, top, 302, top), 3)
    p.append(pen.fill(("ellipse", 216, 40, 24, 24), HL["yellow"], 0.75, 2, 2))
    draw(("ellipse", 216, 40, 24, 24), 3)
    draw(("ellipse", 216, 40, 4, 4), 2)
    for k in range(6):
        t = PI * k / 3
        draw(("line", 216 + 5 * math.cos(t), 40 + 5 * math.sin(t), 216 + 22 * math.cos(t), 40 + 22 * math.sin(t)), 1.4)
    draw(("line", 216, 64, 216, top - 8), 2)
    # a person and an assistant at work on the same floor (co-intelligence)
    y = floors[1] - 4
    p.append(pen.fill(("ellipse", 326, y - 40, 9, 9), HL["pink"], 0.8, 1, 1))
    draw(("ellipse", 326, y - 40, 9, 9), 2.2)
    draw(("curve", [(312, y), (313, y - 22), (326, y - 29), (339, y - 22), (340, y)], False), 2.2)
    y = floors[0] - 4
    p.append(pen.fill(("rect", 92, y - 44, 26, 20), HL["cyan"], 0.8, 1, 1))
    draw(("rect", 92, y - 44, 26, 20), 2.2)
    draw(("line", 105, y - 44, 105, y - 52), 1.8)
    for x in (100, 110):
        draw(("ellipse", x, y - 34, 1.6, 1.6), 2)
    draw(("poly", [(96, y), (96, y - 22), (114, y - 22), (114, y)], False), 2.2)
    # the customer, who looks at what is built for them
    for x, y, r, color in ((446, 262, 16, "violet"), (486, 276, 13, "pink")):
        p.append(pen.fill(("ellipse", x, y, r, r), HL[color], 0.6, 2, 2))
        draw(("ellipse", x, y, r, r), 2.6)
        draw(("curve", [(x - 1.7 * r, ground), (x - 1.6 * r, y + 2.4 * r), (x, y + 1.4 * r), (x + 1.6 * r, y + 2.4 * r), (x + 1.7 * r, ground)], False), 2.6)
    draw(("curve", [(280, 206), (340, 176), (400, 188), (436, 226)], False), 2)
    draw(("poly", [(422, 222), (437, 228), (438, 211)], False), 2)
    draw(("line", 16, ground, 510, ground), 3.4)
    for x in range(30, 500, 34):
        draw(("line", x, ground + 4, x - 9, ground + 14), 1.4)
    for x, y in ((470, 60), (40, 70), (340, 40)):  # doodle stars
        draw(("line", x - 6, y, x + 6, y), 2)
        draw(("line", x, y - 6, x, y + 6), 2)
    body_svg = "".join('<g class="draw">{}</g>'.format(x) for x in p)
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 380" role="img" aria-hidden="true">{}</svg>'.format(body_svg)


def empty_svg():
    """Empty state: an open notebook with a pencil and a small bolt."""
    pen = Pen("empty", jitter=1.1, passes=2)
    p = []
    book = [(("curve", [(20, 40), (70, 26), (120, 40)], False), "s"), (("line", 120, 40, 120, 130), "s"),
            (("curve", [(20, 126), (70, 114), (120, 130)], False), "s"), (("line", 20, 40, 20, 126), "s"),
            (("curve", [(120, 40), (170, 26), (220, 40)], False), "s"), (("line", 220, 40, 220, 126), "s"),
            (("curve", [(120, 130), (170, 114), (220, 126)], False), "s")]
    p.append(pen.fill(("rect", 26, 40, 188, 84), HL["yellow"], 0.25, 3, 3))
    for shape, _r in book:
        p.append(pen.stroke(shape, color=INK, width=2.4))
    for y in (62, 78, 94):
        p.append(pen.stroke(("line", 36, y, 102 + pen.j(8), y), color=INK, width=1.4))
    p.append(pen.stroke(("rect", 140, 60, 60, 44), color=INK, width=1.6, extra=' stroke-dasharray="4 5"'))
    p.append(pen.fill(scaled(bolt(12, 3, 1.0), 2.4, 142, 58), HL["orange"], 0.85, 1, 1))
    p.append(pen.stroke(scaled(bolt(12, 3, 1.0), 2.4, 142, 58), color=INK, width=2))
    p.append(pen.stroke(("poly", [(196, 150), (236, 104), (244, 111), (204, 157), (192, 160)], True), color=INK, width=2.2))
    p.append(pen.fill(("poly", [(203, 144), (236, 106), (243, 112), (210, 150)], True), HL["pink"], 0.6, 1, 1))
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 170" role="img" aria-hidden="true">{}</svg>'.format("".join(p))


def favicon_svg():
    pen = Pen("favicon", jitter=0.5, passes=1)
    p = [pen.fill(("rect", 3, 3, 26, 26), HL["yellow"], 0.95, 0, 0),
         pen.stroke(("rect", 3, 3, 26, 26), color=INK, width=2.2),
         pen.stroke(scaled(bolt(12, 3, 1.0), 2.4, -13, -3), color=INK, width=2.4)]
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">{}</svg>'.format("".join(p))


# ---------------------------------------------------------------- « Terminal R&D » theme (D-B-088): crisp geometric set
TERM = {"dashboard": "#58a6ff", "goldmine": "#e3b341", "dynamite": "#ffa657", "agile": "#79c0ff", "testing": "#7ee787",
        "exploration": "#d2a8ff", "tools": "#56d4dd", "training": "#ff7eb6", "timesheet": "#3fb9a3", "generator": "#ff7b72",
        "search": "#56d4dd", "help": "#e3b341", "about": "#f2cc60", "headframe": "#c3e063", "diamond": "#a5d6ff"}


def term_symbol(name, shapes):
    pen = Pen("term-" + name, jitter=0, passes=1)
    body = "".join(pen.stroke(shape, width=1.6) for shape, _role in shapes)
    return '<symbol id="i-{}" viewBox="0 0 24 24">{}</symbol>'.format(name, body)


def term_mark(key, icon, color):
    """Dark tile, corner brackets, dot grid and the icon glowing in the module colour (no text)."""
    pen = Pen("tmark-" + key, jitter=0, passes=1)
    p = ['<defs><filter id="g" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.2" result="b"/>'
         '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>',
         '<rect x="6" y="6" width="148" height="112" rx="10" fill="#0d1117" stroke="{}" stroke-opacity=".35"/>'.format(color)]
    for x in range(18, 150, 12):
        for y in range(16, 116, 12):
            p.append('<circle cx="{}" cy="{}" r=".7" fill="#30363d"/>'.format(x, y))
    for x, y, dx, dy in ((12, 12, 1, 1), (148, 12, -1, 1), (12, 112, 1, -1), (148, 112, -1, -1)):
        p.append('<path d="M{} {}h{}M{} {}v{}" stroke="{}" stroke-width="2" fill="none" stroke-linecap="square"/>'.format(
            x, y, 12 * dx, x, y, 12 * dy, color))
    s, dx, dy = 3.7, 80 - 12 * 3.7, 62 - 12 * 3.7
    icon_body = "".join(pen.stroke(scaled(shape, s, dx, dy), color=color, width=2.6) for shape, _r in ICONS[icon])
    p.append('<g filter="url(#g)">{}</g>'.format(icon_body))
    p.append('<rect x="118" y="100" width="14" height="4" fill="{}"><animate attributeName="opacity" values="1;0;1" '
             'dur="1.1s" repeatCount="indefinite"/></rect>'.format(color))  # blinking cursor
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 124" role="img" aria-hidden="true">{}</svg>'.format("".join(p))


def main():
    sprite = ['<svg xmlns="http://www.w3.org/2000/svg" style="display:none">']
    sprite += [icon_symbol(n, s) for n, s in ICONS.items()]
    sprite.append("</svg>")
    (ROOT / "icons.svg").write_text("\n".join(sprite) + "\n", encoding="utf-8")
    (ROOT / "marks").mkdir(exist_ok=True)
    for key, (icon, accent) in MARKS.items():
        (ROOT / "marks" / (key + ".svg")).write_text(mark_svg(key, icon, accent) + "\n", encoding="utf-8")
    (ROOT / "sketch").mkdir(exist_ok=True)
    (ROOT / "sketch" / "hero.svg").write_text(hero_svg() + "\n", encoding="utf-8")
    (ROOT / "sketch" / "empty.svg").write_text(empty_svg() + "\n", encoding="utf-8")
    (ROOT.parent / "favicon.svg").write_text(favicon_svg() + "\n", encoding="utf-8")
    term = ['<svg xmlns="http://www.w3.org/2000/svg" style="display:none">'] + [term_symbol(n, s) for n, s in ICONS.items()] + ["</svg>"]
    (ROOT / "icons-term.svg").write_text("\n".join(term) + "\n", encoding="utf-8")
    (ROOT / "marks-term").mkdir(exist_ok=True)
    for key, (icon, _accent) in MARKS.items():
        (ROOT / "marks-term" / (key + ".svg")).write_text(term_mark(key, icon, TERM[key]) + "\n", encoding="utf-8")
    (ROOT / "story.svg").write_text(story_pictos.sprite(Pen, HL), encoding="utf-8")
    (ROOT / "story-term.svg").write_text(story_pictos.sprite(Pen, HL, term=True), encoding="utf-8")
    (ROOT / "competencies.svg").write_text(competency_icons.sprite(Pen, HL), encoding="utf-8")
    (ROOT / "competencies-term.svg").write_text(competency_icons.sprite(Pen, HL, term=True), encoding="utf-8")
    (ROOT / "forge.svg").write_text(forge_pictos.sprite(Pen, HL), encoding="utf-8")
    (ROOT / "forge-term.svg").write_text(forge_pictos.sprite(Pen, HL, term=True), encoding="utf-8")
    print("{} icons, {} marks, 2 illustrations, favicon, {} pictograms of the Storyline, {} of Forge, in the two themes".format(
        len(ICONS), len(MARKS), len(story_pictos.PICTOS), len(forge_pictos.PICTOS)))


if __name__ == "__main__":
    main()
