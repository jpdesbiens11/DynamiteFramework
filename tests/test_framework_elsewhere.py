"""« ↔ IA » of Forge: a framework from another Space, and « Appliquer » after the Space has moved (FGB-1 to FGB-5)."""
import json

from core import db
from tests.test_headframe_api import HeadframeCase


class ElsewhereTest(HeadframeCase):
    def go(self, base, doc, mode, expect=200, **more):
        status, answer = self.admin("POST", base + "/rt/import", dict({"file": json.dumps(doc, ensure_ascii=False), "mode": mode}, **more))
        self.assertEqual(status, expect, answer)
        return answer

    def other(self, *names):
        """Another Space with its own tools and its own home test."""
        pid = self.space("U{}{}".format(type(self).__name__[:3].upper(), type(self).count))
        base = "/api/headframe/p/%d" % pid
        for name in names:
            self.admin("POST", base + "/tools", {"name": name})
        return pid, base

    def source(self):
        p, s, a = self.tree()
        tool = self.add("tools", name="Assistant", status="adopted")
        self.call("PATCH", "/activities/%d" % a, {"tools_after": [tool]})
        self.call("PATCH", "/processes/%d" % p, {"hourly_rate": 250})
        rid = self.high_risk(s, p)
        self.call("PUT", "/risks/%d/tests" % rid, {"add": "TST-PRO-01"})
        code = [t["test_id"] for t in self.call("POST", "/risks/%d/tests" % rid, {"title": "Essai maison", "acceptance": "Oui"})["risks"][0]["tests"]][-1]
        self.add("pilots", name="Pilote", step_id=s, learned="Gagne 14 h chez nous")
        return code

    def export(self, sections):
        return self.call("GET", "/rt/export?sections=" + sections)

    def test_links_to_a_section_left_out_are_dropped_and_said(self):
        self.source()
        doc = self.export("processes,steps,activities")
        pid, base = self.other("Local 1", "Local 2")
        preview = self.go(base, doc, "preview")
        self.assertIn("O-1", " ".join(preview["warnings"]))
        self.go(base, doc, "apply", seen=preview["seen"])
        self.assertEqual([a["tools_after"] for a in self.admin("GET", base)[1]["activities"]], [[]])

    def test_results_decisions_and_home_tests_stay_with_their_author(self):
        home = self.source()
        doc = self.export("processes,steps,activities,tools,risks,pilots")
        pid, base = self.other("Local 1")
        self.admin("GET", "/api/testing/tests?space=" + next(p["key"] for p in self.admin("GET", "/api/projects")[1]["projects"] if p["id"] == pid))
        with db.connect() as conn:  # the same number here is another test
            conn.execute("UPDATE testing_tests SET test_id = ?, origin = 'user', title = 'Autre chose' WHERE project_id = ? AND test_id = 'TST-PRO-02'", (home, pid))
        preview = self.go(base, doc, "preview")
        self.assertIn(home, " ".join(preview["warnings"]))
        self.go(base, doc, "apply")
        m = self.admin("GET", base)[1]
        self.assertEqual([t["test_id"] for t in m["risks"][0]["tests"]], ["TST-PRO-01"])
        tool = next(t for t in m["tools"] if t["name"] == "Assistant")
        self.assertEqual((m["processes"][0]["hourly_rate"], m["pilots"][0]["learned"], tool["status"] == "adopted"), (None, "", False))
        self.assertEqual(m["activities"][0]["tools_after"], [tool["id"]])

    def test_apply_writes_the_preview_or_nothing(self):
        p, _s, _a = self.tree()
        doc = self.export("steps")
        doc["steps"][0]["name"] = "Nouveau nom"
        preview = self.go(self.base, doc, "preview")
        self.add("steps", process_id=p, name="Ajoutée par un collègue")
        self.assertIn("aperçu", self.go(self.base, doc, "apply", expect=409, seen=preview["seen"])["error"])
        self.assertEqual(len(self.model()["steps"]), 2)
        preview = self.go(self.base, doc, "preview")
        gone = next(e for e in preview["entries"] if e["kind"] == "remove")
        self.assertEqual(gone["id"], "steps:-E-2")
        self.go(self.base, doc, "apply", seen=preview["seen"], skip=[gone["id"]])
        self.assertEqual(sorted(e["name"] for e in self.model()["steps"]), ["Ajoutée par un collègue", "Nouveau nom"])

    def test_what_is_not_written_is_told(self):
        self.source()
        doc = self.export("processes,steps,activities,tools")
        _pid, base = self.other("Assistant")
        preview = self.go(base, doc, "preview")
        twin = next(e for e in preview["entries"] if e["section"] == "tools")
        done = self.go(base, doc, "apply", seen=preview["seen"], skip=[twin["id"]])
        self.assertEqual((done["refused"] > 0, len(done["reasons"])), (True, done["refused"]))
