"""The platform keeps itself up to date (0.7.2, D-F-053): « Installer les nouvelles versions toutes seules ».

Off until an administrator ticks it (Admin → Update et sauvegardes → Framework). Then, while the server runs, a newer version is put in
service without asking anybody, wherever it comes from:
  - the published versions, read every ten minutes, and installed like a click would do (core/update_online._run);
  - the folder itself: somebody put newer code there (git pull, files copied), and only the restart is missing.
Both wait until nobody has saved anything for two minutes, try the new code on a copy of the data first (core/update_trial.py: a version
that does not start never takes the place), and take a restore point. Only the last automatic point is kept: several versions in a day
leave the daily one there. A version that failed is tried again later, and the page says why. No data is ever sent.

The copy of the Framework and the data in another folder (core/local_copy.py) is kept up to date from here too."""
import datetime as dt
import logging
import re
import threading
import time
from types import SimpleNamespace

from . import APP_VERSION, db, local_copy, release, restorepoints, update, update_trial
from . import update_online as online

log = logging.getLogger("dynamite_framework.update")
FIRST, TURN = 20, 30      # seconds: after the start, then between two looks at the settings
EVERY = 600               # between two readings of the published versions
CALM = 120                # without anything saved by anybody, or any code file written
RETRY = 6 * 3600          # before a version that failed is tried again
COPY = 3600               # between two copies, when something was saved
USER = {"id": None, "display_name": "Mise à jour automatique", "auto": True}


class Keeper:
    def __init__(self, server):
        self.server = server
        self.ctx = SimpleNamespace(config=server.app_config, data_dir=server.data_dir, user=USER, ip="automatic")
        self.read_at = self.copied_at = self.placed = None
        self.copied_to = ""

    def turn(self):
        """One look at the versions; the word says what came out of it."""
        s = online._settings(self.ctx)
        if not s.get("auto"):
            return "off"
        version = self.on_disk()
        if version:
            return self.put(version, lambda: self.restart(version))
        now = time.monotonic()
        if self.read_at is None or now - self.read_at >= EVERY:
            self.read_at = now
            s = online.read_versions(self.ctx)
        listing = s.get("listing") or {}
        if not listing or not online._newer(listing):
            return "up to date"
        return self.put(listing["latest"], lambda: online._run(USER, dict(self.ctx.config), self.ctx.data_dir, "automatic", listing))

    def put(self, version, install):
        if self.placed == version:
            return "placed"  # the new code is there, and this process cannot restart itself
        failed = online._settings(self.ctx).get("auto_failed") or {}
        if failed.get("version") == version and time.time() - failed.get("ts", 0) < RETRY:
            return "failed"
        now = time.monotonic()
        if now - getattr(self.server, "last_write", now - CALM) < CALM:
            return "busy"
        if not online.begin(version):
            return "running"
        log.info("Automatic update: %s", version)
        install()
        error = online._job["error"]
        online.keep(self.ctx, auto_failed={"version": version, "error": error, "ts": time.time(), "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M")}
                    if error else None)
        if error:
            log.warning("Automatic update to %s stopped: %s", version, error)
            return "failed"
        self.placed = version
        return "installed"

    def on_disk(self):
        """The version of the code in the folder when it is newer than the one running and nothing is being written there, or ""."""
        root = update._cfg_root(self.ctx)
        found = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', (root / "core" / "__init__.py").read_text("utf-8", "replace"))
        if not found or release.version_tuple(found.group(1)) <= release.version_tuple(APP_VERSION) or self.placed == found.group(1):
            return ""
        newest = max((root / rel).stat().st_mtime for rel in update.code_files(root))
        return found.group(1) if time.time() - newest >= CALM else ""

    def restart(self, version):
        """The newer code is already in the folder: tried, then started."""
        root = update._cfg_root(self.ctx)
        try:
            online._say("Essai de la nouvelle version sur une copie de vos données", 40, "Version {} trouvée dans le dossier {}".format(version, root))
            update_trial.run(((rel, (root / rel).read_bytes()) for rel in update.code_files(root)), version, self.ctx.data_dir)
            with db.connect() as conn:
                ctx = SimpleNamespace(**dict(vars(self.ctx), conn=conn))
                restorepoints.before(ctx, "avant-update", "Avant la mise à jour {} → {}".format(APP_VERSION, version))
            again = update._restart(self.ctx)
            online._say("Redémarrage du serveur" if again else "Nouveau code en place : arrêtez la plateforme, puis repartez-la", 96 if again else 100,
                        "Version " + version, state="restarting" if again else "done")
        except Exception as exc:  # noqa: BLE001 -- shown on the page
            online._say("Arrêtée", None, "Erreur : {}".format(exc), state="error", error=str(exc))

    def copy(self):
        """The copy of everything in another folder; the word says what came out of it."""
        where, now = online._settings(self.ctx).get("copy"), time.monotonic()
        if not where:
            return "off"
        if where == self.copied_to and (now - self.copied_at < COPY or getattr(self.server, "last_write", 0) < self.copied_at):
            return "up to date"
        if self.placed or self.on_disk():
            return "later"  # code and data of two versions: after the restart
        self.copied_to, self.copied_at = where, now
        try:
            local_copy.make(where, update._cfg_root(self.ctx), self.ctx.data_dir)
        except Exception as exc:  # noqa: BLE001 -- shown on the page
            log.warning("Local copy: %s", exc)
            online.keep(self.ctx, copy_error=str(getattr(exc, "message", "") or exc))
            self.server.last_write = max(getattr(self.server, "last_write", 0), now)  # tried again in an hour
            return "failed"
        online.keep(self.ctx, copy_error="", copy_at=dt.datetime.now().strftime("%Y-%m-%d %H:%M"))
        return "copied"

    def loop(self):
        time.sleep(FIRST)
        while True:
            for step in (self.copy, self.turn):
                try:
                    step()
                except Exception as exc:  # noqa: BLE001 -- no network, GitHub silent: the next turn tries again
                    log.info("Automatic update: %s", exc)
            time.sleep(TURN)


def start(server):
    threading.Thread(target=Keeper(server).loop, daemon=True, name="update-auto").start()
