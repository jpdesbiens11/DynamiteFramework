# Dynamite Framework

**Transformer l'entreprise, un processus à la fois** : qui fait quoi aujourd'hui, qui le fera demain (une personne, une
personne avec une IA, un agent), avec quels outils, ce que ça rapporte, ce que ça risque, et ce qu'en pensent les employés
et les clients.

**[English below](#in-english)** · Licence [MIT](LICENSE) · Python 3.10+, bibliothèque standard seulement, aucun service externe.

![Vue d'ensemble : les processus sont l'échafaudage, ce qui monte au milieu est ce qu'on construit pour le client](docs/img/vue_ensemble.jpg)

*Les captures montrent le Space DEMO : une équipe fictive qui programme des logiciels de simulation numérique
(thermique, vibration, CFD). Tous les noms et tous les chiffres sont inventés.*

## À quoi ça sert

Une entreprise sait décrire ses produits, rarement sa propre façon de travailler. Dynamite Framework met les processus au
centre : ils sont l'**échafaudage** monté autour de ce qu'on construit pour un client. On en change une partie à la fois,
et l'échafaudage tient pendant qu'on travaille.

Deux outils se partagent ce travail :

- **Diamond** étudie la situation actuelle : les fonctions, ce qui circule entre elles, les concepts qui les réalisent, leurs risques.
- **Forge** est l'**atelier au pied de l'échafaudage** : les processus, les outils et les façons de faire s'y refont en co-intelligence.
  Ses pages suivent les sept phases d'un chantier de construction, dans l'ordre.

Le but n'est pas de remplacer les experts, mais de leur donner un **jetpack** : ils décident et ils signent, l'outil enlève ce qui les
ralentit.

| Phase du chantier | La question | Page de Forge |
|---|---|---|
| **Avant** | Qu'est-ce qui menace l'entreprise, et que peut-elle y gagner ? | Défis : la force du vent, les faits et leurs sources, et ce qui y répond |
| **1 · Relevé de l'existant** | De quelles fonctions a-t-on besoin, avec quels outils et quels risques ? | Étude dans Diamond. Un bouton, dans la fiche d'une fonction, crée sa version en co-intelligence dans Forge |
| | Comment travaille-t-on, étape par étape ? | Arbre des processus (processus → étapes → activités → outils) |
| **2 · Plans** | **Dans quelle section de l'entreprise l'IA est-elle la plus avantageuse ?** | Où l'IA aide : la valeur d'une étape × la qualité de son terrain |
| | Comment garder notre expertise si une IA externe nous aide ? | Où l'IA aide : ce qui peut sortir, étape par étape, et l'essai qui le vérifie |
| | Qu'est-ce qui change avec l'IA, et qui garde le contrôle ? | Avant / après |
| | Quels outils et quels agents, avec quelles données ? | Outils et agents |
| **3 · Budget et échéancier** | Quel modèle, et où : web, API, serveur, GPU acheté ou loué ? Combien ? | Modèles et coûts, sur trois ans, travail des gens compris |
| | Sur quelle branche mettre l'effort et les outils coûteux ? | Comparer les branches : gain, argent, délai et effort, côte à côte |
| | Par quoi commencer ? | Priorités et vagues : la valeur sur l'effort, **une vague à la fois** |
| | Que présenter à la direction, et quelle décision lui demander ? | Stratégie : des diapositives calculées, en plein écran ou en PowerPoint |
| **4 · Sécurité du chantier** | Qu'est-ce qui peut mal tourner, et est-ce contrôlé ? | Analyse de risques et DFMEA de processus, **prouvés par des essais** |
| **5 · Pièce témoin** | La nouvelle façon de faire tient-elle sur un vrai cas ? Et si la technologie est trop disruptive ? | Projets pilotes, chez vous ou avec un client : ce que chaque idée rapporterait, ses outils, son matériel, son équipe ; au besoin une équipe à part, à toute vitesse, derrière ses clôtures |
| **6 · Travaux** | Qui doit apprendre quoi ? | Formation : une leçon d'une page et son test, par geste nouveau |
| | Où en est chaque étape ? | Déploiement : les sept phases, que personne ne coche à la main |
| **7 · Réception** | Combien de temps, combien d'argent, pour nous et face aux clients ? | Gains : estimés, mesurés, puis **prouvés dans Testing**, avant et après |
| | Les gens suivent-ils ? | Satisfaction des employés et des clients : avant, pendant, après |

Une fois la vague reçue, on choisit la suivante, et le chantier continue.

![Défis : la force de chaque vent, quand il arrive, et ce qui y répond](docs/img/defis.jpg)

![Diamond : les fonctions de l'équipe de DEMO, ce qui circule entre elles, et la version en co-intelligence d'une fonction](docs/img/diamond.jpg)

![Comparer les branches : ce que chacune rapporte, ce qu'elle demande, et l'essai qui manque](docs/img/branches.jpg)

![Où l'IA aide : les fonctions de l'entreprise classées, et la carte valeur × terrain des étapes](docs/img/ou_ia_aide.jpg)

![Modèles et coûts : le même outil par le web, par API, sur un GPU acheté ou loué, mois après mois](docs/img/modeles_couts.jpg)

![Banc d'essai : les mêmes petits travaux donnés à trois modèles inventés, et l'étage où chacun s'arrête](docs/img/banc_essai.jpg)

![Stratégie : la présentation à la direction, calculée avec les données du Space](docs/img/strategie.jpg)

![Projets pilotes : ce que l'idée rapporterait, et avec quoi on la met en place](docs/img/pilotes.jpg)

![Deux voies en même temps : les vagues, marche par marche, et l'équipe à part derrière sa clôture](docs/img/deux_voies.jpg)

![Avant / après d'un processus : les heures selon qui agit, activité par activité](docs/img/avant_apres.jpg)

![Priorités et vagues : une seule vague en cours, la fonction la plus rentable ensuite](docs/img/priorites.jpg)

![Analyse de risques : un risque élevé attend son essai réussi](docs/img/risques.jpg)

Diamond et les autres outils viennent de [DynamiteAgile](https://github.com/jpdesbiens11/Dynamite-Agile), et servent la même
transformation : Dynamite (wiki), Agile (backlog, sprints, change management), Goldmine (besoins et requirements), Testing
(les essais qui prouvent qu'un risque est contrôlé, et le banc d'essai des modèles d'IA), Exploration (plan et Gantt), Tools, Training et Timesheet. Un Space
peut ne garder que les outils utiles : le **software seul** marche aussi bien que software, mécanique et hardware ensemble.
Un Space de DynamiteAgile s'importe ici, avec son Diamond.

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
Sous Windows, `Lancer_dev_local.bat` fait la même chose. Sous Linux Mint ou Ubuntu, avec ou sans Spyder : [docs/ORDINATEUR.md](docs/ORDINATEUR.md). Pour un serveur : [deploy/DEPLOIEMENT_VPS.md](deploy/DEPLOIEMENT_VPS.md).

## Travailler avec une IA

Chaque page de Forge a son bouton **↔ IA** : un prompt part avec les données de la page, l'assistant de votre choix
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
[docs/ETAT.md](docs/ETAT.md) · dans un Codespace : [docs/CODESPACE.md](docs/CODESPACE.md) · sur votre ordinateur :
[docs/ORDINATEUR.md](docs/ORDINATEUR.md) · l'entrevue de départ :
[docs/VISION.md](docs/VISION.md) · sécurité : [SECURITY.md](SECURITY.md).

---

## In English

**Transform a company one process at a time.** Dynamite Framework describes how a company works (process → steps →
activities → tools), who acts today and who will act tomorrow (a person, a person with an AI, an agent), what it saves, what
it earns with customers, what may go wrong, and how employees and customers feel along the way. Work goes by functional
priority, one wave at a time; a disruptive technology goes to a small team apart that does not wait for the waves, behind
fences of its own; each step says what may leave the company; a high risk counts as controlled only once its test has passed.

**Diamond** studies the current situation: functions, what flows between them, the concepts that carry them out, their risks.
From the sheet of a function, one button creates its co-intelligence version in Forge, and the gain comes back beside the function.
**Forge** is the workshop at the foot of the scaffolding, where processes and tools are remade, and its pages follow the seven phases of a
building site, in order: survey, plans, budget and schedule, site safety, mock-up, construction, handover. The aim is a jetpack for the
experts, not a replacement: they decide and sign, the tool takes away what slows them down. Forge starts with the **challenges** of the
company, each with its sources, its open questions and what answers it, compares the branches of the company side by side, and says **where in the company AI helps most** (the value of a step × how
well the work suits an AI), compares the models and where to run them (web, API, server, bought or rented GPU) over three years,
prepares the training of the people, shows the phase where each step stands, proves the gains with before / after measurements, and
writes the presentation for the management, as slides or as an editable PowerPoint file. It ships no price: you type each one with
its page and its date.

It runs on your own machine or server: Python 3.10+, standard library only, no external service. The interface is in French
and in English (**EN** button in the top bar). Commands above; the DEMO Space is fictitious.

To try it without installing anything, use the **Open in GitHub Codespaces** button above: a private machine behind your GitHub account.
Its terminal shows the address, the user (`admin`) and a random temporary password; you choose your own as you sign in.

MIT © Jean-Philippe Desbiens. Built on the kernel of [DynamiteAgile](https://github.com/jpdesbiens11/Dynamite-Agile).
