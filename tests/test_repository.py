"""The rules of the repository itself (CLAUDE.md, docs/ARCHITECTURE.md): short files, nothing external, complete marks, sound dictionaries."""
import ast
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC = BASE_DIR / "static"
CODE = ("core", "modules", "tools", "tests")


def files(root, *suffixes):
    return [p for p in sorted((BASE_DIR / root).rglob("*")) if p.suffix in suffixes and "__pycache__" not in p.parts]


class RepositoryTest(unittest.TestCase):
    def test_code_files_stay_under_500_lines(self):
        long = {str(p.relative_to(BASE_DIR)): n for root in CODE + ("static/js",) for p in files(root, ".py", ".js")
                for n in [len(p.read_text("utf-8").splitlines())] if n >= 500 and "data_" not in p.name and "catalog" not in p.name}
        self.assertEqual(long, {})

    def test_standard_library_only(self):
        programs = [BASE_DIR / (name + ".py") for name in ("app_dynamite_framework", "lancer_dev", "lancer_codespace")]
        own = {"core", "modules", "tools", "tests"} | {p.stem for p in (BASE_DIR / "tools").glob("*.py")} | {p.stem for p in programs}
        foreign = set()
        for p in [q for root in CODE for q in files(root, ".py")] + programs:
            for node in ast.walk(ast.parse(p.read_text("utf-8"))):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                    [node.module] if isinstance(node, ast.ImportFrom) and not node.level else []
                foreign |= {(p.name, n) for n in names if n.split(".")[0] not in sys.stdlib_module_names | own
                            and not (p.parent / (n + ".py")).is_file()}
        self.assertEqual(foreign, set())

    def test_nothing_is_loaded_from_elsewhere(self):
        for p in files("static", ".css", ".html"):
            text = p.read_text("utf-8")
            self.assertNotRegex(text, r"@import|url\(['\"]?https?:|(?:src|href)=\"https?:", p.name)
        for p in files("static/js", ".js"):
            self.assertNotRegex(p.read_text("utf-8"), r"(?:fetch|import|importScripts)\(\s*[\"'`]https?:", p.name)

    def test_headframe_builds_its_screens_without_html_strings(self):
        for p in files("static/js/headframe", ".js") + [STATIC / "js/tools/scaffold.js"]:
            self.assertNotIn("innerHTML", p.read_text("utf-8"), p.name)

    def test_every_script_and_style_of_the_page_exists(self):
        index = (STATIC / "index.html").read_text("utf-8")
        for url in re.findall(r'(?:src|href)="(/[^"?]+)"', index):
            self.assertTrue((STATIC / url.lstrip("/")).is_file(), url)

    @unittest.skipUnless(shutil.which("git") and (BASE_DIR / ".git").exists(), "pas un dépôt git")
    def test_git_ignores_no_file_of_the_product(self):
        """0.4.0: the examples of two test files lay in tests/data/, and « data/ » in .gitignore keeps every such folder out: here all the tests
        passed, on a fresh copy 24 files of tests did not."""
        run = subprocess.run(["git", "-C", str(BASE_DIR), "ls-files", "--others", "--ignored", "--exclude-standard", "--", "core", "docs", "modules", "static", "tests", "tools"],
                             capture_output=True, text=True, timeout=30)
        ours = (".py", ".js", ".css", ".json", ".svg", ".html", ".md", ".jpg", ".png", ".docx")
        self.assertEqual([f for f in run.stdout.splitlines() if f.endswith(ours)], [])

    def test_dictionaries(self):
        seen = {}
        for p in sorted((STATIC / "i18n").glob("en_*.json")):
            data = json.loads(p.read_text("utf-8"))
            for fr, en in data.items():
                self.assertTrue(fr.strip() and en.strip(), (p.name, fr))
                if p.name == "en_7.json":  # « # » stands for a number: as many on both sides
                    self.assertEqual(fr.count("#"), en.count("#"), fr)
                if p.name == "en_8.json":  # {1}, {2}: the values of a message, the same on both sides
                    self.assertEqual(sorted(set(re.findall(r"\{\d\}", fr))), sorted(set(re.findall(r"\{\d\}", en))), fr)
                self.assertEqual(seen.setdefault(fr, en), en, (p.name, fr))
        self.assertGreater(len(seen), 5000)

    def test_licence_and_guides(self):
        self.assertIn("MIT License", (BASE_DIR / "LICENSE").read_text("utf-8"))
        for name in ("README.md", "CLAUDE.md", "SECURITY.md", "docs/ARCHITECTURE.md", "docs/DESIGN.md", "docs/ETAT.md", "docs/DECISIONS.md",
                     "docs/CODESPACE.md", "docs/ORDINATEUR.md"):
            text = (BASE_DIR / name).read_text("utf-8")
            self.assertGreater(len(text), 1000, name)
            for link in re.findall(r"\]\((?!https?:|#|mailto:)([^)#]+)", text):
                self.assertTrue(((BASE_DIR / name).parent / link).exists(), (name, link))

    @unittest.skipUnless(shutil.which("node"), "node absent")
    def test_scripts_are_sound(self):
        paths = [str(p) for p in files("static/js", ".js")]
        code = "const fs=require('fs'),vm=require('vm');for(const f of process.argv.slice(1)){new vm.Script(fs.readFileSync(f,'utf8'),{filename:f});}"
        run = subprocess.run(["node", "-e", code] + paths, capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr[:800])


if __name__ == "__main__":
    unittest.main(verbosity=2)
