"""The online update read from the project's public repository (0.7.1, D-F-052), when no « release_site » is given.

Three addresses, only when an administrator asks: the last commit of the branch « main », the list of the versions at that
commit (docs/versions.json), then the code at that commit. What is installed is the commit that was shown, even if the branch
moved since, and its content is compared with the fingerprint git gives it (the « tree »).

A folder cloned with git is updated by git itself: writing the files there would make the next « git pull » refuse."""
import hashlib
import io
import json
import os
import re
import subprocess
import zipfile

from . import release
from .errors import ApiError

REPO = release.SITE.split("github.com/")[1]
BRANCH = "main"
API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"
CODE = "https://codeload.github.com"
CLONE = release.SITE + ".git"
VERSIONS = "docs/versions.json"
COMMIT_RE = re.compile(r"[0-9a-f]{40}")
GIT_TIMEOUT = 180


def listing(fetch):
    """What api_check keeps: {latest, date, versions, commit, tree}. fetch(url) opens an address over HTTPS."""
    try:
        with fetch("{}/repos/{}/commits/{}".format(API, REPO, BRANCH)) as r:
            head = json.loads(r.read(4 * 1024 * 1024).decode("utf-8"))
        commit, tree = head["sha"], head["commit"]["tree"]["sha"]
        if not COMMIT_RE.fullmatch(commit) or not COMMIT_RE.fullmatch(tree):
            raise ValueError("numéro de commit illisible")
        with fetch("{}/{}/{}/{}".format(RAW, REPO, commit, VERSIONS)) as r:
            versions = json.loads(r.read(2 * 1024 * 1024).decode("utf-8"))["versions"]
        latest = max(versions, key=lambda v: release.version_tuple(v["version"]))
        return {"latest": latest["version"], "date": latest.get("date", ""), "versions": versions, "commit": commit, "tree": tree}
    except Exception as exc:  # noqa: BLE001 -- the message names the cause and the fix
        raise ApiError(502, "GitHub n'a pas donné la liste des versions ({}). Correctif : vérifiez l'accès Internet du serveur et réessayez "
                            "dans quelques minutes, ou téléchargez le code dans le dépôt ({}), puis « Vérifier un zip de mise à jour… »."
                            .format(exc, release.SITE))


def package(listed):
    return "{}/{}/zip/{}".format(CODE, REPO, listed["commit"])


def tree_of(data):
    """The fingerprint git gives to the content of a zip made by GitHub (one folder around everything)."""
    root = {}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for info in z.infolist():
            parts = info.filename.split("/")[1:]
            if info.is_dir() or not parts:
                continue
            unix = info.external_attr >> 16
            mode = b"120000" if unix & 0o170000 == 0o120000 else b"100755" if unix & 0o111 else b"100644"
            folder = root
            for name in parts[:-1]:
                folder = folder.setdefault(name, {})
            folder[parts[-1]] = (mode, _object(b"blob", z.read(info)))
    return _tree(root).hex()


def _object(kind, body):
    return hashlib.sha1(kind + b" " + str(len(body)).encode() + b"\0" + body).digest()


def _tree(folder):
    rows = []
    for name, item in folder.items():
        raw = name.encode("utf-8")
        mode, digest = (b"40000", _tree(item)) if isinstance(item, dict) else item
        rows.append((raw + b"/" if isinstance(item, dict) else raw, mode + b" " + raw + b"\0" + digest))
    return _object(b"tree", b"".join(row for _key, row in sorted(rows)))


def cloned(root):
    return (root / ".git").exists()


def _git(root, *args):
    try:
        done = subprocess.run(["git", "-C", str(root)] + list(args), stdin=subprocess.DEVNULL, capture_output=True, timeout=GIT_TIMEOUT,
                              env=dict(os.environ, GIT_TERMINAL_PROMPT="0", LC_ALL="C"))
    except FileNotFoundError:
        raise RuntimeError("git est introuvable, et ce dossier en vient ({}). Correctif : installez git, puis réessayez.".format(root))
    except subprocess.TimeoutExpired:
        raise RuntimeError("git n'a pas répondu en {} secondes. Correctif : vérifiez l'accès Internet, puis réessayez.".format(GIT_TIMEOUT))
    return done


def _must(root, *args):
    done = _git(root, *args)
    if done.returncode:
        raise RuntimeError("git {} a échoué dans {} : {}. Correctif : corrigez ce que git signale dans ce dossier, puis réessayez.".format(
            args[0], root, done.stderr.decode("utf-8", "replace").strip()[-400:].rstrip(".")))
    return done.stdout


def fetch_clone(root, listed):
    """The code of the commit as a zip, brought by git; refused before any change when git could not move forward alone."""
    edited = _must(root, "status", "--porcelain", "--untracked-files=no").decode("utf-8", "replace").splitlines()
    if edited:
        raise RuntimeError("{} fichier(s) du code ont été modifiés dans {} : {}. Correctif : « git stash » dans ce dossier les met de côté "
                           "sans les perdre, puis réessayez.".format(len(edited), root, ", ".join(line[3:] for line in edited[:5])))
    _must(root, "fetch", "--quiet", CLONE, BRANCH)
    if _git(root, "merge-base", "--is-ancestor", "HEAD", listed["commit"]).returncode:
        raise RuntimeError("le dossier {} a des commits qui ne sont pas dans la version publiée. Correctif : « git switch {} » dans ce "
                           "dossier, puis réessayez.".format(root, BRANCH))
    return _must(root, "archive", "--format=zip", "--prefix=code/", listed["commit"])


def move_clone(root, listed):
    _must(root, "merge", "--quiet", "--ff-only", listed["commit"])
