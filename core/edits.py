"""Two people with the same form open (CON-1): the second one never erases the work of the first without a word.

A screen sends only the fields the person changed, and with them « was », what those fields held when the form was opened
(DA.edits in static/js/api.js). A field that holds something else by now was changed by someone: nothing is written, and the
answer (409) says who and which fields. A change of ANOTHER field by a colleague is never a conflict. A caller that sends no
« was » (an import, a script) writes as before.

    was = edits.take(ctx)                     # before the record is read: also takes the write lock
    row = ...
    edits.check(ctx.conn, was, ctx.body, row, LABELS, row["updated_by"])
"""
import json

from . import db
from .errors import ApiError


class Seen(dict):
    """« was », and who asks: a person is never told that they changed the field themselves."""
    asker = None


def take(ctx):
    """Removes « was » from the body and returns it. From here to the end of the request, no one else writes."""
    was = ctx.body.pop("was", None)
    db.begin_write(ctx.conn)
    seen = Seen(was if isinstance(was, dict) else {})
    seen.asker = ctx.user["id"]
    return seen


def _plain(value):
    """The same value, however a form, the JSON or the database writes it: « », null; 5, 5.0, "5"; T1, T3 or [T1, T3]."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(int(value))
    if isinstance(value, (list, tuple)):
        return ", ".join(_plain(v) for v in value)
    if isinstance(value, dict):
        return json.dumps({k: _plain(v) for k, v in value.items()}, sort_keys=True, ensure_ascii=False)
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).replace("\r\n", "\n").strip()


def check(conn, was, body, current, labels=None, user_id=None, at=None):
    """ApiError 409 when a field of `was` no longer holds what the person saw (and not already what they ask for)."""
    names = current.keys()
    lost = [k for k in was if k in body and k in names and _plain(current[k]) not in (_plain(was[k]), _plain(body[k]))]
    if not lost:
        return
    known = user_id and user_id != getattr(was, "asker", None)  # user_id wrote last, maybe another field
    row = conn.execute("SELECT display_name FROM users WHERE id = ?", (user_id,)).fetchone() if known else None
    raise ApiError(409, "{} a modifié {} pendant que cette fiche était ouverte chez vous. Rien n'est enregistré, pour ne pas effacer son "
                        "travail. Correctif : copiez votre texte, rechargez la page, puis refaites votre changement.".format(
                            row["display_name"] if row else "Une autre personne",
                            ", ".join("« {} »".format((labels or {}).get(k, k)) for k in lost)))
