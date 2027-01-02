"""Forge through its routes, on a real server: rights, waves, proof by tests, archives, « ↔ IA », frameworks from elsewhere."""
import csv
import io
import json
from concurrent.futures import ThreadPoolExecutor

from tests.server import PASSWORD, Client, ServerCase


class HeadframeCase(ServerCase):
    count = 0

    def setUp(self):
        type(self).count += 1
        self.pid = self.space("T{}{}".format(type(self).__name__[:3].upper(), type(self).count))
        self.base = "/api/headframe/p/{}".format(self.pid)

    def call(self, method, path, body=None, expect=200):
        status, answer = self.admin(method, self.base + path, body)
        self.assertEqual(status, expect, answer)
        return answer

    def model(self):
        return self.call("GET", "")

    def add(self, table, **body):
        answer = self.call("POST", "/" + table, body)
        return answer["created"]

    def tree(self, effort=2):
        """One process, one step, one activity: (process, step, activity)."""
        p = self.add("processes", name="Vérifier un solveur", area="Validation et essais", runs_per_year=10)
        s = self.add("steps", process_id=p, name="Rejouer les cas", effort=effort)
        a = self.add("activities", step_id=s, name="Comparer les courbes", actor_before="human", hours_before=20,
                     actor_after="both", hours_after=5, checkpoint="Une personne refait un cas sur dix.")
        return p, s, a

    def high_risk(self, step, process):
        return self.add("risks", title="L'agent conclut à tort", probability=4, impact=5, process_id=process, step_id=step)


class ModelTest(HeadframeCase):
    def test_hours_without_a_rate_then_with_one(self):
        self.tree()
        t = self.model()["totals"]
        self.assertEqual((t["hours_year"], t["time_money_year"]), (150, None))
        self.call("PUT", "/settings", {"hourly_rate": 100})
        self.assertEqual(self.model()["totals"]["time_money_year"], 15000)

    def test_a_software_only_company_is_welcome(self):
        p = self.add("processes", name="Livrer une version", area="Développement de software", domain="software")
        self.assertEqual(next(x for x in self.model()["processes"] if x["id"] == p)["domain"], "software")

    def test_errors_name_the_value_and_the_fix(self):
        p, s, _a = self.tree()
        for table, body in (("steps", {"process_id": p, "name": "X", "effort": 9}), ("activities", {"step_id": s, "name": "X", "actor_after": "robot"}),
                            ("steps", {"process_id": 9999, "name": "X"}), ("processes", {"name": "  "})):
            answer = self.call("POST", "/" + table, body, expect=400)
            self.assertIn("Correctif", answer["error"], (table, body))

    def test_an_ai_tool_in_use_needs_its_data_rule(self):
        self.tree()
        t = self.add("tools", name="Assistant de code", kind="assistant", status="pilot")
        advice = json.dumps(self.model()["advice"], ensure_ascii=False)
        self.assertIn("O-1 : quelles données peut-on lui donner", advice)
        self.call("PATCH", "/tools/{}".format(t), {"data_rule": "Code public seulement."})
        self.assertNotIn("quelles données peut-on lui donner", json.dumps(self.model()["advice"], ensure_ascii=False))

    def test_archive_and_restore_never_lose_anything(self):
        p, s, a = self.tree()
        self.call("POST", "/processes/{}/archive".format(p))
        self.assertEqual([len(self.model()[k]) for k in ("processes", "steps", "activities")], [0, 0, 0])
        self.assertTrue(json.dumps(self.call("GET", "/archives"), ensure_ascii=False).count("P-1"))
        self.call("POST", "/processes/{}/restore".format(p))
        m = self.model()
        self.assertEqual([m["processes"][0]["id"], m["steps"][0]["id"], m["activities"][0]["id"]], [p, s, a])

    def test_duplicate_gives_a_framework_without_the_measures(self):
        p, _s, a = self.tree()
        self.call("PATCH", "/activities/{}".format(a), {"hours_measured": 6})
        self.call("POST", "/processes/{}/duplicate".format(p))
        m = self.model()
        self.assertEqual([len(m[k]) for k in ("processes", "steps", "activities")], [2, 2, 2])
        copy = next(x for x in m["activities"] if x["id"] != a)
        self.assertEqual((copy["hours_before"], copy["hours_after"], copy["hours_measured"]), (20, 5, None))

    def test_exports(self):
        p, s, a = self.tree()
        self.high_risk(s, p)
        self.add("fmea", activity_id=a, failure_mode="Un cas limite manque", severity=9, occurrence=5, detection=6)
        self.add("gains", title="Une étude de plus", kind="client_revenue", amount=1000, confidence=50)
        self.add("gains", title="=1+1", kind="client_revenue")
        for what in ("compare", "branches", "priorities", "gains", "risks", "fmea"):
            status, text = self.admin("GET", "{}/export/{}.csv".format(self.base, what))
            self.assertEqual(status, 200, what)
            rows = list(csv.reader(io.StringIO(text), delimiter=";"))
            self.assertGreaterEqual(len(rows), 2, what)
            cells = [cell for row in rows for cell in row]
            self.assertNotIn("'", cells, what)  # 0.6.0: a text that nobody wrote is an empty cell, not a lone apostrophe
            self.assertEqual("'=1+1" in cells, what == "gains")  # a text never becomes a formula


class NextThingToDoTest(HeadframeCase):
    def advice(self, page):
        return [a["text"] for a in self.model()["advice"] if a["page"] == page]

    def test_where_to_start_until_a_wave_says_it(self):
        p, s, _a = self.tree()
        self.call("PATCH", "/steps/{}".format(s), {"customer_effect": 2})
        self.assertIn("E-1 : commencez par cette étape. C'est elle qui rapporte le plus pour l'effort demandé.", self.advice("priorities"))
        q = self.add("processes", name="Livrer une version", area="Développement de software")
        self.add("steps", process_id=q, name="Compiler", effort=5, customer_effect=1)
        self.assertIn("Commencez par la fonction qui rapporte le plus pour l'effort demandé · Validation et essais", self.advice("priorities"))
        self.call("PUT", "/steps/{}/wave".format(s), {"wave_id": self.add("waves", name="Vague 1")})
        self.assertFalse([t for t in self.advice("priorities") if "ommencez par" in t])

    def test_a_high_risk_says_what_it_misses(self):
        p, s, _a = self.tree()
        r = self.high_risk(s, p)
        self.assertLessEqual({"R-1 : il manque l'action.", "R-1 : il manque la personne responsable."}, set(self.advice("risks")))
        self.call("PATCH", "/risks/{}".format(r), {"action": "Relire un cas sur dix"})
        self.assertEqual([t for t in self.advice("risks") if "il manque" in t], ["R-1 : il manque la personne responsable."])

    def test_the_steps_to_time_are_named_once(self):
        p, s, _a = self.tree()
        s2 = self.add("steps", process_id=p, name="Signer")
        for step in (s, s2):
            self.call("PUT", "/steps/{}/wave".format(step), {"wave_id": self.add("waves", name="Vague")})
        self.assertEqual([t for t in self.advice("rollout") if "chronométrez" in t], ["E-1, E-2 : chronométrez avant de changer. Après, il sera trop tard."])


class WaveTest(HeadframeCase):
    def test_one_wave_at_a_time(self):
        p, s, _a = self.tree()
        s2 = self.add("steps", process_id=p, name="Signer le rapport", effort=1)
        first, second = self.add("waves", name="Vague 1"), self.add("waves", name="Vague 2")
        self.assertIn("aucune étape", self.call("PUT", "/waves/{}/status".format(first), {"status": "active"}, expect=409)["error"])
        self.call("PUT", "/steps/{}/wave".format(s), {"wave_id": first})
        self.call("PUT", "/steps/{}/wave".format(s2), {"wave_id": second})
        self.call("PUT", "/waves/{}/status".format(first), {"status": "active"})
        self.assertIn("une seule à la fois", self.call("PUT", "/waves/{}/status".format(second), {"status": "active"}, expect=409)["error"])
        self.call("PUT", "/waves/{}/status".format(first), {"status": "done"})
        self.call("PUT", "/waves/{}/status".format(second), {"status": "active"})
        self.assertIn("terminée", self.call("PUT", "/steps/{}/wave".format(s2), {"wave_id": first}, expect=409)["error"])

    def test_a_step_stays_in_its_finished_wave(self):
        """It left in one click, and nothing could put it back."""
        _p, s, _a = self.tree()
        first, second = self.add("waves", name="Vague 1"), self.add("waves", name="Vague 2")
        place = lambda wave, expect=200: self.call("PUT", "/steps/{}/wave".format(s), {"wave_id": wave}, expect=expect)
        place(first), place(None), place(first)  # planned: it comes and goes
        for status in ("active", "done"):
            self.call("PUT", "/waves/{}/status".format(first), {"status": status})
        for wave in (None, second):
            self.assertIn("Correctif", place(wave, 409)["error"])
        m = self.model()
        self.assertEqual((m["steps"][0]["wave_id"], m["rollout"]["steps"][0]["checks"]["wave"]["state"]), (first, "ok"))

    def test_a_wave_waits_for_the_proof_or_a_written_reason(self):
        p, s, _a = self.tree()
        self.high_risk(s, p)
        w = self.add("waves", name="Vague 1")
        self.call("PUT", "/steps/{}/wave".format(s), {"wave_id": w})
        self.call("PUT", "/waves/{}/status".format(w), {"status": "active"})
        path = "/waves/{}/status".format(w)
        self.assertIn("R-1", self.call("PUT", path, {"status": "done"}, expect=409)["error"])
        self.call("PUT", path, {"status": "done", "note": "trop court"}, expect=409)
        self.call("PUT", path, {"status": "done", "note": "Le client accepte le risque jusqu'en mars."})
        self.assertEqual(self.model()["waves"][0]["closing_note"], "Le client accepte le risque jusqu'en mars.")

    def test_suggest_takes_the_best_steps_of_one_function(self):
        self.assertIn("Correctif", self.call("POST", "/waves/suggest", {}, expect=409)["error"])
        p, s, _a = self.tree(effort=1)
        other = self.add("processes", name="Répondre à un client", area="Livraison et support client", runs_per_year=1)
        self.add("steps", process_id=other, name="Écrire la réponse", effort=5)
        self.add("steps", process_id=p, name="Sans effort")
        answer = self.call("POST", "/waves/suggest", {})
        self.assertEqual(answer["placed"], ["E-1"])
        self.assertEqual(next(x for x in self.model()["steps"] if x["id"] == s)["wave_id"], answer["created"])

    def test_a_step_already_in_a_wave_does_not_choose_the_next_function(self):
        """0.2.1: a function stayed « first » for steps that a planned wave held already, and the button then took the others."""
        p, _s, _a = self.tree(effort=1)
        other = self.add("processes", name="Répondre à un client", area="Livraison et support client", runs_per_year=1)
        self.add("steps", process_id=other, name="Écrire la réponse", effort=3, customer_effect=2)
        self.add("steps", process_id=p, name="Écrire l'annexe", effort=5, customer_effect=1)
        order = lambda: [(a["area"], len(a["steps"])) for a in self.model()["areas"]]
        self.assertEqual(order(), [("Validation et essais", 2), ("Livraison et support client", 1)])
        self.assertEqual(self.call("POST", "/waves/suggest", {"area": "Validation et essais"})["placed"], ["E-1", "E-3"])
        self.assertEqual(order(), [("Livraison et support client", 1)])
        self.assertEqual(self.call("POST", "/waves/suggest", {})["placed"], ["E-2"])
        self.assertEqual(order(), [])


class ProofTest(HeadframeCase):
    def verdict(self, test_id, verdict):
        status, answer = self.admin("POST", "/api/testing/plans", {"project_id": self.pid, "title": "Essais de la vague", "test_ids": [test_id]})
        self.assertEqual(status, 200, answer)
        plan = answer["plan"]["id"]
        status, answer = self.admin("POST", "/api/testing/plans/{}/status".format(plan), {"status": "sent"})
        self.assertEqual(status, 200, answer)
        status, answer = self.admin("POST", "/api/testing/plans/{}/bundles".format(plan), {"proto": "Vague 1", "results": {test_id: {"result": verdict}}})
        self.assertEqual(status, 200, answer)

    def test_the_word_on_the_screen_is_the_rule(self):
        """D-F-014: a risk shown « Élevé » or « Critique » needs a passed test; « Moyen » does not."""
        for probability, impact in ((3, 3), (2, 5), (4, 5)):
            self.add("risks", title="Risque {}x{}".format(probability, impact), probability=probability, impact=impact)
        self.assertEqual([(r["score"], r["high"]) for r in self.model()["risks"]], [(9, False), (10, True), (20, True)])

    def test_a_done_action_is_not_a_proof(self):
        p, s, _a = self.tree()
        r = self.high_risk(s, p)
        self.call("PATCH", "/risks/{}".format(r), {"action": "Refaire un cas sur dix", "action_status": "done"})
        risk = self.model()["risks"][0]
        self.assertEqual((risk["control"], self.model()["totals"]["open_high_risks"]), ("none", 1))

    def test_a_test_created_from_the_risk_is_linked_to_it(self):
        p, s, _a = self.tree()
        r = self.high_risk(s, p)
        self.assertIn("Correctif", self.call("POST", "/risks/{}/tests".format(r), {"title": "Vérifier"}, expect=400)["error"])
        self.call("POST", "/risks/{}/tests".format(r), {"title": "Vérifier que l'agent ne se trompe pas", "acceptance": "0 erreur sur 20 cas"})
        risk = self.model()["risks"][0]
        self.assertEqual((risk["control"], len(risk["tests"])), ("todo", 1))
        self.assertTrue(risk["tests"][0]["test_id"].startswith("TST-PRO-"))

    def test_an_unknown_test_is_refused(self):
        p, s, _a = self.tree()
        r = self.high_risk(s, p)
        self.assertIn("TST-XXX-99", self.call("PUT", "/risks/{}/tests".format(r), {"tests": ["TST-XXX-99"]}, expect=400)["error"])


class RightsTest(HeadframeCase):
    def test_a_reader_reads_and_a_stranger_sees_nothing(self):
        self.tree()
        people = {}
        for name in ("lecteur", "etranger"):
            name = "{}{}".format(name, self.pid)
            status, answer = self.admin("POST", "/api/admin/users", {"username": name, "display_name": name})
            self.assertEqual(status, 200, answer)
            user = answer["user"]["id"]
            if name.startswith("lecteur"):
                self.assertEqual(self.admin("PUT", "/api/admin/projects/{}/members/{}".format(self.pid, user), {"role": "reader"})[0], 200)
            people[name[:7]] = client = Client(self.port)
            self.assertEqual(client.login(name, answer.get("temp_password") or "admin"), 200)
            client("POST", "/api/me/password", {"old_password": answer.get("temp_password") or "admin", "new_password": PASSWORD})
        reader, stranger = people["lecteur"], people["etrange"]
        self.assertEqual(reader("GET", self.base)[0], 200)
        self.assertEqual(reader("POST", self.base + "/processes", {"name": "Non"})[0], 403)
        self.assertIn(stranger("GET", self.base)[0], (403, 404))


class RoundTripTest(HeadframeCase):
    def export(self):
        return self.call("GET", "/rt/export")

    def send(self, doc, mode="preview", **more):
        return self.call("POST", "/rt/import", dict(more, file=json.dumps(doc, ensure_ascii=False), mode=mode))

    def test_nothing_changes_when_nothing_changed(self):
        p, s, _a = self.tree()
        self.high_risk(s, p)
        counts = self.send(self.export())["counts"]
        self.assertEqual({k: v for k, v in counts.items() if v}, {"same": 5})  # the four artefacts, and the settings

    def test_new_changed_removed_refused(self):
        p, s, _a = self.tree()
        self.high_risk(s, p)
        doc = self.export()
        doc["steps"][0]["name"] = "Rejouer tous les cas"
        doc["steps"].append({"code": "+S", "process": "P-1", "name": "Signer le rapport"})
        doc["activities"] = [{"step": "+S", "name": "Relire", "actor_before": "human", "hours_before": 2}]
        doc["risks"].append({"title": "Hors échelle", "step": "E-1", "probability": 9, "impact": 1})
        counts = self.send(doc)["counts"]
        self.assertEqual((counts["new"], counts["update"], counts["remove"], counts["refused"]), (2, 1, 1, 1))
        self.assertEqual(len(self.model()["steps"]), 1)  # a preview writes nothing
        self.assertEqual(self.model()["activities"][0]["name"], "Comparer les courbes")
        gone = [e["id"] for e in self.send(doc)["entries"] if e["kind"] == "remove"]  # nothing kept of the section: ticked by the person
        applied = self.send(doc, "apply", confirm=gone)
        self.assertEqual(applied["applied"], {"new": 2, "update": 1, "remove": 1})
        self.assertTrue(applied["backup"])
        m = self.model()
        self.assertEqual([x["name"] for x in m["steps"]], ["Rejouer tous les cas", "Signer le rapport"])
        self.assertEqual([(x["name"], x["step_id"]) for x in m["activities"]], [("Relire", m["steps"][1]["id"])])

    def test_unticked_lines_stay_out(self):
        self.tree()
        doc = self.export()
        doc["processes"].append({"code": "+P", "name": "Répondre à un client", "area": "Livraison et support client"})
        line = next(e for e in self.send(doc)["entries"] if e["kind"] == "new")
        self.assertIn("Rien à appliquer", self.call("POST", "/rt/import", {"file": json.dumps(doc), "mode": "apply", "skip": [line["id"]]}, expect=400)["error"])
        self.assertEqual(len(self.model()["processes"]), 1)

    def test_an_answer_around_the_json_is_read(self):
        self.tree()
        text = "Voici ma réponse :\n\n```json\n{}\n```\n\nJ'ai tout gardé.".format(json.dumps(self.export()))
        self.assertEqual(self.call("POST", "/rt/import", {"file": text})["counts"]["same"], 4)
        self.assertIn("Correctif", self.call("POST", "/rt/import", {"file": "désolé, je ne peux pas"}, expect=400)["error"])

    def test_the_prompt_carries_the_rules_and_the_data(self):
        self.tree()
        for mode in ("interview", "review", "workshop"):
            prompt = self.call("GET", "/rt/prompt?sections=processes,steps&mode=" + mode)["prompt"]
            self.assertIn("Vérifier un solveur", prompt)
            self.assertIn("```json", prompt)

    def test_previews_at_the_same_moment_wait_their_turn(self):
        """Seen in the browser: two readings of the same answer at once, and the second one was refused line by line."""
        self.add("processes", name="Livrer")
        doc = {"processes": [{"code": "+P{}".format(i), "name": "Processus {}".format(i)} for i in range(25)]}
        with ThreadPoolExecutor(6) as pool:
            answers = list(pool.map(lambda _i: self.call("POST", "/rt/import", {"file": json.dumps(doc), "mode": "preview"}), range(12)))
        self.assertEqual([a["counts"]["refused"] for a in answers], [0] * 12)
        self.assertEqual([a["counts"]["new"] for a in answers], [25] * 12)

    def test_a_framework_from_another_space_arrives_as_new(self):
        p, s, a = self.tree()
        self.call("PATCH", "/activities/{}".format(a), {"hours_measured": 6})
        self.high_risk(s, p)
        self.add("pulses", audience="employees", phase="before", date="2026-01-05", score=6, responses=8)
        doc = self.export()
        self.setUp()  # another Space, which already has a process of its own
        self.tree()
        preview = self.send(doc)
        self.assertEqual({k: v for k, v in preview["counts"].items() if v}, {"new": 4})
        self.assertIn("mesurées", preview["warnings"][0])
        self.assertIn("P-1 « Vérifier un solveur »", " ".join(preview["warnings"]))  # the same name stands here: said, never overwritten
        self.send(doc, "apply")
        m = self.model()
        self.assertEqual([x["code"] for x in m["processes"]], ["P-1", "P-2"])
        self.assertEqual([x["hours_measured"] for x in m["activities"]], [None, None])
        self.assertEqual((len(m["pulses"]), m["risks"][0]["step_id"]), (0, m["steps"][1]["id"]))


class TestBaseTest(HeadframeCase):
    def test_a_test_new_in_the_catalogue_reaches_a_space_that_has_its_base(self):
        """0.3.0 (D-F-028): the guide asks for TST-PRO-14, and a Space of 0.2.1 did not have it."""
        from core import db, startup
        from core.config import load_config
        p, s, _a = self.tree()
        risk = self.high_risk(s, p)
        codes = lambda: {t["test_id"] for t in self.call("GET", "/tests")["tests"]}
        full = codes()
        with db.connect() as conn:  # the base of a Space made before the test existed; another test put aside by the team
            conn.execute("DELETE FROM testing_tests WHERE project_id = ? AND test_id = 'TST-PRO-14'", (self.pid,))
            conn.execute("UPDATE testing_tests SET status = 'Obsolete' WHERE project_id = ? AND test_id = 'TST-PRO-13'", (self.pid,))
        self.assertIn("introuvable", self.call("PUT", "/risks/{}/tests".format(risk), {"tests": ["TST-PRO-14"]}, expect=400)["error"])
        startup.run(self.data, load_config(self.data))
        self.assertEqual(codes(), full - {"TST-PRO-13"})
        self.call("PUT", "/risks/{}/tests".format(risk), {"tests": ["TST-PRO-14"]})
        empty = self.space("VIDE")
        startup.run(self.data, load_config(self.data))
        with db.connect() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM testing_tests WHERE project_id = ?", (empty,)).fetchone()[0], 0)  # no base before it is needed


class DemoTest(ServerCase):
    def test_the_demo_is_complete_and_leaves_nothing_broken(self):
        status, m = self.admin("GET", "/api/headframe/p/1")
        self.assertEqual(status, 200)
        for key in ("processes", "steps", "activities", "tools", "waves", "pilots", "gains", "pulses", "risks", "fmea"):
            self.assertTrue(m[key], key)
        self.assertEqual({r["control"] for r in m["risks"]} >= {"passed"}, True)
        self.assertGreater(m["totals"]["hours_year"], 0)
        self.assertEqual(m["waves"][0]["status"], "active")
