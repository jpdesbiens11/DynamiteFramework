"""Documentation of Forge, the first module (0.1.0, D-F-002): same shape as module_docs.py. Its pages stand in the order of the building
site (0.4.0, D-F-033: SITE in modules/headframe/labels.py)."""


def entry(_m, _part):
    return _m("headframe", "Forge", -60, ["christensen", "brynjolfsson", "wsjf", "iso31000", "aiag", "nist_rmf"], fr={
        "role": "L'atelier où les processus, les outils et les façons de faire de l'entreprise se refont en co-intelligence.",
        "why": "La forge est l'atelier au pied de l'échafaudage : l'entreprise se rénove, et c'est là qu'on refait ses outils. Les autres modules "
               "servent un produit ; celui-ci tient le niveau au-dessus, les processus de l'entreprise. Diamond étudie ce qui existe, "
               "Forge fabrique la version améliorée, dans l'ordre des phases d'un chantier. Une équipe qui ajoute un outil "
               "IA sans regarder son processus déplace le travail au lieu de l'alléger.",
        "need": "Savoir où l'IA aide vraiment, dans quel ordre la déployer, ce que les clients et les employés y gagnent, et prouver par "
                "un essai que les nouveaux risques sont contrôlés.",
        "steps": [("Vue d'ensemble", "Le client, ce qu'on construit pour lui, l'échafaudage (une travée par processus) et les phases du chantier."),
                  ("Défis", "Avant le relevé : ce qui menace l'entreprise, avec ses sources, ses questions, et ce qui y répond dans le chantier."),
                  ("1 · Arbre des processus", "Relevé de l'existant : processus → étapes → activités, par fonction de l'entreprise."),
                  ("2 · Où l'IA aide", "Plans : cinq questions par étape, l'avantage de l'IA par fonction de l'entreprise, et ce qui peut sortir."),
                  ("2 · Avant / après", "Pour chaque activité : qui agit et avec quoi, aujourd'hui et dans la cible, et les heures."),
                  ("2 · Outils et agents", "Software, assistant IA, agent IA : coût, autonomie, règle sur les données."),
                  ("3 · Modèles et coûts", "Budget : web, API, serveur, GPU local ou loué ; le même travail, son coût sur trois ans, d'où vient chaque prix."),
                  ("3 · Comparer les branches", "Gain, argent, délai et effort de chaque branche, côte à côte ; un outil coûteux attend son essai."),
                  ("3 · Priorités et vagues", "Échéancier : le classement valeur ÷ effort ; une seule vague en cours, une fonction à la fois ; à côté, les équipes à part."),
                  ("3 · Stratégie", "Les diapositives pour la direction, tirées des mêmes données : à l'écran, sur papier, en PowerPoint."),
                  ("4 · Risques et DFMEA de processus", "Sécurité : ce qui peut mal tourner ; contrôlé seulement quand l'essai a réussi."),
                  ("5 · Projets pilotes", "Pièce témoin : chaque idée dit d'avance ce qu'elle rapporterait et son mode d'implantation (outils, matériel, équipe) ; cinq "
                                          "questions disent si le changement est disruptif : alors une équipe à part, avec son rythme et ses clôtures."),
                  ("6 · Formation", "Travaux : un geste nouveau, une leçon d'une page et son test, à passer dans Training."),
                  ("6 · Déploiement", "Où en est chaque étape dans les sept phases, du relevé à la réception."),
                  ("7 · Gains", "Réception : temps et argent, estimé, mesuré, prouvé ; la valeur chez le client à part."),
                  ("7 · Satisfaction", "Employés et clients, avant, pendant et après."),
                  ("« ↔ IA »", "Copier un prompt ou un .json, travailler avec l'assistant de votre choix, revoir chaque changement.")],
        "mvps": ["Un seul processus : ses étapes, qui fait quoi, les heures mesurées. Une première mesure de satisfaction.",
                 "Un projet pilote interne ou avec un client, avec ses critères écrits d'avance.",
                 "La première vague : quelques étapes d'une seule fonction, risques et essais prêts.",
                 "Heures prouvées dans Testing, satisfaction reprise, stratégie présentée ; la vague se termine, la suivante se choisit."]}, en={
        "role": "The workshop where the processes, the tools and the ways of working of the company are remade in co-intelligence.",
        "why": "The forge is the workshop at the foot of the scaffolding: the company is being renovated, and its tools are remade there. The other "
               "modules serve a product; this one holds the level above, the processes of the company. Diamond studies what exists, Forge makes "
               "the improved version, in the order of the phases of a building site. A team that adds an AI tool without looking at its "
               "process moves the work instead of lightening it.",
        "need": "Knowing where AI really helps, in which order to deploy it, what customers and employees gain, and proving with a test "
                "that the new risks are under control.",
        "steps": [("Overview", "The customer, what is built for them, the scaffolding (one bay per process) and the phases of the site."),
                  ("Challenges", "Before the survey: what threatens the company, with its sources, its questions, and what answers it on the site."),
                  ("1 · Process tree", "Survey of what exists: processes → steps → activities, by function of the company."),
                  ("2 · Where AI helps", "Plans: five questions per step, the advantage of AI for each function of the company, and what may leave."),
                  ("2 · Before / after", "For each activity: who acts and with what, today and in the target, and the hours."),
                  ("2 · Tools and agents", "Software, AI assistant, AI agent: cost, autonomy, data rule."),
                  ("3 · Models and costs", "Budget: web, API, server, local or rented GPU; the same work, its cost over three years, where each price comes from."),
                  ("3 · Comparing the branches", "Gain, money, lead time and effort of each branch, side by side; a costly tool waits for its trial."),
                  ("3 · Priorities and waves", "Schedule: the value ÷ effort ranking; a single wave under way, one function at a time; beside them, the teams apart."),
                  ("3 · Strategy", "The slides for the management, from the same data: on screen, on paper, in PowerPoint."),
                  ("4 · Risks and process DFMEA", "Safety: what can go wrong; under control only once the test has passed."),
                  ("5 · Pilot projects", "Mock-up: each idea says beforehand what it would bring and how it is set up (tools, hardware, team); five "
                                         "questions tell whether the change is disruptive: then a team apart, with its pace and its fences."),
                  ("6 · Training", "Construction: a new gesture, a one-page lesson and its test, taken in Training."),
                  ("6 · Rollout", "Where each step stands in the seven phases, from the survey to the handover."),
                  ("7 · Gains", "Handover: time and money, estimated, measured, proven; the value for the customer on its own."),
                  ("7 · Satisfaction", "Employees and customers, before, during and after."),
                  ("« ↔ AI »", "Copy a prompt or a .json, work with the assistant of your choice, review every change.")],
        "mvps": ["One process only: its steps, who does what, measured hours. A first satisfaction measurement.",
                 "A pilot, internal or with a customer, with criteria written beforehand.",
                 "The first wave: a few steps of a single function, risks and tests ready.",
                 "Hours proven in Testing, satisfaction measured again, strategy presented; the wave ends, the next one is chosen."]}, parts=[
        _part("Projets pilotes", ["christensen", "ambidextrous", "ries", "blank"],
              fr="Cinq questions inspirées de The Innovator's Dilemma ; trois oui : équipe à part, petits enjeux, critères à elle. Deux voies en même temps : "
                 "les vagues améliorent ce qui existe, l'équipe à part bâtit la suite. Ses clôtures sont un choix maison.",
              en="Five questions inspired by The Innovator's Dilemma; three yes: a separate team, small stakes, criteria of its own. Two tracks at the same "
                 "time: the waves improve what exists, the team apart builds what comes next. Its fences are a house choice."),
        _part("Où l'IA aide", ["brynjolfsson", "rubric"],
              fr="Répétition, numérique, données, vérifiable, rattrapable : cinq questions tirées de leurs critères ; l'échelle est un choix maison. Ce qui peut "
                 "sortir l'est aussi : un morceau se juge à ce qu'il révèle, et l'essai TST-PRO-14 le vérifie.",
              en="Repetition, digital, data, checkable, forgiving: five questions drawn from their criteria; the scale is a house choice. So is what may leave: "
                 "a piece is judged by what it reveals, and test TST-PRO-14 checks it."),
        _part("Priorités et vagues", ["wsjf", "kanban"],
              fr="Valeur (temps, argent, employés, clients) ÷ effort : le principe du WSJF ; les poids sont un choix maison, réglables.",
              en="Value (time, money, employees, customers) ÷ effort: the WSJF principle; the weights are a house choice, adjustable."),
        _part("Risques, DFMEA et essais", ["iso31000", "aiag", "watt_risk", "nist_rmf"],
              fr="Probabilité × impact, puis S / O / D et Action Priority sur chaque activité ; l'essai de Testing fait la preuve.",
              en="Probability × impact, then S / O / D and Action Priority on each activity; the test in Testing is the proof."),
    ])
