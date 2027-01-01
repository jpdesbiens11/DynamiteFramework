# Écrans et styles

Mêmes visuels que DynamiteAgile : un carnet d'ingénieur par défaut, un terminal pour qui préfère le sombre.

## Règles

- Couleurs, rayons, ombres : toujours `var(--…)`. Une couleur fixe dans un module casse un thème.
- Composants existants d'abord : `.btn`, `.badge`, `table.data`, `.modal`, `.toast`, `DA.field`, `DA.moduleLayout`.
- `DA.el(tag, attributs, ...enfants)` construit tout ; jamais `innerHTML` avec une donnée du serveur. Pas de style en ligne : la
  CSP le refuse ; une position calculée passe par `node.style`.
- **Aucun texte dans une image** : un `<text>` SVG ne se traduit pas et ne se lit pas. L'échafaudage est un SVG décoratif ; ses
  mots sont du HTML posé par-dessus.
- Focus visible, tout au clavier, `aria-label` sur un bouton à icône seule, info-bulle par `data-tip`.
- `prefers-reduced-motion` coupe les animations.

## Thèmes

| Thème | Sur `<html>` | Fichier |
|---|---|---|
| Carnet (défaut) | `data-theme="atlassian" data-sketch="carnet"` | `sketch.css` |
| Terminal R&D | `data-theme="dark" data-term="on"` | `terminal.css` |
| Clair, Sombre, Atlassian, Contraste élevé, Système | `data-theme="…"` | `themes.css` |

Dans « Sombre » et « Système », la barre du haut est sombre et la page de travail reste blanche : c'est le comportement de
DynamiteAgile. Le seul thème à page sombre est **Terminal**, d'où `html[data-term]` pour toute couleur réservée au fond sombre.

![Le thème Terminal](img/terminal.jpg)

## Forge

Sa couleur est le jaune-vert d'une veste de chantier (`--hl-lime`) ; le bleu glace (`--hl-ice`) est à Diamond, comme dans DynamiteAgile.
Son dessin est une enclume et ses étincelles : l'atelier. L'échafaudage garde le sien, en haut de « Vue d'ensemble » : c'est l'entreprise
qu'on rénove, et la seule des deux images qui montre des données (D-F-006, D-F-034).

**Le chantier** (D-F-033) se lit partout dans le même ordre : sept phases, numérotées de 1 à 7.

- Le menu de gauche a un groupe par phase, avec son pictogramme ; « Vue d'ensemble » et « Défis » sont au-dessus. « Étude dans Diamond ↗ » ouvre la première ; la flèche dit
  qu'on change d'outil.
- En haut d'une page, le chemin nomme sa phase. En bas, « Précédent » et « Suivant » suivent le chantier, d'une phase à l'autre.
- « Vue d'ensemble » et « Déploiement » montrent les sept phases sur une ligne, avec le nombre d'étapes qui ont fini chacune ; en étroit,
  l'une sous l'autre.
- On dit **phase** pour le chantier, jamais « étape » : une étape est un morceau de processus (`E-4`).
- La page ouverte reste en vue dans le menu, même quand on y arrive par un lien (`DA.showPage`).

**Forge se dessine d'abord** (D-F-038). Une page de Forge se comprend fatigué, sans la lire en entier :

- Un dessin dit l'idée, un mot la nomme, un chiffre la mesure. Jamais une grille de cartes de texte.
- Une valeur d'une liste (`labels.py`) a son pictogramme, toujours le même d'une page à l'autre : `H.sign(clé, mot)`, `H.picto(clé, taille)`.
- Le détail se déplie (`▸`). Ce qui demande une décision reste ouvert ; passé douze étapes, le reste se replie.
- Les mots restent en HTML à côté du dessin, pour se traduire et se lire au clavier.

| Dessin partagé (`static/js/headframe/draw.js`) | Ce qu'il dit |
|---|---|
| Boule | une réponse à trois niveaux : vide, à moitié, pleine |
| Briques | des heures : le mur d'aujourd'hui, et celles que la cible enlève |
| Jauge | où en est un chiffre, entre aujourd'hui et la cible |
| Escalier | des vagues, du sol vers le haut ; trois marches disent jusqu'où un outil va seul |
| Clôture | une équipe à part |
| Couloirs | qui agit, une ligne par acteur |
| Écusson | la protection contre un risque : aucune, à faire, ratée, réussie |
| Tampon | estimé, mesuré, prouvé |
| Visage | une note de satisfaction : content dès 7, entre les deux dès 5, mécontent en dessous. Ces seuils sont un choix maison |
| Manche à air | la force d'un défi, de la légère brise (elle pend) à la tempête (elle est raide) |
| Pastille | un fait : pleine, à moitié ou vide selon ce qu'on en sait |

**Qui agit** a quatre couleurs, choisies pour rester distinctes avec un daltonisme et vérifiées sur leur fond (D-F-010).
Elles accompagnent toujours un mot :

| | Humain | Humain + IA | IA | Automatisé |
|---|---|---|---|---|
| Page claire | `#257de0` | `#f47230` | `#00b894` | `#f2a600` |
| Terminal | `#338ced` | `#e76624` | `#00a888` | `#d28e05` |

**L'échafaudage** (`static/js/tools/scaffold.js`, `static/css/scaffold.css`) : au centre, ce qu'on construit pour le client ;
autour, un étage par processus. Le trait dit l'état, avec son mot dans la légende :

| État | Dessin |
|---|---|
| En place | montants et plancher pleins |
| En cours | plancher de la couleur du module |
| Prévu | traits pleins fins |
| À venir | pointillés |

Sur une diapositive, quatre étages au plus : au-delà, une travée par fonction de l'entreprise.

**Le guide en direct** : chaque page commence par ce qui manque ou cloche (À régler, À faire, À regarder), et « Y aller »
mène à l'endroit. Une valeur calculée dit si elle est estimée, mesurée ou prouvée.

**Les options comparées** (« Modèles et coûts ») ont leurs quatre couleurs, dans un ordre fixe, vérifiées comme les précédentes ; le
nom est écrit au bout de la ligne. Au-delà de quatre, une option est grise :

| | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Page claire | `#257de0` | `#f47230` | `#00b894` | `#a02f9e` |
| Terminal | `#338ced` | `#e76624` | `#00a888` | `#b83aa8` |

**Deux voies** : ce qui existe est un escalier, une marche par vague, la première au sol. Une équipe à part est derrière une **clôture** :
un trait tireté de la couleur d'avertissement, le même dans « Priorités et vagues », à l'écran, sur papier et dans le PowerPoint. Une règle
du livre porte « ✓ » quand elle est tenue, « ○ » et « à faire » sinon.

**L'état d'une phase** (« Déploiement ») se lit sans la couleur : ✓ fait, … en cours, ○ à faire, ✕ bloqué, – sans objet. Celle où se
trouve l'étape est encadrée.

**Les diapositives** (« Stratégie ») sont en 16:9. À l'écran, elles suivent le thème ; sur papier et dans le PowerPoint, leur fond est
toujours blanc. Une question par diapositive, six lignes par tableau au plus, un chiffre et son sens côte à côte. Trop pleine, elle
rapetisse ses lettres ; elle ne déborde pas.

**La carte** (« Où l'IA aide ») montre un repère par endroit. `E-2 +3` dit que quatre étapes sont notées pareil ; un clic les nomme.

![Où l'IA aide : les fonctions classées, la carte valeur × terrain](img/ou_ia_aide.jpg)

## Icônes et marques

Le même objet a deux formes (D-F-050). L'enclume de Forge est une icône au trait dans la barre du haut et une maquette dans son menu.

| Ce que la personne fait | Forme | Exemples |
|---|---|---|
| Elle clique | Petite icône au trait, teintée de la couleur de l'outil | barre du haut, menus, boutons, cases à cocher |
| Elle regarde | Maquette en volume, sur sa parcelle | connexion, Accueil, haut du menu, chiffres du Dashboard, page vide |

Tout est du code : `python3 tools/make_sketch_assets.py` redessine `static/img/`, toujours au même résultat. On modifie le générateur, jamais les
fichiers produits ; un test refait le dessin et compare.

| Pour changer | Fichier |
|---|---|
| le tracé d'une icône | `tools/visual_icons.py` |
| la couleur des icônes et les cases à cocher | `tools/visual_flat.py` |
| la maquette d'un outil, le dessin d'une page vide | `tools/visual_models.py` |
| l'échafaudage et la carte de l'Accueil | `tools/visual_site.py` |
| la taille et la place à l'écran | `static/css/visual.css` |

- **Dans un écran** : `DA.icon("timesheet")` pour une icône, `DA.markImg("timesheet", classe)` pour une maquette, `DA.picture("hero", …)` pour une
  illustration. Les trois suivent le thème.
- **Une page nouvelle d'un menu** reçoit son icône dans `PAGE_ICONS` (`static/js/tools/sketch.js`). Celles de
  Diamond y sont aussi, et non dans ses fichiers (D-F-051).
- **La carte de l'Accueil** ne contient aucun mot. Les noms sont des liens posés dessus (`static/js/tools/sitemap.js`) : ils se traduisent et
  s'atteignent au clavier. Si une parcelle bouge, `tests/test_visual.py` demande de déplacer son nom.

Les 93 pictogrammes de Forge viennent de `tools/forge_pictos.py`, dessinés par le même script dans `static/img/forge.svg` et
`forge-term.svg`. `tests/test_forge_pictos.py` vérifie que chaque valeur des listes a le sien.

## Largeurs

La barre du haut se resserre par paliers et tout reste atteignable dès 1080 px (D-F-013). Au dernier palier (`tabs-icons`), même
l'onglet ouvert n'a plus que son icône, et son nom s'affiche au survol. En dessous de 1080 px, le menu de gauche passe au-dessus de la
page. En dessous de 760 px, c'est la vue téléphone : Goldmine, Testing, Dynamite et la feuille de temps y marchent ; Forge et Diamond
demandent un ordinateur, comme les autres écrans à schémas et à tableaux larges.
