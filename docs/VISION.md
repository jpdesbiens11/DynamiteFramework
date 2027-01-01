# Vision — l'entrevue de départ

Ce que Jean-Philippe Desbiens a demandé et répondu avant la première ligne de code (décembre 2026). Ce document dit
**pourquoi** ; [DECISIONS.md](DECISIONS.md) dit **comment**.

## Le besoin

DynamiteAgile gère le développement d'un produit : ses pièces, ses systèmes, ses exigences. Il manquait le niveau du dessus :
**les processus de l'entreprise et la combinaison d'outils qui les rend efficaces**, y compris la co-intelligence entre une
personne et une IA. Le résultat cherché est un cadre de travail (*framework*) qu'une entreprise adopte, mesure et transporte.

**Cas d'affaires de référence.** Une entreprise programme des outils de simulation numérique (solveurs thermiques,
vibratoires, CFD, éléments finis). Elle change son processus en y intégrant des outils et des agents IA, pour que les
personnes qui programment les algorithmes soient plus efficaces. Elle a du software, parfois de la mécanique et du hardware ;
**le software seul doit marcher**.

## Les réponses

| Sujet | Réponse |
|---|---|
| Lien avec DynamiteAgile | Autonome, sans lien. Mêmes visuels, mêmes thèmes, noyau repris |
| L'IA | Externe d'abord (copier un prompt, importer la réponse) ; les agents connectés ensuite |
| Structure centrale | Processus → étapes → activités → outils. Chaque activité dit qui agit : humain, IA, ou les deux |
| Qui s'en sert | Une équipe d'entreprise |
| Modules gardés | Tous ceux que la question proposait : Dynamite, Agile, Exploration, Timesheet, Goldmine, Testing, Tools, Training. Diamond n'était pas dans la liste : l'écarter avait été décidé sans le demander (D-F-003). Il est revenu en 0.4.0 |
| Noms | L'univers de la mine, avec de nouveaux noms pour ce qui est nouveau |
| Première version | L'avant / après d'un processus |

## Ce qui s'est ajouté en route

1. En plus du temps sauvé : **les gains en argent face aux clients** et **la satisfaction des employés et des clients pendant
   la transformation**, « la clé de la réussite ».
2. Pour une technologie très disruptive (l'IA en ingénierie, par exemple), des **projets pilotes de démonstration**, internes
   ou externes, dans l'esprit de *The Innovator's Dilemma* (Clayton Christensen).
3. Travailler **par priorité fonctionnelle selon les gains possibles**, pas tout en même temps.
4. L'**analyse de risques et le DFMEA** au niveau du processus d'entreprise, avec des **essais** pour vérifier que les risques
   sont contrôlés.
5. Montrer l'**échafaudage** : les processus de l'entreprise montés autour de ce qu'on construit pour un client.
6. Le but s'élargit (0.2.0) : trouver **dans quelle section de l'entreprise l'IA est la plus avantageuse**, puis tout ce qui en
   découle. Former les gens ; choisir les outils et les modèles **selon leur coût** ; choisir l'infrastructure (web, API,
   serveur, GPU acheté ou loué) ; **présenter la stratégie aux dirigeants** ; gérer les preuves de concept et le déploiement ;
   **mesurer les gains réels avec Testing**.
7. **Garder l'expertise** (0.3.0) : scinder le travail pour que chaque morceau, même confié à une IA, ne permette rien à lui seul.
8. **Deux voies** (0.3.0), avec *The Innovator's Dilemma* appliqué : les seniors améliorent les produits stables marche par marche,
   pendant qu'une petite équipe bâtit un produit neuf à toute vitesse.
9. **Diamond et Forge existent tous les deux, et se complètent** (0.4.0). Diamond revient tel quel : il étudie la situation
   actuelle, les fonctions de l'entreprise comme celles d'un produit, leurs outils et leurs risques.
10. **Forge suit un chantier de rénovation** (0.4.0) : les processus, les outils et les façons de faire s'y refont en
    co-intelligence, et ses pages suivent l'ordre d'un chantier de construction.
11. **Des jetpacks** (0.5.0) : « On ne veut pas déresponsabiliser les experts et employés, au contraire, on veut leur faire des
    jetpacks. » L'expert décide et signe ; l'outil lui enlève du travail.
12. **Des idées qu'on peut comparer** (0.5.0) : chaque preuve de concept dit ses retombées attendues et son mode d'implantation (outil,
    hardware, équipe). Une petite équipe à part, dans l'esprit de *The Innovator's Dilemma*, est une idée parmi les autres.
13. **Le lien entre Diamond et Forge** (0.6.0) : une fonction étudiée dans Diamond a sa version améliorée en co-intelligence, et cette
    version est le travail de Forge. Son gain et son délai reviennent à côté d'elle.
14. **Savoir sur quelle branche mettre l'effort et l'argent** (0.6.0), et compter tout le travail d'une entreprise de logiciels : « supporter
    ses produits existants, régler les change management, les améliorer, créer des nouveaux produits utilisables, innover ».
15. **Un atelier qui se voit** (0.6.0) : des dessins et des diagrammes plutôt que des carrés de texte, parce que « ça doit être clair pour un
    humain sans concentration en manque de caféine ».
16. **Mettre la table avec les défis** (0.6.0) : ce qui menace l'entreprise, documenté et sourcé, pour y aligner les analyses et les solutions
    chiffrées. La plateforme doit servir plusieurs entreprises, une par Space, sans que l'une voie l'autre.

## Demandé, pas encore construit

- **Des processus prêts pour une certification** (ISO 9001, et ses versions pour l'automobile et l'aérospatiale) : les fonctions requises
  dans Diamond, leurs requirements dans Goldmine, les essais dans Testing, la documentation dans Dynamite, le temps dans Timesheet,
  l'implantation dans Agile, les corrections dans Change Management, les audits internes et externes. Aussi pour une entreprise de
  logiciels de simulation.
- **La carte de tous les processus, en temps et en argent** : heures par an, délai et coût de chacun, sur une page. Un nombre supposé y
  resterait marqué « à confirmer » jusqu'à ce que quelqu'un le donne.

## Ce qui vient de DynamiteAgile, et ce qui n'est pas venu

| | Quoi |
|---|---|
| **Repris** | Dynamite, Agile, Goldmine, Exploration, Testing, Tools, Training, Timesheet ; **Diamond**, tel quel, depuis 0.4.0. Comptes et rôles, Spaces, sauvegardes et points de restauration, thèmes, français / anglais, recherche, « Changements », « ↔ IA », Paquet IA, mise à jour du code, aide, mise en réseau et HTTPS |
| **Adapté** | Exemples, formation, FAQ et visite guidée (des processus au lieu d'un objet) ; sujet « Processus » dans Testing ; codes de temps T-01 à T-06 ; assistant à lecture seule « Bob le mineur », qui lit Forge et Diamond |
| **Laissé** | Le Space de démonstration du robot Rover ; le site web, les installateurs en une commande et la mise à jour en ligne, à refaire pour ce projet |
| **Nouveau** | Le module **Forge** et le dessin de l'échafaudage |

Le nom **Forge**, depuis 0.5.0 : l'échafaudage est l'entreprise en rénovation, et la forge, l'atelier à son pied où l'on fabrique de
meilleurs outils. Jusqu'à 0.4.0, le module s'appelait **Headframe** (chevalement), la structure qui se dresse au-dessus d'une mine et
remonte ce qu'on y trouve. Sa clé dans le code garde ce premier nom (D-F-034).
