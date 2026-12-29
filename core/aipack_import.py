"""« Paquet IA » of a Space (0.60.144, D-O-157): the package handed back by the AI -- read, previewed, applied.

POST /api/aipack/<KEY>/import   body: the .zip (or a .json / the pasted answer, as text)
  ?mode=preview (default)  one line per item: Nouveau / Modifié / Identique / Refusé, the changes field by field, the [[CODE]] links
                           that name nothing; every line rehearsed through the route of its screen (a savepoint, rolled back)
  ?mode=apply&skip=…&confirm=…   the ticked lines, in one transaction, after a backup of the Space. skip: ids of lines ticked by
                           default that the person unticked; confirm: ids of lines unticked by default (a change of an existing item,
                           a probable duplicate) that she ticked.
An item missing from the answer is never removed; a change of an existing item starts unticked.
The answer is read by core/aipack_read.py (data, Markdown / Word / HTML pages, pictures, PDF, English); its English
goes to the Space's dictionary (core/aipack_i18n.py).
"""
from collections import Counter

from . import audit
from .errors import ApiError


# ---------------------------------------------------------------- preview / apply

def _public(entries):
    return [{k: v for k, v in e.items() if not k.startswith("_")} for e in entries]


def _ids(raw):
    return {x for x in str(raw or "").split(",") if x}


def run(ctx, project):
    from . import aipack, aipack_i18n, aipack_links, aipack_read, xref
    from modules.headframe import rt as engine
    pid = project["id"]
    got = aipack_read.read(ctx, project["key"])
    doc, files, warnings = got["doc"], got["files"], got["warnings"]
    rt = aipack.trip(ctx, pid)
    rt.temp["_files"] = files
    entries, said = engine.plan(rt, doc, removals=False, updates=False)
    warnings += said
    known = set(xref.index(ctx, pid, project["key"]))
    for code, where in sorted(aipack_links.unknown(rt, doc, known).items()):
        warnings.append("Lien [[{}]] : ce code ne nomme rien dans le Space ni dans le paquet (cité dans {}). Il restera un lien vers "
                        "« introuvable » jusqu'à ce que l'artéfact existe.".format(code, ", ".join(where[:3])))
    tr_lines, tr_added, tr_changed = aipack_i18n.plan(ctx, pid, got["i18n"])
    labels = {k: rt.sections[k].label for k in {e["section"] for e in entries}}
    rt.temp["_dry"] = True
    engine.apply(rt, entries, set(), dry=True)  # the rehearsal: what the screens' routes refuse, refused now
    rt.temp.pop("_dry")
    if ctx.query.get("mode") != "apply":
        # 0.60.145 (D-O-158): the English of the package, so that an English screen shows the preview in English
        return dict(_preview(entries, warnings, labels), translations=tr_lines, english=dict(tr_added, **tr_changed))
    skip = _ids(ctx.query.get("skip"))
    forced = _ids(ctx.query.get("confirm"))
    skip |= {e["id"] for e in entries if e["kind"] in ("new", "update") and not e["default"] and e["id"] not in forced}
    todo = [e for e in entries if e["kind"] in ("new", "update") and e["id"] not in skip]
    tr_todo = [x for x in tr_lines if (x["kind"] == "new" and x["id"] not in skip) or (x["kind"] == "update" and x["id"] in forced)]
    if not todo and not tr_todo:
        raise ApiError(400, "Rien à appliquer : toutes les lignes sont identiques, refusées ou décochées.")
    from . import backup
    saved = backup.before_import(ctx, pid)
    with audit.source("ai"):  # « Changements » of the Space: written by the AI (0.60.120, D-O-133)
        live = aipack.trip(ctx, pid)
        live.temp["_files"] = files
        done = engine.apply(live, entries, skip)
        aipack_links.rewrite(live, aipack_links.pending(entries, skip))
        resolve = lambda pairs: {aipack_links.resolve_text(live, fr): aipack_links.resolve_text(live, en) for fr, en in pairs.items()}
        translated = aipack_i18n.apply(ctx, pid, resolve(tr_added), resolve(tr_changed), skip, forced) \
            if any(x["kind"] in ("new", "update") for x in tr_lines) else 0
        counts = Counter(e["kind"] for e in entries)
        audit.log_action(ctx.conn, ctx.user["id"], "aipack_import", "project", pid,
                         dict(done, refused=counts.get("refused", 0), sections=sorted(labels), backup=saved, translations=translated), ctx.ip)
    return {"mode": "apply", "applied": {k: done.get(k, 0) for k in ("new", "update")}, "refused": counts.get("refused", 0),
            "backup": saved, "translations": translated, "warnings": warnings}


def _preview(entries, warnings, labels):
    from .aipack_i18n import LABEL
    counts = Counter(e["kind"] for e in entries)
    return {"mode": "preview", "entries": _public(entries), "counts": {k: counts.get(k, 0) for k in ("new", "update", "same", "refused")},
            "warnings": warnings, "labels": dict(labels, translations=LABEL), "sheets": []}
