"""The two large pictures in volume: the scaffold (sign-in page) and the map of the site, every tool on its plot.

The scaffold keeps the meaning it has on the platform: the processes are the scaffold, what rises in the middle is what the company
builds for its client. Somebody wears the jetpack.
"""
import math

from visual_icons import TOOLS
from visual_draw import HL, INK, circ, gear, mix, num, path, poly, rr, svg
from visual_models import MODELS, Scene

WHITE = "#ffffff"
CHIP = rr(-1.3, -1.3, 2.6, 2.6, .3) + "".join("M{0} -1.3v-.7M{0} 1.3v.7M-1.3 {0}h-.7M1.3 {0}h.7".format(u) for u in (-.7, 0, .7))
CODE = "M-1.1-1.3-2.3 0l1.2 1.3M1.1-1.3 2.3 0 1.1 1.3M.5-1.7-.5 1.7"


def person(s, at, colour, k=1.0, jet=False, robot=False, hat=False):
    """Small figure drawn upright at a point of the ground."""
    x, y = s.p(*at)
    u = k * s.s / 6
    f = lambda data, **kw: data.format(**{a: num(v) for a, v in kw.items()})  # noqa: E731
    edge, w = s.edge(INK), s.width
    body = f("M{a} {b}v-{h}a{r} {r} 0 0 1 {q} 0v{h}z", a=x - 5 * u, b=y, h=9 * u, r=5 * u, q=10 * u)
    if jet:
        for dx in (-7.4, 7.4):
            s.out.append(path(f("M{a} {b}l{c} {e}l{c} -{e}z", a=x + dx * u - 2 * u, b=y - 1.5 * u, c=2 * u, e=9 * u), HL["orange"] if not s.night else mix(HL["orange"], "#0d1117", .3), edge, w * .8))
            s.out.append(path(rr(x + dx * u - 2.4 * u, y - 12 * u, 4.8 * u, 11 * u, 2 * u), "#f1f3f5" if not s.night else "#30363d", edge, w))
    s.out.append(path(body, colour if not s.night else mix(colour, "#0d1117", .5), edge, w))
    if robot:
        s.out.append(path(rr(x - 5 * u, y - 24 * u, 10 * u, 8 * u, 2 * u), HL["cyan"] if not s.night else mix(HL["cyan"], "#0d1117", .4), edge, w))
        s.out.append(path(f("M{a} {b}v{c}M{d} {b}v{c}M{x} {y}v-{e}", a=x - 2 * u, b=y - 21 * u, c=1.4 * u, d=x + 2 * u, x=x, y=y - 24 * u, e=3.4 * u), stroke=edge, width=w))
        return
    s.out.append(path(circ(x, y - 19 * u, 4.6 * u), "#ffe2c9" if not s.night else "#8b949e", edge, w))
    if hat:
        s.out.append(path(f("M{a} {b}a{r} {r} 0 0 1 {q} 0z", a=x - 5.4 * u, b=y - 19.6 * u, r=5.4 * u, q=10.8 * u), HL["yellow"] if not s.night else mix(HL["yellow"], "#0d1117", .3), edge, w))


def tower(s, floors=3, h=5.8):
    """What is built, floor after floor, with its scaffold on the two sides that show. Its plot is 14 units wide."""
    edge = s.edge(INK)
    s.shadow(4, 4, 7.4, 7.4)
    faces = ((gear(0, 0, 1.55, 1.1), HL["lime"]), (CHIP, HL["green"]), (CODE, HL["ice"]))
    for k in range(floors):
        d, c = faces[k]
        s.box(4, 4, h * k, 6, 6, h, c)
        at = (7, 10, h * k + h * .46)
        s.on("left", at, d, WHITE if not s.night and k < 2 else "none", edge, 2.1, k=1 if k == 0 else .82)
        if k == 0:
            s.on("left", at, circ(0, 0, .5), c if not s.night else "none", edge, 1.6)
    top = h * floors
    for a, b in (((4.4, 10, top), (6.4, 7.6, top + 5)), ((9.6, 10, top), (7.6, 7.6, top + 5)), ((10, 4.4, top), (7.6, 6.4, top + 5))):
        s.line([a, b], width=2.4)
    cx, cy = s.p(7, 7, top + 6.2)
    r = 2.1 * s.s
    s.out.append(path(circ(cx, cy, r), HL["yellow"] if not s.night else mix(HL["yellow"], "#0d1117", .4), edge, 2.2))
    s.out.append(path("".join("M{} {}L{} {}".format(num(cx - r * math.cos(t)), num(cy - r * math.sin(t)), num(cx + r * math.cos(t)), num(cy + r * math.sin(t)))
                              for t in (0, math.pi / 3, 2 * math.pi / 3)), stroke=edge, width=1.3))
    s.out.append(path(circ(cx, cy, r * .2), edge))
    for k in range(floors + 1):
        z = h * k
        if k:
            s.box(10.2, 3.6, z - .3, 1, 6.6, .4, HL["orange"])
            s.box(3.6, 10.2, z - .3, 7.6, 1, .4, HL["yellow"])
            s.line([(3.6, 11.2, z + 1.5), (11.2, 11.2, z + 1.5), (11.2, 3.6, z + 1.5)], width=1.2)
        if k < floors:
            s.line([(11.2, 11.2, z + .2), (11.2, 3.6, z + h - .4)], width=1.1, extra=' stroke-opacity=".6"')
    for x, y in ((3.6, 11.2), (11.2, 11.2), (11.2, 3.6)):
        s.line([(x, y, 0), (x, y, top + 2)], width=2.3)


def clients(s, x, y):
    """Who it is built for: two people on their own small plot."""
    t = Scene(s=s.s, night=s.night, width=s.width)
    t.ox, t.oy = s.p(x, y)
    t.tile(HL["violet"] if not s.night else "#d2a8ff", size=5.4, thick=.9, grid=False)
    person(t, (1.9, 3.4, 0), HL["blue"], .95)
    person(t, (3.7, 2.4, 0), HL["teal"], .85)
    s.out += t.out


def hero(night=False):
    """Sign-in page, 360 x 420: same story as the present drawing."""
    s = Scene(s=11.4, ox=157, oy=216, night=night, width=1.9)
    s.tile(HL["lime"] if not night else "#c3e063", size=14, thick=1.1)
    tower(s, h=5.6)
    person(s, (5.4, 10.9, 5.8), HL["pink"], .8, hat=True)
    person(s, (10.9, 6.4, 11.4), WHITE, .8, robot=True)
    person(s, (2.2, 15.2, 13.6), HL["violet"], 1, jet=True, hat=True)
    s.line([(14.4, 7, 0), (16.8, 7, 0)], width=3, extra=' stroke-dasharray="1 8"')
    clients(s, 17, 3.6)
    return svg("".join(s.out), 360, 420)


# where each tool stands around the scaffold: column, row, on a grid whose centre (4 cells) is the building
PLOTS = {"goldmine": (0, 1), "diamond": (0, 2), "headframe": (0, 3), "exploration": (1, 3), "agile": (2, 3), "testing": (3, 3), "dynamite": (3, 2),
         "timesheet": (3, 1), "training": (3, 0), "tools": (2, 0), "dashboard": (1, 0), "debuter": (0, 4)}
PITCH = 13.6


def site_map(night=False, s=10.0, w=1030, h=600, ox=572, oy=64):
    """Every tool on its plot, in the order of the top bar, around what is being built."""
    base = Scene(s=s, ox=ox, oy=oy, night=night, width=1.6)
    road = mix(HL["yellow"], INK, .35) if not night else "#8b949e"
    mid = lambda key: (PLOTS[key][0] * PITCH + 5, PLOTS[key][1] * PITCH + 5, -.9)  # noqa: E731
    chain = ["debuter", "headframe", "exploration", "agile", "testing", "dynamite", "timesheet", "training", "tools", "dashboard"]
    base.line([mid(k) for k in chain], road, 3, ' stroke-dasharray="1 9"')
    base.line([mid(k) for k in ("headframe", "diamond", "goldmine")], road, 3, ' stroke-dasharray="1 9"')
    plots = [(c + r, k, c * PITCH, r * PITCH) for k, (c, r) in PLOTS.items()] + [(3.01, None, PITCH, PITCH)]
    for _depth, key, x, y in sorted(plots, key=lambda v: v[0]):
        px, py = base.p(x, y)
        if key is None:
            side = 2 * PITCH - 3.6
            ground = Scene(s=s, ox=px, oy=py, night=night, width=1.8)
            ground.tile(HL["lime"] if not night else "#c3e063", size=side)
            gap = (side - 14 * 1.32) / 2
            t = Scene(s=s * 1.32, night=night, width=1.9)
            t.ox, t.oy = base.p(x + gap, y + gap)
            tower(t, h=4.9)
            person(t, (5.4, 10.9, 5), HL["pink"], .66, hat=True)
            person(t, (10.9, 6.4, 9.9), WHITE, .66, robot=True)
            person(t, (-.5, 12.5, 15.5), HL["violet"], .85, jet=True, hat=True)
            base.out += ground.out + t.out
            continue
        c = HL[TOOLS[key][1]]
        t = Scene(s=s, ox=px, oy=py, night=night, width=1.6)
        t.tile(c)
        MODELS[key](t, c)
        base.out += t.out
    return svg("".join(base.out), w, h)


def site_labels(s=10.0, ox=572, oy=64):
    """Where to write each tool's name on the map: {key: (x, y)} = the middle of the BOTTOM edge of the label, on the front corner of the plot.
    The label lies on its own plot, so nobody reads it as the name of the object behind or in front. The words stay HTML: read, searched, translated."""
    base = Scene(s=s, ox=ox, oy=oy)
    return {k: base.p(c * PITCH + 10, r * PITCH + 10, -.9) for k, (c, r) in PLOTS.items()}
