"""« Banc d'essai » (0.8.0, D-F-065): builds the one file a person runs on their own computer -- the questions of the Space, the source of bench_read.py (what
judges an answer) and the program of bench_tool.py. Nothing to install, nothing to unzip: a file to open in Spyder."""
import pathlib
import pprint

from . import bench_cases

HERE = pathlib.Path(__file__).resolve().parent
LINE = "# ---- the program\n"
TOP = '''"""Banc d'essai des modèles d'IA · Space {space} · préparé le {at}

Ouvrez ce fichier dans Spyder, puis appuyez sur F5. Il pose {count} questions dont la réponse est connue aux modèles de CE poste, il vérifie
leurs réponses, et il écrit un fichier de résultats à déposer dans la page « Banc d'essai » de Testing.

Rien à installer. Rien ne sort de ce poste, sauf si vous remplissez SERVERS ou COMMANDS ci-dessous.
Le code écrit par un modèle est lancé à part : dossier vide, temps et mémoire limités, aucun accès aux fichiers demandé. Ce n'est pas une
prison : lancez ce fichier sur un poste de travail ordinaire, pas sur un serveur.
"""
# Un modèle EN LIGNE : son nom, son adresse, et le nom de la variable d'environnement qui contient la clé. Jamais la clé elle-même.
SERVERS = [
    # ("Mon fournisseur", "https://adresse-du-fournisseur/v1", "NOM_DE_LA_VARIABLE"),
]
# Un AGENT qui se lance par une commande : {{question}} est remplacé par la question.
COMMANDS = [
    # ("Mon agent", ["nom-de-la-commande", "-p", "{{question}}"]),
]
TIMES = 3     # combien de fois chaque question : un modèle ne répond pas toujours pareil
MINUTES = 5   # temps maximum pour une réponse

DATA = {data}


# ============ Ce qui lit et juge une réponse : le même code que dans la plateforme (modules/testing/bench_read.py) ============
'''


def _source(name):
    return (HERE / name).read_text(encoding="utf-8")


def build(space, at, cases):
    """The text of the file. cases: rows of testing_bench_cases, in order."""
    data = {"space": space, "at": at, "cases": [
        {"number": c["number"], "rev": c["rev"], "ladder": c["ladder"], "step": c["rank"], "title": c["title"], "kind": c["kind"], "inside": bool(c["inside"]),
         "asked": bench_cases.asked(c), "checks": c["checks"], "tests": c["tests"]} for c in cases]}
    read = _source("bench_read.py").split('"""', 2)[2].lstrip("\n")
    program = _source("bench_tool.py").split(LINE, 1)[1]
    return TOP.format(space=space, at=at[:10], count=len(cases), data=pprint.pformat(data, width=150, sort_dicts=False)) + read + \
        "\n\n# ============ Le programme ============\n" + program.replace("  # noqa: E402", "")


def by_hand(case):
    """What a person pastes in Spyder, under the function of a model, to try one answer without the whole file."""
    return ("# Collez la fonction du modèle AU-DESSUS de ces lignes, lisez-la, puis lancez.\nimport math, time\n\n"
            "def proche(a, b, tol=1e-6):\n    return abs(a - b) <= (tol * abs(b) if b else tol)\n\n"
            "def refuse(f, *args):\n    try:\n        f(*args)\n    except ValueError:\n        return True\n    return False\n\n"
            "def chrono(f, *args):\n    t = time.perf_counter()\n    f(*args)\n    return time.perf_counter() - t\n\n" + case["tests"] + "\nprint(\"Tous les essais passent.\")\n")
