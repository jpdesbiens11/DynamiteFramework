"""The fields of every table of Forge: label, kind, limits (crud.Col). A field that is not here cannot be written."""
from . import labels as L
from .crud import Col, Table

HOURS = dict(kind="num", lo=0, hi=100000)
MONEY = dict(kind="num", lo=0, hi=1e12)
SCALE5 = dict(kind="int", lo=1, hi=5)
SCALE10 = dict(kind="int", lo=1, hi=10)

T = {t.key: t for t in (
    Table("processes", "Processus", "name", {
        "name": Col("Nom du processus", required=True, hint="ce que l'entreprise fait, ex. « Livrer une version du solveur »."),
        "area": Col("Fonction de l'entreprise", limit=80),
        "domain": Col("Domaine", "enum", options=L.DOMAINS), "nature": Col("Nature du travail", "enum", options=L.NATURES),
        "purpose": Col("Ce qu'il apporte", "long", 1000), "customer": Col("Client du processus", limit=200),
        "runs_per_year": Col("Fois par an", "num", lo=0, hi=1000000), "hourly_rate": Col("Taux horaire du processus", **MONEY),
        "lead_before": Col("Délai actuel (jours)", **HOURS), "lead_target": Col("Délai cible (jours)", **HOURS),
        "lead_measured": Col("Délai mesuré (jours)", **HOURS),
        "owner_id": Col("Responsable", "user"), "notes": Col("Notes", "long", 4000)}, limit=100, page="tree"),
    Table("steps", "Étape", "name", {
        "process_id": Col("Processus", "ref", ref="processes", required=True, hint="choisissez le processus qui contient l'étape."),
        "name": Col("Nom de l'étape", required=True, hint="un verbe et son complément, ex. « Vérifier le solveur »."),
        "description": Col("Description", "long", 2000),
        "employee_effect": Col("Effet sur les employés", "int", lo=-2, hi=2), "customer_effect": Col("Effet sur les clients", "int", lo=-2, hi=2),
        "effort": Col("Effort du changement", **SCALE5),
        **{key: Col(label, "int", lo=0, hi=2) for key, label, _question in L.FIT},
        "leaves": Col("Ce qui peut sortir de l'entreprise", "enum", options=L.LEAVES),
        "notes": Col("Notes", "long", 4000)}, limit=600, page="tree"),
    Table("activities", "Activité", "name", {
        "step_id": Col("Étape", "ref", ref="steps", required=True, hint="choisissez l'étape qui contient l'activité."),
        "name": Col("Nom de l'activité", required=True, hint="un verbe et son complément, ex. « Écrire les cas d'essai »."),
        "actor_before": Col("Qui, aujourd'hui", "enum", options=L.ACTORS), "actor_after": Col("Qui, dans la cible", "enum", options=L.ACTORS),
        "hours_before": Col("Heures aujourd'hui", **HOURS), "hours_after": Col("Heures cible", **HOURS),
        "hours_measured": Col("Heures mesurées", **HOURS),
        "checkpoint": Col("Contrôle humain", limit=400), "notes": Col("Notes", "long", 4000)}, limit=2000, page="compare"),
    Table("tools", "Outil", "name", {
        "name": Col("Nom de l'outil", required=True, hint="le nom que l'équipe utilise."),
        "kind": Col("Nature", "enum", options=L.TOOL_KINDS), "vendor": Col("Fournisseur", limit=120), "use": Col("À quoi il sert", limit=600),
        "annual_cost": Col("Coût par an", **MONEY), "setup_cost": Col("Coût de mise en place", **MONEY),
        "autonomy": Col("Autonomie", "enum", options=L.AUTONOMY), "connection": Col("Connexion", "enum", options=L.CONNECTIONS),
        "data_rule": Col("Règle sur les données", limit=600), "status": Col("Statut", "enum", options=L.TOOL_STATUSES),
        "owner_id": Col("Responsable", "user"), "notes": Col("Notes", "long", 4000)}, limit=300, page="tools"),
    Table("waves", "Vague", "name", {
        "name": Col("Nom de la vague", limit=120, required=True, hint="ex. « Vague 1 · Validation et essais »."),
        "goal": Col("But de la vague", limit=600), "start_date": Col("Début", "date"), "end_date": Col("Fin", "date")}, limit=100, page="priorities"),
    Table("pilots", "Projet pilote", "name", {
        "name": Col("Nom du pilote", required=True, hint="ex. « Agent de vérification sur le solveur thermique »."),
        "kind": Col("Interne ou externe", "enum", options=L.PILOT_KINDS), "mode": Col("Type de changement", "enum", options=L.PILOT_MODES),
        "q1": Col("Question 1", "int", lo=0, hi=1), "q2": Col("Question 2", "int", lo=0, hi=1), "q3": Col("Question 3", "int", lo=0, hi=1),
        "q4": Col("Question 4", "int", lo=0, hi=1), "q5": Col("Question 5", "int", lo=0, hi=1),
        "partner": Col("Client ou partenaire", limit=200), "hypothesis": Col("Hypothèse à vérifier", "long", 1000),
        "benefits": Col("Retombées attendues", "long", 1000), "tooling": Col("Outils et modèles", "long", 600), "hardware": Col("Matériel (HW)", "long", 400),
        "team": Col("Équipe", limit=400), "sponsor": Col("Direction qui protège le pilote", limit=200),
        "separate_team": Col("Équipe à part", "bool"), "budget": Col("Budget", **MONEY),
        "pace": Col("Son rythme", limit=300), "borrows": Col("Ce qu'elle emprunte à l'entreprise", "long", 400),
        "skips": Col("Ce qu'elle ne suit pas", "long", 400), "fences": Col("Ses clôtures", "long", 600),
        "start_date": Col("Début", "date"), "end_date": Col("Fin", "date"), "stage": Col("Avancement", "enum", options=L.STAGES),
        "decision": Col("Décision", "enum", options=L.DECISIONS), "learned": Col("Ce qu'on a appris", "long", 4000),
        "process_id": Col("Processus démontré", "ref", ref="processes"), "step_id": Col("Étape démontrée", "ref", ref="steps"),
        "owner_id": Col("Responsable", "user")}, limit=100, page="pilots"),
    Table("criteria", "Critère de succès", "name", {
        "pilot_id": Col("Projet pilote", "ref", ref="pilots", required=True, hint="choisissez le pilote."),
        "name": Col("Critère", required=True, hint="ce qu'on mesure, ex. « Heures par cas de vérification »."),
        "unit": Col("Unité", limit=30), "direction": Col("Sens", "enum", options=L.DIRECTIONS),
        "baseline": Col("Avant", "num", lo=-1e12, hi=1e12), "target": Col("Cible", "num", lo=-1e12, hi=1e12),
        "measured": Col("Mesuré", "num", lo=-1e12, hi=1e12)}, limit=500, page="pilots"),
    Table("gains", "Gain", "title", {
        "title": Col("Gain", required=True, hint="ex. « Deux études de plus vendues par an »."),
        "kind": Col("Nature", "enum", options=L.GAIN_KINDS), "customer": Col("Client", limit=200),
        "amount": Col("Montant par an", **MONEY), "confidence": Col("Confiance (%)", "int", lo=0, hi=100, default=50),
        "measured": Col("Montant mesuré", **MONEY), "evidence": Col("Sur quoi l'estimation s'appuie", limit=600),
        "step_id": Col("Étape", "ref", ref="steps"), "pilot_id": Col("Projet pilote", "ref", ref="pilots"),
        "notes": Col("Notes", "long", 4000)}, limit=500, page="gains"),
    Table("pulses", "Mesure de satisfaction", "comment", {
        "audience": Col("Qui a répondu", "enum", options=L.AUDIENCES), "date": Col("Date", "date", required=True),
        "phase": Col("Moment", "enum", options=L.PHASES),
        "score": Col("Note (0 à 10)", "num", lo=0, hi=10, required=True, hint="la moyenne des réponses, de 0 à 10."),
        "responses": Col("Nombre de réponses", "int", lo=1, hi=1000000), "comment": Col("Ce que les gens disent", "long", 2000),
        "process_id": Col("Processus", "ref", ref="processes"), "pilot_id": Col("Projet pilote", "ref", ref="pilots")}, limit=1000, page="pulse"),
    Table("risks", "Risque", "title", {
        "title": Col("Risque", required=True, hint="« Si <cause>, alors <événement> » en quelques mots."),
        "cause": Col("Cause", limit=400), "consequence": Col("Conséquence", limit=400),
        "category": Col("Catégorie", "enum", options=L.RISK_CATEGORIES),
        "probability": Col("Probabilité", default=3, **SCALE5), "impact": Col("Impact", default=3, **SCALE5),
        "response": Col("Réponse", "enum", options=L.RESPONSES), "action": Col("Action", limit=600),
        "action_status": Col("Statut de l'action", "enum", options=L.ACTION_STATUSES), "owner_id": Col("Responsable", "user"),
        "due_date": Col("Échéance", "date"), "residual_p": Col("Probabilité après l'action", **SCALE5),
        "residual_i": Col("Impact après l'action", **SCALE5), "process_id": Col("Processus", "ref", ref="processes"),
        "step_id": Col("Étape", "ref", ref="steps"), "notes": Col("Notes", "long", 4000)}, limit=300, page="risks"),
    Table("fmea", "Ligne du DFMEA", "failure_mode", {
        "activity_id": Col("Activité", "ref", ref="activities", required=True, hint="choisissez l'activité qui peut mal se passer."),
        "failure_mode": Col("Mode de défaillance", limit=300, required=True, hint="comment l'activité rate, ex. « Un cas limite n'est pas essayé »."),
        "effect": Col("Effet", limit=400), "cause": Col("Cause", limit=400),
        "severity": Col("Gravité S", **SCALE10), "occurrence": Col("Occurrence O", **SCALE10), "detection": Col("Détection D", **SCALE10),
        "prevention": Col("Prévention actuelle", limit=400), "current_control": Col("Contrôle actuel", limit=400),
        "action": Col("Action", limit=600), "action_status": Col("Statut de l'action", "enum", options=L.ACTION_STATUSES),
        "owner_id": Col("Responsable", "user"), "due_date": Col("Échéance", "date"),
        "after_o": Col("Occurrence après l'action", **SCALE10), "after_d": Col("Détection après l'action", **SCALE10),
        "notes": Col("Notes", "long", 4000)}, limit=500, page="fmea"),
    Table("options", "Option", "name", {
        "name": Col("Nom de l'option", required=True, hint="ex. « API, modèle moyen », « GPU local, modèle ouvert »."),
        "place": Col("Où ça tourne", "enum", options=L.PLACES),  # its status is a decision of its own: options.py
        "model": Col("Modèle d'IA", limit=160), "provider": Col("Fournisseur", limit=120),
        "tool_id": Col("Pour quel outil ou agent", "ref", ref="tools"),
        "seats": Col("Personnes", "num", lo=0, hi=100000), "seat_month": Col("Prix par personne et par mois", **MONEY),
        "requests_month": Col("Demandes par mois", "num", lo=0, hi=1e9), "tokens_in": Col("Jetons lus par demande", "num", lo=0, hi=1e8),
        "tokens_out": Col("Jetons écrits par demande", "num", lo=0, hi=1e8),
        "price_in": Col("Prix du million de jetons lus", **MONEY), "price_out": Col("Prix du million de jetons écrits", **MONEY),
        "fixed_month": Col("Prix fixe par mois", **MONEY), "hour_price": Col("Prix par heure", **MONEY),
        "hours_month": Col("Heures de marche par mois", "num", lo=0, hi=744),
        "purchase": Col("Prix d'achat", **MONEY), "life_years": Col("Durée de vie (années)", "num", lo=0.5, hi=20),
        "power_w": Col("Puissance (watts)", "num", lo=0, hi=100000), "power_price": Col("Prix du kWh", "num", lo=0, hi=10),
        "admin_hours": Col("Heures d'entretien par mois", "num", lo=0, hi=744), "setup_hours": Col("Heures de mise en place", "num", lo=0, hi=10000),
        "fx": Col("Taux de change des prix", "num", lo=0.0001, hi=10000),
        "memory_gb": Col("Mémoire du GPU (Go)", "num", lo=0, hi=100000), "memory_need": Col("Mémoire demandée par le modèle (Go)", "num", lo=0, hi=100000),
        "data_place": Col("Où vont les données", "enum", options=L.DATA_PLACES), "data_ok": Col("Permis par la règle sur les données", "enum", options=L.YESNO),
        "quality": Col("Bonnes réponses sur vos cas (%)", "num", lo=0, hi=100),
        "source": Col("Source du prix", limit=400), "price_date": Col("Prix vérifié le", "date"),
        "notes": Col("Notes", "long", 4000)}, limit=100, page="options"),
    Table("trainings", "Formation", "title", {
        "title": Col("Ce qu'on apprend", required=True, hint="ex. « Vérifier un résultat proposé par une IA »."),
        "audience": Col("Pour qui", limit=200), "skill": Col("Ce que la personne saura faire", "long", 1000),
        "format": Col("Forme", "enum", options=L.FORMATS), "status": Col("Avancement", "enum", options=L.TRAINING_STATUSES),
        "people": Col("Personnes à former", "int", lo=0, hi=100000), "trained": Col("Personnes formées", "int", lo=0, hi=100000),
        "hours": Col("Heures par personne", **HOURS), "date": Col("Date", "date"),
        "process_id": Col("Processus", "ref", ref="processes"), "step_id": Col("Étape", "ref", ref="steps"),
        "tool_id": Col("Outil ou agent", "ref", ref="tools"), "owner_id": Col("Qui forme", "user"), "notes": Col("Notes", "long", 4000)}, limit=200, page="training"),
    Table("challenges", "Défi", "title", {  # what answers it is a list of links: challenges.py
        "title": Col("Le défi en une phrase", required=True, hint="ce qui arrive à l'entreprise, ex. « De petites équipes livrent plus vite »."),
        "family": Col("D'où il vient", "enum", options=L.FAMILIES), "force": Col("Force du vent", **SCALE5), "horizon": Col("Quand", "enum", options=L.HORIZONS),
        "story": Col("Ce qui se passe", "long", 4000), "if_nothing": Col("Si on ne fait rien", "long", 2000),
        "opening": Col("L'ouverture : ce que l'entreprise peut y gagner", "long", 2000), "notes": Col("Notes", "long", 4000)}, limit=60, page="challenges"),
    Table("facts", "Fait ou question", "question", {
        "challenge_id": Col("Défi", "ref", ref="challenges", required=True, hint="choisissez le défi que ce fait ou cette question éclaire."),
        "question": Col("La question à poser", limit=400), "text": Col("Ce qu'on sait, ou la réponse", "long", 2000),
        "level": Col("À quel point est-ce sûr ?", "enum", options=L.EVIDENCE), "source": Col("D'où ça vient", limit=300), "url": Col("Adresse de la page", limit=600),
        "seen_on": Col("Lu ou dit le", "date")}, limit=600, page="challenges", other="text"),
)}

SETTINGS = {
    "client": Col("Le client", limit=200), "builds": Col("Ce qu'on construit pour lui", limit=300),
    "hourly_rate": Col("Taux horaire moyen", "num", lo=0, hi=100000), "currency": Col("Devise", "enum", options={
        "CAD": "$ CA", "USD": "$ US", "EUR": "€", "CHF": "CHF", "GBP": "£"}),
    "w_time": Col("Poids du temps", "int", lo=0, hi=100, default=0), "w_money": Col("Poids de l'argent", "int", lo=0, hi=100, default=0),
    "w_employees": Col("Poids des employés", "int", lo=0, hi=100, default=0), "w_customers": Col("Poids des clients", "int", lo=0, hi=100, default=0),
    "wave_limit": Col("Étapes par vague", "int", lo=1, hi=20, default=3),
    "audience": Col("Présenté à", limit=200), "message": Col("Le message en une phrase", limit=300), "decision": Col("La décision demandée", "long", 600)}
