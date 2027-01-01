"""What the server accepts before it knows who is there (core/intake.py): SEC-1, SEC-2, SEC-3."""
import socket
import time
import unittest

from core import router
from tests.server import ServerCase


class IntakeCase(ServerCase):
    def send(self, head, body=b"", wait=5):
        """First line of the answer to a raw request, "" when the server hangs up or says nothing."""
        with socket.create_connection(("127.0.0.1", self.port), timeout=wait) as sock:
            try:
                sock.sendall(("\r\n".join(head) + "\r\n\r\n").encode() + body)
                return sock.recv(200).decode("latin-1").split("\r\n")[0]
            except OSError:
                return ""

    def test_a_negative_length_is_refused_before_reading(self):
        for path, kind in (("/api/login", "application/json"), ("/api/site/upload", "application/zip")):
            for size in ("-1", "-5000000", "+5", "1_0", "abc"):
                answer = self.send(["POST {} HTTP/1.1".format(path), "Host: x", "Content-Type: " + kind, "Content-Length: " + size],
                                   b"x" * 1000)
                # the connection stays open on our side: the old server kept reading and never answered
                self.assertIn(" 400" if path == "/api/login" else " 40", answer, (path, size))

    def test_an_upload_without_an_account_never_enters_memory(self):
        kept = []
        original = router.Upload
        router.Upload = lambda data, *rest: kept.append(len(data)) or original(data, *rest)
        try:
            for path in ("/api/site/upload", "/api/data/upload", "/api/admin/restore"):
                answer = self.send(["POST {} HTTP/1.1".format(path), "Host: x", "Content-Length: 3000000"], b"x" * 3000000)
                self.assertIn(" 401", answer, path)
        finally:
            router.Upload = original
        self.assertEqual(kept, [])

    def test_a_signed_in_administrator_still_uploads(self):
        status, answer = self.admin("POST", "/api/admin/restore", {"not": "a zip"})
        self.assertEqual(status, 400, answer)
        self.assertIn("sauvegarde", answer["error"])

    def test_silent_connections_do_not_keep_a_visitor_out(self):
        self.assertEqual(router.AppHandler.timeout, 30)
        self.server.max_connections = 20
        silent = []
        try:
            for _ in range(60):
                sock = socket.create_connection(("127.0.0.1", self.port), timeout=5)
                sock.sendall(b"GET /api/about HTTP/1.1\r\nHost: x\r\n")
                silent.append(sock)
            self.assertIn(" 200", self.send(["GET / HTTP/1.1", "Host: x"]))
            silent[0].settimeout(5)
            self.assertEqual(silent[0].recv(10), b"", "the oldest silent connection made room")
            self.assertLessEqual(len(self.server._open), 20)
        finally:
            for sock in silent:
                sock.close()
            self.server.max_connections = 400
        for _ in range(50):
            if not self.server._open:
                break
            time.sleep(0.1)
        self.assertEqual(self.server._open, {})

    def test_a_silent_connection_is_closed_after_the_time_limit(self):
        before, router.AppHandler.timeout = getattr(router.AppHandler, "timeout", None), 1
        try:
            with socket.create_connection(("127.0.0.1", self.port), timeout=6) as sock:
                sock.sendall(b"GET")  # not even a whole line
                with self.assertLogs("dynamite_framework.http", "INFO") as logged:
                    self.assertEqual(sock.recv(10), b"")
                    time.sleep(0.2)
                self.assertIn("timed out", logged.output[0])
            self.assertIn(" 408", self.send(["POST /api/login HTTP/1.1", "Host: x", "Content-Type: application/json",
                                            "Content-Length: 50"], b"{"))
        finally:
            router.AppHandler.timeout = before


if __name__ == "__main__":
    unittest.main()
