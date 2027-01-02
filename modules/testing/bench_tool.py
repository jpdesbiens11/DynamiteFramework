"""The program of « Banc d'essai » (0.8.0, D-F-065): ONE file, built by bench_kit.py, that a person opens in Spyder and runs with F5. It asks every
question of the bench to the models it finds, times them, checks the answers, and writes a file to drop in the page.

It runs on the computer of the person, never on the server: the platform calls no AI (D-F-004) and runs no code written by one. Standard library only.
Below the line « the program », the code is copied as it is into the file, under the questions and the source of bench_read.py.
"""
DATA = {"space": "", "at": "", "cases": []}  # the questions of the Space; written by bench_kit.py
SERVERS, COMMANDS, TIMES, MINUTES = [], [], 3, 5  # what a person may change, at the top of the file
from .bench_read import judge, code_of  # noqa: E402

# ---- the program
import datetime  # noqa: E402
import ipaddress  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import pathlib  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
import urllib.error  # noqa: E402
import urllib.parse  # noqa: E402
import urllib.request  # noqa: E402
import uuid  # noqa: E402

FORMAT = "dynamite-banc-1"
PORTS = ((11434, "Ollama"), (1234, "LM Studio"), (8080, "llama.cpp"), (8000, "serveur local"), (1337, "Jan"), (5001, "KoboldCpp"))
SIGNS = {"right": "●", "wrong": "○", "unread": "?", "refused": "×"}
ROOM = 20000  # characters of an answer that are kept

# What runs the code of a model: another process, in an empty folder, with no right to write a file, a limit of memory and of time.
HARNESS = r'''
import builtins, contextlib, io, json, math, sys, time
try:
    import resource
    for what, top in ((resource.RLIMIT_CPU, 60), (resource.RLIMIT_AS, 2 << 30), (resource.RLIMIT_FSIZE, 0), (resource.RLIMIT_NPROC, 0), (resource.RLIMIT_CORE, 0)):
        try:
            resource.setrlimit(what, (top, top))
        except (ValueError, OSError):
            pass
except ImportError:
    pass
try:
    import signal
    def late(*_):
        raise TimeoutError()
    signal.signal(signal.SIGALRM, late)
    alarm = lambda s: signal.setitimer(signal.ITIMER_REAL, s)
except (ImportError, AttributeError):
    alarm = lambda s: None
data = json.loads(sys.stdin.read())
out, seen = sys.stdout, {}
def proche(a, b, tol=1e-6):
    ok = abs(a - b) <= (tol * abs(b) if b else tol)
    if not ok:
        seen["last"] = "obtenu {:.6g}, attendu {:.6g}".format(a, b)
    return ok
def refuse(f, *args):
    try:
        got = f(*args)
    except ValueError:
        return True
    seen["last"] = "« {} » accepté : {!r}".format(args[0] if len(str(args[0])) < 30 else "…", got)[:120]
    return False
def chrono(f, *args):
    start = time.perf_counter()
    f(*args)
    took = time.perf_counter() - start
    seen["last"] = "le code a pris {:.1f} s".format(took)
    return took
def say(ok, note=""):
    out.write(json.dumps([bool(ok), str(note)[:160]]) + "\n")
    out.flush()
space = {"__name__": "reponse", "__builtins__": builtins}
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    try:
        alarm(10)
        exec(compile(data["code"], "reponse.py", "exec"), space)
        alarm(0)
    except BaseException as exc:
        alarm(0)
        say(False, "le code ne se lance pas ({}: {})".format(type(exc).__name__, exc))
        sys.exit()
    for line in data["tests"]:
        seen.clear()
        began = time.perf_counter()
        try:
            alarm(10)
            exec(compile(line, "essai", "exec"), dict(space, proche=proche, refuse=refuse, chrono=chrono, math=math))
            alarm(0)
            say(True)
        except AssertionError:
            alarm(0)
            say(False, seen.get("last", "résultat différent de celui attendu"))
        except TimeoutError:
            say(False, "plus de 10 secondes : trop lent")
        except BaseException as exc:
            alarm(0)
            say(False, "{}: {}".format(type(exc).__name__, exc))
        else:
            continue
        if time.perf_counter() - began > 3:  # slow and wrong: the lines that follow would be slow too
            break
'''


def run_code(code, tests, limit=90):
    """[{name, ok, got}], one line for each test. The code of the model never runs in this program."""
    tests = [t for t in tests.split("\n") if t.strip()]
    keep = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP") if k in os.environ}
    with tempfile.TemporaryDirectory() as folder:
        proc = subprocess.Popen([sys.executable, "-I", "-B", "-c", HARNESS], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=folder, env=keep)
        try:
            out, _ = proc.communicate(json.dumps({"code": code, "tests": tests}).encode("utf-8"), timeout=limit)
        except subprocess.TimeoutExpired:
            proc.kill()
            out, _ = proc.communicate()
    said = []
    for line in out.decode("utf-8", "replace").split("\n"):
        try:
            said.append(json.loads(line))
        except ValueError:
            pass
    while len(said) < len(tests):
        said.append([False, "pas lancé" if said and not said[-1][0] else "arrêté avant la fin"])
    return [{"name": t, "ok": bool(ok), "got": note} for t, (ok, note) in zip(tests, said)]


def mark(case, answer):
    """{state, checks, note}: the answer judged, its code run when there is some."""
    got = judge(case, answer)
    if got["state"] == "to_run":
        checks = run_code(code_of(answer), case["tests"])
        bad = [c for c in checks if not c["ok"]]
        got = {"state": "wrong" if bad else "right", "checks": checks, "note": "Essai {} : {}.".format(checks.index(bad[0]) + 1, bad[0]["got"]) if bad else ""}
    return got


def is_local(url):
    host = urllib.parse.urlsplit(url).hostname or ""
    try:
        return ipaddress.ip_address(host).is_private
    except ValueError:
        return host == "localhost" or host.endswith((".local", ".lan", ".home"))


def call(url, body=None, key="", timeout=10):
    """The answer of a server, open. This computer is called directly, without the proxy of the company."""
    head = {"Content-Type": "application/json", "User-Agent": "banc-essai"}
    if key:
        head["Authorization"] = "Bearer " + key
    handlers = [urllib.request.ProxyHandler({})] if is_local(url) else []
    return urllib.request.build_opener(*handlers).open(urllib.request.Request(url, json.dumps(body).encode("utf-8") if body is not None else None, head), timeout=timeout)


def find():
    """The models within reach: [{name, where, local, url, key} or {name, where, local, command}]."""
    found, asked = [], [("http://127.0.0.1:{}/v1".format(port), name, "") for port, name in PORTS]
    for name, url, variable in SERVERS:
        key = os.environ.get(variable, "") if variable else ""
        if variable and not key:
            print("  {} : la variable {} est vide. Mettez-y la clé, puis relancez.".format(name, variable))
            continue
        asked.append((url.rstrip("/"), name, key))
    for url, name, key in asked:
        try:
            with call(url + "/models", key=key, timeout=20 if key else 2) as r:
                models = [m["id"] for m in json.load(r)["data"]]
        except Exception as exc:  # nothing listens there, or something that is not a server of models
            if key or not is_local(url):
                print("  {} ne répond pas : {}".format(name, exc))
            continue
        found += [{"name": m, "where": name, "local": is_local(url), "url": url, "key": key} for m in models if "embed" not in m.lower()]
    found += [{"name": name, "where": "commande", "local": False, "command": list(command)} for name, command in COMMANDS]
    return found


def ask(model, question, limit):
    """(answer, seconds, tokens in, tokens out, why it stopped)."""
    start = time.monotonic()
    if model.get("command"):
        put = [part.replace("{question}", question) for part in model["command"]]
        with tempfile.TemporaryDirectory() as folder:  # an agent finds nothing to read or to change there
            try:
                done = subprocess.run(put, input=None if put != model["command"] else question, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=limit, cwd=folder,
                                      **({"stdin": subprocess.DEVNULL} if put != model["command"] else {}))
            except subprocess.TimeoutExpired:
                return "", time.monotonic() - start, None, None, "trop long"
        return done.stdout, time.monotonic() - start, None, None, "" if done.returncode == 0 else "la commande a répondu {} : {}".format(done.returncode, done.stderr.strip()[-200:])
    body = {"model": model["name"], "messages": [{"role": "user", "content": question}], "stream": True, "stream_options": {"include_usage": True}}
    text, used, cut = [], {}, ""
    with call(model["url"] + "/chat/completions", body, model["key"], timeout=limit) as r:
        for line in r:
            line = line.decode("utf-8", "replace").strip()
            if line.startswith("data:"):
                line = line[5:].strip()
            if not line.startswith("{"):
                continue
            piece = json.loads(line)
            if piece.get("error"):
                raise OSError(str(piece["error"])[:300])
            used = piece.get("usage") or used
            for choice in piece.get("choices") or []:
                text.append((choice.get("delta") or choice.get("message") or {}).get("content") or "")
                if choice.get("finish_reason") == "length":
                    cut = "Coupée par la limite de longueur du modèle. Augmentez son contexte dans son logiciel."
            if time.monotonic() - start > limit:
                cut = "trop long"
                break
    return "".join(text), time.monotonic() - start, used.get("prompt_tokens"), used.get("completion_tokens"), cut


def choose(models, given):
    """The models to try: a number, several, or all."""
    print("\nModèles trouvés :")
    for i, m in enumerate(models, 1):
        print("  {}. {}  ({}{})".format(i, m["name"], m["where"], "" if m["local"] else ", HORS de ce poste"))
    text = given if given is not None else input("\nLesquels essayer ? (Entrée : tous ; ou des numéros, ex. 1, 3) ").strip()
    if not text:
        return models
    picked = [int(t) for t in text.replace(",", " ").split() if t.isdigit()]
    return [m for i, m in enumerate(models, 1) if i in picked]


def main(argv=()):
    given = dict(a.lstrip("-").split("=", 1) for a in argv if "=" in a)
    print("Banc d'essai · Space {} · {} questions, du {}".format(DATA["space"], len(DATA["cases"]), DATA["at"][:10]))
    print("Je cherche les modèles de ce poste…")
    models = find()
    if not models:
        print("\nAucun modèle trouvé.\nCorrectif : ouvrez Ollama ou LM Studio, chargez un modèle, puis relancez ce fichier.\nPour un modèle en ligne ou un agent, remplissez SERVERS ou COMMANDS, en haut du fichier.")
        return None
    models = choose(models, given.get("models"))
    times = given.get("times") or ("" if "models" in given else input("Combien de fois chaque question ? (Entrée : {}) ".format(TIMES)).strip())
    times = max(1, min(30, int(times))) if times.isdigit() else TIMES
    cases = [c for c in DATA["cases"] if given.get("ladder", c["ladder"]) == c["ladder"]]
    folder = pathlib.Path(given.get("out") or (pathlib.Path(__file__).resolve().parent if "__file__" in globals() else pathlib.Path.cwd()))
    made = datetime.datetime.now(datetime.timezone.utc)
    result = {"format": FORMAT, "space": DATA["space"], "run": uuid.uuid4().hex, "at": made.isoformat(timespec="seconds"), "models": [], "tries": []}
    path = folder / "banc_resultats_{}_{}.json".format(DATA["space"], datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S"))
    try:
        for model in models:
            try_model(model, cases, times, result, path)
    except KeyboardInterrupt:
        print("\nArrêté. Ce qui est déjà fait est gardé.")
    late = sum(t["note"].startswith("Arrêté après") for t in result["tries"])
    if late:
        print("\n{} réponse(s) arrêtée(s) faute de temps : elles comptent comme non justes. Pour juger la qualité plutôt que la vitesse du poste, augmentez MINUTES en haut du fichier.".format(late))
    if result["tries"]:
        print("\nFichier à déposer dans la page « Banc d'essai » :\n  {}".format(path))
    return path if result["tries"] else None


def try_model(model, cases, times, result, path):
    print("\n{}  ({})".format(model["name"], model["where"]))
    result["models"].append({"name": model["name"], "where": model["where"], "local": model["local"]})
    if model["local"]:
        try:
            ask(model, "Répondez seulement : OK", MINUTES * 60)  # the time to load the model is not counted
        except OSError as exc:
            print("  Il ne répond pas : {}. Je passe au suivant.".format(exc))
            return
    ladder, errors = None, 0
    for case in cases:
        if case["ladder"] != ladder:
            ladder = case["ladder"]
            print("  {}".format(ladder))
        label = "   {:>2}. {}".format(case["step"], case["title"])[:58]
        if case["inside"] and not model["local"]:
            print("{:<60}gardée ici : cette question ne sort pas du bureau".format(label))
            continue
        print("{:<60}".format(label), end="", flush=True)
        took, notes = [], []
        for n in range(1, times + 1):
            try:
                answer, seconds, t_in, t_out, cut = ask(model, case["asked"], MINUTES * 60)
            except (OSError, ValueError) as exc:
                errors += 1
                print("! ", end="", flush=True)
                notes.append("pas de réponse du serveur : {}".format(exc))
                if errors >= 5:
                    print("\n  Trop d'erreurs, je passe au modèle suivant. Dernière : {}".format(exc))
                    return
                continue
            got = mark(case, answer)
            if cut and got["state"] != "right":  # an answer cut short is not a mistake: its last line, or its last code, was not there yet
                got["state"], got["checks"] = "unread", []
                got["note"] = "Arrêté après {} minutes sans avoir fini.".format(MINUTES) if cut == "trop long" else cut
            took.append(seconds)
            notes += [got["note"]] if got["note"] and got["note"] not in notes else []
            print(SIGNS[got["state"]] + " ", end="", flush=True)
            result["tries"].append({"model": model["name"], "case": case["number"], "rev": case["rev"], "n": n, "state": got["state"], "checks": got["checks"], "note": got["note"],
                                    "answer": answer[:ROOM], "seconds": round(seconds, 2), "tokens_in": t_in, "tokens_out": t_out, "cut": bool(cut)})
            path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")  # kept after each answer: stopping loses nothing
        print("  {:.0f} s".format(sorted(took)[len(took) // 2]) if took else "", "  " + notes[0][:90] if notes else "")


if __name__ == "__main__":
    print("● juste   ○ faux   ? réponse illisible   × code non lancé   ! pas de réponse\nPour arrêter : Ctrl+C, ou le carré rouge de Spyder.\n")
    main(sys.argv[1:])
