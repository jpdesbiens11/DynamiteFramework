"""The wiki at its edges (0.7.6): a page copied under itself, a transparent picture in the PDF, a number no browser can read."""
import json
import struct
import unittest
import urllib.error
import urllib.request
import zlib

from modules.dynamite.export_pdf import png_to_rgb
from tests.server import ServerCase


def png(ctype, pixels, width, after=b""):
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, 1, 8, ctype, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"\0" + bytes(pixels)))
            + chunk(b"IEND", b"") + after)


class Pictures(unittest.TestCase):
    def test_what_is_transparent_is_white_paper(self):
        rgba = [0, 0, 0, 0, 0, 0, 0, 255, 200, 100, 0, 128]
        self.assertEqual(png_to_rgb(png(6, rgba, 3))[2:], (3, bytes([255, 255, 255, 0, 0, 0, 227, 177, 127])))
        self.assertEqual(png_to_rgb(png(4, [0, 0, 10, 255], 2))[2:], (1, bytes([255, 10])))

    def test_bytes_after_the_end_are_not_read(self):
        for after in (b"\n", b"\0\0\0", b"trailer of a tool" * 3):
            self.assertEqual(png_to_rgb(png(2, [1, 2, 3], 1, after))[3], bytes([1, 2, 3]))


class Wiki(ServerCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pid = cls.space("AAA")
        cls.pages = "/api/dynamite/p/{}/pages".format(cls.pid)

    def page(self, title, parent=None):
        status, made = self.admin("POST", self.pages, {"title": title, "parent_id": parent, "body": {"type": "doc", "content": []}})
        self.assertEqual(status, 200, made)
        return made["id"]

    def test_a_branch_copied_under_itself_is_copied_once(self):
        top = self.page("Banc")
        below = self.page("Montage", top)
        self.page("Vis", below)
        for parent in (top, below):
            before = {p["id"] for p in self.admin("GET", self.pages)[1]["pages"]}
            size = len(self.branch(top))
            status, made = self.admin("POST", self.pages + "/{}/transfer".format(top), {"mode": "copy", "parent_id": parent, "with_children": True})
            self.assertEqual((status, made.get("copied")), (200, size), made)
            new = [p for p in self.admin("GET", self.pages)[1]["pages"] if p["id"] not in before]
            self.assertEqual(len(new), size)
            self.assertEqual(next(p["parent_id"] for p in new if p["id"] == made["page_id"]), parent)

    def branch(self, top):
        pages, out = self.admin("GET", self.pages)[1]["pages"], [top]
        for pid in out:
            out += [p["id"] for p in pages if p["parent_id"] == pid]
        return out

    def test_a_number_no_browser_can_read_is_refused(self):
        page = self.page("Nombre")
        doc = '{"title": "Nombre", "base_version": 1, "body": {"type": "doc", "content": [{"type": "paragraph", "x": %s, "content": []}]}}'
        for number in ("NaN", "Infinity", "-Infinity", "1e999"):
            request = urllib.request.Request(self.admin.base + self.pages + "/{}".format(page), method="PUT", data=(doc % number).encode("utf-8"), headers={
                "Content-Type": "application/json", "X-Requested-With": "fetch", "X-CSRF-Token": self.admin.csrf, "Origin": self.admin.base})
            with self.assertRaises(urllib.error.HTTPError, msg=number) as caught:
                self.admin.opener.open(request)
            with caught.exception as answer:
                self.assertEqual(answer.code, 400)
                self.assertIn("Correctif", json.loads(answer.read())["error"])
        self.assertEqual(self.admin("GET", self.pages + "/{}".format(page))[0], 200)


if __name__ == "__main__":
    unittest.main()
