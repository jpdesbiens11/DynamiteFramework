"""The step tickets of DEMO after a restart (0.7.6): what a person wrote stays, an old text of the guide is brought up to date."""
from core import db, startup
from core.config import load_config
from tests.server import ServerCase


class DemoTickets(ServerCase):
    def test_a_restart_keeps_what_a_person_wrote(self):
        pid = next(p["id"] for p in self.admin("GET", "/api/me")[1]["projects"] if p["key"] == "DEMO")
        issue = "/api/agile/p/{}/issues/".format(pid)
        get = lambda n: (lambda d: d.get("issue", d))(self.admin("GET", issue + str(n))[1])
        count = lambda: len(self.rows(pid))
        before, three, six = count(), get(3), get(6)
        mine = {3: {"description": three["description"] + "\n\nNote de l'équipe : banc 2."}, 4: {"title": "Étape 3 — Spaces et rôles chez nous"},
                5: {"title": "Commencer par la ligne 2"}}
        for n, fields in mine.items():
            self.assertEqual(self.admin("PATCH", issue + str(n), fields)[0], 200)
        number = six["title"].split(" ")[1]
        with db.connect() as conn:  # as an earlier version numbered it
            conn.execute("UPDATE agile_issues SET title = ?, description = ? WHERE project_id = ? AND number = 6",
                         (six["title"].replace("Étape " + number, "Étape 42"), six["description"].replace("chapitre " + number, "chapitre 42"), pid))
            conn.commit()
        cfg = load_config(self.data)
        cfg.update(dev_mode=True, require_initials=False)
        startup.run(self.data, cfg)
        for n, fields in mine.items():
            for name, value in fields.items():
                self.assertEqual(get(n)[name], value)
        self.assertEqual((get(6)["title"], get(6)["description"]), (six["title"], six["description"]))
        self.assertEqual(count(), before)
        # the Help screen still finds the exercise of a step that was renamed
        steps = self.admin("GET", "/api/help/headlamp")[1]
        self.assertTrue(any(t["number"] == 5 and t["status"] for t in steps["by_chapter"].values()), steps.get("by_chapter"))

    def rows(self, pid):
        with db.connect() as conn:
            return conn.execute("SELECT id FROM agile_issues WHERE project_id = ?", (pid,)).fetchall()
