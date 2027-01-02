# Dynamite Framework — instructions du projet

Plateforme web pour transformer les processus d'une entreprise, une fonction à la fois, avec l'IA et les gens. Dépôt
**public**, licence MIT. À lire avant tout changement ; ensuite [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), et
[docs/DESIGN.md](docs/DESIGN.md) pour un écran.

## Le but, en une phrase

Les processus sont l'échafaudage ; ce qui monte au milieu est ce que l'entreprise construit pour un client. Un changement qui
ne sert ni le client, ni les gens qui font le travail, n'a pas sa place ici. Un outil est un **jetpack** pour les experts et les
employés : ils décident et ils signent, il leur enlève du travail.

**Diamond** étudie la situation actuelle. **Forge** est l'atelier au pied de l'échafaudage, où les processus, les outils et les façons de
faire se refont en co-intelligence. Les deux existent et se complètent.

## Règles qui ne se négocient pas

- **Bibliothèque standard Python seulement**, JavaScript et CSS natifs. Pas de pip, npm, framework ni étape de build.
- **Réseau fermé** : aucune ressource externe chargée, aucun appel sortant. Seule exception : la mise à jour en ligne, coupée au départ, qui
  lit le dépôt public quand un administrateur le demande (D-F-052), ou seule s'il a coché la case (D-F-053). La plateforme n'appelle pas d'IA : la personne
  copie un prompt, puis importe la réponse (D-F-004).
- **Aucune donnée saisie n'est perdue** : une migration ajoute, elle ne retire pas ; « Archiver » n'efface rien ; une
  sauvegarde du Space précède chaque import appliqué.
- **Aucun chiffre inventé** : pas de taux horaire par défaut, pas de priorité sans effort estimé, une estimation n'est jamais
  présentée comme une mesure. Une valeur inconnue s'affiche « — » et le guide de la page dit quoi donner.
- **Aucun prix dans le code** : le prix d'un modèle ou d'une machine se tape avec sa page et sa date (D-F-017). Ceux de DEMO portent
  « prix inventés » dans leur nom.
- **Estimé, mesuré, prouvé** ne se mélangent pas ; « prouvé » vient seulement d'une mesure conclue dans Testing (D-F-019).
- **Le banc d'essai des modèles d'IA** (Testing) : le serveur n'interroge aucun modèle et ne lance jamais un code reçu (D-F-066). Un cas de départ
  a sa réponse refaite par un autre calcul dans `tests/test_bench_cases.py`. Aucun résultat d'un vrai modèle dans le dépôt : ceux de DEMO sont
  inventés et le disent.
- **Un risque élevé est contrôlé quand son essai a réussi**, jamais parce que son action est cochée.
- **Une seule vague à la fois** ; terminer malgré un risque non prouvé demande une raison écrite. Un pilote disruptif confié à une équipe à
  part n'attend pas les vagues, mais il a ses clôtures (D-F-027).
- **Ce qui fait l'expertise ne sort pas, ni ce qui appartient au client** : une étape où « rien ne sort » n'a pas d'outil qui envoie les
  données dehors, et l'IA n'agit jamais seule là où les experts gardent la main (D-F-028).
- **Une IA qui agit garde un contrôle humain écrit** dans l'activité.
- **Un module venu de DynamiteAgile ne s'écarte, ne se fusionne et ne se réécrit qu'à la demande** : nommer le module, et poser la question.
  Diamond reste identique à l'original ; une correction qu'il demande se dit d'abord (D-F-032). Seule exception, demandée : le bloc « Version en
  co-intelligence » (`static/js/diamond/forge.js`) et les quatre lignes qui l'appellent (D-F-037). Les icônes de son menu sont dans
  `static/js/tools/sketch.js`, pas chez lui (D-F-051).
- **Les pages de Forge suivent l'ordre du chantier** : `labels.SITE` donne les sept phases et leurs pages. Une page nouvelle entre dans
  sa phase, et rien d'autre ne tient sa propre liste. On dit « phase » pour le chantier, « étape » pour un morceau de processus (D-F-033).
- **Forge se dessine d'abord** : un dessin, un mot, un chiffre ; le détail se déplie. Jamais une page de carrés avec du texte. Une valeur de
  liste nouvelle reçoit son pictogramme dans `tools/forge_pictos.py` (D-F-038, [docs/DESIGN.md](docs/DESIGN.md)).
- **Un défi se prouve** : chaque fait dit d'où il vient, et ce que personne ne sait est une question, pas une phrase sûre d'elle (D-F-039).
- **Une entreprise, un Space** : rien de l'une ne se voit dans l'autre, et un fichier venu d'ailleurs perd ce qui a été dit ou mesuré là-bas.
- **Forge garde sa première clé, `headframe`**, dans les dossiers, les tables, les routes et les fichiers exportés : la renommer casserait
  des liens, des sauvegardes et des paquets déjà envoyés. Ce qu'une personne lit ou tape dit « Forge » : le nom, `#/forge/…`,
  `[[forge:R-3]]` (`core/address.py`, D-F-034).
- Dépôt public : aucun nom de client, d'employé ou d'entreprise réelle, aucun mot de passe, aucune clé. Le Space DEMO est fictif.

## Écrire du code

- Fichiers de moins de 500 lignes. Code et commentaires en anglais ; écrans en français, termes techniques en anglais.
- Un message d'erreur nomme la valeur fautive **et** dit « Correctif : … ».
- Tout nouveau texte d'écran a sa traduction dans `static/i18n/en_7.json` (`python3 tools/i18n_missing.py` liste ce qui manque) :
  une phrase connue par nœud de texte, un `#` pour chaque nombre.
- **Le texte en cours n'est jamais perdu** (D-F-055) : un écran se vide avec `DA.unsaved.renew(zone)`, jamais avec `clear(zone)`, s'il peut porter un
  champ. Plusieurs champs pareils portent un `data-keep`. Le reste est hérité ; la table est dans [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
- Un champ ou un bouton nouveau porte `data-new="F<version>-<clé>"` (D-F-009).
- Ne jamais écrire `innerHTML` avec une donnée du serveur : `DA.el(...)`.
- Une écriture passe par une route qui vérifie le rôle (`permissions.require_project_role`) et laisse une ligne d'audit.
- Les calculs de Forge vivent dans `compute.py`, `fit.py`, `keeps.py`, `costs.py`, `rollout.py`, `branches.py` et `challenges.py`
  (`modules/headframe/`), en fonctions pures, testées seules. Une somme de rien est inconnue (`None`), pas zéro.
- D-A, D-B, D-O et « 0.60.x » dans les commentaires renvoient au journal de DynamiteAgile, d'où vient le noyau. Les décisions
  d'ici sont les **D-F-nnn** de [docs/DECISIONS.md](docs/DECISIONS.md).

## Avant de livrer

1. `python3 tools/run_tests.py` : tout passe (quelques minutes).
2. L'écran essayé dans un vrai navigateur en **Carnet** et en **Terminal**, à 1440 px et en étroit : console vide, aucun
   « null » ni « undefined ».
3. `APP_VERSION` (`core/__init__.py`), sa ligne en haut de `docs/versions.json` (ce que « Vérifier maintenant » montre), [docs/ETAT.md](docs/ETAT.md) et, si un choix a été fait, [docs/DECISIONS.md](docs/DECISIONS.md).
4. Dire ce qui a été vérifié et ce qui ne l'a pas été.
