"""The zip of GitHub (Code → Download ZIP), which Admin → Update asks for, is accepted (CPL-1)."""
import io
import subprocess
import unittest
import zipfile

from core import APP_VERSION, update
from tests.server import BASE_DIR

NEXT = "99.0.0"


def package(folder, extra=None):
    """A zip of the repository's files inside `folder`, like the one GitHub makes of a branch."""
    try:
        names = subprocess.run(["git", "ls-files"], cwd=BASE_DIR, capture_output=True, text=True, check=True).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        names = []
    names = [n for n in names if (BASE_DIR / n).is_file()] or update.code_files(BASE_DIR)
    for name in ("LICENSE", ".devcontainer/devcontainer.json"):
        assert (BASE_DIR / name).is_file(), name
        if name not in names:
            names.append(name)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        if folder:
            z.writestr(folder, "")
        for name in names:
            data = (BASE_DIR / name).read_bytes()
            if name == "core/__init__.py":
                data = data.replace(APP_VERSION.encode(), NEXT.encode())
            z.writestr(folder + name, data)
        for name, data in (extra or {}).items():
            z.writestr(name, data)
    return buf.getvalue()


class GithubZipCase(unittest.TestCase):
    def test_the_zip_of_github_is_accepted(self):
        for folder in ("DynamiteFramework-main/", "DynamiteFramework-0.6.0/", "Dynamite_Framework/", ""):
            report = update.check(BASE_DIR, package(folder))
            self.assertEqual(report["problems"], [], folder)
            self.assertEqual(report["version"], NEXT)
            self.assertIn("LICENSE", report["files"])
            self.assertNotIn("LICENSE", report["removed"])

    def test_what_is_outside_the_folder_is_still_refused(self):
        for name in ("DynamiteFramework-main/data/app.db", "DynamiteFramework-main/../x.py", "DynamiteFramework-main/inconnu/x.py"):
            self.assertTrue(update.check(BASE_DIR, package("DynamiteFramework-main/", {name: b"x"}))["problems"], name)


if __name__ == "__main__":
    unittest.main()
