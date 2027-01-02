"""The Q&A workbooks exchanged with the client follow their Space: in its backup, back under its new key, in « Données », gone with it."""
import io
import json
import unittest
import urllib.request
import zipfile

from tests.server import ServerCase


class SpaceFiles(ServerCase):
    def fill(self, key):
        """A Space with one workbook of questions kept by the server."""
        pid = self.space(key)
        base = "/api/agile/p/{}".format(pid)
        self.assertEqual(self.admin("POST", base + "/goldmine/requirements", {"statement": "Le capot tient au choc.", "kind": "need"})[0], 200)
        self.assertEqual(self.admin("GET", base + "/qa/client.xlsx")[0], 200)
        return pid, self.archives(pid)

    def archives(self, pid):
        status, answer = self.admin("GET", "/api/agile/p/{}/qa/archives".format(pid))
        self.assertEqual(status, 200, answer)
        return answer["archives"]

    def raw(self, method, path, data=None):
        request = urllib.request.Request(self.admin.base + path, method=method, data=data, headers={
            "X-Requested-With": "fetch", "X-CSRF-Token": self.admin.csrf, "Origin": self.admin.base, "Content-Type": "application/octet-stream"})
        with self.admin.opener.open(request) as resp:
            return resp.read()

    def read(self, pid, name):
        return self.raw("GET", "/api/agile/p/{}/qa/archives/{}".format(pid, name))

    def test_backup_delete_and_restore_under_another_key(self):
        pid, kept = self.fill("SFA")
        self.assertEqual(len(kept), 1)
        content = self.read(pid, kept[0]["name"])
        folder = self.data / "qa_archives" / "SFA"
        self.assertTrue(folder.exists())
        self.assertEqual(self.admin("PATCH", "/api/admin/projects/{}".format(pid), {"is_archived": True})[0], 200)
        status, answer = self.admin("POST", "/api/admin/projects/{}/delete".format(pid), {"confirm_key": "SFA"})
        self.assertEqual(status, 200, answer)
        self.assertFalse(folder.exists())
        status, answer = self.admin("POST", "/api/admin/backups/{}/restore".format(answer["backup"]), {"key": "SFB"})
        self.assertEqual(status, 200, answer)
        back = self.archives(answer["project"]["id"])
        self.assertEqual([a["name"] for a in back], [kept[0]["name"].replace("SFA_", "SFB_")])
        self.assertEqual(self.read(answer["project"]["id"], back[0]["name"]), content)

    def test_data_package_carries_them(self):
        _pid, kept = self.fill("SFC")
        status, made = self.admin("POST", "/api/data/export", {"spaces": ["SFC"]})
        self.assertEqual(status, 200, made)
        package = self.raw("GET", "/api/data/export/" + made["token"])
        self.assertIn("qa_archives/SFC/" + kept[0]["name"], zipfile.ZipFile(io.BytesIO(package)).namelist())
        token = json.loads(self.raw("POST", "/api/data/upload", package))["token"]
        status, review = self.admin("POST", "/api/data/open", {"token": token})
        self.assertEqual(status, 200, review)
        for step in review["steps"]:
            path = "/api/data/review/{}/{}".format(token, step["n"])
            one = self.admin("GET", path)[1]["step"]
            options = dict(one["options"], action="new", key="SFD", types=["goldmine", "agile"]) if one["kind"] == "space" else None
            status, answer = self.admin("POST", path, {"decision": "approve", "options": options})
            self.assertEqual(status, 200, answer)
        status, answer = self.admin("POST", "/api/data/apply/" + token)
        self.assertEqual(status, 200, answer)
        self.assertEqual([a["name"] for a in self.archives(answer["spaces"][0]["id"])], [kept[0]["name"].replace("SFC_", "SFD_")])


if __name__ == "__main__":
    unittest.main()
