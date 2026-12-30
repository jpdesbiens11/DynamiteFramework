"""The example of DEMO, second part (0.2.0): where an AI helps, the models and what they cost, the lessons, the measures of Testing and
the strategy of the FICTITIOUS team of demo_framework_data.py. The prices are invented like the rest, and say so: nothing here is a
market price. Everything is found by its name, so a DEMO made by the version 0.1.0 is completed too, and nothing already written there
is changed."""
import datetime as dt

INVENTED = "Exemple fictif : ce prix est inventé. Mettez ici la page officielle du fournisseur."
WORDS = {"audience": "Comité de direction (exemple fictif)",
         "message": "Commencer par la vérification des solveurs : l'IA y aide le plus, et tout s'y vérifie.",
         "decision": "Approuver la vague 1 et une année du modèle retenu, puis décider de la suite avec les mesures de Testing."}

# step: repeat, digital, data, check, error (0 no, 1 in part, 2 yes)
FIT = {"Spécifier la méthode numérique": (0, 2, 1, 1, 1), "Programmer l'algorithme": (1, 2, 2, 1, 1), "Optimiser la vitesse de calcul": (0, 2, 2, 2, 1),
       "Comparer aux solutions de référence": (2, 2, 2, 2, 1), "Vérifier la non-régression": (2, 2, 2, 2, 2), "Répondre à une question de modélisation": (1, 2, 0, 1, 1)}

AGENT, ASSIST = "Agent de vérification numérique", "Assistant IA de programmation"
OPTIONS = [
    ("api", AGENT, {"name": "API, modèle moyen (prix inventés)", "place": "api", "model": "à choisir", "provider": "Fournisseur fictif", "requests_month": 3000, "tokens_in": 12000,
                    "tokens_out": 2500, "price_in": 3, "price_out": 15, "fx": 1.4, "admin_hours": 1, "setup_hours": 8, "data_place": "vendor", "data_ok": "yes"}),
    ("local", AGENT, {"name": "GPU local, modèle ouvert (prix inventés)", "place": "gpu_local", "model": "à choisir", "purchase": 4500, "life_years": 4, "power_w": 450, "hours_month": 120,
                      "power_price": 0.11, "admin_hours": 2, "setup_hours": 30, "memory_gb": 24, "memory_need": 18, "data_place": "inside", "data_ok": "yes"}),
    ("rent", AGENT, {"name": "GPU loué à l'heure, modèle ouvert (prix inventés)", "place": "gpu_rent", "model": "à choisir", "provider": "Fournisseur fictif", "hour_price": 1.1, "hours_month": 120,
                     "fx": 1.4, "admin_hours": 2, "setup_hours": 20, "memory_gb": 24, "memory_need": 18, "data_place": "rented", "data_ok": ""}),
    ("web", ASSIST, {"name": "Abonnement web, par personne (prix inventés)", "place": "web", "model": "à choisir", "provider": "Fournisseur fictif", "seats": 6, "seat_month": 30, "fx": 1.4,
                     "admin_hours": 1, "setup_hours": 6, "data_place": "vendor", "data_ok": "yes"}),
]
CHOSEN = "api"

JUDGE = """Un agent lance les maillages et trace les courbes. Vous, vous dites si le résultat est vrai. Quatre regards suffisent presque toujours.

1. Les maillages : trois au minimum, avec un rapport de raffinement constant, souvent 2. Deux maillages donnent un ordre, mais rien ne dit qu'il est stable.

2. L'erreur : contre quoi est-elle mesurée ? Contre une solution exacte ou manufacturée. Le maillage le plus fin ne suffit pas pour un nouveau code : un code faux peut très bien converger vers une mauvaise réponse.

3. L'ordre observé : p = log(erreur grossière / erreur fine) / log(rapport de raffinement). Il doit tendre vers l'ordre théorique du schéma. Trop bas, cherchez la cause. Trop haut, cherchez aussi.

4. Le cas : mêmes conditions, mêmes unités, même pas de temps ? Un pas de temps trop grand cache l'ordre en espace.

La règle de l'équipe : vous refaites un cas sur dix à la main, et votre nom est sous la conclusion."""

JUDGE_QUIZ = """# Quiz : Juger une étude de convergence
pass: 80
## Combien de maillages faut-il au minimum pour voir si l'ordre est stable ?
- [ ] Un, s'il est très fin
- [ ] Deux
- [x] Trois
> Deux maillages donnent un ordre. Le troisième dit s'il change encore.
## L'erreur passe de 0,08 à 0,02 quand la taille des mailles est divisée par deux. Quel est l'ordre observé ?
- [ ] 1
- [x] 2
- [ ] 4
> log(0,08 / 0,02) / log(2) = log(4) / log(2) = 2.
## Le schéma est d'ordre 2 en théorie, et l'agent trouve 1,1. Que faites-vous ?
- [ ] J'accepte : l'erreur diminue quand même
- [x] Je cherche la cause avant de conclure
- [ ] J'enlève le maillage le plus grossier sans le dire
> Une erreur de programmation, une condition aux limites ou des maillages trop grossiers donnent souvent un ordre trop bas.
## L'agent compare toujours au maillage le plus fin. Quel est le problème pour un nouveau code ?
- [x] Un code faux peut converger vers une mauvaise réponse
- [ ] Le calcul est trop long
- [ ] Il n'y en a pas
> Une solution exacte dit si la réponse est la bonne, pas seulement si elle se stabilise.
## L'ordre observé est plus haut que l'ordre théorique. Bonne nouvelle ?
- [ ] Oui, toujours
- [x] Pas forcément : on vérifie comme s'il était trop bas
> Des erreurs qui se compensent donnent parfois un ordre trop beau.
## Le pas de temps est trop grand, et vous raffinez seulement le maillage. Que voit-on ?
- [x] L'erreur cesse de baisser
- [ ] L'ordre monte
- [ ] Rien : l'espace et le temps sont séparés
> L'erreur en temps devient la plus grande et forme un plancher.
## Qui signe la conclusion ?
- [ ] L'agent
- [x] La personne qui l'a vérifiée
- [ ] Personne, le rapport suffit
> L'agent propose. Une personne décide, et son nom reste.
## L'agent n'est pas disponible la veille d'une version. Que fait l'équipe ?
- [ ] Elle livre sans vérifier
- [x] Elle suit la procédure à la main, gardée à jour
- [ ] Elle attend, quoi qu'il en coûte au client
> C'est l'essai TST-PRO-04 : le processus tient sans l'IA.
"""

DATA = """Avant de coller quoi que ce soit dans une IA externe, une seule question : à qui est-ce ?

À un client : jamais. Ni son modèle, ni sa géométrie, ni ses résultats, ni son nom.

À l'entreprise : seulement ce que la règle de l'outil permet. Elle est écrite sur sa fiche, dans « Outils et agents ».

Public, ou inventé pour l'exemple : oui.

Un mot de passe, une clé ou un renseignement personnel ne se donne à aucune IA, même interne.

Un doute ? Remplacez : le client devient « client A », la géométrie devient un cube, les valeurs deviennent rondes. La question reste la même, et la réponse aussi.

Quelque chose est parti par erreur ? Dites-le tout de suite à la personne responsable des données. Personne n'est puni pour l'avoir dit vite."""

DATA_QUIZ = """# Quiz : Ce qu'on ne donne jamais à une IA externe
pass: 100
## Un client vous envoie son maillage. L'assistant externe pourrait trouver l'erreur en une minute. Que faites-vous ?
- [ ] Je le colle : c'est pour l'aider
- [x] Je reproduis l'erreur sur un cas inventé, et je colle celui-là
- [ ] Je le colle après avoir changé le nom du fichier
> Le maillage appartient au client. Un cas inventé pose la même question.
## Où est écrit ce qu'un outil a le droit de recevoir ?
- [x] Sur sa fiche, dans « Outils et agents »
- [ ] Nulle part : chacun juge
- [ ] Dans les conditions du fournisseur
> La règle est la nôtre. Les conditions du fournisseur peuvent changer.
## Une clé d'accès se trouve dans le code à relire. Que faites-vous ?
- [x] Je l'enlève avant, puis je la fais remplacer
- [ ] Je la laisse : l'outil est sûr
- [ ] Je demande à l'IA de l'ignorer
> Une clé qui a été montrée n'est plus secrète.
## Vous avez collé le nom d'un client par erreur. Quelle est la suite ?
- [ ] J'efface la conversation, et je n'en parle pas
- [x] Je le dis tout de suite à la personne responsable des données
- [ ] J'attends de voir s'il y a un problème
> Effacer à l'écran n'efface pas toujours chez le fournisseur. Dit vite, le problème reste petit.
"""

TRAININGS = [
    ({"title": "Juger une étude de convergence faite par un agent", "audience": "Analystes et développeurs", "format": "workshop", "people": 6, "trained": 6, "hours": 4, "status": "done",
      "skill": "La personne dit en dix minutes si l'étude est juste, et refait un cas à la main."}, "Comparer aux solutions de référence", AGENT, JUDGE, JUDGE_QUIZ),
    ({"title": "Ce qu'on ne donne jamais à une IA externe", "audience": "Toute l'équipe", "format": "demo", "people": 12, "trained": 5, "hours": 1, "status": "running",
      "skill": "La personne reconnaît une donnée de client et sait la remplacer."}, "Programmer l'algorithme", ASSIST, DATA, DATA_QUIZ),
    ({"title": "Programmer avec un assistant sans perdre la main", "audience": "Développeurs", "format": "pair", "people": 6, "hours": 3, "status": "planned",
      "skill": "La personne explique chaque ligne proposée, ou elle la refuse."}, "Programmer l'algorithme", ASSIST, "", ""),
]

# (kind, name of what is measured, fields, before [(days ago, value)], after, words of the conclusion or None)
MEASURES = [
    ("step", "Comparer aux solutions de référence", {}, [(92, 71), (85, 64), (76, 58), (66, 69), (54, 66)], [(32, 22), (25, 19), (18, 17), (11, 18), (5, 19)],
     "Exemple fictif : 47 heures de moins par vérification, contre 52 promises. Le gain est réel."),
    ("step", "Vérifier la non-régression", {}, [(90, 40), (80, 35), (70, 37), (60, 41), (50, 38)], [(20, 9), (8, 8)], None),
    ("option", "API, modèle moyen (prix inventés)", {"goal": 90}, [], [(28, 95)], "Exemple fictif : 20 cas de référence, une erreur, comme la méthode à la main."),
]


def _day(ago):
    return (dt.date.today() - dt.timedelta(days=ago)).isoformat()


def fill(api, pid):
    base = "/api/headframe/p/{}".format(pid)
    m = api.get(base)
    if m["options"] or m["trainings"]:
        return False  # the team already tries it by itself
    by_name = {table: {r["name"]: r for r in m[table]} for table in ("steps", "tools")}
    words = {k: v for k, v in WORDS.items() if not m["settings"][k]}
    if words:
        api.put(base + "/settings", words)
    for name, answers in FIT.items():
        step = by_name["steps"].get(name)
        if step and not step["ground"]["answered"]:
            api.patch("{}/steps/{}".format(base, step["id"]), dict(zip(("fit_repeat", "fit_digital", "fit_data", "fit_check", "fit_error"), answers)))
    ids = {}
    for key, tool, body in OPTIONS:
        if tool in by_name["tools"]:
            ids[key] = ids[body["name"]] = api.post(base + "/options", dict(body, tool_id=by_name["tools"][tool]["id"], source=INVENTED, price_date=_day(12)))["created"]
    if CHOSEN in ids:
        api.post("{}/options/{}/choose".format(base, ids[CHOSEN]))
    for body, step, tool, content, quiz in TRAININGS:
        if step in by_name["steps"]:
            new = api.post(base + "/trainings", dict(body, step_id=by_name["steps"][step]["id"], tool_id=(by_name["tools"].get(tool) or {}).get("id")))["created"]
            if content:
                api.post("{}/trainings/{}/topic".format(base, new), {"content": content, "quiz_md": quiz})
    space, where = {"space": "DEMO"}, "/api/testing/measures"
    for kind, name, body, before, after, conclusion in MEASURES:
        target = ids.get(name) if kind == "option" else (by_name["steps"].get(name) or {}).get("id")
        if not target:
            continue
        code = api.call("POST", where, dict(body, kind=kind, target=target), space)["code"]
        for side, runs in (("before", before), ("after", after)):
            for ago, value in runs:
                api.call("POST", "{}/{}/samples".format(where, code), {"side": side, "date": _day(ago), "value": value, "label": "Exemple fictif"}, space)
        if conclusion:
            api.call("POST", "{}/{}/state".format(where, code), {"state": "closed", "conclusion": conclusion}, space)
    return True
