"""The pictograms of Forge (0.6.0, D-F-038, JP: « que le contenu de Forge ne tombe pas en version textuelle seulement »): the two sprites come from the
generator and hold the same drawings, no image holds a text, every word of the lists of Forge has its drawing, and every drawing a page names exists."""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "tools"))

import forge_pictos  # noqa: E402
import make_sketch_assets  # noqa: E402
from modules.headframe import labels as L  # noqa: E402
from sketch_rough import Pen  # noqa: E402

JS = BASE_DIR / "static" / "js" / "headframe"
# a list of draw.js -> the words it draws
LISTS = {"site": [key for key, *_ in L.SITE], "actors": L.ACTORS, "places": L.PLACES, "kinds": L.TOOL_KINDS, "natures": L.NATURES, "leaves": L.LEAVES, "fit": [f[0] for f in L.FIT], "verdicts": L.FIT_VERDICTS,
         "control": L.CONTROL, "trials": L.TRIALS, "gains": L.GAIN_KINDS, "risks": L.RISK_CATEGORIES, "data_places": L.DATA_PLACES, "stages": L.STAGES, "modes": L.PILOT_MODES, "partners": L.PILOT_KINDS,
         "formats": L.FORMATS, "audiences": L.AUDIENCES, "families": L.FAMILIES, "horizons": L.HORIZONS, "evidence": L.EVIDENCE, "replies": L.REPLIES, "pages": list(L.BEFORE) + list(L.PHASE_OF)}
# draw.js alone, in a page that holds nothing: its lists, then the drawing of each word asked for
READ = """const fs = require("fs"), vm = require("vm"); const DA = { headframe: {}, el() {} };
const box = { DA, document: {}, console }; box.window = box; vm.createContext(box); vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), box);
const asked = JSON.parse(process.argv[2]), H = DA.headframe;
console.log(JSON.stringify({ lists: Object.keys(H.DRAWN), drawn: Object.fromEntries(Object.entries(asked).map(([list, words]) => [list, Object.fromEntries(words.map((w) => [w, H.drawn(list, w)]))])) }));"""


class SpriteTest(unittest.TestCase):
    def test_both_sprites_come_from_the_generator(self):
        for name, term in (("forge.svg", False), ("forge-term.svg", True)):
            sprite = (BASE_DIR / "static" / "img" / name).read_text(encoding="utf-8")
            self.assertEqual(re.findall(r'<symbol id="f-([\w]+)"', sprite), list(forge_pictos.PICTOS), name)
            self.assertNotIn("<text", sprite)
            self.assertTrue(sprite == forge_pictos.sprite(Pen, make_sketch_assets.HL, term=term), name + " is not what tools/forge_pictos.py draws: run tools/make_sketch_assets.py")

    def test_the_wind_grows_with_the_force(self):
        self.assertEqual([k for k in forge_pictos.PICTOS if k.startswith("wind")], ["wind{}".format(n) for n in range(6)])
        self.assertEqual(sorted(L.FORCES), [1, 2, 3, 4, 5])


class WordTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "node is needed to read draw.js")
    def test_every_word_of_forge_has_its_drawing(self):
        run = subprocess.run(["node", "-e", READ, str(JS / "draw.js"), json.dumps({k: list(v) for k, v in LISTS.items()})], capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)
        said = json.loads(run.stdout)
        self.assertEqual(set(said["lists"]), set(LISTS))
        bare = [(name, word, key) for name, words in said["drawn"].items() for word, key in words.items() if key not in forge_pictos.PICTOS or (key == "unknown" and word not in ("", "none", "unknown"))]
        self.assertEqual(bare, [])

    def test_every_drawing_a_page_names_exists(self):
        named = set()
        for file in JS.glob("*.js"):
            code = file.read_text(encoding="utf-8")
            named |= {(file.name, key) for key in re.findall(r'H\.(?:picto|sign|mark)\("(\w+)"', code)}
            named |= {(file.name, key) for pair in re.findall(r'H\.(?:picto|sign|mark)\([^"()]*\? "(\w+)" : "(\w+)"', code) for key in pair}
        self.assertGreater(len(named), 40)
        self.assertEqual(sorted(n for n in named if n[1] not in forge_pictos.PICTOS), [])


if __name__ == "__main__":
    unittest.main()
