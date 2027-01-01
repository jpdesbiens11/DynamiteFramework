"""A real server on a temporary folder and a small signed-in client, for the tests (standard library only)."""
import http.cookiejar
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from core import auth, db, modules, router, startup
from core.config import load_config

BASE_DIR = Path(__file__).resolve().parent.parent
PASSWORD = "correct-horse-battery-9"


class Client:
    def __init__(self, port):
        self.base = "http://127.0.0.1:{}".format(port)
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.csrf = ""

    def __call__(self, method, path, body=None):
        """(status, JSON or text)."""
        data = None if method == "GET" else json.dumps(body or {}).encode("utf-8")
        request = urllib.request.Request(self.base + path, method=method, data=data, headers={
            "Content-Type": "application/json", "X-Requested-With": "fetch", "X-CSRF-Token": self.csrf, "Origin": self.base})
        try:
            with self.opener.open(request) as resp:
                return resp.status, self._read(resp.read())
        except urllib.error.HTTPError as err:
            with err:
                return err.code, self._read(err.read())

    @staticmethod
    def _read(raw):
        try:
            return json.loads(raw)
        except ValueError:
            return raw.decode("utf-8-sig", "replace")

    def login(self, username, password):
        status, answer = self("POST", "/api/login", {"username": username, "password": password})
        self.csrf = answer.get("csrf", "") if isinstance(answer, dict) else ""
        return status


class ServerCase(unittest.TestCase):
    """One server per class. self.admin is signed in; self.space(key) creates a Space and returns its id."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.data = Path(cls.tmp.name)
        cfg = load_config(cls.data)
        cfg.update(port=0, dev_mode=True, require_initials=False)
        db.init_db(cls.data / "dynamite_framework.db", modules.registered_schema(), modules.registered_migrations())
        with db.connect() as conn:
            auth.ensure_initial_admin(conn, cls.data, dev_password="admin")
            auth.mark_dev_passwords(conn)
        startup.run(cls.data, cfg)
        cls.server = router.create_server(cfg, BASE_DIR / "static", cls.data)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.admin = Client(cls.port)
        assert cls.admin.login("admin", "admin") == 200, "admin sign-in"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    @classmethod
    def space(cls, key, name="Espace d'essai"):
        status, answer = cls.admin("POST", "/api/admin/projects", {"key": key, "name": name})
        assert status == 200, answer
        return answer["project"]["id"]

    @classmethod
    def person(cls, username, roles=None):
        """A signed-in account with {project_id: "reader" | "editor"}; client.uid is its number."""
        status, answer = cls.admin("POST", "/api/admin/users", {"username": username, "display_name": username.title()})
        assert status == 200, answer
        client = Client(cls.port)
        client.uid = answer["user"]["id"]
        for pid, role in (roles or {}).items():
            cls.admin("PUT", "/api/admin/projects/%d/members/%d" % (pid, client.uid), {"role": role})
        client.login(username, answer["temp_password"])
        status, answer = client("POST", "/api/me/password", {"old_password": answer["temp_password"], "new_password": PASSWORD})
        assert status == 200, answer
        client.login(username, PASSWORD)
        return client
