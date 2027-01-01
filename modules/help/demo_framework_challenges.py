"""The example of DEMO, seventh part (0.6.0, D-F-039): why the FICTITIOUS team renovates at all. Seven challenges of a company that sells simulation
software: strong and light winds, one that nobody has judged, one that nothing answers yet. What the team « said » or « measured » is invented and says
so; the one fact read at its source is real, with its address. Nothing is written in a DEMO where the three processes of the example are gone."""
from . import demo_framework_branches as B, demo_framework_data as D, demo_framework_tracks as T

NOTE = "Exemple fictif."
TOLD = "Réunion d'équipe (exemple fictif)"
# (fields, answers by name {list: [names]}, facts)
CHALLENGES = [
    ({"title": "De petites équipes livrent en semaines ce qui nous prend des mois", "family": "rivals", "force": 4, "horizon": "now",
      "story": "Trois personnes et une IA sortent un solveur simple, dans le navigateur, puis l'améliorent chaque semaine.\nIl fait moins que le nôtre. Pour une première étude, il suffit souvent.",
      "if_nothing": "Les nouveaux clients commencent ailleurs, et y restent quand leurs besoins grandissent.",
      "opening": "Nous avons ce qu'une jeune équipe n'a pas : vingt ans de cas vérifiés. Un produit simple qui s'appuie dessus serait cru tout de suite."},
     {"processes": [D.PROCESSES[0][1]["name"], B.CREATE], "pilots": [T.NEXT[0]["name"]]},
     [{"text": "Une nouvelle version nous prend 60 jours, de la demande à la livraison.", "level": "measured", "source": "Processus P-1 (exemple fictif)"},
      {"text": "Deux clients ont déjà essayé un outil en ligne avant de nous appeler.", "level": "told", "source": TOLD},
      {"question": "Combien de demandes perdons-nous avant même de faire une offre ?"}]),
    ({"title": "L'IA écrit du code plus vite que nous ne pouvons le vérifier", "family": "technology", "force": 4, "horizon": "now",
      "story": "Le code de routine n'est plus ce qui nous retient. C'est la preuve qu'il calcule juste.\nSi la vérification reste manuelle, tout ce que l'IA écrit s'empile devant la même personne.",
      "if_nothing": "Ou bien la file s'allonge, ou bien du code passe sans avoir été jugé.",
      "opening": "Une vérification rapide et prouvée se vend : c'est elle que le client paie, pas les lignes de code."},
     {"processes": [D.PROCESSES[1][1]["name"]], "pilots": list(T.TEAMS)[:1], "trainings": ["Programmer avec un assistant sans perdre la main"]},
     [{"text": "Seize développeurs expérimentés ont mis 19 % plus de temps avec les outils d'IA du début de 2025, alors qu'ils croyaient en gagner 20 %.", "level": "read",
       "source": "METR, essai contrôlé, 246 tâches", "url": "https://arxiv.org/abs/2507.09089", "seen_on": "2027-01-01"},
      {"question": "Sur nos propres tâches, le temps gagné est-il mesuré, ou seulement ressenti ?"}]),
    ({"title": "Notre plus gros client veut payer à l'usage, pas à la licence", "family": "money", "force": 4, "horizon": "soon",
      "story": "Il calcule beaucoup pendant deux mois, puis presque plus. Une licence à l'année lui paraît chère.",
      "if_nothing": "Il réduit ses licences au prochain renouvellement.", "opening": "Le paiement à l'usage ouvre la porte aux petits bureaux, qui n'achètent rien aujourd'hui."},
     {}, [{"text": "Il l'a demandé deux fois cette année.", "level": "told", "source": "Ventes (exemple fictif)"},
          {"question": "Quelle part de nos revenus viendrait de ce client si le prix suivait l'usage ?"}, {"question": "Nos contrats permettent-ils deux façons de payer ?"}]),
    ({"title": "Deux personnes connaissent la méthode de A à Z, et elles partent d'ici trois ans", "family": "people", "force": 4, "horizon": "later",
      "story": "Elles savent pourquoi chaque terme de l'équation est écrit ainsi. Une bonne partie n'est notée nulle part.",
      "if_nothing": "On corrige sans comprendre, puis on n'ose plus toucher au cœur du code.", "opening": "Chaque cas vérifié avec elles devient un essai qui reste, et un cours pour les suivants."},
     {"steps": ["Spécifier la méthode numérique"], "trainings": ["Juger une étude de convergence faite par un agent"]},
     [{"text": "Aucune des deux n'a encore donné de date.", "level": "told", "source": TOLD}, {"question": "Quelles parties du code une seule personne sait-elle expliquer ?"}]),
    ({"title": "Soutenir les versions déjà vendues prend le temps des nouveautés", "family": "products", "force": 3, "horizon": "now",
      "story": "Un client garde sa version cinq ans. Chaque question, chaque correction ramène l'équipe en arrière.",
      "if_nothing": "Le produit vieillit pendant qu'on répond bien.", "opening": "Un client bien aidé renouvelle, et ses questions disent quoi bâtir ensuite."},
     {"processes": [D.PROCESSES[2][1]["name"], B.CHANGE]}, [{"text": "Trois personnes sur sept répondent aux clients chaque semaine.", "level": "told", "source": TOLD}]),
    ({"title": "Un client demande où vont ses données quand une IA participe", "family": "rules", "force": 3, "horizon": "soon",
      "story": "La question arrive maintenant dans les appels d'offres.", "if_nothing": "Sans réponse écrite, l'offre n'est pas lue.", "opening": "Une règle claire, montrée d'avance, rassure plus qu'une promesse."},
     {"trainings": ["Ce qu'on ne donne jamais à une IA externe"]}, [{"text": "On suppose que tous les grands clients le demanderont.", "level": "guess"}, {"question": "Qui, chez nous, signe la réponse ?"}]),
    ({"title": "Le logiciel que nous revendons pourrait changer ses conditions", "family": "partners", "force": None, "horizon": "later", "story": "", "if_nothing": "", "opening": ""},
     {}, [{"question": "Que dit le contrat si l'éditeur baisse notre part ?"}]),
]


def fill(api, pid):
    base = "/api/headframe/p/{}".format(pid)
    m = api.get(base)
    names = {p["name"] for p in m["processes"]}
    if m["challenges"] or not {p["name"] for _key, p, _steps in D.PROCESSES} <= names:
        return
    ids = {table: {r.get("name") or r.get("title"): r["id"] for r in m[table]} for table in ("processes", "steps", "pilots", "tools", "trainings")}
    for fields, answers, facts in CHALLENGES:
        body = dict({k: v for k, v in fields.items() if v not in (None, "")}, notes=NOTE)
        body.update({table: [ids[table][name] for name in wanted if name in ids[table]] for table, wanted in answers.items()})
        challenge = api.post(base + "/challenges", body)["created"]
        for fact in facts:
            api.post(base + "/facts", dict(fact, challenge_id=challenge))
