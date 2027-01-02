"""A new version is started once on a copy of the data before it takes the place of the other one (0.7.2, D-F-053).

Copy of the database and of the settings, a free port of this computer only, no certificate; the migrations run there. Everything is
in data/updates/, and leaves with the trial."""
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from . import db

WAIT = 120  # seconds
APART = ("host", "port", "tls_cert", "tls_key", "tls_client_ca", "tls_client_required", "tls_client_crl", "http_redirect_port", "lan_share",
         "trusted_proxies", "code_root")  # what only the real place has
SUPERVISED = "DYNAMITE_SUPERVISED"  # set by lancer_dev.py


def run(files, version, data_dir):
    """`files`: (relative path, bytes) of the code to try. Raises RuntimeError, with the last lines of the server, when the new version does not answer."""
    updates = Path(data_dir) / "updates"
    updates.mkdir(parents=True, exist_ok=True)
    size = Path(db._db_path).stat().st_size
    if shutil.disk_usage(str(updates)).free < size * 2.2 + 80 * 1024 * 1024:  # this copy, then the restore point
        raise RuntimeError("disque presque plein : pas de place pour essayer la nouvelle version. Rien n'a été modifié. Correctif : libérez de la "
                           "place sur le disque de {}, puis recommencez.".format(updates))
    with tempfile.TemporaryDirectory(prefix="essai-", dir=str(updates), ignore_cleanup_errors=True) as tmp:
        code, data = Path(tmp) / "code", Path(tmp) / "data"
        data.mkdir()
        for rel, content in files:
            (code / rel).parent.mkdir(parents=True, exist_ok=True)
            (code / rel).write_bytes(content)
        _copy_data(Path(data_dir), data)
        _start(code, data, version)


def _copy_data(source, target):
    src, out = sqlite3.connect(str(db._db_path), timeout=10), sqlite3.connect(str(target / Path(db._db_path).name))
    try:
        src.backup(out)
    finally:
        out.close()
        src.close()
    settings = source / "config.json"
    if settings.exists():
        kept = {k: v for k, v in json.loads(settings.read_text("utf-8-sig")).items() if k not in APART}
        (target / "config.json").write_text(json.dumps(kept), "utf-8")


def _start(code, data, version):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    env = {k: v for k, v in os.environ.items() if k != SUPERVISED}
    said = data.parent / "said.txt"
    with said.open("wb") as out:
        child = subprocess.Popen([sys.executable, "-B", str(code / "app_dynamite_framework.py"), "--host", "127.0.0.1", "--port", str(port),
                                  "--data-dir", str(data)], cwd=str(code), env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=out)
        try:
            limit = time.monotonic() + WAIT
            while time.monotonic() < limit and child.poll() is None:
                if _version(port) == version:
                    return
                time.sleep(0.2)
        finally:
            child.kill()
            child.wait()
    lines = said.read_text("utf-8", "replace").strip().splitlines()
    raise RuntimeError("la version {} ne démarre pas sur une copie de vos données : {}. Rien n'a été modifié, la version en place continue."
                       .format(version, " / ".join(lines[-3:])[-400:] or "aucune réponse en {} secondes".format(WAIT)))


def _version(port):
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open("http://127.0.0.1:{}/api/about".format(port), timeout=2) as r:
            return json.loads(r.read()).get("version")
    except (OSError, ValueError):
        return None
