# État du projet

**Version 0.3.2** — de « où l'IA aide » jusqu'à la présentation à la direction, pour un processus ou pour toute l'entreprise, avec
deux voies en même temps et ce qui ne sort pas de l'entreprise. S'ouvre aussi sur GitHub, derrière un mot de passe admin. Essayée sur
un poste de développement ; pas encore utilisée par une équipe réelle.

## Ce qui marche

- **Headframe** : arbre des processus, avant / après, outils et agents, priorités et vagues, projets pilotes, analyse de
  risques, DFMEA, gains, satisfaction, échafaudage, guide en direct, exports CSV, « ↔ IA », cadre transporté d'un Space à l'autre.
- **Nouveau en 0.3.2**, après la première ouverture d'un vrai Codespace :
  - tant que « admin » a son mot de passe temporaire, la page de connexion dit où il attend : le terminal de la machine, ou un fichier
    sur le serveur. Elle ne donne jamais le mot de passe ;
  - corrigé : après `--reset-password admin`, le terminal montrait encore l'ancien mot de passe temporaire, qui ne marchait plus ;
  - le mode d'emploi répond à « je suis à la page de connexion, sans mot de passe ».
- **Venu avec 0.3.1** :
  - **sur GitHub, sans rien installer** : un bouton du README ouvre un Codespace, une machine privée derrière le compte GitHub. La
    plateforme y démarre en mode production ; le terminal donne l'adresse et un mot de passe admin temporaire, à remplacer en entrant.
    Mode d'emploi : [CODESPACE.md](CODESPACE.md) ;
  - quand la machine dort, ou qu'autre chose répond à la place de la plateforme, le message le dit et donne le geste à faire, au lieu de
    « Erreur 502 » ou de parler seulement du VPN ;
  - corrigé : un message d'erreur avait la même bordure qu'un message ordinaire en Carnet et en Terminal, et disparaissait après 4,5
    secondes, même long.
- **Venu avec 0.3.0** :
  - **Deux voies** : un pilote disruptif confié à une équipe à part n'attend pas les vagues. Il dit son rythme, ce qu'il emprunte, ce
    qu'il ne suit pas et ses clôtures ; sept règles de *The Innovator's Dilemma* se cochent toutes seules ; « Priorités et vagues » le
    montre à côté des vagues ;
  - **Ce qui peut sortir** : rien (les experts le gardent, ou cela appartient au client), des morceaux, ou ce que permet la règle de
    l'outil, étape par étape dans « Où l'IA aide ». Le guide et « Déploiement » disent ce qui contredit ce choix, et l'essai `TST-PRO-14`
    vérifie que les morceaux ne livrent pas la méthode ;
  - deux diapositives : « Deux voies en même temps » et « Ce qui reste dans l'entreprise ». « L'essentiel » nomme aussi l'équipe à part,
    et « Prouver avant de déployer » montre un critère de chaque pilote avant d'en montrer un deuxième du même ;
  - corrigé : sur un écran d'ordinateur portable (1280 à 1400 px), les lignes de « Où l'IA aide » dépassaient la page ; un long message
    pour la direction cachait des noms sur la couverture ;
  - dans Training, cinq questions de plus sur ces deux sujets.
- **Venu avec 0.2.1**, pour une entreprise décrite en entier :
  - une fonction est classée sur ses meilleures étapes, la taille d'une vague : la décrire plus finement ne la fait plus monter ;
  - « Par quelle fonction continuer » ne compte plus les étapes qu'une vague tient déjà ;
  - chaque diapositive tient sur sa page, et la couverture montre toutes les fonctions ;
  - sur la carte de « Où l'IA aide », un repère par endroit, et la liste des étapes au clic ; une étape à préparer reste visible ;
  - une étape sans activité décrite ne passe plus pour réglée dans « Déploiement » ;
  - la décision demandée garde ses lignes, une par demande ;
  - en anglais, une phrase écrite par votre équipe n'est plus traduite à moitié.
- **Venu avec 0.2.0** :
  - **Où l'IA aide** : cinq questions par étape, la carte valeur × terrain, le classement des fonctions ;
  - **Modèles et coûts** : web, API, serveur, GPU acheté ou loué, poste déjà là ; coût sur trois ans et si l'usage grandit ;
  - **Formation** : une leçon et son test par geste nouveau, reliés à Training ;
  - **Déploiement** : sept portes par étape, du terrain au gain prouvé ;
  - **Stratégie** : une diapositive par sujet, et une par outil dès qu'il y a plus de six options ; plein écran, papier ou
    PowerPoint modifiable ;
  - **Testing → Mesures** : la même étape avant et après, une valeur à la fois, conclue par une personne ;
  - « ↔ IA » en mode **Survol de l'entreprise**, et le client, le taux, le message et la décision dans le cadre transporté.
- Les modules repris : Dynamite, Agile, Goldmine, Testing, Exploration, Tools, Training, Timesheet, Generator, aide et recherche.
- Français et anglais, sept thèmes, Space DEMO fictif (une équipe qui programme des solveurs).
- Une suite de plus de 600 tests (`python3 tools/run_tests.py`).

## Ce qui a été vérifié, et sur quoi

- Les pages de Headframe dans Chromium, en Carnet, Terminal, Clair, Sombre et Contraste élevé à 1440 px : aucune erreur de
  console, aucun débordement.
- Les pages de 0.2.0 en Carnet et en Terminal à 1440 px, puis à 1100 px, en français et en anglais, avec un Space vide aussi.
- Les pages de 0.2.1 avec une entreprise entière (une dizaine de fonctions), en Carnet et en Terminal, à 1440 et à 1100 px, en français
  et en anglais ; l'impression donne une page par diapositive.
- Les pages et les formulaires de 0.3.0 en Carnet et en Terminal, à 1440 et à 1100 px, en français et en anglais ; les quinze pages de
  Headframe à cinq largeurs, de 1024 à 1920 px : aucune ne dépasse la fenêtre. Des données créées par
  0.2.1, dont une entreprise entière, ouvertes par 0.3.0 : aucune valeur changée, sauf dans DEMO, qui reçoit son nouvel exemple.
- Un parcours entier : nouveau Space, cadre de DEMO importé par « ↔ IA », pages relues.
- Un premier processus réel, importé puis relu page par page. Ses données restent hors du dépôt. Il a corrigé l'essentiel de ce que
  DEMO cachait, parce que DEMO est complet : un chiffre que personne n'a donné n'est plus un 0 (D-F-022), dix options se lisent
  (D-F-023), un travail rare annonce combien de mois sa mesure prendra, une seule fonction décrite invite à décrire les autres,
  et la licence d'un outil gratuit a son essai (TST-PRO-13).
- Sauvegarde, suppression puis restauration du Space DEMO : identique, table par table, mesures et leçons comprises.
- Le PowerPoint, en français et en anglais : ouvert par python-pptx, dessiné par LibreOffice, et sans erreur au validateur Open XML
  de Microsoft (`DocumentFormat.OpenXml`), d'Office 2010 à Microsoft 365.
- L'ouverture sur GitHub : le conteneur de `.devcontainer/` construit et démarré par l'outil de référence (`@devcontainers/cli`), derrière
  un relais HTTPS, avec et sans les en-têtes `X-Forwarded-*` : mot de passe temporaire, mot de passe choisi, machine arrêtée puis
  rallumée, nouvelle version, relais coupé.
- Un vrai Codespace, le 31 décembre 2026, avec 0.3.1 : la machine démarre, l'adresse répond, la page de connexion s'ouvre.
- La page de connexion de 0.3.2, avant et après le choix du mot de passe : Carnet et Terminal, français et anglais, de 320 à 1440 px.

**Pas vérifié** : dans un vrai Codespace, ce qui vient après la page de connexion, dont le retour après un arrêt et le compte redemandé
après trois heures ; Microsoft PowerPoint, Keynote et Google Slides ; Firefox et Safari, lecteur d'écran ; installation sur un vrai
serveur avec cette version ; charge de plusieurs dizaines de personnes ; liens web de références de l'aide (la plupart n'ont été vus que
dans un résultat de recherche).

## Limites connues

- Headframe demande un ordinateur : le téléphone et la tablette tenue debout affichent un renvoi vers les outils qui s'y prêtent.
- En anglais, quelques fragments d'aide hérités, les tests des leçons et le contenu du Space DEMO de certains modules restent en
  français. Dans le PowerPoint anglais, ce que votre équipe a écrit reste dans la langue où elle l'a écrit.
- Une mesure compare deux moyennes. Avec cinq valeurs de chaque côté, elle ne remplace pas une étude statistique. Un travail qui
  revient vingt fois par an demande six mois à cinq valeurs de chaque côté : la page le dit, et ce nombre se change.
- Les prix se tapent à la main, ou reviennent d'une IA qui donne leur page : personne ne les met à jour tout seul.
- Generator classe encore ses documents selon les étapes du développement d'un produit.
- Dans « ↔ IA », l'aperçu nomme les champs comme dans le JSON (`name`, `area`), pas avec leur étiquette française.

## La suite, par ordre de valeur

1. **Essai avec une vraie équipe** : un processus, une vague, un avant / après mesuré, une stratégie présentée. Tout le reste en
   dépend.
2. **Agents connectés** (API, MCP) par les mêmes routes, avec le même aperçu et les mêmes droits. « Ce qui peut sortir » en serait la
   première barrière.
3. **Cadres prêts à l'emploi** : une petite bibliothèque de `.json` par métier (simulation numérique, software seul, produit
   mécanique et hardware).
4. Vue de lecture de Headframe sur téléphone, pour répondre à la satisfaction et suivre une vague.
5. Lien vers DynamiteAgile, seulement s'il est demandé : aujourd'hui les deux sont autonomes.
6. Site web, installateur en une commande, mise à jour en ligne.
