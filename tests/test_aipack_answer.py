"""« Paquet IA »: what an answer holds is what the Space gets -- its own pictures, and a page that
speaks of a concept sheet stays a page.

    python -m unittest tests.test_aipack_answer -v
"""
import base64
import io
import json
import struct
import sys
import tempfile
import threading
import unittest
import zipfile
import zlib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from core import auth, db, modules, router, uploads  # noqa: E402
from core.config import load_config  # noqa: E402
from tools.api_client import Client  # noqa: E402


def png(color):
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    raw = (b"\x00" + bytes(color) * 4) * 4
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw))
            + chunk(b"IEND", b""))


def pack(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    return out.getvalue()


RED, GREEN, BLUE = png((255, 0, 0)), png((0, 200, 0)), png((0, 0, 255))


class AnswerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.tmp.name)
        cfg = load_config(self.data_dir)
        cfg["port"], cfg["require_initials"] = 0, False
        db.init_db(self.data_dir / "a.db", modules.registered_schema(), modules.registered_migrations())
        with db.connect() as conn:
            auth.ensure_initial_admin(conn, self.data_dir, dev_password="admin")
        self.server = router.create_server(cfg, BASE_DIR / "static", self.data_dir)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.admin = Client("http://127.0.0.1:{}".format(self.server.server_address[1]))
        self.admin.login("admin", "admin")
        self.admin.post("/api/admin/projects", {"key": "AAA", "name": "Essai", "description": ""})
        self.pid = next(p["id"] for p in self.admin.get("/api/admin/projects")["projects"] if p["key"] == "AAA")
        self.pages = "/api/dynamite/p/{}/pages".format(self.pid)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def send(self, data, query=""):
        return self.admin.upload("/api/aipack/AAA/import" + query, data, "application/zip", "reponse.zip")

    def say(self, doc):
        """The preview of an answer pasted as text."""
        return self.admin.upload("/api/aipack/AAA/import", ("```json\n" + json.dumps(doc) + "\n```").encode(), "text/plain", "reponse.txt")

    def exported(self):
        z = zipfile.ZipFile(io.BytesIO(self.admin.raw_get("/api/aipack/AAA/export.zip?sections=pages")[2]))
        return {n: z.read(n) for n in z.namelist()}

    def page(self, title):
        """(version, blocks, bytes of each image) of a page."""
        with db.connect() as conn:
            row = conn.execute("SELECT p.current_version, v.body FROM dynamite_pages p JOIN dynamite_versions v ON v.page_id = p.id "
                               "AND v.version = p.current_version WHERE p.title = ?", (title,)).fetchone()
            blocks = json.loads(row["body"])["content"]
            images = [uploads.read(self.data_dir, conn.execute("SELECT * FROM attachments WHERE id = ?", (b["id"],)).fetchone())
                      for b in blocks if b["type"] == "image"]
        return row["current_version"], blocks, images

    def image(self, data):
        return self.admin.upload("/api/dynamite/p/{}/images".format(self.pid), data, "image/png", "photo.png")["id"]

    def test_a_picture_of_the_answer_is_never_replaced_by_one_of_the_space(self):
        n = self.image(RED)
        uri = "data:image/png;base64," + base64.b64encode(GREEN).decode()
        self.send(pack({
            "pages/Essai HTML.html": "<h1>Essai HTML</h1><p>Photo</p><img src='{}'>".format(uri),
            "pages/Autre/Essai HTML.html": "<h1>Seconde</h1><p>Photo</p><img src='{}'>".format(uri.replace(
                base64.b64encode(GREEN).decode(), base64.b64encode(BLUE).decode())),
            "pages/Essai MD.md": "---\ntitle: Essai MD\n---\n![a](../files/img-{}.png)\n".format(n), "files/img-{}.png".format(n): GREEN}), "?mode=apply")
        self.assertEqual([GREEN], self.page("Essai HTML")[2])
        self.assertEqual([BLUE], self.page("Seconde")[2])
        self.assertEqual([GREEN], self.page("Essai MD")[2])

    def test_a_picture_corrected_under_its_name_changes_its_page(self):
        n = self.image(RED)
        self.admin.post(self.pages, {"title": "Schéma", "body": {"type": "doc", "content": [{"type": "image", "id": n, "alt": "schéma"}]}})
        files = self.exported()
        self.assertEqual({"same"}, {e["kind"] for e in self.send(pack(files))["entries"] if e["section"] == "pages"})
        path = next(p for p in files if p.endswith(".png"))
        files[path] = GREEN
        out = self.send(pack(files))
        line = next(e for e in out["entries"] if e["label"] == "Schéma")
        self.assertEqual(("update", False), (line["kind"], line["default"]))
        self.assertTrue(any(path in w for w in out["warnings"]), out["warnings"])
        self.send(pack(files), "?mode=apply&confirm=" + line["id"])
        self.assertEqual([GREEN], self.page("Schéma")[2])

    def test_the_lines_of_a_page_are_a_change(self):
        pages = {"Code": [{"type": "code", "lang": "python", "text": "if a:\n    go()\n    stop()"}],
                 "Idée": [{"type": "paragraph", "content": [{"type": "text", "text": "Première idée. Deuxième idée."}]}]}
        for title, blocks in pages.items():
            self.admin.post(self.pages, {"title": title, "body": {"type": "doc", "content": blocks}})
        files = self.exported()
        self.assertEqual({"same"}, {e["kind"] for e in self.send(pack(files))["entries"]})
        for path, old, new in (("Code", "    stop()", "stop()"), ("Idée", "idée. Deuxième", "idée.\n\nDeuxième")):
            path = next(p for p in files if path in p)
            self.assertIn(old, files[path].decode())
            files[path] = files[path].decode().replace(old, new).encode()
        lines = [e for e in self.send(pack(files))["entries"] if e["kind"] != "same"]
        self.assertEqual({("Code", "update"), ("Idée", "update")}, {(e["label"], e["kind"]) for e in lines})
        self.send(pack(files), "?mode=apply&confirm=" + ",".join(e["id"] for e in lines))
        self.assertEqual("if a:\n    go()\nstop()", self.page("Code")[1][0]["text"])
        self.assertEqual(2, len(self.page("Idée")[1]))

    def test_what_is_not_text_is_a_refused_line(self):
        for title in (["a"], {"a": 1}, True):
            line = self.say({"pages": [{"code": "+P1", "title": title, "body": "x"}]})["entries"][0]
            self.assertEqual("refused", line["kind"])
            self.assertIn("Correctif", line["reason"])
        deep = self.say({"pages": [{"code": "+P1", "title": "A", "body": "> " * 3000 + "x"}]})
        self.assertIn("Correctif", deep["entries"][0]["reason"])

    def test_a_page_that_speaks_of_a_concept_sheet_stays_a_page(self):
        text = [{"type": "paragraph", "content": [{"type": "text", "text": "Nous comparons."}]},
                {"type": "heading", "level": 2, "content": [{"type": "text", "text": "CB-1.1 — Cartouche céramique"}]}]
        self.admin.post(self.pages, {"title": "Comparaison", "body": {"type": "doc", "content": text}})
        files = self.exported()
        out = self.send(pack(files))
        self.assertEqual([], out["sheets"])
        self.assertIn(("Comparaison", "same"), {(e["label"], e["kind"]) for e in out["entries"]})
        path = next(p for p in files if "Comparaison" in p)
        files[path] += "\nConclusion ajoutée.\n".encode()
        line = next(e for e in self.send(pack(files))["entries"] if e["label"] == "Comparaison")
        self.assertEqual("update", line["kind"])
        self.send(pack(files), "?mode=apply&confirm=" + line["id"])
        version, blocks, _images = self.page("Comparaison")
        self.assertEqual(2, version)
        self.assertIn("Conclusion ajoutée.", json.dumps(blocks, ensure_ascii=False))

    def test_the_cards_of_an_assistant_are_still_read(self):
        out = self.send(pack({"feuilles.md": "## CB-1.1 — Cartouche céramique\n\nPrincipe.\n"}))
        self.assertEqual(["CB-1.1"], [s["code"] for s in out["sheets"]])


if __name__ == "__main__":
    unittest.main()
