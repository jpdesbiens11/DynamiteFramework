# Dynamite Framework — instructions du projet

Plateforme web pour transformer les processus d'une entreprise, une fonction à la fois, avec l'IA et les gens. Dépôt
**public**, licence MIT. À lire avant tout changement ; ensuite [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), et
[docs/DESIGN.md](docs/DESIGN.md) pour un écran.

## Le but, en une phrase

Les processus sont l'échafaudage ; ce qui monte au milieu est ce que l'entreprise construit pour un client. Un changement qui
ne sert ni le client, ni les gens qui font le travail, n'a pas sa place ici.

## Règles qui ne se négocient pas

- **Bibliothèque standard Python seulement**, JavaScript et CSS natifs. Pas de pip, npm, framework ni étape de build.
- **Réseau fermé** : aucune ressource externe chargée, aucun appel sortant. La plateforme n'appelle pas d'IA : la personne
  copie un prompt, puis importe la réponse (D-F-004).
- **Aucune donnée saisie n'est perdue** : une migration ajoute, elle ne retire pas ; « Archiver » n'efface rien ; une
  sauvegarde du Space précède chaque import appliqué.
- **Aucun chiffre inventé** : pas de taux horaire par défaut, pas de priorité sans effort estimé, une estimation n'est jamais
  présentée comme une mesure. Une valeur inconnue s'affiche « — » et le guide de la page dit quoi donner.
- **Un risque élevé est contrôlé quand son essai a réussi**, jamais parce que son action est cochée.
- **Une seule vague à la fois** ; terminer malgré un risque non prouvé demande une raison écrite.
- **Une IA qui agit garde un contrôle humain écrit** dans l'activité.
- Dépôt public : aucun nom de client, d'employé ou d'entreprise réelle, aucun mot de passe, aucune clé. Le Space DEMO est fictif.

## Écrire du code

- Fichiers de moins de 500 lignes. Code et commentaires en anglais ; écrans en français, termes techniques en anglais.
- Un message d'erreur nomme la valeur fautive **et** dit « Correctif : … ».
- Tout nouveau texte d'écran a sa traduction dans `static/i18n/en_7.json` (`python3 tools/i18n_missing.py` liste ce qui manque).
- Un champ ou un bouton nouveau porte `data-new="F<version>-<clé>"` (D-F-009).
- Ne jamais écrire `innerHTML` avec une donnée du serveur : `DA.el(...)`.
- Une écriture passe par une route qui vérifie le rôle (`permissions.require_project_role`) et laisse une ligne d'audit.
- Les calculs de Headframe vivent dans `modules/headframe/compute.py`, en fonctions pures, testées seules.
- D-A, D-B, D-O et « 0.60.x » dans les commentaires renvoient au journal de DynamiteAgile, d'où vient le noyau. Les décisions
  d'ici sont les **D-F-nnn** de [docs/DECISIONS.md](docs/DECISIONS.md).

## Avant de livrer

1. `python3 tools/run_tests.py` : tout passe (une minute environ).
2. L'écran essayé dans un vrai navigateur en **Carnet** et en **Terminal**, à 1440 px et en étroit : console vide, aucun
   « null » ni « undefined ».
3. `APP_VERSION` (`core/__init__.py`), [docs/ETAT.md](docs/ETAT.md) et, si un choix a été fait, [docs/DECISIONS.md](docs/DECISIONS.md).
4. Dire ce qui a été vérifié et ce qui ne l'a pas été.
