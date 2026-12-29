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

## Headframe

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

**Le guide en direct** : chaque page commence par ce qui manque ou cloche (À régler, À faire, À regarder), et « Y aller »
mène à l'endroit. Une valeur calculée dit si elle est estimée ou mesurée.

## Icônes et marques

`python3 tools/make_sketch_assets.py` redessine `static/img/icons.svg`, `icons-term.svg` et `static/img/marks*/` avec une graine
fixe. On modifie ce script, jamais les fichiers produits ; un test refait le dessin et compare.

## Largeurs

La barre du haut se resserre par paliers et tout reste atteignable dès 1080 px (D-F-013). En dessous, c'est la vue téléphone :
Goldmine, Testing, Dynamite et la feuille de temps y marchent ; Headframe demande un ordinateur, comme les autres écrans à
schémas et à tableaux larges.
