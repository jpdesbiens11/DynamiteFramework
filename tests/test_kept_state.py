"""Backups, returns and copies keep what was there: names never written over, a counter above every ticket, one daily point a day, a return during
which nothing saved is lost, a journal kept whole, a copy that brings its English and says what stays behind.

    python -m unittest tests.test_kept_state -v
"""
import shutil
import sqlite3
import tempfile
import threading
import time
import types
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

from core import backup, db, restorepoints, stamp, standstill, uploads
from core.errors import ApiError
from core.files import RawFile
from tests.server import ServerCase


class KeptStateTest(ServerCase):
    def context(self, conn):
        user = conn.execute("SELECT * FROM users WHERE username = 'admin'").fetchone()
        return types.SimpleNamespace(conn=conn, data_dir=self.data, user=user, ip="", query={}, baseline=None)

    def test_two_backups_in_one_second(self):
        pid = self.space("SEC")
        frozen = mock.Mock(wraps=backup.dt.datetime)
        frozen.now.return_value = backup.dt.datetime(2027, 1, 2, 12, 0, 0)
        with mock.patch.object(backup.dt, "datetime", frozen), db.connect() as conn:
            names = [backup.before_import(self.context(conn), pid) for _ in range(13)]
        self.assertEqual(len(set(names)), 13)
        kept = {p.name for p in (self.data / "backups").glob("SEC_*")}
        self.assertEqual(kept, set(names[-backup.KEEP_IMPORTS:]))  # the older ones leave, not the last ones
        listed = {b["name"] for b in self.admin("GET", "/api/admin/backups")[1]["backups"]}
        self.assertLessEqual(kept, listed)
        self.assertEqual(self.admin("POST", "/api/admin/backups/%s/restore" % names[-1], {"key": "SECB"})[0], 200)

    def tickets(self, pid):
        base = "/api/agile/p/%d" % pid
        task = next(t for t in self.admin("GET", base + "/meta")[1]["types"] if t["icon_key"] == "task")
        return lambda: self.admin("POST", base + "/issues", {"type_id": task["id"], "title": "Essai"})

    def test_a_late_counter_in_a_backup(self):
        pid = self.space("CPT")
        self.admin("POST", "/api/agile/p/%d/init" % pid)
        create = self.tickets(pid)
        create(), create()
        with db.connect() as conn:
            conn.execute("UPDATE projects SET next_ticket_number = 2 WHERE id = ?", (pid,))  # read before the second ticket was created
            _name, data, _manifest = backup.build(self.context(conn), pid)
            conn.execute("UPDATE projects SET next_ticket_number = 9 WHERE id = ?", (pid,))
            _name, ahead, _manifest = backup.build(self.context(conn), pid)
        for content, key, number in ((data, "CPTB", 3), (ahead, "CPTC", 9)):
            with db.connect() as conn:
                made = backup.restore(self.context(conn), content, key)["project"]["id"]
            status, issue = self.tickets(made)()
            self.assertEqual((status, issue["number"]), (200, number), issue)

    def test_the_same_file_twice_at_once(self):
        pid = self.space("DEP")
        gate = threading.Barrier(2, timeout=10)
        real = uploads.file_path

        def both_here(*args):
            gate.wait()  # each one has looked for the file before the other registers it
            return real(*args)

        def one(_n):
            with db.connect() as conn:
                return uploads._store(self.context(conn), pid, "dynamite", uploads.Upload(b"\x89PNG" + b"x" * 300000, "image/png", "a.png"), "image/png")
        with mock.patch.object(uploads, "file_path", both_here), ThreadPoolExecutor(2) as pool:
            first, second = pool.map(one, range(2))
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(real(self.data, pid, first["sha256"], "image/png").stat().st_size, 300004)
        self.assertEqual(list((self.data / "attachments").rglob("*.part")), [])

    def test_the_number_in_the_file_is_the_one_of_the_register(self):
        seen = {}

        def stamped(data, ext, lines, rows, props):
            time.sleep(0.05)  # the other files are being made meanwhile
            return dict(rows)["Extraction n°"].encode()

        def one(n):
            with db.connect() as conn:
                if n == 3:
                    conn.execute("UPDATE users SET title = title")  # a request that already writes: never waited for under the lock
                out = stamp.apply(self.context(conn), RawFile(b"", "f%d.docx" % n, "x"), "/x", conn)
                conn.commit()
            seen[out.filename] = int(out.data)
        with mock.patch.object(stamp, "office_stamp", stamped), ThreadPoolExecutor(4) as pool:
            start = time.monotonic()
            list(pool.map(one, range(8)))
        self.assertLess(time.monotonic() - start, 5)
        register = {e["file"]: e["n"] for e in stamp.entries(self.data)}
        self.assertEqual({name: register[name] for name in seen}, seen)
        self.assertIsNone(stamp._check_chain(stamp.entries(self.data)))

    def test_one_daily_point_a_day(self):
        restorepoints._checked.clear()
        for path in (self.data / restorepoints.FOLDER).glob("*"):
            path.unlink()
        self.assertIsNotNone(restorepoints.daily(self.data, {}))
        kept = [restorepoints.create(self.data, reason)["name"] for reason in ("avant-update", "avant-retour-code", "manuel")]
        restorepoints._checked.clear()  # the server starts again
        self.assertIsNone(restorepoints.daily(self.data, {}))
        self.assertEqual({p["name"] for p in restorepoints.points(self.data)}, set(kept))
        restorepoints._checked.clear()
        (self.data / restorepoints.FOLDER / restorepoints.DAILY).write_text("2000-01-01")  # another day
        self.assertIsNotNone(restorepoints.daily(self.data, {}))

    def test_a_point_in_a_folder_with_a_sharp_or_a_percent(self):
        name = self.admin("POST", "/api/admin/restore-points", {})[1]["point"]["name"]
        for folder in ("Projet #1", "50%20 rabais", "été (1)", "a?b"):
            there = Path(tempfile.mkdtemp()) / folder
            try:
                there.mkdir()
                shutil.copy(self.data / restorepoints.FOLDER / (name + ".sqlite"), there / "p.sqlite")
                conn = restorepoints._read_only(there / "p.sqlite")
                self.assertGreater(conn.execute("SELECT COUNT(*) FROM users").fetchone()[0], 0, folder)
                self.assertRaises(sqlite3.OperationalError, conn.execute, "DELETE FROM users")
                conn.close()
            finally:
                shutil.rmtree(there.parent)

    def back_to(self, point):
        return self.admin("POST", "/api/admin/restore-points/%s/revert" % point, {"confirm": point})

    def test_nothing_confirmed_is_lost_during_a_return(self):
        pid = self.space("RET")
        people = [self.person("auteur%d" % i, {pid: "editor"}) for i in range(3)]
        point = self.admin("POST", "/api/admin/restore-points", {})[1]["point"]["name"]
        confirmed, stop = [], threading.Event()

        def write(who, n):
            while not stop.is_set():
                title = "Page %d-%d" % (n, len(confirmed))
                if who("POST", "/api/dynamite/p/%d/pages" % pid, {"title": title})[0] == 200:
                    confirmed.append(title)
        threads = [threading.Thread(target=write, args=(who, n)) for n, who in enumerate(people)]
        for t in threads:
            t.start()
        time.sleep(0.5)
        status, back = self.back_to(point)
        stop.set()
        for t in threads:
            t.join()
        self.assertEqual(status, 200, back)
        self.assertEqual(self.admin.login("admin", "admin"), 200)
        titles = lambda conn: {r[0] for r in conn.execute("SELECT title FROM dynamite_pages")}  # noqa: E731
        safe = restorepoints._read_only(self.data / restorepoints.FOLDER / (back["safety_point"] + ".sqlite"))
        with db.connect() as conn:
            self.assertEqual(set(confirmed) - titles(safe) - titles(conn), set())
        safe.close()
        self.assertGreater(len(confirmed), 3)

    def test_who_waits_and_who_is_refused(self):
        done = []

        def read():
            with standstill.request("GET"):
                done.append("read")
        with standstill.request("POST"):
            with standstill.alone():
                waiting = threading.Thread(target=read)
                waiting.start()
                status, answer = self.admin("PUT", "/api/me/prefs", {"theme": "carnet"})
                self.assertEqual((status, "Correctif" in answer["error"], done), (503, True, []))
                with self.assertRaises(ApiError):
                    with standstill.alone():
                        pass
            waiting.join(10)
        self.assertEqual(done, ["read"])
        with mock.patch.object(standstill, "WAIT", 0.1), standstill.request("POST"), standstill.request("POST"):  # a long import is running
            with self.assertRaises(ApiError):
                with standstill.alone():
                    pass
        self.assertEqual(self.admin("PUT", "/api/me/prefs", {"theme": "carnet"})[0], 200)  # open again

    def test_the_journal_keeps_who_signed_and_where(self):
        pid = self.space("JRN")
        self.assertEqual(self.admin("PUT", "/api/me/prefs", {"initials": "ADM"})[0], 200)
        point = self.admin("POST", "/api/admin/restore-points", {})[1]["point"]["name"]
        page = self.admin("POST", "/api/dynamite/p/%d/pages" % pid, {"title": "Après le point"})
        self.assertEqual(page[0], 200)
        sql = "SELECT action, initials, source, project_id FROM audit_log WHERE project_id = ? AND action LIKE '%page%' ORDER BY id"
        with db.connect() as conn:
            before = [tuple(r) for r in conn.execute(sql, (pid,))]
        self.assertTrue(before and before[-1][3] == pid and before[-1][1], before)
        self.assertEqual(self.back_to(point)[0], 200)
        with db.connect() as conn:
            self.assertEqual([tuple(r) for r in conn.execute(sql, (pid,))], before)
        self.assertEqual(self.admin.login("admin", "admin"), 200)

    def test_a_copy_brings_its_english_and_says_what_stays(self):
        pid = self.space("ANG")
        self.admin("POST", "/api/agile/p/%d/init" % pid)
        self.assertEqual(self.admin("POST", "/api/dynamite/p/%d/pages" % pid, {"title": "Étude du moteur"})[0], 200)
        self.assertEqual(self.admin("PUT", "/api/projects/%d/i18n" % pid, {"mode": "merge", "pairs": {
            "Étude du moteur": "Motor study", "Phrase tapée à la main": "Typed by hand"}})[0], 200)
        with db.connect() as conn:
            conn.execute("INSERT INTO testing_plans (project_id, code, title, location, created_at, updated_at) VALUES (?, 'P-1', 'Plan', 'Labo', '2027-01-02', '2027-01-02')", (pid,))
        english = lambda made: self.admin("GET", "/api/projects/%d/i18n" % made["project"]["id"])[1]["count"]  # noqa: E731
        status, whole = self.admin("POST", "/api/admin/projects/%d/copy" % pid, {"key": "ANGW"})
        self.assertEqual(status, 200, whole)
        self.assertEqual(english(whole), 2)
        self.assertIn({"label": "plan(s) d'essai", "count": 1}, whole["not_copied"])
        part = self.admin("POST", "/api/admin/projects/%d/copy" % pid, {"key": "ANGP", "parts": ["tools", "members"]})[1]
        self.assertEqual(english(part), 0)  # the page is not there: nor its words
        pages = self.admin("POST", "/api/admin/projects/%d/copy" % pid, {"key": "ANGD", "parts": ["dynamite"]})[1]
        self.assertEqual(english(pages), 1)
        fresh = self.admin("POST", "/api/admin/spacecopy", {"key": "ANGE", "name": "Neuf", "parts": {"testing": "DEMO"}})
        if fresh[0] == 200:
            self.assertEqual(fresh[1]["not_copied"], [])


if __name__ == "__main__":
    unittest.main()
