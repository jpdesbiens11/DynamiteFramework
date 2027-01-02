/* Help - FAQ (D-B-024): what is not intuitive and everyone should know,
   above all the round trip of data with Excel / CSV and how an AI agent (LLM)
   can prepare that data quickly. Same block format as content_path.js. */
(function () {
  "use strict";

  const HELP = (DA.help = DA.help || {});

  HELP.faq = [
    { q: "Peut-on sortir les données, les travailler ailleurs, puis les remettre ? (le va-et-vient)",
      blocks: [
        ["p", "Oui, c'est voulu : la base reste la référence, mais on peut **exporter → modifier dans Excel → réimporter**. Règle d'or : partez toujours d'un export récent."],
        ["table", ["Données", "Où", "Sortir", "Rentrer"], [
          ["Tickets", "Agile → Import / Export", "CSV", "CSV (création, mise à jour, inchangé)"],
          ["Processus, risques, gains…", "Forge → ↔ IA", "JSON pour un assistant, CSV par page", "JSON (aperçu, puis appliquer)"],
          ["Fonctions, briques, DFMEA, plans de contrôle…", "Diamond → ↔ IA, Exporter", "JSON pour un assistant, CSV, Excel, Word, PDF", "JSON ou CSV (aperçu, puis appliquer)"],
          ["Questions / réponses client", "Agile → Import / Export", "CSV", "CSV (ajout de réponses seulement)"],
          ["Requirements", "Goldmine → Import / Export", "CSV", "CSV (une spec entière d'un coup ; colonne « test_ref » = Test Procedure)"],
          ["Tests", "Testing", "CSV ou Word .docx (sélection filtrée)", "CSV (aperçu, puis appliquer)"],
          ["Spécification de requirements", "Goldmine → Exporter en Word", "Word .docx (gabarit de l'outil)", "—"],
          ["Plan", "Exploration → Import / Export", "Excel .xlsx ou CSV", "Excel .xlsx ou CSV (plan complet)"],
          ["Changements (PR, ECN)", "Agile → Import / Export", "CSV", "—"],
          ["Références de documents", "Tools → Generator → Registre", "CSV", "—"],
          ["Heures", "Timesheet → Export Excel (admin)", "Excel .xlsx", "—"],
          ["Comptes et droits", "Admin → Règles d'accès", "Texte", "Texte (vérifié à blanc)"],
          ["Observations Audit", "Liste Audit (barre du haut)", "CSV", "—"],
          ["Pages", "Dynamite", "PDF / Word (droit d'export), ou copier le texte", "« Importer d'une IA » (Markdown, HTML, texte)"],
          ["Test Plans fournisseur", "Testing → Test Plans", "Word .docx (gabarit de l'outil)", "PDF des résultats"],
          ["Code du site (sans données)", "Admin → Update et sauvegardes → Framework", "Zip pour Claude", "Zip vérifié puis appliqué"]]],
        ["list", [
          "Un import est **vérifié avant d'écrire** : chaque ligne refusée est nommée avec son numéro de ligne Excel et le correctif ; rien n'est écrit pour elle.",
          "Réimporter le même fichier ne change rien (lignes « inchangée »).",
          "Si quelqu'un a modifié un ticket entre votre export et votre import, la ligne est refusée en nommant les champs en conflit : réexportez."]]] },

    { q: "Comment un agent IA (LLM) peut-il m'aider à remplir la plateforme rapidement ?",
      blocks: [
        ["p", "L'IA prépare, **vous vérifiez et vous importez**. Elle ne se connecte jamais à la plateforme."],
        ["steps", [
          "Exportez le fichier de départ (gabarit de requirements, plan Exploration, tickets…).",
          "Donnez-le à l'agent avec une consigne claire. Exploration fournit une consigne prête à copier ; le classeur Excel a une feuille « Lisez-moi » écrite aussi pour les agents IA.",
          "Relisez le résultat, puis importez-le : la vérification à blanc signale ce que l'IA a mal rempli.",
          "Pour une page : demandez un texte en Markdown, copiez-le avec le bouton « Copier » de l'agent, puis Dynamite → « ✨ Importer d'une IA »."]],
        ["warn", "Données contrôlées ou confidentielles (défense, client, export contrôlé) : utilisez **seulement un outil IA approuvé par votre établissement ou votre client**. Ne collez jamais ces données dans un agent IA public."]] },

    { q: "Pourquoi mon requirement ne s'enregistre pas (« Test Procedure » obligatoire) ?",
      blocks: [
        ["p", "Chaque requirement doit nommer au moins un test de la base **Testing** qui la vérifie : c'est ce qui garantit qu'aucune requirement n'arrive en campagne de tests sans moyen de preuve. Choisissez-le dans « Test Procedure » (liste par sujet). Une inspection, une analyse ou une démonstration a aussi sa fiche (sujet « Vérification sans test », TST-VER-…). Pour un need particulier, un « Custom Test » (TST-CUS-…), ou demandez à l'équipe de tests d'en créer un. Un requirement enregistrée avant cette règle apparaît dans « À compléter » (sans Test Procedure) et doit recevoir son test à sa prochaine modification. Un besoin n'a pas de test."]] },

    { q: "Il manque un équipement, un lieu ou une fonction dans la liste : que faire ?",
      blocks: [["p", "Les listes sont centrales pour éviter les variantes (« pot vibrant », « shaker », « table vib »…). Demandez l'ajout à un Admin du Space DEMO (la bibliothèque de référence) : Testing → Listes → « + Ajouter » (code court et stable, ex. EQ-HALT). Une entrée remplacée se désactive : elle reste sur les tests qui l'ont, mais n'est plus proposée. Les fonctions sont aussi publiées dans la page « Product Function Structure (F-XX) » de la Base de connaissances (BDC)."]] },

    { q: "Pourquoi je ne peux pas modifier ce ticket ?",
      blocks: [["p", "Un ticket se modifie par **son responsable** (l'assigné) ou un administrateur. Vous pouvez le commenter ; s'il n'a pas de responsable, « Prendre le ticket ». Pour le confier à quelqu'un d'autre, le responsable change l'assigné."]] },

    { q: "Pourquoi ma semaine ne se soumet pas ?",
      blocks: [["p", "Au moins une plage n'a pas de description (bordure rouge), ou la semaine est vide. Écrivez une courte description pour chaque plage. Une semaine approuvée est verrouillée : demandez à un administrateur de la rouvrir."]] },

    { q: "Où retrouver les observations Audit envoyées, et qui les traite ?",
      blocks: [["p", "Bouton **Liste Audit**, à gauche d'Audit dans la barre du haut (le chiffre = observations ouvertes). Tout le monde les lit ; "
        + "les administrateurs les planifient dans une révision, nomment un responsable et répondent. La vue « Plan de révisions » montre ce qui est prévu pour chaque version."]] },

    { q: "Le bouton Audit ne capture pas la page : pourquoi ?",
      blocks: [["p", "Le navigateur n'autorise la capture automatique qu'en HTTPS (ou sur le poste lui-même). Sinon, prenez la capture vous-même (Win+Maj+S), cliquez dans la zone de la fenêtre Audit et collez (Ctrl+V), ou glissez un fichier image."]] },

    { q: "Pourquoi le numéro Generator ne correspond pas à l'heure de ma montre ?",
      blocks: [["p", "Le numéro est la date-heure série Excel en **UTC** (comme l'outil d'origine) : en été, la partie « date » change à 20 h, heure de Montréal. C'est le serveur qui donne le numéro final au moment de la réservation, unique sur toute la plateforme."]] },

    { q: "La recherche ne trouve pas mon texte.",
      blocks: [["list", [
        "Tous les mots doivent apparaître : essayez moins de mots, ou un mot plus court (2 lettres minimum).",
        "Elle cherche dans tous vos Spaces : pages et commentaires, tickets et commentaires, requirements, needs, PR / ECN, questions client, tâches, idées, analyses, références, personnes, Audit. Les feuilles de temps (privées) ne sont pas couvertes.",
        "« Recherche avancée » : choisissez les Spaces et les types de résultats, titres seulement, dates, éléments ouverts seulement ; \"phrase exacte\" et -mot pour exclure.",
        "Les accents et majuscules sont ignorés : « etancheite » trouve « Étanchéité »."]]] },

    { q: "Quelle est la différence entre Forge, Diamond, Goldmine, Agile et Exploration ?",
      blocks: [["table", ["Outil", "Question à laquelle il répond", "Grain"], [
        ["Forge", "Comment l'entreprise travaille-t-elle, comment travaillera-t-elle, et par quelles phases y arriver ?", "Un processus, ses étapes, ses activités"],
        ["Goldmine", "Que doit faire ce qu'on construit ?", "Un requirement vérifiable"],
        ["Diamond", "De quelles fonctions a-t-on besoin, avec quels concepts, et comment chacune peut-elle échouer ?", "Une fonction, une brique technologique, une ligne du DFMEA"],
        ["Exploration", "Quand, dans les grandes lignes ?", "Des phases et des semaines"],
        ["Agile", "Qui fait quoi, maintenant ?", "Un ticket, un sprint"]]]] },

    { q: "Quel code de temps choisir pour une séance de travail ?",
      blocks: [["p", "Vous changez un processus : T-01 à T-06 (comprendre, concevoir la cible, pilote, essais, déploiement, mesure). Vous concevez un produit : A-01 à A-06 (pré-étude), B-07 à B-12 (étude conceptuelle : besoins, fonctions, CdCF, concepts), C-13 à C-15 (conception), D-FAB et D-19 à D-21 (fabrication et validation du prototype)."]] },

    { q: "Peut-on empêcher les captures d'écran de la plateforme ?",
      blocks: [["p", "Pas complètement, et aucun site web ne le peut : Impr. écran, l'Outil Capture de Windows ou une photo du "
        + "moniteur échappent au navigateur. Un administrateur peut activer (Admin → Confidentialité) un **filigrane "
        + "nominatif** (votre nom, la date et l'adresse IP sur chaque écran : une capture désigne sa source), le **blocage de "
        + "l'impression**, le **blocage copier / clic droit** et le **flou quand la fenêtre perd le focus**. Chaque tentative "
        + "est journalisée. Le blocage réel des captures relève des postes de travail (stratégies TI)."]] },

    { q: "Que se passe-t-il quand un Space est supprimé ?",
      blocks: [["p", "Un Space doit d'abord être **archivé** ; l'administrateur voit ensuite ce qui sera supprimé et tape la clé "
        + "du Space pour confirmer. Une **sauvegarde complète** est créée juste avant (Admin → Update et sauvegardes → Données) : "
        + "le Space peut être restauré, sous la même clé ou une autre."]] },

    { q: "Une mise à jour a mal tourné, ou des données ont été effacées par erreur : comment revenir en arrière ?",
      blocks: [["p", "Administrateurs : Admin → **Update et sauvegardes** → **↺ Restaurer**. Deux filets, trois chances chacun : "
        + "les **3 dernières versions du code** (« Revenir à la v… », les données ne bougent pas) et les **3 derniers points de "
        + "restauration des données**, pris tout seuls avant chaque mise à jour, import ou configuration, et une fois par jour."],
        ["list", [
          "Une erreur dans un Space : « Récupérer un Space… » → le Space revient tel qu'il était, dans un **nouveau** Space ; recopiez ce qu'il faut.",
          "Une erreur partout : « Revenir à ce point… » → tout le site revient à ce moment (un point « avant retour » est pris d'abord, le journal d'audit est gardé, tout le monde se reconnecte).",
          "Avant une manipulation risquée : « Créer un point maintenant ».",
          "Le site ne répond plus du tout : sur son ordinateur, le fichier **docs/ORDINATEUR.md** du dossier du code, « La plateforme ne démarre plus »."]]] },

    { q: "Comment prouver ce qui est sorti vers un client à une date précise (révision de référence) ?",
      blocks: [
        ["p", "Un administrateur **fige une révision** (menu à votre nom → Révisions, ou ⚙ Admin → Révisions) : une copie exacte "
          + "de toute la base, numérotée **revX.XX** et datée, gardée pour toujours sur le serveur (data/baselines/). Le numéro "
          + "monte toujours : +1 par défaut (rev1.10 → rev2.00), ou à la main pour une revue partielle (rev1.15, et rev1.1 = rev1.10)."],
        ["steps", [
          "Révisions → « Consulter » la révision voulue : tout le site s'affiche tel qu'il était, en **lecture seule** (bandeau orange).",
          "Exportez comme d'habitude (Word, Excel, CSV, PDF) : le fichier s'appelle …_rev1.10.docx et porte dans son en-tête (Word) "
            + "ou sa feuille « Révision » (Excel) la révision, sa date, votre nom, vos initiales et le numéro d'extraction.",
          "« Revenir à la base courante » dans le bandeau. Un export fait hors révision porte « hors-rev-<date> » dans son nom.",
          "Le **registre des extractions** (administrateurs) garde chaque fichier sorti : qui, quand, de quelle révision, son empreinte "
            + "SHA-256 ; « Vérifier » contrôle qu'une révision n'a pas été touchée."]],
        ["tip", "Une révision pèse quelques Mo (base compressée ; les pièces jointes ne sont pas recopiées, elles ne changent jamais). "
          + "Les droits appliqués en consultation sont ceux d'aujourd'hui."]] },

    { q: "Est-ce que DEMO compte pour de vrai ?",
      blocks: [["p", "Non : DEMO est un **bac à sable**. Créez, modifiez, cassez : rien n'y touche aux vrais Spaces. Ses requirements et références sont des exemples ; il est fermé aux feuilles de temps."]] },

    { q: "Le thème n'a pas changé : où le choisir ?",
      blocks: [["p", "Menu à votre nom (en haut à droite) → section **Thème** : Thème par défaut ou Terminal R&D, un clic. Les autres "
        + "thèmes (Atlassian, Système, Clair, Sombre, Contraste élevé) sont dans menu à votre nom → Paramètres. Le choix est "
        + "gardé sur le serveur : il vous suit sur tous vos postes."]] },

    { q: "Je ne trouve pas mes @mentions.",
      blocks: [["p", "Dashboard → **Messages** : « Reçus » (ce qu'on vous a écrit) et « Envoyés » (ce que vous avez écrit, avec Lu / "
        + "Non lu). Une mention n'est envoyée que si la personne a accès au Space ; seules les mentions ajoutées par une nouvelle "
        + "version sont envoyées (réenregistrer une page ne renvoie pas les anciennes)."]] },

    { q: "Comment partager le serveur de développement avec un collègue ?",
      blocks: [
        ["steps", [
          "Lancez **Lancer_dev_reseau.bat** (ou lancer_dev.py, MODE = \"reseau\", F5 dans Spyder) : la fenêtre donne l'adresse https:// à transmettre.",
          "Envoyez au collègue le fichier **data/tls/ca.crt** ; il l'installe une fois (double-clic → Installer le certificat → Utilisateur actuel → Autorités de certification racines de confiance). Sur votre poste : python lancer_dev.py reseau --confiance.",
          "Créez-lui un compte (Admin → Utilisateurs) : admin / admin ne s'ouvre que sur votre poste."]],
        ["warn", "C'est un partage de développement : HTTPS avec une CA de développement, réseaux privés seulement. Le collègue ne voit rien ? Le pare-feu Windows bloque Python : la règle demande des droits administrateur. La production, c'est deploy/TLS.md."]] },

    { q: "Mes données sortent-elles de notre serveur ?",
      blocks: [["p", "Non. L'outil tourne sur le serveur de l'équipe, sans CDN, sans police ou service externe ; la page elle-même interdit au navigateur de contacter un autre site, et l'échange est chiffré en HTTPS (TLS 1.3) sur le réseau. Seul ce que **vous** copiez vers un outil externe en sort : d'où la règle sur les agents IA."]] },

    { q: "Pourquoi Forge suit-il les phases d'un chantier ?",
      blocks: [
        ["p", "Parce qu'on rénove une maison habitée : l'entreprise continue de travailler pendant que ses processus changent. On relève ce qui existe, on dessine, on chiffre, on sécurise, on juge une seule pièce, on fait les travaux, puis on reçoit le résultat."],
        ["list", [
          "Le menu suit ces **sept phases**, et le bas de chaque page mène à la suivante. Rien ne vous empêche d'ouvrir une page plus tôt.",
          "Chaque étape d'un processus avance à son rythme : « Déploiement » encadre la phase où elle se trouve. Une phase est faite quand ses pages le montrent, jamais parce que quelqu'un l'a cochée.",
          "**Diamond** ouvre le chantier : il étudie ce qui existe, ses fonctions, ses concepts, ses risques. Forge fabrique la version améliorée.",
          "La vague terminée, on recommence avec la suivante."]]] },

    { q: "Comment une fonction de Diamond devient-elle un processus de Forge ?", newTag: "F0.6.0-faq-link",
      blocks: [
        ["p", "Dans l'arbre ou la structure fonctionnelle de Diamond, ouvrez une fonction, puis « Créer dans Forge ». L'originale ne bouge pas : elle garde l'étude de la situation actuelle."],
        ["table", ["Dans Diamond", "Dans Forge"], [
          ["Fonction", "Processus"],
          ["Sous-fonction", "Étape"],
          ["Fonction technique", "Activité"],
          ["Brique technologique", "Outil ou agent IA"],
          ["Risque et ligne du DFMEA", "Risque et ligne du DFMEA du processus"]]],
        ["p", "Diamond ne connaît ni les heures, ni le coût : ces cases restent vides dans Forge, à remplir ou à mesurer. Quand le gain arrive, il s'affiche à côté de la fonction, avec son délai, et dit s'il est estimé, mesuré ou prouvé."]] },

    { q: "Par quelle branche de l'entreprise commencer ?", newTag: "F0.6.0-faq-branches",
      blocks: [
        ["p", "Forge → Comparer les branches. Chaque branche y montre ce qu'elle rapporte en heures et en argent, son délai avant et après, l'effort demandé et le coût de ses outils."],
        ["list", [
          "Le classement est celui des « Priorités » : la valeur, divisée par l'effort. Le délai se lit à côté ; il n'entre pas dans le calcul.",
          "Il manque une heure, un effort ou un prix ? La branche n'est pas classée, et la page dit ce qui manque.",
          "Un outil coûteux attend qu'un projet pilote prouve son gain sur un seul cas.",
          "Innover se juge à part : au début, une idée neuve perd toujours contre le soutien des produits existants."]]] },

    { q: "À quoi sert la page Défis ?", newTag: "F0.6.0-faq-challenges",
      blocks: [
        ["p", "À mettre la table avant de parler d'outils. Un défi dit ce qui se passe, ce qui arrive si l'on ne fait rien, et ce que l'entreprise peut y gagner. Sa manche à air dit sa force, de la légère brise à la tempête."],
        ["list", [
          "Chaque fait porte une pastille : pleine s'il est **lu à la source**, dit par l'entreprise ou mesuré, à moitié s'il vient d'un **extrait**, vide s'il est **supposé**.",
          "Ce que personne ne sait encore devient une **question à poser**. La réponse notée prend la place de la question.",
          "Les réponses sont les processus, les pilotes, les outils et les formations du chantier. Leurs heures et leur argent viennent de là, et un processus qui répond à deux défis ne compte qu'une fois au total."]],
        ["tip", "« ↔ IA » → « Recherche des défis » donne à votre assistant une consigne qui exige une source et une date pour chaque fait."]] },

    { q: "Pourquoi un échafaudage sur la Vue d'ensemble de Forge ?",
      blocks: [
        ["p", "Au milieu, ce que vous construisez pour votre client. Autour, les processus de l'entreprise : l'échafaudage qui permet de le construire. Sans eux, rien ne monte ; mal tenus, ils font tomber quelqu'un."],
        ["list", [
          "Un étage par fonction de l'entreprise, la première au sol. Chaque plateforme est un processus : cliquez-la pour ouvrir sa fiche.",
          "La couleur et la pastille disent où il en est : **À venir**, **Prévu** (dans une vague), **En cours**, **En place** (toutes ses étapes sont dans une vague terminée).",
          "Le bâtiment se remplit avec les étapes en place. **⚠** compte les risques élevés dont l'essai n'a pas réussi."]]] },

    { q: "Comment la priorité d'une étape se calcule-t-elle ?",
      blocks: [
        ["p", "**Valeur ÷ effort**. La valeur réunit quatre parts, chacune comparée à la meilleure étape : le temps libéré, l'argent, l'effet sur les employés et l'effet sur les clients. L'effort est une note de 1 à 5 que vous donnez."],
        ["list", [
          "Les poids (30, 40, 15 et 15 au départ) sont un choix maison : changez-les au bas de « Priorités et vagues ».",
          "Une étape sans effort n'est pas classée : l'outil ne le devine pas.",
          "Une seule vague est en cours à la fois. C'est voulu : on change une fonction, on mesure, puis on choisit la suivante."]]] },

    { q: "L'action de mon risque est faite : pourquoi n'est-il pas « Contrôlé » ?",
      blocks: [
        ["p", "Parce qu'une action faite n'est pas une preuve. Un risque ou une ligne du DFMEA devient **Contrôlé** quand tous ses essais liés ont réussi dans Testing."],
        ["steps", [
          "Sur la fiche du risque : « Lier un essai », ou « Créer un essai » avec un critère mesurable.",
          "Passez l'essai dans un Test Plan de Testing et notez son verdict.",
          "Le risque se met à jour tout seul. Un essai raté le remet en « Essai raté »."]],
        ["warn", "Une vague qui touche un risque élevé sans preuve ne se termine qu'avec une raison écrite. Elle reste affichée sur la vague."]] },

    { q: "Quand un changement est-il disruptif, et qu'est-ce que cela change ?",
      blocks: [
        ["p", "Cinq questions, d'après The Innovator's Dilemma (C. M. Christensen) : la technologie est-elle d'abord moins bonne pour vos meilleurs clients, plus simple ou moins chère, bonne pour un petit marché, en progrès rapide, et gênante pour votre façon de gagner de l'argent ? Trois « oui » proposent « disruptif » ; vous décidez."],
        ["p", "Un changement disruptif échoue souvent dans le quotidien d'une entreprise qui va bien. Donnez-lui une petite équipe à part, un premier client à sa taille, ses propres critères et peu d'argent."]] },

    { q: "Comment faire remplir Forge par Claude, Gemini ou un autre assistant ?",
      blocks: [
        ["p", "Le bouton **↔ IA**, en haut à droite de chaque page de Forge. La plateforme n'appelle aucun service d'IA : vous copiez, vous collez, vous relisez."],
        ["steps", [
          "Choisissez ce qui part (cette page ou tout Forge) et le mode : **Entrevue guidée** (elle vous pose les questions), **Révision** (elle corrige et complète) ou **Atelier** (elle range vos post-it).",
          "« Copier le prompt », puis collez-le dans votre assistant. Il contient vos données : seulement un assistant approuvé si elles sont confidentielles.",
          "« Importer la réponse » : l'aperçu montre ce qui arrive, ce qui change, ce qui part et ce qui est refusé, avec la raison. Décochez, puis appliquez. Une sauvegarde du Space est faite avant."]]] },

    { q: "Les agents IA peuvent-ils se connecter directement ?",
      blocks: [["p", "Pas encore. « Outils et agents » garde la place : un outil peut être noté « Connexion prévue : API » ou « MCP ». La première version passe par copier et coller, pour que chaque changement soit relu par une personne. La connexion directe viendra avec la même relecture."]] },

    { q: "Pourquoi mes gains en argent sont-ils vides ?",
      blocks: [["p", "Forge n'invente pas de taux horaire. Sans lui, vous voyez des heures ; donnez-le dans « Réglages », ou par processus. Les gains face aux clients se notent à part, avec votre confiance : une idée à 50 % compte pour la moitié. Et une heure libérée ne vaut de l'argent que si elle sert à autre chose."]] },

    { q: "Comment Forge trouve-t-il où l'IA est la plus avantageuse ?",
      blocks: [
        ["p", "Deux questions par étape : **combien vaut-elle** (temps, argent, employés, clients), et **le terrain s'y prête-t-il** ? Le terrain se note avec cinq réponses : le travail se répète, il est numérique, les données existent et sont permises, le résultat se vérifie, l'erreur se rattrape."],
        ["p", "Avantage = valeur × terrain. Un « non » aux données, à la vérification ou au rattrapage arrête tout : l'étape est « à préparer d'abord », quel que soit son score. C'est une méthode maison, inspirée des critères de Brynjolfsson et Mitchell (Science, 2017) ; elle aide à choisir, elle ne remplace pas une preuve de concept."]] },

    { q: "Pourquoi la plateforme ne propose-t-elle aucun prix de modèle ou de GPU ?",
      blocks: [
        ["p", "Parce qu'ils changent tous les mois. Un prix écrit dans le code serait faux avant la fin de l'année. Vous l'écrivez dans « Modèles et coûts », avec la page du fournisseur et la date ; après 90 jours, la page demande de le revérifier."],
        ["p", "Votre assistant peut les chercher : « Survol avec une IA » lui demande un prix, sa source et sa date pour chaque option. Vérifiez la page avant d'appliquer."]] },

    { q: "Comment savoir si un modèle d'IA est assez bon pour un travail ?", newTag: "F0.8.0-faq-bench",
      blocks: [
        ["p", "Testing → « Banc d'essai ». Vous lui donnez de petits travaux dont vous connaissez déjà la réponse, du plus simple au plus difficile, une difficulté de plus à la fois. Comme pour une simulation : d'abord le cas qu'on calcule à la main."],
        ["steps", [
          "« Monter les deux échafaudages » : sept étages de simulation thermique et sept de code Python, avec une question piège chacun. Chaque réponse est vérifiée par un deuxième calcul.",
          "« Essayer un modèle » : téléchargez le programme, ouvrez-le dans Spyder, F5. Il interroge les modèles de votre poste et vérifie leurs réponses. Déposez ensuite son fichier de résultats.",
          "Un modèle sur un site web : copiez la demande d'un étage, collez sa réponse.",
          "« Ajouter un cas à nous » : un travail que votre équipe a déjà fait et vérifié. C'est l'essai qui compte le plus, car aucun modèle ne l'a lu.",
          "« Porter dans Forge » : le résultat devient une mesure de l'option, à côté de son coût. Une personne conclut."]],
        ["tip", "Trois réponses justes sur trois ne promettent presque rien : le modèle peut encore se tromper six fois sur dix. Posez chaque question dix fois ou plus avant de décider."],
        ["p", "La plateforme n'appelle aucun modèle et ne lance jamais le code d'un modèle : le programme le fait sur votre poste. Une réponse arrêtée faute de temps compte comme non juste ; sur un poste lent, augmentez MINUTES en haut du programme."]] },

    { q: "Estimé, mesuré, prouvé : quelle différence ?",
      blocks: [["list", [
        "**Estimé** : un espoir, écrit avant de changer.",
        "**Mesuré** : une valeur que quelqu'un a notée dans Forge.",
        "**Prouvé** : la même étape mesurée avant et après dans Testing, cinq fois de chaque côté, puis conclue par une personne. Seul ce mot devrait servir à demander de l'argent."]],
        ["tip", "Commencez par mesurer « avant ». C'est la seule mesure qu'on ne peut pas reprendre plus tard."]] },

    { q: "Comment présenter la stratégie aux dirigeants ?",
      blocks: [["p", "Forge → Stratégie. Les diapositives se dessinent avec les données du Space : l'essentiel, où l'IA aide, ce qui change, les modèles et leurs coûts, les vagues, les risques, les preuves, la formation, les gains et la décision demandée. Une diapositive sans donnée ne s'affiche pas ; la page dit ce qui lui manque."],
        ["p", "« Présenter » passe en plein écran (flèches, Échap). « PowerPoint (.pptx) » donne un fichier modifiable, avec de vrais tableaux. « Imprimer » fait une page par diapositive."]] },

    { q: "Comment réutiliser un processus réussi comme cadre (framework) ?",
      blocks: [["list", [
        "Dans le même Space : la fiche du processus → « Dupliquer ». Les étapes, les activités et les outils suivent ; les mesures, non.",
        "Vers une autre équipe : ⚙ Admin → Spaces → « Enregistrer sous… », en cochant Forge.",
        "Vers un autre site : « ↔ IA » → « Tout Forge » → fichier .json, à importer là-bas. Tout arrive comme nouveau ; les valeurs mesurées et la satisfaction restent chez vous."]]] },

    { q: "CC, SC : comment une ligne du DFMEA devient-elle une caractéristique spéciale ?", newTag: "0.60.101-faq-classes",
      blocks: [
        ["p", "Diamond → DFMEA, colonnes **Class** et **Décision** (D-O-108). La plateforme **propose**, une personne **décide** : rien ne devient CC tout seul."],
        ["table", ["Classe", "Ce qu'elle veut dire", "Proposée quand (règle de départ)"], [
          ["CC — Critical Characteristic", "Sécurité ou loi ; Cpk habituel 1,67, traçabilité lot / numéro de série", "S = 9 ou 10"],
          ["SC — Significant Characteristic", "Ajustement, fonction, performance, satisfaction du client ; Cpk habituel 1,33", "S de 5 à 8 et O ≥ 4"]]],
        ["steps", [
          "Une proposition apparaît en pointillé (« CC ? ») : « Confirmer CC » ou « Refuser », avec une justification obligatoire.",
          "La décision garde le nom, la date, S et O du moment ; un refus est gardé aussi, et « Revoir… » montre les décisions précédentes.",
          "Filtres au-dessus du tableau : CC · SC, S ≥ 9, CC proposées, SC sans caractéristique (Requirement / Characteristic vide).",
          "« Classes CC / SC » (en haut du DFMEA) : la règle du Space et le client dont les symboles s'affichent et s'exportent (AIAG générique, Ford YC / YS, aéro CSC / KC)."]],
        ["warn", "Les symboles d'un autre donneur d'ordres ne sont pas fournis : ajoutez votre client à partir de ses CSR (Customer-Specific Requirements), sans les deviner."]] },

    { q: "Une SC est confirmée : où écrire sa cote exacte ? (caractéristiques C-n, sommaire)", newTag: "0.60.102-faq-chars",
      blocks: [
        ["p", "Une caractéristique spéciale ne vit pas sur une ligne de tableau, mais sur une cote précise d'une pièce précise : c'est la **caractéristique C-n** (Diamond → **Caractéristiques**, D-O-110)."],
        ["steps", [
          "Dans le DFMEA, sur une ligne dont la classe est confirmée : « + Caractéristique ». La C-n reprend la ligne, son essai clé et, si la fonction n'a qu'une pièce, cette pièce.",
          "Sur sa fiche : la cote (nominal et tolérance, ou limites LSL / USL ; une seule limite pour une caractéristique unilatérale), la pièce qui la porte et, pour une interface, la seconde pièce, le plan, la feuille, la zone et le datum, le contrôle (étude de capabilité, essai 100 % ou vérifiée en conception).",
          "La classe vient toujours de la ligne du DFMEA : rien n'est ressaisi. Le Cpk exigé vient du client du Space (1,67 pour une CC, 1,33 pour une SC au départ), sauf si la caractéristique a le sien.",
          "Le **Sommaire des caractéristiques spéciales** liste les CC et SC avec leur cote, leur pièce, leur ligne du DFMEA, leur Cpk exigé et leur status ; il part en Excel ou en Word, aux symboles du client."]],
        ["warn", "Une caractéristique ne s'efface jamais : « Retirer » la sort du sommaire, et son numéro n'est jamais redonné."]] },

    { q: "Faire passer le DFMEA, le PFMEA ou un plan de contrôle par Claude ou Gemini, puis le recharger ?", newTag: "0.60.104-faq-ai-io",
      blocks: [
        ["p", "Diamond → **DFMEA**, **PFMEA** ou **Plans de contrôle** : « Exporter (.csv) », « Importer… » et « ↔ IA » en haut de la page (D-O-116, D-O-126)."],
        ["steps", [
          "**Avec un assistant IA** : « ↔ IA », en haut à droite de la page (Entrevue guidée, Révision ou Atelier). Pour le PFMEA, **Générer avec l'IA** le propose aussi à partir du DFMEA et de la ligne.",
          "Collez le prompt dans Claude, Gemini ou un autre assistant : il contient le tableau actuel, les codes utilisables du Space (fonctions, essais, caractéristiques, opérations, plans, pièces), les échelles et le format de réponse exact.",
          "**Importer…** : collez la réponse (son bloc JSON) ou choisissez le CSV de « Exporter (.csv) » retouché dans un tableur. L'aperçu dit, ligne par ligne, ce qui est nouveau, modifié (avant → après), identique ou refusé (avec la raison) ; décochez ce que vous ne voulez pas, puis « Appliquer la sélection »."]],
        ["warn", "Rien n'est effacé : une ligne absente de la réponse reste telle quelle. Dans le PFMEA, une nouvelle ligne arrive en brouillon et la S héritée du DFMEA reste verrouillée. Le prompt se copie et se colle : la plateforme n'appelle aucun service d'IA ; pour des données confidentielles, seulement un assistant approuvé."]] },

    { q: "Relier les pièces Diamond aux # de pièce de l'entreprise (BOM de l'ERP, IA) ?", newTag: "0.60.103-faq-pn",
      blocks: [
        ["p", "Diamond → Caractéristiques → **# de pièce de l'entreprise** (D-O-112)."],
        ["steps", [
          "Importez la nomenclature de l'ERP en CSV (PN, révision, désignation, fournisseur, matière) : aperçu d'abord, puis appliquer ; une ligne en défaut est signalée avec son numéro.",
          "« Copier le prompt » : les pièces Diamond, leurs fonctions et la nomenclature, avec une règle stricte : ne jamais inventer un numéro.",
          "Collez la réponse de l'assistant IA : les correspondances sûres s'appliquent, les autres se choisissent à la main ; un PN absent de la nomenclature est refusé, une pièce sans PN est marquée « à créer dans l'ERP »."]],
        ["warn", "Boucle externe seulement (copier, coller) : la plateforme ne fait aucun appel réseau sortant. Un modèle installé sur le serveur de l'entreprise reste une décision à prendre."]] },

    { q: "De la ligne d'assemblage au PFMEA, aux plans de contrôle et au Cpk ?", newTag: "0.60.103-faq-process",
      blocks: [
        ["p", "Diamond → **Procédés**, **PFMEA**, **Plans de contrôle** et **Prioriser** (D-O-113 à D-O-115), réservés aux comptes que l'Admin du Space a cochés (Procédés → Accès)."],
        ["steps", [
          "**Procédés** : une ou plusieurs configurations de ligne (ligne pilote, cellule prototypes…), leurs opérations OP10, OP20…, les équipements et les points de contrôle ; chaque point nomme la caractéristique C-n qu'il protège.",
          "**PFMEA** : écrit à la main ou proposé par l'IA à partir du DFMEA final et de la ligne (brouillons à accepter ou rejeter un par un). La sévérité S vient du DFMEA, héritée et verrouillée ; les causes se classent en 5M.",
          "**Plans de contrôle** : un plan pour la réception des pièces et un par configuration de ligne, en phase Prototype, Pré-lancement ou Production. Une CC a toujours un Reaction Plan.",
          "**Mesures** (fiche de la C-n) : saisies au poste ou CSV d'un software de SPC ; Cpk (σ = MR̄ / 1,128) et Ppk calculés par le serveur, « échantillon court » sous 25 valeurs.",
          "**Prioriser** : les lignes clés du DFMEA et du PFMEA, filtrées, puis rangées en vagues datées ; l'échéance de l'action et de son ticket Agile suit la vague.",
          "Un **ECN** change une cote : tout ce qui cite la C-n (PFMEA, plan de contrôle, étude de capabilité, essai) passe « à revoir » jusqu'à « Revu »."]]] },

    { q: "Désactiver Timesheet, les évaluations ou une autre partie ?",
      blocks: [
        ["p", "⚙ Admin → Plateforme → **Modules et fonctions** : un switch par partie optionnelle. Une partie désactivée disparaît des menus, de la recherche et du Dashboard, et ses routes répondent « désactivé » ; ses données restent intactes. La rallumer la remet telle qu'elle était."],
        ["p", "Dans Diamond : **Procédés**, **PFMEA**, **Plans de contrôle** et **Compétences**. Le PFMEA et les plans de contrôle demandent les Procédés ; couper les Procédés les coupe aussi."]] },

    { q: "Pourquoi Forge, Goldmine, Dynamite… ? Les noms de la mine",
      blocks: [
        ["p", "Transformer une entreprise, c'est exploiter un gisement : on prospecte, on dégage la roche, on extrait ce qui a de la valeur, on en vérifie la teneur. Chaque module porte le nom de son geste."],
        ["table", ["Module", "Dans la mine", "Dans l'entreprise"], [
          ["Forge", "L'atelier au pied de l'échafaudage : on y façonne et on y répare les outils des équipes", "L'atelier où les processus, leurs outils et les façons de faire se refont en co-intelligence, avec leurs gains et leurs risques"],
          ["Exploration", "La prospection : où creuser, dans quel ordre", "Le plan : phases, jalons, Gantt"],
          ["Goldmine", "Le filon d'or, trié pépite par pépite", "Besoins et requirements du client, tracés jusqu'à leur essai"],
          ["Diamond 💎", "Le diamant, à 1 000 m : la pierre la plus dure, taillée facette par facette", "Analyse fonctionnelle : arbre des fonctions, puis structure fonctionnelle, risques et DFMEA"],
          ["Dynamite", "La charge qui fait sauter la roche : on dynamite le savoir brut", "Le wiki : notes, procédures, décisions"],
          ["Agile", "Les équipes de forage, par quarts", "Backlog, sprints, Board, Change Management"],
          ["Testing", "L'essai du minerai : mesurer la teneur", "Test Base, procédures et plans d'essai ; la preuve qu'un risque est contrôlé"],
          ["Tools et Generator", "La boîte à outils et le poinçon des lots", "Méthodes de conception, numéros de documents"],
          ["Timesheet", "Le carnet de quart", "Heures par code de temps, vacances, réclamations"],
          ["Training, Help & DEMO", "L'école de la mine", "Formation, tour du site, bac à sable"]]]] }
  ];
})();
