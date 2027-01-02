"""The reference Space (0.60.41, D-O-050): every Space is a closed product environment ("vase clos"); the only common
Space is DEMO -- the sandbox, which is also the library of reference content (the generic Test Base, its procedures
and central lists, the design-method pages of Tools, the Training topics, the time-code sets). A Space copies what it
needs from there once, then lives on its own.

An installation made before 0.60.41 keeps its Spaces TESTING, TOOLS, TRAINING and INT (nothing is deleted): while such a
Space exists, its content stays where it is. A fresh installation creates none of them -- only DEMO.
"""
from core import audit, permissions
from core.errors import ApiError

KEY = "DEMO"


def _pid(conn, key):
    try:
        row = conn.execute("SELECT id FROM projects WHERE key = ?", (key,)).fetchone()
    except Exception:  # before the core tables (tests of old lots)
        return None
    return row["id"] if row else None


def space(conn, legacy_key=None):
    """The Space that holds this reference content: the legacy Space when the installation still has it, else DEMO."""
    if legacy_key:
        pid = _pid(conn, legacy_key)
        if pid is not None:
            return pid
    return _pid(conn, KEY)


def ensure(ctx, legacy_key=None):
    """Same, creating DEMO (with its sandbox content) when it does not exist yet."""
    pid = space(ctx.conn, legacy_key)
    if pid is None:
        from . import headlamp
        pid = headlamp.ensure_space(ctx)
    return pid


def join(ctx, pid, action):
    """Everyone is at home in the reference Space: whoever is not in it yet becomes an editor on first use; True when it just
    happened. Never the guest (an administrator chooses what he sees), nor anybody once the Space is archived: for them it is closed."""
    if permissions.project_role(ctx.conn, ctx.user, pid) is not None:
        return False
    row = ctx.conn.execute("SELECT key, is_archived FROM projects WHERE id = ?", (pid,)).fetchone()
    if permissions.is_guest(ctx.user):
        raise ApiError(404, "Le Space « {} » n'est pas ouvert aux invités. Correctif : choisissez un Space de votre liste.".format(row["key"]))
    if row["is_archived"]:
        raise ApiError(404, "Le Space « {} » est archivé. Correctif : choisissez un autre Space, ou demandez à un administrateur de le "
                            "réactiver.".format(row["key"]))
    ctx.conn.execute("INSERT OR IGNORE INTO memberships (user_id, project_id, role) VALUES (?, ?, 'editor')", (ctx.user["id"], pid))
    audit.log_action(ctx.conn, ctx.user["id"], action, "project", pid, None, ctx.ip)
    return True


def enrol_everyone(conn, pid, role="editor"):
    """At start-up: every active account of the team is a member of the reference Space; the guest's Spaces live in his setting."""
    conn.execute("INSERT OR IGNORE INTO memberships (user_id, project_id, role) SELECT id, ?, ? FROM users "
                 "WHERE is_active = 1 AND is_admin = 0 AND LOWER(username) != ?", (pid, role, permissions.GUEST_USERNAME))


def is_reference(conn, project_id):
    return project_id is not None and project_id == space(conn)
