"""The version in co-intelligence of a function of Diamond (0.6.0, D-F-037, JP: « Relier Diamond à Forge »): the button of its panel, in the tree and in
the functional structure, turns it into work for the building site.

  GET  /diamond              where each function stands, its figures (branches.py), and what it can be linked to
  GET  /diamond/<id>         what the button would add, before anything is written
  POST /diamond/<id>         writes it; pressed again, it only adds what is missing. first=3 in both: in this branch, which has nothing at the site yet,
                             each tertiary function is a process (study.Study.first)
  POST /diamond/<id>/link    this process, step or activity was already at the site: it is the version of the function
  POST /diamond/<id>/unlink  undoes the link; both sides stay as they are
  POST /diamond/match        links everything that has the same name on both sides

The names, the notes, the bricks, the open risks and the DFMEA come along. The hours, the runs, the delays and the prices do not exist in Diamond: they
stay empty, never guessed. An owner and a due date stay on the original: the same action is not asked twice. Nothing of Diamond is written.
"""
from core import audit, db, validate
from core.errors import ApiError

from . import branches, crud, labels as L, model
from .study import CATEGORY, COLUMN, ORDER, UP, Study, kind_of
from .tables import T

ASKED = ("area", "nature", "runs_per_year", "lead_before")  # what Diamond does not know, asked once, while the process is made
EACH = ("runs_per_year", "lead_before")  # true of one process only


def _cut(text, limit):
    """(the text that fits, the whole text when it did not)."""
    text = str(text or "").strip()
    return (text, "") if len(text) <= limit else (text[:limit - 1].rstrip() + "…", text)


def _notes(*parts):
    return "\n\n".join(p for p in parts if p)[:4000]


def _link(ctx, pid, f, table, row_id):
    ctx.conn.execute("DELETE FROM headframe_functions WHERE function_id = ?", (f["id"],))
    ctx.conn.execute("INSERT INTO headframe_functions (function_id, project_id, {}, created_by, created_at) VALUES (?, ?, ?, ?, ?)".format(COLUMN[table]),
                     (f["id"], pid, row_id, ctx.user["id"], db.utc_now()))


def _log(ctx, action, f, table, row):
    audit.log_action(ctx.conn, ctx.user["id"], "headframe_{}_{}".format(table, action), "headframe_" + table, row["id"],
                     {"code": crud.code(table, row["number"]), "title": row["name"], "function": f["code"]}, ctx.ip)


class Writer:
    """Writes a plan of study.Study, from the process down to the lines of the DFMEA."""

    def __init__(self, ctx, pid, study, plan, asked):
        self.ctx, self.pid, self.study, self.plan, self.asked = ctx, pid, study, plan, asked
        self.made = {}  # function id -> the id of its new row
        self.acts = {}  # function id -> the id of its new activity: its own, or the one of a tertiary function that nobody described further

    def insert(self, key, values):
        return crud.insert(self.ctx.conn, self.ctx.user["id"], self.pid, T[key], values, self.ctx.ip)

    def where(self, f):
        """The version of a function, made a moment ago or there before."""
        f = self.study.work(f)
        return self.made[f["id"]] if f["id"] in self.made else self.study.place(f["id"])[1]["id"]

    def activity(self, place):
        kind, item_id = place
        return self.acts[item_id] if kind == "new" else item_id

    def run(self):
        for f in self.plan["new"]:
            self.function(f)
        for use in self.plan["tools"]:
            self.tool(use)
        for r in self.plan["risks"]:
            self.risk(r)
        for d, place in self.plan["lines"]:
            self.line(d, self.activity(place))
        return self.made.get(self.plan["function"]["id"])

    def function(self, f):
        table, up = self.study.table(f), self.study.functions[f["parent_id"]]
        values = {"name": f["text"]}
        if table == "processes":
            values.update({"purpose": up["text"], "notes": f["notes"]}, **self.asked)
        elif table == "steps":
            values.update({"process_id": self.where(up), "description": f["notes"]})
        else:
            values.update({"step_id": self.where(up), "notes": f["notes"]})
        self.made[f["id"]] = new = self.insert(table, values)
        _link(self.ctx, self.pid, f, table, new)
        if table == "activities":
            self.acts[f["id"]] = new
        elif table == "steps" and not self.study.below.get(f["id"]):
            self.acts[f["id"]] = self.insert("activities", {"step_id": new, "name": f["text"]})

    def tool(self, use):
        """A brick that exists serves today and tomorrow; one to define only tomorrow. An activity made now says who acts: with an AI, somebody and it."""
        brick, conn = use["brick"], self.ctx.conn
        now = brick["kind"] == "existing"
        if use["how"] == "none":
            text, whole = _cut(brick["description"], T["tools"].cols["use"].limit)
            kept = brick["selected_sheet"]
            kind = kind_of(brick)
            tool_id = self.insert("tools", {"name": brick["name"], "kind": kind, "use": text, "status": "adopted" if now else "idea", "concept_id": brick["id"], "notes": _notes(
                whole, brick["reference"], "Concept retenu : {} {}".format(kept["code"], kept["title"]) if kept else "")})
        else:
            tool_id, kind = use["tool"]["id"], use["tool"]["kind"]
            if use["how"] == "name":
                conn.execute("UPDATE headframe_tools SET concept_id = ? WHERE id = ?", (brick["id"], tool_id))
        for place, tomorrow in use["on"]:
            act, both = self.activity(place), now and not tomorrow
            conn.executemany("INSERT OR IGNORE INTO headframe_activity_tools (project_id, activity_id, tool_id, state) VALUES (?, ?, ?, ?)",
                             [(self.pid, act, tool_id, state) for state in (("before", "after") if both else ("after",))])
            if place[0] == "new" and kind in L.AI_KINDS:
                conn.execute("UPDATE headframe_activities SET actor_after = 'both'{} WHERE id = ?".format(", actor_before = 'both'" if both else ""), (act,))

    def risk(self, r):
        f = self.study.functions[r["function_id"]]
        table = self.study.table(f)
        row = self.where(f)
        step = row if table == "steps" else None if table == "processes" else self._up("activities", row)
        process = row if table == "processes" else self._up("steps", step)
        self.insert("risks", {"title": r["title"], "cause": r["cause"], "consequence": r["consequence"], "category": CATEGORY.get(r["category"], "qualite"),
                              "probability": r["probability"], "impact": r["impact"], "response": r["response"], "action": r["action"], "residual_p": r["residual_p"],
                              "residual_i": r["residual_i"], "process_id": process, "step_id": step, "diamond_risk_id": r["id"], "notes": _notes(
                                  "Repris du risque R-{} de Diamond : à relire pour la nouvelle façon de faire.".format(r["number"]), r["notes"])})

    def _up(self, table, row_id):
        return self.ctx.conn.execute("SELECT {} FROM headframe_{} WHERE id = ?".format(UP[table][1], table), (row_id,)).fetchone()[0]

    def line(self, d, act):
        cols, cut, values = T["fmea"].cols, [], {}
        for name, source in (("failure_mode", "failure_mode"), ("effect", "effect"), ("cause", "cause"), ("prevention", "prevention"), ("current_control", "detection_ctrl"), ("action", "action")):
            values[name], whole = _cut(d[source], cols[name].limit)
            cut += ["{} : {}".format(cols[name].label, whole)] if whole else []
        line_id = self.insert("fmea", dict(values, activity_id=act, severity=d["severity"], occurrence=d["occurrence"], detection=d["detection"], diamond_dfmea_id=d["id"], notes=_notes(
            "Repris du DFMEA de Diamond : à relire pour la nouvelle façon de faire.", "Exigence : " + d["requirement"] if d["requirement"] else "", *cut)))
        if d["test_id"] and self.ctx.conn.execute("SELECT 1 FROM testing_tests WHERE id = ? AND project_id = ?", (d["test_id"], self.pid)).fetchone():
            self.ctx.conn.execute("INSERT INTO headframe_risk_tests (project_id, fmea_id, test_row_id) VALUES (?, ?, ?)", (self.pid, line_id, d["test_id"]))


# ---------- what the screens read ----------
def _item(table, row):
    return {"table": table, "id": row["id"], "code": row["code"], "name": row["name"]}


def _word(f):
    return {"code": f["code"], "text": f["text"]}


def payload(ctx, pid, **extra):
    """functions: {id: its version, where it stands, its figures; or the processes it gathers, and their sum}; tree: {id: [level, parent, what it can be
    linked to]} of the functions that can have one; twins: {id: what has the same name at the site}; the rest feeds the dialog."""
    data, study = model.build(ctx.conn, pid), Study(ctx.conn, pid)
    facts, out = branches.facts(data), {}
    for fid, f in study.functions.items():
        found, state = study.place(fid), study.state(fid)
        if found is None or state == "free":
            continue
        table, row = found
        todo = study.plan(fid)["todo"] if f["branch"] and state == "live" else 0
        out[fid] = dict(_item(table, row), state=state, todo=todo, fact=facts[table].get(row["id"]), of=study.work(f)["code"] if fid in study.improves else "")
    for f in study.tops:
        rows = [study.place(g["id"])[1] for g in study.below.get(f["id"], []) if study.state(g["id"]) == "live" and g["id"] not in study.improves] if study.told(f) == 3 else []
        if rows:
            out[f["id"]] = {"state": "gather", "items": [_item("processes", r) for r in rows], "todo": study.plan(f["id"])["todo"], "fact": branches.together([facts["processes"][r["id"]] for r in rows])}
    return dict({"functions": out, "tree": {fid: [f["level"], f["parent_id"], study.tables(f)] for fid, f in study.functions.items() if f["branch"]},
                 "twins": {f["id"]: _item(table, row) for f, table, row in study.twins()}, "currency": data["settings"]["currency"],
                 "natures": L.NATURES, "missing": L.MISSING, "phases": {key: [n, name] for n, (key, name, *_) in enumerate(L.SITE, 1)},
                 "areas": list(dict.fromkeys(L.AREAS + tuple(p["area"] for p in data["processes"] if p["area"]))),
                 "choices": {key: [dict(_item(key, r), up=r.get(UP[key][1]) if key in UP else None) for r in data[key]] for key in COLUMN}}, **extra)


def _answer(ctx, pid, **extra):
    """Inside « ↔ IA » and the example, many writes follow one another: nothing to read back (api.answer)."""
    return extra if getattr(ctx, "internal", False) else payload(ctx, pid, **extra)


def api_overview(ctx):
    return payload(ctx, crud.access(ctx))


def _said(study, plan):
    """What the button adds, in the words of a person: names and counts, no id of a row. first: at which level the processes stand in this branch, and
    whether the person may still say it (ask)."""
    names = {table: [_word(g) for g in plan["new"] if study.table(g) == table] for table in ORDER}
    top = study.top(plan["function"])
    under = study.below.get(top["id"], [])
    return {"function": {k: plan["function"][k] for k in ("id", "code", "text", "level")}, "state": plan["state"], "todo": plan["todo"], "count": plan["count"], "left": plan["left"],
            "aside": plan["aside"], "new": names, "first": {"level": study.first(top), "ask": bool(under) and study.told(top) is None, "top": _word(top), "under": [_word(g) for g in under]},
            "tools": [{"code": t["brick"]["code"], "name": t["brick"]["name"], "how": t["how"], "tool": t["tool"]["code"] if t["tool"] else "", "kind": t["tool"]["kind"] if t["tool"] else kind_of(t["brick"])}
                      for t in plan["tools"]],
            "risks": [{"code": "R-{}".format(r["number"]), "text": r["title"]} for r in plan["risks"]]}


def _first(value):
    """« first » as a page or a form sends it: nothing, or a level (study.Study.choose says which)."""
    return int(value) if str(value or "").isdigit() else value or None


def api_plan(ctx):
    pid = crud.access(ctx)
    study = Study(ctx.conn, pid)
    return _said(study, study.plan(validate.int_param(ctx.params, "id"), _first(ctx.query.get("first"))))


def api_create(ctx):
    pid = crud.access(ctx, "editor")
    study = Study(ctx.conn, pid)
    plan = study.plan(validate.int_param(ctx.params, "id"), _first(ctx.body.get("first")))
    asked = crud.clean(ctx.conn, pid, T["processes"], {k: ctx.body[k] for k in ASKED if k in ctx.body}, partial=True)
    if plan["count"]["processes"] > 1 and any(asked.get(k) is not None for k in EACH):
        raise ApiError(400, "« {} » et « {} » se disent pour un seul processus, et il y en aurait {}. Correctif : laissez-les vides, et notez-les dans chaque fiche.".format(
            *(T["processes"].cols[k].label for k in EACH), plan["count"]["processes"]))
    Writer(ctx, pid, study, plan, asked).run()
    return _answer(ctx, pid, added=plan["count"], todo=plan["todo"], created=plan["state"] != "live")


# ---------- by hand ----------
def api_link(ctx):
    """{table, id}: the work was described in Forge before; the place of the function in the tree says what it can be (study.Study.tables)."""
    pid = crud.access(ctx, "editor")
    study = Study(ctx.conn, pid)
    f = study.branch(validate.int_param(ctx.params, "id"))
    if study.state(f["id"]) == "live" and f["id"] not in study.improves:
        raise ApiError(409, "{} a déjà sa version : {}. Correctif : défaites ce lien d'abord.".format(f["code"], study.place(f["id"])[1]["code"]))
    tables = study.tables(f)
    table = ctx.body.get("table") or (tables or ("",))[0]
    if table not in tables:
        names = {"processes": "un processus", "steps": "une étape", "activities": "une activité"}
        raise ApiError(400, "{} est une fonction de niveau {} : sa version est {}. Correctif : choisissez dans la liste.".format(f["code"], f["level"], " ou ".join(names[t] for t in tables)) if tables else
                       "{} rassemble des processus : elle n'en est pas un. Correctif : reliez une de ses fonctions tertiaires.".format(f["code"]))
    row_id = ctx.body.get("id")
    row = study.rows[table].get(int(row_id)) if str(row_id or "").isdigit() else None
    if row is None or any(r["archived"] for r in study.held(table, row)):
        raise ApiError(404, "{} introuvable dans ce Space (archivé ?). Correctif : choisissez dans la liste.".format(T[table].one))
    _link(ctx, pid, f, table, row["id"])
    _log(ctx, "link", f, table, row)
    return _answer(ctx, pid)


def api_unlink(ctx):
    pid = crud.access(ctx, "editor")
    study = Study(ctx.conn, pid)
    f = study.functions.get(validate.int_param(ctx.params, "id"))
    found = study.place(f["id"]) if f and f["id"] not in study.improves else None
    if found is None:
        raise ApiError(404, "Aucun lien à défaire pour cette fonction. Correctif : rechargez la page.")
    ctx.conn.execute("DELETE FROM headframe_functions WHERE function_id = ? AND project_id = ?", (f["id"], pid))
    _log(ctx, "unlink", f, *found)
    return _answer(ctx, pid)


def match(ctx, pid):
    """Links the functions, the bricks, the risks and the lines of the DFMEA that have the same name on both sides. Returns how many of each."""
    conn, count = ctx.conn, {"functions": 0, "tools": 0, "risks": 0, "fmea": 0}
    twins = Study(conn, pid).twins()
    for f, table, row in twins:
        _link(ctx, pid, f, table, row["id"])
        count["functions"] += 1
    study = Study(conn, pid)  # with the links just made
    for brick in study.bricks.values():
        how, tool = study.tool_of(brick)
        if how == "name":
            conn.execute("UPDATE headframe_tools SET concept_id = ? WHERE id = ?", (brick["id"], tool["id"]))
            tool["concept_id"] = brick["id"]
            count["tools"] += 1
    for key, col, title, sources in (("risks", "diamond_risk_id", "title", study.risks), ("fmea", "diamond_dfmea_id", "failure_mode", study.lines)):
        for s in sources:
            twin = None if study.taken(key, col, s["id"]) else study.twin_of(key, col, title, s)
            if twin:
                conn.execute("UPDATE headframe_{} SET {} = ? WHERE id = ?".format(key, col), (s["id"], twin["id"]))
                twin[col] = s["id"]
                count[key] += 1
    if any(count.values()):  # one line of the journal for the whole of it, on the Space
        audit.log_action(conn, ctx.user["id"], "headframe_functions_match", "headframe_functions", None, dict(count, title="Diamond et Forge reliés par le nom", linked=[
            "{} → {}".format(f["code"], row["code"]) for f, _table, row in twins][:200]), ctx.ip, project_id=pid)
    return count


def api_match(ctx):
    pid = crud.access(ctx, "editor")
    return _answer(ctx, pid, matched=match(ctx, pid))
