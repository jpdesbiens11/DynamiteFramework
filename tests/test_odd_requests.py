"""A request nobody planned for gets a refusal that says what to fix, never « Erreur interne » nor a cut line; what is read in a revision is
journalled; an administrator reads « introuvable » on a deleted Space.

    python -m unittest tests.test_odd_requests -v
"""
import json
import socket
import unittest

from core import db, intake
from tests.server import ServerCase

HALF = "\ud83d"  # the first half of an emoji, as a text cut in its middle leaves it


class OddRequests(ServerCase):
    def raw(self, line, headers=(), body=b""):
        """(status, body) of a request written by hand."""
        with socket.create_connection(("127.0.0.1", self.port), timeout=20) as s:
            head = [line + b" HTTP/1.0", b"Content-Length: " + str(len(body)).encode(), *headers]
            s.sendall(b"\r\n".join(head) + b"\r\n\r\n" + body)
            answer = b""
            while True:
                part = s.recv(65536)
                if not part:
                    break
                answer += part
        self.assertTrue(answer, "no answer at all")
        return int(answer.split(b" ")[1]), answer.partition(b"\r\n\r\n")[2]

    def cookie(self, token=b""):
        return (b"Cookie: " + "; ".join("{}={}".format(c.name, c.value) for c in self.admin.jar).encode(), b"X-CSRF-Token: " + token,
                b"Content-Type: application/json")

    def test_without_an_account(self):
        said = (b"Content-Type: application/json",)
        for line, headers, body, expected in (
                (b"POST /api/login", said, b"[" * 20000 + b"]" * 20000, 400),
                (b"POST /api/login", said, b'{"username": "\\ud800", "password": "x"}', 400),
                (b"GET http://[::1/api/about", (), b"", 400),
                (b"GET /js/" + b"a" * 5000 + b".js", (), b"", 404)):
            status, answer = self.raw(line, headers, body)
            self.assertEqual(status, expected, (line[:40], answer[:200]))
            self.assertIn("error", json.loads(answer))

    def test_token_with_an_accent(self):
        self.assertEqual(self.raw(b"PUT /api/me/prefs", self.cookie(b"\xe9\xe9"), b"{}")[0], 403)

    def test_half_an_emoji(self):
        status, answer = self.admin("PUT", "/api/me/prefs", {"initials": HALF})
        self.assertEqual(status, 400)
        self.assertIn("Correctif", answer["error"])
        self.assertEqual(self.admin("PUT", "/api/me/prefs", {"theme": "carnet"})[0], 200)
        whole = self.admin("POST", "/api/ui-audit", {"description": "Un émoji entier passe 😀"})
        self.assertEqual((whole[0], whole[1]["item"]["description"]), (200, "Un émoji entier passe 😀"))
        pid = self.space("EMO")  # inside a file pasted as text, read only later
        self.assertNotIn(self.admin("POST", "/api/dynamite/p/%d/pages" % pid, {"title": "Page " + HALF})[0], (200, 500))

    def test_an_answer_always_leaves(self):
        from core import errors, router

        def refuse(ctx):
            raise errors.ApiError(400, "« {} » refusé".format(HALF))
        route = ("GET", router.re.compile("/api/test/half"), refuse, "public")
        router.ROUTES.insert(0, route)
        try:
            self.assertEqual(self.admin("GET", "/api/test/half")[0], 400)
        finally:
            router.ROUTES.remove(route)

    def test_numbers_over_64_bits(self):
        pid = self.space("BIG")
        self.assertEqual(self.admin("GET", "/api/agile/p/%d/issues" % 10 ** 24)[0], 404)
        status, answer = self.admin("PUT", "/api/admin/rights", {"project_id": 10 ** 30, "user_id": 1, "role": "reader"})
        self.assertEqual((status, "Correctif" in answer["error"]), (400, True))
        self.assertEqual(self.admin("PUT", "/api/admin/rights", {"project_id": str(pid), "user_id": 1, "role": "reader"})[0], 200)

    def test_another_type_in_place_of_a_text(self):
        me = self.admin("GET", "/api/me")[1]["user"]["id"]
        place = "/api/objectives/%d/2027" % me
        for path, body in ((place, {"title": "t", "target_level": "abc"}), (place, {"title": "t", "target_level": [1]}),
                           (place, {"title": "t", "kind": []}), (place, {"title": "t", "status": {}}), (place + "/comments", {"body": "b", "context": []}),
                           (place + "/comments", {"body": "b", "objective_id": [None]}), ("/api/privacy/event", {"kind": []}),
                           ("/api/ui-audit", {"description": "d", "kind": {}}), ("/api/profile/%d/entries" % me, {"title": "t", "section": []}),
                           ("/api/admin/spacecopy", {"parts": [], "key": "ZZ"})):
            status, answer = self.admin("POST", path, body)
            self.assertEqual(status, 400, (path, body, answer))
        self.assertEqual(self.admin("POST", place, {"title": "t", "kind": "development", "target_level": "3"})[0], 200)  # a form sends texts

    def test_a_list_where_no_route_looks(self):
        """Any write: the net of the router answers, and the trace stays in the log."""
        pid = self.space("NET")
        with self.assertLogs("dynamite_framework.http", "ERROR"):
            status, answer = self.admin("POST", "/api/dynamite/p/%d/pages" % pid, {"title": ["x"]})
        self.assertEqual((status, answer["error"]), (400, intake.WRONG_TYPE))
        self.assertIsNone(intake.wrong_type(TypeError("'NoneType' object is not subscriptable")))  # ours: stays an internal error

    def test_deleted_space(self):
        pid = self.space("GONE")
        self.admin("PATCH", "/api/admin/projects/%d" % pid, {"is_archived": True})
        self.assertEqual(self.admin("GET", "/api/dynamite/p/%d/pages" % pid)[0], 200)  # archived: an administrator still reads it
        self.assertEqual(self.admin("POST", "/api/admin/projects/%d/delete" % pid, {"confirm_key": "GONE"})[0], 200)
        for path in ("/api/dynamite/p/%d/pages", "/api/agile/p/%d/meta", "/api/headframe/p/%d", "/api/headframe/p/%d/export/risks.csv"):
            self.assertEqual(self.admin("GET", path % pid)[0], 404, path)
        self.assertEqual(self.admin("POST", "/api/headframe/p/%d/risks" % pid, {"title": "t"})[0], 404)

    def test_many_browsers_at_once(self):
        self.assertGreaterEqual(self.server.request_queue_size, 100)

    def test_reading_in_a_revision_is_journalled(self):
        me = self.admin("GET", "/api/me")[1]["user"]["id"]
        made = self.admin("POST", "/api/baselines", {"title": "Jalon", "kind": "major"})
        self.assertEqual(made[0], 200, made)
        label = self.admin("GET", "/api/baselines")[1]["baselines"][0]["label"]
        self.assertEqual(self.admin("POST", "/api/baselines/view", {"label": label})[0], 200)
        seen = lambda: [dict(r) for r in self.rows("SELECT action, user_id, details FROM audit_log WHERE action = 'objectives_viewed' ORDER BY id")]  # noqa: E731
        try:
            before = len(seen())
            self.assertEqual(self.admin("GET", "/api/objectives/%d?year=2027" % me)[0], 200)
            self.assertEqual(self.admin("GET", "/api/objectives/%d?year=2027" % me)[0], 200)
            lines = seen()[before:]
        finally:
            self.admin("POST", "/api/baselines/view", {"label": ""})
        self.assertEqual([r["user_id"] for r in lines], [me, me])
        self.assertEqual(json.loads(lines[0]["details"])["revision"], label)

    @staticmethod
    def rows(sql):
        with db.connect() as conn:
            return conn.execute(sql).fetchall()


if __name__ == "__main__":
    unittest.main()
