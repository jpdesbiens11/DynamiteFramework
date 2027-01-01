"""« Défis » (0.6.0, D-F-039): what threatens the company, what is known of it, and what on the site answers it -- each figure once, never one that nobody knows."""
import csv
import io
import json

from modules.headframe import labels as L
from tests.server import PASSWORD, Client
from tests.test_headframe_api import HeadframeCase


class ChallengeCase(HeadframeCase):
    def worth(self, runs=10, **step):
        """A process worth 15 h a run: 150 h and 15 000 $ a year."""
        p, s, a = self.tree()
        self.call("PATCH", "/processes/{}".format(p), {"runs_per_year": runs, "hourly_rate": 100, "lead_before": 20, "lead_target": 8})
        return p, s, a

    def of(self, code="CH-1"):
        return next(c for c in self.model()["challenges"] if c["code"] == code)

    def advice_of(self):
        return json.dumps([a for a in self.model()["advice"] if a["page"] == "challenges"], ensure_ascii=False)


class AnswerTest(ChallengeCase):
    def test_an_answer_brings_the_figures_of_its_process(self):
        p, _s, _a = self.worth()
        pilot = self.add("pilots", name="Un cas", budget=5000)
        self.add("challenges", title="On nous double", force=4, processes=[p], pilots=[pilot])
        c = self.of()
        self.assertEqual((c["figures"]["year"]["today"], c["figures"]["year"]["freed"], c["figures"]["money"]["net"], c["figures"]["budget"]), (200, 150, 15000, 5000))
        self.assertEqual([(x["of"], x["before"], x["target"]) for x in c["figures"]["lead"]], [("P-1", 20, 8)])
        self.assertEqual((c["figures"]["money"]["measured"], c["figures"]["money"]["proven"], c["reply"]), (None, None, "planned"))

    def test_a_process_that_answers_two_challenges_counts_once(self):
        p, s, _a = self.worth()
        for body in ({"processes": [p]}, {"processes": [p], "steps": [s]}, {"steps": [s]}):
            self.add("challenges", title="Défi", **body)
        m = self.model()
        self.assertEqual([c["figures"]["year"]["freed"] for c in m["challenges"]], [150, 150, 150])
        self.assertEqual((m["weather"]["figures"]["year"]["freed"], m["weather"]["figures"]["money"]["net"], m["weather"]["figures"]["parts"]), (150, 15000, 1))
        self.assertEqual(m["challenges"][2]["figures"]["year"]["today"], 200)  # a step alone: its own hours, as often as its process runs

    def test_what_nobody_knows_stays_empty(self):
        p = self.add("processes", name="Sans heures")
        self.add("challenges", title="Défi", processes=[p])
        self.add("challenges", title="Seul")
        known, alone = self.model()["challenges"]
        self.assertEqual((known["figures"]["year"]["freed"], known["figures"]["money"]["net"], known["figures"]["budget"]), (None, None, None))
        self.assertEqual((alone["figures"], alone["reply"], alone["force"]), (None, "none", None))

    def test_the_lists_replace_and_an_archived_answer_answers_no_more(self):
        p, s, _a = self.worth()
        t = self.add("trainings", title="Juger un résultat")
        c = self.add("challenges", title="Défi", processes=[p], trainings=[t])
        self.call("PATCH", "/challenges/{}".format(c), {"processes": [], "steps": [s]})
        self.assertEqual([self.of()[k] for k in ("processes", "steps", "trainings")], [[], [s], [t]])  # a list that is not sent stays
        self.call("PATCH", "/challenges/{}".format(c), {"steps": []})
        self.call("POST", "/trainings/{}/archive".format(t))
        self.assertEqual((self.of()["trainings"], self.of()["reply"]), ([], "none"))
        self.call("POST", "/trainings/{}/restore".format(t))
        self.assertEqual((self.of()["trainings"], self.of()["reply"]), ([t], "planned"))
        self.assertIn("Correctif", self.call("PATCH", "/challenges/{}".format(c), {"pilots": [99999]}, expect=400)["error"])
        other = self.space("AILL")
        foreign = self.admin("POST", "/api/headframe/p/{}/processes".format(other), {"name": "Ailleurs"})[1]["created"]
        self.call("PATCH", "/challenges/{}".format(c), {"processes": [foreign]}, expect=400)

    def test_the_answer_goes_as_far_as_its_furthest_part(self):
        _p, s, _a = self.worth()
        pilot = self.add("pilots", name="Un cas")
        self.add("challenges", title="Défi", steps=[s], pilots=[pilot])
        self.assertEqual(self.of()["reply"], "planned")
        self.call("PATCH", "/pilots/{}".format(pilot), {"stage": "running"})
        self.assertEqual(self.of()["reply"], "doing")
        self.assertEqual(set(L.REPLIES), {"none", "planned", "doing", "proven"})

    def test_the_strongest_comes_first_and_the_work_without_a_reason_is_said(self):
        p, _s, _a = self.worth()
        idle, pilot = self.add("processes", name="Sans raison"), self.add("pilots", name="Sans raison")
        for title, force, horizon in (("a", None, "now"), ("b", 2, "now"), ("c", 5, "later"), ("d", 5, "now")):
            self.add("challenges", title=title, horizon=horizon, **({"force": force} if force else {}))
        self.call("PATCH", "/challenges/{}".format(self.of()["id"]), {"processes": [p]})
        m = self.model()
        self.assertEqual([c["title"] for c in m["challenges"]], ["d", "c", "b", "a"])
        self.assertEqual((m["weather"]["idle"], m["weather"]["strong"], m["weather"]["answered"]), ({"processes": [idle], "pilots": [pilot]}, ["CH-4", "CH-3"], 1))
        self.assertIn("CH-4, CH-3 : défi majeur, et rien n'y répond", self.advice_of())
        self.assertIn("CH-1 : force à juger", self.advice_of())


class FactTest(ChallengeCase):
    def test_a_fact_says_where_it_comes_from(self):
        c = self.add("challenges", title="Défi")
        for body in ({}, {"text": "Lu", "level": "read"}, {"text": "Lu", "level": "extract"}, {"text": "Lu", "level": "read", "url": "javascript:alert(1)"}, {"question": "Qui ?", "url": "ftp://x"}):
            self.assertIn("Correctif", self.call("POST", "/facts", dict(body, challenge_id=c), expect=400)["error"], body)
        self.add("facts", challenge_id=c, text="Lu", level="read", url="https://example.org/page", seen_on="2026-12-01")
        self.add("facts", challenge_id=c, text="Dit", level="told")
        self.add("facts", challenge_id=c, text="On le pense")
        self.add("facts", challenge_id=c, text="Aperçu", level="extract", source="Un moteur de recherche")
        self.assertEqual(self.of()["evidence"], {"solid": 2, "extract": 1, "guess": 1, "open": 0})

    def test_a_question_waits_for_its_answer(self):
        c = self.add("challenges", title="Défi", force=4)
        self.assertIn("ni fait, ni question", self.advice_of())
        q = self.add("facts", challenge_id=c, question="Combien de clients partent ?")
        self.assertEqual((self.of()["evidence"]["open"], self.model()["weather"]["open"]), (1, 1))
        self.assertNotIn("ni fait, ni question", self.advice_of())
        self.call("PATCH", "/facts/{}".format(q), {"text": "Deux par an", "level": "told"})
        self.assertEqual((self.of()["evidence"], self.model()["facts"][0]["question"]), ({"solid": 1, "extract": 0, "guess": 0, "open": 0}, "Combien de clients partent ?"))
        self.call("POST", "/challenges/{}/archive".format(c))
        self.assertEqual((self.model()["challenges"], self.model()["facts"]), ([], []))

    def test_the_sheets_to_take_away(self):
        p, _s, _a = self.worth()
        c = self.add("challenges", title="Défi fort", force=5, processes=[p])
        self.add("facts", challenge_id=c, question="Qui décide ?")
        self.add("facts", challenge_id=c, text="Un simple fait", level="told")
        rows = lambda what: list(csv.reader(io.StringIO(self.admin("GET", "{}/export/{}.csv".format(self.base, what))[1].lstrip("\ufeff")), delimiter=";"))  # noqa: E731
        self.assertEqual(rows("questions")[1:], [["CH-1", "Défi fort", "Qui décide ?", "Q-1", "", "", ""]])
        line = dict(zip(*rows("challenges")))
        self.assertEqual((line["Force (1 à 5)"], line["Ce qui y répond"], line["Heures libérées par an"], line["Argent mesuré par an"], line["Questions ouvertes"]), ("5", "P-1", "150", "", "1"))

    def test_a_reader_reads_and_changes_nothing(self):
        c = self.add("challenges", title="Défi")
        user = self.admin("POST", "/api/admin/users", {"username": "lecteur-ch", "display_name": "Lecteur"})[1]
        self.assertEqual(self.admin("PUT", "/api/admin/projects/{}/members/{}".format(self.pid, user["user"]["id"]), {"role": "reader"})[0], 200)
        reader = Client(self.port)
        reader.login("lecteur-ch", user.get("temp_password") or "admin")
        reader("POST", "/api/me/password", {"old_password": user.get("temp_password") or "admin", "new_password": PASSWORD})
        self.assertEqual(reader("GET", self.base)[0], 200)
        self.assertEqual(reader("PATCH", "{}/challenges/{}".format(self.base, c), {"title": "X"})[0], 403)


class ExchangeTest(ChallengeCase):
    def send(self, document, **how):
        file = "```json\n" + json.dumps(document, ensure_ascii=False) + "\n```"
        return self.call("POST", "/rt/import", dict({"file": file, "mode": "apply", "skip": []}, **how))

    def test_an_ai_receives_the_challenges_and_gives_them_back(self):
        p, _s, _a = self.worth()
        c = self.add("challenges", title="Défi", force=4, processes=[p])
        self.add("facts", challenge_id=c, question="Qui décide ?")
        prompt = self.call("GET", "/rt/prompt?sections=challenges,facts,processes&mode=challenges")["prompt"]
        for words in ("Recherche des défis", "« challenges » (1 élément(s))", '"processes": [\n    "P-1"\n   ]', "Qui décide ?", "N'écrivez jamais « told » ni « measured »"):
            self.assertIn(words, prompt)
        self.send({"challenges": [{"code": "CH-1", "title": "Défi", "force": 5, "processes": ["P-1"]}, {"code": "+C1", "title": "Un autre", "family": "people"}],
                   "facts": [{"code": "Q-1", "challenge": "CH-1", "question": "Qui décide ?"}, {"challenge": "+C1", "text": "Lu", "level": "read", "url": "https://example.org"}]})
        m = self.model()
        self.assertEqual([(x["title"], x["force"], x["processes"]) for x in m["challenges"]], [("Défi", 5, [p]), ("Un autre", None, [])])
        self.assertEqual([(f["question"], f["text"], f["level"]) for f in m["facts"]], [("Qui décide ?", "", "guess"), ("", "Lu", "read")])

    def test_the_same_question_does_not_come_twice(self):
        c = self.add("challenges", title="Défi")
        self.add("facts", challenge_id=c, question="Qui décide ?")
        self.add("facts", challenge_id=c, text="Un simple fait", level="told")
        counts = self.send({"facts": [{"challenge": "CH-1", "question": "Qui décide ?"}, {"challenge": "CH-1", "text": "Un simple fait", "level": "told"}]}, mode="preview")["counts"]
        self.assertEqual((counts["new"], counts["same"]), (0, 2))  # without their codes, both are recognised

    def test_a_file_imported_twice_keeps_the_answers_noted_since(self):
        """The « +… » codes of a file point to what its first import created: facts under their challenge, steps under their process."""
        file = {"processes": [{"code": "+P", "name": "Vérifier"}], "steps": [{"code": "+E", "name": "Comparer", "process": "+P"}],
                "challenges": [{"code": "+C", "title": "On nous double", "force": 4, "processes": ["+P"], "steps": ["+E"]}],
                "facts": [{"challenge": "+C", "question": "Qui est parti ?"}, {"challenge": "+C", "text": "Lu", "level": "read", "url": "https://example.org"}]}
        self.assertEqual(self.send(file)["applied"], {"new": 5, "update": 0, "remove": 0})
        asked = next(f for f in self.model()["facts"] if f["open"])
        self.call("PATCH", "/facts/{}".format(asked["id"]), {"text": "Deux clients", "level": "told"})
        self.assertEqual(self.send(file, mode="preview")["counts"], {"new": 0, "update": 0, "same": 5, "remove": 0, "refused": 0})
        self.assertIn("Deux clients", [f["text"] for f in self.model()["facts"]])

    def test_what_another_company_said_never_travels(self):
        """A framework shared with a second client keeps what was read outside, and the questions; not what the first one said, measured or assumed."""
        c = self.add("challenges", title="De petites équipes livrent plus vite", force=5, notes="Confidentiel")
        for body in ({"text": "Lu dehors", "level": "read", "url": "https://example.org"}, {"question": "Combien en perdez-vous ?", "text": "Douze par an", "level": "told"}, {"text": "Mesuré chez eux", "level": "measured"}):
            self.add("facts", challenge_id=c, **body)
        status, shared = self.admin("GET", self.base + "/rt/export?sections=challenges,facts")
        self.assertEqual(status, 200)
        other = "/api/headframe/p/{}".format(self.space("AUTRE"))
        file = shared["raw"] if "raw" in shared else json.dumps(shared, ensure_ascii=False)
        status, said = self.admin("POST", other + "/rt/import", {"file": file, "mode": "apply", "skip": []})
        self.assertEqual(status, 200, said)
        m = self.admin("GET", other)[1]
        self.assertEqual([(x["title"], x["force"], x["notes"]) for x in m["challenges"]], [("De petites équipes livrent plus vite", None, "")])
        self.assertEqual([(f["question"], f["text"], f["level"]) for f in m["facts"]], [("", "Lu dehors", "read"), ("Combien en perdez-vous ?", "", "guess")])


class SlideTest(ChallengeCase):
    def test_the_deck_says_why_now(self):
        p, _s, _a = self.worth()
        self.add("challenges", title="De petites équipes livrent plus vite", force=4, processes=[p])
        self.add("challenges", title="Une question de contrat")
        slide = next(s for s in self.call("GET", "/strategy?lang=fr")["slides"] if s["key"] == "winds")
        text = json.dumps(slide, ensure_ascii=False).replace("\u00a0", " ").replace("\u202f", " ")
        for words in ("Pourquoi maintenant", "Coup de vent", "P-1", "15 000 $", "à juger", "rien encore"):
            self.assertIn(words, text)
