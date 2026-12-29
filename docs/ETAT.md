# État du projet

**Version 0.1.0** — première version complète, essayée sur un poste de développement ; pas encore utilisée par une équipe réelle.

## Ce qui marche

- **Headframe** : arbre des processus, avant / après, outils et agents, priorités et vagues, projets pilotes, analyse de
  risques, DFMEA, gains, satisfaction, échafaudage, guide en direct, exports CSV, « ↔ IA », cadre transporté d'un Space à l'autre.
- Les modules repris : Dynamite, Agile, Goldmine, Testing, Exploration, Tools, Training, Timesheet, Generator, aide et recherche.
- Français et anglais, sept thèmes, Space DEMO fictif (une équipe qui programme des solveurs).
- Une suite d'environ 500 tests (`python3 tools/run_tests.py`).

## Ce qui a été vérifié, et sur quoi

- Les pages de Headframe dans Chromium, en Carnet, Terminal, Clair, Sombre et Contraste élevé à 1440 px : aucune erreur de
  console, aucun débordement.
- Un parcours entier : nouveau Space, cadre de DEMO importé par « ↔ IA », pages relues.
- Sauvegarde, suppression puis restauration du Space DEMO : identique, table par table.

**Pas vérifié** : Firefox et Safari, lecteur d'écran, installation sur un vrai serveur avec cette version, charge de plusieurs
dizaines de personnes, liens web de références de l'aide (réseau fermé pendant la construction).

## Limites connues

- Headframe demande un ordinateur : le téléphone et la tablette tenue debout affichent un renvoi vers les outils qui s'y prêtent.
- En anglais, quelques fragments d'aide hérités et le contenu du Space DEMO de certains modules restent en français.
- Generator classe encore ses documents selon les étapes du développement d'un produit.
- Dans « ↔ IA », l'aperçu nomme les champs comme dans le JSON (`name`, `area`), pas avec leur étiquette française.

## La suite, par ordre de valeur

1. **Essai avec une vraie équipe** : un processus, une vague, un avant / après mesuré. Tout le reste en dépend.
2. **Agents connectés** (API, MCP) par les mêmes routes, avec le même aperçu et les mêmes droits.
3. **Cadres prêts à l'emploi** : une petite bibliothèque de `.json` par métier (simulation numérique, software seul, produit
   mécanique et hardware).
4. Vue de lecture de Headframe sur téléphone, pour répondre à la satisfaction et suivre une vague.
5. Lien vers DynamiteAgile, seulement s'il est demandé : aujourd'hui les deux sont autonomes.
6. Site web, installateur en une commande, mise à jour en ligne.
