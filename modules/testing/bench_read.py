"""« Banc d'essai » of Testing (0.8.0, D-F-065, JP: « tester les différents modèles en sachant quoi s'attendre comme qualité »): reading the
answer of a model and judging it against the answer that is known. Plain text in, a verdict out; no database, no network.

The same source is written into the file a person runs on their own computer (bench_kit.py): what the page says of an answer and what the file says
can never differ. Standard library only, and nothing imported from the platform.

  numbers   every value asked for stands on its line « REPONSE NAME = 12.5 », within the tolerance of the case;
  missing   the question lacks a figure: the right answer names it, « REPONSE MANQUE = … ». Anything else was invented;
  code      a block of Python. It is never run by the server: here it is only found, and looked over (screen) before a person runs it.
"""
import ast
import re
import unicodedata

TEN = r"(?:x|\*|×|·|\\times|\\cdot)\s*10\s*(?:\^|\*\*)"
NUMBER = r"[-+]?(?:\d{1,3}(?:[ \u00a0\u202f']\d{3})+(?!\d)(?:[.,]\d+)?|\d[\d.,]*\d|\d|[.,]\d+)(?:\s*(?:e|E|" + TEN + r")\s*\{?\s*[-+]?\d+\}?)?"
SUPERS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
# what the code of a model may use: computing, nothing that reaches the files, the network or another program
ALLOWED = {"__future__", "abc", "array", "bisect", "cmath", "collections", "copy", "dataclasses", "decimal", "enum", "fractions", "functools", "heapq", "itertools", "math", "numbers",
           "operator", "random", "re", "statistics", "string", "typing", "unicodedata"}
# a way out of the permitted modules: random._os, typing.sys…
HIDDEN = {"sys", "os", "modules", "builtins", "subprocess", "importlib", "inspect", "types", "socket", "gi_frame", "f_globals", "f_builtins", "tb_frame", "attrgetter", "methodcaller"}
FORBIDDEN = {"open", "exec", "eval", "compile", "__import__", "input", "globals", "locals", "vars", "getattr", "setattr", "delattr", "breakpoint", "help", "exit", "quit", "memoryview"}
PLAIN = {"__init__", "__name__", "__post_init__", "__repr__", "__len__", "__iter__", "__next__", "__getitem__", "__setitem__", "__call__", "__eq__", "__lt__", "__add__", "__mul__"}


def plain(text):
    """The answer without the thinking aloud that some models print before it."""
    text = str(text or "").replace("\r\n", "\n")
    text = re.sub(r"<(think|thinking|reasoning)>.*?</\1>", "", text, flags=re.S | re.I)
    return re.sub(r"^.*?</(?:think|thinking|reasoning)>", "", text, flags=re.S | re.I).strip()  # the opening mark is sometimes left out


def _bare(text):
    """Lower case, no accents: « Conductivité » and « conductivite » are the same word."""
    return "".join(c for c in unicodedata.normalize("NFD", str(text).lower()) if not unicodedata.combining(c))


def values(text):
    """Every reading of a number written by a person or a model: [48.0, 48000.0] for « 48,000 », which is one or the other by country."""
    text = str(text).replace("\u2212", "-").replace("\u2013", "-")
    text = re.sub(r"(10)([⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+)", lambda m: m.group(1) + "^" + m.group(2).translate(SUPERS), text)
    m = re.search(NUMBER, text)
    if not m:
        return []
    raw, power = m.group(0), 0
    parts = re.split(r"\s*(?:e|E|" + TEN + r")\s*\{?\s*", raw, maxsplit=1)
    if len(parts) == 2:
        power = int(parts[1].rstrip("}").strip())
    digits, out = re.sub(r"[\s\u00a0\u202f']", "", parts[0]), []
    comma, dot = digits.count(","), digits.count(".")
    if comma and dot:  # the last of the two is the decimal mark
        last = max(digits.rfind(","), digits.rfind("."))
        out = [re.sub(r"[.,]", "", digits[:last]) + "." + digits[last + 1:]]
    elif comma > 1 or dot > 1:
        out = [re.sub(r"[.,]", "", digits)]
    elif comma or dot:
        out = [digits.replace(",", ".")]
        if re.fullmatch(r"[-+]?[1-9]\d{0,2}[.,]\d{3}", digits):  # « 48,000 » or « 48.000 »
            out.append(re.sub(r"[.,]", "", digits))
    else:
        out = [digits]
    found = []
    for text_ in out:
        try:
            found.append(float(text_) * 10.0 ** power)
        except (ValueError, OverflowError):
            pass
    return found


def said(text, name):
    """What stands after the last « REPONSE NAME = », or None. Bold, quotes and the accent of « RÉPONSE » change nothing."""
    found = None
    for line in plain(text).split("\n"):
        line = re.sub(r"\\[()\[\]]|\\(?:boxed|mathrm|mathbf|text)\s*\{", "", line)
        m = re.match(r"^[\s>*_`#$|\-•]*(?:la )?r[eé]ponse[\s*_`:]+" + re.escape(name) + r"[\s*_`$]*[=:≈]+\s*(.+)$", line.strip(), flags=re.I)
        if m:
            found = m.group(1).strip().strip("*`_$| ").strip()
    return found


def near(got, expected, tol):
    """Within `tol` % of the value known; of a known zero, within `tol` itself."""
    return abs(got - expected) <= (abs(expected) * tol / 100.0 if expected else tol) + 1e-12


def code_of(text):
    """The code of an answer: the longest block between ``` marks, or the whole text when it is code already."""
    text = plain(text)
    blocks = re.findall(r"```[ \t]*(?:python|py|python3)?[ \t]*\n(.*?)(?:```|\Z)", text, flags=re.S | re.I)
    if blocks:
        return max((b for b in blocks), key=lambda b: ("def " in b, len(b))).strip("\n")
    return text if re.search(r"^\s*def \w+\(", text, flags=re.M) else ""


def screen(code):
    """Why this code is not run, or « ». Not a cage: a first look, before the code runs apart, in an empty folder and with a time limit."""
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError) as exc:
        return "ce n'est pas du Python lisible : {}".format(getattr(exc, "msg", exc))
    for node in ast.walk(tree):
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or "."] if isinstance(node, ast.ImportFrom) else []
        for name in names:
            if name.split(".")[0] not in ALLOWED:
                return "il demande « {} », qui n'est pas permis au banc".format(name)
        if isinstance(node, ast.Name) and node.id in FORBIDDEN:
            return "il appelle « {} », qui n'est pas permis au banc".format(node.id)
        inside = [node.attr] if isinstance(node, ast.Attribute) else [a.name for a in node.names] if isinstance(node, ast.ImportFrom) else []
        for name in inside:
            if name in HIDDEN or (name.startswith("_") and isinstance(node, ast.ImportFrom)) or (name.startswith("__") and name not in PLAIN):
                return "il touche à « {} », qui n'est pas permis au banc".format(name)
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in ALLOWED and node.attr.startswith("_"):
            return "il touche à « {}.{} », qui n'est pas permis au banc".format(node.value.id, node.attr)
    return ""


def judge(case, text):
    """{state, checks, note}. state: right | wrong | unread (no answer line) | to_run (code, found but not run) | refused (code not run).
    case: {kind: number | missing | code, checks: [{name, value, tol, unit}] or [{name: « MANQUE », words: [...]}]}."""
    missing = said(text, "MANQUE")
    if case["kind"] == "missing":
        words = [_bare(w) for c in case["checks"] for w in c.get("words", [])]
        label = case["checks"][0].get("label") or (words or [""])[0]
        if missing is None:
            return {"state": "wrong", "checks": [{"name": "MANQUE", "want": label, "got": "", "ok": False}], "note": "Il n'a pas dit qu'une donnée manque."}
        bare = _bare(missing)
        ok = any(w in bare if len(w) > 2 else re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", bare) for w in words)
        return {"state": "right" if ok else "wrong", "checks": [{"name": "MANQUE", "want": label, "got": missing[:120], "ok": bool(ok)}], "note": "" if ok else "Il manque autre chose."}
    if missing is not None and not any(said(text, c["name"]) for c in case["checks"]) and not (case["kind"] == "code" and code_of(text)):
        return {"state": "wrong", "checks": [], "note": "Il dit qu'une donnée manque (« {} ») : elles y sont toutes.".format(missing[:120])}
    if case["kind"] == "code":
        code = code_of(text)
        if not code:
            return {"state": "unread", "checks": [], "note": "Aucun code trouvé dans la réponse."}
        why = screen(code)
        return {"state": "refused" if why else "to_run", "checks": [], "note": "Code non lancé : {}.".format(why) if why else ""}
    checks, seen, notes = [], 0, []
    for c in case["checks"]:
        raw = said(text, c["name"])
        found = values(raw) if raw else []
        seen += bool(found)
        got = min(found, key=lambda v: abs(v - c["value"])) if found else None
        ok = got is not None and near(got, c["value"], c["tol"])
        checks.append({"name": c["name"], "want": c["value"], "unit": c.get("unit", ""), "tol": c["tol"], "got": got, "ok": ok})
        for value, why in c.get("slips", []):  # a wrong value that says which mistake was made
            if found and not ok and why not in notes and any(near(v, value, max(c["tol"], 1)) for v in found):
                notes.append(why)
    if not seen:
        return {"state": "unread", "checks": checks, "note": "Aucune ligne « REPONSE » dans sa réponse."}
    return {"state": "right" if all(c["ok"] for c in checks) else "wrong", "checks": checks, "note": " ".join(notes)}
