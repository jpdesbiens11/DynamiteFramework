"""The platform in a GitHub Codespace (D-F-030): its settings, then real starts, as the person who opens it will live them."""
import contextlib
import http.cookiejar
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
import warnings
from pathlib import Path
from unittest import mock

from core import auth
from core.config import DEFAULTS
from tests.server import Client

try:
    import lancer_codespace as launcher
except ImportError:  # fcntl: a codespace is a Linux machine, the program does not run on Windows
    launcher = None

BASE_DIR = Path(__file__).resolve().parent.parent
OWN = "mon-mot-de-passe-2026"
CODESPACE = {"CODESPACES": "true", "CODESPACE_NAME": "essai-abc123", "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN": "app.github.dev"}


class RelayedClient(Client):
    """What GitHub does with a private port: HTTPS outside (so the browser gives its Secure cookie), plain HTTP inside, and headers."""

    def __init__(self, port):
        super().__init__(port)
        self.jar.set_policy(http.cookiejar.DefaultCookiePolicy(secure_protocols=("http",)))
        self.opener.addheaders = [("X-Forwarded-For", "203.0.113.7"), ("X-Forwarded-Proto", "https")]


class SettingsTest(unittest.TestCase):
    def test_the_settings_name_files_and_a_port_that_exist(self):
        cfg = json.loads((BASE_DIR / ".devcontainer" / "devcontainer.json").read_text("utf-8"))
        self.assertGreaterEqual(int(re.fullmatch(r"mcr\.microsoft\.com/devcontainers/python:3\.(\d+)", cfg["image"]).group(1)), 10)
        for command in cfg["postAttachCommand"].values():
            program, name = command.split()
            self.assertEqual(program, "python3")
            self.assertTrue((BASE_DIR / name).is_file(), name)
        port = int(re.search(r"^PORT = (\d+)", (BASE_DIR / "lancer_codespace.py").read_text("utf-8"), re.M).group(1))
        self.assertEqual((port, cfg["forwardPorts"], list(cfg["portsAttributes"])), (DEFAULTS["port"], [port], [str(port)]))
        for name in cfg["customizations"]["codespaces"]["openFiles"]:
            self.assertTrue((BASE_DIR / name).is_file(), name)

    @unittest.skipUnless(shutil.which("node"), "node absent")
    def test_a_machine_that_sleeps_is_explained(self):
        run = subprocess.run(["node", str(BASE_DIR / "tests/js/unreachable.js")], capture_output=True, text=True, timeout=60)
        self.assertEqual((run.returncode, run.stdout.strip()), (0, "unreachable OK"), run.stderr[:800])


@unittest.skipUnless(launcher, "Linux ou macOS")
class LauncherTest(unittest.TestCase):
    """The steps follow each other, like the days of one codespace."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.data = Path(cls.tmp.name) / "data"
        with socket.socket() as free:
            free.bind(("127.0.0.1", 0))
            cls.port = free.getsockname()[1]
        cls.changed = [mock.patch.multiple(launcher, DATA=cls.data, PORT=cls.port), mock.patch.dict(os.environ, CODESPACE)]
        for change in cls.changed:
            change.start()

    @classmethod
    def tearDownClass(cls):
        launcher.stop()
        for change in cls.changed:
            change.stop()
        cls.tmp.cleanup()

    def launch(self, *argv):
        """(exit code, what the terminal shows), without the last part, which stays as long as the platform runs."""
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown), mock.patch.object(launcher, "watch"), warnings.catch_warnings():
            warnings.simplefilter("ignore", ResourceWarning)  # the server outlives the program that started it: that is the point
            return launcher.main(list(argv)), shown.getvalue()

    def signed_in(self, password):
        client = RelayedClient(self.port)
        self.assertEqual(client.login("admin", password), 200)
        return client

    def test_1_the_first_opening_gives_the_address_and_a_password_to_change(self):
        code, shown = self.launch()
        self.assertEqual(code, 0, shown)
        self.assertIn("https://essai-abc123-{}.app.github.dev".format(self.port), shown)
        self.assertIn("http://127.0.0.1:{}".format(self.port), shown)  # GitHub opens a port it reads in a terminal
        password = re.search(r"Mot de passe +(\S+)\n", shown).group(1)
        self.assertGreaterEqual(len(password), 12)
        about = launcher.about()
        self.assertEqual((about["dev_mode"], about["first_password"]), (False, "terminal"))  # the sign-in page sends here
        self.assertNotIn(password, json.dumps(about))
        self.assertEqual(Client(self.port).login("admin", "admin"), 401)
        client = self.signed_in(password)
        self.assertEqual([(c.name, c.secure) for c in client.jar], [("__Host-df_session", True)])
        self.assertEqual(client("GET", "/api/projects")[0], 403)  # nothing before a password of one's own
        self.assertEqual(client("POST", "/api/me/password", {"old_password": password, "new_password": OWN})[0], 200)
        self.assertIsNone(launcher.about()["first_password"])
        self.assertIsNone(auth.initial_password(self.data))

    def test_2_a_second_window_starts_nothing_and_shows_no_password(self):
        pid = launcher.running()
        with mock.patch.dict(os.environ, COLUMNS="20"):  # a narrow terminal does not hide the server
            code, shown = self.launch()
        self.assertEqual((code, launcher.running()), (0, pid))
        self.assertIn("celui que vous avez choisi", shown)
        self.assertNotIn("Démarrage", shown)

    def test_3_a_new_version_restarts_with_the_same_data(self):
        pid = launcher.running()
        os.utime(launcher.pid_file(), (0, 0))  # as if the code were newer than the start: git pull
        auth.write_initial_password_file(self.data, "qui-ne-marche-plus")  # 0.3.1 could leave one
        code, shown = self.launch()
        self.assertEqual(code, 0, shown)
        self.assertIn("Le code a changé", shown)
        self.assertIn("celui que vous avez choisi", shown)
        self.assertNotIn(launcher.running(), (None, pid))
        self.assertEqual(self.signed_in(OWN)("GET", "/api/projects")[0], 200)

    def test_4_a_forgotten_password_is_replaced_and_shown_here(self):
        for _ in range(2):  # the second time, one was already waiting: that one no longer works
            done = subprocess.run([sys.executable, str(BASE_DIR / launcher.SERVER), "--reset-password", "admin", "--data-dir", str(self.data)],
                                  capture_output=True, text=True, timeout=60)
            password = re.search(r"^Temporary password for admin: (\S+)$", done.stdout, re.M).group(1)
            self.assertIn("Mot de passe   {}\n".format(password), self.launch()[1])
        client = self.signed_in(password)
        self.assertEqual(client("POST", "/api/me/password", {"old_password": password, "new_password": OWN})[0], 200)
        self.assertIn("celui que vous avez choisi", self.launch()[1])

    def test_5_stop_then_a_port_taken_by_something_else(self):
        code, shown = self.launch("arrêter")
        self.assertEqual((code, launcher.running(), launcher.about()), (0, None, None), shown)
        with socket.create_server(("127.0.0.1", self.port)):
            code, shown = self.launch()
        self.assertEqual(code, 1)
        self.assertIn("Correctif", shown)
        self.assertIn(str(self.port), shown)
        with mock.patch.object(launcher, "about", return_value={"version": "x"}):  # a platform started by hand
            for argv in ((), ("arreter",)):
                code, shown = self.launch(*argv)
                self.assertEqual(code, 1)
                self.assertIn("lancée autrement", shown)

    def test_6_an_unknown_command_says_the_right_ones(self):
        code, shown = self.launch("stop")
        self.assertEqual(code, 2)
        self.assertIn("« stop » inconnue. Correctif", shown)

    def test_7_a_line_only_when_someone_used_the_platform(self):
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown), mock.patch.object(launcher, "running", side_effect=[1, 1, 1, 1, None]), \
                mock.patch.object(launcher, "last_request", side_effect=[10, 10, 11, 11, 12]), mock.patch.object(launcher.time, "sleep"):
            launcher.follow(every=0)
        self.assertEqual(shown.getvalue().count("la machine reste allumée"), 2)
        self.assertIn("s'est arrêtée. Correctif", shown.getvalue())

    def test_8_ctrl_c_once_is_only_a_message(self):
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown), mock.patch.object(launcher, "follow", side_effect=[KeyboardInterrupt, KeyboardInterrupt]):
            launcher.watch()
        self.assertEqual(shown.getvalue().count("encore une fois"), 1)
        self.assertIn("Suivi terminé ; la plateforme continue", shown.getvalue())

    def test_9_the_address_outside_a_codespace(self):
        with mock.patch.dict(os.environ):
            del os.environ["GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN"]
            self.assertEqual(launcher.address(), "https://essai-abc123-{}.app.github.dev".format(self.port))
            del os.environ["CODESPACE_NAME"]
            self.assertEqual(launcher.address(), "http://127.0.0.1:{}".format(self.port))
            self.assertNotIn("github", launcher.banner("x"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
