"""« Suivre dans Agile » (0.1.0, from DynamiteAgile's Diamond): a step to change, or the action of a risk or of a DFMEA row, becomes
a ticket of the Agile of the same Space. The ticket carries the status from then on; it is read there, never copied."""
from urllib.parse import quote

from core import audit
from core.errors import ApiError

from . import crud, model
from .api import answer, item_of
from .tables import T


def _task_type(conn, pid):
    row = conn.execute("SELECT id FROM agile_issue_types WHERE project_id = ? AND is_subtask = 0 AND is_requirement = 0 "
                       "AND change_role = '' AND bucket = 'agile' ORDER BY CASE icon_key WHEN 'task' THEN 0 WHEN 'story' THEN 1 "
                       "WHEN 'epic' THEN 3 ELSE 2 END, position", (pid,)).fetchone()
    if row is None:
        raise ApiError(409, "Aucun type de ticket dans l'Agile de ce Space. Correctif : créez un type « Task » dans Agile → Réglages.")
    return row["id"]


def _body(data, key, row):
    """(title, description, assignee, due, priority) of the ticket."""
    if key == "steps":
        acts = [a for a in data["activities"] if a["step_id"] == row["id"]]
        names = {t["id"]: t["name"] for t in data["tools"]}
        lines = ["- {} : {} → {}{}{}".format(a["name"], data["labels"][a["actor_before"]], data["labels"][a["actor_after"]],
                                             " avec " + ", ".join(names[t] for t in a["tools_after"]) if a["tools_after"] else "",
                                             ". Contrôle humain : " + a["checkpoint"] if a["checkpoint"] else "") for a in acts]
        return ("Transformer l'étape « {} »".format(row["name"]), "\n".join([row["description"], "", "Activités, d'aujourd'hui vers la cible :"] + lines),
                None, "", "high" if (row["priority"] or 0) >= 20 else "medium")
    if not row["action"].strip():
        raise ApiError(400, "{} n'a pas encore d'action. Correctif : écrivez ce qui sera fait, puis « Suivre dans Agile ».".format(row["code"]))
    what = row["title"] if key == "risks" else row["failure_mode"]
    return row["action"], "Action pour « {} ».".format(what), row["owner_id"], row["due_date"], "high" if row["high"] else "medium"


def api_track(ctx):
    from modules.agile import issues

    from . import labels as L
    pid = crud.access(ctx, "editor")
    table = T[ctx.params["table"]]
    item = item_of(ctx, pid, table)
    data = model.build(ctx.conn, pid)
    row = next((r for r in data[table.key] if r["id"] == item["id"]), None)
    if row is None:
        raise ApiError(404, "{} introuvable (son processus est-il archivé ?). Correctif : rechargez la page.".format(table.one))
    if row["ticket"]:
        raise ApiError(409, "{} est déjà suivi dans Agile : {}. Correctif : ouvrez ce ticket.".format(row["code"], row["ticket"]["key"]))
    title, text, who, when, priority = _body(dict(data, labels=L.ACTORS), table.key, row)
    key = ctx.conn.execute("SELECT key FROM projects WHERE id = ?", (pid,)).fetchone()["key"]
    link = "/?focus={}#/headframe/{}/{}".format(quote(row["code"], safe=""), key, table.page)
    body = {"type_id": _task_type(ctx.conn, pid), "priority": priority, "title": "{} · {}".format(row["code"], " ".join(title.split()))[:255],
            "description": "{}\n\nDans Headframe : {}".format(text.strip(), link)[:20000]}
    if who:
        body["assignee_id"] = who
    if when:
        body["due_date"] = when
    original, ctx.body = ctx.body, body
    try:
        made = issues.api_create(ctx)
    finally:
        ctx.body = original
    issue = ctx.conn.execute("SELECT id FROM agile_issues WHERE project_id = ? AND number = ?", (pid, made["number"])).fetchone()
    ctx.conn.execute("UPDATE {} SET issue_id = ? WHERE id = ?".format(table.name), (issue["id"], item["id"]))
    audit.log_action(ctx.conn, ctx.user["id"], table.name + "_track", table.name, item["id"], {"code": row["code"], "ticket": made["key"]}, ctx.ip)
    return answer(ctx, pid, tracked=made["key"])
