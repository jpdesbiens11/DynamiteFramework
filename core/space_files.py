"""Files a Space keeps on the server besides its attachments: the Q&A workbooks exchanged with the client
(data/qa_archives/<KEY>/, written by Goldmine, 0.7.6). They travel with the Space -- its backup, its restore under another
key, the « Données » package -- and go with it when it is deleted.
"""
import re
import shutil
from pathlib import Path

MEMBER = "qa_archives/"
NAME_RE = re.compile(r"^[A-Z0-9]{2,10}(_\d{8}-\d{6}_[A-Za-z_]+\.xlsx)$")  # the key of the Space, then the moment


def _folder(data_dir, key):
    return Path(data_dir) / "qa_archives" / key


def of_space(data_dir, key):
    """The files of the Space, in order."""
    return [p for p in sorted(_folder(data_dir, key).glob("*.xlsx")) if NAME_RE.match(p.name)]


def put_back(data_dir, key, z, prefix=MEMBER):
    """Write the files a package holds under `prefix` in the folder of the Space `key`, and name them after it. Returns how many."""
    done = 0
    for member in z.namelist():
        found = NAME_RE.match(member[len(prefix):]) if member.startswith(prefix) else None
        if found:
            target = _folder(data_dir, key) / (key + found.group(1))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read(member))
            done += 1
    return done


def forget(data_dir, key):
    shutil.rmtree(_folder(data_dir, key), ignore_errors=True)
