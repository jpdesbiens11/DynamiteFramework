# Sécurité · Security

## Signaler une vulnérabilité · Reporting a vulnerability

**FR** · N'ouvrez pas d'issue publique pour une faille. Utilisez le signalement privé de GitHub : onglet **Security** du
dépôt → **Report a vulnerability**. Décrivez la version (`/api/about`, champ `version`), les étapes pour reproduire et
l'effet. Le projet est maintenu par une seule personne : la réponse vient dès que possible ; la publication du
correctif mentionne le signalement, avec votre nom si vous le souhaitez.

**EN** · Do not open a public issue for a vulnerability. Use GitHub's private reporting: the repository's **Security**
tab → **Report a vulnerability**. Give the version (`/api/about`, field `version`), the steps to reproduce and the
impact. The project has a single maintainer: the answer comes as soon as possible; the published fix credits the
report, with your name if you wish.

## Versions prises en charge · Supported versions

Seule la dernière version publiée reçoit les correctifs. Installé avec git : `git pull`, puis redémarrez. Sinon, ou si vous préférez
l'écran : ⚙ Admin → Update, « Mise à jour en ligne » (à activer d'abord) ou le zip du dépôt (Code → Download ZIP).
Only the latest published version gets fixes. Installed with git: `git pull`, then restart. Otherwise, or if you prefer the
screen: ⚙ Admin → Update, "Online update" (turn it on first) or the zip of the repository (Code → Download ZIP).

## Dans le périmètre · In scope

- Le serveur (`core/`, `modules/`) et les pages (`static/`). Le dépôt ne contient aucun service en ligne : testez sur
  votre propre installation.
- The server and the pages. The repository runs no online service: test on your own installation.

## Hors du périmètre · Out of scope

- Le mode développement (`dev_mode: true`, `admin` / `admin`) : il ne sert qu'aux essais. Il n'écoute que
  sur ce poste au départ ; ouvert au réseau (`--lan`, `--host`), il n'accepte `admin` / `admin` que depuis ce poste.
- Development mode: it is meant for trials. It listens on this computer only by default; opened to the network
  (`--lan`, `--host`), it takes `admin` / `admin` from this computer only.
