"""Every script of the platform starts: those of static/index.html, then each tab with what it asks for, in a page of its own (node)."""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from core import modules
from tests.server import BASE_DIR

STATIC = BASE_DIR / "static"


class ScreensLoad(unittest.TestCase):
    def test_every_script_starts(self):
        first = re.findall(r'<script[^>]*src="/?([^"?]+)', (STATIC / "index.html").read_text("utf-8"))
        own = {e["key"]: [s.lstrip("/") for s in e.get("scripts", [])] for e in modules.MODULE_MANIFEST}

        def asked(key, seen=()):
            """The scripts of a tab, after those of the tabs it needs."""
            return [s for k in modules.REQUIRES.get(key, ()) if k not in seen for s in asked(k, seen + (key,))] + own[key]
        pages = {key: list(dict.fromkeys(first + asked(key))) for key in own}
        self.assertGreater(len(first), 50)
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "pages.json"
            file.write_text(json.dumps(pages), "utf-8")
            run = subprocess.run(["node", str(BASE_DIR / "tests" / "js" / "driver" / "screens_load.js"), str(file)], capture_output=True, text=True, timeout=110)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["failures"], [])
        tried = {s for scripts in pages.values() for s in scripts}
        missed = {str(p.relative_to(STATIC)) for p in (STATIC / "js").rglob("*.js")} - tried
        self.assertEqual(missed, set(), "no tab asks for these scripts")


if __name__ == "__main__":
    unittest.main()
