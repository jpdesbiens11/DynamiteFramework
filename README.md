# Dynamite Framework

**Transformer l'entreprise, un processus à la fois** : qui fait quoi aujourd'hui, qui le fera demain (une personne, une
personne avec une IA, un agent), avec quels outils, ce que ça rapporte, ce que ça risque, et ce qu'en pensent les employés
et les clients.

**[English below](#in-english)** · Licence [MIT](LICENSE) · Python 3.10+, bibliothèque standard seulement, aucun service externe.

![Vue d'ensemble : les processus sont l'échafaudage, ce qui monte au milieu est ce qu'on construit pour le client](docs/img/vue_ensemble.jpg)

*Les captures montrent le Space DEMO : une équipe fictive qui programme des logiciels de simulation numérique (thermique,
vibration, CFD). Tous les noms et tous les chiffres sont inventés.*

## À quoi ça sert

Une entreprise sait décrire ses produits, rarement sa propre façon de travailler. Dynamite Framework met les processus au
centre : ils sont l'**échafaudage** monté autour de ce qu'on construit pour un client. On en change une partie à la fois,
et l'échafaudage tient pendant qu'on travaille.

| Question | Page de Headframe |
|---|---|
| Comment travaille-t-on, étape par étape ? | Arbre des processus (processus → étapes → activités → outils) |
| Qu'est-ce qui change avec l'IA, et qui garde le contrôle ? | Avant / après |
| **Dans quelle section de l'entreprise l'IA est-elle la plus avantageuse ?** | Où l'IA aide : la valeur d'une étape × la qualité de son terrain |
| Quels outils et quels agents, avec quelles données ? | Outils et agents |
| Quel modèle, et où : web, API, serveur, GPU acheté ou loué ? Combien ? | Modèles et coûts, sur trois ans, travail des gens compris |
| Par quoi commencer ? | Priorités et vagues : la valeur sur l'effort, **une vague à la fois** |
| La technologie est trop disruptive pour le processus normal ? | Projets pilotes : une équipe à part, à toute vitesse, derrière ses clôtures |
| Comment garder notre expertise si une IA externe nous aide ? | Où l'IA aide : ce qui peut sortir, étape par étape, et l'essai qui le vérifie |
| Qui doit apprendre quoi ? | Formation : une leçon d'une page et son test, par geste nouveau |
| Où en est chaque étape, de l'idée au gain ? | Déploiement : sept portes, que personne ne coche à la main |
| Qu'est-ce qui peut mal tourner, et est-ce contrôlé ? | Analyse de risques et DFMEA de processus, **prouvés par des essais** |
| Combien de temps, combien d'argent, pour nous et face aux clients ? | Gains : estimés, mesurés, puis **prouvés dans Testing**, avant et après |
| Les gens suivent-ils ? | Satisfaction des employés et des clients : avant, pendant, après |
| Que présenter à la direction, et quelle décision lui demander ? | Stratégie : des diapositives calculées, en plein écran ou en PowerPoint |

![Où l'IA aide : les fonctions de l'entreprise classées, et la carte valeur × terrain des étapes](docs/img/ou_ia_aide.jpg)

![Modèles et coûts : le même outil par le web, par API, sur un GPU acheté ou loué, mois après mois](docs/img/modeles_couts.jpg)

![Stratégie : la présentation à la direction, calculée avec les données du Space](docs/img/strategie.jpg)

![Deux voies en même temps : les vagues, marche par marche, et l'équipe à part derrière sa clôture](docs/img/deux_voies.jpg)

![Avant / après d'un processus : les heures selon qui agit, activité par activité](docs/img/avant_apres.jpg)

![Priorités et vagues : une seule vague en cours, la fonction la plus rentable ensuite](docs/img/priorites.jpg)

![Analyse de risques : un risque élevé attend son essai réussi](docs/img/risques.jpg)

Autour de Headframe, les outils venus de [DynamiteAgile](https://github.com/jpdesbiens11/Dynamite-Agile) servent la même
transformation : Dynamite (wiki), Agile (backlog, sprints, change management), Goldmine (besoins et requirements), Testing
(les essais qui prouvent qu'un risque est contrôlé), Exploration (plan et Gantt), Tools, Training et Timesheet. Un Space
peut ne garder que les outils utiles : le **software seul** marche aussi bien que software, mécanique et hardware ensemble.

## Essayer sur GitHub, sans rien installer

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/jpdesbiens11/DynamiteFramework?quickstart=1)

Ce bouton ouvre une machine privée, derrière votre compte GitHub, et y démarre la plateforme. Son terminal donne l'adresse et un mot
de passe admin temporaire, tiré au hasard ; en entrant, vous choisissez le vôtre. GitHub arrête la machine quand personne ne s'en sert,
et vos données restent. Coût, retour, collègues, commandes : [docs/CODESPACE.md](docs/CODESPACE.md).

## Essayer sur votre ordinateur

```bash
git clone https://github.com/jpdesbiens11/DynamiteFramework.git
```

```bash
cd DynamiteFramework && python3 app_dynamite_framework.py --dev-admin
```

Ouvrez `http://127.0.0.1:8090` (admin / admin, déjà remplis : ce mode est pour votre poste seulement). Le Space DEMO est prêt.
Sous Windows, `Lancer_dev_local.bat` fait la même chose. Pour un serveur : [deploy/DEPLOIEMENT_VPS.md](deploy/DEPLOIEMENT_VPS.md).

## Travailler avec une IA

Chaque page de Headframe a son bouton **↔ IA** : un prompt part avec les données de la page, l'assistant de votre choix
répond en JSON, et la réponse revient avec un aperçu ligne par ligne. Rien n'est écrit avant votre accord, et une sauvegarde
du Space est prise juste avant. Le même fichier `.json` sert de **cadre** : exportez les processus d'un Space, importez-les
dans un autre, ils arrivent comme nouveaux et sans les mesures de l'équipe d'origine.

Le mode **Survol de l'entreprise** fait poser les questions par votre assistant, fonction par fonction, pour trouver où l'IA rapporte
le plus. Il lui demande un prix, sa page et sa date pour chaque option ; c'est vous qui retenez.

La plateforme n'appelle aucune IA elle-même. La place des agents connectés (API, MCP) est prévue dans le modèle, pas encore
construite : voir [docs/ETAT.md](docs/ETAT.md).

## Développer

```bash
python3 tools/run_tests.py
```

Règles du dépôt : [CLAUDE.md](CLAUDE.md) · architecture : [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · écrans :
[docs/DESIGN.md](docs/DESIGN.md) · décisions : [docs/DECISIONS.md](docs/DECISIONS.md) · état et suite :
[docs/ETAT.md](docs/ETAT.md) · dans un Codespace : [docs/CODESPACE.md](docs/CODESPACE.md) · l'entrevue de départ :
[docs/VISION.md](docs/VISION.md) · sécurité : [SECURITY.md](SECURITY.md).

---

## In English

**Transform a company one process at a time.** Dynamite Framework describes how a company works (process → steps →
activities → tools), who acts today and who will act tomorrow (a person, a person with an AI, an agent), what it saves, what
it earns with customers, what may go wrong, and how employees and customers feel along the way. Work goes by functional
priority, one wave at a time; a disruptive technology goes to a small team apart that does not wait for the waves, behind
fences of its own; each step says what may leave the company; a high risk counts as controlled only once its test has passed.

It also says **where in the company AI helps most** (the value of a step × how well the work suits an AI), compares the models and
where to run them (web, API, server, bought or rented GPU) over three years, prepares the training of the people, follows each step
through seven gates, proves the gains with before / after measurements, and writes the presentation for the management, as slides or
as an editable PowerPoint file. It ships no price: you type each one with its page and its date.

It runs on your own machine or server: Python 3.10+, standard library only, no external service. The interface is in French
and in English (**EN** button in the top bar). Commands above; the DEMO Space is fictitious.

To try it without installing anything, use the **Open in GitHub Codespaces** button above: a private machine behind your GitHub account.
Its terminal shows the address, the user (`admin`) and a random temporary password; you choose your own as you sign in.

MIT © Jean-Philippe Desbiens. Built on the kernel of [DynamiteAgile](https://github.com/jpdesbiens11/Dynamite-Agile).
