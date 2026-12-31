"""[[CODE]] links from artefact to artefact (0.60.144, D-O-157).

Every artefact of a Space has a code that stays: a page PG-7, a test TST-PRO-02, a requirement or a ticket EQP-14, a process P-2,
a step E-7, an activity A-12, a tool O-3, a risk R-3, a DFMEA row D-18, a function F12 of Diamond, a brick CB-4, a concept sheet
CB-4.2… Any free text may cite one between double brackets, [[TST-PRO-02]] or [[E-7|l'étape « Vérifier »]]: the screens turn it into
a link (static/js/tools/xref.js), the pages of Dynamite store it as a link to #/xref/<KEY>/<CODE>.
Forge and Diamond number their own artefacts, so P-1, R-3, D-7 or S-2 may name one of each (0.4.0, D-F-032): on a page of Diamond
the code is Diamond's, everywhere else Forge's; the other one is cited with its module, [[diamond:R-3]] or [[forge:R-3]],
and stands in the index under the key of its module, « diamond:R-3 » (core/address.py). This file finds what a code names:
  GET /api/xref?space=KEY            {codes: {CODE: [kind, label, href, focus]}} -- the index of the Space (the reader's rights)
  GET /api/xref?space=KEY&code=P-2   the one artefact (404 when the code names nothing)
  ?from=diamond | forge              the module whose codes come first (default forge)
href is the address of the screen; focus, when set, is the text the pointer frames once the screen is drawn (DA.pointTo).
"""
from . import address, permissions
from .errors import ApiError

KINDS = {"pages": "Page", "tests": "Test", "requirements": "Requirement", "tickets": "Ticket"}
MODULES = ("headframe", "diamond")  # each numbers its own artefacts


def _space(ctx, key):
    key = str(key or "").strip().upper()
    for p in permissions.visible_projects(ctx.conn, ctx.user):
        if p["key"] == key:
            return p
    raise ApiError(404, "Space « {} » introuvable ou non accessible. Correctif : choisissez un Space de la liste.".format(key or "—"))


def _safe(fn):
    try:
        return fn()
    except Exception:  # a module turned off or absent: its codes are simply not in the index
        return []


def index(ctx, pid, key, first="headframe"):
    """{CODE: [kind, label, href, focus]} of everything the reader may see in the Space. A code that both modules use names the
    artefact of `first`; the other one stands under « module:CODE »."""
    conn, out = ctx.conn, {}
    for r in _safe(lambda: conn.execute("SELECT id, title FROM dynamite_pages WHERE project_id = ?", (pid,)).fetchall()):
        out["PG-{}".format(r["id"])] = ["Page", r["title"], "#/dynamite/{}/page/{}".format(key, r["id"]), ""]
    for r in _safe(lambda: conn.execute("SELECT test_id, title FROM testing_tests WHERE project_id = ?", (pid,)).fetchall()):
        out[r["test_id"]] = ["Test", r["title"], "#/testing/{}/test/{}".format(key, r["test_id"]), ""]
    for r in _safe(lambda: conn.execute("SELECT i.number, i.title, t.is_requirement FROM agile_issues i JOIN agile_issue_types t "
                                        "ON t.id = i.type_id WHERE i.project_id = ?", (pid,)).fetchall()):
        tab = "goldmine" if r["is_requirement"] else "agile"
        out["{}-{}".format(key, r["number"])] = ["Requirement" if r["is_requirement"] else "Ticket", r["title"],
                                                  "#/{}/{}/issue/{}".format(tab, key, r["number"]), ""]
    for module in sorted(MODULES, key=lambda m: m != first):
        out.update(_artefacts(ctx, pid, key, module, out))
    return out


def _artefacts(ctx, pid, key, module, taken):
    """The artefacts of Forge or of Diamond: what each of their « ↔ IA » sections holds."""
    from importlib import import_module
    rt = import_module("modules.{}.rt".format(module))
    trip = rt.RoundTrip(ctx, pid)
    out = {}
    for sec in trip.sections.values():
        if not sec.listed or not sec.pages or getattr(sec, "single", False):  # the settings are no artefact: « CLIENT » stays a word
            continue
        for rec in _safe(lambda: trip.records(sec.key)):
            code = sec.code(rec)
            if not code or code in out:
                continue
            page = sec.pages[0]
            whole = page == "chars"  # a characteristic of Diamond has its own address: nothing to frame
            href = "#/{}/{}/{}".format(address.address_of(module), key, page) + ("/" + code if whole else "")
            name = "{}:{}".format(module, code) if code in taken else code
            out[name] = [sec.label, rt._label(sec, None, rec), href, "" if whole else code]
    return out


def api_index(ctx):
    project = _space(ctx, ctx.query.get("space"))
    first = address.key_of(ctx.query.get("from"))
    first = first if first in MODULES else MODULES[0]
    codes = index(ctx, project["id"], project["key"], first)
    code = str(ctx.query.get("code") or "").strip()
    module, cut, rest = code.partition(":")
    module = address.key_of(module)  # « forge:R-3 » is « headframe:R-3 » in the index, and « R-3 » when this module comes first
    code = rest if cut and module == first else module + cut + rest
    if code:
        hit = codes.get(code) or next((v for c, v in codes.items() if c.upper() == code.upper()), None)
        if not hit:
            raise ApiError(404, "« {} » ne nomme aucun artéfact du Space {}. Correctif : vérifiez le code (une page PG-…, un test "
                                "TST-…, un ticket {}-…, un processus P-…, une fonction F…).".format(code[:40], project["key"], project["key"]))
        return {"space": project["key"], "code": code, "kind": hit[0], "label": hit[1], "href": hit[2], "focus": hit[3]}
    return {"space": project["key"], "codes": codes}


ROUTES = [
    ("GET", r"/api/xref", api_index, "user"),
]
