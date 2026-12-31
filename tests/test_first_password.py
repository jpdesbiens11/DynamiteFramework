"""The first password of « admin » (D-F-031): the sign-in page says where it waits, and the file that keeps it never holds one that
no longer works, whoever changed the password."""
import contextlib
import io
import json
import os
import re
import stat
import unittest
from pathlib import Path
from unittest import mock

import app_dynamite_framework as program
from core import auth, db, password_reset
from tests.server import PASSWORD, Client, ServerCase
from tools import i18n_missing

BASE_DIR = Path(__file__).resolve().parent.parent


class FirstPasswordTest(ServerCase):
    def setUp(self):
        self.server.app_config["dev_mode"] = False  # the sign-in page of a real installation
        self.addCleanup(self.server.app_config.update, dev_mode=True)
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("CODESPACES", None)

    def reset(self):
        """What « --reset-password admin » prints."""
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown):
            self.assertEqual(program.reset_password("Admin ", self.data), 0)
        return re.search(r"for admin: (\S+)", shown.getvalue()).group(1)

    def place(self):
        """What the public description says, and its text."""
        status, about = Client(self.port)("GET", "/api/about")
        self.assertEqual(status, 200)
        return about["first_password"], json.dumps(about, ensure_ascii=False)

    def second_administrator(self):
        with db.connect() as conn:
            conn.execute("INSERT OR IGNORE INTO users (username, display_name, password_hash, is_admin, is_active, must_change_password, "
                         "created_at) VALUES ('lea', 'Léa', ?, 1, 1, 0, ?)", (auth.hash_password(PASSWORD), db.utc_now()))
        lea = Client(self.port)
        self.assertEqual(lea.login("lea", PASSWORD), 200)
        return lea

    def test_the_page_says_where_it_waits_until_it_is_changed(self):
        temp = self.reset()
        place, text = self.place()
        self.assertEqual(place, "file")
        self.assertNotIn(temp, text)
        self.assertNotIn(str(self.data), text)
        with mock.patch.dict(os.environ, CODESPACES="true"):
            self.assertEqual(self.place()[0], "terminal")
        self.server.app_config["dev_mode"] = True  # admin / admin is already typed there
        self.assertIsNone(self.place()[0])
        self.server.app_config["dev_mode"] = False
        admin = Client(self.port)
        self.assertEqual(admin.login("admin", temp), 200)
        self.assertEqual(self.place()[0], "file")  # signing in is not enough
        self.assertEqual(admin("POST", "/api/me/password", {"old_password": temp, "new_password": PASSWORD})[0], 200)
        self.assertIsNone(self.place()[0])
        self.assertFalse((self.data / auth.INITIAL_PASSWORD_FILE).exists())

    def test_the_command_line_replaces_the_one_that_waited(self):
        first, second = self.reset(), self.reset()
        self.assertNotEqual(first, second)
        self.assertEqual(auth.initial_password(self.data), second)
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE((self.data / auth.INITIAL_PASSWORD_FILE).stat().st_mode), 0o600)
        self.assertEqual([Client(self.port).login("admin", p) for p in (first, second)], [401, 200])

    def test_the_others_leave_no_password_that_fails(self):
        lea = self.second_administrator()
        with db.connect() as conn:
            admin_id = conn.execute("SELECT id FROM users WHERE username = 'admin'").fetchone()[0]
        kept = self.reset()
        self.assertEqual(lea("POST", "/api/me/password", {"old_password": PASSWORD, "new_password": PASSWORD + "-b"})[0], 200)
        self.assertEqual(auth.initial_password(self.data), kept)  # someone else's password: admin's still works
        self.assertEqual(lea("POST", "/api/me/password", {"old_password": PASSWORD + "-b", "new_password": PASSWORD})[0], 200)

        self.assertEqual(lea("POST", "/api/admin/users/{}/reset-password".format(admin_id))[0], 200)
        self.assertIsNone(auth.initial_password(self.data), "reset by another administrator")

        self.reset()
        token = "t" * 40
        with db.connect() as conn:
            conn.execute("INSERT INTO password_resets (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                         (password_reset._hash(token), admin_id, db.utc_now(), db.utc_in(1)))
        self.assertEqual(Client(self.port)("POST", "/api/password/reset", {"token": token, "new_password": PASSWORD})[0], 200)
        self.assertIsNone(auth.initial_password(self.data), "changed by the e-mailed link")

        point = lea("POST", "/api/admin/restore-points", {"note": "essai"})[1]["point"]["name"]
        self.reset()
        self.assertEqual(lea("POST", "/api/admin/restore-points/{}/revert".format(point), {"confirm": point})[0], 200)
        self.assertIsNone(auth.initial_password(self.data), "the whole site back to an older password")
        self.assertEqual(Client(self.port).login("admin", PASSWORD), 200)

    def test_a_start_removes_a_file_left_wrong(self):
        with db.connect() as conn:
            auth.write_initial_password_file(self.data, "un-vieux-mot-de-passe")  # as 0.3.1 left it after --reset-password
            auth.settle_initial_password(conn, self.data)
            self.assertFalse((self.data / auth.INITIAL_PASSWORD_FILE).exists())
            auth.settle_initial_password(conn, self.data)  # nothing to do: no error
        temp = self.reset()
        with db.connect() as conn:
            auth.settle_initial_password(conn, self.data)
        self.assertEqual(auth.initial_password(self.data), temp)

    def test_the_page_names_what_exists_in_both_languages(self):
        page = (BASE_DIR / "static" / "js" / "account_mail.js").read_text("utf-8")
        said = page[page.index("DA.firstPassword"):page.index("DA.forgotLink")]
        self.assertIn('"data/{}"'.format(auth.INITIAL_PASSWORD_FILE), said)
        self.assertTrue((BASE_DIR / re.search(r'"python3 (\S+)"', said).group(1)).is_file())
        sentences = [t for t in i18n_missing.literals(said) if t.strip().count(" ") and not t.startswith(("auth-", "python3 "))]
        self.assertEqual(len(sentences), 5, sentences)
        self.assertEqual([t for t in sentences if t not in i18n_missing.dictionary()], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
