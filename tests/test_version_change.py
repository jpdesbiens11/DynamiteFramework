"""From one version to another: a point before the first start of a version brought by git, a way back that is never refused in the name of the
data, one restart at a time, and a start that says what to change when something is wrong.

    python -m unittest tests.test_version_change -v
"""
import errno
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import types
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import app_dynamite_framework as app
from core import config, db, restorepoints, router, start_point, tls, update
from core.errors import ApiError
from tests.server import Client, ServerCase

BASE_DIR = Path(__file__).resolve().parent.parent


def package(version, members):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("code/app_dynamite_framework.py", "")
        z.writestr("code/core/__init__.py", 'APP_VERSION = "{}"\n'.format(version))
        for name, text in members.items():
            z.writestr("code/" + name, text)
    return out.getvalue()


class FirstStartTest(ServerCase):
    def setUp(self):
        for path in restorepoints.folder(self.data).iterdir():
            path.unlink()
        self.base = Path(db._db_path)

    def start(self, version):
        with mock.patch.object(start_point, "APP_VERSION", version), mock.patch.object(restorepoints, "APP_VERSION", version):
            return start_point.take(self.data, self.base)

    def test_one_point_for_each_change_of_version(self):
        self.assertEqual(self.start("9.0.0")["reason"], "avant-update")  # nothing says who used the data last
        self.assertIsNone(self.start("9.0.0"))
        recent = restorepoints.points(self.data)[0]
        self.assertIsNone(self.start("9.0.1"))  # the update screen has just taken one, then restarted the site
        meta = restorepoints.folder(self.data) / (recent["name"] + ".json")
        meta.write_text(json.dumps(dict(recent, ts=recent["ts"] - 3600)), "utf-8")
        point = self.start("9.1.0")
        self.assertEqual((point["reason"], point["version"], point["label"]), ("avant-update", "9.0.1", "Avant la mise à jour 9.0.1 → 9.1.0"))
        for kept in restorepoints.points(self.data):
            (restorepoints.folder(self.data) / (kept["name"] + ".json")).write_text(json.dumps(dict(kept, ts=1)), "utf-8")
        self.assertEqual(self.start("9.0.0")["reason"], "avant-retour-code")

    def test_the_version_of_the_last_point_is_the_one_before(self):
        restorepoints.create(self.data, "quotidien", version="8.0.0")
        self.assertEqual(self.start("9.0.0")["label"], "Avant la mise à jour 8.0.0 → 9.0.0")

    def test_it_never_stops_a_start(self):
        with mock.patch.object(restorepoints, "create", side_effect=ApiError(507, "Disque presque plein")), \
                self.assertLogs("dynamite_framework.update", "WARNING"):
            self.assertIsNone(self.start("9.9.9"))
        with mock.patch.dict(os.environ, {start_point.TRIAL: "1"}):
            self.assertIsNone(self.start("9.9.8"))  # a version being tried already works on a copy

    def test_a_new_folder_has_nothing_to_keep(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(start_point.take(Path(tmp), Path(tmp) / "none.db"))
            self.assertEqual(restorepoints.points(Path(tmp)), [])


class WayBackTest(ServerCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "core").mkdir()
        (self.root / "core/__init__.py").write_text('APP_VERSION = "9.0.0"\n', "utf-8")
        (self.root / "core/a.py").write_text("SQL = 'nothing'\n", "utf-8")
        self.ctx = types.SimpleNamespace(config={"code_root": str(self.root), "update_restart": False}, data_dir=self.data)

    def tearDown(self):
        shutil.rmtree(self.root)
        update._leaving.clear()

    def test_the_code_of_before_is_no_danger(self):
        old = package("0.1.0", {"core/a.py": "SQL = 'DELETE FROM memberships WHERE user_id = ?'\n"})
        self.assertEqual(len(update.check(self.root, old)["problems"]), 2)  # brought by hand: too old, and it erases
        self.assertEqual(update.check(self.root, old, back=True)["problems"], [])
        broken = package("0.1.0", {"core/a.py": "def (\n"})
        self.assertEqual(len(update.check(self.root, broken, back=True)["problems"]), 1)

    def place(self, version):
        with db.connect() as conn, mock.patch.object(update.update_trial, "required"):
            self.ctx.conn, self.ctx.ip = conn, ""
            self.ctx.user = conn.execute("SELECT *, 0 AS auto FROM users WHERE username = 'admin'").fetchone()
            return update._apply(self.ctx, package(version, {"core/a.py": ""}), "rollback", back=True)

    def test_a_copy_of_the_code_has_the_number_of_what_it_holds(self):
        self.assertTrue(self.place("8.0.0")["backup"].startswith("code_v9.0.0_"))
        self.assertTrue(self.place("7.0.0")["backup"].startswith("code_v8.0.0_"))  # not restarted yet

    def test_one_restart_at_a_time(self):
        self.ctx.config["update_restart"] = True
        with mock.patch.object(update.threading, "Timer") as timer:
            self.assertTrue(self.place("8.0.0")["restarting"])
            with self.assertRaises(ApiError) as refused:
                self.place("7.0.0")
        self.assertEqual((refused.exception.status, timer.call_count), (409, 1))
        self.assertEqual(update._on_disk(self.root), "8.0.0")

    def test_how_it_starts_again(self):
        with mock.patch.dict(os.environ), mock.patch.object(update.sys, "argv", ["app.py", "--port", "1"]), \
                mock.patch.object(update.sys, "executable", "C:\\Program Files\\Python\\python.exe"), \
                mock.patch.object(update.subprocess, "Popen") as popen, mock.patch.object(update.os, "_exit") as leave, \
                mock.patch.object(update.os, "execv") as execv:
            os.environ.pop("DYNAMITE_SUPERVISED", None)
            leave.side_effect = SystemExit
            with mock.patch.object(update.os, "name", "nt"), self.assertRaises(SystemExit):
                update._leave()
            popen.assert_called_once_with(["C:\\Program Files\\Python\\python.exe", "app.py", "--port", "1"])
            execv.assert_not_called()
            execv.side_effect = OSError("no")
            update._leaving.set()
            with self.assertLogs("dynamite_framework.update", "ERROR"):
                update._leave()
            self.assertFalse(update._leaving.is_set())  # still here: another update stays possible


class StartMessagesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def refused(self, *args, tool="app_dynamite_framework.py"):
        run = subprocess.run([sys.executable, "-B", str(BASE_DIR / tool), "--data-dir", str(self.data)] + list(args), capture_output=True, text=True,
                             encoding="utf-8", timeout=60)
        said = run.stdout + run.stderr
        self.assertNotEqual(run.returncode, 0, said)
        self.assertNotIn("Traceback", said)
        self.assertIn("Correctif", said)
        return said

    def test_a_folder_that_cannot_be_written(self):
        (self.data / "logs").write_text("a file where a folder is needed")
        self.assertIn(str(self.data), self.refused())

    def test_a_database_that_cannot_be_opened(self):
        (self.data / app.DB_FILENAME).mkdir()
        self.assertIn(str(self.data), self.refused())

    def test_a_port_that_does_not_exist(self):
        self.assertIn("99999", self.refused("--port", "99999"))
        (self.data / "config.json").write_text('{"port": 70000}')
        self.assertIn("70000", self.refused())
        self.assertIsNone(config.wrong_type("port", 8090))

    def test_a_settings_file_with_a_mistake(self):
        (self.data / "config.json").write_text('{\n "port": 8090,\n}')
        for said in (self.refused(), self.refused("port=443", tool="tools/write_config.py")):
            self.assertIn("config.json", said)
            self.assertIn("ligne", said)
        (self.data / "config.json").write_bytes(b'{"public_name": "\xe9"}')  # saved in another encoding
        self.assertIn("UTF-8", self.refused())
        (self.data / "config.json").write_text("[]")
        self.refused()

    def test_a_certificate_with_a_mistake(self):
        for name in ("tls_cert", "tls_key", "tls_client_ca"):
            (self.data / "good.pem").write_text("not a certificate")
            cfg = {"tls_cert": "good.pem", "tls_key": "good.pem", "tls_client_ca": "good.pem", name: "tls/serveur.crt"}
            with self.assertRaises(OSError) as refused:
                tls.build_context(cfg, self.data)
            for word in (name, "tls/serveur.crt", "Correctif"):
                self.assertIn(word, str(refused.exception))
        with self.assertRaises(OSError) as refused:
            tls.build_context({"tls_cert": "good.pem"}, self.data)
        self.assertIn("good.pem", str(refused.exception))

    def test_what_keeps_the_port_closed(self):
        cfg = {"host": "serveur.invalide", "port": 443}
        unknown = app.cannot_listen(cfg, socket.gaierror(-2, "Name or service not known"))
        taken, reserved = (app.cannot_listen(cfg, OSError(code, "x")) for code in (errno.EADDRINUSE, errno.EACCES))
        self.assertIn("serveur.invalide", unknown)
        self.assertNotIn("déjà pris", unknown)
        self.assertIn("443 de", taken)
        self.assertIn("refusé par le système", reserved)
        for said in (unknown, taken, reserved):
            self.assertIn("Correctif", said)


class BehindProxyTest(unittest.TestCase):
    def test_the_page_and_the_header_say_the_same(self):
        cfg = dict(config.DEFAULTS, port=0, dev_mode=False, trusted_proxies=["127.0.0.1"])
        with tempfile.TemporaryDirectory() as tmp:
            server = router.create_server(cfg, BASE_DIR / "static", Path(tmp))
            threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
            try:
                client = Client(server.server_address[1])
                for proto, sent in (("https", True), ("http", False)):
                    with client.opener.open(app_request(client.base + "/js/api.js", proto)) as answer:
                        self.assertEqual("Strict-Transport-Security" in answer.headers, sent, proto)
            finally:
                server.shutdown()
                server.server_close()
        self.assertEqual(tls.transport_headers(types.SimpleNamespace(app_config={"dev_mode": True}), True), {})


def app_request(url, proto):
    import urllib.request
    return urllib.request.Request(url, headers={"X-Forwarded-Proto": proto, "X-Forwarded-For": "192.0.2.7"})


class ScriptTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("sh"), "sh is needed")
    def test_the_address_of_the_agent(self):
        """deploy/bob/da.sh as it is shipped: the address comes from DA_URL, and its absence is said."""
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / "curl"
            fake.write_text('#!/bin/sh\nfor a in "$@"; do case "$a" in http*) echo "$a";; esac; done\n')
            fake.chmod(0o755)
            env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"], DA_BOT_TOKEN="x", HOME=tmp)
            env.pop("DA_URL", None)
            script = ["sh", str(BASE_DIR / "deploy/bob/da.sh"), "spaces"]
            run = subprocess.run(script, env=dict(env, DA_URL="https://outil.exemple.ca"), capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(run.stdout.split(), ["https://outil.exemple.ca/api/bot/v1/spaces"])
            run = subprocess.run(script, env=env, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual((run.returncode, "Correctif" in run.stdout), (2, True))


if __name__ == "__main__":
    unittest.main()
