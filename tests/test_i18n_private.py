"""« Anglais du contenu » and the Paquet IA never hand over what the screens refuse (core/i18n_private.py, AIP-1)."""
import io
import json
import unittest
import zipfile

from core import backup, db, i18n_private, space_i18n
from tests.server import ServerCase

# Every table of a Space whose texts any reader of the Space may see. A new table: add it here, or to core/i18n_private.py.
SHOWN = set("""
    agile_change_items agile_changes agile_comments agile_history agile_issue_labels agile_issue_types agile_issues
    agile_labels agile_links agile_requirements agile_settings agile_sprints agile_statuses agile_transitions agile_versions
    agile_workflows codex_refs diamond_characteristics diamond_class_customers diamond_class_decisions
    diamond_class_settings diamond_company_parts diamond_competencies diamond_competency_columns diamond_competency_ratings
    diamond_competency_staff diamond_concept_functions diamond_concept_sheets diamond_concepts diamond_cost_nre
    diamond_cost_parts diamond_cost_settings diamond_dfmea diamond_flows diamond_functions diamond_part_functions
    diamond_part_pns diamond_parts diamond_ports diamond_positions diamond_pugh_fcriteria diamond_pugh_fscores
    diamond_pugh_option_sheets diamond_pugh_scope diamond_review_flags diamond_risks diamond_story_scenes diamond_waves
    dynamite_comments dynamite_pages dynamite_versions exploration_costs exploration_counters exploration_people
    exploration_plans exploration_tasks goldmine_pugh goldmine_pugh_concepts goldmine_pugh_criteria goldmine_pugh_scores
    goldmine_qa goldmine_qa_events headframe_activities headframe_activity_tools headframe_answers
    headframe_challenges headframe_criteria headframe_facts headframe_fmea headframe_functions headframe_gains
    headframe_options headframe_pilots headframe_processes headframe_pulses headframe_risk_tests headframe_risks
    headframe_settings headframe_steps headframe_tools headframe_trainings headframe_waves projects
    testing_bench_cases testing_bench_models testing_bench_tries testing_bundles testing_evidence testing_history testing_lists testing_measures testing_plans testing_results
    testing_samples testing_tests timesheet_budget_lines timesheet_budget_sets timesheet_projects tools_idea_links
    tools_idea_stars tools_idea_votes tools_ideas tools_ideation tools_ideation_people tools_kt tools_kt_alts
    tools_kt_criteria tools_kt_risks tools_kt_scores training_topics
""".split())


class PrivateTextsCase(ServerCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pid = cls.space("PRI")
        cls.people = {name: cls.person(name, {cls.pid: role}) for name, role in (("redac", "editor"), ("lectrice", "reader"))}
        base = "/api/diamond/p/%d" % cls.pid
        line = cls.admin("POST", base + "/process/lines", {"name": "Ligne", "description": "SECRET LIGNE au sous-traitant"})[1]["created"]
        op = cls.admin("POST", base + "/process/lines/%d/ops" % line, {"name": "Collage", "equipment": "SECRET OP presse maison"})[1]["created"]
        cls.admin("POST", base + "/pfmea/rows", {"operation_id": op, "failure_mode": "SECRET PFMEA mal dosée", "effect": "Fuite", "cause": "Buse"})
        with db.connect() as conn:
            now = db.utc_now()
            tid = conn.execute("INSERT INTO training_topics (project_id, title, quiz_md, created_at, updated_at) VALUES "
                               "(?, 'Relire avant envoi', 'SECRET CORRIGÉ [x] six bars', ?, ?)", (cls.pid, now, now)).lastrowid
            conn.execute("INSERT INTO training_items (topic_id, user_id, year, note, manager_eval, created_at, updated_at) VALUES "
                         "(?, ?, 2026, 'SECRET NOTE de la personne', 'SECRET ÉVALUATION du gestionnaire', ?, ?)",
                         (tid, cls.people["redac"].uid, now, now))

    def package(self, client):
        request = client.opener.open(client.base + "/api/aipack/PRI/export.zip?sections=tests&pages=&files=0&en=all")
        with request, zipfile.ZipFile(io.BytesIO(request.read())) as z:
            return json.loads(z.read("data/a_traduire_EN.json")), json.loads(z.read("data/traductions_EN.json"))

    def test_the_package_gives_only_what_the_person_can_open(self):
        for name, client in list(self.people.items()) + [("admin", self.admin)]:
            texts = self.package(client)[0]
            secret = [t for t in texts if "SECRET" in t]
            self.assertTrue("Espace d'essai" in texts)
            if name == "admin":  # may open « Procédés », never another person's plan
                self.assertTrue(secret and all(any(w in t for w in ("LIGNE", "OP", "PFMEA")) and "CORRIGÉ" not in t for t in secret), secret)
            else:
                self.assertEqual(secret, [], name)
        status, answer = self.people["redac"]("GET", "/api/projects/%d/i18n/texts" % self.pid)
        self.assertEqual((status, [t for t in answer["texts"] if "SECRET" in t]), (200, []))

    def test_a_translated_private_text_stays_private(self):
        pairs = {"SECRET PFMEA mal dosée": "SECRET wrong dose", "Relire avant envoi": "Read again before sending"}
        self.assertEqual(self.admin("PUT", "/api/projects/%d/i18n" % self.pid, {"pairs": pairs})[0], 200)
        reader = self.people["lectrice"]
        for path in ("/api/i18n/spaces", "/api/projects/%d/i18n" % self.pid, "/api/projects/%d/i18n.json" % self.pid):
            status, answer = reader("GET", path)
            self.assertEqual(status, 200)
            self.assertNotIn("SECRET", json.dumps(answer), path)
            self.assertIn("Read again", json.dumps(answer), path)
            self.assertIn("SECRET", json.dumps(self.admin("GET", path)[1]), path)
        self.assertEqual([k for k in self.package(reader)[1] if "SECRET" in k], [])
        with db.connect() as conn:  # the private line is written again: its old text stays private
            conn.execute("UPDATE diamond_pfmea SET failure_mode = 'Autre texte' WHERE failure_mode LIKE 'SECRET PFMEA%'")
        try:
            for path in ("/api/i18n/spaces", "/api/projects/%d/i18n" % self.pid):
                self.assertNotIn("SECRET", json.dumps(reader("GET", path)[1]), path)
                self.assertIn("SECRET", json.dumps(self.admin("GET", path)[1]), path)
        finally:
            with db.connect() as conn:
                conn.execute("UPDATE diamond_pfmea SET failure_mode = 'SECRET PFMEA mal dosée' WHERE failure_mode = 'Autre texte'")

    def test_every_table_of_a_space_has_been_looked_at(self):
        with db.connect() as conn:
            info, reached = backup._tables(conn), {"projects"}
        for _ in info:
            reached |= {t for t, meta in info.items() if any(parent in reached for _c, parent, _p in meta["fks"])}
        found = {t for t in reached if not space_i18n.SKIP_TABLE.match(t)}
        self.assertEqual(found - SHOWN - i18n_private.NEVER - i18n_private.PROCESS, set())


if __name__ == "__main__":
    unittest.main()
