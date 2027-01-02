"""Routes of Forge (0.1.0): one read (the whole model), the same create / update / archive / restore / move for every table,
and the few writes that have a rule of their own (waves.py, proof.py, follow.py). A write answers with the new model, so the screen
never shows a figure that the server did not work out."""
from core import audit, db, validate
from core.errors import ApiError

from . import challenges, crud, fmea_ap, labels as L, model
from .tables import SETTINGS, T

TREE = {"steps": "process_id", "activities": "step_id", "criteria": "pilot_id", "facts": "challenge_id"}  # ordered inside their parent


def answer(ctx, pid, **extra):
    """The model after a write. Inside « ↔ IA » (rt.RoundTrip) and the demo, many writes follow one another: nothing to read back."""
    if getattr(ctx, "internal", False):
        return extra
    return dict(payload(ctx, pid), **extra)


def _field(col):
    out = {"label": col.label, "kind": col.kind, "required": col.required}
    if col.options:
        out["options"] = [[k, v] for k, v in col.options.items()]
    if col.kind in ("int", "num") and col.lo is not None:
        out["lo"], out["hi"] = col.lo, col.hi
    if col.kind in ("text", "long"):
        out["limit"] = col.limit
    if col.ref:
        out["ref"] = col.ref
    return out


FIELDS = {key: {name: _field(col) for name, col in table.cols.items()} for key, table in T.items()}
FIELDS["settings"] = {name: _field(col) for name, col in SETTINGS.items()}


def payload(ctx, pid):
    from . import learn  # call time: learn reads this module
    data = learn.without_answers(ctx, pid, model.build(ctx.conn, pid))
    data["labels"] = L.public()
    data["fields"] = FIELDS  # the forms are built from the same definition that checks what they send
    data["legend"] = fmea_ap.legend()
    data["currencies"] = SETTINGS["currency"].options
    return data


def api_model(ctx):
    return payload(ctx, crud.access(ctx))


def table_of(ctx):
    return T[ctx.params["table"]]


def item_of(ctx, pid, table):
    return crud.row(ctx.conn, pid, table, validate.int_param(ctx.params, "id"))


def api_settings(ctx):
    pid = crud.access(ctx, "editor")
    current = model.settings(ctx.conn, pid)
    values = {}
    for name, col in SETTINGS.items():
        if name in ctx.body:
            values[name] = crud._one(ctx.conn, pid, col, ctx.body[name])
    after = dict(current, **values)
    if not sum(after[k] for k in ("w_time", "w_money", "w_employees", "w_customers")):
        raise ApiError(400, "Les quatre poids sont à 0 : plus rien ne se classe. Correctif : donnez au moins un poids.")
    changed = {k: v for k, v in values.items() if current[k] != v}
    if changed:
        ctx.conn.execute("INSERT INTO headframe_settings (project_id, updated_by, updated_at) VALUES (?, ?, ?) "
                         "ON CONFLICT (project_id) DO NOTHING", (pid, ctx.user["id"], db.utc_now()))
        ctx.conn.execute("UPDATE headframe_settings SET {}, updated_by = ?, updated_at = ? WHERE project_id = ?".format(
            ", ".join(k + " = ?" for k in changed)), list(changed.values()) + [ctx.user["id"], db.utc_now(), pid])
        audit.log_action(ctx.conn, ctx.user["id"], "headframe_settings_update", "headframe_settings", pid, changed, ctx.ip, project_id=pid)
    return answer(ctx, pid)


def _tools(ctx, pid, activity_id, body):
    """tools_before / tools_after of an activity: the lists given replace the lists kept."""
    known = {r[0] for r in ctx.conn.execute("SELECT id FROM headframe_tools WHERE project_id = ? AND archived = 0", (pid,))}
    for state in ("before", "after"):
        name = "tools_" + state
        if name not in body:
            continue
        wanted = body[name] if isinstance(body[name], list) else []
        try:
            wanted = list(dict.fromkeys(int(x) for x in wanted))
        except (TypeError, ValueError, OverflowError):
            wanted = [-1]
        if set(wanted) - known:
            raise ApiError(400, "Outil introuvable dans ce Space. Correctif : créez-le d'abord dans « Outils et agents ».")
        ctx.conn.execute("DELETE FROM headframe_activity_tools WHERE activity_id = ? AND state = ?", (activity_id, state))
        ctx.conn.executemany("INSERT INTO headframe_activity_tools (project_id, activity_id, tool_id, state) VALUES (?, ?, ?, ?)",
                             [(pid, activity_id, t, state) for t in wanted])


def _listed(conn, key, item_id):
    """{name of a list: the codes it holds} of an activity or of a challenge."""
    if key == "activities":
        rows = conn.execute("SELECT 'tools_' || l.state, t.number FROM headframe_activity_tools l JOIN headframe_tools t ON t.id = l.tool_id "
                            "WHERE l.activity_id = ? ORDER BY t.number", (item_id,)).fetchall()
        return {name: [crud.code("tools", r[1]) for r in rows if r[0] == name] for name in ("tools_before", "tools_after")}
    return {name: [crud.code(name, r[0]) for r in conn.execute("SELECT t.number FROM headframe_answers l JOIN headframe_{} t ON t.id = l.{} "
                                                               "WHERE l.challenge_id = ? ORDER BY t.number".format(name, column), (item_id,))]
            for name, column in challenges.ANSWERS}


def _links(ctx, pid, table, item_id):
    """The lists of an item, kept in a table of links: the tools of an activity, the answers of a challenge. A list that changes leaves its
    own line in the journal."""
    names = {"activities": ("tools_before", "tools_after"), "challenges": [name for name, _column in challenges.ANSWERS]}.get(table.key, ())
    if not any(name in ctx.body for name in names):
        return
    before = _listed(ctx.conn, table.key, item_id)
    if table.key == "activities":
        _tools(ctx, pid, item_id, ctx.body)
    else:
        challenges.answer(ctx.conn, pid, item_id, ctx.body)
    after = _listed(ctx.conn, table.key, item_id)
    changes = {name: [before[name], after[name]] for name in names if before[name] != after[name]}
    if changes:
        number = crud.row(ctx.conn, pid, table, item_id)["number"]
        audit.log_action(ctx.conn, ctx.user["id"], table.name + "_update", table.name, item_id, {"code": crud.code(table.key, number), "changes": changes}, ctx.ip)


def _coherent(table, values):
    """What two fields say together."""
    if table.key == "facts":
        challenges.check_fact(values)
    if table.key in ("waves", "pilots") and values.get("start_date") and values.get("end_date") and values["end_date"] < values["start_date"]:
        raise ApiError(400, "La fin ({}) est avant le début ({}). Correctif : inversez les dates.".format(values["end_date"], values["start_date"]))


def api_create(ctx):
    pid = crud.access(ctx, "editor")
    table = table_of(ctx)
    values = crud.clean(ctx.conn, pid, table, ctx.body, partial=False)
    _coherent(table, values)
    new_id = crud.insert(ctx.conn, ctx.user["id"], pid, table, values, ctx.ip)
    _links(ctx, pid, table, new_id)
    return answer(ctx, pid, created=new_id)


def api_update(ctx):
    pid = crud.access(ctx, "editor")
    table = table_of(ctx)
    current = item_of(ctx, pid, table)
    values = crud.clean(ctx.conn, pid, table, ctx.body, partial=True)
    if table.key in ("risks", "fmea") and current["issue_id"] and values.get("action_status", current["action_status"]) != current["action_status"]:
        raise ApiError(409, "Cette action est suivie dans Agile. Correctif : changez le statut du ticket, il se lit ici.")
    _coherent(table, dict(current, **values))
    crud.update(ctx.conn, ctx.user["id"], table, current, values, ctx.ip)
    _links(ctx, pid, table, current["id"])
    return answer(ctx, pid)


def api_archive(ctx):
    pid = crud.access(ctx, "editor")
    table = table_of(ctx)
    current = item_of(ctx, pid, table)
    if table.key == "waves" and current["status"] == "active":
        raise ApiError(409, "La vague {} est en cours. Correctif : terminez-la, ou remettez-la à « Planifiée », avant de l'archiver.".format(
            crud.code("waves", current["number"])))
    crud.archive(ctx.conn, ctx.user["id"], table, current, ctx.ip)
    return answer(ctx, pid, archived=current["id"])


def api_restore(ctx):
    pid = crud.access(ctx, "editor")
    table = table_of(ctx)
    item_id = validate.int_param(ctx.params, "id")
    kept = ctx.conn.execute("SELECT * FROM {} WHERE id = ? AND project_id = ? AND archived = 1".format(table.name), (item_id, pid)).fetchone()
    if kept is None:
        raise ApiError(404, "{} archivé introuvable dans ce Space. Correctif : rechargez la page.".format(table.one))
    above = crud.archived_above(ctx.conn, table.key, kept)
    if above:
        raise ApiError(409, "{} ne s'afficherait nulle part : {} est archivé. Correctif : restaurez d'abord {}.".format(
            crud.code(table.key, kept["number"]), above[0], above[0]))
    crud.restore(ctx.conn, ctx.user["id"], table, item_id, ctx.ip)
    return answer(ctx, pid)


def api_archives(ctx):
    """What was archived in the Space, newest first: nothing is ever lost."""
    pid = crud.access(ctx)
    out = []
    for table in T.values():
        for r in ctx.conn.execute("SELECT id, number, {} AS title, updated_at FROM {} WHERE project_id = ? AND archived = 1".format(table.title_sql, table.name), (pid,)):
            out.append({"table": table.key, "id": r["id"], "code": crud.code(table.key, r["number"]), "what": table.one, "title": r["title"], "at": r["updated_at"]})
    return {"archives": sorted(out, key=lambda r: r["at"], reverse=True)[:300]}


def api_move(ctx):
    pid = crud.access(ctx, "editor")
    table = table_of(ctx)
    current = item_of(ctx, pid, table)
    parent = TREE.get(table.key)
    where, args = (" AND {} = ?".format(parent), [current[parent]]) if parent else ("", [])
    ids = [r[0] for r in ctx.conn.execute("SELECT id FROM {} WHERE project_id = ? AND archived = 0{} ORDER BY position, number".format(table.name, where), [pid] + args)]
    crud.move(ctx.conn, ctx.user["id"], table, ids, current, -1 if ctx.body.get("direction") == "up" else 1, ctx.ip)
    return answer(ctx, pid)


def api_duplicate(ctx):
    """A process with its steps, activities and tools, as a new process: a framework to start from. The measures, the waves and the
    tickets stay with the original."""
    pid = crud.access(ctx, "editor")
    conn, user = ctx.conn, ctx.user["id"]
    process = item_of(ctx, pid, T["processes"])
    values = {k: process[k] for k in T["processes"].cols if k != "lead_measured"}
    values["name"] = (process["name"] + " (copie)")[:200]
    new_id = crud.insert(conn, user, pid, T["processes"], values, ctx.ip)
    for step in conn.execute("SELECT * FROM headframe_steps WHERE process_id = ? AND archived = 0 ORDER BY position, number", (process["id"],)).fetchall():
        step_id = crud.insert(conn, user, pid, T["steps"], dict({k: step[k] for k in T["steps"].cols}, process_id=new_id), ctx.ip)
        for act in conn.execute("SELECT * FROM headframe_activities WHERE step_id = ? AND archived = 0 ORDER BY position, number", (step["id"],)).fetchall():
            act_id = crud.insert(conn, user, pid, T["activities"],
                                 dict({k: act[k] for k in T["activities"].cols if k != "hours_measured"}, step_id=step_id), ctx.ip)
            conn.execute("INSERT INTO headframe_activity_tools (project_id, activity_id, tool_id, state) SELECT project_id, ?, tool_id, state "
                         "FROM headframe_activity_tools WHERE activity_id = ?", (act_id, act["id"]))
    return answer(ctx, pid, created=new_id)
