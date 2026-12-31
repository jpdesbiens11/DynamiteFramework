# Décisions

Les choix de ce dépôt, numérotés **D-F-nnn**. Les numéros D-A, D-B et D-O qu'on lit dans des commentaires viennent du journal
de [DynamiteAgile](https://github.com/jpdesbiens11/Dynamite-Agile), dont le noyau est repris. Ce qui a été demandé est dans
[VISION.md](VISION.md).

| N° | Décision | Pourquoi |
|---|---|---|
| D-F-001 | Dépôt officiel `jpdesbiens11/DynamiteFramework`, **autonome** : le noyau de DynamiteAgile est copié, pas lié | Demandé à l'entrevue. Les deux produits évoluent chacun à leur rythme ; une correction du noyau se reporte à la main |
| D-F-002 | Le nouveau module s'appelle **Headframe** (chevalement) et occupe le premier onglet | La structure au-dessus de la mine : le niveau au-dessus des autres outils |
| D-F-003 | Diamond (briques, pièces, coûts d'un produit) n'est pas repris | Il décrit un produit ; ici, l'objet est le processus. Son DFMEA et ses règles de risque sont réécrits pour un processus |
| D-F-004 | L'IA est **externe** : prompt copié, réponse importée après aperçu, avec le moteur « ↔ IA » de DynamiteAgile. L'autonomie et la connexion d'un agent sont déjà gardées avec l'outil, rien ne se connecte | Demandé : « externe d'abord, agents ensuite ». Aucune donnée ne sort sans un geste d'une personne |
| D-F-005 | Testing reçoit le sujet « Processus » (`TST-PRO-nn`), et un risque se lie à des essais | Demandé : des essais pour vérifier que les risques sont contrôlés |
| D-F-006 | La vue d'ensemble dessine un **échafaudage** : les processus autour, ce qu'on construit pour le client au centre | Demandé. L'image dit l'état réel : elle est calculée, pas décorative |
| D-F-007 | Une **seule vague active**, limite conseillée de 3 étapes, priorité = valeur ÷ effort | Demandé : par priorité selon les gains, pas tout en même temps. Le principe est celui de WSJF ; les poids 30 / 40 / 15 / 15 sont un choix maison, modifiable |
| D-F-008 | La mise à jour en ligne est désactivée tant que `release_site` est vide | Aucun site ne publie encore les versions de ce projet, et celles de DynamiteAgile écraseraient le code |
| D-F-009 | Un repère [new] d'ici commence par `F` (`F0.1.0-…`) | Ne pas confondre avec les repères venus du noyau |
| D-F-010 | Quatre couleurs pour « qui agit », vérifiées pour le daltonisme et le contraste, toujours avec un mot. La série sombre sert au thème Terminal seulement | Seul Terminal a une page de travail sombre |
| D-F-011 | Un cadre venu d'un autre Space arrive comme **nouveau**, sans ses mesures ni sa satisfaction ; un nom déjà présent est annoncé | Un cadre est une façon de travailler, pas les résultats de quelqu'un d'autre. Il n'écrase jamais rien |
| D-F-012 | Codes de temps T-01 à T-06 pour le travail d'une transformation | Le temps mesuré remplace l'estimation dans Avant / après |
| D-F-013 | La barre du haut se resserre par paliers ; vue téléphone sous 1080 px | Un onglet de plus que DynamiteAgile : à 1100 px, des onglets étaient cachés |
| D-F-014 | Un risque « Élevé » (score 10 et plus) demande un essai réussi, comme un « Critique » (15 et plus) et une Action Priority « Haute » | Le mot à l'écran et la règle disent la même chose |
| D-F-015 | Un essai à blanc ou un import prend le verrou d'écriture dès le début (`db.begin_write`) | Vu dans le navigateur : deux aperçus au même moment, et le second refusait toutes ses lignes |
| D-F-016 | **Où l'IA aide** : avantage = valeur de l'étape × terrain. Le terrain se note en cinq réponses ; un « non » aux données, à la vérification ou au rattrapage arrête tout. Rien ne s'affiche avant les cinq réponses | Demandé : trouver dans quelle section de l'entreprise l'IA est la plus avantageuse. Une étape riche sur un mauvais terrain attend, et un score sans réponse serait inventé |
| D-F-017 | Une **option** = un modèle, l'endroit où il tourne et son prix. Coût sur trois ans, travail des gens compris. Un prix se tape avec sa page et sa date, à revoir après 90 jours ; la plateforme n'en fournit aucun | Demandé : choisir outils, modèles et infrastructure selon l'argent. Un prix écrit dans le code serait faux en quelques mois. Un coût à qui il manque un champ est inconnu, jamais zéro |
| D-F-018 | Une **formation** vise un geste, pour une étape. Sa leçon et son test sont un topic de Training qui appartient au Space. Headframe montre combien de personnes ont réussi, jamais qui, et cache le nombre sous trois | Demandé : aider les gens à se former. Un plan de formation reste entre une personne et son gestionnaire |
| D-F-019 | **Estimé, mesuré, prouvé** : trois mots qui ne se mélangent pas. « Prouvé » vient seulement de Testing → Mesures, avant et après, quand une personne a conclu ; rouvrir la mesure retire la preuve. **Déploiement** calcule sept portes par étape et ne coche rien | Demandé : gérer les preuves de concept et le déploiement, et mesurer les gains réels dans Testing |
| D-F-020 | **Stratégie** : les diapositives sont calculées avec les données du Space ; l'écran et le fichier `.pptx` dessinent les mêmes blocs. Deux textes se tapent, le message et la décision demandée. Une diapositive sans donnée ne s'affiche pas | Demandé : présenter la stratégie aux dirigeants. Le chiffre montré à la direction est celui de l'outil. Le fichier est écrit avec la bibliothèque standard ; ses tableaux se modifient |
| D-F-021 | Un import ne décide jamais : retenir une option, démarrer ou terminer une vague et conclure une mesure se font à l'écran, par une personne | Une IA propose les options et leurs prix ; l'argent et la preuve restent à quelqu'un |
| D-F-022 | Un chiffre que personne n'a donné reste **inconnu** : « — », « à mesurer », « à chiffrer », jamais 0. Une somme ne compte que ce qui est connu et dit ce qui manque ; des options au même coût sont nommées ensemble | Vu sur le premier processus réel : un gain sans montant comptait pour 0 $, et des outils gratuits donnaient un bilan de 0 $. À une direction, 0 et « on ne sait pas » ne disent pas la même chose |
| D-F-023 | **Stratégie** compare les étapes quand il n'y a qu'une fonction, et donne une diapositive par outil dès qu'il y a plus de six options | Une seule barre ne compare rien, et dix options pour plusieurs outils sur un tableau ne se lisent pas |
| D-F-024 | Une **fonction** est jugée sur ses meilleures étapes, autant qu'une vague en prend. « Où l'IA aide » donne son avantage sur 100 ; « Priorités et vagues » divise la valeur de sa prochaine vague par son effort, sans les étapes qu'une vague tient déjà | Vu en décrivant une entreprise entière : une somme mettait en tête la fonction décrite avec le plus d'étapes. Décrire plus finement ne doit rien faire gagner, et une étape déjà placée ne doit pas choisir la fonction suivante |
| D-F-025 | Une diapositive **tient sur sa page**, à l'écran, à l'impression et dans le fichier : trop pleine, ses lettres rapetissent. Passé quatre étages, l'échafaudage de la couverture montre une travée par fonction. Sur la carte, les étapes notées pareil partagent un repère, qui les nomme au clic | Avec toutes les fonctions, des diapositives débordaient, l'impression coupait en deux, la couverture du PowerPoint taisait des fonctions et les repères se cachaient |
| D-F-026 | Une étape **sans activité décrite** n'est jamais « Sans objet » : ses portes Outil, Preuve de concept et Formation disent « Activités à décrire » | Suite de D-F-022. Ne pas savoir ce qui change n'est pas savoir que rien ne change ; la direction lisait ces portes comme réglées |
| D-F-027 | **Deux voies en même temps** : les vagues améliorent ce qui existe, une à la fois ; un pilote disruptif confié à une équipe à part n'attend pas les vagues. Il dit son rythme, ce qu'il emprunte à l'entreprise, ce qu'il ne suit pas, et ses **clôtures** : ce que même lui ne fait pas. Sept règles se cochent toutes seules quand leurs champs sont remplis | Demandé : « il faut appliquer le modèle The Innovator's Dilemma ». Une étape à la fois pour les produits en service, toute vitesse pour l'équipe qui bâtit la suite. Les clôtures sont un ajout maison : la vitesse ne doit coûter ni l'expertise, ni les données d'un client |
| D-F-028 | **Ce qui peut sortir** se décide étape par étape : rien parce que les experts le gardent, rien parce que cela appartient au client, des morceaux, ou ce que permet la règle de l'outil. « Rien » avec un outil qui envoie les données dehors, ou avec une IA qui ferait seule ce que les experts gardent, bloque la porte « Outil ». Un morceau se juge à **ce qu'il révèle**, pas à sa taille, et avec tous ceux du même fournisseur ; l'essai `TST-PRO-14` le vérifie | Demandé : scinder le travail pour que chaque morceau ne serve à rien seul. Essayé sur un code inventé : trois morceaux de routine n'ont rien livré, cinq lignes du cœur ont redonné toute l'équation, et six morceaux réunis, toute la méthode |
| D-F-029 | Un essai nouveau du catalogue arrive dans chaque Space qui a déjà sa Test Base ; un test de Training que personne n'a modifié reçoit sa nouvelle version. Un texte modifié, vidé ou mis de côté par quelqu'un reste comme il est | Le guide nomme `TST-PRO-14` : un Space créé avant ne l'aurait jamais eu |

## Choix de calcul à confirmer avec l'usage

- Les poids de la priorité, le seuil de trois « oui » pour proposer « disruptif » et la baisse d'un point de satisfaction qui
  déclenche l'avertissement sont des choix maison. Ils sont écrits à l'écran à côté du résultat.
- Deux voies : les six premières règles résument *The Innovator's Dilemma*, connu ici par des extraits et des articles qui en
  parlent, pas par le livre lui-même. Une règle « tenue » veut dire que son champ est rempli, pas que l'équipe la respecte.
- Ce qui peut sortir : les trois conditions d'un morceau sont un choix maison. L'essai cité à D-F-028 est petit : un code inventé,
  trois lecteurs, une fois chacun. Il ne remplace pas `TST-PRO-14` sur votre propre code.
- Où l'IA aide : les cinq questions résument les critères de Brynjolfsson et Mitchell (*Science*, 2017), connus ici par des
  extraits et non par l'article lui-même. Les limites 40 et 70, et la règle « script ou agent, une personne approuve » quand le
  travail se répète, se vérifie et se rattrape, sont des choix maison. Juger une fonction sur la taille d'une vague aussi : changer
  cette limite change son avantage.
- Mesures : cinq valeurs de chaque côté, et 70 % du changement promis pour dire « prouvé ». Ce sont des moyennes simples, pas un
  test statistique ; l'écran le dit quand les deux séries se chevauchent.
- Options : trois ans de coûts et 90 jours avant de revoir un prix. L'argent n'est ni actualisé, ni amorti, ni taxé.
- La table Action Priority suit celle de DynamiteAgile, écrite d'après le *AIAG & VDA FMEA Handbook* (2019) ; à comparer à
  votre exemplaire avant une revue officielle.
