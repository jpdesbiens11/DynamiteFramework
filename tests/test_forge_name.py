"""0.5.0 (D-F-034): Headframe is called Forge. Its key stays « headframe »; what a person reads changes, and what was written before still works:
the addresses, the [[…]] references, and the texts that an earlier version stored (they take the new name once, a person's words never)."""
import json
import subprocess
import unittest
from pathlib import Path

from core import address, db, modules, startup
from core.config import load_config
from tests.server import ServerCase

BASE_DIR = Path(__file__).resolve().parent.parent
OWN = {"core/address.py", "static/js/api.js"}  # the two tables: the only places that know the former name


class OneNameTest(unittest.TestCase):
    def test_the_browser_and_the_server_hold_the_same_table(self):
        run = subprocess.run(["node", str(BASE_DIR / "tests/js/forge_address.js")], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr[-1500:])
        self.assertEqual(json.loads(run.stdout), address.ADDRESS)

    def test_the_former_name_is_nowhere_else(self):
        found = []
        for folder, kinds in (("static", (".js", ".json", ".html", ".css", ".svg")), ("core", (".py",)), ("modules", (".py",)), ("tools", (".py",)), (".", (".py", ".bat"))):
            for path in (BASE_DIR / folder).glob("*" if folder == "." else "**/*"):
                name = path.relative_to(BASE_DIR).as_posix()
                if path.suffix in kinds and name not in OWN and ("Headframe" in path.read_text("utf-8") or "#/headframe" in path.read_text("utf-8")):
                    found.append(name)
        self.assertEqual(found, [])

    def test_the_module_says_its_name(self):
        entry = next(m for m in modules.MODULE_MANIFEST if m["key"] == "headframe")
        self.assertEqual((entry["label"], address.address_of("headframe"), address.key_of("forge"), address.key_of("agile")), ("Forge", "forge", "headframe", "agile"))
        english = {k: v for n in range(1, 8) for k, v in json.loads((BASE_DIR / "static/i18n/en_{}.json".format(n)).read_text("utf-8")).items()}
        self.assertEqual([k for k in english if "Forge" in k and "Forge" not in english[k]], [])  # the name is the same in both languages

    def test_a_text_as_it_was_written_before(self):
        for now, before in (("Forge → Stratégie", "Headframe → Stratégie"), ("#/forge/DEMO/overview", "#/headframe/DEMO/overview"), ("(#/help/forge)", "(#/help/headframe)"),
                            ("Dynamite et Diamond, #/diamond/DEMO", "Dynamite et Diamond, #/diamond/DEMO")):
            self.assertEqual(address.former(now), before)


class ReferenceTest(ServerCase):
    def test_a_reference_opens_the_new_address_by_both_names(self):
        def hit(query):
            status, answer = self.admin("GET", "/api/xref?space=DEMO&" + query)
            self.assertEqual(status, 200, answer)
            return answer["href"]
        self.assertEqual({hit(q) for q in ("code=R-1", "code=forge:R-1", "code=headframe:R-1", "code=headframe:R-1&from=diamond", "code=forge:R-1&from=diamond",
                                           "code=R-1&from=forge", "code=R-1&from=headframe")}, {"#/forge/DEMO/risks"})
        self.assertEqual({hit(q) for q in ("code=diamond:R-1", "code=R-1&from=diamond", "code=diamond:R-1&from=diamond")}, {"#/diamond/DEMO/prisk"})


def as_before(conn):
    """The whole database as 0.4.0 left it: every text column says the former name again."""
    for (table,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '%_fts%'").fetchall():
        for column in [r[1] for r in conn.execute('PRAGMA table_info("{}")'.format(table)) if r[2].upper().startswith("TEXT")]:
            for row in conn.execute('SELECT rowid, "{0}" FROM "{1}" WHERE instr("{0}", \'Forge\') OR instr("{0}", \'#/forge\') OR instr("{0}", \'#/help/forge\')'.format(
                    column, table)).fetchall():
                conn.execute('UPDATE "{}" SET "{}" = ? WHERE rowid = ?'.format(table, column), (address.former(row[1]), row[0]))
    conn.execute("UPDATE app_settings SET value = 'F0.4.0' WHERE key = 'training_default_quizzes'")


class StoredTextsTest(ServerCase):
    SHOWN = (("projects", "description"), ("exploration_tasks", "title"), ("agile_issues", "title"), ("agile_issues", "description"), ("dynamite_pages", "title"),
             ("training_topics", "title"), ("training_topics", "content"), ("training_topics", "reference"), ("training_topics", "ref_label"), ("training_topics", "quiz_md"))

    def left(self, conn):
        """[(where, text)] a person still reads under the former name."""
        out = [(table + "." + column, row[0]) for table, column in self.SHOWN
               for row in conn.execute("SELECT {0} FROM {1} WHERE instr({0}, 'Headframe') OR instr({0}, '#/headframe') OR instr({0}, '#/help/headframe')".format(column, table))]
        return out + [("page", row[0]) for row in conn.execute(
            "SELECT p.title FROM dynamite_pages p JOIN dynamite_versions v ON v.page_id = p.id AND v.version = p.current_version "
            "WHERE instr(v.body, 'Headframe') OR instr(v.body, '#/headframe')")]

    def test_a_default_text_takes_the_name_and_a_person_s_words_stay(self):
        cfg = load_config(self.data)
        with db.connect() as conn:
            self.assertEqual(self.left(conn), [])
            counts = {t: conn.execute("SELECT COUNT(*) FROM " + t).fetchone()[0] for t in ("dynamite_pages", "agile_issues", "training_topics", "exploration_tasks")}
            as_before(conn)
            self.assertGreater(len({where for where, _text in self.left(conn)}), 8)
        startup.run(self.data, cfg)
        with db.connect() as conn:
            self.assertEqual(self.left(conn), [])
            self.assertEqual(counts, {t: conn.execute("SELECT COUNT(*) FROM " + t).fetchone()[0] for t in counts})  # renamed, never doubled
            as_before(conn)  # once more, with a person's words this time
            own = {"training_topics": ("title", "code = 'HF-02'", "Headframe vu par notre équipe"), "exploration_tasks": ("title", "code = 'S2'", "Semaine de Headframe, à nous"),
                   "projects": ("description", "key = 'DEMO'", "Notre bac à sable : Headframe et Diamond")}
            for table, (column, where, text) in own.items():
                self.assertEqual(conn.execute("UPDATE {} SET {} = ? WHERE {}".format(table, column, where), (text,)).rowcount, 1)
        docs = self.admin("GET", "/api/help/headlamp")[1]
        url = "/api/dynamite/p/{}/pages/{}".format(docs["project"]["id"], next(m["page"] for m in docs["docs"]["modules"] if m["key"] == "headframe"))
        page = self.admin("GET", url)[1]["page"]
        self.assertEqual(page["title"], "Module — Headframe")
        body = {"type": "doc", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "Nos notes sur Headframe, [[headframe:R-1]]"}]}]}
        self.assertEqual(self.admin("PUT", url, {"title": page["title"], "body": body, "base_version": page["version"], "note": "Mes notes"})[0], 200)
        startup.run(self.data, cfg)
        with db.connect() as conn:
            left = sorted(self.left(conn))
        self.assertEqual(left, sorted([("page", "Module — Headframe"), ("dynamite_pages.title", "Module — Headframe")]
                                      + [("{}.{}".format(t, column), text) for t, (column, _where, text) in own.items()]))
        shown = self.admin("GET", "/api/help/headlamp")[1]["docs"]["modules"]
        self.assertTrue(all(m["page"] for m in shown))  # the page a person wrote in is still the page of the module


if __name__ == "__main__":
    unittest.main()
