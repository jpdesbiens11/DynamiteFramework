"""What « ↔ IA » of Forge reads, and what it leaves to a person: where a file comes from, the lines of a text, a decision, a cut answer."""
import json

from core import db
from tests.test_headframe_api import HeadframeCase


class ExchangeCase(HeadframeCase):
    def send(self, doc, mode="preview", expect=200, base=None, **more):
        text = doc if isinstance(doc, str) else json.dumps(doc, ensure_ascii=False)
        status, answer = self.admin("POST", (base or self.base) + "/rt/import", dict({"file": text, "mode": mode}, **more))
        self.assertEqual(status, expect, answer)
        return answer

    def export(self, sections):
        return self.call("GET", "/rt/export?sections=" + sections)

    def line(self, doc, code):
        return next(e for e in self.send(doc)["entries"] if e["code"] == code)


class WhereFromTest(ExchangeCase):
    def test_a_space_of_the_same_key_in_another_company_is_elsewhere(self):
        self.add("processes", name="Livrer")
        doc = self.export("processes")
        self.assertEqual([e["kind"] for e in self.send(doc)["entries"]], ["same"])
        doc["_framework"]["site"] = "0123456789abcdef"
        doc["processes"][0]["name"] = "Facturer"
        self.assertEqual([(e["kind"], e["code"][:1]) for e in self.send(doc)["entries"]], [("new", "+")])
        self.send(doc, "apply")
        self.assertEqual([p["name"] for p in self.model()["processes"]], ["Livrer", "Facturer"])

    def test_a_file_from_before_the_mark_still_comes_home(self):
        self.add("processes", name="Livrer")
        doc = self.export("processes")
        del doc["_framework"]["site"]
        self.assertEqual([e["kind"] for e in self.send(doc)["entries"]], ["same"])

    def test_the_prompt_says_which_space_it_speaks_of(self):
        self.add("processes", name="Livrer")
        prompt = self.call("GET", "/rt/prompt?sections=processes")
        text = prompt["prompt"] if isinstance(prompt, dict) else prompt
        mark = self.export("processes")["_framework"]
        self.assertIn(mark["site"], text)
        self.assertIn('"space": "{}"'.format(mark["space"]), text)

    def test_codes_in_an_empty_space_are_new_even_without_a_mark(self):
        self.tree()
        doc = self.export("processes,steps,activities")
        del doc["_framework"]
        empty = "/api/headframe/p/{}".format(self.space("V{}{}".format(type(self).__name__[:3].upper(), self.pid)))
        self.assertEqual({e["kind"] for e in self.send(doc, base=empty)["entries"]}, {"new"})


class LeftToAPersonTest(ExchangeCase):
    def test_an_import_never_says_done_nor_decided(self):
        pilot = self.add("pilots", name="Essai")
        doc = self.export("pilots")
        doc["pilots"][0].update(stage="done", decision="extend", hypothesis="Deux fois plus vite")
        doc["pilots"].append({"code": "+PP1", "name": "Autre", "kind": "internal", "stage": "done", "decision": "stop"})
        told = " ".join(self.send(doc)["warnings"])
        self.assertIn("extend", told)
        self.send(doc, "apply")
        kept = {p["name"]: p for p in self.model()["pilots"]}
        self.assertEqual([(p["stage"], p["decision"]) for p in kept.values()], [(kept["Essai"]["stage"], ""), (kept["Essai"]["stage"], "")])
        self.assertNotEqual(kept["Essai"]["stage"], "done")
        self.assertEqual((kept["Essai"]["id"], kept["Essai"]["hypothesis"]), (pilot, "Deux fois plus vite"))

    def test_a_cut_answer_with_new_lines_unticks_what_it_would_remove(self):
        p = self.add("processes", name="Livrer")
        for n in range(8):
            self.add("steps", process_id=p, name="Étape {}".format(n))
        doc = self.export("steps")
        doc["steps"] = doc["steps"][:1] + [{"code": "+E{}".format(n), "process": "P-1", "name": "Neuve {}".format(n)} for n in range(5)]
        gone = [e["default"] for e in self.send(doc)["entries"] if e["kind"] == "remove"]
        self.assertEqual(gone, [False] * 7)


class WhatIsReadTest(ExchangeCase):
    def test_the_lines_of_a_text_are_a_change(self):
        self.call("POST", "/processes", {"name": "Livrer", "notes": "1. Lire. 2. Signer."})
        doc = self.export("processes")
        doc["processes"][0]["notes"] = "1. Lire.\n2. Signer."
        self.assertEqual(self.line(doc, "P-1")["kind"], "update")
        self.send(doc, "apply")
        self.assertEqual(self.model()["processes"][0]["notes"], "1. Lire.\n2. Signer.")
        doc["processes"][0]["notes"] = "1. Lire.  \r\n2. Signer.\n"  # spaces at the end of a line are not
        self.assertEqual(self.line(doc, "P-1")["kind"], "same")

    def test_a_count_stays_whole_and_a_figure_finite(self):
        self.add("trainings", title="Relire", people=3)
        doc = self.export("trainings")
        for people in (2.9, float("inf"), float("nan")):
            doc["trainings"][0]["people"] = people
            line = self.line(doc, "F-1")
            self.assertEqual(line["kind"], "refused", people)
            self.assertIn("Correctif", line["reason"])

    def test_what_is_not_json_is_refused_in_words(self):
        for text in ('{"processes": ' + "[" * 100000 + "]" * 100000 + "}", '{"processes": [{"code": "+P1", "name": "a\\ud800b"}]}'):
            self.assertIn("Correctif", self.send(text, expect=400)["error"])
        self.assertIn("Correctif", self.send({"processes": []}, "apply", expect=400, skip=5)["error"])

    def test_a_block_of_code_inside_a_lesson_does_not_cut_the_answer(self):
        t = self.add("trainings", title="Lancer les essais")
        self.call("POST", "/trainings/{}/topic".format(t), {"content": "Tapez :\n```bash\nmake test\n```\nPuis lisez."})
        doc = self.export("trainings")
        answer = "Voici ma réponse.\n```json\n{}\n```\nBonne suite.".format(json.dumps(doc, ensure_ascii=False, indent=1))
        self.assertEqual([e["kind"] for e in self.send(answer)["entries"]], ["same"])

    def test_one_part_of_a_lesson_can_be_emptied_never_all(self):
        t = self.add("trainings", title="Lancer les essais")
        self.call("POST", "/trainings/{}/topic".format(t), {"content": "Une leçon.", "reference": "https://exemple.test/a"})
        doc = self.export("trainings")
        keys = [k for k, v in doc["trainings"][0].items() if v in ("Une leçon.", "https://exemple.test/a")]
        self.assertEqual(len(keys), 2, doc["trainings"][0])
        whole = json.loads(json.dumps(doc))
        whole["trainings"][0].update({k: "" for k in keys})
        line = self.line(whole, "F-1")
        self.assertEqual(line["kind"], "refused")
        self.assertIn("Correctif", line["reason"])
        doc["trainings"][0][keys[1]] = ""
        self.assertEqual(self.line(doc, "F-1")["kind"], "update")
        self.send(doc, "apply")
        with db.connect() as conn:
            row = conn.execute("SELECT t.content, t.reference FROM training_topics t JOIN headframe_trainings h ON h.topic_id = t.id WHERE h.id = ?", (t,)).fetchone()
        self.assertEqual(sorted(map(bool, row)), [False, True])


del HeadframeCase, ExchangeCase
