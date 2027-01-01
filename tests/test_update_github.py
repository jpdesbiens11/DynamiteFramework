"""0.7.1 (D-F-052): « Vérifier maintenant » reads the versions in the public repository, here a small one served on this computer.

    python -m unittest tests.test_update_github -v
"""
import io
import json
import shutil
import subprocess
import sys
import threading
import time
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from core import APP_VERSION, update_github, update_online
from tests.server import ServerCase

BASE_DIR = Path(__file__).resolve().parent.parent
NEXT = "99.0.0"


def git(folder, *args):
    return subprocess.run(["git", "-C", str(folder), "-c", "user.name=Essai", "-c", "user.email=essai@example.org"] + list(args),
                          capture_output=True, check=True).stdout.decode().strip()


def write(folder, files):
    for rel, text in files.items():
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        (folder / rel).write_text(text, "utf-8")


class GitHub:
    """The three addresses core/update_github.py reads, for one repository on the disk."""

    def __init__(self, repo):
        self.repo, self.asked, self.spoil = repo, [], False
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                outer.asked.append(self.path)
                body = outer.answer(self.path.strip("/").split("/"))
                self.send_response(200 if body is not None else 404)
                self.end_headers()
                self.wfile.write(body or b"")

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = "http://127.0.0.1:{}".format(self.server.server_address[1])
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def answer(self, parts):
        kind, parts = parts[0], parts[1:]
        if kind == "api":
            return json.dumps({"sha": git(self.repo, "rev-parse", "main"), "commit": {"tree": {"sha": git(self.repo, "rev-parse", "main^{tree}")}}}).encode()
        if kind == "raw":
            return git(self.repo, "show", parts[2] + ":" + "/".join(parts[3:])).encode()
        data = subprocess.run(["git", "-C", str(self.repo), "archive", "--format=zip", "--prefix=DynamiteFramework-x/", parts[3]],
                              capture_output=True, check=True).stdout
        if self.spoil:
            out = io.BytesIO(data)
            with zipfile.ZipFile(out, "a") as z:
                z.writestr("DynamiteFramework-x/core/extra.py", "X = 1\n")
            data = out.getvalue()
        return data

    def close(self):
        self.server.shutdown()
        self.server.server_close()


@unittest.skipUnless(shutil.which("git"), "git is needed to play the repository")
class UpdateGitHubTest(ServerCase):
    def setUp(self):
        self.place = self.data / self._testMethodName
        self.repo, self.code = self.place / "repo", self.place / "code"
        self.repo.mkdir(parents=True)
        git(self.repo, "init", "-q", "-b", "main")
        write(self.repo, {"app_dynamite_framework.py": "A = 1\n", "core/__init__.py": 'APP_VERSION = "%s"\n' % APP_VERSION, "core/old.py": "O = 1\n",
                          "tools/run.sh": "#!/bin/sh\n", "docs/été.md": "é\n", "core.md": "sorts before core/\n"})
        (self.repo / "tools/run.sh").chmod(0o755)
        self.commit("first")
        git(self.place, "clone", "-q", str(self.repo), str(self.code))
        write(self.repo, {"core/__init__.py": 'APP_VERSION = "%s"\n' % NEXT, "core/new.py": "N = 1\n", "docs/versions.json": json.dumps({"versions": [
            {"version": NEXT, "date": "2030-01-01", "summary": {"fr": "Un essai."}, "changes": ["Une nouveauté."]},
            {"version": APP_VERSION, "date": "2027-01-01", "summary": {"fr": "Celle d'ici."}, "changes": []}]})})
        (self.repo / "core/old.py").unlink()
        self.commit("second")
        self.hub = GitHub(self.repo)
        self.addCleanup(self.hub.close)
        for name, value in (("API", self.hub.url + "/api"), ("RAW", self.hub.url + "/raw"), ("CODE", self.hub.url + "/code"), ("CLONE", str(self.repo))):
            patch = mock.patch.object(update_github, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.server.app_config.update(code_root=str(self.code), update_restart=False)
        update_online._job.update(state="idle", error="", lines=[])

    def commit(self, text):
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", text)

    def check(self):
        self.assertEqual(self.admin("PUT", "/api/admin/update/online", {"enabled": True})[0], 200)
        return self.admin("POST", "/api/admin/update/online/check")

    def install(self):
        status, answer = self.admin("POST", "/api/admin/update/online/start", {"read": [NEXT]})
        self.assertEqual(status, 200, answer)
        for _ in range(200):
            job = self.admin("GET", "/api/admin/update/online/progress")[1]
            if job["state"] != "running":
                return job
            time.sleep(0.05)
        self.fail("the job never ended")

    def version(self):
        return (self.code / "core/__init__.py").read_text("utf-8")

    def test_the_versions_are_read_only_when_asked(self):
        self.admin("PUT", "/api/admin/update/online", {"enabled": False})
        self.assertEqual(self.admin("POST", "/api/admin/update/online/check")[0], 409)
        self.admin("GET", "/api/admin/update/online")
        self.assertEqual(self.hub.asked, [])
        status, answer = self.check()
        self.assertEqual(status, 200, answer)
        self.assertEqual((answer["latest"], [v["version"] for v in answer["newer"]]), (NEXT, [NEXT]))
        self.assertEqual(answer["newer"][0]["changes"], ["Une nouveauté."])

    def test_a_clone_moves_forward_with_git(self):
        self.check()
        job = self.install()
        self.assertEqual((job["state"], job["error"]), ("done", ""), job)
        self.assertIn(NEXT, self.version())
        self.assertEqual(git(self.code, "status", "--porcelain"), "")
        self.assertEqual(git(self.code, "rev-parse", "HEAD"), git(self.repo, "rev-parse", "main"))
        git(self.code, "pull", "-q")
        self.assertFalse([p for p in self.hub.asked if p.startswith("/code")])

    def test_a_clone_changed_by_hand_is_left_alone(self):
        self.check()
        write(self.code, {"core/old.py": "MINE = 1\n"})
        job = self.install()
        self.assertEqual(job["state"], "error")
        self.assertIn("core/old.py", job["error"])
        self.assertIn("git stash", job["error"])
        self.assertEqual((self.code / "core/old.py").read_text("utf-8"), "MINE = 1\n")
        git(self.code, "checkout", "-q", "core/old.py")
        write(self.code, {"core/mine.py": "M = 1\n"})
        git(self.code, "add", "-A")
        git(self.code, "commit", "-q", "-m", "mine")
        job = self.install()
        self.assertIn("git switch main", job["error"])
        self.assertIn(APP_VERSION, self.version())

    def test_a_folder_without_git_takes_the_commit_shown(self):
        shutil.rmtree(self.code / ".git")
        self.check()
        write(self.repo, {"core/later.py": "L = 1\n"})  # the branch moves after the check: what was read is what is installed
        self.commit("third")
        job = self.install()
        self.assertEqual((job["state"], job["error"]), ("done", ""), job)
        self.assertIn(NEXT, self.version())
        self.assertEqual([(self.code / "core" / n).exists() for n in ("new.py", "old.py", "later.py")], [True, False, False])

    def test_a_code_that_is_not_the_commit_is_refused(self):
        shutil.rmtree(self.code / ".git")
        self.check()
        self.hub.spoil = True
        job = self.install()
        self.assertEqual(job["state"], "error")
        self.assertIn("empreinte", job["error"])
        self.assertIn(APP_VERSION, self.version())

    def test_from_spyder_the_person_restarts(self):
        """F5 runs the platform inside Spyder's console: the process is not replaced, and the page says what to do."""
        self.server.app_config["update_restart"] = True
        self.check()
        with mock.patch.dict(sys.modules, {"ipykernel": mock.Mock()}):
            job = self.install()
        self.assertEqual(job["state"], "done", job)
        self.assertIn("repartez-la", job["step"])

    def test_github_silent(self):
        with mock.patch.object(update_github, "RAW", self.hub.url + "/nowhere"), mock.patch.object(self.hub, "answer", lambda parts: None):
            status, answer = self.check()
        self.assertEqual(status, 502)
        self.assertIn("Correctif", answer["error"])


class SecondF5Test(unittest.TestCase):
    def test_the_same_console_reads_the_new_code(self):
        """Spyder's console outlives the platform: without this, F5 after an update started the old version again."""
        lines = ["import sys; sys.path.insert(0, %r)" % str(BASE_DIR), "import core, json", "core.APP_VERSION = 'old'", "import lancer_dev, core",
                 "print(core.APP_VERSION, 'json' in sys.modules)"]
        said = subprocess.run([sys.executable, "-B", "-c", "\n".join(lines)], capture_output=True, text=True).stdout.strip()
        self.assertEqual(said, APP_VERSION + " True")


class VersionsFileTest(unittest.TestCase):
    def test_this_version_is_the_first_of_the_list(self):
        """A version delivered without its line here would never be offered by « Vérifier maintenant »."""
        listed = json.loads((BASE_DIR / update_github.VERSIONS).read_text("utf-8"))["versions"]
        self.assertEqual(listed[0]["version"], APP_VERSION, "add the version at the top of docs/versions.json")
        for v in listed:
            self.assertTrue(v["date"] and v["summary"]["fr"] and v["summary"]["en"] and v["changes"], v["version"])


if __name__ == "__main__":
    unittest.main()
