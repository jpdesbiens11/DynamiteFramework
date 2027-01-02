"""The internal number of a Space (projects.id) is given once (DAT-1).

The guest access, « Changements », the revisions and the audit log name a Space by that number, and they outlive it. A new
Space therefore takes a number above every number ever used: the Spaces here, the last one deleted (kept in app_settings), and
those the audit log still names (Spaces deleted before this rule existed, or created after a restore point the site went back to)."""
import json
import secrets

from . import db

SETTING = "last_space_id"
SITE = "installation_id"


def installation(ctx):
    """The mark of this installation, drawn at random the first time a file needs it: two companies can both have a Space « AAA ».
    Empty in a revision taken before it was drawn: what is written there is thrown away."""
    found = ctx.conn.execute("SELECT value FROM app_settings WHERE key = ?", (SITE,)).fetchone()
    if found is None and getattr(ctx, "baseline", None) is None:
        ctx.conn.execute("INSERT OR IGNORE INTO app_settings (key, value, updated_by, updated_at) VALUES (?, ?, ?, ?)",
                         (SITE, secrets.token_hex(8), ctx.user["id"], db.utc_now()))
        found = ctx.conn.execute("SELECT value FROM app_settings WHERE key = ?", (SITE,)).fetchone()
    return found["value"] if found else ""


def next_id(conn):
    """The number of the Space about to be created. To call just before the INSERT, in its transaction."""
    db.begin_write(conn)
    return 1 + max(
        conn.execute("SELECT COALESCE(MAX(id), 0) FROM projects").fetchone()[0],
        conn.execute("SELECT COALESCE(MAX(CAST(value AS INTEGER)), 0) FROM app_settings WHERE key = ?", (SETTING,)).fetchone()[0],
        conn.execute("SELECT COALESCE(MAX(CAST(object_id AS INTEGER)), 0) FROM audit_log WHERE object_type = 'project'").fetchone()[0])


def retire(conn, project_id, user_id):
    """A Space is deleted: its number is never given again, and guests no longer have it among theirs."""
    from . import guest
    last = max(project_id, next_id(conn) - 1)
    _put(conn, SETTING, str(last), user_id)
    value = guest.settings(conn)
    if project_id in value["projects"]:
        value["projects"].remove(project_id)
        value["enabled"] = value["enabled"] and bool(value["projects"])  # an open access always shows at least one Space
        _put(conn, "guest", json.dumps(value), user_id)
        guest._sync(conn, value)


def _put(conn, key, value, user_id):
    conn.execute("INSERT INTO app_settings (key, value, updated_by, updated_at) VALUES (?, ?, ?, ?) ON CONFLICT(key) DO UPDATE SET "
                 "value = excluded.value, updated_by = excluded.updated_by, updated_at = excluded.updated_at",
                 (key, value, user_id, db.utc_now()))
