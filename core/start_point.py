"""A restore point before the migrations of a version that arrived without an update screen: « git pull » then a restart, files copied by hand.

The version that last opened the data is kept in data/restore_points/version.txt. When another one starts, the database is copied first, as
⚙ Admin → Update does before it replaces the code.
"""
import logging
import os
import sqlite3
import time
from pathlib import Path

from . import APP_VERSION, db, release, restorepoints
from .errors import ApiError

log = logging.getLogger("dynamite_framework.update")
FILE = "version.txt"
TRIAL = "DYNAMITE_TRIAL"  # set by core/update_trial.py: that start already works on a copy
RECENT = 600  # seconds: the point of the update screen that has just restarted the site


def take(data_dir, db_path):
    """Called before db.init_db; never stops the start. Returns the point taken, or None."""
    if os.environ.get(TRIAL):
        return None
    try:
        mark, kept = restorepoints.folder(data_dir) / FILE, restorepoints.points(data_dir)
        last = mark.read_text("utf-8").strip() if mark.exists() else kept[0]["version"] if kept else ""
        point = None
        if last != APP_VERSION and Path(db_path).exists():
            point = _point(data_dir, db_path, last, kept)
        mark.write_text(APP_VERSION, "utf-8")
        return point
    except ApiError as exc:
        log.warning("No restore point before the start of version %s: %s", APP_VERSION, exc.message)
    except (OSError, sqlite3.Error) as exc:
        log.warning("No restore point before the start of version %s (%s).", APP_VERSION, exc)
    return None


def _point(data_dir, db_path, last, kept):
    if any(p["reason"] in ("avant-update", "avant-retour-code") and 0 <= time.time() - (p.get("ts") or 0) < RECENT for p in kept):
        return None
    db._db_path = Path(db_path)  # what init_db is about to open
    back = release.version_tuple(last) > release.version_tuple(APP_VERSION)
    label = ("Avant le retour au code {}".format(APP_VERSION) if back else
             "Avant la mise à jour {} → {}".format(last, APP_VERSION) if last else "Avant la mise à jour vers {}".format(APP_VERSION))
    point = restorepoints.create(data_dir, "avant-retour-code" if back else "avant-update", label=label, version=last or None)
    log.info("Version %s opens data last used by %s: restore point %s taken first.", APP_VERSION, last or "an older one", point["name"])
    return point
