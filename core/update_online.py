"""Online update (0.60.36, D-O-045): for a server that is on the Internet, an administrator may let the portal look at
the project's repository itself, see what each newer version brings, approve, and follow the installation live.

Off by default -- the platform rule stays « no outbound call »; switching it on is an administrator's choice,
journalled (⚙ Admin → Update et sauvegardes → Framework). When on, and only when an administrator asks:
  check   the newer versions with their summary and changes -- enough to judge whether the update is worth it: in the
          public repository on GitHub (core/update_github.py, D-F-052), or <release_site>/updates/versions.json;
  start   every newer version read and ticked (D-B-094: never a one-click update), then a background job:
          download the code (progress by bytes) -> its fingerprint -> the usual checks
          (structure, syntax: core/update.check) -> a trial start on a copy of the data (core/update_trial.py) -> code backup and restore point of the data -> new code
          written (data/ never touched) -> restart; the page follows /progress (percent, step, live lines) and,
          after the restart, /api/about until the new version answers.
Config « release_site » (a mirror, a test server) replaces GitHub. HTTPS with certificate checks.
"""
import datetime as dt
import hashlib
import json
import re
import threading
import urllib.request
from pathlib import Path
from types import SimpleNamespace

from . import APP_VERSION, audit, code_files, db, permissions, release
from . import update as U
from . import update_github as github
from . import local_copy, update_trial
from .errors import ApiError

CHUNK = 64 * 1024
TIMEOUT = 20
MAX_PACKAGE = 100 * 1024 * 1024  # 0.60.83 (D-O-089): today's package is under 3 MB
PACKAGE_RE = re.compile(r"dynamite-framework-\d+\.\d+\.\d+\.zip")
SHA_RE = re.compile(r"[0-9a-f]{64}")
_lock = threading.Lock()
_job = {"state": "idle", "percent": 0, "step": "", "lines": [], "version": "", "error": "", "started_at": ""}


def _file(ctx):
    return Path(ctx.data_dir) / "updates" / "online.json"


def _settings(ctx):
    try:
        return json.loads(_file(ctx).read_text("utf-8"))
    except (OSError, ValueError):
        return {"enabled": False}


def _save(ctx, settings):
    _file(ctx).parent.mkdir(parents=True, exist_ok=True)
    _file(ctx).write_text(json.dumps(settings, ensure_ascii=False, indent=1), "utf-8")


def keep(ctx, **values):
    """Change some settings, and only those: an administrator may have changed the others meanwhile."""
    s = dict(_settings(ctx), **values)
    _save(ctx, s)
    return s


def _site(cfg):
    return str(cfg.get("release_site") or release.SITE).rstrip("/") + "/"


LOOPBACK = re.compile(r"http://(127\.0\.0\.1|localhost|\[::1\])(:\d+)?/")


def _https_only(url):
    """0.60.97 (D-O-103): the code to install comes over HTTPS only -- a « release_site » in http://, or a redirect to
    http://, is refused (plain HTTP only on this computer's loopback, for the tests)."""
    if not (url.startswith("https://") or LOOPBACK.match(url)):
        raise ValueError("adresse refusée, HTTPS seulement : {}. Correctif : « release_site » en https:// dans "
                         "data/config.json, ou vide pour le site officiel".format(url[:120]))
    return url


class _HttpsRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, _https_only(newurl))


_OPENER = urllib.request.build_opener(_HttpsRedirects)  # the default HTTPS handler checks the certificate


def _open(url):
    req = urllib.request.Request(_https_only(url), headers={"User-Agent": "DynamiteFramework/{} (update check)".format(APP_VERSION)})
    return _OPENER.open(req, timeout=TIMEOUT)


def _newer(listing):
    current = release.version_tuple(APP_VERSION)
    return [v for v in listing.get("versions") or [] if release.version_tuple(v.get("version")) > current]


def _state(ctx):
    s = _settings(ctx)
    listing = s.get("listing") or {}
    with _lock:
        job = dict(_job, lines=list(_job["lines"][-40:]))
    failed = s.get("auto_failed") or {}
    return {"enabled": bool(s.get("enabled")), "auto": bool(s.get("auto")), "auto_error": failed.get("error", ""), "auto_error_at": failed.get("at", ""),
            "auto_error_version": failed.get("version", ""),
            "copy": s.get("copy", ""), "copy_default": local_copy.default(U._cfg_root(ctx)), "copy_at": s.get("copy_at", ""), "copy_error": s.get("copy_error", ""), "current": APP_VERSION, "site": _site(ctx.config), "last_check": s.get("last_check", ""),
            "latest": listing.get("latest", ""), "date": listing.get("date", ""), "bytes": listing.get("bytes", 0),
            "sha256": listing.get("sha256", ""), "commit": listing.get("commit", ""), "newer": _newer(listing) if listing else [], "job": job}


def api_get(ctx):
    permissions.require_admin(ctx.user)
    return _state(ctx)


def api_set(ctx):
    permissions.require_admin(ctx.user)
    s = _settings(ctx)
    if "copy" in ctx.body:  # « Framework + données » kept in another folder of this computer
        root = U._cfg_root(ctx)
        s["copy"] = str(local_copy.folder(ctx.body["copy"], root, ctx.data_dir)) if ctx.body["copy"] else ""
        s["copy_error"] = ""
        audit.log_action(ctx.conn, ctx.user["id"], "update_copy_" + ("enabled" if s["copy"] else "disabled"), "update", None,
                         {"folder": s["copy"]}, ctx.ip)
    if ctx.body.get("auto"):  # one tick is enough
        ctx.body["enabled"] = True
    elif ctx.body.get("enabled") is False:
        ctx.body["auto"] = False
    for key, name in (("enabled", "update_online_"), ("auto", "update_auto_")):  # auto: 0.7.2, D-F-053
        if key in ctx.body and bool(ctx.body[key]) != bool(s.get(key)):
            s[key] = bool(ctx.body[key])
            audit.log_action(ctx.conn, ctx.user["id"], name + ("enabled" if s[key] else "disabled"), "update", None,
                             {"site": _site(ctx.config)}, ctx.ip)
    if ctx.body.get("auto"):
        s["auto_failed"] = None
    _save(ctx, s)
    return _state(ctx)


def _site_listing(ctx):
    """The list published by the site an administrator chose (« release_site » in data/config.json)."""
    url = _site(ctx.config) + "updates/versions.json"
    try:
        with _open(url) as r:
            listing = json.loads(r.read(2 * 1024 * 1024).decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 -- the message names the cause and the fix
        raise ApiError(502, "Le site des versions ne répond pas ({}) : {}. Correctif : vérifiez l'accès Internet du serveur, ou "
                            "téléchargez le paquet à la main (Voir les versions publiées).".format(url, exc))
    if not isinstance(listing, dict) or not listing.get("latest") or not listing.get("package"):
        raise ApiError(502, "Réponse inattendue du site des versions ({}). Correctif : réessayez plus tard.".format(url))
    # 0.60.83 (D-O-089): the fingerprint and the size are required (the package was installed unchecked without them)
    size = listing.get("bytes")
    if (not PACKAGE_RE.fullmatch(str(listing["package"])) or not SHA_RE.fullmatch(str(listing.get("sha256") or ""))
            or not isinstance(size, int) or not 0 < size <= MAX_PACKAGE):
        raise ApiError(502, "Liste des versions incomplète ({}) : nom du paquet, taille ou empreinte SHA-256 absent ou invalide ; "
                            "rien n'est installé sans eux. Correctif : réessayez plus tard, ou installez le paquet à la main."
                            .format(url))
    return listing


def read_versions(ctx):
    """The published versions, kept in the settings, which are returned."""
    listing = _site_listing(ctx) if ctx.config.get("release_site") else github.listing(_open)
    return keep(ctx, listing=listing, last_check=dt.datetime.now().strftime("%Y-%m-%d %H:%M"))


def begin(version):
    """One update at a time: False when one is already running."""
    with _lock:
        if _job["state"] == "running":
            return False
        _job.update(state="running", percent=0, step="Préparation", lines=[], version=version, error="",
                    started_at=dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    return True


def api_check(ctx):
    permissions.require_admin(ctx.user)
    s = _settings(ctx)
    if not s.get("enabled"):
        raise ApiError(409, "La vérification en ligne est coupée. Correctif : activez « Vérifier les mises à jour en ligne » (ce serveur doit avoir accès à Internet).")
    listing = read_versions(ctx)["listing"]
    audit.log_action(ctx.conn, ctx.user["id"], "update_online_checked", "update", None,
                     {"latest": listing["latest"], "newer": len(_newer(listing))}, ctx.ip)
    return _state(ctx)


def _say(step=None, percent=None, line=None, **extra):
    with _lock:
        if step is not None:
            _job["step"] = step
        if percent is not None:
            _job["percent"] = max(0, min(100, int(percent)))
        if line:
            _job["lines"].append("{} · {}".format(dt.datetime.now().strftime("%H:%M:%S"), line))
        _job.update(extra)


def _download(url, total):
    """The package, never longer than the size published (`total`; 0: GitHub gives none, MAX_PACKAGE then)."""
    parts, got = [], 0
    with _open(url) as r:
        while True:
            chunk = r.read(CHUNK)
            if not chunk:
                break
            parts.append(chunk)
            got += len(chunk)
            if got > (total or MAX_PACKAGE):  # 0.60.83 (D-O-089)
                raise RuntimeError("le paquet dépasse la taille {} ({} Ko) : rien n'a été modifié. Correctif : réessayez plus tard.".format(
                    "publiée" if total else "permise", (total or MAX_PACKAGE) // 1024))
            _say(percent=2 + 58 * got / (total or max(got * 1.5, 8 * 1024 * 1024)))
    return b"".join(parts)


def _from_site(cfg, listing):
    total = int(listing["bytes"])
    _say("Téléchargement du paquet", 2, "Téléchargement de {} ({} Ko)".format(listing["package"], total // 1024))
    data = _download(_site(cfg) + "updates/" + listing["package"], total)
    _say("Vérification de l'empreinte", 62, "Reçu : {} Ko".format(len(data) // 1024))
    digest = hashlib.sha256(data).hexdigest()
    if digest != listing["sha256"]:
        raise RuntimeError("l'empreinte SHA-256 du paquet ({}…) n'est pas celle publiée ({}…) : rien n'a été modifié. "
                           "Correctif : réessayez plus tard.".format(digest[:12], listing["sha256"][:12]))
    _say(None, 66, "Empreinte SHA-256 conforme : " + digest[:16] + "…")
    return data


def _from_github(root, listing):
    """(zip, what puts the code in place or None): D-F-052."""
    short = listing["commit"][:7]
    if github.cloned(root):
        _say("Téléchargement par git", 10, "Ce dossier vient de git : git prend le commit " + short)
        data = github.fetch_clone(root, listing)
        _say(None, 66, "Commit {} reçu et vérifié par git".format(short))
        return data, lambda: github.move_clone(root, listing)
    _say("Téléchargement du code", 2, "Téléchargement du commit {} sur GitHub".format(short))
    data = _download(github.package(listing), 0)
    _say("Vérification de l'empreinte", 62, "Reçu : {} Ko".format(len(data) // 1024))
    tree = github.tree_of(data)
    if tree != listing["tree"]:
        raise RuntimeError("l'empreinte du code reçu ({}…) n'est pas celle du commit ({}…) : rien n'a été modifié. Correctif : réessayez."
                           .format(tree[:12], listing["tree"][:12]))
    _say(None, 66, "Contenu conforme au commit {} : empreinte {}…".format(short, tree[:16]))
    return data, None


def _run(user, cfg, data_dir, ip, listing):
    try:
        root = U._cfg_root(SimpleNamespace(config=cfg, data_dir=data_dir))
        code_files.require_writable(root)
        data, write = _from_github(root, listing) if listing.get("commit") else (_from_site(cfg, listing), None)
        _say("Contrôles du code", 70, "Structure, syntaxe de chaque fichier…")
        with db.connect() as conn:
            ctx = SimpleNamespace(conn=conn, user=user, config=cfg, data_dir=data_dir, ip=ip, query={}, body={})
            report = U.check(U._cfg_root(ctx), data)
            if report["problems"]:
                raise RuntimeError("paquet refusé : " + " | ".join(report["problems"][:5]))
            if report["version"] != listing["latest"]:
                raise RuntimeError("le code reçu est la version {}, pas {} : rien n'a été modifié. Correctif : bouton « Vérifier "
                                   "maintenant », puis réessayez.".format(report["version"], listing["latest"]))
            _say(None, 78, "Paquet {} conforme : {} fichier(s) ajouté(s), {} modifié(s), {} retiré(s)".format(
                report["version"], len(report["added"]), len(report["changed"]), len(report["removed"])))
            _say("Essai de la nouvelle version sur une copie de vos données", 79, "Démarrage d'essai de la version " + report["version"] + "…")
            update_trial.run(((rel, report["zip"].read(info)) for rel, info in report["files"].items()), report["version"], data_dir)
            _say("Sauvegarde du code et des données, puis écriture du nouveau code", 82,
                 "Copie du code actuel et point de restauration des données…")
            result = U._apply(ctx, data, "applied", write=write, tried=True)
        _say(None, 94, "Nouveau code écrit ; copie de l'ancien : " + result["backup"])
        if result.get("restarting"):
            _say("Redémarrage du serveur", 96, "Redémarrage… la page attend la nouvelle version.", state="restarting")
        else:
            _say("Nouveau code en place : arrêtez la plateforme, puis repartez-la", 100,
                 "Dans Spyder : le carré rouge de la console, puis F5. Ensuite, rechargez cette page.", state="done")
    except Exception as exc:  # noqa: BLE001
        _say("Arrêtée", None, "Erreur : {}".format(exc), state="error", error=str(exc))


def api_start(ctx):
    permissions.require_admin(ctx.user)
    s = _settings(ctx)
    listing = s.get("listing") or {}
    if not s.get("enabled") or not listing:
        raise ApiError(409, "Versions en ligne pas encore lues. Correctif : bouton « Vérifier maintenant ».")
    newer = [v["version"] for v in _newer(listing)]
    if not newer:
        raise ApiError(409, "Ce portail est déjà à jour ({}). Correctif : rechargez la page.".format(APP_VERSION))
    read = {str(v) for v in ctx.body.get("read") or []}
    missing = [v for v in newer if v not in read]
    if missing:  # D-B-094: every version read before the update, never one click
        raise ApiError(400, "Version(s) pas encore lue(s) : {}. Correctif : cochez « Lu » sous chaque version.".format(", ".join(missing)))
    if not begin(listing["latest"]):
        raise ApiError(409, "Une mise à jour est déjà en cours. Correctif : attendez la fin, puis rechargez la page.")
    audit.log_action(ctx.conn, ctx.user["id"], "update_online_started", "update", None,
                     {"from": APP_VERSION, "to": listing["latest"], "versions": newer}, ctx.ip)
    user = {k: ctx.user[k] for k in ctx.user.keys()} if hasattr(ctx.user, "keys") else dict(ctx.user)
    threading.Thread(target=_run, args=(user, dict(ctx.config), ctx.data_dir, ctx.ip, listing), daemon=True).start()
    return _state(ctx)


def api_progress(ctx):
    permissions.require_admin(ctx.user)
    with _lock:
        return dict(_job, lines=list(_job["lines"][-40:]))


ROUTES = [
    ("GET", r"/api/admin/update/online", api_get, "admin"),
    ("PUT", r"/api/admin/update/online", api_set, "admin"),
    ("POST", r"/api/admin/update/online/check", api_check, "admin"),
    ("POST", r"/api/admin/update/online/start", api_start, "admin"),
    ("GET", r"/api/admin/update/online/progress", api_progress, "admin"),
]
