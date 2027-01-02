"""While the rounds of a brainwriting run, each person writes without reading the others: the texts made for an AI keep that too."""
import unittest

from tests.server import ServerCase


class RoundsTest(ServerCase):
    def test_the_texts_for_an_ai_wait_for_the_review(self):
        pid = self.space("TOU")
        tools = "/api/tools/p/%d/ideation" % pid
        people = [self.admin] + [self.person("redac%d" % i, {pid: "editor"}) for i in range(1, 4)]
        status, made = self.admin("POST", tools, {"title": "Tours", "method": "brainwriting", "prompt": "Comment ?"})
        self.assertEqual(status, 200, made)
        sid = made["session"]["id"]
        for who in people:
            self.assertEqual(who("POST", "%s/%d/brainwriting" % (tools, sid), {"action": "join"})[0], 200)
        self.assertEqual(self.admin("POST", "%s/%d/brainwriting" % (tools, sid), {"action": "start"})[0], 200)
        for i, who in enumerate(people):
            self.assertEqual(who("POST", "%s/%d/ideas" % (tools, sid), {"text": "Idée-cachée-%d" % i})[0], 200)
        reader = self.person("lecteur", {pid: "reader"})
        pages = ["%s/%d/ai/prompt" % (tools, sid), "/api/headframe/p/%d/rt/prompt?ideation=%d" % (pid, sid), "/api/diamond/p/%d/rt/prompt?ideation=%d" % (pid, sid)]
        for page in pages:
            self.assertNotIn("Idée-cachée", str(reader("GET", page)[1]), page)
        status, answer = reader("GET", pages[0])
        self.assertEqual(status, 409)
        self.assertIn("Tours", answer["error"])
        status, answer = self.admin("POST", "%s/%d/brainwriting" % (tools, sid), {"action": "finish"})
        self.assertEqual(status, 200, answer)
        for page in pages:
            self.assertIn("Idée-cachée", str(reader("GET", page)[1]), page)


if __name__ == "__main__":
    unittest.main()
