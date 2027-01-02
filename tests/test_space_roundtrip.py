"""A Space comes back whole: DEMO (every module, Forge first) saved as .zip, deleted, then restored under its own key -- every
table identical, row for row (ids and links aside), and every link kept. A table tied to a Space by something else than a foreign key
would be missed by the backup: the first test says which. « Enregistrer sous… » copies the processes into another Space."""
import json
from unittest import mock

from core import backup, db
from tests.server import ServerCase
from tools.api_client import ApiFailure, Client

HOOKED = {"datum_id", "decision_concept_id", "decision_alt_id"}  # ids renumbered by the modules' on_restore hooks


def fingerprint(key):
    with db.connect() as conn:
        pid = conn.execute("SELECT id FROM projects WHERE key = ?", (key,)).fetchone()[0]
        info, rows = backup.collect(conn, pid)
    out = {}
    for t, rs in rows.items():
        if t == "projects":
            continue
        fks = {col for col, _p, _pc in info[t]["fks"]}
        skip = fks | HOOKED | {"id", "__rowid"}
        out[t] = sorted(json.dumps({k: v for k, v in r.items() if k not in skip}, sort_keys=True, default=str) for r in rs)
        out[t + " (liens)"] = sum(1 for r in rs for col in fks if col != "project_id" and r.get(col) is not None)
    return out


class SpaceRoundTripTest(ServerCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.raw = Client("http://127.0.0.1:{}".format(cls.port))
        cls.raw.login("admin", "admin")

    def test_01_every_table_of_a_space_is_reached(self):
        with db.connect() as conn:
            _info, rows = backup.collect(conn, 1)
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
                                                 "AND sql NOT LIKE 'CREATE VIRTUAL%'")]
            missed = [t for t in tables if t not in rows and t not in backup.SKIP and t != "projects" and "_fts" not in t
                      and conn.execute('SELECT COUNT(*) FROM "{}"'.format(t)).fetchone()[0]]
        self.assertEqual(missed, [], "tables with rows that no Space backup reaches (no foreign key to the Space)")

    def test_02_save_as_copies_the_processes(self):
        answer = self.raw.post("/api/admin/projects/1/copy", {"key": "COPIE", "name": "Copie", "parts": ["headframe"]})
        pid = answer["project"]["id"]
        a, b = (self.raw.get("/api/headframe/p/{}".format(i)) for i in (1, pid))
        for key in ("processes", "steps", "activities", "tools", "risks", "fmea", "options", "trainings"):
            self.assertEqual([x["code"] for x in a[key]], [x["code"] for x in b[key]], key)
        step_name = {x["id"]: x["name"] for x in b["steps"]}
        self.assertEqual([step_name[x["step_id"]] for x in b["activities"]],
                         [next(s["name"] for s in a["steps"] if s["id"] == x["step_id"]) for x in a["activities"]])
        lessons = [[(t["title"], (t["topic"] or {}).get("content"), (t["topic"] or {}).get("questions")) for t in m["trainings"]] for m in (a, b)]
        self.assertTrue(any(content for _title, content, _n in lessons[0]))
        self.assertEqual(*lessons)  # each lesson goes with its training, as a copy of its own
        ids = [{t["topic"]["id"] for t in m["trainings"] if t["topic"]} for m in (a, b)]
        self.assertFalse(ids[0] & ids[1])
        proofs = [[(r["code"], [t["test_id"] for t in r["tests"]]) for r in m["risks"]] for m in (a, b)]
        self.assertTrue(any(tests for _code, tests in proofs[0]))
        self.assertEqual(*proofs)  # a risk keeps the test that proves it

    def test_02b_the_measures_follow_what_they_measure(self):
        answer = self.raw.post("/api/admin/projects/1/copy", {"key": "MESURE", "name": "Copie avec les mesures", "parts": ["headframe", "testing"]})
        a, b = (self.raw.get("/api/headframe/p/{}".format(i)) for i in (1, answer["project"]["id"]))
        self.assertGreater(a["totals"]["proven_year"], 0)
        self.assertEqual(b["totals"]["proven_year"], a["totals"]["proven_year"])
        self.assertEqual([(x["code"], (x["proof"] or {}).get("runs")) for x in b["steps"]], [(x["code"], (x["proof"] or {}).get("runs")) for x in a["steps"]])

    def test_02c_the_bench_follows_too(self):
        """0.8.0 (D-F-065): the questions go with the Test Base; the models and what they answered, when their options of Forge come along."""
        def bench(key):
            board = self.raw.get("/api/testing/bench?space=" + key)
            return board, [(m["code"], m["name"], m["heights"], (m["option"] or {}).get("name"), m["cost"]) for m in board["models"]]
        whole, (here, models) = self.raw.post("/api/admin/projects/1/copy", {"key": "BANCA", "name": "Copie du banc", "parts": ["headframe", "testing"]}), bench("DEMO")
        self.assertEqual(len(models), 3)
        self.assertTrue(any(cost for *_rest, cost in models))
        there, copied = bench("BANCA")
        self.assertEqual(copied, models)
        self.assertEqual(there["ladders"], here["ladders"])
        ids = [{m["option"]["id"] for m in b["models"] if m["option"]} for b in (here, there)]
        self.assertFalse(ids[0] & ids[1])  # the options of the copy, not those of DEMO
        self.raw.post("/api/admin/projects/1/copy", {"key": "BANCB", "name": "Copie des questions", "parts": ["testing"]})
        alone, none = bench("BANCB")
        self.assertEqual(([len(lad["steps"]) for lad in alone["ladders"]], none), ([8, 8], []))
        self.assertTrue(whole["project"]["id"])

    def test_03_backup_delete_restore_is_identical(self):
        before = fingerprint("DEMO")
        totals = self.raw.get("/api/headframe/p/1")["totals"]
        status, _h, data = self.raw.raw_get("/api/admin/projects/1/backup.zip")
        self.assertEqual(status, 200)
        with db.connect() as conn:
            conn.execute("UPDATE projects SET is_archived = 1 WHERE id = 1")
        with self.assertRaises(ApiFailure) as refused:  # DAT-5: DEMO carries the library of the whole platform
            self.raw.post("/api/admin/projects/1/delete", {"confirm_key": "DEMO"})
        self.assertIn("Cacher pour tous", str(refused.exception))
        with mock.patch("modules.help.reference.is_reference", return_value=False):  # the richest Space is the best round trip
            self.raw.post("/api/admin/projects/1/delete", {"confirm_key": "DEMO"})
        done = self.raw.upload("/api/admin/restore", data, "application/zip", "demo.zip")
        self.assertEqual((done["project"]["key"], done["skipped"]), ("DEMO", {}))
        after = fingerprint("DEMO")
        self.assertEqual([t for t in sorted(set(before) | set(after)) if before.get(t) != after.get(t)], [])
        self.assertEqual(self.raw.get("/api/headframe/p/{}".format(done["project"]["id"]))["totals"], totals)
