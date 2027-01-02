"""Several people write in the same second: everybody is answered, and a rule that reads before it writes still holds."""
import unittest
from concurrent.futures import ThreadPoolExecutor

from core import modules
from tests.server import Client, ServerCase


class TogetherTest(ServerCase):
    def setUp(self):
        type(self).n = getattr(type(self), "n", 0) + 1
        self.pid = self.space("TOG{}".format(self.n))
        self.forge = "/api/headframe/p/{}".format(self.pid)

    def together(self, calls):
        """The same account from several tabs: [(method, url, body)], sent at once; their answers."""
        def go(call):
            tab = Client(self.port)
            tab.jar, tab.csrf = self.admin.jar, self.admin.csrf
            tab.opener = self.admin.opener
            return tab(*call)
        with ThreadPoolExecutor(len(calls)) as pool:
            return list(pool.map(go, calls))

    def test_every_creation_gets_its_own_number(self):
        answers = self.together([("POST", self.forge + "/processes", {"name": "P{}".format(n)}) for n in range(16)])
        self.assertEqual({status for status, _a in answers}, {200}, [a for s, a in answers if s != 200][:1])
        codes = [p["code"] for p in self.admin("GET", self.forge)[1]["processes"]]
        self.assertEqual(sorted(codes), sorted("P-{}".format(n) for n in range(1, 17)))

    def test_one_tool_keeps_one_option_whoever_chooses(self):
        kept = []
        for turn in range(6):
            tool = self.admin("POST", self.forge + "/tools", {"name": "Outil {}".format(turn), "kind": "assistant", "data_rule": "Rien"})[1]["created"]
            options = [self.admin("POST", self.forge + "/options", {"name": "O{}".format(n), "place": "web", "tool_id": tool, "data_ok": "yes"})[1]["created"] for n in range(2)]
            self.together([("POST", "{}/options/{}/choose".format(self.forge, o), {}) for o in options])
            kept.append(sum(1 for o in self.admin("GET", self.forge)[1]["options"] if o["tool_id"] == tool and o["status"] == "chosen"))
        self.assertEqual(kept, [1] * 6)

    def test_a_page_saved_twice_at_once_has_one_winner(self):
        base = "/api/dynamite/p/{}/pages".format(self.pid)
        body = lambda text: {"type": "doc", "content": [{"type": "paragraph", "content": [{"type": "text", "text": text}]}]}
        seen = set()
        for turn in range(6):
            made = self.admin("POST", base, {"title": "Page {}".format(turn), "body": body("a")})[1]
            page = made.get("page") or made
            save = {"title": "Page {}".format(turn), "base_version": 1}
            seen |= {s for s, _a in self.together([("PUT", "{}/{}".format(base, page["id"]), dict(save, body=body(t))) for t in "bc"])}
        self.assertEqual(seen, {200, 409})

    def test_only_a_write_of_a_module_waits_its_turn(self):
        class Conn:
            in_transaction = False
            said = []

            def execute(self, sql):
                self.said.append(sql)

        def handler(ctx):
            return ctx
        handler.__module__ = "modules.headframe.api"
        for method, path, waits in (("POST", "/api/headframe/p/1/processes", True), ("GET", "/api/headframe/p/1", False), ("POST", "/api/headframe/p/1/strategy.pptx", False),
                                    ("POST", "/api/dynamite/p/1/pages/2/export.pdf", False)):
            Conn.said = []
            modules.begin_write(Conn(), method, path, handler)
            self.assertEqual(bool(Conn.said), waits, (method, path))


if __name__ == "__main__":
    unittest.main()
