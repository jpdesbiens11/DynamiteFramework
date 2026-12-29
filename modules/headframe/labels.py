"""The words of Headframe: every list of values, its French label, and the prefix of the codes. One place for the server, the
screens (they receive them with the model) and the « ↔ IA » prompts."""

CODES = {"processes": "P", "steps": "E", "activities": "A", "tools": "O", "waves": "V", "pilots": "PP", "criteria": "K",
         "gains": "G", "pulses": "S", "risks": "R", "fmea": "D"}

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


def public():
    return {"areas": list(AREAS), "domains": DOMAINS, "actors": ACTORS, "tool_kinds": TOOL_KINDS, "autonomy": AUTONOMY,
            "connections": CONNECTIONS, "tool_statuses": TOOL_STATUSES, "wave_statuses": WAVE_STATUSES, "pilot_kinds": PILOT_KINDS,
            "pilot_modes": PILOT_MODES, "stages": STAGES, "decisions": DECISIONS, "directions": DIRECTIONS, "gain_kinds": GAIN_KINDS,
            "audiences": AUDIENCES, "phases": PHASES, "risk_categories": RISK_CATEGORIES, "responses": RESPONSES,
            "action_statuses": ACTION_STATUSES, "control": CONTROL, "effects": {str(k): v for k, v in EFFECTS.items()},
            "efforts": {str(k): v for k, v in EFFORTS.items()}, "questions": list(QUESTIONS)}
