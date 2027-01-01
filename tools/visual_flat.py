"""The small things, flat: icons of 24 x 24 and check boxes, for the two themes (0.7.0, D-F-050).

Notebook: one pencil line that closes, in the colour of the text, over a highlighter stroke a little off the line.
Terminal: the same line, crisp and lit in the colour of its tool.
"""
import math
import zlib

from visual_draw import HL, INK, colour, path, rr, svg, warp
from visual_icons import ALIAS, CHECK, ICONS, TOOLS

TERM = {"dashboard": "#58a6ff", "goldmine": "#e3b341", "dynamite": "#ffa657", "agile": "#79c0ff", "testing": "#7ee787",
        "exploration": "#d2a8ff", "tools": "#56d4dd", "training": "#ff7eb6", "timesheet": "#3fb9a3", "generator": "#ff7b72",
        "help": "#e3b341", "about": "#f2cc60", "headframe": "#c3e063", "diamond": "#a5d6ff", "debuter": "#f2cc60", "home": "#e6edf3"}
NIGHT = "#0d1117"   # the dark page


def seed(name):
    return (zlib.crc32(name.encode()) % 628) / 100


def body(key, term=False):
    """The strokes of one icon. A tool has its own colour. A page or an action takes the colour of the tool it is shown in: its tint has no
    fill of its own, so it inherits the one sketch.css gives to .sk-icon (--acc); its line follows the colour of the text."""
    accent = None
    if key in TOOLS:
        _label, accent, fills, ink = TOOLS[key]
        accent = TERM[key] if term else HL[accent]
    else:
        _label, fills, ink = ICONS[key]
    line = accent if term and accent else "currentColor"
    hand = (lambda d: d) if term else (lambda d: warp(d, 0.14, seed(key)))  # noqa: E731
    under = ""
    for d, tone in fills:
        if tone != "w":
            own = "" if accent is None and tone == "a" else ' fill="{}"'.format(accent if term else colour(tone, accent or HL["blue"]))
            under += '<path d="{}"{} fill-opacity="{}"/>'.format(hand(d), own, ".2" if term else ".8")
    if under and not term:
        under = '<g transform="translate(.9 .8)">' + under + "</g>"
    return under + "".join(path(hand(d), stroke=line, width=1.8) for d in ink)


def sprite(term=False):
    """One file, one <symbol id="i-name"> per icon."""
    names = dict({k: k for k in list(TOOLS) + list(ICONS)}, **ALIAS)
    rows = ['<symbol id="i-{}" viewBox="0 0 24 24">{}</symbol>'.format(name, body(key, term)) for name, key in sorted(names.items())]
    return "\n".join(['<svg xmlns="http://www.w3.org/2000/svg" style="display:none">'] + rows + ["</svg>"]) + "\n"


def box(kind, term=False):
    """A check box: « off », « on » (the pencil tick leaves its box), « part », « lock » (off and disabled), « held » (on and disabled)."""
    ink, paper, grey = ("#e6edf3", "#161b22", "#6e7681") if term else (INK, "#ffffff", "#8590a2")
    frame = warp(rr(3.4, 4.4, 15.6, 15.6, 2.6), .22, 1.3)
    line = grey if kind in ("lock", "held") else ink
    out = path(frame, "none" if kind in ("lock", "held") else paper, line, 1.8)
    if kind in ("on", "held"):
        if kind == "on":
            out += path(frame, HL["green"], extra=' fill-opacity=".38" transform="translate(.9 .8)"')
        out += path(CHECK, line, extra=' transform="translate(1.6 -1.2)"')
    elif kind == "part":
        out += path("M7.8 12.2h7.8", stroke=line, width=2.8)
    return svg(out, 24, 24)
