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

## Les nouvelles versions

**Toutes seules** : ⚙ **Administration** → « Update et sauvegardes », cochez une fois **Installer les nouvelles versions toutes seules**. La
plateforme les essaie sur une copie de vos données, prend un point de restauration, puis redémarre quand personne n'enregistre. Rien d'autre à
faire, dans Spyder non plus. Si vous préférez `git pull`, faites-le sans l'arrêter : elle voit le nouveau code et redémarre.

**À la main** : au même endroit, « Vérifier les mises à jour en ligne », puis **Vérifier maintenant**. Lisez, cochez « Lu », approuvez.

Vos données et votre mot de passe restent.

## La plateforme ne démarre plus

Après un `git pull` fait pendant qu'elle était arrêtée, rien n'a essayé la nouvelle version. Cette commande remet le code d'avant ; vos données
ne bougent pas :

```bash
git -C ~/DynamiteFramework reset --keep ORIG_HEAD
```

Après un zip importé dans « Update et sauvegardes », le code d'avant est dans `data/updates/backups`. Cette commande remet le plus récent :

```bash
cd ~/DynamiteFramework && python3 -m zipfile -e "$(ls -t data/updates/backups/code_v*.zip | head -1)" data/updates/retour && cp -r data/updates/retour/Dynamite_Framework/. .
```

## Une copie complète dans un autre dossier

Au même endroit, cochez **Garder une copie complète sur cet ordinateur**. Le dossier proposé est à côté de celui de la plateforme. La copie contient
le Framework et vos données, comptes compris ; elle se refait seule. Pour vous en servir : arrêtez la plateforme, puis lancez le `lancer_dev.py`
de la copie. Une copie qui a servi n'est plus jamais écrasée.
