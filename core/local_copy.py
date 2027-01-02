"""« Garder une copie complète » (0.7.2, D-F-053): the Framework and the data in another folder of this computer, ready to start.

Made by core/update_auto.py at the start, after each new version, and within the hour when something was saved. The database is an exact
copy; the other files are written only when they changed. Nothing of the data is ever erased there, and nothing leaves the computer.
Left out: the logs, the restore points and the downloaded updates. A folder that holds something else, or a copy somebody has started
and used, is never written over."""
import datetime as dt
import json
import os
import shutil
import sqlite3
from pathlib import Path

from . import APP_VERSION, db
from .errors import ApiError

MARK = ".dynamite-copie.json"
LEFT_OUT = {"logs", "restore_points", "updates"}


def default(root):
    return str(root.parent / (root.name + "-copie"))


def folder(text, root, data_dir):
    """The folder an administrator typed, or an ApiError saying what to change."""
    path = Path(os.path.expanduser(str(text or "").strip()))
    if not path.is_absolute():
        raise ApiError(400, "Dossier « {} » refusé : il faut son adresse complète. Correctif : par exemple {}".format(text, default(root)))
    path = path.resolve()
    for own in (root.resolve(), Path(data_dir).resolve()):
        if path == own or own in path.parents or path in own.parents:
            raise ApiError(400, "Dossier « {} » refusé : il contient la plateforme, ou il est dedans. Correctif : par exemple {}".format(path, default(root)))
    if not path.parent.is_dir():
        raise ApiError(400, "Dossier « {} » refusé : {} n'existe pas. Correctif : créez-le, ou choisissez un autre endroit.".format(path, path.parent))
    if path.exists() and not (path.is_dir() and ((path / MARK).is_file() or not any(path.iterdir()))):
        raise ApiError(409, "Dossier « {} » refusé : il contient déjà autre chose, qui serait écrasé. Correctif : choisissez un dossier vide ou "
                            "nouveau.".format(path))
    return path


def make(text, root, data_dir):
    """Bring the copy up to date; returns its folder."""
    from . import update  # update_online imports this module
    path, data_dir = folder(text, root, data_dir), Path(data_dir)
    mark = json.loads((path / MARK).read_text("utf-8")) if (path / MARK).is_file() else {}
    base = path / "data" / Path(db._db_path).name
    if "database" in mark and base.exists() and _stamp(base) != mark.get("database"):
        raise RuntimeError("la copie {} a servi depuis : elle n'est pas écrasée. Correctif : choisissez un autre dossier.".format(path))
    (path / "data").mkdir(parents=True, exist_ok=True)
    if os.name == "posix":
        os.chmod(path, 0o700)  # the accounts and the settings are in it
    if not mark:  # ours from now on, even if the copy stops half-way
        _mark(path, {"code": []})
    code = update.code_files(root)
    for rel in code:
        _file(root / rel, path / rel)
    for rel in set(mark.get("code") or []) - set(code):  # an old code file, written by an earlier copy
        (path / rel).unlink(missing_ok=True)
    for source in sorted(data_dir.rglob("*")):
        rel = source.relative_to(data_dir)
        if rel.parts[0] in LEFT_OUT or rel.name.startswith(Path(db._db_path).name) or source.is_symlink() or not source.is_file():
            continue
        _file(source, path / "data" / rel)
    _mark(path, {"code": code})  # stopped here, the next turn starts again
    _database(base)
    _mark(path, {"code": code, "database": _stamp(base), "version": APP_VERSION, "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M")})
    return path


def _stamp(path):
    wal = Path(str(path) + "-wal")
    info = path.stat()
    return [info.st_size, info.st_mtime_ns, wal.exists()]


def _mark(path, content):
    (path / MARK).write_text(json.dumps(content, ensure_ascii=False), "utf-8")


def _file(source, target):
    try:
        new = source.stat()
        if target.exists() and (target.stat().st_size, target.stat().st_mtime_ns) == (new.st_size, new.st_mtime_ns):
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        part = target.with_name(target.name + ".part")
        shutil.copy2(source, part)
        part.replace(target)
    except FileNotFoundError:  # erased meanwhile: a working file
        pass


def _database(target):
    part = target.with_name(target.name + ".part")
    src, out = sqlite3.connect(str(db._db_path), timeout=10), sqlite3.connect(str(part))
    try:
        src.backup(out)
        out.execute("PRAGMA journal_mode=DELETE")
    finally:
        out.close()
        src.close()
    part.replace(target)
