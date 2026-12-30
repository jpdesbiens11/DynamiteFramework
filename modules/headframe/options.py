"""The option that was kept (0.2.0, D-F-017): « Retenir » a model and the place where it runs, for a tool of the target.

A person decides: neither the form nor the import of « ↔ IA » can write this status. One option kept per tool: the one kept before goes back to the comparison. Its cost becomes the cost of the tool -- a year of use, and
what is paid once -- so that the gains, the balance and the strategy count it. An unknown cost is never written as 0.
"""
from core import audit
from core.errors import ApiError

from . import api, costs, crud  # api: loaded by name only, the model reads compared()
from .tables import T


def api_choose(ctx):
    """POST /options/<id>/choose"""
    pid = crud.access(ctx, "editor")
    conn, user = ctx.conn, ctx.user["id"]
    option = api.item_of(ctx, pid, T["options"])
    code = crud.code("options", option["number"])
    if option["data_ok"] == "no":
        raise ApiError(409, "{} ne respecte pas la règle sur les données. Correctif : choisissez une option où les données restent permises.".format(code))
    others = conn.execute("SELECT * FROM headframe_options WHERE project_id = ? AND archived = 0 AND status = 'chosen' AND id != ? AND tool_id IS ?",
                          (pid, option["id"], option["tool_id"])).fetchall()
    for other in others if option["tool_id"] else []:
        crud.update(conn, user, T["options"], dict(other), {"status": "idea"}, ctx.ip)
    crud.update(conn, user, T["options"], option, {"status": "chosen"}, ctx.ip)
    cost = costs.cost(option, api.model.settings(conn, pid)["hourly_rate"])
    written = False
    if option["tool_id"] and cost["month"] is not None:
        tool = crud.row(conn, pid, T["tools"], option["tool_id"])
        written = crud.update(conn, user, T["tools"], tool, {"annual_cost": round(12 * (cost["month"] + cost["people_month"]), 2),
                                                             "setup_cost": round(cost["first"] + cost["people_first"], 2)}, ctx.ip)
    audit.log_action(conn, user, "headframe_options_choose", "headframe_options", option["id"], {"code": code, "cost_written": written}, ctx.ip)
    return api.answer(ctx, pid, cost_written=written)


def api_status(ctx):
    """POST /options/<id>/status {status: idea | dropped}: set aside, or back to the comparison. « Retenue » has its own route."""
    pid = crud.access(ctx, "editor")
    option = api.item_of(ctx, pid, T["options"])
    status = str(ctx.body.get("status") or "")
    if status not in ("idea", "dropped"):
        raise ApiError(400, "Statut « {} » inconnu. Correctif : idea (à comparer) ou dropped (écartée).".format(status[:20]))
    crud.update(ctx.conn, ctx.user["id"], T["options"], option, {"status": status}, ctx.ip)
    return api.answer(ctx, pid)


def compared(data):
    """[{tool_id, options: [ids], leaders: {use: [{code, start}]}}]: what answers the same need is compared together, tool by tool -- a chat
    for the office and a GPU for a solver are not rivals."""
    groups = {}
    for o in data["options"]:
        groups.setdefault(o["tool_id"], []).append(o)
    order = {t["id"]: n for n, t in enumerate(data["tools"])}
    return [{"tool_id": tool, "options": [o["id"] for o in rows], "leaders": {str(f): costs.leaders(rows, f) for f in costs.FACTORS}}
            for tool, rows in sorted(groups.items(), key=lambda kv: order.get(kv[0], len(order)))]
