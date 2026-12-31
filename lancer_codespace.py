"""Ouvrir la plateforme dans un GitHub Codespace, avec un mot de passe admin (D-F-030) : docs/CODESPACE.md.

    python3 lancer_codespace.py            démarre la plateforme si elle ne tourne pas, puis montre l'adresse et le mot de passe
    python3 lancer_codespace.py arreter    arrête la plateforme

GitHub lance ce programme tout seul à chaque ouverture (.devcontainer/devcontainer.json). La plateforme tourne en mode
production : « admin » reçoit un mot de passe temporaire tiré au hasard, montré ici jusqu'à ce qu'il soit changé.
"""
import contextlib
import fcntl
import http.client
import io
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from core import auth
from tools import write_config

BASE = Path(__file__).resolve().parent
PORT = 8090              # the one named in .devcontainer/devcontainer.json
DATA = BASE / "data"     # under /workspaces: kept when the codespace stops, starts again or is rebuilt
SERVER = "app_dynamite_framework.py"
OTHER = ("Une plateforme lancée autrement répond déjà sur le port {}. Correctif : arrêtez-la dans son terminal (Ctrl+C), "
         "puis python3 lancer_codespace.py")


def pid_file():
    return DATA / "codespace.pid"


def start_log():
    return DATA / "logs" / "demarrage.log"


def local():
    return "http://127.0.0.1:{}".format(PORT)


def address():
    """What the visitor types. GitHub asks to read the domain at run time: it may change."""
    name = os.environ.get("CODESPACE_NAME")
    domain = os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN") or "app.github.dev"
    return "https://{}-{}.{}".format(name, PORT, domain) if name else local()


def about():
    """What the platform says about itself, or None when nothing answers yet."""
    link = http.client.HTTPConnection("127.0.0.1", PORT, timeout=2)
    try:
        link.request("GET", "/api/about")
        return json.loads(link.getresponse().read())
    except (OSError, ValueError, http.client.HTTPException):
        return None
    finally:
        link.close()


def running():
    """The PID of the server started here, or None. The number alone proves nothing: after a restart another program may have it."""
    try:
        pid = int(pid_file().read_text())
        os.kill(pid, 0)
        command = subprocess.run(["ps", "-ww", "-o", "stat=,args=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    except (OSError, ValueError):
        return None
    return pid if SERVER in command and not command.startswith("Z") else None


def outdated():
    """True when the code changed after the start (git pull): the server keeps the Python it started with."""
    started = pid_file().stat().st_mtime
    code = [BASE / SERVER] + [p for folder in ("core", "modules") for p in (BASE / folder).rglob("*.py")]
    return any(p.stat().st_mtime > started for p in code)


def temporary_password():
    """The password written at the first start; the platform deletes that file as soon as the person has chosen their own."""
    with contextlib.suppress(OSError):
        for line in (DATA / auth.INITIAL_PASSWORD_FILE).read_text("utf-8").splitlines():
            if line.startswith("Temporary password:"):
                return line.partition(":")[2].strip()
    return None


def stop():
    """End the server as Ctrl+C would, then by force after five seconds."""
    pid = running()
    for sign in (signal.SIGINT, signal.SIGKILL):
        if pid is None:
            break
        with contextlib.suppress(ProcessLookupError):
            os.kill(pid, sign)
        for _ in range(50):
            pid = running()
            if pid is None:
                break
            time.sleep(0.1)
    pid_file().unlink(missing_ok=True)


@contextlib.contextmanager
def alone():
    """Two windows opened at the same moment: the second waits here, then finds the platform running."""
    DATA.mkdir(parents=True, exist_ok=True)
    with (DATA / "codespace.lock").open("w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def start(wait=90):
    """Start the server in a session of its own: closing the terminal, or Ctrl+C on a selected text, does not stop it."""
    start_log().parent.mkdir(parents=True, exist_ok=True)
    with contextlib.redirect_stdout(io.StringIO()):  # production; GitHub's relay reaches the server through the loopback
        write_config.main(["--data-dir", str(DATA), "dev_mode=false", 'trusted_proxies=["127.0.0.1", "::1"]'])
    with start_log().open("w", encoding="utf-8") as log:
        child = subprocess.Popen([sys.executable, str(BASE / SERVER), "--prod", "--port", str(PORT), "--data-dir", str(DATA)],
                                 cwd=str(BASE), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log, start_new_session=True)
    pid_file().write_text(str(child.pid))
    limit = time.monotonic() + wait
    while time.monotonic() < limit and child.poll() is None:
        if about():
            return True
        time.sleep(0.2)
    return False


def banner(version):
    password = temporary_password()
    own = "celui que vous avez choisi (oublié ? python3 {} --reset-password admin)".format(SERVER)
    lines = ["", "=" * 78, " Dynamite Framework {} est prêt.".format(version), "",
             "   Adresse        {}".format(address()),
             "   Utilisateur    admin",
             "   Mot de passe   {}".format(password or own)]
    if password:
        lines.append("                  (temporaire : la plateforme vous fait choisir le vôtre en entrant)")
    if address() != local():  # the local address is there for VS Code; GitHub opens the port when it reads it here
        lines += ["",
                  " Pour ouvrir l'adresse : Ctrl + clic (Cmd + clic sur un Mac). Dans VS Code sur votre ordinateur,",
                  " c'est plutôt {}".format(local()), "",
                  " Gardez cet onglet ouvert pendant que vous travaillez. Sans activité, GitHub arrête la machine ;",
                  " vos données restent. Pour revenir : https://github.com/codespaces"]
    return "\n".join(lines + ["=" * 78, ""])


def last_request():
    """When the server wrote its last line: it writes one for each request."""
    try:
        return (DATA / "logs" / "server.log").stat().st_mtime
    except OSError:  # the log is being rotated
        return None


def follow(every=240, step=5):
    """One line every four minutes while someone uses the platform, none otherwise. GitHub counts what a terminal prints as activity
    (five minutes at least before it stops a machine): the codespace stays on while it serves, and stops by itself afterwards."""
    seen, printed = last_request(), time.monotonic()
    while running():
        time.sleep(step)
        used = last_request()
        if used != seen and time.monotonic() - printed >= every:
            print(" · {} UTC : la plateforme sert, la machine reste allumée.".format(time.strftime("%H:%M", time.gmtime())), flush=True)
            seen, printed = used, time.monotonic()
    print("La plateforme s'est arrêtée. Correctif : python3 lancer_codespace.py", flush=True)


def watch():
    """Ctrl+C also copies a selected text: once says it, twice in a row leaves, as in other consoles. The platform goes on either way."""
    pressed = None
    while True:
        try:
            return follow()
        except KeyboardInterrupt:
            if pressed is not None and time.monotonic() - pressed < 5:
                return print("\nSuivi terminé ; la plateforme continue. Pour l'arrêter : python3 lancer_codespace.py arreter")
            pressed = time.monotonic()
            print("\nCtrl+C encore une fois pour quitter ce suivi. La plateforme, elle, continue.", flush=True)


def ensure():
    """Make sure the platform runs with the code of today: a message when it cannot, None when it does."""
    if running() and outdated():
        print("Le code a changé : la plateforme redémarre.", flush=True)
        stop()
    if running():
        return None
    if about():
        return OTHER.format(PORT)
    print("Démarrage de la plateforme…", flush=True)
    if start():
        return None
    return "La plateforme n'a pas démarré. Correctif : lisez la fin de {}, que voici.\n{}".format(
        start_log(), start_log().read_text("utf-8", errors="replace")[-2000:])


def main(argv):
    if argv and argv[0].replace("ê", "e") != "arreter":
        print("Commande « {} » inconnue. Correctif : python3 lancer_codespace.py, ou python3 lancer_codespace.py arreter".format(argv[0]))
        return 2
    with alone():
        if argv:
            stop()
            trouble = OTHER.format(PORT) if about() else None
        else:
            trouble = ensure()
    if argv and not trouble:
        print("La plateforme est arrêtée. Pour la relancer : python3 lancer_codespace.py")
        return 0
    if trouble:
        print(trouble)
        return 1
    print(banner((about() or {}).get("version", "")), flush=True)
    watch()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit("\nInterrompu. Correctif : python3 lancer_codespace.py")
