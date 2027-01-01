"""How a backup finds its people and its tables again (DAT-6, DAT-13, DAT-15).

An account has another number on another site: the manifest names the accounts and the weeks the rows point to, and a restore
links by sign-in name. The same site recognises its own accounts by number and creation time, even renamed since. A person who
has no account here gets nothing linked: never someone else. Backups made before 0.5.1 have no names and link by number,
only to an account or a week that already existed the day of the backup."""
from . import db
from .errors import ApiError


def space_tables(info):
    """Every table that belongs to a Space: reached from projects(id) by following the foreign keys, as collect() does."""
    reached, before = {"projects"}, 0
    while len(reached) != before:
        before = len(reached)
        reached |= {t for t, meta in info.items() if any(parent in reached for _c, parent, _p in meta["fks"])}
    return reached


def check_tables(conn, info, tables):
    """A file that calls itself the backup of a Space writes in the tables of a Space, nowhere else."""
    here = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    foreign = sorted(t for t in tables if t in here and t not in space_tables(info))
    if foreign:
        raise ApiError(400, "Ce fichier écrit hors d'un Space (table {}) : il est refusé en entier. Correctif : utilisez une sauvegarde "
                            "produite par la plateforme.".format(", ".join(foreign[:4])))


def describe(conn, info, rows):
    """{users: {number: [sign-in name, created_at]}, weeks: {number: [user number, week_start]}} for the manifest."""
    found = {"users": set(), "timesheet_weeks": set()}
    for table, items in rows.items():
        for col, parent, _pcol in info.get(table, {"fks": []})["fks"]:
            if parent in found:
                found[parent] |= {r[col] for r in items if r.get(col) is not None}
    weeks = {}
    for number in found["timesheet_weeks"]:
        w = conn.execute("SELECT user_id, week_start FROM timesheet_weeks WHERE id = ?", (number,)).fetchone()
        if w:
            weeks[str(number)] = [w[0], w[1]]
            found["users"].add(w[0])
    users = {}
    for number in found["users"]:
        u = conn.execute("SELECT username, created_at FROM users WHERE id = ?", (number,)).fetchone()
        if u:
            users[str(number)] = [u[0], u[1]]
    return {"users": users, "weeks": weeks}


class Links:
    """number in the backup -> number here, or None."""

    def __init__(self, conn, manifest):
        self.conn, self.people, self.weeks = conn, manifest.get("users"), manifest.get("weeks") or {}
        self._users, self.day = {}, str(manifest.get("created_at") or "9999")

    def user(self, number):
        if number not in self._users:
            self._users[number] = self._find(number)
        return self._users[number]

    def _find(self, number):
        if self.people is None:
            row = self.conn.execute("SELECT id FROM users WHERE id = ? AND created_at <= ?", (number, self.day)).fetchone()
        else:
            name, created = self.people.get(str(number)) or (None, None)
            row = (self.conn.execute("SELECT id FROM users WHERE id = ? AND created_at = ?", (number, created)).fetchone()
                   or self.conn.execute("SELECT id FROM users WHERE username = ?", (name,)).fetchone())
        return row[0] if row else None

    def week(self, number, create=False):
        """create: the person is here but never opened that week: it is opened as a draft, so that their hours are not lost."""
        if self.people is None:
            row = self.conn.execute("SELECT id FROM timesheet_weeks WHERE id = ? AND created_at <= ?", (number, self.day)).fetchone()
        else:
            owner, start = self.weeks.get(str(number)) or (None, None)
            row = self.conn.execute("SELECT id FROM timesheet_weeks WHERE user_id = ? AND week_start = ?",
                                    (self.user(owner) if owner else None, start)).fetchone()
            if row is None and create and owner and self.user(owner):
                now = db.utc_now()
                return self.conn.execute("INSERT INTO timesheet_weeks (user_id, week_start, created_at, updated_at) VALUES (?, ?, ?, ?)",
                                         (self.user(owner), start, now, now)).lastrowid
        return row[0] if row else None
