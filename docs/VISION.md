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
| Modules gardés | Tous : Dynamite, Agile, Exploration, Timesheet, Goldmine, Testing, Tools, Training |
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

## Ce qui vient de DynamiteAgile, et ce qui n'est pas venu

| | Quoi |
|---|---|
| **Repris** | Comptes et rôles, Spaces, sauvegardes et points de restauration, thèmes, français / anglais, recherche, « Changements », « ↔ IA », Paquet IA, mise à jour du code, aide, mise en réseau et HTTPS |
| **Adapté** | Exemples, formation, FAQ et visite guidée (des processus au lieu d'un objet) ; sujet « Processus » dans Testing ; codes de temps T-01 à T-06 ; assistant à lecture seule « Bob le mineur », qui lit Headframe |
| **Laissé** | Le module Diamond (briques, pièces, coûts d'un produit) et sa démonstration ; le site web, les installateurs en une commande et la mise à jour en ligne, à refaire pour ce projet |
| **Nouveau** | Le module **Headframe** et le dessin de l'échafaudage |

Le nom **Headframe** (chevalement) : la structure qui se dresse au-dessus de la mine et remonte ce qu'on y trouve. C'est le
niveau au-dessus des autres outils.
