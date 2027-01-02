"""[new] tags: what a person has already used (D-A-049)."""
import json
import re

from .errors import ApiError


def _seen(conn, user_id):
    row = conn.execute("SELECT prefs FROM user_prefs WHERE user_id = ?", (user_id,)).fetchone()
    values = json.loads(row["prefs"]) if row else {}
    return values, list(values.get("seen_new") or [])


def api_seen(ctx):
    return {"seen": _seen(ctx.conn, ctx.user["id"])[1]}


def api_mark_seen(ctx):
    key = re.sub(r"[^A-Za-z0-9._-]", "", str(ctx.body.get("id") or ""))[:80]
    if not key:
        raise ApiError(400, "Identifiant [new] manquant. Correctif : rechargez la page.")
    _values, seen = _seen(ctx.conn, ctx.user["id"])
    if key not in seen:
        from . import prefs  # 0.60.19: merge this one key, never the whole object (it brought old values back)
        prefs._put(ctx.conn, ctx.user["id"], {"seen_new": (seen + [key])[-500:]})
    return {"ok": True}


ROUTES = [
    ("GET", r"/api/new/seen", api_seen, "user"),
    ("POST", r"/api/new/seen", api_mark_seen, "user"),
]
