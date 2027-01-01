"""Admin → Update, review step by step: what is approved is what is on screen (JSB-2)."""
import shutil
import subprocess
import unittest

from tests.server import BASE_DIR


class UpdateReviewScreen(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_one_click_one_decision_on_the_step_shown(self):
        run = subprocess.run(["node", str(BASE_DIR / "tests" / "js" / "update_review.js")], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
