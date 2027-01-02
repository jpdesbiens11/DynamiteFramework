# État du projet

**Version 0.8.0** — Diamond étudie la situation actuelle ; une de ses fonctions devient en un clic un processus de Forge, l'atelier où l'on
refait les processus et les outils, du relevé de l'existant à la réception. Avant tout cela, une page dit quels défis l'entreprise affronte. S'ouvre aussi sur GitHub, derrière un mot de passe admin.
Essayée sur un poste de développement ; pas encore utilisée par une équipe réelle.

## Ce qui marche

- **Diamond** : storyline, arbre et structure fonctionnels, briques technologiques, feuilles de concept, idéation, matrices de Pugh,
  Kepner-Tregoe, compétences et équipe, risques projet, DFMEA, caractéristiques, et ses exports.
- **Forge**, dans l'ordre d'un chantier : les défis de l'entreprise, puis relevé de l'existant (arbre des processus), plans (où l'IA aide, avant / après, outils et agents), budget
  et échéancier (modèles et coûts, comparaison des branches, priorités et vagues, stratégie), sécurité (analyse de risques, DFMEA), pièce témoin (projets pilotes),
  travaux (formation, déploiement), réception (gains, satisfaction). Avec l'échafaudage, le guide en direct, les exports CSV, « ↔ IA » et
  le cadre transporté d'un Space à l'autre.
- **Nouveau en 0.8.0** : Testing → **Banc d'essai** des modèles d'IA (D-F-065 à D-F-069).
  - **Deux échafaudages** de départ, simulation thermique et code Python : sept étages chacun, une difficulté de plus à la fois, et une question
    piège où il manque une donnée. Le robot s'arrête à l'étage où le modèle ne tient plus ;
  - **Un seul fichier à lancer dans Spyder** (F5) : il trouve les modèles du poste (Ollama, LM Studio, llama.cpp), pose chaque question trois fois,
    vérifie et chronomètre. Un modèle sur un site web se fait par copier-coller, un agent par sa commande ;
  - **La fiche d'un étage** montre la demande, la réponse connue, comment on y arrive, et l'erreur que chaque modèle a faite ;
  - **Vos propres cas**, qui restent au bureau sauf avis contraire ;
  - **Le résultat se porte dans Forge**, comme mesure de l'option de ce modèle. Une fiche d'option mène au banc ;
  - DEMO montre trois modèles inventés, et chacun le dit. Aucun résultat d'un vrai modèle n'est livré avec la plateforme.
- **Venu avec 0.7.5** : des correctifs, aucun écran nouveau.
  - **Testing** (D-F-056). Un résultat garde son critère ; l'écran et le Word disent s'il a changé depuis. Une note ajoutée à une vieille
    campagne ne ramène plus son résultat ;
  - **Agile** (D-F-057). Un status qui porte un contrôle garde son nom. Un fichier de questions renvoyé en retard n'apporte que ce que le client a
    changé. L'export des heures prend les lignes fermées et les Spaces archivés qui ont des heures ;
  - **Exploration** : une avancée de 33 %, 1,3 semaine ou 149,95 $ s'enregistrent de nouveau ;
  - **PDF et paquet IA.** Une longue adresse reste dans sa colonne, et une case plus haute qu'une page s'imprime jusqu'au bout. Les images d'une
    page importée ne sont plus remplacées par d'autres du Space ;
  - **Serveur** (D-F-058). Un zip importé, ou un retour à une version d'avant, est essayé sur une copie des données avant de prendre la place.
    `admin` / `admin` n'ouvre que sur l'ordinateur du serveur. [ORDINATEUR.md](ORDINATEUR.md) dit quoi faire si la plateforme ne démarre plus ;
  - **Diamond** (D-F-059), sans écran nouveau : réimporter un CSV non changé ne change rien ; un fichier d'Excel garde ses accents ; le Cpk ne dépend
    plus de la façon d'écrire les dates ; retirer une caractéristique ou effacer une pièce dit d'abord ce qui part avec ; les prix tapés l'un
    après l'autre sont tous enregistrés ; un formulaire refusé garde son texte.
- **Venu avec 0.7.4** : des correctifs, aucun écran nouveau. Le texte que l'on tape n'est plus perdu (D-F-055).
  - **Partir demande d'abord**, et la question montre le texte : un lien, ←, l'onglet, × et Échap sur un dialogue ou une fiche de Forge ;
  - **La page redessinée rend le texte** à son champ : un enregistrement à côté, FR | EN, une préférence. Si le champ n'existe plus, le texte
    s'affiche à part, avec un bouton « Copier » ;
  - **Session expirée** : la connexion se pose sur la page, et le travail en cours est encore là après ;
  - **Feuille de temps** : un champ enregistré ne redessine plus la semaine, le curseur reste où il est. « Soumettre » attend la dernière ligne, et
    s'arrête si une valeur a été refusée ;
  - **Formation** : l'évaluation écrite part avec « Achieved » ;
  - **Wiki, mode Source** : retours à la ligne, listes dans une liste, liens avec parenthèses et signes `*` ou `_` reviennent identiques. Ce qu'il ne
    sait pas écrire est annoncé avant, avec le passage ;
  - **Ctrl+Z dans l'éditeur** annule un collage, un tableau ou un panneau, et seulement cela ;
  - **Après « @ »**, la liste des noms se ferme quand le curseur s'en va : Entrée redevient un retour à la ligne.
  - Diamond reste identique à l'original : le quitter ne demande rien.
- **Venu avec 0.7.3** : un chiffre affiché dit maintenant ce qu'il compte (D-F-054).
  - **Estimé, mesuré, prouvé** : trois montants faits de la même façon, avant le coût des outils. L'estimation garde son chiffre une fois le gain mesuré ;
  - **Aujourd'hui et la cible** se comparent sur les mêmes activités, celles dont les deux temps sont donnés. Le nombre est écrit à côté :
    « 2 activités chiffrées sur 4 », à l'écran et dans la présentation ;
  - **Le coût d'un outil** est celui de l'option retenue. Ce qui est tapé sur sa fiche est gardé, et compte de nouveau si l'option est
    écartée. Un solde nomme les outils dont le coût manque ;
  - **Exploration** : des heures sans taux horaire n'ont pas de coût, au lieu de 0 $. La Synthèse, la grille, le PDF et l'Excel disent combien d'heures ;
  - **Les PDF** de toute la plateforme écrivent 10^6, -40 °C, != et H2O au lieu de perdre le signe. Les imports Word et HTML gardent les
    exposants, les indices et le trait d'union insécable (`core/signs.py`) ;
  - **Deux personnes sur la même fiche de Forge** : un nombre à virgule auquel on ne touche pas ne repart plus, et n'efface plus la
    correction de l'autre.
- **Venu avec 0.7.2** : les mises à jour se font sans personne (D-F-053), une fois la case cochée dans ⚙ Administration → « Update et sauvegardes ».
  - **Installer les nouvelles versions toutes seules** : la plateforme lit le dépôt public toutes les dix minutes, et regarde son propre dossier
    (un `git pull`, des fichiers copiés). Elle attend deux minutes sans enregistrement, essaie la version sur une copie des données, prend un
    point de restauration, puis redémarre. Une version qui ne démarre pas laisse celle en place, et la page dit pourquoi ;
  - **Garder une copie complète** (Framework et données) dans un autre dossier de l'ordinateur, prête à démarrer ;
  - **`lancer_dev.py`** lance le serveur à part et le relance : dans Spyder, plus de carré rouge ni de F5 après une mise à jour ;
  - une page restée ouverte l'apprend et se recharge au prochain changement de page, jamais pendant qu'on écrit.
- **Venu avec 0.7.1** :
  - **La plateforme se met à jour depuis ⚙ Administration** → « Update et sauvegardes » : « Vérifier maintenant » lit les versions dans le dépôt
    public, montre ce que chacune apporte, puis installe la dernière après un point de restauration. Une installation faite avec git avance
    par git (D-F-052) ;
  - **Accueil** : sur un grand écran, les Spaces se placent juste à côté du chantier, et l'étiquette [new] est sur sa parcelle.
- **Venu avec 0.7.0** : les dessins de l'interface, refaits dans les deux thèmes (D-F-050).
  - **Accueil montre le chantier** : chaque outil est sur sa parcelle, autour de ce que l'entreprise construit. Un clic sur un nom l'ouvre.
    Sur un téléphone, les mêmes liens se rangent en deux colonnes ;
  - **Une maquette par outil** en haut du menu de gauche et à côté de chaque chiffre du Dashboard ; l'échafaudage à la connexion et dans
    « À propos », aussi en Terminal ; un plan et un crayon dans une page vide ;
  - **De nouvelles icônes** dans la barre du haut et devant chaque page des menus. Elles remplacent les signes du clavier (▤, ↺, <<<) ;
  - **Des cases à cocher dessinées**, avec un état pour « en partie » et un pour « verrouillé ». Celles de Diamond restent comme avant ;
  - **Le menu de Diamond a ses icônes** aussi, sans qu'un de ses fichiers change (D-F-051).
- **Venu avec 0.6.2** : **DEMO vous suit d'un onglet à l'autre** tant que vous n'avez ni Space par défaut, ni Space où vous travaillez. Avant, chaque onglet
  revenait à la liste des Spaces, et l'exemple semblait avoir disparu.
- **Venu avec 0.6.1** : des correctifs, aucun écran nouveau.
  - **Le travail de chacun.** Deux personnes sur la même fiche : la seconde est avertie au lieu d'effacer la première. Un enregistrement
    qui échoue garde le texte tapé. Une date tapée au clavier s'enregistre entière. Supprimer son commentaire n'efface plus les
    réponses des autres ;
  - **Ce que chacun voit.** Un invité, un membre et un responsable reçoivent ce que leurs droits permettent, aussi dans la traduction du
    contenu, les révisions, la recherche et les tickets liés ;
  - **Sauvegardes et restaurations.** Un Space restauré retrouve les personnes par leur nom d'utilisateur, ne compte jamais deux fois leurs
    heures, et dit ce qu'il n'a pas pu reprendre. Une sauvegarde précède les imports dans un Space, et un point de restauration celui des
    Budget Lines. Le numéro d'un Space supprimé n'est plus redonné ;
  - **Mise à jour.** Elle s'installe en entier ou pas du tout, et le zip de « Code → Download ZIP » est accepté. Dans la revue, un clic vaut une
    décision, sur l'étape affichée ;
  - **Forge.** Un risque n'est « Contrôlé » que par une preuve faite au même endroit ; sinon sa fiche dit où la mesure a été faite. Un risque sans cote n'est ni faible ni moyen. « À investir »
    ne compte que les outils neufs, et une étape qui perd de l'argent descend. Un cadre venu d'ailleurs arrive sans les décisions ni les taux
    de l'autre équipe, et les lignes non écrites sont dites ;
  - **Serveur.** Un envoi trop gros ou une connexion qui n'envoie rien ne le bloque plus. Un réglage mal écrit est refusé au démarrage,
    avec son correctif.
- **Venu avec 0.6.0** :
  - **Diamond est relié à Forge.** Dans l'arbre et dans la structure fonctionnelle, la fiche d'une fonction a un bouton, « Créer dans Forge » :
    sa version en co-intelligence devient un processus, avec ses étapes, ses activités, ses outils et ses risques. L'originale ne bouge pas.
    Ce que Diamond ne sait pas (heures, coût, délai) reste vide. Le gain et le délai reviennent à côté de la fonction, estimés, mesurés ou
    prouvés, et une pastille `P-1` marque la fonction dans les deux dessins. Des fonctions qui existaient déjà des deux côtés se relient
    par leur nom ;
  - **Comparer les branches** (phase 3) : ce que rapporte chaque branche de l'entreprise, en heures, en argent et en jours, ce qu'elle
    demande, et l'essai qui manque avant de payer un outil coûteux. Chaque processus dit la nature de son travail : soutenir, gérer les
    changements, améliorer, créer, faire fonctionner l'entreprise. Innover se juge à part ;
  - **Défis**, avant la première phase : ce qui menace l'entreprise, sa force en manche à air, ses faits avec leurs sources, ses questions à
    poser, et ce qui y répond dans le chantier, avec ses heures et son argent. « ↔ IA » a son mode « Recherche des défis », et la
    présentation sa diapositive « Pourquoi maintenant » ;
  - **Forge se dessine d'abord** : 93 pictogrammes à la main, en Carnet et en Terminal, pour les phases, qui agit, les outils, la nature du
    travail, les risques et les états. Les pages de texte sont devenues des escaliers, des couloirs, des écussons et des visages ; le détail se
    déplie ;
  - **DEMO** montre tout cela : ses fonctions sont reliées à ses processus, deux branches s'ajoutent (gérer les changements, créer un
    produit), et sept défis fictifs ;
  - corrigé : dans les fichiers CSV de Forge, une case vide contenait une apostrophe.
- **Venu avec 0.5.0** :
  - **Headframe s'appelle Forge** : l'atelier au pied de l'échafaudage. Mêmes pages, mêmes sept phases, même échafaudage dans « Vue
    d'ensemble » ; une enclume comme dessin. Les liens, les fichiers et les sauvegardes d'avant marchent encore ;
  - **chaque projet pilote dit ce qu'il rapporterait et son mode d'implantation** : outils et modèles, matériel, équipe, budget. « ↔ IA »,
    la recherche et « Copier un Space » les emportent, et le guide en direct les demande ;
  - une diapositive de plus pour la direction, **« Les idées à prouver »**, dès qu'une idée l'a écrit ;
  - **DEMO a son Diamond** : l'équipe fictive vue par ses fonctions, ce qui circule entre elles, quatre briques, trois feuilles de concept,
    ses risques et leur DFMEA. Une installation existante le reçoit aussi, sauf si quelqu'un a déjà écrit dans ce Diamond ;
  - une mise à jour donne le nouveau nom aux textes de départ que personne n'a modifiés (fiches des modules, visite guidée, tests de
    Training). Un texte que vous avez changé reste comme il est.
- **Venu avec 0.4.0** :
  - **Diamond est de retour, tel quel**, dans son onglet après Goldmine : ses pages, ses exports, ses leçons, son exemple. Seul le nom du
    produit change dans ses fichiers ;
  - **Forge, alors appelé Headframe, suit l'ordre d'un chantier de construction** : sept phases dans le menu, « Étude dans Diamond » en tête de la première,
    « Précédent » et « Suivant » au bas de chaque page, et le chantier entier sur une ligne dans « Vue d'ensemble » ;
  - « Déploiement » dit où en est chaque étape, phase par phase, à la place des sept portes. La présentation à la direction, le guide en
    direct et « Débuter » suivent le même ordre ;
  - Forge prend la couleur d'une veste de chantier : le bleu glace revient à Diamond ;
  - un Space de DynamiteAgile s'importe avec son Diamond, et « Copier un Space » emporte les briques, leurs fiches et les compétences ;
  - quand Diamond et Forge ont chacun un `R-3`, un lien dit lequel : `[[diamond:R-3]]` ou `[[forge:R-3]]` ;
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
- Une suite de plus de 1 000 tests (`python3 tools/run_tests.py`).

## Ce qui a été vérifié, et sur quoi

- Les pages de Forge dans Chromium, en Carnet, Terminal, Clair, Sombre et Contraste élevé à 1440 px : aucune erreur de
  console, aucun débordement.
- Les pages de 0.2.0 en Carnet et en Terminal à 1440 px, puis à 1100 px, en français et en anglais, avec un Space vide aussi.
- Les pages de 0.2.1 avec une entreprise entière (une dizaine de fonctions), en Carnet et en Terminal, à 1440 et à 1100 px, en français
  et en anglais ; l'impression donne une page par diapositive.
- Les pages et les formulaires de 0.3.0 en Carnet et en Terminal, à 1440 et à 1100 px, en français et en anglais ; les quinze pages de
  Forge à cinq largeurs, de 1024 à 1920 px : aucune ne dépasse la fenêtre. Des données créées par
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
- Le chantier de Forge : Carnet et Terminal, français et anglais, à 1440 et à 780 px, avec un Space vide aussi. Ses quinze pages à six
  largeurs, de 1024 à 1920 px : aucune ne dépasse la fenêtre, aucune erreur de console. 13 diapositives donnent 13 pages imprimées.
- Des données créées par 0.3.2, ouvertes par 0.4.0 : aucune table perdue, aucune ligne saisie changée. Trois fiches de modules de DEMO et
  la leçon HF-05 ont leur nouveau texte.
- Forge et Diamond de 0.5.0, avec DEMO rempli : 37 pages en Carnet et en Terminal, en français et en anglais, à 1440 et à 860 px. Aucune
  erreur de console, l'ancien nom nulle part ; une page dépasse, « Coûts » de Diamond (voir les limites). La structure de DEMO se lit en
  entier à 1440 px, aucune étiquette sous un bloc.
- Des données créées par 0.4.0, ouvertes par 0.5.0, deux fois. Sur une installation que personne n'a modifiée, les textes de départ
  prennent le nouveau nom et DEMO reçoit son Diamond. Sur une autre, déjà modifiée, avec un Space d'entreprise importé : les textes et le
  Diamond de la personne n'ont pas bougé, et le Space est identique. Les anciennes adresses ouvrent la même page. Un paquet exporté par
  0.4.0 s'importe directement.
- « Les idées à prouver », avec trois, six et sept idées : à l'écran, et dans le PowerPoint dessiné par LibreOffice (trois et sept idées).
- Forge de 0.6.0, avec DEMO rempli : ses dix-sept pages, l'arbre et la structure de Diamond, en Carnet et en Terminal, en français et en
  anglais, à 1440 et à 860 px. Aucune erreur de console, aucune page plus large que la fenêtre, aucun « null » à l'écran.
- Le passage de Diamond à Forge, fait à la souris dans DEMO : bouton, fenêtre, processus créé, étiquette sur la fonction, retour du gain.
- Des données créées par 0.5.0, ouvertes par 0.6.0 : DEMO reçoit ses liens, ses deux nouvelles branches et ses défis, et finit comme un DEMO neuf.
- Un Space d'entreprise entière, exporté par 0.5.0, importé dans 0.6.0, puis un fichier de treize défis par « ↔ IA » : rien d'autre ne
  bouge. Le même fichier importé deux fois ne change rien la seconde fois. Le tout exporté puis importé ailleurs : identique.
- Les correctifs de 0.6.1, avec DEMO rempli : 57 pages en français, en Carnet et en Terminal, à 1440 et à 860 px, et une soixantaine de fenêtres
  ouvertes dans chaque thème. Aucune page plus large que la fenêtre, aucune erreur de console en dehors des refus voulus (un formulaire vide,
  par exemple). Les formulaires modifiés, enregistrés sans changement puis avec un changement. Un cadre de DEMO importé dans un autre
  Space avec une ligne décochée. Un Space archivé, supprimé.
- DEMO d'un onglet à l'autre (0.6.2), sur une installation neuve, en Carnet à 1440 px et en Terminal à 860 px : les sept onglets de travail, « Tous les
  Spaces », « Réinitialiser », puis un second Space, qui passe devant DEMO.
- Les dessins de 0.7.0, avec DEMO rempli : 71 pages, en Carnet et en Terminal, à 1440 et à 860 px, et quatre pages à la largeur d'un téléphone.
  Aucune image manquante, aucune page plus large que la fenêtre, aucune erreur de console. Chaque nom de la carte ouvre son outil. Six pages de
  Diamond comparées à 0.6.1 : mêmes textes, mêmes pages dans le menu, mêmes cases.
- Le banc d'essai de 0.8.0 : chaque bouton essayé dans Chromium, avec DEMO et dans un Space vide, en Carnet et en Terminal, à 1440 et à 420 px, en français
  et en anglais. Chaque réponse connue refaite par un deuxième calcul. Le fichier du poste, lancé avec Python sous Linux contre un vrai modèle
  ouvert servi par llama.cpp sur un processeur, puis son résultat déposé dans la page.
- Ubuntu 24.04 (la base de Linux Mint 22) avec Python 3.12 et Spyder 5.5.1, par F5, deux fois, avec la version 0.5.0. Le serveur démarre aussi avec
  Python 3.10.

**Pas vérifié** : le fichier du banc d'essai dans Spyder même, sous Windows et macOS, et avec un vrai modèle dans Ollama ou LM Studio (leurs réponses ont été imitées) ; dans un vrai Codespace, ce qui vient après la page de connexion, dont le retour après un arrêt et le compte redemandé
après trois heures ; Microsoft PowerPoint, Word et Excel, Keynote, Google Slides et draw.io ; Firefox et Safari, lecteur d'écran ;
un vrai Linux Mint, Windows et macOS ; installation sur un vrai serveur avec cette version ; charge de plusieurs dizaines de personnes ; liens web de références de l'aide (la plupart n'ont été vus que
dans un résultat de recherche).

## Limites connues

- Banc d'essai : les cas de départ sont publics. Un modèle futur pourra les avoir lus ; les vôtres, non. Trois réponses justes sur trois ne
  promettent presque rien, et la page le dit. Une réponse arrêtée faute de temps n'est pas une erreur, mais elle ne compte pas comme juste : sur un poste lent, augmentez MINUTES.
- Le code d'un modèle est lancé sur votre poste avec des limites de temps, de mémoire et d'écriture sous Linux et macOS. Ce n'est pas une
  prison complète : sous Windows, seule la limite de temps s'applique.
- Un processus reçu ne change pas l'étude : Diamond décrit l'ancienne façon de faire jusqu'à ce qu'une personne la mette à jour.
- Le responsable et l'échéance d'un risque de Diamond ne passent pas dans Forge : les deux listes n'ont pas les mêmes personnes.
- Dans « Comparer les branches », le délai se lit à côté du classement ; il n'y entre pas.
- Deux personnes sur la même fiche : Diamond garde sa propre façon, la dernière enregistrée l'emporte. Un script qui écrit sans dire ce qu'il
  avait lu écrase aussi.
- Un risque qui ne nomme ni étape ni processus est prouvé par toute mesure liée au même essai : rien ne dit de quel endroit il parle.
- Après un import de Budget Lines, le retour par le point de restauration ramène tout le site, pas seulement les Budget Lines. Pour une
  petite erreur, réimportez le classeur d'avant. Seuls les trois derniers points sont gardés.
- La force d'un défi est un jugement. La page compte les faits et leurs sources, elle ne dit pas qu'ils suffisent.
- Dans DEMO, la storyline, les niveaux de compétence et les matrices de Pugh de Diamond sont vides : c'est à vous d'essayer. Une lampe de
  bureau, l'exemple d'origine, se charge en un clic dans un Space sans fonction.
- Certains codes sont uniques sur toute la plateforme (listes et plans de Testing, références de Codex, budgets de Timesheet), comme dans
  DynamiteAgile : un Space qui les porte déjà s'importe sans ce type, et le message le dit.
- Forge et Diamond demandent un ordinateur : sous 760 px de large, un téléphone affiche un renvoi vers les outils qui s'y prêtent. Entre
  760 et 1080 px, comme sur une tablette tenue debout, les pages s'ouvrent, à l'étroit.
- À 1440 px, en français, le tableau de la page « Coûts » de Diamond dépasse la fenêtre de 16 px, comme en 0.4.0. Les fichiers de Diamond
  restent tels quels : rien n'y est changé sans un accord.
- En anglais, quelques fragments d'aide hérités, la page « Exporter » de Diamond, les tests des leçons et le contenu du Space DEMO de
  certains modules restent en français. Dans le PowerPoint anglais, ce que votre équipe a écrit reste dans la langue où elle l'a écrit.
- Une mesure compare deux moyennes. Avec cinq valeurs de chaque côté, elle ne remplace pas une étude statistique. Un travail qui
  revient vingt fois par an demande six mois à cinq valeurs de chaque côté : la page le dit, et ce nombre se change.
- Les prix se tapent à la main, ou reviennent d'une IA qui donne leur page : personne ne les met à jour tout seul.
- Generator classe encore ses documents selon les étapes du développement d'un produit.
- Dans « ↔ IA », l'aperçu nomme les champs comme dans le JSON (`name`, `area`), pas avec leur étiquette française.

## La suite

1. **Des processus prêts pour une certification** (demandé) : fonctions requises, requirements, essais, documentation, temps et audits,
   reliés d'un module à l'autre.
2. **D'autres échafaudages** pour le banc d'essai : les métiers de votre équipe, puis un agent qui enchaîne plusieurs étapes.
3. **La carte de tous les processus, en temps et en argent** (demandé) : heures par an, délai et coût sur une page, avec un « à confirmer » sur
   chaque nombre supposé.
4. **Essai avec une vraie équipe** : un processus, une vague, un avant / après mesuré, une stratégie présentée. C'est lui qui dira ce
   que valent les choix faits ici.
5. **Agents connectés** (API, MCP) par les mêmes routes, avec le même aperçu et les mêmes droits. « Ce qui peut sortir » en serait la
   première barrière.
6. **Cadres prêts à l'emploi** : une petite bibliothèque de `.json` par métier (simulation numérique, software seul, produit
   mécanique et hardware).
7. Vue de lecture de Forge sur téléphone, pour répondre à la satisfaction et suivre une vague.
7. Lien vers DynamiteAgile, seulement s'il est demandé : aujourd'hui les deux sont autonomes.
8. Site web, installateur en une commande.
