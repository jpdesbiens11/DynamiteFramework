# Ouvrir Dynamite Framework sur GitHub

GitHub prête une machine privée, un **Codespace**, qui démarre la plateforme à partir de ce dépôt. Il n'y a rien à installer. Deux
portes la protègent : votre compte GitHub, puis un mot de passe admin.

## Vous venez d'ouvrir la machine

Regardez le **TERMINAL**, en bas de cette page. Dès que la plateforme est prête, il montre ceci :

```text
   Adresse        https://…-8090.app.github.dev
   Utilisateur    admin
   Mot de passe   le mot de passe temporaire
```

1. **Copiez le mot de passe** : sélectionnez-le, puis Ctrl + C (Cmd + C sur un Mac).
2. **Ouvrez l'adresse** : Ctrl + clic (Cmd + clic sur un Mac).
3. **Entrez** : `admin`, puis ce mot de passe. La plateforme vous le redemande une fois et vous fait choisir le vôtre, 12 caractères
   au moins.

Le mot de passe temporaire est tiré au hasard sur votre machine, au premier démarrage. Personne d'autre ne le connaît, et il ne sert
plus dès que vous avez choisi le vôtre. Le Space DEMO, une équipe fictive, est prêt.

## Vous êtes à la page de connexion, sans mot de passe

GitHub propose d'ouvrir l'adresse dès qu'elle répond : le mot de passe est resté dans l'autre onglet.

1. **Revenez à l'onglet où GitHub a ouvert la machine** : les fichiers à gauche, le **TERMINAL** en bas. Il est fermé ? Rouvrez la
   machine depuis <https://github.com/codespaces>.
2. **Pas de terminal, ou pas de mot de passe dedans** : menu **☰** → **Terminal** → **New Terminal**, puis `python3 lancer_codespace.py`.
3. **Mot de passe refusé ou oublié** : un autre terminal, puis `python3 app_dynamite_framework.py --reset-password admin`. Celui que
   cette commande affiche est le bon ; l'ancien ne marche plus.

Après cinq essais ratés, la plateforme refuse tout pendant cinq minutes, même le bon mot de passe.

## La première fois, et pour revenir

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/jpdesbiens11/DynamiteFramework?quickstart=1)

- **La première fois** : ce bouton, puis « Create codespace ».
- **Pour revenir** : le même bouton, puis « Resume this codespace », ou la liste de vos machines : <https://github.com/codespaces>. La
  plateforme repart toute seule, avec vos données et votre mot de passe.

## Si l'adresse ne répond pas

1. Le terminal doit dire « est prêt ». Sinon, ouvrez-en un autre avec le bouton **+** du panneau et tapez
   `python3 lancer_codespace.py`.
2. À côté du terminal, l'onglet **PORTS** doit montrer 8090. Sinon : **Add port**, 8090, Entrée.
3. S'il y est : clic droit sur 8090 → **Port Visibility** → **Public**, puis tout de suite **Private**. D'autres personnes ont réveillé
   ainsi une adresse qui ne répondait pas la première fois.

## Ce que GitHub fait de lui-même

| Quand | Ce qui arrive | Quoi faire |
|---|---|---|
| Personne ne s'en sert pendant 30 minutes, ou 12 heures ont passé | La machine s'arrête. Rien n'est perdu | La rouvrir |
| 3 heures après avoir ouvert l'adresse | GitHub redemande votre compte ; la page peut dire « Serveur injoignable » | Ouvrir l'adresse dans un autre onglet, puis recommencer |
| 30 jours sans l'ouvrir | GitHub **supprime la machine et vos données** | Dans la liste de vos machines : **…**, puis « Keep codespace » |
| 120 heures-processeur dans le mois, soit 60 heures sur la plus petite machine (compte gratuit) | Sans carte de paiement, GitHub bloque jusqu'au mois suivant. Avec une carte, il facture | Dans les réglages de GitHub, un budget Codespaces avec « Stop usage when budget limit is reached » |

La machine reste allumée tant qu'on se sert de la plateforme, si l'onglet du terminal est ouvert : une ligne y paraît toutes les quatre
minutes, et GitHub compte cela comme de l'activité.

## Vos données

- Elles restent dans la machine, dossier `data/`. Elles ne vont jamais dans le dépôt, qui est public.
- Une copie à garder chez vous : ⚙ Admin → Update et sauvegardes → **Site complet**. Elle emporte tout, heures, formations et listes comprises,
  et se remet dans une installation neuve. « Données » sert à passer des Spaces à un autre site : elle ne prend pas tout.
- Un Codespace est une machine chez GitHub. N'y mettez ni les données d'un client, ni ce que votre entreprise garde pour elle, sans
  l'accord de la direction.

## Montrer la plateforme à un collègue

1. Choisissez d'abord votre mot de passe, puis créez son compte : ⚙ Admin → Utilisateurs.
2. Onglet **PORTS** : clic droit sur 8090 → **Port Visibility** → **Public**.
3. Envoyez-lui l'adresse. À partir de là, seuls les mots de passe protègent la plateforme.

Au prochain démarrage de la machine, GitHub remet l'adresse en privé.

## Commandes

Le premier terminal suit la plateforme : tapez dans un autre, avec le bouton **+** du panneau.

| Pour | Tapez |
|---|---|
| Revoir l'adresse et le mot de passe | `python3 lancer_codespace.py` |
| Remplacer un mot de passe oublié | `python3 app_dynamite_framework.py --reset-password admin` |
| Prendre la dernière version | `git pull`, puis `python3 lancer_codespace.py` |
| Mettre à jour quand `git pull` refuse, après un zip appliqué à l'écran | `git stash -u`, puis la ligne d'avant |
| Arrêter la plateforme | `python3 lancer_codespace.py arreter` |

## Limites

- Ce n'est pas un site permanent : la machine s'arrête quand personne ne s'en sert, et vous seul pouvez la rallumer. Pour une équipe,
  il faut un serveur : [deploy/DEPLOIEMENT_VPS.md](../deploy/DEPLOIEMENT_VPS.md).
- Ouvert pour vrai le 31 décembre 2026 : la machine démarre, l'adresse répond et la page de connexion s'ouvre. Pas encore vus chez
  GitHub : le retour après un arrêt, le compte redemandé après trois heures, la suppression après 30 jours. Le retour a été essayé dans
  le même conteneur, derrière un relais HTTPS qui imite celui de GitHub.
