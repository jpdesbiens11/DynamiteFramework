"""Forge · a framework from elsewhere (0.1.0, D-F-011): the .json of « ↔ IA » exported from another Space, or from another
company, comes into this one as new artefacts. Its codes (P-1, E-4…) mean nothing here: they become temporary codes (« +P-1 »), the
links follow, and the round trip creates everything with the numbers of this Space. What was MEASURED elsewhere stays there: a
framework is a way of working, not somebody else's results."""
from core import space_ids

from .rt_dup import norm

MEASURED = ("hours_measured", "lead_measured", "measured", "quality", "trained")
THEIRS = {"trainings": ("status", "date"), "challenges": ("force", "notes")}  # how far another team is, how strong the wind blows there: here it is judged again
# FGB-5: in a file stamped by another Space, what that team did and decided, and its rates
DECIDED = {"pilots": ("stage", "decision", "learned", "start_date", "end_date"), "tools": ("status",), "processes": ("hourly_rate",)}
LEFT_OUT = {"pulses": "Satisfaction : les mesures d'une autre équipe ne sont pas reprises. Correctif : prenez votre mesure de départ."}


def _fact(item):
    """What was said, measured or supposed in another company is not known of this one, and is not ours to carry: its question stays, to be asked here.
    What was read outside holds for everybody (0.6.0, D-F-039)."""
    if item.get("level") in ("read", "extract"):
        return item
    return {k: v for k, v in item.items() if k not in ("text", "source", "url", "seen_on", "level")} if norm(item.get("question")) else None


def stamp(ctx, pid):
    """Where a file or a prompt comes from: the Space, and the installation -- another company may have a Space of the same name."""
    out = {"format": "dynamite-framework", "space": ctx.conn.execute("SELECT key FROM projects WHERE id = ?", (pid,)).fetchone()[0]}
    site = space_ids.installation(ctx)
    return dict(out, site=site) if site else out


def is_foreign(rt, doc):
    """A file stamped by another Space or another installation, or any document with codes in a Space whose Forge is still empty (its
    settings are always there)."""
    mark = doc.get("_framework")
    if isinstance(mark, dict) and mark.get("space"):
        here = stamp(rt.ctx, rt.pid)
        return mark["space"] != here["space"] or bool(mark.get("site") and here.get("site")) and mark["site"] != here["site"]
    lists = [k for k, sec in rt.sections.items() if not sec.single]
    return _coded(doc, lists) and not any(rt.records(k) for k in lists)


def _coded(doc, keys):
    return any(isinstance(i, dict) and str(i.get("code") or "+").strip()[:1] != "+" for k in keys if isinstance(doc.get(k), list) for i in doc[k])


def adopt(rt, doc):
    """(document with temporary codes and without measures, warnings)."""
    from .rt_sections import known_tests
    out, warnings = {}, []
    renamed = {}
    for key, items in doc.items():
        if key in rt.sections and isinstance(items, list) and not rt.sections[key].single:
            codes = [str(i.get("code") or "").strip() for i in items if isinstance(i, dict)]
            renamed[key] = {c: "+" + c for c in codes if c and not c.startswith("+")}
    mark = doc.get("_framework")
    stamped = isinstance(mark, dict) and bool(mark.get("space"))
    tests, lost, unknown = None, set(), {}
    if "settings" in rt.sections and isinstance(doc.get("settings"), list):
        out["settings"] = _settings(rt, doc["settings"], warnings)
    for key, items in doc.items():
        if key not in renamed:
            continue
        if key in LEFT_OUT:
            warnings.append(LEFT_OUT[key])
            continue
        if key == "facts":
            kept = [_fact(i) for i in items if isinstance(i, dict)]
            if any(k is not i for k, i in zip(kept, (i for i in items if isinstance(i, dict)))):
                warnings.append("Faits : ce qui a été dit ou mesuré dans une autre entreprise n'est pas repris. Ses questions restent, à poser ici.")
            items = [k for k in kept if k is not None]
        fields = {f.key: f for f in rt.sections[key].fields}
        out[key] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            new = {}
            for name, value in item.items():
                f = fields.get(name)
                if name == "code":
                    value = renamed[key].get(str(value or "").strip(), value)
                elif name in MEASURED or name in THEIRS.get(key, ()) or (stamped and name in DECIDED.get(key, ())):
                    continue
                elif name == "tests" and isinstance(value, list):
                    tests = known_tests(rt) if tests is None else tests
                    if stamped:  # FGB-2: TST-PRO-15 of another Space is another test, unless both come from the catalogue
                        tests = {t for t in tests if t in _catalogue(rt)}
                    lost |= {str(t) for t in value if t not in tests}
                    value = [t for t in value if t in tests]
                elif f is not None and f.ref:
                    names = renamed.get(f.ref, {})
                    if isinstance(value, list):
                        codes = [str(v).strip() for v in value]
                        unknown.setdefault(f.ref, set()).update(c for c in codes if c and c not in names and not c.startswith("+"))
                        value = [names.get(c, c) for c in codes if c in names or c.startswith("+")]  # FGB-1: O-4 there is not O-4 here
                    elif value:
                        value = names.get(str(value).strip(), "" if f.ref not in renamed else value)
                new[name] = value
            out[key].append(new)
    for ref, codes in unknown.items():
        if codes:
            warnings.append("{} cité(s) mais absent(s) du fichier, liens laissés de côté : {}. Correctif : exportez aussi cette section, ou reliez-les ici.".format(
                rt.sections[ref].label, ", ".join(sorted(codes)[:12])))
    if lost:
        warnings.append("Essais propres à l'autre Space, non repris : {}. Correctif : recréez-les ici, puis liez-les aux risques.".format(", ".join(sorted(lost)[:12])))
    return out, warnings


def _catalogue(rt):
    from modules.testing import catalog
    here = {r[0] for r in rt.ctx.conn.execute("SELECT test_id FROM testing_tests WHERE project_id = ? AND origin = 'catalog'", (rt.pid,))}
    return here or set(catalog.known_tests(rt.ctx.conn, None))


def _settings(rt, items, warnings):
    """The client and the message of the framework fill only what is still empty here; an hourly rate is never taken from another team."""
    mine = rt.records("settings")[0]
    theirs = next((i for i in items if isinstance(i, dict)), {})
    new = {k: v for k, v in theirs.items() if k not in ("code", "hourly_rate", "currency") and mine.get(k) in (None, "") and v not in (None, "")}
    if theirs.get("currency") and theirs["currency"] != mine["currency"]:
        if any(rt.records(k) for k in ("processes", "tools", "gains", "options")):
            warnings.append("Le cadre compte en {}, ce Space en {}. Correctif : convertissez ses montants.".format(theirs["currency"], mine["currency"]))
        else:
            new["currency"] = theirs["currency"]
    return [dict(new, code=mine["code"])] if new else []


def same_names(rt, doc):
    """[warning] about the processes and tools of the framework that already stand here under the same name: the person unticks them."""
    out = []
    for key in ("processes", "tools"):
        here = {norm(r["name"]): rt.sections[key].code(r) for r in rt.records(key)}
        twins = [(here[norm(i.get("name"))], str(i.get("name"))[:60]) for i in doc.get(key, []) if norm(i.get("name")) in here]
        if twins:
            out.append("{} déjà ici sous le même nom : {}. Le cadre en ajoute un deuxième. Correctif : décochez la ligne si vous n'en "
                       "voulez pas.".format(rt.sections[key].label, ", ".join("{} « {} »".format(*t) for t in twins[:8])))
    return out
