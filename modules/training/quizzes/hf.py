"""Default quizzes of the Headframe topics (0.1.0). Answers in the screens' own texts and in docs/DECISIONS.md."""

HL_15 = """# Quiz : Headframe — les processus de l'entreprise
pass: 80
## Que contient une étape d'un processus ?
- [x] Des activités, chacune avec qui la fait, avec quels outils et en combien d'heures
- [ ] Des tickets Agile seulement
- [ ] Les pièces du produit
> Processus → étapes → activités ; les outils et agents s'attachent aux activités.
## Les heures gagnées par an se calculent…
- [ ] Avec un taux horaire que l'outil suppose
- [x] En multipliant les heures gagnées par exécution par le nombre de fois par an
- [ ] En comptant les étapes automatisées
> Le taux horaire ne sert qu'à traduire en argent ; tant qu'il manque, l'outil n'en invente pas.
## Une activité fait intervenir une IA dans la cible. Que faut-il écrire ?
- [x] Le contrôle humain : ce qu'une personne vérifie
- [ ] Le nom du modèle de l'IA
- [ ] Rien de plus
## Combien de vagues peuvent être en cours en même temps ?
- [x] Une seule
- [ ] Trois
- [ ] Autant que de fonctions de l'entreprise
> On change par priorité, pas tout en même temps.
## Quand un risque passe-t-il à « Contrôlé » ?
- [ ] Quand son action est faite
- [x] Quand tous ses essais liés ont réussi dans Testing
- [ ] Quand la personne responsable le coche
## Au centre de l'échafaudage de la Vue d'ensemble, que voit-on ?
- [x] Ce que l'entreprise construit pour son client
- [ ] L'organigramme
- [ ] Le plan des tâches
> Les processus sont l'échafaudage ; ils servent ce qui monte au milieu.
## Peut-on utiliser Headframe pour une entreprise qui ne fait que du software ?
- [x] Oui : chaque processus dit s'il touche le software, la mécanique, le hardware ou les trois
- [ ] Non, il faut une pièce mécanique
- [ ] Oui, mais sans le DFMEA
## Une mesure est notée à côté de l'estimation. Que montre l'outil ?
- [x] Les deux, séparées : l'estimation reste une estimation
- [ ] La moyenne des deux
- [ ] La plus favorable
## « ↔ IA » envoie-t-il vos données à un service d'IA ?
- [ ] Oui, à chaque ouverture de page
- [x] Non : vous copiez la consigne vous-même, puis vous relisez la réponse avant de l'appliquer
- [ ] Oui, mais seulement la nuit
> Donnée confidentielle : seulement un assistant approuvé par votre entreprise.
## Un processus archivé…
- [x] Se restaure, avec son code
- [ ] Est effacé après trente jours
- [ ] Perd ses étapes
"""

HF_01 = """# Quiz : Avant / après, priorités et vagues
pass: 80
## Comment se classe une étape ?
- [ ] Par le nombre d'heures seulement
- [x] Par sa valeur (temps, argent, employés, clients) divisée par l'effort du changement
- [ ] Par ordre d'arrivée
> C'est le principe du WSJF ; les poids sont un choix maison, réglables.
## Une étape sans effort estimé…
- [x] N'est pas classée
- [ ] Est considérée comme facile
- [ ] Passe en premier
> Un inconnu n'est jamais lu comme « facile ».
## « Humain + IA » dans la cible veut dire que…
- [x] Une personne travaille avec une IA et garde le contrôle écrit
- [ ] L'IA travaille seule
- [ ] La personne disparaît du processus
## Une vague se termine avec un risque élevé sans essai réussi…
- [ ] Automatiquement
- [x] Seulement si une personne écrit pourquoi
- [ ] Jamais, même avec une raison
## Combien d'étapes faut-il mettre dans une vague ?
- [x] Peu : le conseil est de trois au plus, d'une même fonction de préférence
- [ ] Toutes celles qui rapportent
- [ ] Une par personne
## Le coût annuel d'un outil IA partagé par trois étapes…
- [x] Se partage entre les étapes qui s'en servent dans la cible
- [ ] Compte trois fois
- [ ] N'est pas compté
## Un outil déjà utilisé aujourd'hui, et gardé dans la cible, coûte…
- [x] Rien de plus : il est déjà payé
- [ ] Le double
- [ ] Son prix entier une deuxième fois
## Une étape libère beaucoup d'heures mais déplaît aux employés. Le classement…
- [x] La fait descendre : l'effet sur les employés fait partie de la valeur
- [ ] N'en tient pas compte
- [ ] La retire de l'arbre
## Que faire des heures libérées ?
- [ ] Les compter comme de l'argent, toujours
- [x] Décider avec l'équipe à quoi elles servent : elles ne valent de l'argent que réemployées
- [ ] Les garder secrètes
## « Proposer une vague » choisit…
- [x] Les meilleures étapes d'une seule fonction, celle qui rapporte le plus pour l'effort
- [ ] Toutes les étapes classées
- [ ] Une étape au hasard
"""

HF_02_V1 = """# Quiz : Projets pilotes et changement disruptif
pass: 80
## À partir de combien de « oui » sur cinq le changement est-il proposé comme disruptif ?
- [ ] Un
- [x] Trois
- [ ] Cinq
> Le seuil de trois est un choix maison ; la personne garde le dernier mot.
## Que faut-il à un pilote disruptif ?
- [x] Une petite équipe à part, protégée par la direction
- [ ] Les mêmes indicateurs que le reste de l'entreprise
- [ ] Le plus gros client comme premier essai
> C'est la leçon de The Innovator's Dilemma : l'urgence du quotidien mange le projet disruptif.
## Quand écrit-on les critères de succès ?
- [x] Avant de démarrer le pilote
- [ ] Une fois les résultats connus
- [ ] Ils sont facultatifs
## Un pilote terminé demande…
- [x] Une décision : étendre, pivoter ou arrêter
- [ ] Un nouveau budget
- [ ] Rien
## Au début, une technologie disruptive est souvent…
- [x] Moins bonne pour vos meilleurs clients, mais plus simple, moins chère ou ouverte à d'autres
- [ ] Meilleure sur tous les critères
- [ ] Déjà rentable sur un grand marché
## Un pilote externe se fait…
- [x] Avec un client qui accepte d'essayer
- [ ] Sans le dire au client
- [ ] Seulement après le déploiement
## Pourquoi un petit premier client ?
- [x] Une petite réussite compte pour lui, et l'erreur coûte peu
- [ ] Il paie plus
- [ ] Il ne voit pas les défauts
## Un critère de succès utile…
- [x] A une valeur de départ, une cible et une mesure
- [ ] Dit « ça va mieux »
- [ ] Est choisi après la démonstration
## L'IA programme une partie d'un solveur dans un pilote. Que lui donne-t-on ?
- [x] Ce que la règle sur les données de l'outil permet, et rien d'autre
- [ ] Les géométries des clients, pour aller plus vite
- [ ] Tout le dépôt, sans y penser
## Qui a le dernier mot sur « disruptif » ou « continu » ?
- [ ] Le calcul des cinq réponses
- [x] La personne : l'outil propose, elle décide
- [ ] L'IA
"""

HF_02 = HF_02_V1 + """## Pendant que l'équipe à part avance, que font les vagues ?
- [x] Elles continuent, une à la fois, avec toutes les vérifications
- [ ] Elles s'arrêtent jusqu'à la décision
- [ ] Elles passent à l'équipe à part
> Deux voies en même temps : ce qui existe s'améliore, une petite équipe bâtit la suite.
## Qu'emprunte l'équipe à part à l'entreprise ?
- [ ] Ses marges et ses habitudes
- [x] Des gens, des essais passés et des références
- [ ] Rien du tout
> Les ressources aident ; les habitudes ramènent l'équipe au produit d'hier.
## À quoi servent les clôtures d'une équipe à part ?
- [ ] À la ralentir
- [x] À dire ce que même elle ne fait pas
- [ ] À fixer sa date de fin
> Par exemple : aucune donnée d'un client ne sort, aucun résultat ne sert avant d'être prouvé.
"""

HF_03 = """# Quiz : Risques, essais et satisfaction
pass: 80
## Dans le DFMEA de processus, une ligne part…
- [x] D'une activité : comment elle peut rater
- [ ] D'une pièce du produit
- [ ] D'un employé
## Que veut dire AP « H » ?
- [x] Une action est nécessaire, ou une raison écrite de ne pas agir
- [ ] Le risque est maîtrisé
- [ ] La ligne est historique
## La satisfaction se mesure…
- [x] Avant, pendant et après le changement, chez les employés et chez les clients
- [ ] Une fois, à la fin
- [ ] Chez les clients seulement
## Moins de cinq réponses à une mesure, c'est…
- [ ] Un meilleur résultat
- [x] Un risque de reconnaître une personne : on regroupe les équipes
- [ ] Interdit par l'outil
## Une action de risque est terminée. Le risque est-il contrôlé ?
- [ ] Oui, l'action suffit
- [x] Pas encore : un essai lié doit réussir
- [ ] Oui, si la date est passée
## Un essai lié à un risque échoue après avoir réussi. Le risque…
- [ ] Reste « Contrôlé »
- [x] Revient à « Essai échoué »
- [ ] S'archive
## Un essai créé depuis un risque demande…
- [x] Un critère d'acceptation : à partir de quel résultat on dit que c'est contrôlé
- [ ] Le nom d'un fournisseur
- [ ] Rien de particulier
## L'IA conclut qu'un calcul converge alors que c'est faux. Quel contrôle tient ?
- [x] Refaire un échantillon à la main et comparer à une solution connue
- [ ] Demander à la même IA si elle est sûre
- [ ] Regarder la couleur de la courbe
## La satisfaction des employés baisse d'un point pendant la vague. Que faire ?
- [x] Ralentir et écouter, avant d'ajouter une autre vague
- [ ] Accélérer pour finir plus vite
- [ ] Ne plus mesurer
## Que veut dire la détection « D » à 10 ?
- [ ] On voit toujours le problème
- [x] Rien ne le voit avant le client
- [ ] Le client l'accepte
"""
