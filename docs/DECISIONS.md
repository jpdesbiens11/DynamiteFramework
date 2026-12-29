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

## Choix de calcul à confirmer avec l'usage

- Les poids de la priorité, le seuil de trois « oui » pour proposer « disruptif » et la baisse d'un point de satisfaction qui
  déclenche l'avertissement sont des choix maison. Ils sont écrits à l'écran à côté du résultat.
- La table Action Priority suit celle de DynamiteAgile, écrite d'après le *AIAG & VDA FMEA Handbook* (2019) ; à comparer à
  votre exemplaire avant une revue officielle.
