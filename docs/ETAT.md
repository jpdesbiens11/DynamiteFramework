# État du projet

**Version 0.4.0** — Diamond étudie la situation actuelle, Headframe est le chantier où elle se rénove, du relevé de l'existant à la
réception, pour un processus ou pour toute l'entreprise. S'ouvre aussi sur GitHub, derrière un mot de passe admin. Essayée sur un poste
de développement ; pas encore utilisée par une équipe réelle.

## Ce qui marche

- **Diamond** : storyline, arbre et structure fonctionnels, briques technologiques, feuilles de concept, idéation, matrices de Pugh,
  Kepner-Tregoe, compétences et équipe, risques projet, DFMEA, caractéristiques, et ses exports.
- **Headframe**, le chantier : relevé de l'existant (arbre des processus), plans (où l'IA aide, avant / après, outils et agents), budget
  et échéancier (modèles et coûts, priorités et vagues, stratégie), sécurité (analyse de risques, DFMEA), pièce témoin (projets pilotes),
  travaux (formation, déploiement), réception (gains, satisfaction). Avec l'échafaudage, le guide en direct, les exports CSV, « ↔ IA » et
  le cadre transporté d'un Space à l'autre.
- **Nouveau en 0.4.0** :
  - **Diamond est de retour, tel quel**, dans son onglet après Goldmine : ses pages, ses exports, ses leçons, son exemple. Seul le nom du
    produit change dans ses fichiers ;
  - **Headframe suit l'ordre d'un chantier de construction** : sept phases dans le menu, « Étude dans Diamond » en tête de la première,
    « Précédent » et « Suivant » au bas de chaque page, et le chantier entier sur une ligne dans « Vue d'ensemble » ;
  - « Déploiement » dit où en est chaque étape, phase par phase, à la place des sept portes. La présentation à la direction, le guide en
    direct et « Débuter » suivent le même ordre ;
  - Headframe prend la couleur d'une veste de chantier : le bleu glace revient à Diamond ;
  - un Space de DynamiteAgile s'importe avec son Diamond, et « Copier un Space » emporte les briques, leurs fiches et les compétences ;
  - quand Diamond et Headframe ont chacun un `R-3`, un lien dit lequel : `[[diamond:R-3]]` ou `[[headframe:R-3]]` ;
  - corrigé : le pied de page des documents Word portait le nom de DynamiteAgile ; la présentation imprimée depuis le thème Terminal sort
    maintenant en noir sur blanc.
- **Venu avec 0.3.2**, après la première ouverture d'un vrai Codespace :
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
  - **Déploiement** : où en est chaque étape, du terrain au gain prouvé ;
  - **Stratégie** : une diapositive par sujet, et une par outil dès qu'il y a plus de six options ; plein écran, papier ou
    PowerPoint modifiable ;
  - **Testing → Mesures** : la même étape avant et après, une valeur à la fois, conclue par une personne ;
  - « ↔ IA » en mode **Survol de l'entreprise**, et le client, le taux, le message et la décision dans le cadre transporté.
- Les autres modules repris : Dynamite, Agile, Goldmine, Testing, Exploration, Tools, Training, Timesheet, Generator, aide et recherche.
- Français et anglais, sept thèmes, Space DEMO fictif (une équipe qui programme des solveurs).
- Une suite de plus de 800 tests (`python3 tools/run_tests.py`).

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
- Diamond 0.4.0 à côté de DynamiteAgile 0.60.147, avec les mêmes données : ses 18 pages principales en Carnet et en Terminal, 15 pages
  intérieures et ses 15 exports. Il n'y a que le nom du produit qui change, et le DFMEA propose aussi les essais de processus d'ici.
- Le chantier de Headframe : Carnet et Terminal, français et anglais, à 1440 et à 780 px, avec un Space vide aussi. Ses quinze pages à six
  largeurs, de 1024 à 1920 px : aucune ne dépasse la fenêtre, aucune erreur de console. 13 diapositives donnent 13 pages imprimées.
- Des données créées par 0.3.2, ouvertes par 0.4.0 : aucune table perdue, aucune ligne saisie changée. Trois fiches de modules de DEMO et
  la leçon HF-05 ont leur nouveau texte.

**Pas vérifié** : dans un vrai Codespace, ce qui vient après la page de connexion, dont le retour après un arrêt et le compte redemandé
après trois heures ; Microsoft PowerPoint, Word et Excel, Keynote, Google Slides et draw.io ; Firefox et Safari, lecteur d'écran ;
installation sur un vrai serveur avec cette version ; charge de plusieurs dizaines de personnes ; liens web de références de l'aide (la plupart n'ont été vus que
dans un résultat de recherche).

## Limites connues

- Rien ne relie encore une fonction de Diamond à un processus de Headframe : on passe de l'un à l'autre par un lien, à la main.
- Diamond est vide dans DEMO. Son exemple, une lampe de bureau, se charge en un clic dans un Space sans fonction.
- Certains codes sont uniques sur toute la plateforme (listes et plans de Testing, références de Codex, budgets de Timesheet), comme dans
  DynamiteAgile : un Space qui les porte déjà s'importe sans ce type, et le message le dit.
- Headframe et Diamond demandent un ordinateur : sous 760 px de large, un téléphone affiche un renvoi vers les outils qui s'y prêtent. Entre
  760 et 1080 px, comme sur une tablette tenue debout, les pages s'ouvrent, à l'étroit.
- En anglais, quelques fragments d'aide hérités, la page « Exporter » de Diamond, les tests des leçons et le contenu du Space DEMO de
  certains modules restent en français. Dans le PowerPoint anglais, ce que votre équipe a écrit reste dans la langue où elle l'a écrit.
- Une mesure compare deux moyennes. Avec cinq valeurs de chaque côté, elle ne remplace pas une étude statistique. Un travail qui
  revient vingt fois par an demande six mois à cinq valeurs de chaque côté : la page le dit, et ce nombre se change.
- Les prix se tapent à la main, ou reviennent d'une IA qui donne leur page : personne ne les met à jour tout seul.
- Generator classe encore ses documents selon les étapes du développement d'un produit.
- Dans « ↔ IA », l'aperçu nomme les champs comme dans le JSON (`name`, `area`), pas avec leur étiquette française.

## La suite

1. **Relier Diamond et Headframe** (demandé) : une fonction étudiée dans Diamond devient un processus du chantier, et sa version améliorée en
   co-intelligence y revient avec son gain mesuré.
2. **Des processus prêts pour une certification** (demandé) : fonctions requises, requirements, essais, documentation, temps et audits,
   reliés d'un module à l'autre.
3. **Essai avec une vraie équipe** : un processus, une vague, un avant / après mesuré, une stratégie présentée. C'est lui qui dira ce
   que valent les choix faits ici.
4. **Agents connectés** (API, MCP) par les mêmes routes, avec le même aperçu et les mêmes droits. « Ce qui peut sortir » en serait la
   première barrière.
5. **Cadres prêts à l'emploi** : une petite bibliothèque de `.json` par métier (simulation numérique, software seul, produit
   mécanique et hardware).
6. Vue de lecture de Headframe sur téléphone, pour répondre à la satisfaction et suivre une vague.
7. Lien vers DynamiteAgile, seulement s'il est demandé : aujourd'hui les deux sont autonomes.
8. Site web, installateur en une commande, mise à jour en ligne.
