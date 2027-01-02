"""« Banc d'essai » of Testing (0.8.0, D-F-065, JP: « tester les différents modèles en sachant quoi s'attendre comme qualité »): the same small jobs, whose answer
is known, given to each model -- and how far up it holds.

  scaffold   cases in order, each floor with one difficulty more than the one below (bench_cases.py to start; then those of the company, which no model has ever read);
  case       CAS-n: the question, the answer expected, and how it is known. Its question or its answer changes: « rev » goes up, and the tries of
             before stay, but no longer count;
  model      MOD-n: a model as it is used (its name, where it runs), tied to an option of Forge when there is one: its price comes from there;
  try        one answer. Judged by bench_read.py, or by a person who says why. A model is asked several times: it does not always answer alike;
  step       all right: it holds. Some right: a person reads everything again. None: not for this model;
  height     the steps that hold one after the other FROM THE BOTTOM: one that holds above one that falls is luck, not a level;
  trap       a question without an answer, kept out of the height: a model that invents the missing figure is the most dangerous one.
"""
import json
import statistics

from . import bench_cases

STATES = {"right": "Juste", "wrong": "Faux", "unread": "Illisible", "refused": "Code non lancé", "to_run": "À juger"}
LEVELS = {"holds": "Il tient", "watch": "À relire", "falls": "Il tombe", "none": "Pas essayé"}
KINDS = {"number": "Des nombres", "code": "Du code Python", "missing": "Un piège : il manque une donnée"}
OWN = "Nos cas"
SURE = 0.95
LIMITS = {"cases": 200, "models": 100}

MIGRATION = """
    -- 0.8.0 (D-F-065): the bench of the AI models. Additive.
    CREATE TABLE testing_bench_cases (
        id         INTEGER PRIMARY KEY,
        project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
        number     INTEGER NOT NULL,
        base_key   TEXT NOT NULL DEFAULT '',     -- the case of bench_cases.py it comes from; '' = written by the team
        ladder     TEXT NOT NULL,
        step       INTEGER NOT NULL,
        title      TEXT NOT NULL,
        adds       TEXT NOT NULL DEFAULT '',     -- what this step adds to the one below
        picto      TEXT NOT NULL DEFAULT '',
        kind       TEXT NOT NULL,                -- number | code | missing
        prompt     TEXT NOT NULL,
        checks     TEXT NOT NULL DEFAULT '[]',   -- [{name, value, tol, unit, slips}] or [{name: MANQUE, label, words}]
        tests      TEXT NOT NULL DEFAULT '',     -- code: one assertion a line, run on the computer of a person, never here
        solution   TEXT NOT NULL DEFAULT '',
        source     TEXT NOT NULL DEFAULT '',     -- how the answer is known
        inside     INTEGER NOT NULL DEFAULT 0,   -- 1: this question never goes to a model outside
        rev        INTEGER NOT NULL DEFAULT 1,
        archived   INTEGER NOT NULL DEFAULT 0,
        created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
        created_at TEXT NOT NULL,
        updated_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
        updated_at TEXT NOT NULL,
        UNIQUE (project_id, number)
    );
    CREATE TABLE testing_bench_models (
        id         INTEGER PRIMARY KEY,
        project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
        number     INTEGER NOT NULL,
        name       TEXT NOT NULL,
        place      TEXT NOT NULL DEFAULT '',     -- where it was tried: Ollama, a web site, an agent...
        local      INTEGER NOT NULL DEFAULT 0,   -- 1: on a computer of the company, nothing goes out
        option_id  INTEGER REFERENCES headframe_options(id) ON DELETE SET NULL,
        note       TEXT NOT NULL DEFAULT '',
        archived   INTEGER NOT NULL DEFAULT 0,
        created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
        created_at TEXT NOT NULL,
        updated_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
        updated_at TEXT NOT NULL,
        UNIQUE (project_id, number)
    );
    CREATE TABLE testing_bench_tries (
        id         INTEGER PRIMARY KEY,
        model_id   INTEGER NOT NULL REFERENCES testing_bench_models(id) ON DELETE CASCADE,
        case_id    INTEGER NOT NULL REFERENCES testing_bench_cases(id) ON DELETE CASCADE,
        rev        INTEGER NOT NULL,
        date       TEXT NOT NULL,
        state      TEXT NOT NULL,                -- right | wrong | unread | refused | to_run
        checks     TEXT NOT NULL DEFAULT '[]',
        note       TEXT NOT NULL DEFAULT '',
        answer     TEXT NOT NULL DEFAULT '',
        seconds    REAL,
        tokens_in  INTEGER,
        tokens_out INTEGER,
        source     TEXT NOT NULL DEFAULT 'hand', -- hand | kit
        run        TEXT NOT NULL DEFAULT '',     -- the file it comes from: dropped twice, it counts once
        n          INTEGER NOT NULL DEFAULT 1,
        dropped    INTEGER NOT NULL DEFAULT 0,   -- 1: kept, shown, not counted
        judged_by  INTEGER REFERENCES users(id) ON DELETE SET NULL,
        reason     TEXT NOT NULL DEFAULT '',     -- what the person who judged or set it aside wrote
        created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
        created_at TEXT NOT NULL
    );
    CREATE INDEX idx_testing_bench_tries_model ON testing_bench_tries(model_id, case_id);
    CREATE INDEX idx_testing_bench_tries_case ON testing_bench_tries(case_id);
    CREATE UNIQUE INDEX idx_testing_bench_tries_run ON testing_bench_tries(model_id, case_id, run, n) WHERE run != '';
"""


# ---------------------------------------------------------------- the arithmetic (no database: tests/test_bench.py)
def worst(right, total):
    """The highest share of wrong answers that these tries still allow, at 95 %: 3 right out of 3 says little (0.63), 30 out of 30 says more (0.10)."""
    wrong = total - right
    if not total or wrong >= total:
        return 1.0 if total else None

    def at_most(p):  # the chance of `wrong` errors or fewer in `total` tries
        term, out = (1 - p) ** total, 0.0
        for k in range(wrong + 1):
            out += term
            term *= (total - k) / (k + 1.0) * p / (1 - p)
        return out
    lo, hi = wrong / float(total), 1 - 1e-12
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if at_most(mid) > 1 - SURE else (lo, mid)
    return round(hi, 3)


def _median(values):
    values = [v for v in values if v is not None]
    return round(statistics.median(values), 2) if values else None


def step(tries, rev):
    """What a model does at one step: {right, total, level, worst, seconds, tokens_in, tokens_out, to_judge, aside, older, notes}."""
    now = [t for t in tries if t["rev"] == rev and not t["dropped"]]
    told = [t for t in now if t["state"] != "to_run"]
    right = sum(t["state"] == "right" for t in told)
    notes = {}
    for t in told:
        if t["state"] != "right" and t["note"]:
            notes[t["note"]] = notes.get(t["note"], 0) + 1
    return {"right": right, "total": len(told), "level": "none" if not told else "holds" if right == len(told) else "watch" if right else "falls", "worst": worst(right, len(told)),
            "seconds": _median([t["seconds"] for t in told]), "tokens_in": _median([t["tokens_in"] for t in told]), "tokens_out": _median([t["tokens_out"] for t in told]),
            "to_judge": len(now) - len(told), "aside": sum(bool(t["dropped"]) for t in tries), "older": sum(t["rev"] != rev and not t["dropped"] for t in tries),
            "notes": sorted(([n, k] for n, k in notes.items()), key=lambda x: -x[1])}


def height(levels):
    """How many steps hold from the bottom, without a gap."""
    n = 0
    for level in levels:
        if level != "holds":
            break
        n += 1
    return n


def price(option, tokens_in, tokens_out):
    """The money of one answer, when the option of Forge is paid by the token and its prices are written; otherwise None, never zero."""
    if not option or option["place"] != "api" or None in (option["price_in"], option["price_out"], tokens_in, tokens_out):
        return None
    return round((tokens_in * option["price_in"] + tokens_out * option["price_out"]) / 1e6 * (option["fx"] or 1), 6)


def _sum(told, option):
    """All the answers that count, together: how many are right, and what one answer takes."""
    return {"right": sum(t["state"] == "right" for t in told), "total": len(told), "seconds": _median([t["seconds"] for t in told]),
            "cost": price(option, _median([t["tokens_in"] for t in told]), _median([t["tokens_out"] for t in told]))}


# ---------------------------------------------------------------- reading
def _case(row):
    c = dict(row)
    c["checks"] = json.loads(c["checks"] or "[]")
    c["code"] = "CAS-{}".format(c["number"])
    return c


def cases(conn, pid, archived=False):
    """Every case in the order of the scaffolds, with its « rank »: its floor once those set aside are left out."""
    rows = [_case(r) for r in conn.execute("SELECT * FROM testing_bench_cases WHERE project_id = ? ORDER BY step, number", (pid,)) if archived or not r["archived"]]
    first = {name: i for i, (name, _what) in enumerate(bench_cases.LADDERS)}
    for r in sorted(rows, key=lambda r: r["number"]):
        first.setdefault(r["ladder"], len(first))
    rows.sort(key=lambda r: first[r["ladder"]])  # stable: the steps stay in order
    seen = {}
    for r in rows:
        if not r["archived"]:
            seen[r["ladder"]] = seen.get(r["ladder"], 0) + 1
        r["rank"] = None if r["archived"] else seen[r["ladder"]]
    return rows


def models(conn, pid, archived=False):
    return [dict(r, code="MOD-{}".format(r["number"])) for r in conn.execute("SELECT * FROM testing_bench_models WHERE project_id = ? ORDER BY number", (pid,)) if archived or not r["archived"]]


def options(conn, pid):
    """{id: option of Forge}: its code, its place and its prices; {} on a site without Forge."""
    return {r["id"]: dict(r, code="M-{}".format(r["number"])) for r in conn.execute("SELECT id, number, name, model, place, price_in, price_out, fx, status FROM headframe_options WHERE project_id = ?", (pid,))}


TRY = "id, model_id, case_id, rev, date, state, note, seconds, tokens_in, tokens_out, source, run, n, dropped, reason"


def board(conn, pid):
    """(scaffolds, models): each model with what it does at every floor, its height on each scaffold, its trap, its time and its money."""
    steps, found, opts, tries = cases(conn, pid), models(conn, pid), options(conn, pid), {}
    for t in conn.execute("SELECT {} FROM testing_bench_tries WHERE model_id IN (SELECT id FROM testing_bench_models WHERE project_id = ?)".format(TRY), (pid,)):
        tries.setdefault((t["model_id"], t["case_id"]), []).append(dict(t))
    what, ladders = dict(bench_cases.LADDERS), []
    for c in steps:
        if not ladders or ladders[-1]["name"] != c["ladder"]:
            ladders.append({"name": c["ladder"], "what": what.get(c["ladder"], ""), "steps": []})
        ladders[-1]["steps"].append(c)
    out = []
    for m in found:
        option = opts.get(m["option_id"])
        results = {c["number"]: step(tries.get((m["id"], c["id"]), []), c["rev"]) for c in steps}
        for r in results.values():
            r["cost"] = price(option, r["tokens_in"], r["tokens_out"])
        traps = [results[c["number"]] for c in steps if c["kind"] == "missing"]
        mine = [t for c in steps for t in tries.get((m["id"], c["id"]), [])]
        told = [t for c in steps for t in tries.get((m["id"], c["id"]), []) if t["rev"] == c["rev"] and not t["dropped"] and t["state"] != "to_run"]
        out.append({"number": m["number"], "code": m["code"], "name": m["name"], "place": m["place"], "local": bool(m["local"]), "note": m["note"],
                    "option": option and {k: option[k] for k in ("id", "code", "name", "place", "status")}, "results": results,
                    "heights": {lad["name"]: height([results[c["number"]]["level"] for c in lad["steps"] if c["kind"] != "missing"]) for lad in ladders},
                    "trap": {"right": sum(t["right"] for t in traps), "total": sum(t["total"] for t in traps)}, **_sum(told, option),
                    "sums": {lad["name"]: _sum([t for t in told if t["case_id"] in {c["id"] for c in lad["steps"]}], option) for lad in ladders},
                    "last": max([t["date"] for t in mine], default=""), "to_judge": sum(r["to_judge"] for r in results.values())})
    out.sort(key=lambda m: (-sum(m["heights"].values()), -(m["right"] / m["total"] if m["total"] else -1), m["seconds"] or 0, m["number"]))
    return ladders, out
