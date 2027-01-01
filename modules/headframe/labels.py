"""The words of Forge: every list of values, its French label, and the prefix of the codes. One place for the server, the
screens (they receive them with the model) and the « ↔ IA » prompts."""

CODES = {"processes": "P", "steps": "E", "activities": "A", "tools": "O", "waves": "V", "pilots": "PP", "criteria": "K",
         "gains": "G", "pulses": "S", "risks": "R", "fmea": "D", "options": "M", "trainings": "F", "challenges": "CH", "facts": "Q"}

AREAS = ("Stratégie et portefeuille", "Ventes et marketing", "Recherche et ingénierie", "Développement de software",
         "Validation et essais", "Qualité et conformité", "Achats et fabrication", "Livraison et support client",
         "Ressources humaines et formation", "Finance et administration", "Informatique (IT)")
DOMAINS = {"software": "Software", "mechanical": "Mécanique", "hardware": "Hardware", "mixed": "Software + mécanique + hardware",
           "service": "Service"}
ACTORS = {"human": "Humain", "both": "Humain + IA", "ai": "IA", "auto": "Automatisé", "none": "Absent"}
TOOL_KINDS = {"software": "Software", "assistant": "Assistant IA", "agent": "Agent IA", "automation": "Automatisation",
              "hardware": "Équipement"}
AI_KINDS = ("assistant", "agent")
AUTONOMY = {"": "—", "propose": "Propose, une personne fait", "approve": "Fait, une personne approuve",
            "auto": "Fait seul, contrôle après coup"}
CONNECTIONS = {"manual": "Copier-coller", "api": "API (prévue)", "mcp": "MCP (prévue)"}
TOOL_STATUSES = {"idea": "Idée", "pilot": "En pilote", "adopted": "Adopté", "dropped": "Abandonné"}
WAVE_STATUSES = {"planned": "Planifiée", "active": "En cours", "done": "Terminée"}
PILOT_KINDS = {"internal": "Interne", "external": "Externe (avec un client)"}
PILOT_MODES = {"": "À décider", "sustaining": "Amélioration continue", "disruptive": "Technologie disruptive"}
STAGES = {"idea": "Idée", "ready": "Prêt à démarrer", "running": "En cours", "done": "Terminé"}
DECISIONS = {"": "— à décider —", "extend": "Étendre", "pivot": "Pivoter", "stop": "Arrêter"}
DIRECTIONS = {"down": "Plus bas, c'est mieux", "up": "Plus haut, c'est mieux"}
GAIN_KINDS = {"client_revenue": "Nouveau revenu client", "client_kept": "Contrat client gardé", "client_price": "Meilleur prix de vente",
              "cost_avoided": "Coût évité", "recurring_cost": "Coût récurrent", "investment": "Investissement (une fois)",
              "client_value": "Valeur créée chez le client"}
GAIN_SIGNS = {"client_revenue": 1, "client_kept": 1, "client_price": 1, "cost_avoided": 1, "recurring_cost": -1,
              "investment": 0, "client_value": 0}  # 0: shown apart, never in the yearly balance
COST_KINDS = ("recurring_cost", "investment")  # what an idea costs, not what it brings (0.5.0)
AUDIENCES = {"employees": "Employés", "customers": "Clients"}
PHASES = {"before": "Avant", "during": "Pendant", "after": "Après"}
RISK_CATEGORIES = {"qualite": "Qualité du résultat", "donnees": "Données et confidentialité", "humain": "Adoption et compétences",
                   "client": "Client et marché", "securite": "Sécurité et sûreté", "conformite": "Normes, contrats et propriété",
                   "fournisseur": "Dépendance à un fournisseur", "couts": "Coûts", "delais": "Délais"}
RESPONSES = {"": "— à choisir —", "eviter": "Éviter", "reduire": "Réduire", "transferer": "Transférer", "accepter": "Accepter"}
ACTION_STATUSES = {"open": "À faire", "in_progress": "En cours", "done": "Fait"}
LEVELS = ((15, "critique", "Critique"), (10, "eleve", "Élevé"), (5, "moyen", "Moyen"), (1, "faible", "Faible"))
CONTROL = {"none": "Sans essai", "todo": "Essai à faire", "failed": "Non contrôlé", "passed": "Contrôlé"}
EFFECTS = {-2: "Forte baisse", -1: "Baisse", 0: "Neutre", 1: "Hausse", 2: "Forte hausse"}
EFFORTS = {1: "Très faible", 2: "Faible", 3: "Moyen", 4: "Élevé", 5: "Très élevé"}
# Christensen, The Innovator's Dilemma: three « yes » or more, and the change is probably disruptive (the number 3 is ours)
QUESTIONS = ("Nos meilleurs clients actuels ne le demandent pas encore.",
             "Aujourd'hui, c'est moins bon que notre façon de faire sur les critères habituels.",
             "C'est plus simple, moins cher ou accessible à des gens qui ne pouvaient pas le faire.",
             "Le marché ou l'usage de départ est petit, ou impossible à chiffrer.",
             "Nos marges, nos habitudes ou nos indicateurs poussent à le mettre de côté.")
DISRUPTIVE_FROM = 3
# 0.3.0 (D-F-027): what the same book asks for once the change is disruptive; a rule is kept when its fields are filled (compute.dilemma). The last one is ours
DILEMMA = ((("separate_team",), "Une petite équipe à part, avec du temps à elle."),
           (("partner",), "Un premier client petit, qui a vraiment besoin de la nouveauté."),
           (("criteria",), "Des critères à lui : pas les marges ni les volumes du reste de l'entreprise."),
           (("budget",), "Peu d'argent, et le droit de se tromper une fois ou deux."),
           (("sponsor",), "Une personne de la direction le protège du quotidien."),
           (("borrows", "skips"), "Les gens et les essais de l'entreprise, mais pas ses habitudes."),
           (("fences",), "Des clôtures : ce que même cette équipe ne fait pas."))

# ---- 0.2.0 (D-F-016): where an AI helps. Five answers per step, 0 to 2; after Brynjolfsson and Mitchell (Science, 2017), shortened.
FIT = (("fit_repeat", "Répétition", "Ce travail revient souvent et se ressemble d'une fois à l'autre."),
       ("fit_digital", "Numérique", "Il se fait sur un ordinateur : texte, code, tableaux, images."),
       ("fit_data", "Données", "Les exemples existent, et on a le droit de les donner à l'outil."),
       ("fit_check", "Vérifiable", "Une personne ou un essai peut dire vite si le résultat est bon."),
       ("fit_error", "Rattrapable", "Une erreur se voit et se corrige avant d'atteindre le client."))
FIT_ANSWERS = {0: "Non", 1: "En partie", 2: "Oui"}
FIT_FIRST = {"fit_data": "Préparez les données, ou obtenez le droit de les donner.", "fit_check": "Trouvez d'abord comment vérifier le résultat.",
             "fit_error": "Ajoutez un contrôle avant le client."}  # a « no » here stops everything: what to do first
FIT_CAREFUL, FIT_GOOD = 40, 70  # out of 100: a home choice, written on the page
FIT_VERDICTS = {"": "À évaluer", "good": "Bon terrain", "careful": "Avec prudence", "blocked": "À préparer", "low": "Peu d'avantage"}
FIT_HELP = {"": "", "agent": "Un script ou un agent ; une personne approuve", "assistant": "Un assistant propose ; une personne décide",
            "human": "Une personne, pour l'instant"}
# ---- 0.2.0 (D-F-017): an option = a model, the place where it runs, and what it costs
PLACES = {"web": "Web, par abonnement", "api": "API, à l'usage", "vps": "VPS (serveur loué)", "gpu_rent": "GPU loué",
          "gpu_local": "GPU local (acheté)", "pc": "Poste déjà là"}
DATA_PLACES = {"": "À préciser", "vendor": "Chez le fournisseur", "rented": "Sur un serveur loué", "inside": "Dans l'entreprise"}
OPTION_STATUSES = {"idea": "À comparer", "chosen": "Retenue", "dropped": "Écartée"}
YESNO = {"": "À vérifier", "yes": "Oui", "no": "Non"}
# ---- 0.3.0 (D-F-028): what may be given outside at a step, to an AI or to a supplier (keeps.py)
LEAVES = {"": "À décider", "nothing": "Rien : les experts le gardent", "client": "Rien : cela appartient au client", "pieces": "Des morceaux seulement", "rule": "Ce que permet la règle de l'outil"}
PIECE_RULES = ("Il ne sert à rien seul : ni équation, ni plan d'ensemble, ni client.",
               "Tous les morceaux confiés au même fournisseur se jugent ensemble.",
               "Une fois remis en place, un essai fait dans l'entreprise prouve qu'il est bon.")
LEAKS = {"alone": "Les experts gardent cette étape, mais une IA la ferait seule.", "outside": "Rien ne doit sortir, mais un outil de l'étape envoie les données dehors.",
         "undecided": "Un outil de l'étape envoie les données dehors : dites ce qui peut sortir."}
# ---- 0.2.0 (D-F-018): the training a changed step asks for
FORMATS = {"demo": "Démonstration", "workshop": "Atelier sur un vrai cas", "pair": "En binôme", "self": "À son rythme", "course": "Cours externe"}
TRAINING_STATUSES = {"planned": "Prévue", "running": "En cours", "done": "Terminée"}
# ---- 0.6.0 (D-F-037, JP: « une compagnie de logiciel doit supporter ses produits existants, régler les change management, les améliorer, créer des nouveaux
# produits utilisables, innover, etc. »): the kinds of work of a company, in the order of that sentence. Every one of them is shown, even with nothing
# in it: a work that nobody described is a work that nobody counts
NATURES = {"": "À préciser", "support": "Soutenir les produits existants", "change": "Gérer les changements", "improve": "Améliorer les produits",
           "create": "Créer de nouveaux produits", "innovate": "Innover", "run": "Faire fonctionner l'entreprise"}
APART = "innovate"  # judged on what it teaches, never ranked against the rest: by gain and effort, it would lose to the support every time
# what proves that a costly tool is worth its price, best first (branches.py)
TRIALS = {"proven": "Gain prouvé dans Testing", "extended": "Projet pilote concluant", "running": "Projet pilote en cours", "planned": "Projet pilote prévu",
          "stopped": "Projet pilote arrêté", "none": "Aucun essai"}
# what a branch still misses before it can be compared
MISSING = {"steps": "ses étapes", "runs": "combien de fois par an", "hours": "les heures", "effort": "l'effort", "prices": "le prix d'un outil", "rate": "le taux horaire"}
# ---- 0.6.0 (D-F-039): the challenges of the company, before the survey. The families fit any company; the force is told as a wind, from what it does
# to the company, so that two people give the same number
FAMILIES = {"customers": "Clients et prix", "rivals": "Concurrents et nouveaux venus", "technology": "Technologie et IA", "people": "Gens et savoir-faire", "products": "Produits à soutenir",
            "partners": "Partenaires et fournisseurs", "rules": "Règles, contrats et données", "money": "Argent et façon de vendre"}
FORCES = {1: "Légère brise", 2: "Bonne brise", 3: "Vent fort", 4: "Coup de vent", 5: "Tempête"}
FORCE_MEANS = {1: "se remarque à peine", 2: "se sent déjà", 3: "ralentit l'entreprise", 4: "menace une de ses activités", 5: "menace l'entreprise elle-même"}
STRONG = 4  # from here on, a challenge that nothing answers is said aloud (advice.py)
HORIZONS = {"now": "Déjà là", "soon": "D'ici un an", "later": "D'ici trois ans"}
# how sure a fact is. « told » and « measured » are about this company alone: they never leave with a framework (rt_foreign.py)
EVIDENCE = {"guess": "Supposé, à confirmer", "extract": "Lu dans un extrait seulement", "read": "Lu à la source", "told": "Dit par l'entreprise", "measured": "Mesuré dans l'entreprise"}
# how far the answer is, the furthest that one of its parts has gone (challenges.py)
REPLIES = {"none": "Sans réponse", "planned": "Réponse prévue", "doing": "Réponse en chantier", "proven": "Un gain prouvé"}
SOLID, INSIDE = ("read", "told", "measured"), ("told", "measured")
# ---- 0.4.0 (D-F-033, JP: « headframe va être le chantier de construction de rénovation des processus et outils et façon de faire en Co-Intelligence »):
# the phases of the site, in the order of the work. The left menu (static/js/headframe/headframe.js), the overview, « Déploiement » (rollout.py), the
# advice, the slides and « Débuter » follow this list. A phase is never called a step: a step is E-4, of a process.
# key, name, short name (a column), what is done in it, its pages in order
SITE = (("survey", "Relevé de l'existant", "Relevé", "Décrire le travail tel qu'il se fait aujourd'hui, avant de toucher à quoi que ce soit.", ("tree",)),
        ("plans", "Plans", "Plans", "Voir où l'IA aide, puis dessiner la nouvelle façon de faire à côté de l'ancienne.", ("fit", "compare", "tools")),
        ("budget", "Budget et échéancier", "Budget", "Chiffrer les outils, choisir l'ordre des travaux, obtenir le feu vert de la direction.", ("options", "branches", "priorities", "strategy")),
        ("safety", "Sécurité du chantier", "Sécurité", "Trouver ce qui peut mal tourner avant de commencer, et l'essai qui prouve que c'est contrôlé.", ("risks", "fmea")),
        ("sample", "Pièce témoin", "Pièce témoin", "Refaire un seul cas d'abord, et le juger sur du vrai : c'est le projet pilote.", ("pilots",)),
        ("works", "Travaux", "Travaux", "Former les gens, puis changer quelques étapes à la fois, une vague après l'autre.", ("training", "rollout")),
        ("handover", "Réception", "Réception", "Mesurer les gains réels et la satisfaction, puis accepter le résultat, ou y revenir.", ("gains", "pulse")))
PHASE_OF = {page: n for n, (_key, _name, _short, _text, pages) in enumerate(SITE, 1) for page in pages}
BEFORE = ("overview", "challenges")  # they stand before the seven phases: the whole site at a glance, then why it exists (0.6.0)
PHASE_STATES = {"ok": "Fait", "doing": "En cours", "todo": "À faire", "stop": "Bloqué", "skip": "Sans objet"}


def public():
    return {"areas": list(AREAS), "domains": DOMAINS, "actors": ACTORS, "tool_kinds": TOOL_KINDS, "autonomy": AUTONOMY,
            "connections": CONNECTIONS, "tool_statuses": TOOL_STATUSES, "wave_statuses": WAVE_STATUSES, "pilot_kinds": PILOT_KINDS,
            "pilot_modes": PILOT_MODES, "stages": STAGES, "decisions": DECISIONS, "directions": DIRECTIONS, "gain_kinds": GAIN_KINDS,
            "audiences": AUDIENCES, "phases": PHASES, "risk_categories": RISK_CATEGORIES, "responses": RESPONSES, "natures": NATURES, "trials": TRIALS, "missing": MISSING,
            "action_statuses": ACTION_STATUSES, "control": CONTROL, "effects": {str(k): v for k, v in EFFECTS.items()},
            "efforts": {str(k): v for k, v in EFFORTS.items()}, "questions": list(QUESTIONS),
            "fit": [list(f) for f in FIT], "fit_answers": {str(k): v for k, v in FIT_ANSWERS.items()}, "fit_verdicts": FIT_VERDICTS, "fit_help": FIT_HELP, "fit_first": FIT_FIRST, "fit_limits": [FIT_CAREFUL, FIT_GOOD],
            "places": PLACES, "data_places": DATA_PLACES, "option_statuses": OPTION_STATUSES, "formats": FORMATS, "leaves": LEAVES, "leaks": LEAKS, "piece_rules": list(PIECE_RULES),
            "families": FAMILIES, "forces": {str(k): v for k, v in FORCES.items()}, "force_means": {str(k): v for k, v in FORCE_MEANS.items()}, "horizons": HORIZONS, "evidence": EVIDENCE, "replies": REPLIES,
            "training_statuses": TRAINING_STATUSES, "site": [{"key": key, "name": name, "short": short, "text": text, "pages": list(pages)} for key, name, short, text, pages in SITE], "phase_states": PHASE_STATES}
