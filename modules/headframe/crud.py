"""One way to read, check and write the rows of Forge (0.1.0): a Table says its fields, and every route behaves the same --
the same checks, the same words in a refusal (the value, then the « Correctif »), the same journal line, a number never reused.

    TABLES["risks"] -> Table(name, title, label, fields)      fields: {name: Col}
    clean(conn, pid, table, body, partial) -> {column: value}
    insert / update / archive (conn, user_id, …)              « archive » hides a row, it never deletes it
"""
import datetime as dt
import math

from core import audit, db, permissions, validate
from core.errors import ApiError

from . import labels as L


class Col:
    """kind: text | long | num | int | enum | bool | date | user | ref (table key in `ref`)."""

    def __init__(self, label, kind="text", limit=200, options=None, lo=None, hi=None, default=None, required=False, ref=None, hint=""):
        self.label, self.kind, self.limit, self.options, self.lo, self.hi = label, kind, limit, options, lo, hi
        self.default, self.required, self.ref, self.hint = default, required, ref, hint


class Table:
    """title: the column that names an item; other: the one that names it when the first is empty (a fact without a question)."""

    def __init__(self, key, one, title, cols, limit=500, page="overview", other=""):
        self.key, self.name, self.one, self.title, self.cols, self.limit, self.page = key, "headframe_" + key, one, title, cols, limit, page
        self.prefix, self.other = L.CODES[key], other
        self.title_sql = "COALESCE(NULLIF({}, ''), {})".format(title, other) if other else title

    def called(self, values):
        return (values.get(self.title) or values.get(self.other) or "")[:200]


def access(ctx, minimum="reader"):
    pid = validate.int_param(ctx.params, "pid")
    permissions.require_project_role(ctx.conn, ctx.user, pid, minimum)
    return pid


def code(key, number):
    return "{}-{}".format(L.CODES[key], number)


def fmt(value):
    """12.0 -> « 12 », 12.5 -> « 12,5 »: a number as a person reads it in a message."""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).replace(".", ",")


def members(conn, pid):
    return [dict(r) for r in conn.execute(
        "SELECT u.id, u.display_name FROM users u WHERE u.is_active = 1 AND (u.id IN (SELECT user_id FROM memberships WHERE project_id = ?) "
        "OR u.is_admin = 1) ORDER BY u.display_name", (pid,))]


def _text(col, value):
    value = "" if value is None else value
    if not isinstance(value, (str, int, float)) or isinstance(value, bool):
        raise ApiError(400, "{} : un texte est attendu. Correctif : écrivez quelques mots.".format(col.label))
    value = str(value).strip() if col.kind == "long" else " ".join(str(value).split())
    if col.required and not value:
        raise ApiError(400, "{} obligatoire. Correctif : {}".format(col.label, col.hint or "quelques mots suffisent."))
    if len(value) > col.limit:
        raise ApiError(400, "{} : {} caractères au maximum (reçu {}). Correctif : raccourcissez le texte.".format(col.label, col.limit, len(value)))
    return value


def _number(col, value):
    if value is None or (isinstance(value, str) and not value.strip()):
        if col.required:
            raise ApiError(400, "{} obligatoire. Correctif : {}".format(col.label, col.hint or "donnez un nombre."))
        return col.default
    try:
        number = float(value.replace("\u202f", "").replace("\u00a0", "").replace(" ", "").replace(",", ".")) if isinstance(value, str) else float(value)
        if isinstance(value, bool) or not math.isfinite(number):
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        like = 3 if col.kind == "int" else 12.5  # an example that the field accepts
        like = like if (col.lo is None or like >= col.lo) and (col.hi is None or like <= col.hi) else col.lo
        raise ApiError(400, "{} « {} » : un nombre est attendu. Correctif : ex. {}.".format(col.label, str(value)[:40], fmt(like)))
    if col.kind == "int":
        if not number.is_integer():
            raise ApiError(400, "{} « {} » : un nombre entier est attendu. Correctif : enlevez les décimales.".format(col.label, fmt(number)))
        number = int(number)
    lo, hi = col.lo, col.hi
    if (lo is not None and number < lo) or (hi is not None and number > hi):
        raise ApiError(400, "{} {} : {}. Correctif : corrigez la valeur.".format(
            col.label, fmt(number), "de {} à {}".format(fmt(lo), fmt(hi)) if hi is not None else "{} au minimum".format(fmt(lo))))
    return number


def _date(col, value):
    value = str(value or "").strip()
    if not value:
        if col.required:
            raise ApiError(400, "{} obligatoire. Correctif : choisissez une date dans le calendrier.".format(col.label))
        return ""
    try:
        return dt.date.fromisoformat(value).isoformat()
    except ValueError:
        raise ApiError(400, "{} « {} » : date AAAA-MM-JJ. Correctif : choisissez-la dans le calendrier.".format(col.label, value[:20]))


def _one(conn, pid, col, value):
    if col.kind in ("text", "long"):
        return _text(col, value)
    if col.kind in ("num", "int"):
        return _number(col, value)
    if col.kind == "date":
        return _date(col, value)
    if col.kind == "bool":
        return 1 if value in (True, 1, "1", "true", "oui") else 0
    if col.kind == "enum":
        value = str(value if value is not None else "").strip()
        if value not in col.options:
            raise ApiError(400, "{} « {} » : valeur inconnue. Correctif : {}.".format(
                col.label, value[:40], ", ".join("{} ({})".format(k or "vide", v) for k, v in col.options.items())))
        return value
    if value in (None, "", 0, "0"):
        if col.required:
            raise ApiError(400, "{} obligatoire. Correctif : {}".format(col.label, col.hint or "choisissez dans la liste."))
        return None
    try:
        value = int(value)
        value = value if 0 < value < 2 ** 63 else -1
    except (TypeError, ValueError, OverflowError):
        value = -1
    if col.kind == "user":
        if value not in {m["id"] for m in members(conn, pid)}:
            raise ApiError(400, "{} introuvable parmi les membres du Space. Correctif : ajoutez la personne au Space, ou choisissez un membre.".format(col.label))
        return value
    if not conn.execute("SELECT 1 FROM headframe_{} WHERE id = ? AND project_id = ? AND archived = 0".format(col.ref), (value, pid)).fetchone():
        raise ApiError(400, "{} introuvable dans ce Space (archivé ?). Correctif : choisissez dans la liste.".format(col.label))
    return value


def clean(conn, pid, table, body, partial):
    out = {}
    if table.key == "risks":  # FGA-5: « — » is never written as 3 x 3 = 9, « Moyen »
        empty = [table.cols[k].label for k in ("probability", "impact") if k in body and body[k] in (None, "")]
        if empty:
            raise ApiError(400, "{} à choisir : un risque sans cote n'est ni faible ni moyen. Correctif : donnez une valeur de 1 à 5.".format(" et ".join(empty)))
    for name, col in table.cols.items():
        if name in body:
            out[name] = _one(conn, pid, col, body[name])
        elif not partial and col.required:
            out[name] = _one(conn, pid, col, None)
    return out


def row(conn, pid, table, item_id):
    found = conn.execute("SELECT * FROM {} WHERE id = ? AND project_id = ? AND archived = 0".format(table.name), (item_id, pid)).fetchone()
    if found is None:
        raise ApiError(404, "{} introuvable dans ce Space (archivé ?). Correctif : rechargez la page.".format(table.one))
    return dict(found)


def insert(conn, user_id, pid, table, values, ip=None):
    if conn.execute("SELECT COUNT(*) FROM {} WHERE project_id = ? AND archived = 0".format(table.name), (pid,)).fetchone()[0] >= table.limit:
        raise ApiError(409, "{} éléments au maximum par Space ({}). Correctif : archivez ce qui ne sert plus.".format(table.limit, table.one))
    number, position = conn.execute("SELECT COALESCE(MAX(number), 0) + 1, COALESCE(MAX(position), 0) + 10 FROM {} WHERE project_id = ?"
                                    .format(table.name), (pid,)).fetchone()
    values = dict({"position": position}, **values)
    now, cols = db.utc_now(), list(values)
    new_id = conn.execute("INSERT INTO {} (project_id, number, {}, created_by, created_at, updated_by, updated_at) VALUES (?, ?, {}, ?, ?, ?, ?)"
                          .format(table.name, ", ".join(cols), ", ".join("?" * len(cols))),
                          [pid, number] + [values[c] for c in cols] + [user_id, now, user_id, now]).lastrowid
    audit.log_action(conn, user_id, table.name + "_create", table.name, new_id,
                     {"code": code(table.key, number), "title": table.called(values)}, ip)
    return new_id


def update(conn, user_id, table, current, values, ip=None):
    changed = {k: v for k, v in values.items() if current[k] != v}
    if not changed:
        return False
    conn.execute("UPDATE {} SET {}, updated_by = ?, updated_at = ? WHERE id = ?".format(table.name, ", ".join(k + " = ?" for k in changed)),
                 list(changed.values()) + [user_id, db.utc_now(), current["id"]])
    audit.log_action(conn, user_id, table.name + "_update", table.name, current["id"],
                     dict({"code": code(table.key, current["number"])}, **{k: v for k, v in changed.items() if k != "notes"}), ip)
    return True


def archive(conn, user_id, table, current, ip=None):
    conn.execute("UPDATE {} SET archived = 1, updated_by = ?, updated_at = ? WHERE id = ?".format(table.name), (user_id, db.utc_now(), current["id"]))
    audit.log_action(conn, user_id, table.name + "_archive", table.name, current["id"],
                     {"code": code(table.key, current["number"]), "title": table.called(current)}, ip)


PARENTS = {"steps": ("processes", "process_id"), "activities": ("steps", "step_id"), "fmea": ("activities", "activity_id"),
           "criteria": ("pilots", "pilot_id"), "facts": ("challenges", "challenge_id")}


def archived_above(conn, key, values):
    """Codes of what holds this item and is archived, the highest first: the pages show nothing of what is under it."""
    out = []
    while key in PARENTS:
        key, column = PARENTS[key]
        values = conn.execute("SELECT * FROM headframe_{} WHERE id = ?".format(key), (values[column],)).fetchone()
        if values["archived"]:
            out.insert(0, code(key, values["number"]))
    return out


def restore(conn, user_id, table, item_id, ip=None):
    conn.execute("UPDATE {} SET archived = 0, updated_by = ?, updated_at = ? WHERE id = ?".format(table.name), (user_id, db.utc_now(), item_id))
    audit.log_action(conn, user_id, table.name + "_restore", table.name, item_id, None, ip)


def move(conn, user_id, table, siblings, current, direction, ip=None):
    """Swap a row with its neighbour among `siblings` (ids in order); direction -1 or 1."""
    item_id = current["id"]
    at = siblings.index(item_id)
    to = at + direction
    if not 0 <= to < len(siblings):
        return
    siblings[at], siblings[to] = siblings[to], siblings[at]
    for n, sid in enumerate(siblings, start=1):
        conn.execute("UPDATE {} SET position = ? WHERE id = ?".format(table.name), (n * 10, sid))
    audit.log_action(conn, user_id, table.name + "_order", table.name, item_id,
                     {"code": code(table.key, current["number"]), "changes": {"position": [at + 1, to + 1]}}, ip)
