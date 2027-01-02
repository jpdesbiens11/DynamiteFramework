"""Late, refused or double answers on the screens (tests/js/screen_answers.js); the menu of the account leads only to pages that exist."""
import re
import shutil
import subprocess
import unittest

from tests.server import BASE_DIR

JS = BASE_DIR / "static" / "js"


class ScreenAnswersTest(unittest.TestCase):
    def test_the_last_choice_wins_and_one_click_sends_once(self):
        if not shutil.which("node"):
            self.skipTest("needs Node")
        done = subprocess.run(["node", str(BASE_DIR / "tests" / "js" / "screen_answers.js")], capture_output=True, text=True, timeout=120)
        self.assertEqual(done.stdout.strip(), "screen answers OK", done.stderr)

    def test_a_page_opened_from_a_screen_is_in_the_repository(self):
        for path in JS.rglob("*.js"):
            for name in re.findall(r'window\.open\("/([^"?#]+\.html)', path.read_text("utf-8")):
                self.assertTrue((BASE_DIR / "static" / name).is_file(), "%s: %s" % (path.name, name))


if __name__ == "__main__":
    unittest.main()
