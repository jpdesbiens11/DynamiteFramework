# Dynamite | Framework : installer sur un serveur Linux

> **État : à valider.** Ces étapes viennent de l'installation de DynamiteAgile et utilisent le service et les réglages de ce
> dépôt. Elles n'ont pas encore été suivies de bout en bout pour Dynamite | Framework. L'installeur en une commande est sur la
> feuille de route (`docs/ETAT.md`).

## Ce qu'il faut

- Un serveur Linux (Ubuntu 22.04 / 24.04 ou Debian 12), 1 vCPU et 1 Go de mémoire, Python 3.10 ou plus récent.
- Un nom de domaine dont l'enregistrement **A** pointe vers le serveur, et les ports **22, 80 et 443** ouverts.

## Les étapes

1. Le code et l'utilisateur du service :

   ```bash
   sudo apt update && sudo apt install -y git python3 certbot
   sudo git clone https://github.com/jpdesbiens11/DynamiteFramework.git /opt/dynamite_framework
   sudo useradd --system --home-dir /opt/dynamite_framework --shell /usr/sbin/nologin dynamite
   sudo mkdir -p /opt/dynamite_framework/data/tls
   ```

2. Le certificat HTTPS (remplacez le domaine et le courriel) :

   ```bash
   sudo certbot certonly --standalone -d mon-domaine.ca -m moi@exemple.ca --agree-tos
   sudo install -o dynamite -g dynamite -m 644 /etc/letsencrypt/live/mon-domaine.ca/fullchain.pem /opt/dynamite_framework/data/tls/server.crt
   sudo install -o dynamite -g dynamite -m 600 /etc/letsencrypt/live/mon-domaine.ca/privkey.pem /opt/dynamite_framework/data/tls/server.key
   ```

3. La configuration de production :

   ```bash
   cd /opt/dynamite_framework && sudo python3 tools/write_config.py dev_mode=false host=0.0.0.0 port=443 http_redirect_port=80 public_name=mon-domaine.ca tls_cert=tls/server.crt tls_key=tls/server.key
   sudo chown -R dynamite:dynamite /opt/dynamite_framework
   ```

4. Le service :

   ```bash
   sudo cp deploy/dynamite-framework.service /etc/systemd/system/
   sudo systemctl daemon-reload && sudo systemctl enable --now dynamite-framework
   sudo journalctl -u dynamite-framework -n 50
   ```

   Le mot de passe temporaire du compte `admin` s'affiche dans le journal au premier démarrage, et attend dans
   `data/INITIAL_ADMIN_PASSWORD.txt`. Changez-le tout de suite : le fichier s'efface.

## Ensuite

| Action | Commande ou écran |
|---|---|
| Créer l'équipe | ⚙ Admin → Comptes → Règles d'accès |
| Mettre à jour | `sudo -u dynamite git -C /opt/dynamite_framework pull --ff-only`, puis `sudo systemctl restart dynamite-framework` |
| Revenir à la version d'avant (le service ne démarre plus) | `sudo -u dynamite git -C /opt/dynamite_framework reset --keep ORIG_HEAD`, puis `sudo systemctl restart dynamite-framework` |
| « git pull » refuse d'avancer, après un zip appliqué à l'écran | `sudo -u dynamite git -C /opt/dynamite_framework stash -u`, puis la ligne « Mettre à jour ». Le code du zip est mis de côté, pas effacé ; `data/` ne change pas |
| Mot de passe admin oublié | `sudo -u dynamite python3 /opt/dynamite_framework/app_dynamite_framework.py --reset-password admin` |
| Sauvegardes | ⚙ Admin → Update et sauvegardes |
| Certificat renouvelé | recopiez les deux fichiers de l'étape 2, puis redémarrez le service |
| Sécurité réseau | ⚙ Admin → Sécurité réseau ; certificats clients : `deploy/TLS.md` |

Au premier démarrage d'une nouvelle version, le serveur prend d'abord un point de restauration des données, « Avant la mise à jour » :
⚙ Admin → Update et sauvegardes → ↺ Restaurer. Le code d'avant, lui, revient par git (ligne du tableau).

`data/` (base, pièces jointes, journaux, `config.json`, certificats) n'est jamais suivi par git et appartient à chaque
installation.
