"""The example of DEMO, sixth part (0.6.0, D-F-037): Diamond and Forge linked, and the work the FICTITIOUS team had not described yet.

JP: « une compagnie de logiciel doit supporter ses produits existants, régler les change management, les améliorer, créer des nouveaux produits
utilisables, innover, etc. ». The three processes of demo_framework_data.py support and improve; two more are added here, in the two modules: the
changes, and a new product. Innovation stays the pilot apart of demo_framework_tracks.py. Then what has the same name on both sides is linked, as the
button « Relier les fonctions de même nom » does. Two branches of Diamond, NEED and GUARD, are left without a version: they are there to try the button.

A DEMO of an earlier version is completed too. A person's work is never touched: the two branches are added only to a Diamond and a Forge that are still
the ones of the example, box for box; the links are made where the names are the same, and nowhere else."""
from . import demo_framework_data as D, demo_framework_diamond as X

CHANGE, IMPACT, WARN = "Changer le logiciel sans surprendre un client", "Mesurer l'effet d'un changement demandé", "Préparer les clients au changement"
CREATE, FIND, BUILD = "Créer un nouveau produit que les clients savent utiliser", "Cerner un besoin que nos produits ne couvrent pas", "Bâtir une première version et la faire essayer"
NATURES = {X.SOLVER: "improve", X.VERIF: "support", X.SUPPORT: "support"}
SAID_050 = "Processus décrit dans Diamond seulement : il n'est pas au chantier."

# same shape as demo_framework_data.PROCESSES
FIT = ("fit_repeat", "fit_digital", "fit_data", "fit_check", "fit_error")
PROCESSES = [
    ("change", {"name": CHANGE, "area": "Qualité et conformité", "domain": "software", "nature": "change",
                "purpose": "Un changement demandé se fait, et aucun client ne le découvre par une erreur.", "customer": "Clients qui ont des modèles en service",
                "runs_per_year": 24, "lead_before": 15, "lead_target": 8}, [
        ("impact", dict({"name": IMPACT, "employee_effect": 1, "customer_effect": 1, "effort": 2, "leaves": "rule"}, **dict(zip(FIT, (2, 2, 2, 1, 2)))), [
            ("Trouver ce que le changement touche", "human", ["git"], 8, "both", ["git", "assist"], 3, "La personne vérifie la liste dans le dépôt avant de l'accepter.", None),
            ("Décider avec les équipes", "human", [], 3, "human", [], 3, "", None)]),
        ("warn", dict({"name": WARN, "employee_effect": 1, "customer_effect": 2, "effort": 2, "leaves": "rule"}, **dict(zip(FIT, (2, 2, 1, 2, 1)))), [
            ("Écrire ce qui change et comment s'adapter", "human", [], 6, "both", ["doc"], 2, "La personne suit elle-même chaque consigne avant de l'envoyer.", None),
            ("Essayer d'anciens modèles avec la nouvelle version", "human", ["post"], 10, "auto", ["bench"], 2, "Un écart hors tolérance bloque la livraison.", None)])]),
    ("create", {"name": CREATE, "area": "Recherche et ingénierie", "domain": "software", "nature": "create",
                "purpose": "Un nouveau besoin des clients trouve son produit, et ils s'en servent sans nous appeler.", "customer": "Clients qui demandent un nouveau type de calcul",
                "runs_per_year": 2, "lead_before": 120, "lead_target": 60}, [
        ("find", dict({"name": FIND, "employee_effect": 1, "customer_effect": 2, "effort": 2, "leaves": "client"}, **dict(zip(FIT, (0, 1, 1, 1, 1)))), [
            ("Observer trois clients à leur travail", "human", [], 24, "human", [], 24, "", None),
            ("Résumer ce qu'ils ont dit et fait", "human", [], 12, "both", ["doc"], 4, "Chaque conclusion renvoie à une phrase notée, sans nom de client.", None)]),
        ("build", dict({"name": BUILD, "employee_effect": 2, "customer_effect": 2, "effort": 4, "leaves": "pieces"}, **dict(zip(FIT, (0, 2, 1, 1, 2)))), [
            ("Assembler la première version", "human", ["ide"], 160, "both", ["ide", "assist"], 85, "Revue de code par une deuxième personne avant l'essai.", None),
            ("Regarder un client s'en servir, sans l'aider", "human", [], 10, "human", [], 10, "", None)])]),
]
GAIN = ({"title": "Un nouveau module vendu aux clients actuels", "kind": "client_revenue", "customer": "Clients actuels", "amount": 30000, "confidence": 30,
         "evidence": "Exemple : dix clients l'ont demandé, 3 000 $ chacun."}, BUILD)
# (fields, step, tests of the Test Base that prove it)
RISKS = [
    ({"title": "Un client découvre un changement par une erreur", "cause": "la consigne est écrite par l'IA et personne ne l'a suivie", "consequence": "ses études s'arrêtent, et il perd confiance",
      "category": "client", "probability": 3, "impact": 4, "response": "reduire", "action": "Suivre chaque consigne à la main, sur un ancien modèle", "residual_p": 1, "residual_i": 4},
     WARN, ["TST-PRO-11", "TST-PRO-12"]),
    ({"title": "Le premier produit plaît à l'équipe, pas au client", "cause": "l'IA l'assemble vite, et personne ne l'essaie avant la fin", "consequence": "des semaines de travail que personne n'achète",
      "category": "client", "probability": 4, "impact": 3, "response": "reduire", "action": "Un client l'essaie dès la première semaine, sans aide", "residual_p": 2, "residual_i": 3},
     BUILD, ["TST-PRO-12"]),
]

# ---------- the same two branches in Diamond ----------
KANO = {CHANGE: "B", IMPACT: "B", WARN: "P", CREATE: "P", FIND: "P", BUILD: "I"}
FLOWS = {"general": [(X.NEED, CREATE, "information", "besoin sans produit"), (CREATE, X.VERIF, "material", "premier produit"), (X.SUPPORT, CHANGE, "information", "demande ⇄ consignes"),
                     (CHANGE, X.SUPPORT, "information", ""), (CHANGE, X.SOLVER, "information", "changement retenu")],
         "detail": [(X.SAY, FIND, "information", "besoin sans produit"), (FIND, BUILD, "information", "besoin cerné"), (BUILD, X.REF, "material", "premier produit"),
                    (X.ANSWER, IMPACT, "information", "changement demandé"), (IMPACT, WARN, "information", "effets connus"), (IMPACT, X.CODE, "information", "changement retenu"),
                    (WARN, X.NOTES, "information", "consignes")]}
# every box has a new place, the ones of the fifth part too: seven branches do not stand where five did (measured in the browser)
AT = {"general": {X.NEED: (300, 90), X.SOLVER: (300, 240), CHANGE: (300, 490), CREATE: (684, 220), X.VERIF: (684, 330), X.SUPPORT: (684, 420), X.GUARD: (684, 510),
                  "need": (16, 89), "papers": (16, 239), "hours": (16, 450), "case": (16, 559), "report": (980, 239), "release": (980, 329), "reply": (980, 419)},
      "detail": {X.ASK: (320, 170), X.SAY: (560, 80), X.SPEC: (420, 360), X.CODE: (620, 550), X.FAST: (520, 700), X.REF: (920, 460), X.TOGETHER: (1060, 630), X.NONREG: (940, 1060),
                 FIND: (860, 330), BUILD: (1200, 200), IMPACT: (740, 1470), WARN: (1120, 1470), X.NOTES: (1020, 1180), X.ANSWER: (320, 1190), X.APART: (320, 1590), X.TEACH: (560, 1600),
                 "need": (16, 169), "papers": (16, 399), "hours": (16, 559), "case": (16, 1579), "report": (1500, 569), "release": (1500, 1149), "reply": (1500, 1359)}}


def fill(api, pid):
    forge, diamond = "/api/headframe/p/{}".format(pid), "/api/diamond/p/{}".format(pid)
    m = api.get(forge)
    for p in m["processes"]:
        if NATURES.get(p["name"]) and not p["nature"]:
            api.patch("{}/processes/{}".format(forge, p["id"]), {"nature": NATURES[p["name"]]})
    if _untouched(api, diamond, m):
        _at_the_site(api, forge, m)
        _in_diamond(api, diamond, api.get(forge))
    api.post(forge + "/diamond/match")
    # the step drawn twice in Diamond, as people do it and in co-intelligence, is one step of the site
    ids, there = {f["text"]: f["id"] for f in api.get(diamond + "/functions")["functions"]}, api.get(forge + "/diamond")["functions"]
    step = next((e["id"] for e in m["steps"] if e["name"] == X.REF), None)
    if step and {X.REF, X.TOGETHER} <= set(ids) and ids[X.TOGETHER] not in there:
        api.post("{}/diamond/{}/link".format(forge, ids[X.TOGETHER]), {"table": "steps", "id": step})


def _untouched(api, diamond, m):
    """The same processes, the same functions under the same ones, every box where the example put it: nobody works here yet."""
    if [p["name"] for p in m["processes"]] != [p["name"] for _key, p, _steps in D.PROCESSES]:
        return False
    functions, d = api.get(diamond + "/functions")["functions"], api.get(diamond + "/structure")
    name, keys = {f["id"]: f["text"] for f in functions}, {label: key for key, _side, label, _kind in X.PORTS}
    port = {p["id"]: keys.get(p["label"]) for p in d["ports"]}
    places = {(p["view"], name.get(p["function_id"]) or port.get(p["port_id"])): (p["x"], p["y"]) for p in d["positions"]}
    return ({(f["text"], name.get(f["parent_id"])) for f in functions} == {(text, parent) for text, parent, _fields in X.tree(m)}
            and places == {(view, box): at for view, boxes in X.AT.items() for box, at in boxes.items()})


def _at_the_site(api, forge, m):
    new = lambda table, body: api.post("{}/{}".format(forge, table), {k: v for k, v in body.items() if v is not None})["created"]  # noqa: E731
    tools = {key: t["id"] for key, name, *_ in D.TOOLS for t in m["tools"] if t["name"] == name}
    steps = {}
    for _key, process, its_steps in PROCESSES:
        process_id = new("processes", process)
        for _k, step, activities in its_steps:
            steps[step["name"]] = new("steps", dict(step, process_id=process_id))
            for name, who, with_what, hours, who_next, with_next, hours_next, checkpoint, measured in activities:
                new("activities", {"step_id": steps[step["name"]], "name": name, "actor_before": who, "tools_before": [tools[t] for t in with_what if t in tools],
                                   "hours_before": hours, "actor_after": who_next, "tools_after": [tools[t] for t in with_next if t in tools], "hours_after": hours_next,
                                   "checkpoint": checkpoint, "hours_measured": measured})
    gain, step = GAIN
    new("gains", dict(gain, step_id=steps[step]))
    for risk, step, tests in RISKS:
        api.put("{}/risks/{}/tests".format(forge, new("risks", dict(risk, step_id=steps[step]))), {"tests": tests})


def _in_diamond(api, base, m):
    ids = {}
    for f in api.get(base + "/functions")["functions"]:
        ids[f["text"]] = f["id"]
        if f["notes"] == SAID_050:  # no longer true once a person tries the button
            api.patch("{}/functions/{}".format(base, f["id"]), {"notes": "Processus. Ses heures ne sont pas encore mesurées."})
    for n, (_key, p, steps) in enumerate(PROCESSES):
        for name, parent, fields in X.branch(m, p, steps, KANO):
            body = dict(fields, text=name, parent_id=ids[parent])
            if parent == X.PRIMARY:
                body["index"] = 1 + len(D.PROCESSES) + n  # before GUARD, the last branch
            ids[name] = max(f["id"] for f in api.post(base + "/functions", body)["functions"])
    keys = {label: key for key, _side, label, _kind in X.PORTS}
    ports = {keys[p["label"]]: p["id"] for p in api.get(base + "/structure")["ports"]}
    X.draw(api, base, ids, ports, {view: lines + X.work(view, PROCESSES) for view, lines in FLOWS.items()}, AT)
    bricks = {t[1]: t[0] for t in D.TOOLS}  # the first tool of an activity is its brick, as in the fifth part
    for c in api.get(base + "/concepts")["concepts"]:
        more = [ids[a[0]] for _k, _p, steps in PROCESSES for _s, _e, activities in steps for a in activities if a[2][:1] == [bricks.get(c["name"])]]
        if more:
            api.patch("{}/concepts/{}".format(base, c["id"]), {"function_ids": c["function_ids"] + more})
