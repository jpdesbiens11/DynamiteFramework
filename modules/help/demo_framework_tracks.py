"""The example of DEMO, third part (0.3.0): two tracks at the same time, and what may leave the company. The FICTITIOUS team of
demo_framework_data.py goes on improving its solvers one wave at a time, while a small team apart builds a simple product for people who
have no solver today. Everything is found by its name, so a DEMO made by an earlier version is completed too, and nothing already written
there is changed."""

LEAVES = {"Spécifier la méthode numérique": "pieces", "Programmer l'algorithme": "pieces", "Optimiser la vitesse de calcul": "pieces",
          "Comparer aux solutions de référence": "rule", "Vérifier la non-régression": "rule", "Répondre à une question de modélisation": "nothing",
          "Publier les notes de version": "rule"}

TEAMS = {"Agent de vérification sur le solveur thermique": {
    "partner": "L'équipe du solveur thermique", "pace": "Une étude montrée à l'équipe chaque semaine.", "borrows": "Les cas de référence, et l'analyste qui les a écrits.",
    "skips": "Les vagues : une étude jugée juste sert tout de suite.", "fences": "L'agent n'écrit que dans une branche. Aucune donnée d'un client. Aucun cas conclu sans une personne."}}

NEXT = ({"name": "Un solveur thermique simple, dans le navigateur", "kind": "external", "q1": 1, "q2": 1, "q3": 1, "q4": 1, "q5": 1, "stage": "running", "separate_team": True,
         "partner": "Un petit bureau d'études sans analyste (fictif)", "hypothesis": "Un concepteur qui n'a jamais simulé obtient une température utile en dix minutes.",
         "team": "Une analyste d'expérience et deux développeurs, à plein temps", "sponsor": "Direction de l'ingénierie", "budget": 40000,
         "pace": "Une version montrée au client chaque semaine.", "borrows": "Les cas de référence, une analyste, et le solveur actuel pour comparer.",
         "skips": "Les vagues, le cycle de version, et la liste des fonctions du produit actuel.",
         "fences": "Aucune donnée d'un autre client. Rien du cœur du solveur actuel dans un outil externe. Aucun résultat pour décider avant d'être prouvé."},
        [("Minutes du dessin à la première température", "min", "down", 240, 10, 25), ("Écart avec le solveur actuel, sur les mêmes cas", "%", "down", None, 5, None)])

RISK = ({"title": "Remis ensemble, les morceaux confiés à une IA externe livrent la méthode", "cause": "un même fournisseur les reçoit tous", "consequence": "un concurrent peut refaire le solveur",
         "category": "donnees", "probability": 3, "impact": 5, "response": "reduire", "action": "Un dépôt séparé pour les morceaux, des noms neutres, et un essai avant de commencer",
         "residual_p": 1, "residual_i": 5}, "Programmer l'algorithme", ["TST-PRO-14"])


def fill(api, pid):
    base = "/api/headframe/p/{}".format(pid)
    m = api.get(base)
    if any(e["leaves"] for e in m["steps"]) or any(p["fences"] for p in m["pilots"]):
        return False  # the team already tries it by itself
    steps = {e["name"]: e for e in m["steps"]}
    for name, choice in LEAVES.items():
        if name in steps:
            api.patch("{}/steps/{}".format(base, steps[name]["id"]), {"leaves": choice})
    for p in m["pilots"]:
        words = {k: v for k, v in TEAMS.get(p["name"], {}).items() if not p[k]}
        if words:
            api.patch("{}/pilots/{}".format(base, p["id"]), words)
    pilot, criteria = NEXT
    if pilot["name"] not in {p["name"] for p in m["pilots"]}:
        new = api.post(base + "/pilots", pilot)["created"]
        for name, unit, direction, baseline, target, measured in criteria:
            api.post(base + "/criteria", {"pilot_id": new, "name": name, "unit": unit, "direction": direction, "baseline": baseline, "target": target, "measured": measured})
    risk, step, tests = RISK
    if step in steps:
        api.put("{}/risks/{}/tests".format(base, api.post(base + "/risks", dict(risk, step_id=steps[step]["id"]))["created"]), {"tests": tests})
    return True
