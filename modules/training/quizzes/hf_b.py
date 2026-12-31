"""Default quizzes of the Headframe topics, second part (0.2.0, D-F-016 to D-F-020). Answers in the screens' own texts and in the Help."""

HF_04_V1 = """# Quiz : Où l'IA aide, modèles et infrastructures
pass: 80
## Une étape vaut beaucoup, mais personne ne peut vérifier le résultat de l'IA. Que dit Headframe ?
- [ ] Commencer par elle, puisqu'elle vaut le plus
- [x] À préparer d'abord : il faut un moyen de vérifier
- [ ] La confier à un agent autonome
> Un « non » aux données, à la vérification ou au rattrapage arrête tout, quel que soit le score.
## L'avantage de l'IA pour une étape, c'est…
- [x] Sa valeur multipliée par la qualité du terrain
- [ ] Le nombre d'heures qu'elle prend aujourd'hui
- [ ] La puissance du modèle choisi
> Une étape riche sur un mauvais terrain attend ; un terrain parfait pour un petit gain aussi.
## Trois questions sur cinq ont une réponse. Quel est le score du terrain ?
- [ ] La moyenne des trois
- [x] Aucun : rien n'est dit avant les cinq réponses
- [ ] 60 %
## Un travail se répète, se vérifie tout de suite et pardonne l'erreur. Quelle forme est proposée ?
- [x] Un script ou un agent, et une personne approuve
- [ ] Une personne seule
- [ ] Un assistant, sans contrôle
## Où un modèle peut-il tourner ?
- [ ] Seulement chez son fournisseur
- [x] Par le web, à l'usage par une API, sur un serveur, sur un GPU acheté ou loué
- [ ] Seulement sur un GPU
## Qui écrit les prix dans « Modèles et coûts » ?
- [ ] La plateforme, à jour chaque nuit
- [x] Vous, avec la page du fournisseur et la date
- [ ] Le fournisseur
> Un prix a plus de 90 jours ? La page demande de le revérifier.
## Un modèle ouvert sur votre GPU ne coûte rien par demande. Que faut-il encore compter ?
- [x] La machine, l'électricité, et les heures de mise en place et d'entretien
- [ ] Rien d'autre
- [ ] Le prix des jetons
## Le bouton « × 5 » sert à voir…
- [ ] Cinq modèles à la fois
- [x] Ce que devient chaque coût si l'usage est cinq fois plus grand
- [ ] Le coût après cinq ans
> Seul ce qui se paie à l'usage change : c'est là que la moins chère peut changer.
## Vos données de client ne doivent pas sortir. Quelle option reste permise ?
- [ ] Un compte web gratuit
- [ ] Une API, si elle est rapide
- [x] Un modèle dans l'entreprise, ou un service que la direction et le client ont accepté
## Quelle mesure dit si un modèle convient à votre travail ?
- [ ] Sa place dans un classement public
- [x] Ses bonnes réponses sur vos cas, dont vous connaissez la solution
- [ ] Le nombre de ses paramètres
> Un classement public ne dit rien de vos solveurs, de vos rapports ou de vos clients.
"""

HF_04 = HF_04_V1 + """## Qu'est-ce qui protège l'expertise quand un morceau de travail sort de l'entreprise ?
- [ ] Sa petite taille
- [x] Ce qu'il ne contient pas : ni équation, ni plan d'ensemble, ni client
- [ ] Des noms de fichiers neutres
> Cinq lignes peuvent donner une équation : un morceau se juge à ce qu'il révèle.
## Dix morceaux sont partis chez le même fournisseur. Comment les juger ?
- [ ] Un par un, au moment de l'envoi
- [x] Ensemble : remis en place, ils peuvent livrer la méthode
- [ ] Au nombre de lignes
> L'essai TST-PRO-14 le vérifie : on les remet ensemble, et quelqu'un cherche la méthode.
"""

HF_05 = """# Quiz : Prouver un gain, présenter la stratégie
pass: 80
## Que veut dire « prouvé » ?
- [ ] Estimé par une personne d'expérience
- [ ] Noté une fois dans Headframe
- [x] Mesuré avant et après dans Testing, puis conclu par une personne
## Quand faut-il mesurer « avant » ?
- [x] Avant de changer l'étape
- [ ] Pendant le déploiement
- [ ] Quand la direction le demande
> C'est la seule mesure qu'on ne peut pas reprendre plus tard.
## Pourquoi cinq mesures de chaque côté ?
- [ ] C'est exigé par une norme
- [x] Pour que le hasard d'un seul jour pèse moins
- [ ] Pour remplir le graphique
> Cinq est un choix maison : vous pouvez le changer dans les réglages de la mesure.
## L'étape promettait 40 h de moins, elle en gagne 10. La mesure…
- [ ] Est prouvée : c'est mieux qu'avant
- [x] Est sous la promesse : on le dit, et on cherche pourquoi
- [ ] S'efface
## Une phase du chantier est faite quand…
- [ ] Le responsable la coche
- [x] Ses pages le montrent
- [ ] La date est passée
## Quelle phase vient juste avant les travaux ?
- [x] La pièce témoin : un projet pilote, avec ses critères écrits d'avance
- [ ] Le relevé de l'existant, avec les heures d'aujourd'hui
- [ ] La réception, avec la mesure « après »
> On juge une seule pièce avant de refaire les autres.
## Une leçon ajoutée à une formation de Headframe se lit et se teste…
- [ ] Par courriel
- [x] Dans Training, avec un test corrigé par le serveur
- [ ] Dans un document Word
## Moins de trois personnes ont commencé une leçon. Headframe…
- [ ] Affiche leurs noms
- [x] Cache leur nombre
- [ ] Bloque la vague
> On compte pour organiser la formation, jamais pour surveiller une personne.
## Une diapositive de la Stratégie n'apparaît pas. Pourquoi ?
- [x] Il lui manque des données, et la page dit lesquelles
- [ ] Elle est réservée aux administrateurs
- [ ] Il faut la dessiner dans PowerPoint
## Que doit écrire une personne pour la présentation ?
- [ ] Toutes les diapositives
- [x] Le message, à qui l'on parle et la décision demandée
- [ ] Les chiffres
> Les chiffres viennent du Space : ils restent les mêmes sur la page, à l'écran et dans le fichier.
"""

# the test of 0.2.0 to 0.3.2, when the rollout counted gates: catalog.UPGRADES replaces it where nobody changed it (0.4.0, D-F-033)
HF_05_V1 = HF_05.replace("""## Une phase du chantier est faite quand…
- [ ] Le responsable la coche
- [x] Ses pages le montrent
- [ ] La date est passée
## Quelle phase vient juste avant les travaux ?
- [x] La pièce témoin : un projet pilote, avec ses critères écrits d'avance
- [ ] Le relevé de l'existant, avec les heures d'aujourd'hui
- [ ] La réception, avec la mesure « après »
> On juge une seule pièce avant de refaire les autres.
""", """## Une porte du déploiement s'ouvre quand…
- [ ] Le responsable la coche
- [x] La page qu'elle concerne le montre
- [ ] La date est passée
## Quelle porte vient avant le déploiement à toute l'équipe ?
- [x] La preuve de concept, avec ses critères écrits d'avance
- [ ] La présentation à la direction
- [ ] La mesure « après »
""")
