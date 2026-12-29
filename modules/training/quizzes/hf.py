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
"""

HF_02 = """# Quiz : Projets pilotes et changement disruptif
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
"""
