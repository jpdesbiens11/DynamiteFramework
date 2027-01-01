"""Deleting one's own comment never erases what other people answered (AGI-2)."""
import unittest

from core import db
from tests.server import ServerCase


class CommentRepliesCase(ServerCase):
    def test_replies_of_others_are_kept(self):
        pid = self.space("COM")
        anne, bob = (self.person(name, {pid: "editor"}) for name in ("anne", "bob"))
        base = "/api/agile/p/%d" % pid
        kind = next(t["id"] for t in anne("GET", base + "/meta")[1]["types"] if t["bucket"] == "agile")
        issue = "%s/issues/%d" % (base, anne("POST", base + "/issues", {"type_id": kind, "title": "Joint"})[1]["number"])

        def say(who, text, parent=None):
            status, answer = who("POST", issue + "/comments", {"body": text, "parent_comment_id": parent})
            self.assertEqual(status, 200, answer)
            return answer["id"]

        def bodies():
            return [c["body"] for c in anne("GET", issue)[1]["issue"]["comments"]]

        question = say(anne, "Quel joint ?")
        own = say(anne, "Je précise", question)
        say(bob, "Viton, essai du 12 mars", own)  # two levels below
        status, answer = anne("DELETE", "%s/comments/%d" % (issue, question))
        self.assertEqual(status, 409, answer)
        self.assertIn("Correctif", answer["error"])
        self.assertEqual(len(bodies()), 3)
        alone = say(anne, "Autre fil")
        say(anne, "ma propre suite", alone)
        self.assertEqual(anne("DELETE", "%s/comments/%d" % (issue, alone))[0], 200)
        self.assertEqual(len(bodies()), 3)
        self.assertEqual(self.admin("DELETE", "%s/comments/%d" % (issue, question))[0], 200)  # an Admin may remove a thread
        self.assertEqual(bodies(), [])
        with db.connect() as conn:
            log = conn.execute("SELECT details FROM audit_log WHERE action = 'agile_comment_delete' ORDER BY id DESC").fetchone()[0]
        self.assertIn('"replies": 2', log)


if __name__ == "__main__":
    unittest.main()
