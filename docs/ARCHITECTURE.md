# Architecture

Un serveur HTTP Python (`http.server`), une base SQLite, des écrans en JavaScript natif. Rien à installer d'autre que Python
3.10 ou plus récent ; Node ne sert qu'à quelques tests.

```
app_dynamite_framework.py   démarre le serveur (options : --port, --data-dir, --dev-admin…)
lancer_codespace.py         le démarre dans un GitHub Codespace (.devcontainer/, CODESPACE.md, D-F-030)
core/                       le noyau : comptes, Spaces, sauvegardes, recherche, thèmes, mise à jour, Paquet IA
modules/<clé>/              un outil : schéma, routes, crochets du noyau
static/js/<clé>/, static/css/<clé>.css    ses écrans
static/i18n/en_*.json       le dictionnaire français → anglais
deploy/                     service systemd, HTTPS, agent en lecture seule
tests/, tools/              les tests et les scripts
data/                       la base et les sauvegardes (hors du dépôt)
```

## Le noyau et les modules

`core/modules.py` → `MODULE_MANIFEST` déclare chaque outil : sa clé, son nom, son paquet Python, ses scripts et ses styles. Un
module expose ce dont il a besoin, et le noyau appelle ce qu'il trouve :

| Attribut | Sert à |
|---|---|
| `ROUTES` | `(méthode, motif, fonction, droit)` |
| `SCHEMA`, `MIGRATIONS` | tables ; une migration ajoute, elle ne retire jamais |
| `search`, `dashboard`, `change_link`, `bot_summary` | recherche du haut, tableau de bord, « Changements », Bob le mineur |
| `on_project_created`, `ensure_space` | ce qu'un Space neuf reçoit |
| `on_restore`, `TABLES` | sauvegarde, restauration, « Enregistrer sous… » |

Diamond est celui de DynamiteAgile 0.60.147 : ses 167 fichiers n'ont changé que le nom du produit (D-F-032). S'y ajoutent
`static/js/diamond/forge.js`, sa feuille de style, et une ligne qui l'appelle dans `tree.js`, `tree_panel.js`, `structure.js` et
`structure_panel.js`, marquée `F0.6.0 (D-F-037)`. Une correction faite là-bas se reporte donc fichier par fichier, ces quatre lignes à
garder. Ce qui l'entoure est dans le noyau : `core/xref.py` (les codes cités), `core/spacecopy.py`,
`core/datapack.py` et `core/aipack_diamond.py`. Forge et Diamond numérotent chacun leurs éléments : quand les deux ont un R-3,
`[[diamond:R-3]]` ou `[[forge:R-3]]` dit lequel. Sans précision, une page de Diamond parle du sien, et les autres de celui de Forge.

Toute table d'un Space porte `project_id` ou une clé étrangère qui y mène : c'est ce qui donne les droits, la sauvegarde et la
copie. `tests/test_space_roundtrip.py` trouve une table oubliée.

Une écriture qui lit puis écrit dans la même transaction (essai à blanc, import) commence par `db.begin_write(conn)` : deux
personnes qui importent au même moment attendent leur tour au lieu de recevoir une erreur.

**Deux personnes sur la même fiche** (D-F-040). Un formulaire qui modifie passe par `DA.edits` (`static/js/api.js`) : il n'envoie que les
champs changés et, sous `was`, ce qu'ils contenaient à l'ouverture. Le serveur les compare avec `core/edits.py` (`take`, puis `check`) et
répond 409 si un collègue a changé l'un d'eux.

**Le texte en cours n'est jamais perdu** (D-F-055). `static/js/tools/unsaved.js` suit ce qu'une personne tape ; un écran n'a rien à déclarer
tant que son texte est dans un champ.

| Ce que l'écran fait | Ce qu'il appelle |
|---|---|
| Se vider pour se redessiner | `DA.unsaved.renew(zone)` au lieu de `clear(zone)` ; le routeur le fait pour la même adresse |
| Afficher plusieurs champs pareils | `data-keep="ligne-12"` sur chacun, ou sur leur ligne |
| Garder du texte dans le script (éditeur, liste d'articles, fiche de Forge) | `DA.unsaved.hold(clé, zone, { dirty, says, get })`, puis `held(clé)` au dessin suivant |
| Fermer une fiche, en ouvrir une autre | `if (!DA.unsaved.ask(zone)) return;` (les dialogues de `DA.modal` le font seuls) |
| Tout redessiner (langue, préférence) | `if (!DA.unsaved.mayRedraw()) return;` |
| Avoir un champ qui ne s'enregistre pas (recherche, filtre) | `type="search"`, ou `data-unsaved="no"` |

Un texte est enregistré quand le serveur l'a accepté : `api.js` montre chaque écriture à `DA.unsaved.sending`. `signin_over.js` pose la connexion sur la
page quand la session expire ; une autre personne qui se connecte ne voit rien de la première.

**Le mode Source** (`static/js/dynamite/syntax.js`) écrit une page et la relit identique : `tests/js/source_mode.js` le vérifie sur des pages tirées au
hasard. Une forme nouvelle dans l'éditeur entre dans `parse`, dans `serialize` et dans ce test.

**Ce que la traduction du contenu peut montrer.** `core/i18n_private.py` nomme les tables dont les textes restent à une personne ou à
Procédés ; `tests/test_i18n_private.py` échoue quand une table nouvelle n'a pas encore sa place.

## Forge

**Un nom et une clé** (D-F-034). Le module s'appelait Headframe jusqu'à 0.4.0, et sa clé reste `headframe` : dossiers, tables, routes
`/api/headframe`, droits, préférences, sauvegardes, paquets. Ce qu'une personne lit et tape passe par `core/address.py`, et par la même
table dans `static/js/api.js` : l'adresse `#/forge/DEMO/…` et le lien `[[forge:R-3]]`. Une adresse d'avant ouvre la même page. Un texte de
départ gardé en base (fiche d'un module, visite guidée, test de Training) prend le nouveau nom si personne ne l'a modifié ;
`tests/test_forge_name.py` le vérifie.

```
processus (P-1) → étape (E-1) → activité (A-1) → outils (O-1), « avant » et « après »
étape → vague (V-1) ; pilote (PP-1) → critères (K-1) ; gain (G-1) → étape ou pilote ; satisfaction (S-1)
risque (R-1), DFMEA (D-1) → essais de Testing
outil → options (M-1) ; formation (F-1) → étape, outil, topic de Training
mesure de Testing (ME-1) → processus, étape, activité, critère, gain ou option
fonction de Diamond (F2) → processus, étape ou activité ; brique (CB-1) → outil ; risque et ligne du DFMEA → les leurs
défi (CH-1) → faits et questions (Q-1) ; → processus, étapes, pilotes, outils et formations qui y répondent
```

**Le chantier** (D-F-033). `labels.SITE` donne les sept phases, dans l'ordre, et les pages de chacune : relevé de l'existant, plans, budget et
échéancier, sécurité, pièce témoin, travaux, réception. Le menu, le chemin en haut de page, les liens du bas, les colonnes de
Déploiement, l'ordre des diapositives, celui du guide en direct et « Débuter » viennent de cette liste ou s'y comparent dans
`tests/test_headframe_site.py`. Une page nouvelle s'ajoute là, dans sa phase. « Vue d'ensemble » et « Défis » viennent avant la première
phase (`labels.BEFORE`).

**Le lien avec Diamond** (D-F-037) est gardé du côté de Forge, dans `headframe_functions` et trois colonnes : aucune table de Diamond ne
change. `study.py` lit l'arbre de Diamond, `versions.py` prépare la version d'une fonction, la montre, puis l'écrit ou la complète. Une
fonction garde une seule version vivante ; archivée, elle laisse la place. Le niveau qui devient un processus se propose, et se change dans
le dialogue quand l'arbre est celui de toute une entreprise. Une fonction nommée « Hybride · … » partage la version de l'étape qu'elle
améliore, pour ne pas la compter deux fois.

Un code est donné une fois et jamais réutilisé ; un élément archivé garde le sien.

| Fichier de `modules/headframe/` | Rôle |
|---|---|
| `schema.py`, `tables.py`, `labels.py`, `crud.py` | ce qui est gardé, vérifié et nommé |
| `compute.py`, `fmea_ap.py` | les calculs, en fonctions pures |
| `model.py` | tout le modèle d'un Space en une lecture (`GET /api/headframe/p/<id>`) |
| `scaffold.py`, `advice.py`, `advice_ai.py` | l'échafaudage de la vue d'ensemble, le guide en direct, dans l'ordre du chantier |
| `fit.py`, `costs.py`, `reality.py`, `rollout.py` | où l'IA aide, le coût d'une option, estimé / mesuré / prouvé, les sept phases d'une étape |
| `study.py`, `versions.py` | lire l'étude de Diamond ; créer, relier, compléter la version en co-intelligence d'une fonction |
| `branches.py` | les branches côte à côte : gain, argent, délai, effort, essai qui manque |
| `challenges.py` | les défis : force, faits, questions, ce qui y répond et ce que cela vaut |
| `keeps.py` | ce qui peut sortir de l'entreprise à chaque étape, et ce qui le contredit |
| `options.py`, `learn.py` | retenir une option, écrire une leçon et l'ajouter à son plan |
| `deck.py`, `strategy.py`, `pptx.py` | les diapositives en blocs, leur route, le fichier PowerPoint |
| `waves.py`, `proof.py`, `follow.py`, `api.py` | les vagues, les essais liés, le suivi, les écritures |
| `rt*.py` | « ↔ IA » : prompt, lecture, aperçu, import ; `rt_foreign.py` pour un cadre venu d'ailleurs |
| `hooks.py`, `export.py` | les crochets du noyau, les exports CSV |

### Les règles de calcul

- **Heures** : une exécution = somme (avant − cible) des activités dont les deux valeurs sont connues, avec leur compte
  (« 5 activités chiffrées sur 6 »). Aujourd'hui et la cible se comparent sur ces mêmes activités (`compute.both_hours`). Par an = × fréquence.
  Une mesure s'affiche à côté de l'estimation, sans la remplacer en silence.
- **Argent** : les heures ne deviennent de l'argent que si le Space donne un taux horaire. Un gain compte à sa confiance (%) ;
  dans le solde, un montant mesuré remplace l'estimation. Les trois barres estimé, mesuré et prouvé restent séparées, et toutes avant le coût
  des outils (D-F-054). La valeur créée **chez le client** est montrée à part, hors du bilan.
- **Outils** : le coût annuel d'un outil est partagé entre les étapes qui s'en servent dans la cible ; un outil abandonné, ou
  déjà utilisé aujourd'hui, n'ajoute rien. Ce coût est celui de l'option retenue, lu au moment d'afficher (`options.price`) ; sans option
  retenue, celui que la fiche donne. Un outil sans coût est nommé à côté du solde (`tools_unpriced`).
- **Priorité** = valeur ÷ effort. La valeur combine temps (30), argent (40), employés (15) et clients (15), chacun ramené à la
  meilleure étape. Les poids sont un choix maison, visible et modifiable dans « Réglages ». Sans effort, pas de rang. Une **fonction**
  est classée sur sa prochaine vague (`compute.next_wave`) : ses meilleures étapes, parmi celles qu'aucune vague ne tient déjà.
- **Branche** : un processus, avec toutes ses étapes. Gain par an = heures × fois par an ; argent = heures × taux, moins le coût annuel des outils ;
  la mise en place est un investissement, montré à part. Elle est classée comme une fonction, sur ses meilleures étapes, autant
  qu'une vague en prend ; sans effort ni gain connu, elle n'a pas de rang, et la liste dit quoi noter. Une fonction de Diamond sans version y figure aussi, sans chiffre. Le délai se lit à côté. Une
  branche « Innover » est comptée à part. Un outil coûteux attend un projet pilote concluant ou un gain prouvé.
- **Défi** : la force va de 1 à 5, et une personne la juge. Ses chiffres sont ceux de ses réponses, chaque processus compté une fois, dans le
  défi comme au total ; une étape seule compte ses propres heures. Sa réponse est prévue, puis en chantier dès qu'une vague, un pilote ou une
  formation a commencé, puis prouvée quand Testing a conclu un de ses gains. Un fait lu ou vu en
  extrait donne sa page ou sa source ; « dit » et « mesuré » ne voyagent jamais d'une entreprise à l'autre.
- **Vague** : une seule active ; la limite de 3 étapes est un avertissement. On ne termine pas avec un risque élevé sans essai
  réussi, sauf raison écrite de 15 caractères ou plus.
- **Risque** : score = probabilité × impact ; « Élevé » à partir de 10, « Critique » à partir de 15, et les deux demandent un essai. DFMEA : S, O, D de 1 à 10 et Action Priority. Contrôlé = tous
  les essais liés sont réussis.
- **Pilote** : cinq questions ; trois oui ou plus proposent « disruptif ». La personne décide. Disruptif, il a sept règles : une règle est
  tenue quand ses champs sont remplis (`compute.dilemma`). Avec une équipe à part, il n'attend pas les vagues tant qu'il n'est pas terminé.
  Ses retombées attendues s'écrivent en mots ; un montant est un gain relié au pilote, et un coût relié (`labels.COST_KINDS`) se lit sous
  « Mode d'implantation », jamais parmi les retombées (D-F-035).
- **Ce qui peut sortir** : un outil IA envoie les données dehors quand son option retenue le fait ; sans option retenue, quand toutes ses
  options comparées le font. « Où vont les données » le dit ; laissé vide, c'est l'endroit où tourne le modèle. « Rien » a deux raisons :
  les experts le gardent, ou cela appartient au client. Avec un tel outil, les deux bloquent la phase « Plans » ; avec une activité faite
  par l'IA seule, seulement la première.
- **Satisfaction** : baisse d'un point ou plus = avertissement de ralentir ; moins de cinq réponses = rappel sur l'anonymat.
- **Terrain** : cinq réponses de 0 à 2 (répétition, numérique, données, vérifiable, rattrapable), ramenées sur 100 ; rien avant la
  cinquième. Un 0 aux trois dernières donne « À préparer ». 70 et plus : bon terrain ; 40 et plus : avec prudence. **Avantage** =
  valeur relative à la meilleure étape × terrain. Une fonction compte pour ses meilleures étapes, autant qu'une vague en prend, sur
  100 : une étape qui manque compte pour rien, une étape de plus ne la fait monter que si elle est meilleure.
- **Option** : 36 mois de coûts. Abonnement = personnes × prix ; API = demandes × jetons × prix du million ; serveur au mois ou à
  l'heure ; machine achetée, rachetée à la fin de sa vie ; électricité ; heures de mise en place et d'entretien au taux horaire.
  « × 2, × 5, × 10 » ne multiplie que ce qui se paie à l'usage. Un champ manquant donne « — » et son nom. Une option interdite par
  la règle sur les données, ou plus grosse que la mémoire du GPU, ne peut pas être la moins chère.
- **Estimé, mesuré, prouvé** : « prouvé » est lu dans Testing au moment d'afficher, jamais copié. Rouvrir la mesure le retire.
- **Phase d'une étape** : chacune réunit une ou plusieurs vérifications, et elle est faite quand toutes le sont. Chaque état vient d'une
  autre page ; « Sans objet » quand l'étape n'en a pas besoin, jamais quand ses activités restent à décrire. L'étape se trouve à la
  première phase qui reste, une phase bloquée d'abord.

  | Phase | Faite quand |
  |---|---|
  | 1 · Relevé | les activités et leurs heures d'aujourd'hui sont là, et le processus dit combien de fois par an |
  | 2 · Plans | le terrain est noté et permis, rien ne sort qui doit rester, et chaque activité a ses heures, son outil et la vérification humaine de l'IA |
  | 3 · Budget | les nouveaux outils sont retenus ou déjà en service, et l'étape est dans une vague |
  | 4 · Sécurité | au moins un risque est noté, et aucun risque élevé n'attend sa preuve |
  | 5 · Pièce témoin | un projet pilote a décidé d'étendre ; sans IA dans la cible, facultatif |
  | 6 · Travaux | les gens sont formés, et la vague est terminée |
  | 7 · Réception | une mesure conclue dans Testing dit « prouvé » |

### Testing → Mesures

`modules/testing/measures.py` garde une mesure et ses valeurs, une par une. Avant / après compare le **changement** à celui que
Forge promet ; un seul côté compare la valeur à un objectif. La personne conclut quand le nombre demandé est là (cinq de chaque
côté pour des heures) ; conclure « sous la promesse » demande une phrase d'explication. Un risque lié à l'essai d'une mesure suit
son résultat si la mesure parle de son étape ou de son processus (`_about` et `_proves`, `modules/headframe/model.py`, D-F-047) ; sinon sa fiche
nomme la mesure faite ailleurs.

### Testing → Banc d'essai

Les mêmes petits travaux, dont la réponse est connue, donnés à chaque modèle d'IA (D-F-065 à D-F-069).

```
échafaudage → cas (CAS-1), un par étage → essai : une réponse d'un modèle (MOD-1), avec son temps, ses tokens et son verdict
modèle → option de Forge (M-1) : son prix vient de là ; « Porter le résultat » crée ou complète une mesure (ME-1) de cette option
```

| Fichier de `modules/testing/` | Ce qu'il fait |
|---|---|
| `bench_cases.py` | les deux échafaudages de départ ; `tests/test_bench_cases.py` refait chaque réponse par un autre calcul |
| `bench_read.py` | lit une réponse (« 206 250 », « 2,06 × 10⁵ », LaTeX) et la juge. Le même code est copié dans le fichier du poste |
| `bench.py` | compte : état d'un étage, hauteur, risque restant, temps et prix médians |
| `bench_tool.py`, `bench_kit.py` | le fichier autonome `banc_essai_<SPACE>.py`, et sa fabrication avec les questions du Space |
| `bench_api.py` | les routes `/api/testing/bench`, les droits, le journal |

Le serveur n'interroge aucun modèle et ne lance aucun code reçu. À l'import, il rejuge chaque nombre ; seul le résultat d'un essai de code vient du
fichier. Changer la question ou la réponse d'un cas augmente `rev` : les essais d'avant restent, sans compter. Les pictogrammes des étages sont
dessinés par `tools/bench_pictos.py`. Le même fichier déposé deux fois ne compte qu'une fois (`run` et le numéro de l'essai).

### La présentation

`deck.py` rend des blocs (`tiles`, `bars`, `shares`, `table`, `list`, `columns`, `scaffold`…) déjà écrits dans la langue demandée. Une
diapositive sans donnée est nommée avec la page où la remplir ; celle dont l'entreprise n'a pas besoin ne l'est pas.
`static/js/headframe/strategy.js` et `pptx.py` dessinent les mêmes. En anglais, l'écran renvoie les mots qu'il affiche avec la
demande du fichier : le dictionnaire reste à un seul endroit.

Une diapositive trop pleine est dessinée une seconde fois, avec des lettres plus petites (`fitPage` à l'écran, `Sheet.k` dans le
fichier). `scaffold.for_slide` prépare la couverture : passé quatre étages, une travée par fonction au lieu d'une par processus.

### « ↔ IA »

1. `rt_prompt.py` écrit le prompt : les règles, les données choisies en JSON, le format attendu.
2. La personne colle la réponse. `rt.py` la compare au Space : nouveau, modifié, retiré, refusé, identique.
3. Chaque ligne est **essayée à blanc** par la vraie route, puis annulée : une ligne refusée l'est avec la raison de la page.
4. « Appliquer la sélection » : sauvegarde du Space, puis tout ou rien.

Le fichier porte sa provenance (`_framework`). Venu d'un autre Space, il arrive comme nouveau, avec les codes d'ici, sans
mesures, sans satisfaction, et ses doublons de nom sont annoncés. Le client, le taux, le message et la décision (`settings`)
voyagent aussi ; une option arrive « à comparer », jamais retenue (D-F-021).

### La place des agents connectés

`headframe_tools` garde déjà, pour chaque outil, son autonomie (propose / fait et une personne approuve / fait seul) et sa
connexion (`manual`, `api`, `mcp`). Seul `manual` fonctionne. Un connecteur futur passera par les mêmes routes que l'import,
donc par les mêmes droits, le même aperçu et la même sauvegarde.

## Vocabulaire

Les phrases sont en français, les termes techniques restent en anglais dans tous les textes, y compris ceux qu'une IA écrit
(`core/terms.py`). Dans Goldmine et Agile, les codes gardés dans la base ne changent jamais ; les étiquettes sont dans
`modules/agile/vocab.py`. L'import CSV accepte aussi les anciennes étiquettes françaises.

## Vérifier

```bash
python3 tools/run_tests.py
```

`tests/test_repository.py` tient les règles du dépôt : longueur des fichiers, bibliothèque standard, aucune ressource externe,
dictionnaires, liens de la documentation.

**Un texte d'écran se traduit nœud par nœud** (`static/js/tools/i18n_dom.js`) : une phrase connue par nœud, un `#` pour chaque
nombre, et « E-1 · Terrain · Fait » plutôt qu'une phrase collée quand un libellé réunit plusieurs morceaux.
