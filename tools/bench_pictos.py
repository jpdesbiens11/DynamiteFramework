"""Pictograms of « Banc d'essai » (0.8.0, D-F-065): what each floor of the scaffolding adds, and the trap. Drawn like those of Forge (tools/forge_pictos.py: same grid, same roles
of a shape, no text inside), written by tools/make_sketch_assets.py into static/img/bench.svg (Carnet) and bench-term.svg (Terminal)."""
import math

from forge_pictos import PICTOS as F
from forge_pictos import _arrow, _dot, _shield
from story_pictos import PICTOS as S

PI = math.pi


def _wave(x, y, w, n=2, h=1.5):
    """Air that moves: a line that undulates."""
    step = w / (2.0 * n)
    return (("curve", [(x + i * step, y + (h if i % 2 else -h) * (0.3 if i in (0, 2 * n) else 1)) for i in range(2 * n + 1)], False), "s")


def _flame(x, y, s=1.0):
    return (("curve", [(x, y - 4 * s), (x + 2.6 * s, y - 0.4 * s), (x + 1.8 * s, y + 2.6 * s), (x - 1.8 * s, y + 2.6 * s), (x - 2.6 * s, y - 0.2 * s), (x - 0.8 * s, y - 1.6 * s), (x, y - 4 * s)], True), "f:orange")


PICTOS = {
    "wall": [(("rect", 8.4, 2.6, 7.2, 18.8), "f:yellow")] + _arrow(1.6, 12, 6.8, 12, 2.4) + _arrow(17.2, 12, 22.4, 12, 2.4),
    "air": [(("rect", 9, 2.6, 6, 18.8), "f:yellow"), _wave(1, 7, 6.4), _wave(1, 12, 6.4), _wave(1, 17, 6.4), _wave(16.8, 7, 6.4), _wave(16.8, 12, 6.4), _wave(16.8, 17, 6.4)],
    "layers": [(("rect", 3.4, 2.8, 7, 18.4), "f:yellow"), (("rect", 13.6, 2.8, 7, 18.4), "f:cyan"), (("poly", [(12, 3.2), (11.2, 6.2), (12.8, 9), (11.2, 12), (12.8, 15), (11.2, 18), (12, 20.8)], False), "s")],
    "heat": [(("rect", 3.2, 2.8, 17.6, 18.4), "f:yellow"), _flame(8.2, 9, 0.9), _flame(15.8, 9, 0.9), _flame(12, 16.4, 0.9)],
    "radiation": [(("rect", 2.4, 2.8, 6.4, 18.4), "f:orange")] + _arrow(11, 7.4, 21, 3.4, 2.6) + _arrow(11, 12, 22, 12, 2.6) + _arrow(11, 16.6, 21, 20.6, 2.6),
    "clock": S["horloge"],
    "grid": [(("rect", 2.6, 5, 18.8, 14), "f:cyan"), (("rect", 2.6, 5, 18.8, 4.6), "h:orange"), (("line", 8.9, 5, 8.9, 19), "s"), (("line", 15.1, 5, 15.1, 19), "s"), (("line", 2.6, 9.6, 21.4, 9.6), "s"),
             (("line", 2.6, 14.3, 21.4, 14.3), "s")],
    "missing": [(("poly", [(2.6, 9), (9.4, 9), (9.4, 15), (2.6, 15)], True), "f:yellow"), (("poly", [(14.6, 9), (21.4, 9), (21.4, 15), (14.6, 15)], True), "f:yellow"), (("line", 1, 15, 9.4, 15), "s"),
                (("line", 14.6, 15, 23, 15), "s"), (("curve", [(10.4, 4.6), (11, 2.6), (13.2, 2.4), (14, 4.4), (12.4, 6.2), (12.1, 8)], False), "s"), _dot(12.1, 10.6, 0.9), (("line", 12, 16.6, 12, 21), "s"),
                (("poly", [(10.2, 19), (12, 21.4), (13.8, 19)], False), "s")],
    "formula": [(("rect", 2.6, 4.4, 18.8, 15.2), "f:ice"), (("line", 5.8, 9.4, 10.2, 14.6), "s"), (("line", 10.2, 9.4, 5.8, 14.6), "s"), (("line", 13.2, 10.6, 18, 10.6), "s"), (("line", 13.2, 13.6, 18, 13.6), "s")],
    "guard": [_shield("f:blue"), (("line", 8.4, 8.4, 15.6, 15.6), "s"), (("line", 15.6, 8.4, 8.4, 15.6), "s")],
    "system": [(("poly", [(6, 3), (3.4, 3), (3.4, 21), (6, 21)], False), "s"), (("poly", [(18, 3), (20.6, 3), (20.6, 21), (18, 21)], False), "s")] +
              [(("rect", 5.6 + 4.6 * c, 4.4 + 5.2 * r, 3.6, 4.2), "f:cyan" if abs(r - c) < 2 else "s") for r in range(3) for c in range(3) if abs(r - c) < 2],
    "bug": [(("ellipse", 12, 13.4, 5, 6.6), "f:red"), (("ellipse", 12, 5.4, 2.8, 2.2), "f:red"), (("line", 12, 7.4, 12, 19.8), "s")] +
           [(("line", 12 + k * 4.6, y, 12 + k * 9, y + d), "s") for k in (-1, 1) for y, d in ((10, -2.6), (13.4, 0), (17, 2.6))],
    "speed": [(("arc", 12, 15, 9.4, 9.4, PI, PI), "f:green"), (("line", 2.6, 15, 21.4, 15), "s"), (("line", 12, 15, 17, 8.8), "s"), _dot(12, 15, 1.5), (("line", 12, 5.6, 12, 7.6), "s"), (("line", 5.4, 8.4, 6.8, 9.8), "s")],
    "own": F["research"],
    "robot": F["ai"],
    "flag": F["flag"],
}
