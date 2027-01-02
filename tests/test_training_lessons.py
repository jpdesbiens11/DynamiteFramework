"""The catalogue of Training never reaches the lesson that a Space wrote in Forge."""
import unittest

from core import db
from tests.server import ServerCase


class LessonsCase(ServerCase):
    def lesson(self, pid, title):
        url = "/api/headframe/p/%d/trainings" % pid
        status, answer = self.admin("POST", url, {"title": title})
        self.assertEqual(status, 200, answer)
        self.admin("POST", "%s/%d/topic" % (url, answer["trainings"][-1]["id"]), {"content": "Contenu du Space", "reference": "", "quiz_md": ""})
        with db.connect() as conn:
            return dict(conn.execute("SELECT * FROM training_topics WHERE project_id = ? ORDER BY id DESC LIMIT 1", (pid,)).fetchone())

    def test_the_catalogue_manager_cannot_write_a_lesson_nor_hang_a_topic_on_it(self):
        demo = {p["key"]: p["id"] for p in self.admin("GET", "/api/admin/projects")[1]["projects"]}["DEMO"]
        manager = self.person("chefdemo", {demo: "manager"})
        for pid in (self.space("LES"), demo):  # the lessons of DEMO itself are written in Forge too
            lesson = self.lesson(pid, "Leçon %d" % pid)
            self.assertEqual(manager("PATCH", "/api/training/topics/%d" % lesson["id"], {"title": "Autre", "active": False})[0], 404)
            self.assertEqual(manager("POST", "/api/training/topics", {"title": "Sous-topic", "parent_id": lesson["id"]})[0], 400)
            with db.connect() as conn:
                after = dict(conn.execute("SELECT * FROM training_topics WHERE id = ?", (lesson["id"],)).fetchone())
            self.assertEqual(after, lesson)
        status, made = manager("POST", "/api/training/topics", {"title": "Topic du catalogue"})
        self.assertEqual(status, 200, made)
        self.assertEqual(manager("PATCH", "/api/training/topics/%d" % made["id"], {"title": "Renommé"})[0], 200)
        self.assertEqual(manager("POST", "/api/training/topics", {"title": "Sous-topic", "parent_id": made["id"]})[0], 200)


if __name__ == "__main__":
    unittest.main()
