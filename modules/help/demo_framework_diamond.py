"""The example of DEMO, fifth part (0.5.0, D-F-036): the FICTITIOUS team of demo_framework_data.py seen in Diamond, as it works today. The sixth
part, demo_framework_branches.py, links the two modules and adds two branches. One answers the other, word for word:

  the reason the company exists  -> the primary function;
  a process                      -> a secondary function;     its steps      -> the tertiary functions;
  an activity                    -> a technique function;     a tool in use  -> a brick (« Concept existant »);
  what goes from hand to hand    -> the flows: the hours of the people (energy), what is made (material), what is said (information).
The names of the three processes of the building site are read from demo_framework_data.py, so the two modules cannot say different
words; two more processes stay in Diamond only, because a study covers everything and a building site does not. One function is there
twice: as people do it today, and in co-intelligence. The functions are found by their name; a team that already wrote something in the
Diamond of DEMO keeps it as it is."""
from . import demo_framework_data as D

PRIMARY = "Donner aux bureaux d'études des calculs auxquels ils se fient"
AGENT = "Agent de vérification numérique"
REF, TOGETHER = "Comparer aux solutions de référence", "Comparer aux solutions de référence avec un agent"
SPEC, CODE, FAST, NONREG = "Spécifier la méthode numérique", "Programmer l'algorithme", "Optimiser la vitesse de calcul", "Vérifier la non-régression"
ANSWER, NOTES = "Répondre à une question de modélisation", "Publier les notes de version"
NEED, ASK, SAY = "Comprendre le besoin de calcul d'un client", "Cerner la question physique du client", "Dire ce que le logiciel sait calculer, et jusqu'où"
GUARD, APART, TEACH = "Protéger les clients et le savoir-faire", "Garder à part les données des clients", "Transmettre la façon de juger un résultat"
SOLVER, VERIF, SUPPORT = (process["name"] for _key, process, _steps in D.PROCESSES)

# the processes that are not on the building site: (name, [steps]), before and after the three others
FIRST, LAST = (NEED, [ASK, SAY]), (GUARD, [APART, TEACH])
KANO = {NEED: "B", ASK: "B", SAY: "P", SOLVER: "P", SPEC: "B", CODE: "B", FAST: "P", VERIF: "B", REF: "B", TOGETHER: "I", NONREG: "B", SUPPORT: "P",
        ANSWER: "P", NOTES: "B", GUARD: "C", APART: "C", TEACH: "B"}
CRITICAL = (PRIMARY, VERIF, REF)

PORTS = [("need", "in", "Besoin d'un client", "information"), ("papers", "in", "Articles et méthodes publiées", "information"),
         ("case", "in", "Question et modèle d'un client", "information"), ("hours", "in", "Heures de l'équipe", "energy"),
         ("report", "out", "Rapport de vérification signé", "information"), ("release", "out", "Version livrée et ses notes", "material"),
         ("reply", "out", "Réponse signée", "information")]
# two flows between the same boxes share one label (« ⇄ »): the drawing would write both at the same place
GENERAL = [("need", NEED, "information", "besoin"), (NEED, SOLVER, "information", "besoin retenu"), ("papers", SOLVER, "information", "méthodes"),
           (SOLVER, VERIF, "material", "version ⇄ écarts"), (VERIF, SOLVER, "information", ""), (VERIF, "report", "information", "rapport signé"),
           (VERIF, SUPPORT, "material", "version vérifiée"), (SUPPORT, "release", "material", "version et notes"),
           ("case", GUARD, "information", "modèle reçu"), (GUARD, SUPPORT, "information", "cas sans nom ⇄ cas expliqués"),
           (SUPPORT, GUARD, "information", ""), (SUPPORT, "reply", "information", "réponse"), (SUPPORT, NEED, "information", "questions qui reviennent")]
DETAIL = [("need", ASK, "information", "besoin"), (ASK, SAY, "information", "question cernée"), (SAY, SPEC, "information", "besoin retenu"),
          ("papers", SPEC, "information", "méthodes"), (SPEC, CODE, "information", "spécification"), (CODE, FAST, "material", "code ⇄ plus rapide"),
          (FAST, CODE, "material", ""), (SPEC, REF, "information", "cas de référence"), (REF, TOGETHER, "information", "cas ⇄ un sur dix, à la main"),
          (CODE, REF, "material", "version ⇄ écarts"), (REF, CODE, "information", ""), (CODE, TOGETHER, "material", "version ⇄ écarts"),
          (TOGETHER, CODE, "information", ""), (CODE, NONREG, "material", "version ⇄ écarts"), (NONREG, CODE, "information", ""),
          (REF, "report", "information", "rapport signé"), (TOGETHER, "report", "information", "rapport signé"),
          (TOGETHER, REF, "information", ""), (NONREG, NOTES, "material", "version vérifiée"),
          (NOTES, "release", "material", "version et notes"), ("case", APART, "information", "modèle reçu"),
          (APART, ANSWER, "information", "cas sans nom"), (ANSWER, "reply", "information", "réponse"), (ANSWER, ASK, "information", "ce qui revient"),
          (ANSWER, TEACH, "information", "cas expliqués")]
# where each box stands, so that no line runs behind a box and no label covers another one (measured in the browser)
AT = {"general": {NEED: (300, 100), SOLVER: (300, 230), GUARD: (300, 490), VERIF: (684, 230), SUPPORT: (684, 450),
                  "need": (16, 99), "papers": (16, 229), "hours": (16, 360), "case": (16, 489), "report": (976, 229), "release": (976, 410), "reply": (976, 500)},
      "detail": {ASK: (300, 84), SAY: (600, 84), SPEC: (430, 240), CODE: (600, 420), FAST: (600, 540), REF: (1040, 252), TOGETHER: (930, 492),
                 NONREG: (930, 662), NOTES: (930, 810), ANSWER: (300, 880), APART: (300, 1030), TEACH: (560, 1030),
                 "need": (16, 83), "papers": (16, 239), "hours": (16, 471), "case": (16, 1029), "report": (1320, 371), "release": (1320, 809), "reply": (1320, 879)}}

# tool of demo_framework_data.py, its nickname -> the activities it carries today; Diamond gives one brick to a function: the main tool, the others
# stay in the notes
BRICKS = [("ide", "L'établi du code", ["Programmer l'assemblage et le solveur", "Écrire les essais unitaires", "Profiler et trouver le point chaud", "Réécrire la boucle critique"]),
          ("git", "La mémoire du code", ["Relire le code", "Rejouer les cas des versions passées"]),
          ("post", "La loupe des résultats", ["Préparer les cas et les maillages", "Mesurer l'ordre de convergence", "Juger les écarts et signer le rapport", "Expliquer les écarts"])]
# (title, principle, pros, cons): three ways to carry « Comparer aux solutions de référence avec un agent »
SHEETS = [
    ("Un script de vérification, sans IA", "Il rejoue toujours la même liste de cas et trace les courbes.",
     "Rien à expliquer : le même script donne toujours le même résultat.", "Il ne choisit ni les cas, ni les maillages. Chaque nouveau solveur demande de le réécrire."),
    ("Un assistant qui conseille", "La personne lance les calculs. L'assistant propose les maillages et relit la courbe.",
     "Facile à commencer : rien ne se branche.", "Les heures passées à préparer et à surveiller les calculs restent."),
    ("Un agent qui mène l'étude", "L'agent prépare les cas, lance les maillages et mesure l'ordre. La personne juge et signe.",
     "Il enlève la partie longue et répétée.", "Il peut conclure à tort : une personne refait un cas sur dix à la main."),
]
# (function, fields): what can go wrong today, before any AI
RISKS = [
    (NONREG, {"title": "Une régression arrive chez un client", "cause": "la même tolérance sert à tous les cas rejoués",
              "consequence": "le client ne retrouve plus ses anciens résultats, et il part", "category": "technique", "probability": 3, "impact": 5,
              "response": "reduire", "action": "Écrire une tolérance par cas de référence", "residual_p": 1, "residual_i": 5, "to_dfmea": True}),
    (REF, {"title": "Les versions sortent en retard", "cause": "les vérifications se font à la main, toutes à la fin",
           "consequence": "le client reste sur l'ancienne version", "category": "delais", "probability": 4, "impact": 3,
           "response": "reduire", "action": "Vérifier pendant la programmation, pas seulement à la fin", "residual_p": 2, "residual_i": 3}),
    (TEACH, {"title": "Une seule personne sait juger une étude de convergence", "cause": "sa façon de juger n'est écrite nulle part",
             "consequence": "les versions attendent son retour de vacances", "category": "equipe", "probability": 3, "impact": 4,
             "response": "reduire", "action": "Écrire la façon de juger, et faire une étude à deux chaque mois", "residual_p": 1, "residual_i": 4}),
    (APART, {"title": "Le modèle d'un client reste dans un cas d'essai", "cause": "le problème est rejoué avec le fichier reçu",
             "consequence": "le contrat est rompu", "category": "securite", "probability": 2, "impact": 5,
             "response": "eviter", "action": "Refaire le problème sur un cas inventé, puis effacer le fichier reçu", "residual_p": 1, "residual_i": 5, "to_dfmea": True}),
]
CLIENT = "L'étude du client"
# (function, key test, risk it details, fields)
DFMEA = [
    ("Mesurer l'ordre de convergence", "TST-PRO-10", None, {
        "focus": REF, "lower": "Courbe de convergence, tracée dans un tableur", "requirement": "L'ordre observé rejoint l'ordre théorique du schéma",
        "failure_mode": "L'ordre est lu hors du régime asymptotique", "effect": "Le client reçoit un solveur moins exact qu'annoncé", "severity": 9,
        "cause": "Trop peu de maillages, ou mal raffinés", "prevention": "Trois maillages au minimum", "occurrence": 5,
        "detection_ctrl": "Une personne regarde la courbe", "detection": 6, "action": "Solution manufacturée et critère d'ordre dans l'essai"}),
    ("Rejouer les cas des versions passées", "TST-PRO-11", "Une régression arrive chez un client", {
        "focus": NONREG, "lower": "Tolérance de comparaison", "requirement": "Une étude passée se refait à l'identique",
        "failure_mode": "La tolérance cache un vrai écart", "effect": "Les études passées du client ne se refont plus à l'identique", "severity": 8,
        "cause": "Tolérance unique pour tous les cas", "prevention": "Aucune", "occurrence": 4,
        "detection_ctrl": "Comparaison à l'œil, dans un tableur", "detection": 7, "action": "Une tolérance écrite par cas, et un écart qui bloque la fusion"}),
    ("Écrire les essais unitaires", "TST-PRO-11", None, {
        "focus": CODE, "lower": "Liste des essais unitaires", "requirement": "Chaque condition aux limites a son essai",
        "failure_mode": "Un cas limite n'est pas essayé", "effect": "Le calcul s'arrête chez le client", "severity": 7,
        "cause": "Les cas habituels viennent d'abord à l'esprit", "prevention": "Aucune liste : chacun y pense", "occurrence": 5,
        "detection_ctrl": "Revue de code", "detection": 5, "action": "Liste des cas limites par type de solveur"}),
    (APART, "TST-PRO-03", "Le modèle d'un client reste dans un cas d'essai", {
        "focus": SUPPORT, "lower": "Fichier reçu du client", "requirement": "Aucun fichier de client hors de son dossier",
        "failure_mode": "Un fichier de client reste dans un cas d'essai", "effect": "Contrat rompu, confiance perdue", "severity": 9,
        "cause": "Le problème est rejoué avec le fichier reçu", "prevention": "Consigne donnée de vive voix", "occurrence": 3,
        "detection_ctrl": "Personne ne vérifie", "detection": 8, "action": "Cas inventé obligatoire, et fichiers relus avant chaque version"}),
]


def _hours(values):
    """« 66 h », or nothing when an activity has no figure: an unknown is not a zero (D-F-022)."""
    return None if not values or None in values else "{:g} h".format(sum(values)).replace(".", ",")


def _entry(name, parent, notes, ftype="usage", kano=KANO):
    return (name, parent, {"ftype": ftype, "kano": kano.get(name, ""), "importance": "" if ftype == "technique" else "interessante" if name == TOGETHER
                           else "indispensable" if kano.get(name) in ("B", "C") else "importante", "critical": name in CRITICAL, "notes": notes})


def branch(m, p, steps, kano=KANO):
    """[(name, parent, fields)] of a process of Forge: its function, its steps, their activities. m: the model of Forge, for the codes of the site."""
    code = {(table, r["name"]): r["code"] for table in ("processes", "steps") for r in m[table]}
    where = code.get(("processes", p["name"]))
    out = [_entry(p["name"], PRIMARY, "Processus{}. Revient {} fois par an, {} jours du début à la fin.".format(
        ", {} du chantier dans Forge".format(where) if where else "", p["runs_per_year"], p["lead_before"]), kano=kano)]
    for _key, step, activities in steps:
        hours, where = _hours([a[3] for a in activities]), code.get(("steps", step["name"]))
        out.append(_entry(step["name"], p["name"], "Étape{}. {}".format(", {} du chantier dans Forge".format(where) if where else "",
                                                                        "Aujourd'hui : {} chaque fois.".format(hours) if hours else "Ses heures ne sont pas encore mesurées."), kano=kano))
        for name, _who, tools, h, *_after in activities:
            names = [t[1] for t in D.TOOLS if t[0] in tools]
            out.append(_entry(name, step["name"], "Activité. {}{}.".format("{:g} h, ".format(h) if h is not None else "Heures à mesurer, ",
                                                                           "avec : " + ", ".join(names) if names else "sans outil particulier"), "technique"))
        if step["name"] == REF:
            out.append(_entry(TOGETHER, p["name"], "La même étape en co-intelligence : mêmes entrées, même rapport signé, mais l'agent mène l'étude et une personne "
                              "la juge. L'originale ne bouge pas. C'est cette version que le chantier construit, dans Forge."))
    return out


def tree(m):
    """[(name, parent, fields)] from the primary function down, in the order of the work."""
    study = lambda name, steps: [_entry(name, PRIMARY, "Processus. Ses heures ne sont pas encore mesurées.")] + [  # noqa: E731
        _entry(step, name, "Étape. Ses heures ne sont pas encore mesurées.", "contrainte" if step == APART else "usage") for step in steps]
    return [(PRIMARY, None, {"ftype": "usage", "kano": "B", "importance": "indispensable", "notes": "La raison d'être de l'entreprise (exemple fictif), dite le plus "
                             "simplement possible."})] + study(*FIRST) + [e for _key, p, steps in D.PROCESSES for e in branch(m, p, steps)] + study(*LAST)


def fill(api, pid):
    """Once, in a Diamond where nobody ever wrote."""
    ctx, base = api.ctx, "/api/diamond/p/{}".format(pid)
    if any(ctx.conn.execute("SELECT 1 FROM {} WHERE project_id = ?".format(t), (pid,)).fetchone()
           for t in ("diamond_functions", "diamond_ports", "diamond_concepts", "diamond_risks", "diamond_dfmea", "diamond_parts")):
        return False
    ids = {}
    for name, parent, fields in tree(api.get("/api/headframe/p/{}".format(pid))):
        rows = api.post(base + "/functions", dict(fields, text=name, primary=parent is None, parent_id=ids.get(parent)))["functions"]
        ids[name] = max(r["id"] for r in rows)
    ports = {}
    for key, side, label, kind in PORTS:
        ports[key] = max(p["id"] for p in api.post(base + "/structure/ports", {"side": side, "label": label, "kind": kind})["ports"])
    draw(api, base, ids, ports, {"general": GENERAL + work("general"), "detail": DETAIL + work("detail")}, AT)
    _bricks(api, base, ids)
    tests = {t["code"]: t["id"] for t in api.get(base + "/dfmea")["tests"]}
    for name, fields in RISKS:
        api.post(base + "/risks", dict(fields, function_id=ids[name]))
    risks = {r["title"]: r["id"] for r in api.get(base + "/risks")["risks"]}
    rows = {r["risk_id"]: r["id"] for r in api.post(base + "/dfmea/from-risks", {})["rows"]}  # a risk « à détailler » opens its row
    for name, test, risk, fields in DFMEA:
        row = dict(fields, higher=CLIENT, function_id=ids[name], test_id=tests.get(test))
        if risk:
            api.patch("{}/dfmea/rows/{}".format(base, rows[risks[risk]]), row)
        else:
            api.post(base + "/dfmea/rows", row)
    return True


def draw(api, base, ids, ports, flows, at):
    """The flows and the places of the boxes, view by view. ids: {name: function}, ports: {key: port}."""
    end = lambda x: {"type": "port", "id": ports[x]} if x in ports else {"type": "function", "id": ids[x]}  # noqa: E731
    for view, lines in flows.items():
        for src, dst, kind, label in lines:
            api.post(base + "/structure/flows", {"view": view, "kind": kind, "label": label, "src": end(src), "dst": end(dst)})
        for name, (x, y) in at[view].items():
            api.put(base + "/structure/position", {"view": view, "node": end(name), "x": x, "y": y})


def work(view, processes=None):
    """The hours of the people: what a co-intelligence version changes."""
    processes = D.PROCESSES if processes is None else processes
    if view == "general":
        return [("hours", p["name"], "energy", _hours([a[3] for _k, _e, activities in steps for a in activities if a[3] is not None])) for _k, p, steps in processes]
    per_step = [(e["name"], _hours([a[3] for a in activities])) for _k, _p, steps in processes for _s, e, activities in steps]
    measured = [a[8] for _k, _p, steps in processes for _s, e, activities in steps if e["name"] == REF for a in activities]
    return [("hours", name, "energy", h) for name, h in per_step if h] + ([("hours", TOGETHER, "energy", _hours(measured) + ", à l'essai")] if measured else [])


def _bricks(api, base, ids):
    tool = {t[0]: t for t in D.TOOLS}
    for key, nickname, activities in BRICKS:
        api.post(base + "/concepts", {"name": tool[key][1], "initial_name": nickname, "kind": "existing", "status": "selected", "reference": "Déjà en place dans l'équipe",
                                      "description": tool[key][4] + ".", "function_ids": [ids[a] for a in activities]})
    new = api.post(base + "/concepts", {"name": AGENT, "initial_name": "L'apprenti vérificateur", "kind": "to_define", "status": "evaluating",
                                        "description": "Ce qui porterait l'étape en co-intelligence. Trois façons de faire à comparer.",
                                        "function_ids": [ids[TOGETHER]]})["created"]
    for title, principle, pros, cons in SHEETS:
        api.post("{}/concepts/{}/sheets".format(base, new), {"title": title, "principle": principle, "pros": pros, "cons": cons})
