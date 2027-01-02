"""A start-up refreshes the pages it wrote, never a page the first administrator completed (the note of a version is optional)."""
import json
import unittest

from core import db, startup
from core.config import load_config
from tests.server import ServerCase

MARK = "Notre banc : couple relevé 12 N·m."


class GeneratedPagesCase(ServerCase):
    def setUp(self):
        demo = next(p["id"] for p in self.admin("GET", "/api/admin/projects")[1]["projects"] if p["key"] == "DEMO")
        self.base = "/api/dynamite/p/%d/pages" % demo

    def page(self, pid):
        return self.admin("GET", "%s/%d" % (self.base, pid))[1]["page"]

    def start(self):
        startup.run(self.data, load_config(self.data))

    def test_an_edit_without_a_note_survives_and_an_old_text_is_renewed(self):
        found = self.admin("GET", self.base)[1]["pages"]
        with db.connect() as conn:  # every page written by a catalogue of this package, whatever its module
            notes = {r["page_id"]: r["note"] for r in conn.execute("SELECT page_id, note FROM dynamite_versions ORDER BY version")}
        named = lambda *starts: [p["id"] for p in found if p["title"].startswith(starts)]  # noqa: E731
        edited = named("PRC-PRO", "Pugh Matrix", "FAQ — Pugh") + [p for p, n in notes.items() if n.startswith(("Généré — guide", "Généré — documentation"))][:2]
        stale = named("PRC-FUN", "Mind Map")
        self.assertEqual((len(edited) >= 3, len(stale)), (True, 2))
        for pid in edited:
            page = self.page(pid)
            page["body"]["content"].append({"type": "paragraph", "content": [{"type": "text", "text": MARK}]})
            status, answer = self.admin("PUT", "%s/%d" % (self.base, pid), {"title": page["title"], "body": page["body"],
                                                                            "base_version": page["version"], "note": ""})
            self.assertEqual(status, 200, answer)
        right = {pid: self.page(pid)["body"] for pid in stale}
        for turn in range(2):  # a page already refreshed once (« Création », then « Généré — … ») is still followed
            with db.connect() as conn:
                for pid in stale:
                    conn.execute("UPDATE dynamite_versions SET body = ? WHERE page_id = ? AND version = (SELECT MAX(version) FROM "
                                 "dynamite_versions WHERE page_id = ?)", (json.dumps({"type": "doc", "content": [{"type": "paragraph"}]}), pid, pid))
                conn.commit()
            self.start()
            for pid in stale:
                self.assertEqual(self.page(pid)["body"], right[pid], turn)
        for pid in edited:
            self.assertIn(MARK, json.dumps(self.page(pid)["body"], ensure_ascii=False), self.page(pid)["title"])


if __name__ == "__main__":
    unittest.main()
