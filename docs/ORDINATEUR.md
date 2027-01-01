# Dynamite Framework sur votre ordinateur

Pour Linux Mint et Ubuntu, avec ou sans Spyder. Rien d'autre à installer que `git` : Python est déjà là, et la plateforme ne se sert que de
sa bibliothèque standard.

Essayé sur Ubuntu 24.04, la base de Linux Mint 22, avec Python 3.12 et Spyder 5.5.1. Le serveur démarre aussi avec Python 3.10, celui de
Linux Mint 21. Linux Mint lui-même et le Spyder d'Anaconda n'ont pas été essayés.

## Une seule fois

Dans le terminal (Ctrl + Alt + T) :

```bash
sudo apt install -y git
```

```bash
git clone https://github.com/jpdesbiens11/DynamiteFramework.git ~/DynamiteFramework
```

Avec de vraies données d'entreprise, ajoutez cette commande. Elle remplace admin / admin par un mot de passe à vous.

```bash
python3 ~/DynamiteFramework/tools/write_config.py dev_mode=false
```

## À chaque fois

**Dans Spyder** : ouvrez `lancer_dev.py`, dans le dossier `DynamiteFramework`, puis appuyez sur **F5**. Si Spyder montre ses réglages
d'exécution, acceptez-les comme ils sont. Pour arrêter : le carré rouge de la console.

**Sans Spyder** :

```bash
python3 ~/DynamiteFramework/lancer_dev.py
```

Votre navigateur s'ouvre sur `http://localhost:8090`. L'utilisateur est `admin`. Le mot de passe temporaire est écrit dans la console ; la
plateforme vous fait choisir le vôtre. Sans la commande du mot de passe, c'est admin / admin, déjà rempli.

## Vos données

Elles restent dans `~/DynamiteFramework/data`. Git ne les envoie jamais sur GitHub : ce dossier est exclu du dépôt. Une sauvegarde se fait
dans ⚙ **Administration** → « Update et sauvegardes ».

Un paquet reçu s'importe au même endroit : « Données » → « Importer un paquet… ».

## Prendre une nouvelle version

Dans la plateforme : ⚙ **Administration** → « Update et sauvegardes » → « Vérifier les mises à jour en ligne », puis **Vérifier maintenant**.
Lisez ce que chaque version apporte, cochez « Lu », approuvez. Un point de restauration est pris d'abord, et la page revient toute seule.
Depuis Spyder, elle vous demande de redémarrer : le carré rouge, puis F5.

Ou dans le terminal. Arrêtez la plateforme, puis, dans le dossier où vous l'avez mise :

```bash
cd ~/DynamiteFramework && git pull
```

Repartez-la. Vos données et votre mot de passe restent.
