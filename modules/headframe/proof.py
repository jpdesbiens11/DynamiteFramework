"""The proof that a risk is under control (0.1.0, JP: « ça va prendre des tests pour vérifier si les risques sont contrôlés »).

A risk (R-n) or a row of the process DFMEA (D-n) names tests of the Test Base of its Space. Their verdict is read in Testing, from
the results of the Test Plans, never typed here: « Contrôlé » only when every linked test has passed.
"""
from core import audit, db
from core.errors import ApiError

from . import crud
from .api import answer, item_of
from .tables import T

COLUMN = {"risks": "risk_id", "fmea": "fmea_id"}


def _source(ctx, pid):
    table = T[ctx.params["table"]]
    return table, item_of(ctx, pid, table)


def link(conn, pid, key, item_id, codes):
    """The tests given replace the tests linked. Returns the codes, in order."""
    from modules.testing import catalog
    catalog.base(conn, pid)  # a new Space gets its Test Base the first time a test is needed
    known = {r["test_id"]: r["id"] for r in conn.execute("SELECT id, test_id FROM testing_tests WHERE project_id = ?", (pid,))}
    codes = list(dict.fromkeys(str(c).strip().upper() for c in codes if str(c).strip()))
    missing = [c for c in codes if c not in known]
    if missing:
        raise ApiError(400, "Essai introuvable dans la Test Base de ce Space : {}. Correctif : choisissez-le dans la liste, ou créez-le.".format(", ".join(missing[:5])))
    column = COLUMN[key]
    conn.execute("DELETE FROM headframe_risk_tests WHERE project_id = ? AND {} = ?".format(column), (pid, item_id))
    conn.executemany("INSERT INTO headframe_risk_tests (project_id, {}, test_row_id) VALUES (?, ?, ?)".format(column), [(pid, item_id, known[c]) for c in codes])
    return codes


def api_link(ctx):
    """PUT /<risks|fmea>/<id>/tests {add: code} or {remove: code} (the screens: nobody else's link is touched, FGA-14), or
    {tests: [codes]}, the whole list."""
    db.begin_write(ctx.conn)
    pid = crud.access(ctx, "editor")
    table, item = _source(ctx, pid)
    codes = ctx.body.get("tests") if isinstance(ctx.body.get("tests"), list) else []
    if "add" in ctx.body or "remove" in ctx.body:
        gone = str(ctx.body.get("remove") or "").strip().upper()
        codes = [r[0] for r in ctx.conn.execute("SELECT t.test_id FROM headframe_risk_tests l JOIN testing_tests t ON t.id = l.test_row_id "
                                                "WHERE l.project_id = ? AND l.{} = ? ORDER BY l.id".format(COLUMN[table.key]), (pid, item["id"])) if r[0] != gone]
        codes += [str(ctx.body["add"])] if ctx.body.get("add") else []
    codes = link(ctx.conn, pid, table.key, item["id"], codes)
    audit.log_action(ctx.conn, ctx.user["id"], table.name + "_tests", table.name, item["id"],
                     {"code": crud.code(table.key, item["number"]), "tests": codes}, ctx.ip)
    return answer(ctx, pid)


def api_new(ctx):
    """POST /<risks|fmea>/<id>/tests {title, objective, acceptance}: a test written for this risk, a draft of the Test Base."""
    from modules.testing import catalog, tests_api
    pid = crud.access(ctx, "editor")
    table, item = _source(ctx, pid)
    code = crud.code(table.key, item["number"])
    what = item["title"] if table.key == "risks" else item["failure_mode"]
    acceptance = str(ctx.body.get("acceptance") or "").strip()
    if not acceptance:
        raise ApiError(400, "Critère d'acceptation obligatoire. Correctif : dites à partir de quel résultat le risque est contrôlé (un nombre si possible).")
    catalog.base(ctx.conn, pid, ctx.user["id"])
    test_id = tests_api.create(ctx, pid, {"title": str(ctx.body.get("title") or "").strip() or "Vérifier que ce risque est contrôlé : {}".format(what)[:200],
                                          "subject": "proc", "category": "custom", "status": "Draft", "method": "T",
                                          "objective": str(ctx.body.get("objective") or "").strip() or "Prouver que « {} » ({}) est sous contrôle.".format(what, code),
                                          "acceptance": acceptance})
    column = COLUMN[table.key]
    have = [r[0] for r in ctx.conn.execute("SELECT t.test_id FROM headframe_risk_tests l JOIN testing_tests t ON t.id = l.test_row_id WHERE l.{} = ?".format(column), (item["id"],))]
    link(ctx.conn, pid, table.key, item["id"], have + [test_id])
    return answer(ctx, pid, test=test_id)


def api_choices(ctx):
    """GET /tests: the Test Base of the Space, for the picker. The tests of a process first."""
    from modules.testing import catalog
    pid = crud.access(ctx)
    base = catalog.base(ctx.conn, pid, ctx.user["id"])
    return {"tests": [dict(r) for r in ctx.conn.execute(
        "SELECT test_id, title, subject, acceptance FROM testing_tests WHERE project_id = ? AND status != 'Obsolete' "
        "ORDER BY subject != 'proc', test_id", (base,))]}
