"""Load data/config.json, creating it with defaults on first launch."""
import json
from pathlib import Path

DEFAULTS = {
    "host": "127.0.0.1",          # 0.0.0.0 on the server to accept VPN clients
    "port": 8090,
    "session_hours": 10,          # Session lifetime (one work day)
    "max_upload_mb": 50,          # Used from step 3.4 (attachments)
    "max_transfer_mb": 2048,      # D-B-094: « Données » / « Site complet » packages of Admin → Update
    "max_evidence_mb": 150,       # core lot v0.36 (0.60.94, D-O-100): evidence files of a test plan, any type
    "login_max_failures": 5,      # Failed logins before a temporary lock
    "login_lock_minutes": 5,
    "login_ip_max_failures": 200,  # 0.60.84 (D-O-090): failed logins per IP address, all usernames together...
    "login_ip_max_usernames": 10,  # 0.60.95 (D-O-101): ...or different usernames failed from it (spraying)...
    "login_ip_window_minutes": 15,  # ...within this window, then 429 before any password is hashed
    "login_known_days": 30,       # 0.60.95: above the ceiling, a username signed in from that address since then may try
    "tls_cert": "",               # Path to certificate (relative to data/) for HTTPS
    "tls_key": "",
    # Core lot v0.24 (D-B-090, deploy/TLS.md): secure transport
    "tls_min_version": "1.3",     # "1.2" only for an old client (then ECDHE + AEAD only)
    "tls_client_ca": "",          # mTLS: CA that signs the client certificates ("" = mTLS off)
    "tls_client_required": False, # true = no valid client certificate, no connection
    "tls_client_crl": "",         # optional CRL (PEM) of revoked client certificates
    "tls_bind_session": True,     # session refused from another client certificate than the one that opened it
    "hsts_max_age": 31536000,     # Strict-Transport-Security, once HTTPS is on (never in dev_mode)
    "http_redirect_port": 0,      # e.g. 80: plain-HTTP listener that only redirects to https:// (0 = off)
    "public_name": "",            # DNS name of the server for that redirect ("" = the Host header)
    "trusted_proxies": [],        # 0.60.17 (D-O-029): addresses / CIDR of an HTTPS reverse proxy (Traefik); [] = off
    # 0.60.36 (D-O-045): online update -- where the listing is read ("" = the project's website), the code to update
    # ("" = this installation) and the restart after an update (false: restart the service yourself)
    "release_site": "",
    "code_root": "",
    "update_restart": True,
    # D-B-091: development sharing on the local network (lancer_dev.py reseau / --lan), never in production
    "lan_share": False,
    "lan_allow": [],              # IPs or CIDR allowed to connect ([] = private networks only)
    # DEVELOPMENT PHASE: true until production. admin/admin, login form
    # pre-filled. Set to false (or start with --prod) before any real
    # data -- see deploy/. The fictitious DEMO Space comes in both cases.
    "dev_mode": True,
}


PORTS = ("port", "http_redirect_port")


def wrong_type(key, value):
    """None, or why this value is refused: « dev_mode=False » is a text, which Python takes for true (INS-5)."""
    default = DEFAULTS.get(key)
    if key not in DEFAULTS or value is None:
        return None
    if isinstance(default, bool):
        good, expected = isinstance(value, bool), "true ou false, en minuscules et sans guillemets"
    elif key in PORTS:
        good, expected = isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 65535, "un nombre entier, de 1 à 65535"
    elif isinstance(default, int):
        good, expected = isinstance(value, (int, float)) and not isinstance(value, bool), "un nombre, sans guillemets"
    elif isinstance(default, list):
        good, expected = isinstance(value, list), 'une liste, ex. ["10.0.0.0/8"]'
    else:
        good, expected = isinstance(value, str), "un texte"
    if good:
        return None
    return "Réglage {} = {} refusé : {} attendu. Correctif : écrivez par exemple {}={}.".format(
        key, json.dumps(value, ensure_ascii=False), expected, key, json.dumps(False if isinstance(default, bool) else default, ensure_ascii=False))


def read(path):
    """The object of a config.json; a file that cannot be read says where and what to do."""
    try:
        with Path(path).open("r", encoding="utf-8-sig") as handle:  # 0.60.10: a BOM (Notepad, PowerShell 5.1) is accepted
            content = json.load(handle)
    except json.JSONDecodeError as exc:
        raise SystemExit("{} illisible, ligne {}, colonne {} ({}). Correctif : corrigez cette ligne (souvent une virgule de trop ou un guillemet "
                         "oublié), ou renommez le fichier : il sera refait avec les réglages de départ.".format(path, exc.lineno, exc.colno, exc.msg))
    except (OSError, ValueError) as exc:
        raise SystemExit("{} illisible ({}). Correctif : enregistrez-le en UTF-8, lisible par le compte qui lance le serveur.".format(path, exc))
    if not isinstance(content, dict):
        raise SystemExit("{} : un objet {{ … }} attendu. Correctif : renommez le fichier, il sera refait avec les réglages de départ.".format(path))
    return content


def load_config(data_dir):
    """Return the merged configuration dict. Unknown keys are ignored."""
    cfg_path = Path(data_dir) / "config.json"
    cfg = dict(DEFAULTS)
    if not cfg_path.exists():
        try:
            with cfg_path.open("w", encoding="utf-8") as handle:
                json.dump(DEFAULTS, handle, indent=2)
        except OSError as exc:
            raise SystemExit("{} impossible à écrire ({}). Correctif : donnez ce dossier au compte qui lance le serveur.".format(cfg_path, exc))
        return cfg
    user_cfg = read(cfg_path)
    problems = [p for p in (wrong_type(k, v) for k, v in user_cfg.items()) if p]
    if problems:
        raise SystemExit("{} : {}".format(cfg_path, " ".join(problems)))
    cfg.update({key: value for key, value in user_cfg.items() if key in DEFAULTS})
    return cfg
