"""Documentation of Headframe, the first module (0.1.0, D-F-002): same shape as module_docs.py. The four loops of the platform read here as
the four moments of a transformation: understand, demonstrate, deploy, prove."""


def entry(_m, _part):
    return _m("headframe", "Headframe", -60, ["christensen", "brynjolfsson", "wsjf", "iso31000", "aiag", "nist_rmf"], fr={
        "role": "Les processus de l'entreprise : avant, après, qui agit, avec quels outils et agents IA, et ce que ça rapporte.",
        "why": "Le chevalement est la charpente au-dessus de la mine : il tient le puits et remonte ce qu'on y trouve. Les autres modules "
               "servent un produit ; celui-ci tient le niveau au-dessus, les processus de l'entreprise. Une équipe qui ajoute un outil "
               "IA sans regarder son processus déplace le travail au lieu de l'alléger.",
        "need": "Savoir où l'IA aide vraiment, dans quel ordre la déployer, ce que les clients et les employés y gagnent, et prouver par "
                "un essai que les nouveaux risques sont contrôlés.",
        "steps": [("Vue d'ensemble", "Le client, ce qu'on construit pour lui, et l'échafaudage : une travée par processus."),
                  ("Arbre des processus", "Processus → étapes → activités, par fonction de l'entreprise."),
                  ("Avant / après", "Pour chaque activité : qui agit et avec quoi, aujourd'hui et dans la cible, et les heures."),
                  ("Où l'IA aide", "Cinq questions par étape, l'avantage de l'IA par fonction de l'entreprise, et ce qui peut sortir."),
                  ("Outils et agents", "Software, assistant IA, agent IA : coût, autonomie, règle sur les données."),
                  ("Modèles et coûts", "Web, API, serveur, GPU local ou loué : le même travail, son coût sur trois ans, d'où vient chaque prix."),
                  ("Priorités et vagues", "Le classement valeur ÷ effort ; une seule vague en cours, une fonction à la fois ; à côté, les équipes à part."),
                  ("Projets pilotes", "Cinq questions disent si le changement est disruptif ; alors une équipe à part, avec son rythme et ses clôtures."),
                  ("Formation", "Un geste nouveau, une leçon d'une page et son test, à passer dans Training."),
                  ("Déploiement", "Sept portes par étape, de l'idée au gain prouvé."),
                  ("Risques et DFMEA de processus", "Ce qui peut mal tourner ; contrôlé seulement quand l'essai a réussi."),
                  ("Gains", "Temps et argent : estimé, mesuré, prouvé ; la valeur chez le client à part."),
                  ("Satisfaction", "Employés et clients, avant, pendant et après."),
                  ("Stratégie", "Les diapositives pour la direction, tirées des mêmes données : à l'écran, sur papier, en PowerPoint."),
                  ("« ↔ IA »", "Copier un prompt ou un .json, travailler avec l'assistant de votre choix, revoir chaque changement.")],
        "mvps": ["Un seul processus : ses étapes, qui fait quoi, les heures mesurées. Une première mesure de satisfaction.",
                 "Un projet pilote interne ou avec un client, avec ses critères écrits d'avance.",
                 "La première vague : quelques étapes d'une seule fonction, risques et essais prêts.",
                 "Heures prouvées dans Testing, satisfaction reprise, stratégie présentée ; la vague se termine, la suivante se choisit."]}, en={
        "role": "The processes of the company: before, after, who acts, with which tools and AI agents, and what it brings.",
        "why": "The headframe is the structure above the mine: it holds the shaft and lifts what is found below. The other modules serve a "
               "product; this one holds the level above, the processes of the company. A team that adds an AI tool without looking at its "
               "process moves the work instead of lightening it.",
        "need": "Knowing where AI really helps, in which order to deploy it, what customers and employees gain, and proving with a test "
                "that the new risks are under control.",
        "steps": [("Overview", "The customer, what is built for them, and the scaffolding: one bay per process."),
                  ("Process tree", "Processes → steps → activities, by function of the company."),
                  ("Before / after", "For each activity: who acts and with what, today and in the target, and the hours."),
                  ("Where AI helps", "Five questions per step, the advantage of AI for each function of the company, and what may leave."),
                  ("Tools and agents", "Software, AI assistant, AI agent: cost, autonomy, data rule."),
                  ("Models and costs", "Web, API, server, local or rented GPU: the same work, its cost over three years, where each price comes from."),
                  ("Priorities and waves", "The value ÷ effort ranking; a single wave under way, one function at a time; beside them, the teams apart."),
                  ("Pilot projects", "Five questions tell whether the change is disruptive; then a team apart, with its pace and its fences."),
                  ("Training", "A new gesture, a one-page lesson and its test, taken in Training."),
                  ("Rollout", "Seven gates per step, from the idea to the proven gain."),
                  ("Risks and process DFMEA", "What can go wrong; under control only once the test has passed."),
                  ("Gains", "Time and money: estimated, measured, proven; the value for the customer on its own."),
                  ("Satisfaction", "Employees and customers, before, during and after."),
                  ("Strategy", "The slides for the management, from the same data: on screen, on paper, in PowerPoint."),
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
