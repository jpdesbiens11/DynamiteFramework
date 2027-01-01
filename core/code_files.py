"""Putting new code in place (Admin → Update, « Site complet »): all of it, or nothing (INS-3, INS-7)."""
import logging
import os

from .errors import ApiError

log = logging.getLogger("dynamite.update")


def require_writable(root):
    """Before any copy: on a server installed with the guide, the service may only write in data/."""
    folders = [root] + [root / name for name in ("core", "modules", "static") if (root / name).is_dir()]
    if all(os.access(str(path), os.W_OK) for path in folders):
        return
    raise ApiError(409, "Ce serveur n'a pas le droit d'écrire dans le dossier du code ({0}) : c'est la protection voulue par le guide d'installation. "
                        "Rien n'a été copié ni changé. Correctif : sur le serveur, lancez « sudo -u dynamite git -C {0} pull --ff-only », puis "
                        "« sudo systemctl restart dynamite-framework ».".format(root))


def replace(root, z, files, removed):
    """`files`: {relative path: member of the zip z}. Every new file is written beside the old one first, which is where a full disk
    or a refused folder shows; then they take their place. An error in between puts the old files back."""
    parts, before, done = {}, {}, []
    try:
        for rel, info in files.items():
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            parts[rel] = target.with_suffix(target.suffix + ".part")
            parts[rel].write_bytes(z.read(info))
        for rel in list(files) + list(removed):
            before[rel] = (root / rel).read_bytes() if (root / rel).is_file() else None
        for rel, part in parts.items():
            done.append(rel)
            part.replace(root / rel)
    except Exception as exc:
        lost = _put_back(root, parts, before, done)
        log.exception("New code not put in place")
        raise ApiError(500, "La mise à jour du code s'est arrêtée ({}). {} Correctif : vérifiez la place sur le disque et les droits du dossier {}, "
                            "puis recommencez.".format(exc, "L'ancien code est resté en place, complet." if not lost else
                                                       "Ces fichiers n'ont pas pu être remis : {} ; reprenez-les dans la copie data/updates/backups/.".format(
                                                           ", ".join(lost[:10])), root))
    for rel in removed:  # code only: data/ is never listed by code_files()
        try:
            (root / rel).unlink()
        except OSError:
            log.warning("Old code file not removed: %s", rel)


def _put_back(root, parts, before, done):
    lost = []
    for part in parts.values():
        try:
            part.unlink(missing_ok=True)
        except OSError:
            pass
    for rel in done:
        try:
            if before[rel] is None:
                (root / rel).unlink(missing_ok=True)
            elif (root / rel).read_bytes() != before[rel]:
                (root / rel).write_bytes(before[rel])
        except OSError:
            lost.append(rel)
    return lost
