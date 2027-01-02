"""Accounts: attempts counted before their password is checked, an import that lets the others save, a recovery address changed by its owner
only, a mail that does not leave is written in the log, the name of the shared visitors' account kept for it.

    python -m unittest tests.test_accounts -v
"""
import sqlite3
import threading
import time
import unittest
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from unittest import mock

from core import access_rules, auth, db, mail
from tests.server import PASSWORD, Client, ServerCase

CFG = {"login_max_failures": 5, "login_lock_minutes": 5, "session_hours": 1, "login_ip_max_usernames": 10, "login_ip_max_failures": 200}


class AccountsTest(ServerCase):
    def setUp(self):
        self.forget()

    tearDown = setUp

    @staticmethod
    def forget():
        auth._failures.clear()
        auth._ip_failures.clear()

    def together(self, pairs):
        """The answers to sign-ins sent at the same moment."""
        gate = threading.Barrier(len(pairs))

        def one(pair):
            client = Client(self.port)
            gate.wait()
            return client.login(*pair)
        with ThreadPoolExecutor(len(pairs)) as pool:
            return Counter(pool.map(one, pairs))

    def test_attempts_sent_together_meet_the_same_lock(self):
        self.person("lina")
        checked = []
        real = auth.verify_password
        with mock.patch.object(auth, "verify_password", lambda *a: checked.append(1) or real(*a)):
            codes = self.together([("lina", "faux-mot-de-passe-%d" % i) for i in range(30)])
        self.assertEqual((codes[401], codes[429], len(checked)), (5, 25, 5))

    def test_ceiling_of_an_address_holds_when_sent_together(self):
        codes = self.together([("inconnu%d" % i, "faux-mot-de-passe") for i in range(30)])
        self.assertEqual((codes[401], codes[429]), (10, 20))

    def test_a_class_signing_in_at_once(self):
        """14 people behind one address, none known from it: nobody is refused because the others are still being checked."""
        names = ["eleve%02d" % i for i in range(14)]
        with db.connect() as conn:
            for name in names:
                conn.execute("INSERT INTO users (username, display_name, password_hash, must_change_password, created_at) VALUES (?, ?, ?, 0, ?)",
                             (name, name, auth.hash_password(PASSWORD), db.utc_now()))
        self.assertEqual(self.together([(name, PASSWORD) for name in names]), {200: 14})
        self.assertEqual((auth._checking, auth._failures), ({}, {}))

    def free_to_write(self, calls):
        """A hash_password that notes whether somebody else could write at that moment."""
        real = auth.hash_password

        def hashed(password):
            other = sqlite3.connect(str(db._db_path), timeout=0)
            try:
                other.execute("BEGIN IMMEDIATE")
                calls.append(True)
            except sqlite3.OperationalError:
                calls.append(False)
            finally:
                other.close()
            return real(password)
        return mock.patch.object(auth, "hash_password", hashed)

    def test_others_save_during_an_import_of_accounts(self):
        calls = []
        with self.free_to_write(calls):
            status, answer = self.admin("POST", "/api/admin/access-rules", {
                "text": "\n".join("utilisateur nouveau%d | Nouveau %d" % (i, i) for i in range(3)) + "\nutilisateur admin | Administrateur | admin"})
        self.assertEqual((status, calls, answer["summary"]["problems"]), (200, [True] * 3, 0))
        created = {c["username"]: c["temp_password"] for c in answer["created"]}
        self.assertEqual(sorted(created), ["nouveau0", "nouveau1", "nouveau2"])
        self.assertEqual(Client(self.port).login("nouveau1", created["nouveau1"]), 200)

    def test_others_save_while_a_package_brings_accounts(self):
        self.person("voyageuse")
        pid = self.space("PAQ")
        self.assertTrue(pid)
        status, made = self.admin("POST", "/api/data/export", {"spaces": ["PAQ"]})
        self.assertEqual(status, 200, made)
        package = self.admin.opener.open(self.admin.base + "/api/data/export/" + made["token"]).read()
        with db.connect() as conn:
            conn.execute("UPDATE users SET username = 'ancienne' WHERE username = 'voyageuse'")
        token = self.upload("/api/data/upload", package)["token"]
        opened = self.admin("POST", "/api/data/open", {"token": token})
        self.assertEqual(opened[0], 200, opened)
        for n in range(1, opened[1]["review"]["total"] + 1 if "review" in opened[1] else opened[1]["total"] + 1):
            self.admin("GET", "/api/data/review/%s/%d" % (token, n))
            done = self.admin("POST", "/api/data/review/%s/%d" % (token, n), {"decision": "approve", "options": {"action": "skip"}})
            self.assertEqual(done[0], 200, done)
        calls = []
        with self.free_to_write(calls):
            status, answer = self.admin("POST", "/api/data/apply/" + token)
        self.assertEqual((status, calls), (200, [True]), answer)
        self.assertEqual([c["username"] for c in answer["created"]], ["voyageuse"])
        self.assertEqual(Client(self.port).login("voyageuse", answer["created"][0]["temp_password"]), 200)

    def upload(self, path, data):
        import json
        import urllib.request
        request = urllib.request.Request(self.admin.base + path, data=data, method="POST", headers={
            "Content-Type": "application/octet-stream", "X-CSRF-Token": self.admin.csrf, "X-File-Name": "paquet.zip"})
        return json.loads(self.admin.opener.open(request).read())

    def test_recovery_address_asks_for_the_password(self):
        nora = self.person("nora")
        for body in ({"email": "nora@exemple.ca"}, {"email": "nora@exemple.ca", "password": "autre"}, {"email": "nora@exemple.ca", "password": ["x"]}):
            status, answer = nora("PUT", "/api/me/email", body)
            self.assertEqual((status, "Correctif" in answer["error"]), (400, True), body)
        self.assertEqual(nora("PUT", "/api/me/email", {"email": "nora@exemple.ca", "password": PASSWORD})[1]["email"], "nora@exemple.ca")
        self.assertEqual(nora("PUT", "/api/me/email", {"email": "Nora@exemple.ca"})[0], 200)  # the same address: nothing changes
        self.assertEqual(nora("PUT", "/api/me/email", {"email": ""})[0], 400)
        me = self.admin("GET", "/api/me")[1]["user"]["id"]  # the other door, for an administrator
        self.assertEqual(self.admin("PATCH", "/api/admin/users/%d" % me, {"email": "a@exemple.ca"})[0], 400)
        self.assertEqual(self.admin("PATCH", "/api/admin/users/%d" % nora.uid, {"email": "n2@exemple.ca"})[0], 200)

    def test_current_password_is_not_guessed_in_an_open_session(self):
        self.person("noa")
        noa = Client(self.port)
        self.assertEqual(noa.login("noa", PASSWORD), 200)
        tries = [noa("POST", "/api/me/password", {"old_password": "faux-mot-de-passe-%d" % i, "new_password": "un-nouveau-mot-de-passe"})[0]
                 for i in range(auth.GUESSES + 2)]
        self.assertEqual(Counter(tries), {400: auth.GUESSES, 429: 2})
        self.assertEqual(noa("PUT", "/api/me/email", {"email": "noa@example.com", "password": PASSWORD})[0], 429)
        self.forget()
        self.assertEqual(noa("POST", "/api/me/password", {"old_password": PASSWORD, "new_password": "un-nouveau-mot-de-passe"})[0], 200)
        self.assertEqual(auth._failures, {})

    def test_a_mail_that_does_not_leave_is_in_the_log(self):
        oscar = self.person("oscar")
        self.assertEqual(oscar("PUT", "/api/me/email", {"email": "oscar@exemple.ca", "password": PASSWORD})[0], 200)
        mail._save(self.data, dict(mail.DEFAULTS, enabled=True, host="127.0.0.1", port=1, security="none", sender="outil@exemple.ca",
                                   public_url="https://outil.exemple.ca"))
        with self.assertLogs("dynamite_framework.mail", "ERROR") as logs:
            status, _answer = Client(self.port)("POST", "/api/password/forgot", {"login": "oscar"})
            self.assertEqual(status, 200)
            end = time.monotonic() + 10
            while not logs.output and time.monotonic() < end:
                time.sleep(0.02)
        self.assertIn("forgotten password", logs.output[0])
        self.assertNotIn("@exemple.ca", logs.output[0])
        self.assertNotIn("reset=", logs.output[0])

    def test_name_of_the_visitors_account_is_reserved(self):
        status, answer = self.admin("POST", "/api/admin/users", {"username": "Invite", "display_name": "Collègue"})
        self.assertEqual((status, "Correctif" in answer["error"]), (400, True))
        report = self.admin("POST", "/api/admin/access-rules", {"text": "utilisateur invite | Collègue"})[1]
        self.assertEqual((report["created"], report["summary"]["problems"]), ([], 1))
        with db.connect() as conn:
            self.assertIn("utilisateur", access_rules.export_text(conn, "x"))
            self.assertIsNone(conn.execute("SELECT 1 FROM users WHERE username = 'invite'").fetchone())

    def test_an_expectation_is_written_by_the_manager(self):
        boss, person = self.person("cheffe"), self.person("employe")
        self.assertEqual(person("PUT", "/api/me/prefs", {"manager_id": boss.uid})[0], 200)
        place = "/api/objectives/%d/2027" % person.uid
        self.assertEqual(person("POST", place, {"title": "Livrer", "expectation": "Ce que je veux"})[0], 403)
        self.assertEqual(person("POST", place, {"title": "Livrer", "expectation": ""})[0], 200)
        self.assertEqual(boss("POST", place, {"title": "Former", "expectation": "Deux personnes"})[0], 200)


if __name__ == "__main__":
    unittest.main()
