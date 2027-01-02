"""DEMO: the learning project (D-B-024) -- a sandbox that walks a new user
through the platform in the same order as the Help path (#/help/<chapter>).

Created once at start-up, through the same API handlers a user would call
(local_api), so everything is validated and journalled:
- Agile: epic « Parcours DEMO » + one ticket per step (Étape 1 … 15, modules/help/tour.py);
- Dynamite: the home page becomes the hub of the path; child pages hold the
  exercises (first page, AI import) and a syntax cheat sheet;
- Forge: the fictitious simulation team (demo_framework.py);
- Exploration: a four-week onboarding plan;
- Generator: an example reference (the user guide);
- Timesheet: closed (the time sheet exercise uses the team Space and a time code of the PDP).
Every active user becomes an editor at creation; later accounts join from
the Help screen (« Rejoindre DEMO »).
"""
from core import audit, db, permissions
from core.address import address_of
from core.errors import ApiError

from .local_api import LocalApi

KEY = "DEMO"
NAME = "DÉMO — une équipe fictive de simulation numérique, bac à sable et formation"
HOME_TITLE = "DÉMO — Bienvenue"
DESCRIPTION = ("Un exemple complet et fictif : une équipe qui programme des solveurs (thermique, vibration, CFD) fait entrer l'IA dans ses "
               "processus. Forge montre l'avant et l'après, la vague en cours, les pilotes, les gains, la satisfaction et les risques "
               "avec leurs essais. Avec le parcours guidé de chaque outil et la bibliothèque de référence. Un bac à sable : rien ici ne "
               "touche aux vrais Spaces.")
HUB_MARK = "La démo est une entreprise fictive."

from .tour import STEPS, TOPIC_CODES, WEEKS, number, ticket_fields  # noqa: E402,F401 (0.47.0: order of the tour)


def _t(text, *marks):
    node = {"type": "text", "text": text}
    if marks:
        node["marks"] = list(marks)
    return node


def _link(text, href):
    return _t(text, {"type": "link", "href": href})


def _p(*nodes):
    return {"type": "paragraph", "content": [n if isinstance(n, dict) else _t(n) for n in nodes]}


def _h(level, text):
    return {"type": "heading", "level": level, "content": [_t(text)]}


def _panel(kind, *blocks):
    return {"type": "panel", "kind": kind, "content": list(blocks)}


def _cells(row):
    return [[c] if isinstance(c, dict) else ([_t(c)] if c else []) for c in row]


def _table(header, *rows):
    return {"type": "table", "header": True, "rows": [_cells(header)] + [_cells(r) for r in rows]}


def _doc(*blocks):
    return {"type": "doc", "content": list(blocks)}


SAMPLE_MARKDOWN = """## Compte rendu — Review du prototype 3

**Décision :** on garde l'élément chauffant actuel.

- [x] Température de la buse mesurée
- [ ] Test de Thermal Cut-off

| Paramètre | Valeur |
|---|---|
| Nominal Voltage | 120 V |

> [!WARNING]
> Surface chaude : ne pas toucher la buse."""


def project_id(conn):
    row = conn.execute("SELECT id FROM projects WHERE key = ?", (KEY,)).fetchone()
    return row["id"] if row else None


def ensure(ctx):
    pid = project_id(ctx.conn)
    if pid is not None:
        from . import tour
        return tour.sync(ctx, pid, build_hub)  # 0.47.0: the tour of the site reaches an existing DEMO
    return ensure_space(ctx)


def ensure_space(ctx):
    """0.60.41 (D-O-050): DEMO with its sandbox content, created by whichever start-up hook needs it first (it is
    also the library of reference content, see reference.py)."""
    pid = project_id(ctx.conn)
    if pid is not None:
        return pid
    from core import admin
    from modules.timesheet import manage as timesheet
    pid = admin.create_project_record(ctx, KEY, NAME, DESCRIPTION)["id"]
    api = LocalApi(ctx)
    tickets = _agile(api, pid)
    _dynamite(api, pid, tickets)
    _exploration(api, pid)
    api.post("/api/codex/p/{}/refs".format(pid), {"doc_type": "MAN", "step": "03", "sub": "00",
                                                  "system_code": "DEMO", "revision": 1,
                                                  "title": "Guide de prise en main de la plateforme"})
    timesheet.save_settings(ctx.conn, pid, organism="Interne", enabled=False)
    for user in ctx.conn.execute("SELECT id FROM users WHERE is_active = 1 AND is_admin = 0").fetchall():
        ctx.conn.execute("INSERT OR IGNORE INTO memberships (user_id, project_id, role) VALUES (?, ?, 'editor')",
                         (user["id"], pid))
    return pid


def _agile(api, pid):
    base = "/api/agile/p/{}".format(pid)
    types = {t["icon_key"]: t for t in api.get(base + "/meta")["types"] if t["bucket"] == "agile"}
    epic = api.post(base + "/issues", {"type_id": types["epic"]["id"], "title": "Parcours DEMO", "priority": "high",
                                       "description": "Les {} étapes de la prise en main, dans l'ordre du guide Help.".format(len(STEPS))})
    tickets = []
    for n, (chapter, title, exercise) in enumerate(STEPS, start=1):
        tickets.append(api.post(base + "/issues", dict(ticket_fields(n, chapter, title, exercise), type_id=types["task"]["id"],
                                                       priority="medium", parent_number=epic["number"])))
    return tickets


def build_hub(tickets):
    """Wiki home of DEMO: the path table (one row per step, in the order of the tour) and the first tickets."""
    rows = [[str(n), title, _link("Chapitre {}".format(n), "#/help/" + address_of(chapter)), tickets[n - 1]["key"]]
            for n, (chapter, title, _ex) in enumerate(STEPS, start=1)]
    return _doc(
        _panel("success", _p(_t(HUB_MARK, "bold"), " Une équipe qui programme des logiciels de simulation (éléments finis et CFD) "
                             "veut que l'IA l'aide sans perdre la confiance de ses clients. Commencez dans ",
                             _link("Forge", "#/forge/{}/overview".format(KEY)), " : l'échafaudage de ses processus, puis l'",
                             _link("avant / après", "#/forge/{}/compare".format(KEY)), ", les ",
                             _link("priorités", "#/forge/{}/priorities".format(KEY)), " et les ",
                             _link("risques", "#/forge/{}/risks".format(KEY)), " avec leurs essais dans Testing. Tous les noms et "
                             "tous les chiffres sont inventés.")),
        _panel("info", _p(_t("Un bac à sable.", "bold"), " Suivez aussi le parcours guidé, étape par étape, avec le guide ",
                          _link("Help", "#/help"), " ouvert à côté : rien ici ne touche aux vrais Spaces. Un administrateur "
                          "cache la démo pour tous (⚙ Admin → Spaces) quand le vrai travail commence.")),
        {"type": "toc"},
        _h(1, "Le parcours en {} étapes".format(len(STEPS))),
        _table(["Étape", "Ce que vous apprenez", "Aide", "Ticket"], *rows),
        _panel("success", _p("Dans Timesheet, chaque séance de travail se déclare sur le Space de votre équipe, avec le "
                             "code de temps : ", _t("T-01 … T-06", "bold"), " pour changer un processus, ", _t("A-01 … D-21", "bold"), " pour concevoir un produit.")),
        _h(1, "Vos tickets de parcours"),
        *[{"type": "ticket", "key": t["key"]} for t in tickets[:3]],
        _p("… et les suivants dans ", _link("Agile → DEMO", "#/agile/{}/backlog".format(KEY)), "."),
        _h(1, "Pages d'exercice"),
        {"type": "children"})


def _dynamite(api, pid, tickets):
    base = "/api/dynamite/p/{}/pages".format(pid)
    home = api.get(base)["pages"][0]
    page = api.get(base + "/{}".format(home["id"]))["page"]
    hub = build_hub(tickets)
    api.put(base + "/{}".format(home["id"]), {"title": HOME_TITLE, "body": hub,
                                               "base_version": page["version"], "note": "Parcours DEMO"})
    api.post(base, {"title": "Exercice — Ma première page", "parent_id": home["id"], "body": _doc(
        _panel("note", _p("Étape {} du parcours — ".format(number("dynamite")), _link("Aide : Dynamite", "#/help/dynamite"))),
        _h(1, "To Do"),
        {"type": "ordered_list", "items": [[_p(x)] for x in (
            "Sur cette page, cliquez « + Sous-page » et nommez-la « Page de <votre prénom> ».",
            "Dans votre page : ajoutez un tableau (menu « / »), un status coloré et le bloc Ticket de cette étape.",
            "Cliquez « ✨ Importer d'une IA », collez le Markdown ci-dessous, vérifiez l'aperçu puis insérez.",
            "Enregistrez (Ctrl+S), puis ouvrez « Historique » pour voir vos versions.")]},
        {"type": "ticket", "key": tickets[number("dynamite") - 1]["key"]},
        _h(1, "Markdown d'exemple à importer"),
        {"type": "code", "lang": "markdown", "text": SAMPLE_MARKDOWN},
        _h(1, "Ce que donne le résultat"),
        _table(["Élément", "Exemple"], ["Status", {"type": "status", "text": "IN PROGRESS", "color": "blue"}],
               ["Couleur", _t("texte en rouge", {"type": "color", "color": "red"})]),
        _panel("warning", _p("Pour la vraie documentation, travaillez dans le Space Dynamite de votre projet.")))})
    api.post(base, {"title": "Aide-mémoire — syntaxe du mode Source", "parent_id": home["id"], "body": _doc(
        _p("Le mode Source de l'éditeur accepte cette syntaxe courte (même résultat que l'éditeur visuel) :"),
        _table(["Syntaxe", "Résultat"],
               ["# Titre / ## Sous-titre / ### Level 3", "Titres"],
               ["**gras**  *italique*  __souligné__  ~~barré~~  `code`", "Mise en forme"],
               ["[texte](https://…)  ou  [texte](#/dynamite/CLE)", "Lien externe ou interne"],
               ["- élément   /   1. élément", "Listes (deux espaces devant « - » : une liste dans la liste)"],
               ["fin de ligne \\", "Retour à la ligne dans le même paragraphe (dans un tableau : <br>)"],
               ["\\*   \\_   \\[   …", "Le signe tel quel, sans mise en forme"],
               ["> citation", "Citation"],
               ["```langage … ```", "Bloc de code"],
               ["```mermaid … ```  (flowchart, sequenceDiagram, stateDiagram)", "Diagramme dessiné ; « Voir le code » pour l'auditer ; gardé en image dans les exports PDF et Word, le code dessous"],
               [":::info … :::  (info, note, warning, success)", "Panneau"],
               ["[[CLE-12]] seul sur sa ligne", "Bloc Ticket vivant"],
               ["{{red:texte}}  /  {{status:green:DONE}}", "Couleur / status"],
               ["[[toc]]  /  [[sous-pages]]", "Table des matières / sous-pages"],
               ["---", "Séparateur"]))})


def _exploration(api, pid):
    base = "/api/exploration/p/{}".format(pid)
    weeks = WEEKS
    for code, phase, title, description, pred in weeks:
        api.post(base + "/tasks", {"code": code, "phase": phase, "title": title, "description": description,
                                   "duration_weeks": 1, "predecessors": pred})
    api.post(base + "/tasks", {"code": "FIN", "phase": "Semaine 4", "title": "Prise en main terminée",
                               "duration_weeks": 0, "predecessors": "S4"})


# --------------------------------------------------------------------------
# API for the Help screen
# --------------------------------------------------------------------------
def api_status(ctx):
    pid = project_id(ctx.conn)
    if pid is None:
        return {"project": None}
    role = permissions.project_role(ctx.conn, ctx.user, pid)
    rows = ctx.conn.execute(
        "SELECT i.number, i.title, s.name AS status FROM agile_issues i JOIN agile_statuses s ON s.id = i.status_id "
        "WHERE i.project_id = ? AND i.title LIKE 'Étape %' ORDER BY i.number", (pid,)).fetchall()
    from .tour import step_tickets
    by_chapter = {chapter: {"key": t["key"], "number": t["number"]} for chapter, t in step_tickets(ctx.conn, pid).items()}
    steps = {}
    for r in rows:
        try:
            n = int(r["title"].split(" ")[1])
        except (IndexError, ValueError):
            continue
        steps[n] = {"key": "{}-{}".format(KEY, r["number"]), "number": r["number"], "status": r["status"]}
    for chapter, t in by_chapter.items():  # 0.47.0: the Help screen finds the exercise by chapter, whatever its number
        t["status"] = next((s["status"] for s in steps.values() if s["number"] == t["number"]), "")
    from . import module_docs_pages  # 0.60.45 (D-O-054): the module documentation pages, for the Help screen
    return {"project": {"id": pid, "key": KEY, "name": NAME}, "role": role, "member": role is not None, "steps": steps,
            "by_chapter": by_chapter, "docs": module_docs_pages.ids(ctx.conn)}


def api_join(ctx):
    pid = project_id(ctx.conn)
    if pid is None:
        raise ApiError(404, "Le projet DEMO n'existe pas encore. Correctif : redémarrez le serveur, il le crée au démarrage.")
    if permissions.project_role(ctx.conn, ctx.user, pid) is None:
        ctx.conn.execute("INSERT INTO memberships (user_id, project_id, role) VALUES (?, ?, 'editor')", (ctx.user["id"], pid))
        audit.log_action(ctx.conn, ctx.user["id"], "headlamp_joined", "project", pid, None, ctx.ip)
        # 0.60.103 (D-O-113): DEMO is a learning Space -- whoever joins it also sees Diamond's process side (Procédés, PFMEA, plans de
        # contrôle), which an ordinary Space shows only to the members its Admin lists
        if ctx.conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'diamond_process_access'").fetchone():
            ctx.conn.execute("INSERT OR IGNORE INTO diamond_process_access (project_id, user_id, granted_by, granted_at) VALUES (?, ?, ?, ?)",
                             (pid, ctx.user["id"], ctx.user["id"], db.utc_now()))
    return api_status(ctx)

