"""The large images, in volume (0.7.0, D-F-050): each tool is a small model on its tile, like a scale model on the site office table.

Isometric: x runs to the lower right, y to the lower left, z up. An object is a few boxes and plain 2D paths laid on their faces
(`Scene.on`), so a drawing of visual_icons.py can be printed on any side. Light comes from the left: top clear, left side full colour,
right side deep. `night=True` gives the Terminal version: dark faces, lit edges.
"""
import math

from visual_icons import BOLT, ICONS, TOOLS
from visual_flat import NIGHT, TERM
from visual_draw import HL, INK, circ, gear, mix, num, path, poly, rr, svg, transform

W, H = 160, 124   # a mark
C30, S30 = math.cos(math.pi / 6), 0.5


class Scene:
    def __init__(self, s=6.0, ox=80.0, oy=50.0, night=None, width=1.5):
        self.s, self.ox, self.oy, self.night, self.width, self.out = s, ox, oy, night, width, []

    def p(self, x, y, z=0.0):
        return self.ox + (x - y) * C30 * self.s, self.oy + (x + y) * S30 * self.s - z * self.s

    def tones(self, c):
        if self.night:
            if c == "#ffffff":
                c = "#8b949e"
            return mix(c, NIGHT, 0.62), mix(c, NIGHT, 0.76), mix(c, NIGHT, 0.86)
        if c == "#ffffff":
            return "#ffffff", "#f1f3f5", "#d9dfe5"
        return mix(c, "#ffffff", 0.34), c, mix(c, INK, 0.3)

    def edge(self, c):
        return INK if not self.night else (mix(c, "#ffffff", 0.1) if c not in (INK, "#ffffff") else "#c9d1d9")

    def face(self, pts, fill, edge, width=None):
        self.out.append(path(poly([self.p(*q) for q in pts]), fill, edge, width or self.width))

    def line(self, pts, color=None, width=None, extra=""):
        self.out.append(path(poly([self.p(*q) for q in pts], False), stroke=color or self.edge(INK), width=width or self.width, extra=extra))

    def box(self, x, y, z, w, d, h, c):
        top, left, right = self.tones(c)
        e = self.edge(c)
        self.face([(x, y + d, z), (x + w, y + d, z), (x + w, y + d, z + h), (x, y + d, z + h)], left, e)
        self.face([(x + w, y, z), (x + w, y + d, z), (x + w, y + d, z + h), (x + w, y, z + h)], right, e)
        self.face([(x, y, z + h), (x + w, y, z + h), (x + w, y + d, z + h), (x, y + d, z + h)], top, e)

    def frustum(self, x, y, z, w, d, h, i, c):
        """A box whose top is smaller by i on each side: ingot, roof."""
        top, left, right = self.tones(c)
        e = self.edge(c)
        a, b = (x + i, y + i, z + h), (x + w - i, y + d - i, z + h)
        self.face([(x, y + d, z), (x + w, y + d, z), b, (a[0], b[1], a[2])], left, e)
        self.face([(x + w, y, z), (x + w, y + d, z), b, (b[0], a[1], a[2])], right, e)
        if i * 2 < min(w, d):
            self.face([a, (b[0], a[1], a[2]), b, (a[0], b[1], a[2])], top, e)

    def extrude(self, x, y, z, profile, depth, c):
        """A profile (u to the right, v up) facing the left side, given some depth: the top and right sides that show, then the front."""
        top, left, right = self.tones(c)
        e, n, sides = self.edge(c), len(profile), []
        for i in range(n):
            (u1, v1), (u2, v2) = profile[i], profile[(i + 1) % n]
            nu, nv = v1 - v2, u2 - u1                    # outward normal: the profile turns clockwise, v up
            if nu + nv > 0.01:                           # seen from the right and from above
                sides.append((min(v1, v2), u1 + u2, [(u1, v1), (u2, v2)], top if nv > nu else right))
        for _v, _u, ((u1, v1), (u2, v2)), tone in sorted(sides):
            self.face([(x + u1, y, z + v1), (x + u2, y, z + v2), (x + u2, y + depth, z + v2), (x + u1, y + depth, z + v1)], tone, e)
        self.face([(x + u, y + depth, z + v) for u, v in profile], left, e)

    def on(self, side, at, d, fill="none", stroke=None, width=None, k=1.0, extra=""):
        """A flat drawing on a face. side: « top » | « left » (the y face) | « right » (the x face); at = its upper left corner; k = units per point."""
        x0, y0, z0 = at
        fn = {"top": lambda u, v: self.p(x0 + u * k, y0 + v * k, z0), "left": lambda u, v: self.p(x0 + u * k, y0, z0 - v * k),
              "right": lambda u, v: self.p(x0, y0 - u * k, z0 - v * k)}[side]
        self.out.append(path(transform(d, fn), fill, stroke, width, extra))

    def tile(self, c, size=10.0, thick=0.9, grid=True):
        """The square of notebook everything stands on."""
        sh = [self.p(0, size, -thick), self.p(size, size, -thick), self.p(size, 0, -thick)]
        if not self.night:
            self.out.append(path(poly([(x + 3.5, y + 4) for x, y in sh + [self.p(0, 0, 0)]]), INK, extra=' fill-opacity=".13"'))
        self.box(0, 0, -thick, size, size, thick, c)
        if not self.night:
            self.face([(.0, .0, 0), (size, 0, 0), (size, size, 0), (0, size, 0)], mix(c, "#ffffff", 0.78), INK)
        if grid:
            col = mix(c, INK, 0.25) if not self.night else c
            for i in range(2, int(size), 2):
                for a, b in (((i, 0, 0), (i, size, 0)), ((0, i, 0), (size, i, 0))):
                    self.line([a, b], col, 0.6, ' stroke-opacity=".38"')

    def shadow(self, x, y, w, d, z=0.0):
        """What an object puts on the ground, to its right."""
        k = ("#000000", ".35") if self.night else (INK, ".16")
        self.out.append(path(poly([self.p(*q) for q in ((x, y, z), (x + w + 1.1, y, z), (x + w + 1.1, y + d, z), (x, y + d, z))]), k[0], extra=' fill-opacity="{}"'.format(k[1])))

    def svg(self, w=W, h=H):
        return svg("".join(self.out), w, h)


WHITE, RED, ORANGE = "#ffffff", HL["red"], HL["orange"]


def debuter(s, c):  # the plunger box: press, and it starts
    s.shadow(2.7, 2.7, 4.8, 4.8)
    s.line([(5, 7.5, 1), (5, 8.7, 0), (3.2, 9.4, 0), (1.6, 8.8, 0), (.5, 9.3, 0)], width=1.7)
    s.box(2.7, 2.7, 0, 4.8, 4.8, 3.9, c)
    s.on("left", (3.1, 7.5, 3.75), BOLT, WHITE if not s.night else c, s.edge(c), 1.2, k=.155)
    s.box(4.75, 4.75, 3.9, .7, .7, 2.5, WHITE)
    s.box(2.6, 4.6, 6.4, 5, 1, .95, RED)


def dashboard(s, c):  # bars that rise, and the gauge on the tallest
    for x, h, col in ((1.2, 2.3, WHITE), (4, 4.1, mix(c, "#ffffff", .45)), (6.8, 6.4, c)):
        s.shadow(x, 3.6, 2.1, 2.8)
        s.box(x, 3.6, 0, 2.1, 2.8, h, col)
    s.line([(1.2, 8.3, 0), (8.9, 8.3, 0)], width=1.8)


def home(s, c):  # one block for each company, yours is lit
    for x, y, h, col in ((1.3, 1.3, 3.1, WHITE), (5.3, 1.3, 1.9, HL["blue"]), (1.3, 5.3, 1.9, WHITE), (5.3, 5.3, 2.9, c)):
        s.shadow(x, y, 3.3, 3.3)
        s.box(x, y, 0, 3.3, 3.3, h, col)
    for u in (.55, 1.95):
        s.on("left", (5.3 + u, 8.6, 2.3), rr(0, 0, .8, .9, .1), WHITE if not s.night else c, s.edge(c), 1)
    s.on("left", (2.5, 8.6, 1.3), rr(0, 0, .9, 1.3, .1), mix(c, INK, .1) if not s.night else NIGHT, s.edge(WHITE), 1)


ANVIL = [(0, 4.7), (2.5, 5.7), (8, 5.7), (8, 4.1), (6, 3.5), (5.4, 2.5), (5.4, 1.6), (6.9, 1.1), (6.9, 0), (1.8, 0), (1.8, 1.1), (3.2, 1.6), (3.2, 2.5), (2.4, 3.3)]


def headframe(s, c):  # the anvil, a hot piece on its face
    s.shadow(2.8, 3.2, 5.1, 3.6)
    s.extrude(1, 3.2, 0, ANVIL, 3.6, c)
    s.box(4.4, 4.4, 5.7, 2.8, 1.1, .6, ORANGE)
    for a, b in (((4.4, 4.9, 7.2), (3.7, 4.8, 8.3)), ((5.8, 4.9, 7.3), (5.8, 4.9, 8.8)), ((7.2, 4.9, 7.2), (7.9, 5, 8.2))):
        s.line([a, b], ORANGE if s.night else None, 1.8)


def goldmine(s, c):  # needs and requirements, in bars
    for x, y in ((1, 1.6), (1, 5.3)):
        s.shadow(x, y, 7.6, 3)
        s.frustum(x, y, 0, 7.6, 3.3, 2, .6, c)
    s.frustum(1.2, 3.4, 2, 7.2, 3.3, 2, .6, mix(c, "#ffffff", .12))
    s.on("left", (3.5, 6.5, 3.6), "M0 .7l.7.7L2.3 0", stroke=s.edge(c), width=2)


def diamond(s, c):  # the stone, floating over its shadow
    s.out.append('<ellipse cx="{}" cy="{}" rx="24" ry="9" fill="{}" fill-opacity="{}"/>'.format(
        *map(num, s.p(5.2, 5.2)), INK if not s.night else c, ".16" if not s.night else ".22"))
    x, y = s.p(5, 5, 1.2)
    lo, mid, hi = s.tones(c)[::-1]
    pt = lambda a, b: (x + a, y - b)  # noqa: E731
    r, g, tip = (-30, 31), (30, 31), (0, 0)
    e = s.edge(c)
    s.out += [path(poly([pt(*r), pt(-11, 23), pt(*tip)]), mid, e, s.width), path(poly([pt(-11, 23), pt(11, 23), pt(*tip)]), mix(hi, mid, .4), e, s.width),
              path(poly([pt(11, 23), pt(*g), pt(*tip)]), lo, e, s.width),
              path(poly([pt(*r), pt(-17, 41), pt(-11, 23)]), hi, e, s.width), path(poly([pt(-17, 41), pt(17, 41), pt(11, 23), pt(-11, 23)]), mix(hi, "#ffffff", .5 if not s.night else .1), e, s.width),
              path(poly([pt(17, 41), pt(*g), pt(11, 23)]), mid, e, s.width)]
    for a, b in ((-37, 43), (36, 15)):
        s.out.append(path("M{} {}h6m-3-3v6".format(*map(num, pt(a, b))), stroke=s.edge(c if s.night else INK), width=1.5))


def exploration(s, c):  # the Gantt laid flat, and the flag at the end
    for x, y, w, col in ((.9, 1, 5.2, c), (2.6, 3.9, 5, mix(c, "#ffffff", .45)), (4.8, 6.8, 4.2, HL["pink"])):
        s.shadow(x, y, w, 2)
        s.box(x, y, 0, w, 2, 1.3, col)
    s.line([(8.4, 2, 0), (8.4, 2, 6.4)], width=1.9)
    s.face([(8.4, 2, 6.4), (8.4, 5.4, 5.5), (8.4, 2, 4.2)], HL["yellow"] if not s.night else mix(c, NIGHT, .3), s.edge(c))


def agile(s, c):  # the board, standing
    s.shadow(1.2, 4.6, 7.6, .9)
    s.box(1.2, 4.6, 0, 7.6, .9, 6.6, c)
    s.on("left", (1.7, 5.5, 6.1), rr(0, 0, 6.6, 5.4, .2), WHITE if not s.night else NIGHT, s.edge(c), 1)
    for u in (2.2, 4.4):
        s.on("left", (1.7 + u, 5.5, 6.1), "M0 0v5.4", stroke=s.edge(c), width=1)
    for u, v, col in ((.4, .5, "yellow"), (.4, 2.1, "yellow"), (.4, 3.7, "pink"), (2.6, .5, "blue"), (2.6, 2.1, "orange"), (4.8, .5, "green")):
        s.on("left", (1.7 + u, 5.5, 6.1 - v), rr(0, 0, 1.4, 1.2, .1), HL[col] if not s.night else mix(HL[col], NIGHT, .35), s.edge(c), .9)


def dynamite(s, c):  # the shelf of the team
    s.shadow(2, 2.2, 6, 5.4)
    for x, y, z, w, d, h, col in ((1.9, 2.2, 0, 6.2, 5.4, 1.5, HL["blue"]), (2.3, 2.5, 1.5, 5.6, 5, 1.3, WHITE), (2, 2.1, 2.8, 6, 5.2, 1.6, c)):
        s.box(x, y, z, w, d, h, col)
        s.on("left", (x + .35, y + d, z + h - .3), rr(0, 0, w - .35, h - .6, .05), WHITE if not s.night else NIGHT, s.edge(col), .9)
        s.on("left", (x + .5, y + d, z + h - .3), "M0 {0}h{1}M0 {2}h{1}".format(num((h - .6) / 3), num(w - .6), num((h - .6) * 2 / 3)), stroke=s.edge(col), width=.6)
    s.on("top", (2.7, 2.4, 4.4), BOLT, HL["yellow"] if not s.night else mix(HL["yellow"], NIGHT, .2), s.edge(c), 1.1, k=.19)


def testing(s, c):  # the bench: a measure on a screen
    s.shadow(1.5, 3, 7, 4)
    s.box(1.5, 3, 0, 7, 4, 5.2, c)
    s.on("left", (2, 7, 4.7), rr(0, 0, 4.6, 3.6, .3), "#14303a" if not s.night else NIGHT, s.edge(c), 1.1)
    s.on("left", (2, 7, 4.7), "M.5 1.9h.9l.6-1.1 1 2.300.6-1.2h.6", stroke=HL["green"], width=1.9)
    for v in (.5, 1.9):
        s.on("left", (7.2, 7, 4.5 - v), circ(.4, .5, .45), WHITE if not s.night else NIGHT, s.edge(c), 1)
    s.on("left", (2.2, 7, .75), "M0 0h3", stroke=s.edge(c), width=1.4)


def tools(s, c):  # the box you carry
    s.shadow(1.5, 2.8, 7, 4.4)
    s.box(1.5, 2.8, 0, 7, 4.4, 2.9, c)
    s.box(1.2, 2.5, 2.9, 7.6, 5, 1.1, mix(c, "#ffffff", .3))
    for w, col in ((4.6, s.edge(c if s.night else INK)), (1.9, (RED if not s.night else NIGHT))):
        s.line([(3.1, 5, 4), (3.1, 5, 5.9), (6.9, 5, 5.9), (6.9, 5, 4)], col, w)
    s.on("left", (4.3, 7.5, 3.5), rr(0, 0, 1.4, 1.5, .15), HL["yellow"] if not s.night else NIGHT, s.edge(c), 1.1)


def training(s, c):  # the cap
    s.shadow(3, 3, 4, 4)
    s.box(3, 3, 0, 4, 4, 2.9, mix(c, INK, .12))
    s.box(1.1, 1.1, 2.9, 7.8, 7.8, .55, c)
    s.line([(5, 5, 3.5), (8.6, 5.2, 3.5), (8.9, 5.2, 2.9), (8.9, 5.2, 1)], HL["yellow"] if s.night else None, 1.8)
    s.out.append('<circle cx="{}" cy="{}" r="3" fill="{}" stroke="{}" stroke-width="1.3"/>'.format(*map(num, s.p(8.9, 5.2, .8)), HL["yellow"], s.edge(INK)))
    s.on("top", (4.6, 4.6, 3.45), circ(.4, .4, .4), HL["yellow"], s.edge(c), 1)


def timesheet(s, c):  # the site clock
    s.shadow(2.3, 2.6, 5.2, 4.8)
    s.box(2.3, 2.6, 0, 5.2, 4.8, 5.4, c)
    s.on("left", (2.3, 7.4, 5.4), circ(2.6, 2.7, 2.05), WHITE if not s.night else NIGHT, s.edge(c), 1.4)
    s.on("left", (2.3, 7.4, 5.4), "M2.6 1.3v1.4l1.100.7", stroke=s.edge(c if s.night else INK), width=2)
    s.box(4.2, 4.3, 5.4, 1.4, 1.4, .8, RED)


def help_(s, c):  # a signpost
    s.shadow(4, 4, 2, 2)
    s.box(4.6, 4.6, 0, .8, .8, 6.9, WHITE)
    s.box(2, 5.4, 2.7, 6, .7, 3.5, c)
    s.on("left", (3.1, 6.1, 6.35), "M9.3 9.3c.3-1.6 1.5-2.5 3-2.4 1.600.1 2.7 1.2 2.5 2.7-.2 1.8-2.8 2-2.8 4.2M12 17.1v.05", stroke=s.edge(c if s.night else INK), width=2.2, k=.158)


def about(s, c):  # the lamp on its foot
    s.shadow(3.4, 3.4, 3, 3)
    s.box(3.5, 3.5, 0, 3, 3, 1.3, WHITE)
    x, y = s.p(5, 5, 1.3)
    e = s.edge(c)
    s.out.append(path("M{} {}c0-7-8-10-8-20a14 14 0 0 1 28 0c0 10-8 13-8 20z".format(num(x - 6), num(y)), s.tones(c)[0], e, s.width))
    s.out.append(path("M{} {}l3-11 3 7 3-7 3 11".format(num(x - 6), num(y - 1)), stroke=e, width=1.3))


def generator(s, c):  # the label printer: one number, one label
    s.shadow(1.6, 2.6, 6.6, 5)
    s.box(1.6, 2.6, 0, 6.6, 5, 3.4, c)
    s.on("top", (2.3, 3.5, 3.4), rr(0, 0, 5.2, .8, .2), s.edge(c) if not s.night else NIGHT, s.edge(c), 1)
    s.face([(2.8, 3.9, 3.4), (7, 3.9, 3.4), (7, 3.9, 8), (2.8, 3.9, 8)], WHITE if not s.night else "#21262d", s.edge(c))
    for u, w in ((.5, .35), (1.1, .2), (1.6, .45), (2.3, .2), (2.8, .35), (3.4, .2)):
        s.on("left", (2.8 + u, 3.9, 7.5), "M0 0h{0}v1.9h-{0}z".format(w), s.edge(c if s.night else INK))
    s.on("left", (3.3, 3.9, 5), "M0 0h3.2", stroke=s.edge(c if s.night else INK), width=1.5)
    s.on("left", (2.3, 7.6, 2.3), circ(.5, .5, .45), HL["green"], s.edge(c), 1)
    s.on("left", (4, 7.6, 1.8), "M0 0h3.4", stroke=s.edge(c), width=1.5)


MODELS = {"generator": generator, "debuter": debuter, "dashboard": dashboard, "home": home, "headframe": headframe, "goldmine": goldmine, "diamond": diamond,
          "exploration": exploration, "agile": agile, "dynamite": dynamite, "testing": testing, "tools": tools, "training": training,
          "timesheet": timesheet, "help": help_, "about": about}


def mark(key, night=False):
    c = TERM[key] if night else HL[TOOLS[key][1]]
    s = Scene(s=7.1, ox=79, oy=34, night=night)
    s.tile(c)
    MODELS[key](s, c)
    return s.svg()


def mark_sign(key, accent, night=False):
    """A page that is not a tool (ICONS) gets a small sign: its icon printed on a standing panel."""
    _label, fills, ink = ICONS[key]
    s = Scene(s=7.1, ox=79, oy=34, night=night)
    s.tile(accent)
    s.shadow(1.3, 4.4, 7.4, .9)
    s.box(1.3, 4.4, 0, 7.4, .9, 7.2, WHITE)
    at = (1.9, 5.3, 6.7)
    for d, t in fills:
        s.on("left", at, d, accent if not night else mix(accent, NIGHT, .5), k=.258)
    for d in ink:
        s.on("left", at, d, stroke=INK if not night else accent, width=2, k=.258)
    return s.svg()


def empty(night=False):
    """An empty page, 220 x 150: the plot is ready, the block to put on it is only dotted, and the pencil waits."""
    s = Scene(s=9.6, ox=112, oy=44, night=night, width=1.7)
    s.tile(HL["blue"] if not night else "#79c0ff")
    dots = ' stroke-dasharray="1 5"'
    corner = {k: (2 + 4.6 * (k & 1), 1.6 + 4.6 * (k >> 1 & 1), 4 * (k >> 2)) for k in range(8)}
    for a, b in ((0, 1), (0, 2), (0, 4), (1, 3), (2, 3), (1, 5), (2, 6), (3, 7), (4, 5), (4, 6), (5, 7), (6, 7)):
        s.line([corner[a], corner[b]], width=1.9, extra=dots)
    s.shadow(1.8, 8, 5.8, .8)
    s.box(1, 8, 0, .9, .8, .8, HL["pink"])
    s.box(1.9, 8, 0, 4.7, .8, .8, HL["yellow"])
    s.out.append(path(poly([s.p(6.6, 8, .8), s.p(8.3, 8.4, .4), s.p(6.6, 8.8, 0), s.p(6.6, 8.8, .8)]), "#f6dfc0" if not night else "#8b949e", s.edge(INK), s.width))
    s.out.append(path(circ(*s.p(8.2, 8.45, .4), 1.5), s.edge(INK)))
    return s.svg(220, 150)
