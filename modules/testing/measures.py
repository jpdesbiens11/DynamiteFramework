"""« Mesures » of Testing (0.2.0, D-F-019, JP: « mesurer les gains réels avec la partie Testing »): the same work timed before and after
a change, run by run, and a person who concludes. Forge reads the result: a gain is « prouvé » only from here.

  ME-n    what is measured (the hours of a process, of a step or of an activity, its lead time, a criterion of a pilot, an amount of
          money, the right answers of a model), the test of the Test Base it answers to, how many runs on each side;
  sample  one run: before or after, its date, its value;
  goal    before / after: the CHANGE that was promised (the estimate of Forge); one side only: the value to reach (the amount of a
          gain is already a change, so it is measured on one side);
  figures plain means and ranges. « Passed » when the change reaches `share` % of the promise, or simply goes the right way when
          nothing was promised. Ranges that overlap are said: a few runs do not make a certainty. Hours and delays are always measured on both
          sides: without the « before », nothing is proven;
  close   the verdict counts (Verification, Forge) once a person has concluded; reopening takes it back.
"""
import datetime as dt
import math

from core import audit, db, edits, permissions
from core.errors import ApiError

from . import catalog

# kind: (table of Forge, column, label, unit, better when, default test, runs asked for, before / after or one side, % of the promise)
SHARE = 70  # the figure of TST-PRO-05, a home choice to confirm
KINDS = {"process": ("processes", "process_id", "Heures d'un processus", "h", "down", "TST-PRO-05", 5, 1, SHARE),
         "lead": ("processes", "process_id", "Délai d'un processus", "jours", "down", "TST-PRO-05", 5, 1, SHARE),
         "step": ("steps", "step_id", "Heures d'une étape", "h", "down", "TST-PRO-05", 5, 1, SHARE),
         "activity": ("activities", "activity_id", "Heures d'une activité", "h", "down", "TST-PRO-05", 5, 1, SHARE),
         "criterion": ("criteria", "criterion_id", "Critère d'un projet pilote", "", "down", "", 1, 0, 100),
         "gain": ("gains", "gain_id", "Argent d'un gain, ramené à un an", "", "up", "", 1, 0, SHARE),
         "option": ("options", "option_id", "Bonnes réponses d'un modèle", "%", "up", "TST-PRO-01", 1, 0, 100)}
SIDES = {"before": "Avant", "after": "Après"}
MAX_SAMPLES = 400
TIMED = ("h", "jours")  # the units of Forge: « before » is never optional there, and no run takes less than nothing
SMALLEST = 0.000001  # a promise below this is a slip of the keyboard, and dividing by it says nothing

MIGRATION = """
    -- 0.2.0 (D-F-019): the real gain, run by run. One column per kind of artefact of Forge, so that backups follow the links.
    CREATE TABLE testing_measures (
        id           INTEGER PRIMARY KEY,
        project_id   INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
        number       INTEGER NOT NULL,
        kind         TEXT NOT NULL,
        process_id   INTEGER REFERENCES headframe_processes(id) ON DELETE SET NULL,
        step_id      INTEGER REFERENCES headframe_steps(id) ON DELETE SET NULL,
        activity_id  INTEGER REFERENCES headframe_activities(id) ON DELETE SET NULL,
        criterion_id INTEGER REFERENCES headframe_criteria(id) ON DELETE SET NULL,
        gain_id      INTEGER REFERENCES headframe_gains(id) ON DELETE SET NULL,
        option_id    INTEGER REFERENCES headframe_options(id) ON DELETE SET NULL,
        test_id      TEXT NOT NULL DEFAULT '',
        title        TEXT NOT NULL,
        unit         TEXT NOT NULL DEFAULT '',
        direction    TEXT NOT NULL DEFAULT 'down',
        compare      INTEGER NOT NULL DEFAULT 1,   -- 1: before and after; 0: one side against the goal
        need         INTEGER NOT NULL DEFAULT 5,   -- runs asked for on each side
        goal         REAL,                         -- compare 1: the change promised; compare 0: the value to reach
        share        INTEGER NOT NULL DEFAULT 70,  -- % of the promise that is enough
        notes        TEXT NOT NULL DEFAULT '',
        verdict      TEXT NOT NULL DEFAULT '',     -- '' while open; passed | failed once concluded
        conclusion   TEXT NOT NULL DEFAULT '',
        closed_at    TEXT NOT NULL DEFAULT '',
        closed_by    INTEGER REFERENCES users(id) ON DELETE SET NULL,
        created_by   INTEGER REFERENCES users(id) ON DELETE SET NULL,
        created_at   TEXT NOT NULL,
        updated_at   TEXT NOT NULL,
        UNIQUE (project_id, number)
    );
    CREATE TABLE testing_samples (
        id         INTEGER PRIMARY KEY,
        measure_id INTEGER NOT NULL REFERENCES testing_measures(id) ON DELETE CASCADE,
        side       TEXT NOT NULL,
        date       TEXT NOT NULL,
        value      REAL NOT NULL,
        label      TEXT NOT NULL DEFAULT '',
        created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
        created_at TEXT NOT NULL
    );
    CREATE INDEX idx_testing_samples_measure ON testing_samples(measure_id);
"""


# ---------------------------------------------------------------- the arithmetic (no database: tests/test_testing_measures.py)
def _side(values):
    return {"n": len(values), "mean": round(sum(values) / len(values), 4) if values else None, "low": min(values) if values else None,
            "high": max(values) if values else None}


def _reach(value, goal, up=False):
    """% of the promise, rounded to the side of « not yet »: 69.6 % is not 70 %. None without a promise one can divide by."""
    if not goal or abs(goal) < SMALLEST:
        return None
    share = round(100 * value / goal, 6)
    return math.ceil(share) if up else math.floor(share)


def figures(m, samples):
    """{before, after, ready, change, percent, reach, overlap, verdict}: verdict todo | passed | failed. A change is positive when
    things get better, whatever the direction."""
    sides = {side: _side([s["value"] for s in samples if s["side"] == side]) for side in SIDES}
    b, a = sides["before"], sides["after"]
    down = m["direction"] == "down"
    ready = a["n"] >= m["need"] and (not m["compare"] or b["n"] >= m["need"])
    out = dict(sides, ready=ready, change=None, percent=None, reach=None, overlap=None, verdict="todo")
    if not a["n"] or (m["compare"] and not b["n"]):
        return out
    if not m["compare"]:
        if m["goal"] is None:
            return out
        out["reach"] = _reach(a["mean"], m["goal"], up=down)
        if ready:  # a cost must stay under its value; a gain may miss it by what `share` allows
            out["verdict"] = "passed" if (a["mean"] <= m["goal"] if down else a["mean"] >= m["goal"] * m["share"] / 100.0) else "failed"
        return out
    sign = 1 if down else -1
    change = sign * (b["mean"] - a["mean"])
    out.update(change=round(change, 4), percent=round(100 * change / abs(b["mean"]), 1) if b["mean"] else None,
               overlap=a["high"] >= b["low"] if down else a["low"] <= b["high"])
    out["reach"] = _reach(change, m["goal"])
    if ready:
        enough = out["reach"] >= m["share"] if out["reach"] is not None else change > 0
        out["verdict"] = "passed" if enough else "failed"
    return out


def backwards(m, samples):
    """A run « after » dated before a run « before »: a date, or a side, is probably wrong."""
    before, after = ([s["date"] for s in samples if s["side"] == side] for side in SIDES)
    return bool(m["compare"] and before and after and min(after) < max(before))


# ---------------------------------------------------------------- reading
def _timed(kind):
    return KINDS.get(kind, ("",) * 4)[3] in TIMED


def code(m):
    return "ME-{}".format(m["number"])


def rows(conn, pid):
    """Every measure of the Space with its samples and its figures, oldest first."""
    out = [dict(r) for r in conn.execute("SELECT m.*, u.display_name AS closed_name FROM testing_measures m LEFT JOIN users u ON u.id = m.closed_by "
                                         "WHERE m.project_id = ? ORDER BY m.number", (pid,))]
    samples = {}
    for s in conn.execute("SELECT s.* FROM testing_samples s JOIN testing_measures m ON m.id = s.measure_id WHERE m.project_id = ? ORDER BY s.date, s.id", (pid,)):
        samples.setdefault(s["measure_id"], []).append({k: s[k] for k in ("id", "side", "date", "value", "label")})
    for m in out:
        m["code"] = code(m)
        m["samples"] = samples.get(m["id"], [])
        m["figures"] = figures(m, m["samples"])
        m["backwards"] = backwards(m, m["samples"])
        m["timed"] = _timed(m["kind"])
        m["target_id"] = m[KINDS[m["kind"]][1]] if m["kind"] in KINDS else None
        m["state"] = "closed" if m["closed_at"] else "open"
    return out


def by_target(conn, pid):
    """{(kind, id of the artefact): its measure}: the last one concluded, else the last one open. What Forge reads."""
    out = {}
    for m in rows(conn, pid):
        key = (m["kind"], m["target_id"])
        if _timed(m["kind"]) and m["unit"] != KINDS[m["kind"]][3]:
            continue  # FGA-13: minutes are not read as hours; such a measure dates from before the unit was fixed
        if m["target_id"] and (key not in out or m["state"] == "closed" or out[key]["state"] == "open"):
            f = m["figures"]
            out[key] = {"code": m["code"], "proves": bool(m["compare"] or not m["timed"]), "state": m["state"], "verdict": m["verdict"] or f["verdict"], "before": f["before"]["mean"], "after": f["after"]["mean"],
                        "runs": [f["before"]["n"], f["after"]["n"]], "need": m["need"], "compare": m["compare"], "change": f["change"], "unit": m["unit"],
                        "test_id": m["test_id"], "at": m["closed_at"]}
    return out


def executions(conn, pid, labels, test_id=None):
    """The concluded measures, as results of their test (verification.executions): the « prototype » is the artefact measured."""
    try:
        found = [m for m in rows(conn, pid) if m["state"] == "closed" and m["test_id"] and (test_id is None or m["test_id"] == test_id)]
    except Exception:  # before the migration (tests of old lots)
        return []
    return [{"test_id": m["test_id"], "result": m["verdict"], "note": m["conclusion"], "at": m["closed_at"], "proto": m["title"][:80], "serial": "",
             "plan": m["code"], "plan_status": "closed", "result_label": labels[m["verdict"]],
             "measured": (m["kind"], m["target_id"])} for m in found]


# ---------------------------------------------------------------- the routes
def _space(ctx, minimum="reader"):
    from .tests_api import space
    return space(ctx, minimum)


def _one(ctx, pid):
    m = next((m for m in rows(ctx.conn, pid) if m["code"] == str(ctx.params["code"]).upper()), None)
    if m is None:
        raise ApiError(404, "Mesure « {} » introuvable dans ce Space. Correctif : rechargez la page.".format(ctx.params["code"]))
    return m


def _open(m):
    if m["state"] == "closed":
        raise ApiError(409, "{} est conclue. Correctif : « Rouvrir », puis changez-la.".format(m["code"]))


def _headframe(conn, pid):
    from modules.headframe import model
    return model.build(conn, pid)


def _currency(key):
    from modules.headframe.tables import SETTINGS
    return SETTINGS["currency"].options[key]


def _target(data, kind, target_id):
    """(the artefact, its title) in the model of Forge."""
    table, _col, what = KINDS[kind][:3]
    item = next((r for r in data[table] if r["id"] == target_id), None)
    if item is None:
        raise ApiError(400, "« {} » : élément introuvable dans Forge. Correctif : choisissez-le dans la liste.".format(what))
    return item, "{} · {}".format(item["code"], item.get("name") or item.get("title"))


def promise(kind, item, currency):
    """(unit, direction, goal) read from the artefact: the estimate that the measure will be held against. No promise: None."""
    unit, way, goal = KINDS[kind][3], KINDS[kind][4], None

    def gap(before, after):
        return round(before - after, 4) if before is not None and after is not None and before > after else None
    if kind in ("process", "step"):
        goal = item["hours"]["saved"] if item["hours"]["total"] and item["hours"]["known"] == item["hours"]["total"] and item["hours"]["saved"] > 0 else None
    elif kind == "lead":
        goal = gap(item["lead_before"], item["lead_target"])
    elif kind == "activity":
        goal = gap(item["hours_before"], 0 if item["actor_after"] == "none" else item["hours_after"])
    elif kind == "criterion":
        unit, way, goal = item["unit"], item["direction"], item["target"]
    elif kind == "gain":
        unit, way = "{} par an".format(currency), "down" if item["kind"] in ("recurring_cost", "investment") else "up"
        goal = item["amount"]
    return unit, way, goal


def _number(value, label, whole=False, lo=None, hi=None, empty=True):
    from modules.headframe.crud import Col, _number as read
    return read(Col(label, "int" if whole else "num", lo=-1e12 if lo is None else lo, hi=1e12 if hi is None else hi, required=not empty), value)


def _fields(ctx, pid, body, current=None):
    out = {}
    fixed = KINDS.get((current or {}).get("kind"), ("",) * 4)[3]
    if fixed in TIMED and "unit" in body and str(body["unit"] or "").strip() not in (fixed, current["unit"]):
        raise ApiError(400, "Unité « {} » refusée : Forge lit cette mesure en {}. Correctif : gardez « {} » et convertissez vos valeurs (30 min = 0,5 h).".format(
            str(body["unit"])[:20], "heures" if fixed == "h" else "jours", fixed))
    for name, limit in (("title", 200), ("unit", 30), ("notes", 2000)):
        if name in body:
            text = " ".join(str(body[name] or "").split()) if name != "notes" else str(body[name] or "").strip()
            if len(text) > limit:
                raise ApiError(400, "{} : {} caractères au maximum. Correctif : raccourcissez.".format(
                    {"title": "Titre", "unit": "Unité", "notes": "Notes"}[name], limit))
            out[name] = text
    if "title" in out and not out["title"]:
        raise ApiError(400, "Titre obligatoire. Correctif : dites ce que vous mesurez.")
    if "direction" in body:
        if body["direction"] not in ("down", "up"):
            raise ApiError(400, "Sens « {} » inconnu. Correctif : down (plus bas, c'est mieux) ou up.".format(str(body["direction"])[:20]))
        out["direction"] = body["direction"]
    if "compare" in body:
        out["compare"] = 1 if body["compare"] in (True, 1, "1") else 0
        if fixed in TIMED and not out["compare"] and (current or {}).get("compare", 1):
            raise ApiError(400, "« Une seule valeur » refusée pour des {} : sans l'avant, rien n'est prouvé. Correctif : gardez « Avant et après », et refaites d'anciens cas si le travail a déjà changé.".format(
                "heures" if fixed == "h" else "délais"))
    if "need" in body:
        out["need"] = _number(body["need"], "Mesures de chaque côté", True, 1, 100, False)
    if "share" in body:
        out["share"] = _number(body["share"], "Part du gain attendu (%)", True, 1, 100, False)
    if "goal" in body:
        out["goal"] = _number(body["goal"], "Changement promis" if out.get("compare", (current or {}).get("compare", 1)) else "Valeur à atteindre")
        if out["goal"] and abs(out["goal"]) < SMALLEST:
            raise ApiError(400, "Promesse {} : trop petite pour être mesurée. Correctif : au moins 0,000001, ou laissez le champ vide.".format(str(body["goal"])[:20]))
    if "test_id" in body:
        test = str(body["test_id"] or "").strip().upper()
        if test and test not in catalog.known_tests(ctx.conn, pid):
            raise ApiError(400, "Essai « {} » absent de la Test Base de ce Space. Correctif : choisissez-le dans la liste.".format(test[:40]))
        out["test_id"] = test
    goal = out.get("goal", (current or {}).get("goal"))  # the screen sends only what changed (CON-1)
    if out.get("compare", (current or {}).get("compare", 1)) and (goal or 0) < 0:
        raise ApiError(400, "Changement promis {} : un nombre positif est attendu. Correctif : dites de combien la situation doit s'améliorer.".format(goal))
    return out


def _log(ctx, action, m, details=None):
    audit.log_action(ctx.conn, ctx.user["id"], action, "testing_measure", m["id"], dict({"code": m["code"]}, **(details or {})), ctx.ip)


def api_list(ctx):
    """GET /measures?space=KEY: the measures, and what Forge holds that can be measured."""
    pid, key = _space(ctx)
    data = _headframe(ctx.conn, pid)
    names = {kind: {r["id"]: "{} · {}".format(r["code"], r.get("name") or r.get("title")) for r in data[spec[0]]} for kind, spec in KINDS.items()}
    links = {kind: {r["id"]: "#/forge/{}/{}/{}".format(key, _page(spec[0]), r["code"]) for r in data[spec[0]]} for kind, spec in KINDS.items()}
    often = _per_year(data)
    out = [dict({k: v for k, v in m.items() if k not in ("project_id", "created_by")}, target=names[m["kind"]].get(m["target_id"], ""),
                href=links[m["kind"]].get(m["target_id"], ""), per_year=often.get((m["kind"], m["target_id"]))) for m in rows(ctx.conn, pid)]
    return {"space": key, "measures": out, "kinds": {k: v[2] for k, v in KINDS.items()}, "sides": SIDES,
            "targets": {k: [[i, n] for i, n in v.items()] for k, v in names.items()}, "can_edit": permissions.project_role(ctx.conn, ctx.user, pid) != "reader",
            "tests": sorted(t for t, status in catalog.known_tests(ctx.conn, pid).items() if t.startswith("TST-PRO-") and status != "Obsolete")}


def _per_year(data):
    """{(kind, id): how many times a year this work comes back}: with rare work, five runs on each side take months, and the page says so."""
    runs = {p["id"]: p["runs_per_year"] for p in data["processes"]}
    steps = {e["id"]: runs.get(e["process_id"]) for e in data["steps"]}
    out = {(kind, pid): n for kind in ("process", "lead") for pid, n in runs.items()}
    out.update({("step", sid): n for sid, n in steps.items()})
    out.update({("activity", a["id"]): steps.get(a["step_id"]) for a in data["activities"]})
    return out


def _page(table):
    from modules.headframe.tables import T
    return T[table].page


def api_create(ctx):
    """POST /measures {kind, target}: ready to receive its first run; the estimate, the unit and the test come from Forge."""
    pid, _key = _space(ctx, "editor")
    kind = str(ctx.body.get("kind") or "")
    if kind not in KINDS:
        raise ApiError(400, "Ce qui se mesure : « {} » inconnu. Correctif : {}.".format(kind[:20], ", ".join(KINDS)))
    data = _headframe(ctx.conn, pid)
    target_id = _number(ctx.body.get("target"), "Élément mesuré", True, 1, None, False)
    item, title = _target(data, kind, target_id)
    already = next((m for m in rows(ctx.conn, pid) if m["kind"] == kind and m["target_id"] == target_id and m["state"] == "open"), None)
    if already:
        return {"code": already["code"], "existing": True}
    catalog.base(ctx.conn, pid, ctx.user["id"])
    unit, way, goal = promise(kind, item, _currency(data["settings"]["currency"]))
    known = catalog.known_tests(ctx.conn, pid)
    values = {"title": title[:200], "unit": unit, "direction": way, "goal": goal, "need": KINDS[kind][6], "compare": KINDS[kind][7], "share": KINDS[kind][8],
              "test_id": KINDS[kind][5] if KINDS[kind][5] in known else "", "notes": ""}
    values.update(_fields(ctx, pid, {k: v for k, v in ctx.body.items() if k not in ("kind", "target")}, dict(values, kind=kind)))
    number = ctx.conn.execute("SELECT COALESCE(MAX(number), 0) + 1 FROM testing_measures WHERE project_id = ?", (pid,)).fetchone()[0]
    now = db.utc_now()
    values.update({"project_id": pid, "number": number, "kind": kind, KINDS[kind][1]: target_id, "created_by": ctx.user["id"], "created_at": now, "updated_at": now})
    new_id = ctx.conn.execute("INSERT INTO testing_measures ({}) VALUES ({})".format(", ".join(values), ", ".join("?" * len(values))), list(values.values())).lastrowid
    m = {"id": new_id, "code": "ME-{}".format(number)}
    _log(ctx, "testing_measure_created", m, {"title": values["title"]})
    return {"code": m["code"]}


def api_update(ctx):
    was = edits.take(ctx)
    pid, _key = _space(ctx, "editor")
    m = _one(ctx, pid)
    _open(m)
    edits.check(ctx.conn, was, ctx.body, m, {"title": "Titre", "unit": "Unité", "direction": "Le mieux, c'est", "compare": "Comment on mesure",
                                             "need": "Valeurs, de chaque côté", "goal": "Changement promis", "share": "Part de la promesse",
                                             "test_id": "Essai de la Test Base", "notes": "Notes"})
    values = _fields(ctx, pid, ctx.body, m)
    if values:
        ctx.conn.execute("UPDATE testing_measures SET {}, updated_at = ? WHERE id = ?".format(", ".join(k + " = ?" for k in values)), list(values.values()) + [db.utc_now(), m["id"]])
        _log(ctx, "testing_measure_updated", m, {k: v for k, v in values.items() if k != "notes"})
    return {"ok": True}


def _bounds(m):
    """(lowest, highest) value a run can have: no work takes less than nothing, and right answers stop at 100 %."""
    if _timed(m["kind"]):
        return 0, None
    return (0, 100) if m["kind"] == "option" and m["unit"] == "%" else (None, None)


def api_sample(ctx):
    """POST /measures/ME-n/samples {side, date, value, label}"""
    from modules.headframe.crud import Col, _date
    pid, _key = _space(ctx, "editor")
    m = _one(ctx, pid)
    _open(m)
    side = str(ctx.body.get("side") or "")
    if side not in SIDES or (side == "before" and not m["compare"]):
        raise ApiError(400, "Côté « {} » inconnu. Correctif : before (avant) ou after (après).".format(side[:20]))
    value = _number(ctx.body.get("value"), "Valeur mesurée", False, *_bounds(m), False)
    date = _date(Col("Date", "date", required=True), ctx.body.get("date"))
    if date > (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=14)).date().isoformat():  # today, wherever the person is
        raise ApiError(400, "Date {} : elle est dans le futur. Correctif : donnez le jour où la valeur a été mesurée.".format(date))
    label = " ".join(str(ctx.body.get("label") or "").split())[:200]
    if len(m["samples"]) >= MAX_SAMPLES:
        raise ApiError(409, "{} : {} mesures au maximum. Correctif : concluez, puis ouvrez une nouvelle mesure.".format(m["code"], MAX_SAMPLES))
    ctx.conn.execute("INSERT INTO testing_samples (measure_id, side, date, value, label, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (m["id"], side, date, value, label, ctx.user["id"], db.utc_now()))
    _log(ctx, "testing_measure_sample", m, {"side": side, "value": value, "date": date})
    return {"ok": True}


def api_sample_delete(ctx):
    pid, _key = _space(ctx, "editor")
    m = _one(ctx, pid)
    _open(m)
    sample = next((s for s in m["samples"] if str(s["id"]) == ctx.params["sid"]), None)
    if sample is None:
        raise ApiError(404, "Cette fois n'existe plus dans {}. Correctif : rechargez la page.".format(m["code"]))
    ctx.conn.execute("DELETE FROM testing_samples WHERE id = ?", (sample["id"],))
    _log(ctx, "testing_measure_sample_removed", m, sample)
    return {"ok": True}


def api_state(ctx):
    """POST /measures/ME-n/state {state: closed | open, conclusion}: a person concludes; the rule gives the verdict."""
    pid, _key = _space(ctx, "editor")
    m = _one(ctx, pid)
    if ctx.body.get("state") == "open":
        ctx.conn.execute("UPDATE testing_measures SET verdict = '', closed_at = '', closed_by = NULL, updated_at = ? WHERE id = ?", (db.utc_now(), m["id"]))
        _log(ctx, "testing_measure_reopened", m)
        return {"ok": True}
    _open(m)
    f = m["figures"]
    if m["timed"] and not m["compare"]:  # opened before both sides were asked for
        raise ApiError(409, "{} n'a qu'un côté : sans l'avant, rien n'est prouvé. Correctif : dans « Réglages de la mesure », choisissez « Avant et après » et revoyez le changement promis.".format(m["code"]))
    if f["verdict"] == "todo":
        raise ApiError(409, "{} n'est pas prête : {}. Correctif : ajoutez les mesures qui manquent.".format(m["code"], lacking(m)))
    conclusion = str(ctx.body.get("conclusion") or "").strip()[:1000]
    if f["verdict"] == "failed" and len(conclusion) < 15:
        raise ApiError(409, "Le résultat promis n'est pas atteint. Correctif : écrivez en une phrase ce que vous en concluez.")
    now = db.utc_now()
    ctx.conn.execute("UPDATE testing_measures SET verdict = ?, conclusion = ?, closed_at = ?, closed_by = ?, updated_at = ? WHERE id = ?",
                     (f["verdict"], conclusion, now, ctx.user["id"], now, m["id"]))
    _log(ctx, "testing_measure_closed", m, {"verdict": f["verdict"], "change": f["change"]})
    return {"ok": True, "verdict": f["verdict"]}


def lacking(m):
    """« 3 avant et 5 après » : what is still to be measured."""
    f = m["figures"]
    parts = ["{} {}".format(m["need"] - f[side]["n"], SIDES[side].lower()) for side in (("before", "after") if m["compare"] else ("after",)) if f[side]["n"] < m["need"]]
    return "il manque " + " et ".join(parts) if parts else "il manque une valeur à atteindre"
