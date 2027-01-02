"""« Banc d'essai » (0.8.0, D-F-065): a bench whose own answers are wrong would teach the contrary of the truth. Each figure of the simulation scaffold is worked
out again here by another method (finite differences), and each test of the code scaffold passes a good function and stops the usual wrong one."""
import math
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules.testing import bench_cases as B  # noqa: E402
from modules.testing import bench_read as R  # noqa: E402
from modules.testing import bench_tool as tool  # noqa: E402

SIM = {s["key"]: s for s in B.SIMULATION}
CODE = {s["key"]: s for s in B.CODING}
SIGMA = 5.670374419e-8


def solve(a, b, c, d):
    """Three diagonals, on copies."""
    n, b, d = len(b), list(b), list(d)
    for i in range(1, n):
        w = a[i] / b[i - 1]
        b[i] -= w * c[i - 1]
        d[i] -= w * d[i - 1]
    x = [d[-1] / b[-1]]
    for i in range(n - 2, -1, -1):
        x.append((d[i] - c[i] * x[-1]) / b[i])
    return x[::-1]


def wall(layers, left, right, source=0.0, cells=100):
    """Finite volumes across a wall. layers: [(thickness, k, contact resistance after it)]; a side: ("t", T) | ("h", h, T) | ("q", flux in).
    Returns (flux through the right face, temperatures at the faces of the layers)."""
    size, res, cond = [], [], []
    for e, k, contact in layers:
        size += [e / cells] * cells
        res += [e / cells / k / 2] * cells
        cond += [0] * (cells - 1) + [contact]
    n = len(size)
    g = [1 / (res[i] + cond[i] + res[i + 1]) for i in range(n - 1)]
    a, b, c, d = [0.0] * n, [0.0] * n, [0.0] * n, [source * s for s in size]
    for i, v in enumerate(g):
        b[i] += v
        b[i + 1] += v
        c[i] -= v
        a[i + 1] -= v

    def side(i, what):
        if what[0] == "q":
            d[i] += what[1]
            return None
        r = res[i] + (1 / what[1] if what[0] == "h" else 0)
        b[i] += 1 / r
        d[i] += what[-1] / r
        return r
    side(0, left)
    r_out = side(n - 1, right)
    t = solve(a, b, c, d)
    faces = []
    for j in range(len(layers)):
        i, o = j * cells, (j + 1) * cells - 1
        q_in = (g[i - 1] * (t[i - 1] - t[i]) if i else left[1] if left[0] == "q" else (left[-1] - t[0]) / (res[0] + (1 / left[1] if left[0] == "h" else 0)))
        q_out = g[o] * (t[o] - t[o + 1]) if o < n - 1 else (t[-1] - right[-1]) / r_out
        faces.append((t[i] + q_in * res[i], t[o] - q_out * res[o]))
    return (t[-1] - right[-1]) / r_out, faces


class SimulationTest(unittest.TestCase):
    def check(self, key, **values):
        for c in SIM[key]["checks"]:
            self.assertLess(abs(values[c["name"]] - c["value"]), abs(c["value"]) * c["tol"] / 100 / 4, (key, c["name"], values[c["name"]]))
        self.assertEqual(len(values), len(SIM[key]["checks"]))

    def test_conduction(self):
        q, _ = wall([(.003, 45, 0), (.009, 45, 0)], ("t", 86), ("t", 31))
        self.check("sim-1", PHI=q, TM=_[0][1])

    def test_air_on_both_sides(self):
        q, faces = wall([(.18, 1.6, 0)], ("h", 8, 21), ("h", 23, -14))
        self.check("sim-2", PHI=q, TI=faces[0][0])

    def test_contact(self):
        q, faces = wall([(.010, 170, 1.5e-3), (.001, .35, 0)], ("t", 95), ("h", 400, 24))
        self.check("sim-3", PHI=q, TA=faces[0][1], TP=faces[1][0])

    def test_heat_inside(self):
        _q, faces = wall([(.03, 14, 0)], ("q", 0), ("h", 900, 35), 1.2e6)
        self.check("sim-4", TS=faces[0][1], TMAX=faces[0][0])

    def test_radiation(self):
        t = 400.0
        for _ in range(30):  # Newton
            t -= (12 * (t - 295.15) + .85 * SIGMA * (t ** 4 - 278.15 ** 4) - 900) / (12 + 4 * .85 * SIGMA * t ** 3)
        self.check("sim-5", T=t - 273.15, PR=.85 * SIGMA * (t ** 4 - 278.15 ** 4))

    def test_time(self):
        middle, face = cool(.06, 21, 7800, 500, 700, 320, 40, 90)
        self.check("sim-6", TC=middle, TF=face)

    def test_two_dimensions(self):
        nx, ny, w = 80, 40, 1.93
        t = [[0.0] * (nx + 1) for _ in range(ny)] + [[1.0] * (nx + 1)]
        for _ in range(500):
            for j in range(1, ny):
                r, up, down = t[j], t[j + 1], t[j - 1]
                for i in range(1, nx):
                    r[i] += w * ((r[i - 1] + r[i + 1] + up[i] + down[i]) / 4 - r[i])
        self.check("sim-7", TC=30 + 120 * t[ny // 2][nx // 2], TQ=30 + 120 * t[3 * ny // 4][nx // 4])

    def test_a_known_mistake_is_never_within_the_tolerance(self):
        for s in B.SIMULATION:
            for c in s["checks"]:
                for value, _why in c.get("slips", []):
                    self.assertFalse(R.near(value, c["value"], c["tol"] * 3), (s["key"], c["name"]))

    def test_nothing_gives_the_trap_away(self):
        for key, ladder in (("sim-8", SIM), ("code-8", CODE)):
            asked = B.asked(ladder[key])
            self.assertEqual(asked.count("REPONSE MANQUE"), 1)
            self.assertEqual(asked.split("\n")[-1], B.asked(ladder[key[:-1] + "1"]).split("\n")[-1])  # the same last words as the others
        self.assertIn("REPONSE TS = nombre", B.asked(SIM["sim-8"]))


def cool(e, k, rho, c, h, t0, tf, duree, n=120, steps=900):
    """Half a plate, implicit: (middle, face)."""
    if duree <= 0:
        return t0, t0
    half, t, done = e / 2, [float(t0)] * n, 0.0
    dx = half / n
    for s in range(steps):
        end = duree * ((s + 1) / steps) ** 2  # small steps first
        dt, done = end - done, end
        f = k * dt / (rho * c * dx * dx)
        last = dt / (rho * c * dx * (1 / h + dx / 2 / k))
        t = solve([0] + [-f] * (n - 1), [1 + f] + [1 + 2 * f] * (n - 2) + [1 + f + last], [-f] * (n - 1) + [0], t[:-1] + [t[-1] + last * tf])
    return t[0], t[-1] - (t[-1] - tf) / (1 / h + dx / 2 / k) * dx / 2 / k


COOL = '''
def refroidir(e, k, rho, c, h, t0, tf, duree):
    if duree <= 0:
        return t0
    n, m = 60, 600
    dx = e / 2 / n
    t = [float(t0)] * n
    done = 0.0
    for s in range(m):
        end = duree * ((s + 1) / m) ** 2
        dt, done = end - done, end
        f = k * dt / (rho * c * dx * dx)
        g = dt / (rho * c * dx * (1 / h + dx / 2 / k))
        b = [1 + f] + [1 + 2 * f] * (n - 2) + [1 + f + g]
        d = t[:]
        d[-1] += g * tf
        for i in range(1, n):
            w = -f / b[i - 1]
            b[i] += w * f
            d[i] -= w * d[i - 1]
        t[-1] = d[-1] / b[-1]
        for i in range(n - 2, -1, -1):
            t[i] = (d[i] + f * t[i + 1]) / b[i]
    return t[0]
'''
GOOD = {
    "code-1": "def flux(k, e, t1, t2):\n    return k * (t1 - t2) / (e / 1000)",
    "code-2": "def mur(couches, h1, h2, t1, t2):\n    r = 1 / h1 + sum(e / k for e, k in couches) + 1 / h2\n    q = (t1 - t2) / r\n    t = [t1 - q / h1]\n    for e, k in couches:\n"
              "        t.append(t[-1] - q * e / k)\n    return q, t",
    "code-3": "import re\ndef epaisseur(texte):\n    m = re.fullmatch(r'\\s*([-+]?\\d*[.,]?\\d+)\\s*(mm|cm|m)\\s*', texte, re.I)\n    if not m:\n        raise ValueError(texte)\n"
              "    v = float(m.group(1).replace(',', '.')) * {'mm': .001, 'cm': .01, 'm': 1}[m.group(2).lower()]\n    if v <= 0:\n        raise ValueError(texte)\n    return v",
    "code-4": "def tridiagonal(a, b, c, d):\n    n, b, d = len(b), list(b), list(d)\n    for i in range(1, n):\n        w = a[i] / b[i - 1]\n        b[i] -= w * c[i - 1]\n        d[i] -= w * d[i - 1]\n"
              "    x = [0.0] * n\n    x[-1] = d[-1] / b[-1]\n    for i in range(n - 2, -1, -1):\n        x[i] = (d[i] - c[i] * x[i + 1]) / b[i]\n    return x",
    "code-5": B.PROFILE.replace("dx = e / n", "dx = e / (n - 1)").replace("(k * t[-2] + h * tf) / (k + h)", "(k / dx * t[-2] + h * tf) / (k / dx + h)"),
    "code-6": COOL,
    "code-7": "def moyenne_mobile(valeurs, n):\n    if not 1 <= n <= len(valeurs):\n        raise ValueError(n)\n    s = sum(valeurs[:n])\n    out = [s / n]\n    for i in range(n, len(valeurs)):\n"
              "        s += valeurs[i] - valeurs[i - n]\n        out.append(s / n)\n    return out",
}
# the usual slip of each step -> the number of the test that must stop it
WRONG = {
    "code-1": [("def flux(k, e, t1, t2):\n    return k * (t1 - t2) / e", 1), ("def flux(k, e, t1, t2):\n    return abs(k * (t1 - t2) / (e / 1000))", 2)],
    "code-2": [(GOOD["code-2"].replace("1 / h1 + ", "").replace(" + 1 / h2", ""), 1), (GOOD["code-2"].replace("(t1 - t2) / r", "abs(t1 - t2) / r"), 2)],
    "code-3": [("def epaisseur(texte):\n    t = texte.strip().lower().replace(',', '.')\n    for u, f in (('mm', .001), ('cm', .01), ('m', 1)):\n        if t.endswith(u):\n"
                "            v = float(t[:-len(u)])\n            if v <= 0:\n                raise ValueError(t)\n            return v * f\n    raise ValueError(t)", 0),
               (GOOD["code-3"].replace("    if v <= 0:\n        raise ValueError(texte)\n", ""), 4), (GOOD["code-3"].replace("fullmatch", "match"), 3)],
    "code-4": [(GOOD["code-4"].replace("list(b), list(d)", "b, d"), 4)],
    "code-5": [(B.PROFILE, 2), (B.PROFILE.replace("dx = e / n", "dx = e / (n - 1)"), 2)],
    "code-6": [("import math\ndef refroidir(e, k, rho, c, h, t0, tf, duree):\n    return tf + (t0 - tf) * math.exp(-h * duree / (rho * c * e / 2))", 1)],
    "code-7": [("def moyenne_mobile(valeurs, n):\n    if not 1 <= n <= len(valeurs):\n        raise ValueError(n)\n    return [sum(valeurs[i:i + n]) / n for i in range(len(valeurs) - n + 1)]", 4)],
}


class CodeTest(unittest.TestCase):
    def test_a_good_function_passes_and_the_usual_mistake_is_stopped(self):
        asked = [(key, code, None) for key, code in GOOD.items()] + [(key, code, where) for key, wrongs in WRONG.items() for code, where in wrongs]
        with ThreadPoolExecutor(4) as pool:  # each one runs in its own process
            said = list(pool.map(lambda a: tool.run_code(a[1], CODE[a[0]]["tests"]), asked))
        for (key, code, where), got in zip(asked, said):
            with self.subTest(key, where=where):
                self.assertEqual(R.screen(code), "")
                self.assertEqual(len(got), len(CODE[key]["tests"].split("\n")))
                self.assertEqual([(i, c["got"]) for i, c in enumerate(got, 1) if not c["ok"]][:1] if where is None else [i for i, c in enumerate(got, 1) if not c["ok"]][:1],
                                 [where] if where else [])

    def test_the_two_scaffolds(self):
        steps = B.all_steps()
        self.assertEqual([(ladder, n) for ladder, n, _ in steps], [(ladder, n) for ladder, _ in B.LADDERS for n in range(1, 9)])
        self.assertEqual(len({c["key"] for *_, c in steps}), 16)
        self.assertEqual([c["kind"] for *_, c in steps if c["kind"] == "missing"], ["missing"] * 2)
        for *_, c in steps:
            self.assertTrue(all(c[k] for k in ("title", "adds", "picto", "prompt", "solution", "source")), c["key"])


if __name__ == "__main__":
    unittest.main()
