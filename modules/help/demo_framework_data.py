"""The example of DEMO (0.1.0): a FICTITIOUS team that writes numerical-simulation software (thermal, vibration, CFD) and brings AI
into two of its processes. Every name and every figure is invented for the example; nothing here is a market fact or an advice."""

SETTINGS = {"client": "Bureaux d'études qui simulent la chaleur, la vibration et l'écoulement (exemple fictif)",
            "builds": "Un logiciel de simulation numérique : solveurs thermique, vibratoire et CFD", "hourly_rate": 90, "currency": "CAD"}

# key: (name, kind, vendor, use, annual_cost, setup_cost, autonomy, connection, data_rule, status)
TOOLS = [
    ("ide", "Éditeur de code et compilateur C++", "software", "", "Écrire et compiler les solveurs", None, None, "", "manual", "", "adopted"),
    ("git", "Dépôt Git et intégration continue", "software", "", "Versions du code, compilation et essais automatiques", None, None, "", "manual", "", "adopted"),
    ("post", "Post-traitement et tableur", "software", "", "Comparer les courbes et les maillages à la main", None, None, "", "manual", "", "adopted"),
    ("assist", "Assistant IA de programmation", "assistant", "à choisir", "Proposer du code, des essais et des explications dans l'éditeur",
     6000, 2000, "propose", "manual", "Code du solveur permis ; jamais les modèles ni les géométries d'un client.", "pilot"),
    ("agent", "Agent de vérification numérique", "agent", "à choisir", "Lancer les cas de référence, raffiner le maillage, tracer l'ordre de convergence",
     9000, 8000, "approve", "mcp", "Cas de référence publics ou internes seulement ; il n'écrit que dans une branche.", "pilot"),
    ("bench", "Banc d'essais de non-régression", "automation", "interne", "Rejouer chaque nuit tous les cas de référence et signaler les écarts",
     1500, 6000, "", "manual", "", "adopted"),
    ("doc", "Assistant IA de rédaction", "assistant", "à choisir", "Première version des notes de version et de la documentation",
     1200, 500, "propose", "manual", "Aucun nom de client, aucun résultat non publié.", "idea"),
]

# (key, process fields, [(key, step fields, [(activity, actor_before, tools_before, h, actor_after, tools_after, h, checkpoint, measured)])])
PROCESSES = [
    ("solver", {"name": "Livrer une nouvelle version d'un solveur", "area": "Développement de software", "domain": "software",
                "purpose": "Une méthode numérique plus rapide ou plus exacte entre les mains des clients.",
                "customer": "Analystes en simulation chez les clients", "runs_per_year": 10, "lead_before": 60, "lead_target": 38}, [
        ("spec", {"name": "Spécifier la méthode numérique", "employee_effect": 1, "customer_effect": 0, "effort": 2}, [
            ("Lire les articles et choisir le schéma", "human", [], 24, "both", ["assist"], 14, "La personne lit l'article cité avant de retenir le schéma.", None),
            ("Écrire la spécification et les cas de référence", "human", [], 16, "human", [], 16, "", None)]),
        ("code", {"name": "Programmer l'algorithme", "employee_effect": 2, "customer_effect": 0, "effort": 3}, [
            ("Programmer l'assemblage et le solveur", "human", ["ide"], 80, "both", ["ide", "assist"], 52, "Revue de code par une deuxième personne avant la fusion.", None),
            ("Écrire les essais unitaires", "human", ["ide"], 30, "both", ["ide", "assist"], 12, "La personne ajoute au moins un cas limite que l'IA n'a pas proposé.", None),
            ("Relire le code", "human", ["git"], 16, "human", ["git"], 18, "", None)]),
        ("optim", {"name": "Optimiser la vitesse de calcul", "employee_effect": 1, "customer_effect": 2, "effort": 4}, [
            ("Profiler et trouver le point chaud", "human", ["ide"], 20, "both", ["ide", "assist"], 12, "La mesure se refait sur la même machine, trois fois.", None),
            ("Réécrire la boucle critique", "human", ["ide"], 36, "both", ["ide", "assist"], 26, "Mêmes résultats au bit près, ou écart justifié.", None)])]),
    ("verif", {"name": "Vérifier et valider un solveur", "area": "Validation et essais", "domain": "software",
               "purpose": "Prouver que le solveur donne la bonne réponse, et dire jusqu'où.", "customer": "Clients qui signent leurs calculs",
               "runs_per_year": 10, "lead_before": 25, "lead_target": 12}, [
        ("ref", {"name": "Comparer aux solutions de référence", "employee_effect": 2, "customer_effect": 2, "effort": 2}, [
            ("Préparer les cas et les maillages", "human", ["post"], 30, "ai", ["agent"], 2, "La personne approuve la liste des cas et des maillages.", 3),
            ("Mesurer l'ordre de convergence", "human", ["post"], 24, "ai", ["agent"], 2, "La personne refait un cas sur dix à la main.", 4),
            ("Juger les écarts et signer le rapport", "human", ["post"], 12, "human", ["post"], 10, "", 12)]),
        ("nonreg", {"name": "Vérifier la non-régression", "employee_effect": 2, "customer_effect": 1, "effort": 2}, [
            ("Rejouer les cas des versions passées", "human", ["git", "post"], 28, "auto", ["bench"], 1, "Un écart hors tolérance bloque la fusion.", None),
            ("Expliquer les écarts", "human", ["post"], 10, "both", ["post", "assist"], 6, "La cause est écrite par la personne qui a changé le code.", None)])]),
    ("support", {"name": "Aider un client à réussir son étude", "area": "Livraison et support client", "domain": "service",
                 "purpose": "Le client obtient un résultat auquel il fait confiance.", "customer": "Analystes en simulation chez les clients",
                 "runs_per_year": 60, "lead_before": 4, "lead_target": 2}, [
        ("answer", {"name": "Répondre à une question de modélisation", "employee_effect": 0, "customer_effect": 1, "effort": 3}, [
            ("Reproduire le problème du client", "human", [], 3, "human", [], 3, "", None),
            ("Écrire la réponse", "human", [], 2, "both", ["doc"], 1, "La personne relit et signe chaque réponse.", None)]),
        ("notes", {"name": "Publier les notes de version", "employee_effect": 1, "customer_effect": 1, "effort": None}, [
            ("Rédiger ce qui change pour le client", "human", [], None, "both", ["doc"], None, "La personne vérifie chaque phrase contre le code livré.", None)])]),
]

WAVES = [("w1", {"name": "Vague 1 · Validation et essais", "goal": "Libérer l'équipe des vérifications répétées, sans perdre la confiance des clients."},
          ["ref", "nonreg"], "active"),
         ("w2", {"name": "Vague 2 · Développement de software", "goal": "Programmer avec un assistant, une fois la vérification solide."}, ["code"], "planned")]

PILOTS = [
    ("agent", {"name": "Agent de vérification sur le solveur thermique", "kind": "internal", "q1": 1, "q2": 1, "q3": 1, "q4": 1, "q5": 0,
               "hypothesis": "Un agent peut mener une étude de convergence complète que la personne n'a plus qu'à juger.",
               "team": "Une analyste, un développeur, deux jours par semaine", "sponsor": "Direction de l'ingénierie", "separate_team": True,
               "budget": 12000, "stage": "running", "step": "ref"},
     [("Heures par étude de convergence", "h", "down", 66, 16, 19), ("Cas de référence mal conclus", "%", "down", 5, 2, None)]),
    ("client", {"name": "Étude vibratoire partagée avec un client", "kind": "external", "q1": 0, "q2": 0, "q3": 1, "q4": 0, "q5": 0,
                "partner": "Client pilote (fictif)", "hypothesis": "Le client accepte un rapport vérifié par l'agent et signé par une personne.",
                "team": "Support et développement", "sponsor": "Direction des ventes", "stage": "ready", "step": "ref"},
     [("Rapports acceptés sans réserve", "%", "up", 80, 95, None)]),
]

GAINS = [
    ({"title": "Une étude de validation de plus vendue par trimestre", "kind": "client_revenue", "customer": "Clients actuels", "amount": 48000, "confidence": 50,
      "evidence": "Exemple : quatre demandes refusées l'an dernier faute de temps, 12 000 $ chacune."}, "ref", "client"),
    ({"title": "Contrats gardés grâce à des versions sans régression", "kind": "client_kept", "customer": "Clients actuels", "amount": 40000, "confidence": 40,
      "evidence": "Exemple : un client perdu après une régression, il y a deux ans."}, "nonreg", None),
    ({"title": "Calculs plus rapides pour l'analyste", "kind": "client_value", "customer": "Analystes chez les clients", "amount": 60000, "confidence": 30,
      "evidence": "Exemple : 20 % de temps de calcul en moins sur un parc type."}, "optim", None),
    ({"title": "Formation de l'équipe à la revue du code écrit avec une IA", "kind": "investment", "amount": 7000, "confidence": 100,
      "evidence": "Exemple : deux jours pour six personnes."}, "code", None),
]

# (audience, days ago, phase, score, responses, comment, pilot)
PULSES = [
    ("employees", 95, "before", 6.1, 9, "Trop de soirées à refaire les mêmes comparaisons.", None),
    ("customers", 90, "before", 7.0, 12, "Bons résultats, mais les versions arrivent tard.", None),
    ("employees", 30, "during", 6.8, 9, "L'agent enlève la partie pénible ; on veut comprendre ce qu'il fait.", "agent"),
    ("employees", 6, "during", 7.4, 8, "On lui fait confiance depuis qu'on refait un cas sur dix.", "agent"),
]

# (fields, step, tests, results of the tests already run)
RISKS = [
    ({"title": "L'agent conclut à tort qu'un cas converge", "cause": "maillage trop grossier ou norme mal choisie", "consequence": "un solveur faux est livré",
      "category": "qualite", "probability": 4, "impact": 5, "response": "reduire", "action": "Refaire un cas sur dix à la main ; solution exacte obligatoire",
      "residual_p": 2, "residual_i": 5}, "ref", ["TST-PRO-01", "TST-PRO-10"]),
    ({"title": "Des données d'un client partent dans un outil externe", "cause": "modèle collé dans l'assistant", "consequence": "bris de contrat",
      "category": "donnees", "probability": 3, "impact": 5, "response": "eviter", "action": "Règle écrite par outil, rappel dans l'éditeur, échantillon relu",
      "residual_p": 1, "residual_i": 5}, "code", ["TST-PRO-03"]),
    ({"title": "L'équipe perd la main sur la vérification", "cause": "plus personne ne fait une étude à la main", "consequence": "plus de jugement critique",
      "category": "humain", "probability": 3, "impact": 4, "response": "reduire", "action": "Une étude complète à la main par personne et par an"}, "ref", ["TST-PRO-07"]),
    ({"title": "Le fournisseur de l'agent change ses prix ou son modèle", "cause": "dépendance à un seul fournisseur", "consequence": "coût ou qualité qui bouge",
      "category": "fournisseur", "probability": 3, "impact": 3, "response": "accepter", "action": "Garder la procédure sans agent à jour"}, None, ["TST-PRO-04"]),
]

# (activity, fields, tests)
FMEA = [
    ("Mesurer l'ordre de convergence", {"failure_mode": "L'ordre est lu hors du régime asymptotique", "effect": "Le client reçoit un solveur moins exact qu'annoncé",
     "cause": "Trop peu de maillages, ou mal raffinés", "severity": 9, "occurrence": 5, "detection": 6, "prevention": "Trois maillages au minimum",
     "current_control": "Une personne regarde la courbe", "action": "Solution manufacturée et critère d'ordre dans l'essai", "after_o": 3, "after_d": 3}, ["TST-PRO-10"]),
    ("Écrire les essais unitaires", {"failure_mode": "Un cas limite n'est pas essayé", "effect": "Plantage chez le client", "cause": "L'IA propose les cas habituels",
     "severity": 7, "occurrence": 5, "detection": 5, "prevention": "Une personne ajoute un cas limite", "current_control": "Revue de code",
     "action": "Liste des cas limites par type de solveur", "after_o": 3, "after_d": 4}, ["TST-PRO-11"]),
    ("Rejouer les cas des versions passées", {"failure_mode": "La tolérance cache un vrai écart", "effect": "Les études passées du client ne se refont plus à l'identique",
     "cause": "Tolérance unique pour tous les cas", "severity": 8, "occurrence": 3, "detection": 4, "prevention": "Tolérance écrite par cas",
     "current_control": "Rapport de nuit", "action": "", "after_o": None, "after_d": None}, ["TST-PRO-11"]),
]

PLAN = ("Contrôle des risques · Vague 1 (exemple)", ["TST-PRO-01", "TST-PRO-03", "TST-PRO-10", "TST-PRO-11"], "Agent v0, solveur thermique",
        {"TST-PRO-03": ("passed", "Exemple fictif : 30 requêtes relues, aucune donnée de client."),
         "TST-PRO-11": ("passed", "Exemple fictif : 214 cas rejoués, aucun écart hors tolérance."),
         "TST-PRO-01": ("passed", "Exemple fictif : 20 cas, une erreur, comme la méthode à la main.")})
