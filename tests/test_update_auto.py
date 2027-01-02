"""0.7.2 (D-F-053): the versions install themselves, and a complete copy is kept in another folder.

    python -m unittest tests.test_update_auto -v
"""
import json
import os
import shutil
import signal
import sqlite3
import subprocess
import sys
import time
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

from core import APP_VERSION, db, restorepoints, update, update_auto, update_online, update_trial
from tests import test_update_github as github
from tests.server import ServerCase
from tests.test_update_github import BASE_DIR, NEXT, write

ONLINE = "/api/admin/update/online"


@unittest.skipUnless(shutil.which("git"), "git is needed to play the repository")
class AutomaticTest(ServerCase):
    setup_repository, commit, version = (github.UpdateGitHubTest.setUp, github.UpdateGitHubTest.commit, github.UpdateGitHubTest.version)

    def setUp(self):
        self.setup_repository()
        for name in ("online.json", "history.json"):
            (self.data / "updates" / name).unlink(missing_ok=True)
        self.set(auto=True)
        self.keeper = self.calm()

    def set(self, **values):
        status, answer = self.admin("PUT", ONLINE, values)
        self.assertEqual(status, 200, answer)
        return answer

    def calm(self):
        self.server.last_write = time.monotonic() - update_auto.CALM - 1
        return update_auto.Keeper(self.server)

    def test_one_tick_is_enough_and_cutting_the_internet_cuts_it(self):
        answer = self.set(auto=False, enabled=False)
        self.assertEqual((answer["enabled"], answer["auto"]), (False, False))
        answer = self.set(auto=True)
        self.assertEqual((answer["enabled"], answer["auto"]), (True, True))
        self.assertEqual(self.set(enabled=False)["auto"], False)

    def test_off_nothing_is_read(self):
        self.set(auto=False)
        self.assertEqual(self.keeper.turn(), "off")
        self.assertEqual(self.hub.asked, [])

    def test_a_published_version_installs_itself_once(self):
        self.assertEqual(self.keeper.turn(), "installed", update_online._job)
        self.assertIn(NEXT, self.version())
        self.assertFalse((self.code / "core/old.py").exists())
        self.assertEqual(self.keeper.turn(), "placed")
        history = json.loads((self.data / "updates/history.json").read_text("utf-8"))
        self.assertEqual([h["by"] for h in history], ["Mise à jour automatique"])

    def test_it_waits_while_people_save(self):
        self.admin("PUT", ONLINE, {"auto": True})
        self.assertEqual(self.keeper.turn(), "busy")
        self.admin("GET", ONLINE)
        self.calm()
        self.admin("GET", ONLINE)  # reading is not saving
        self.assertEqual(self.keeper.turn(), "installed")

    def test_a_version_that_does_not_start_changes_nothing_and_is_said(self):
        self.trial.side_effect = RuntimeError("la version ne démarre pas")
        self.assertEqual(self.keeper.turn(), "failed")
        self.assertIn(APP_VERSION, self.version())
        answer = self.admin("GET", ONLINE)[1]
        self.assertEqual((answer["auto_error_version"], answer["auto_error"]), (NEXT, "la version ne démarre pas"))
        self.trial.reset_mock()
        self.assertEqual(self.calm().turn(), "failed")  # not again before six hours, even after a restart
        self.trial.assert_not_called()
        self.assertEqual(self.set(auto=True)["auto_error"], "")
        self.trial.side_effect = None
        self.assertEqual(self.calm().turn(), "installed")

    def test_newer_code_put_in_the_folder_only_needs_the_restart(self):
        write(self.code, {"core/__init__.py": 'APP_VERSION = "98.0.0"\n'})
        self.assertEqual(self.keeper.on_disk(), "", "the files are perhaps still being written")
        for path in self.code.rglob("*.*"):
            os.utime(path, (time.time() - 1000,) * 2)
        with mock.patch.object(update, "_restart", return_value=True) as restart:
            self.assertEqual(self.keeper.turn(), "installed", update_online._job)
        restart.assert_called_once()
        self.assertEqual(self.trial.call_args[0][1], "98.0.0")
        self.assertEqual(self.hub.asked, [])
        self.assertIn("98.0.0", restorepoints.points(self.data)[0]["label"])

    def test_several_automatic_versions_keep_the_points_of_people(self):
        for path in restorepoints.folder(self.data).iterdir():
            path.unlink()
        mine = [restorepoints.create(self.data, reason)["name"] for reason in ("quotidien", "manuel")]
        with db.connect() as conn:
            ctx = mock.Mock(conn=conn, data_dir=self.data, user=update_auto.USER, ip="automatic")
            last = [restorepoints.before(ctx, "avant-update")["name"] for _ in range(4)][-1]
        self.assertEqual(sorted(p["name"] for p in restorepoints.points(self.data)), sorted(mine + [last]))


class TrialTest(ServerCase):
    def files(self, **other):
        found = {rel: (BASE_DIR / rel).read_bytes() for rel in update.code_files(BASE_DIR) if not rel.startswith(("tests/", "docs/"))}
        return dict(found, **{k: v.encode() for k, v in other.items()}).items()

    def test_this_version_starts_on_a_copy(self):
        before = db._db_path.read_bytes() if isinstance(db._db_path, Path) else Path(db._db_path).read_bytes()
        update_trial.run(self.files(), APP_VERSION, self.data)
        self.assertEqual(Path(db._db_path).read_bytes(), before)
        self.assertEqual(list((self.data / "updates").glob("essai-*")), [])

    def test_a_broken_one_is_refused_with_its_reason(self):
        with self.assertRaisesRegex(RuntimeError, "ne démarre pas.*introuvable_ici"):
            update_trial.run(self.files(**{"core/startup.py": "import introuvable_ici\n"}), APP_VERSION, self.data)

    def test_every_answer_names_the_version(self):
        with urllib.request.urlopen(self.admin.base + "/api/about") as answer:
            self.assertEqual(answer.headers["X-Dynamite-Version"], APP_VERSION)


class CopyTest(ServerCase):
    def setUp(self):
        self.code = self.data.parent / (self.data.name + "-code")
        write(self.code, {"app_dynamite_framework.py": "A = 1\n", "core/__init__.py": 'APP_VERSION = "%s"\n' % APP_VERSION, "core/old.py": "O = 1\n"})
        self.addCleanup(shutil.rmtree, self.code)
        self.to = self.data.parent / (self.data.name + "-copie")
        self.addCleanup(shutil.rmtree, self.to, True)
        self.server.app_config.update(code_root=str(self.code))
        self.assertEqual(self.put("")[0], 200)
        self.keeper = update_auto.Keeper(self.server)

    def put(self, folder):
        return self.admin("PUT", ONLINE, {"copy": str(folder)})

    def test_framework_and_data_then_only_what_changed(self):
        self.assertEqual(self.keeper.copy(), "off")
        write(self.data, {"attachments/a.txt": "un", "logs/x.log": "x"})
        status, answer = self.put(self.to)
        self.assertEqual(status, 200, answer)
        self.assertEqual(self.keeper.copy(), "copied", update_online._settings(self.keeper.ctx))
        self.assertEqual((self.to / "core/old.py").read_text(), "O = 1\n")
        self.assertEqual((self.to / "data/attachments/a.txt").read_text(), "un")
        self.assertFalse((self.to / "data/logs").exists())
        if os.name == "posix":
            self.assertEqual(self.to.stat().st_mode & 0o077, 0)
        self.assertEqual(self.keeper.copy(), "up to date")

        self.space("NEUF")
        (self.code / "core/old.py").unlink()
        (self.data / "attachments/a.txt").unlink()
        self.assertEqual(self.keeper.copy(), "up to date", "at most once an hour")
        self.keeper.copied_at -= update_auto.COPY
        self.assertEqual(self.keeper.copy(), "copied")
        self.assertFalse((self.to / "core/old.py").exists())
        self.assertTrue((self.to / "data/attachments/a.txt").exists(), "data is never erased from the copy")
        conn = sqlite3.connect(str(self.to / "data/dynamite_framework.db"))
        self.addCleanup(conn.close)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM projects WHERE key = 'NEUF'").fetchone()[0], 1)

    def test_a_copy_somebody_used_is_kept(self):
        self.put(self.to)
        self.assertEqual(self.keeper.copy(), "copied")
        conn = sqlite3.connect(str(self.to / "data/dynamite_framework.db"))
        conn.execute("CREATE TABLE travail (a)")
        conn.commit()
        conn.close()
        self.assertEqual(update_auto.Keeper(self.server).copy(), "failed")
        self.assertIn("a servi depuis", self.admin("GET", ONLINE)[1]["copy_error"])

    def test_refused_folders_say_why(self):
        taken = self.data.parent / (self.data.name + "-pris")
        write(taken, {"mon texte.txt": "à moi"})
        self.addCleanup(shutil.rmtree, taken)
        for folder, status in ((taken, 409), (self.code / "x", 400), (self.data, 400), (self.data.parent, 400), ("copie", 400), (taken / "a/b/c", 400)):
            with self.subTest(folder=folder):
                got, answer = self.put(folder)
                self.assertEqual(got, status, answer)
                self.assertIn("Correctif", answer["error"])


class LauncherTest(unittest.TestCase):
    """lancer_dev.py, with a small program in the place of the server."""

    def setUp(self):
        import tempfile
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.place = Path(tmp.name)
        text = (BASE_DIR / "lancer_dev.py").read_text("utf-8").replace("OUVRIR_NAVIGATEUR = True", "OUVRIR_NAVIGATEUR = False")
        write(self.place, {"lancer_dev.py": text})

    def start(self, program, **more):
        write(self.place, {"app_dynamite_framework.py": program})
        return subprocess.Popen([sys.executable, "lancer_dev.py"], cwd=self.place, stdout=subprocess.PIPE, encoding="utf-8",
                                env=dict(os.environ, PYTHONIOENCODING="utf-8"), **more)

    def test_the_new_version_is_started_again(self):
        child = self.start("import sys, pathlib\nseen = pathlib.Path('seen')\nprint('départ', seen.exists())\n"
                           "code = 0 if seen.exists() else 75\nseen.write_text('')\nsys.exit(code)\n")
        said = child.communicate(timeout=20)[0]
        self.assertEqual(said.splitlines(), ["départ False", "Nouvelle version en place : la plateforme repart.", "départ True"])

    @unittest.skipUnless(os.name == "posix", "signals")
    def test_stopped_or_killed_it_leaves_no_server_behind(self):
        program = ("import sys, os, time\nsys.path.insert(0, %r)\nimport app_dynamite_framework as a\nprint(os.getpid(), flush=True)\na.stop_with_launcher()\n"
                   "try:\n    for _ in range(600): time.sleep(0.1)\nexcept KeyboardInterrupt:\n    pass\n")
        program = program.replace("import app_dynamite_framework as a", "import importlib.util as u\ns = u.spec_from_file_location('a', %r)\n"
                                  "a = u.module_from_spec(s)\ns.loader.exec_module(a)") % (str(BASE_DIR), str(BASE_DIR / "app_dynamite_framework.py"))
        for sign in (signal.SIGINT, signal.SIGKILL):
            with self.subTest(sign=sign):
                child = self.start(program)
                with child.stdout:
                    pid = int(child.stdout.readline())
                    os.kill(child.pid, sign)
                    child.wait(20)
                for _ in range(100):
                    try:
                        os.kill(pid, 0)
                        if Path("/proc/{}/stat".format(pid)).exists() and Path("/proc/{}/stat".format(pid)).read_text().split(")")[1].split()[0] == "Z":
                            break
                    except OSError:
                        break
                    time.sleep(0.05)
                else:
                    os.kill(pid, signal.SIGKILL)
                    self.fail("the server is still there")
