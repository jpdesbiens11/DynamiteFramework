"""« Banc d'essai » (0.8.0, D-F-065): the routes. Reading for every member of the Space; writing for its editors, with a line in the journal.
The server judges numbers and words; it NEVER runs code: a function written by a model is tried on the computer of a person (bench_kit.py), or judged by one."""
import ast
import datetime as dt
import json
import re

from core import audit, db, edits, permissions
from core.errors import ApiError
from core.files import RawFile

from . import bench, bench_cases, bench_kit, bench_read, bench_tool

NAMES = {"ladder": "Échafaudage", "step": "Étage", "title": "Titre", "adds": "Ce que l'étage ajoute", "kind": "Ce qu'il doit donner", "prompt": "La question", "checks": "La réponse connue",
         "tests": "Les essais du code", "solution": "Comment on y arrive", "source": "D'où vient la réponse", "inside": "Reste au bureau", "archived": "Archivé", "name": "Nom du modèle",
         "place": "Où il tourne", "local": "Sur un poste de l'entreprise", "option_id": "Option de Forge", "note": "Note"}
TEXTS = {"ladder": 60, "title": 120, "adds": 80, "prompt": 12000, "tests": 8000, "solution": 3000, "source": 400, "name": 120, "place": 80, "note": 1000}
NEEDED = {"ladder": "donnez un nom à l'échafaudage, ex. « Nos cas ».", "title": "dites le cas en quelques mots.", "prompt": "écrivez la question comme le modèle la recevra.",
          "source": "dites d'où vient la réponse : un calcul à la main, un résultat publié, un cas déjà vérifié.", "name": "écrivez le nom exact du modèle."}
ROOM = bench_tool.ROOM
AT_ONCE = 400


def _space(ctx, minimum="reader"):
    from .tests_api import space
    return space(ctx, minimum)


def _log(ctx, pid, action, kind, item, details=None):
    audit.log_action(ctx.conn, ctx.user["id"], "testing_bench_" + action, "testing_bench_" + kind, item["id"], dict({"code": item["code"]}, **(details or {})), ctx.ip, project_id=pid)


def _number(value, label, lo, hi, whole=False, needed=True):
    from modules.headframe.crud import Col, _number as read
    return read(Col(label, "int" if whole else "num", lo=lo, hi=hi, required=needed), value)


def _date(value):
    from modules.headframe.crud import Col, _date as read
    return read(Col("Date", "date", required=True), value or dt.date.today().isoformat())


def _one(ctx, pid, kind):
    """The case or the model of the address, even set aside."""
    found = (bench.cases if kind == "cases" else bench.models)(ctx.conn, pid, True)
    item = next((r for r in found if str(r["number"]) == ctx.params["number"]), None)
    if item is None:
        raise ApiError(404, "{}-{} introuvable dans ce Space. Correctif : revenez au banc d'essai.".format("CAS" if kind == "cases" else "MOD", ctx.params["number"]))
    return item


def _next(ctx, pid, table):
    count, last = ctx.conn.execute("SELECT COUNT(*), COALESCE(MAX(number), 0) FROM testing_bench_{} WHERE project_id = ?".format(table), (pid,)).fetchone()
    if count >= bench.LIMITS[table]:
        raise ApiError(409, "{} au maximum dans un Space. Correctif : archivez ce qui ne sert plus, ou changez ce qui existe.".format(bench.LIMITS[table]))
    return last + 1


def _insert(ctx, table, values):
    now = db.utc_now()
    values = dict(values, created_by=ctx.user["id"], created_at=now)
    if table != "tries":
        values.update(updated_by=ctx.user["id"], updated_at=now)
    return ctx.conn.execute("INSERT OR IGNORE INTO testing_bench_{} ({}) VALUES ({})".format(table, ", ".join(values), ", ".join("?" * len(values))), list(values.values()))


# ---------------------------------------------------------------- what a person writes
def _texts(body, out):
    for key, limit in TEXTS.items():
        if key in body:
            text = str(body[key] or "").replace("\r\n", "\n").strip()
            text = text if key in ("prompt", "tests", "solution", "note") else " ".join(text.split())
            if len(text) > limit:
                raise ApiError(400, "« {} » : {} caractères, {} au maximum. Correctif : raccourcissez.".format(NAMES[key], len(text), limit))
            if key in NEEDED and not text:
                raise ApiError(400, "« {} » est vide. Correctif : {}".format(NAMES[key], NEEDED[key]))
            out[key] = text
    for key in ("inside", "archived", "local"):
        if key in body:
            out[key] = 1 if body[key] in (True, 1, "1") else 0
    return out


def _checks(kind, raw):
    """The answer known, as a person wrote it: [{name, value, tol, unit}], or the datum that is missing and the words that say it."""
    raw = [r for r in raw if isinstance(r, dict)] if isinstance(raw, list) else []
    if kind == "code":
        return []
    if kind == "missing":
        label = " ".join(str((raw or [{}])[0].get("label") or "").split())[:120]
        words = (raw or [{}])[0].get("words") or ""
        words = [w.strip()[:40] for w in (words if isinstance(words, list) else str(words).split(",")) if str(w).strip()][:12]
        if not label or not words:
            raise ApiError(400, "Le piège n'est pas complet. Correctif : dites quelle donnée manque, et les mots qui la nomment, séparés par des virgules (ex. « conductiv, k »).")
        return [{"name": "MANQUE", "label": label, "words": words}]
    out = []
    for r in raw[:12]:
        name = str(r.get("name") or "").strip().upper()
        if not re.fullmatch(r"[A-Z][A-Z0-9]{0,11}", name) or name == "MANQUE" or name in [c["name"] for c in out]:
            raise ApiError(400, "Nom de valeur « {} » refusé. Correctif : des lettres et des chiffres, sans espace ni accent, une seule fois chacun (ex. TMAX).".format(name[:20]))
        out.append({"name": name, "value": _number(r.get("value"), "Valeur de {}".format(name), -1e15, 1e15), "tol": _number(r.get("tol") if r.get("tol") not in (None, "") else 1, "Écart permis de {} (%)".format(name), 0, 50),
                    "unit": " ".join(str(r.get("unit") or "").split())[:20], "slips": [[_number(s[0], "Erreur connue de {}".format(name), -1e15, 1e15), str(s[1])[:200]] for s in r.get("slips") or [] if isinstance(s, list) and len(s) == 2][:6]})
    if not out:
        raise ApiError(400, "Aucune réponse connue. Correctif : ajoutez au moins une valeur, avec son écart permis.")
    return out


def _tests(text):
    lines = [t.strip() for t in text.split("\n") if t.strip()]
    for n, line in enumerate(lines, 1):
        try:
            tree = ast.parse(line)
        except (SyntaxError, ValueError) as exc:
            raise ApiError(400, "Essai {} illisible : {}. Correctif : une ligne de Python par essai, ex. « assert proche(flux(45, 12, 86, 31), 206250) ».".format(n, getattr(exc, "msg", exc)))
        if not any(isinstance(node, ast.Assert) for node in ast.walk(tree)):
            raise ApiError(400, "Essai {} sans vérification. Correctif : il doit contenir « assert », ex. « assert proche(f(2), 4) ».".format(n))
        why = bench_read.screen(line)  # it runs on the computers of colleagues too
        if why:
            raise ApiError(400, "Essai {} refusé : {}. Correctif : un essai calcule et compare, rien d'autre.".format(n, why))
    if not lines:
        raise ApiError(400, "Aucun essai pour juger le code. Correctif : écrivez au moins une ligne, ex. « assert proche(f(2), 4) ».")
    return "\n".join(lines)


def _case_values(body, current=None):
    out = _texts(body, {})
    was = current or {}
    if "kind" in body:
        if body["kind"] not in bench.KINDS:
            raise ApiError(400, "« {} » inconnu. Correctif : {}.".format(str(body["kind"])[:20], ", ".join(bench.KINDS)))
        out["kind"] = body["kind"]
    kind = out.get("kind", was.get("kind"))
    if "checks" in body or "kind" in out:
        out["checks"] = _checks(kind, body.get("checks", was.get("checks")))
    if kind == "code" and ("tests" in out or "kind" in out):
        out["tests"] = _tests(out.get("tests", was.get("tests", "")))
    if "step" in body:
        out["step"] = _number(body["step"], "Étage", 1, 999, True)
    return out


def _question(c):
    """What a model is asked and how it is judged: when this changes, the tries of before no longer count."""
    return [c["kind"], c["prompt"], c["tests"] if c["kind"] == "code" else "", [{k: v for k, v in check.items() if k != "slips"} for check in c["checks"]]]


# ---------------------------------------------------------------- the scaffolds
def api_board(ctx):
    """GET /bench?space=KEY"""
    pid, key = _space(ctx)
    ladders, models = bench.board(ctx.conn, pid)
    for lad in ladders:
        lad["steps"] = [{k: c[k] for k in ("number", "code", "rank", "step", "title", "adds", "picto", "kind", "inside", "rev")} for c in lad["steps"]]
    from modules.headframe import model
    aside = [dict({k: r[k] for k in ("number", "code")}, title=r.get("title") or r["name"]) for r in bench.cases(ctx.conn, pid, True) + bench.models(ctx.conn, pid, True) if r["archived"]]
    return {"space": key, "ladders": ladders, "models": models, "aside": aside, "states": bench.STATES, "levels": bench.LEVELS, "kinds": bench.KINDS,
            "can_edit": permissions.project_role(ctx.conn, ctx.user, pid) != "reader", "currency": model.build(ctx.conn, pid)["settings"]["currency"],
            "ready": [{"name": name, "what": what, "steps": [{k: c[k] for k in ("title", "adds", "picto", "kind")} for lad, _n, c in bench_cases.all_steps() if lad == name]}
                      for name, what in bench_cases.LADDERS] if not ladders else [],
            "options": [[o["id"], "{} · {}".format(o["code"], o["name"])] for o in bench.options(ctx.conn, pid).values() if o["status"] != "dropped"]}


def start(ctx, pid):
    """The two scaffolds that are ready, put up once: a case already there, even archived, is left as it is."""
    have = {r["base_key"] for r in bench.cases(ctx.conn, pid, True)}
    added = 0
    for ladder, n, c in bench_cases.all_steps():
        if c["key"] not in have:
            _insert(ctx, "cases", dict({k: c[k] for k in ("title", "adds", "picto", "kind", "prompt", "tests", "solution", "source")}, project_id=pid, number=_next(ctx, pid, "cases"),
                                       base_key=c["key"], ladder=ladder, step=n, checks=json.dumps(c["checks"], ensure_ascii=False)))
            added += 1
    return added


def api_start(ctx):
    pid, key = _space(ctx, "editor")
    added = start(ctx, pid)
    if added:
        audit.log_action(ctx.conn, ctx.user["id"], "testing_bench_started", "project", pid, {"space": key, "cases": added}, ctx.ip, project_id=pid)
    return {"added": added}


# ---------------------------------------------------------------- a case
def api_case(ctx):
    """GET /bench/cases/n: the question as it is copied, the answer, and what each model answered, the last tries first."""
    pid, key = _space(ctx)
    c = _one(ctx, pid, "cases")
    tries = [dict(t, checks=json.loads(t["checks"]), old=t["rev"] != c["rev"]) for t in ctx.conn.execute(
        "SELECT t.*, m.number AS model, m.name AS model_name, u.display_name AS judge FROM testing_bench_tries t JOIN testing_bench_models m ON m.id = t.model_id "
        "LEFT JOIN users u ON u.id = t.judged_by WHERE t.case_id = ? AND m.archived = 0 ORDER BY t.id DESC LIMIT 200", (c["id"],))]
    for t in tries:
        for k in ("model_id", "case_id", "created_by", "judged_by", "run"):
            t.pop(k)
    live = [r for r in bench.cases(ctx.conn, pid) if r["ladder"] == c["ladder"]]
    i = next((i for i, r in enumerate(live) if r["id"] == c["id"]), None)
    return {"space": key, "case": dict({k: c[k] for k in c if k not in ("project_id", "created_by", "updated_by")}, asked=bench_cases.asked(c)), "tries": tries,
            "before": live[i - 1]["number"] if i else None, "after": live[i + 1]["number"] if i is not None and i + 1 < len(live) else None,
            "check": bench_kit.by_hand(c) if c["kind"] == "code" else ""}


def api_case_create(ctx):
    pid, _key = _space(ctx, "editor")
    body = dict({"ladder": bench.OWN, "kind": "number", "title": "", "prompt": "", "source": ""}, **ctx.body)
    values = _case_values(body)
    steps = [c["step"] for c in bench.cases(ctx.conn, pid) if c["ladder"] == values["ladder"]]
    values.setdefault("step", max(steps, default=0) + 1)
    values.pop("archived", None)
    number = _next(ctx, pid, "cases")
    item = {"id": _insert(ctx, "cases", dict({k: v for k, v in values.items() if k not in ("name", "place", "note", "local", "checks")}, project_id=pid, number=number,
                                             checks=json.dumps(values["checks"], ensure_ascii=False))).lastrowid, "code": "CAS-{}".format(number)}
    _log(ctx, pid, "case_created", "case", item, {"title": values["title"]})
    return {"number": number, "code": item["code"]}


def api_case_update(ctx):
    was = edits.take(ctx)
    pid, _key = _space(ctx, "editor")
    c = _one(ctx, pid, "cases")
    edits.check(ctx.conn, was, ctx.body, c, NAMES, c["updated_by"])
    values = {k: v for k, v in _case_values(ctx.body, c).items() if k not in ("name", "place", "note", "local") and v != c[k]}
    if not values:
        return {"ok": True, "rev": c["rev"]}
    rev = c["rev"] + (_question(dict(c, **values)) != _question(c))
    saved = dict(values, rev=rev, updated_by=ctx.user["id"], updated_at=db.utc_now())
    if "checks" in saved:
        saved["checks"] = json.dumps(saved["checks"], ensure_ascii=False)
    ctx.conn.execute("UPDATE testing_bench_cases SET {} WHERE id = ?".format(", ".join(k + " = ?" for k in saved)), list(saved.values()) + [c["id"]])
    _log(ctx, pid, "case_updated", "case", c, {"fields": sorted(values), "rev": rev})
    return {"ok": True, "rev": rev}


# ---------------------------------------------------------------- a model
def _model_values(ctx, pid, body):
    out = {k: v for k, v in _texts(body, {}).items() if k in ("name", "place", "note", "local", "archived")}
    if "option_id" in body:
        out["option_id"] = None
        if body["option_id"] not in (None, "", 0):
            out["option_id"] = _number(body["option_id"], "Option de Forge", 1, 1e12, True)
            if out["option_id"] not in bench.options(ctx.conn, pid):
                raise ApiError(400, "Option de Forge « {} » introuvable dans ce Space. Correctif : choisissez-la dans la liste.".format(str(body["option_id"])[:20]))
    return out


def api_model_create(ctx):
    pid, _key = _space(ctx, "editor")
    values = _model_values(ctx, pid, dict({"name": ""}, **ctx.body))
    values.pop("archived", None)
    same = next((m for m in bench.models(ctx.conn, pid) if (m["name"].lower(), m["place"].lower()) == (values["name"].lower(), values.get("place", "").lower())), None)
    if same:
        raise ApiError(409, "« {} » est déjà au banc ({}). Correctif : ouvrez-le, ou dites où l'autre tourne.".format(values["name"], same["code"]))
    number = _next(ctx, pid, "models")
    item = {"id": _insert(ctx, "models", dict(values, project_id=pid, number=number)).lastrowid, "code": "MOD-{}".format(number)}
    _log(ctx, pid, "model_created", "model", item, {"name": values["name"]})
    return {"number": number, "code": item["code"]}


def api_model_update(ctx):
    was = edits.take(ctx)
    pid, _key = _space(ctx, "editor")
    m = _one(ctx, pid, "models")
    edits.check(ctx.conn, was, ctx.body, m, NAMES, m["updated_by"])
    values = {k: v for k, v in _model_values(ctx, pid, ctx.body).items() if v != m[k]}
    if values:
        saved = dict(values, updated_by=ctx.user["id"], updated_at=db.utc_now())
        ctx.conn.execute("UPDATE testing_bench_models SET {} WHERE id = ?".format(", ".join(k + " = ?" for k in saved)), list(saved.values()) + [m["id"]])
        _log(ctx, pid, "model_updated", "model", m, {"fields": sorted(values)})
    return {"ok": True}


def api_model_forge(ctx):
    """POST /bench/models/n/forge: its right answers, written in a measure of the option of Forge. A person gives the value to reach, and concludes there (D-F-019)."""
    from . import measures
    pid, _key = _space(ctx, "editor")
    m = _one(ctx, pid, "models")
    if not m["option_id"]:
        raise ApiError(409, "{} n'est relié à aucune option de Forge. Correctif : choisissez son option, puis recommencez.".format(m["code"]))
    row = next((r for r in bench.board(ctx.conn, pid)[1] if r["number"] == m["number"]), None)
    if row is None or not row["total"]:
        raise ApiError(409, "{} n'a encore aucune réponse jugée. Correctif : essayez-le d'abord.".format(m["code"]))
    value, label = round(100.0 * row["right"] / row["total"], 1), "Banc d'essai {} : {} sur {}".format(m["code"], row["right"], row["total"])
    ctx.body.clear()
    ctx.body.update(kind="option", target=m["option_id"])
    code = measures.api_create(ctx)["code"]
    found = next(r for r in measures.rows(ctx.conn, pid) if r["code"] == code)
    if any(s["label"] == label and s["value"] == value for s in found["samples"]):
        return {"code": code, "already": True, "value": value}
    ctx.params["code"] = code
    ctx.body.clear()
    ctx.body.update(side="after", date=dt.date.today().isoformat(), value=value, label=label)
    measures.api_sample(ctx)
    return {"code": code, "already": False, "value": value}


# ---------------------------------------------------------------- an answer
def api_try(ctx):
    """POST /bench/tries {model, case, answer, seconds}: an answer a person pasted. Numbers are judged at once; code waits for a person."""
    pid, _key = _space(ctx, "editor")
    m = next((m for m in bench.models(ctx.conn, pid) if str(m["number"]) == str(ctx.body.get("model"))), None)
    c = next((c for c in bench.cases(ctx.conn, pid) if str(c["number"]) == str(ctx.body.get("case"))), None)
    if m is None or c is None:
        raise ApiError(400, "{} introuvable au banc. Correctif : choisissez-le dans la liste.".format("Modèle" if m is None else "Cas"))
    answer = str(ctx.body.get("answer") or "").strip()
    if not answer:
        raise ApiError(400, "La réponse est vide. Correctif : collez la réponse entière du modèle.")
    got = bench_read.judge(c, answer)
    tid = _insert(ctx, "tries", {"model_id": m["id"], "case_id": c["id"], "rev": c["rev"], "date": _date(ctx.body.get("date")), "state": got["state"], "note": got["note"][:400],
                                 "checks": json.dumps(got["checks"], ensure_ascii=False), "answer": answer[:ROOM], "source": "hand",
                                 "seconds": _number(ctx.body.get("seconds"), "Secondes", 0, 1e6, False, False)}).lastrowid
    _log(ctx, pid, "try", "model", m, {"case": c["code"], "state": got["state"]})
    return dict(got, id=tid, case=c["number"], model=m["number"])


def api_try_update(ctx):
    """PATCH /bench/tries/id {state, reason} or {dropped, reason}: a person judges, or sets a try aside, and says why. Nothing is erased."""
    pid, _key = _space(ctx, "editor")
    t = ctx.conn.execute("SELECT t.*, m.number AS model, c.number AS number FROM testing_bench_tries t JOIN testing_bench_models m ON m.id = t.model_id JOIN testing_bench_cases c ON c.id = t.case_id "
                         "WHERE t.id = ? AND m.project_id = ?", (ctx.params["tid"], pid)).fetchone()
    if t is None:
        raise ApiError(404, "Cet essai n'existe pas dans ce Space. Correctif : rechargez la page.")
    reason = " ".join(str(ctx.body.get("reason") or "").split())[:400]
    values = {}
    if "state" in ctx.body:
        if ctx.body["state"] not in ("right", "wrong"):
            raise ApiError(400, "« {} » inconnu. Correctif : right (juste) ou wrong (faux).".format(str(ctx.body["state"])[:20]))
        values["state"] = ctx.body["state"]
    if "dropped" in ctx.body:
        values["dropped"] = 1 if ctx.body["dropped"] in (True, 1, "1") else 0
    if not values:
        return {"ok": True}
    if len(reason) < 5 and t["state"] != "to_run" and values.get("dropped") != 0:
        raise ApiError(400, "Dites pourquoi en quelques mots. Correctif : écrivez ce que vous avez vu dans la réponse.")
    values.update(reason=reason, judged_by=ctx.user["id"])
    ctx.conn.execute("UPDATE testing_bench_tries SET {} WHERE id = ?".format(", ".join(k + " = ?" for k in values)), list(values.values()) + [t["id"]])
    _log(ctx, pid, "try_judged", "model", {"id": t["model_id"], "code": "MOD-{}".format(t["model"])}, {"case": "CAS-{}".format(t["number"]), "before": t["state"], "state": values.get("state", t["state"]),
                                                                                                      "dropped": values.get("dropped", t["dropped"]), "reason": reason})
    return {"ok": True}


# ---------------------------------------------------------------- the file that asks everything at once
def api_kit(ctx):
    pid, key = _space(ctx)
    found = bench.cases(ctx.conn, pid)
    if not found:
        raise ApiError(409, "Aucune question au banc. Correctif : montez d'abord les deux échafaudages.")
    return RawFile(bench_kit.build(key, db.utc_now(), found).encode("utf-8"), "banc_essai_{}.py".format(key), "text/x-python; charset=utf-8")


def _whole(value, top=10 ** 9):
    return int(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= top else None


def api_import(ctx):
    """POST /bench/import {space, file}: the results written by the file. Dropped twice, they count once. Numbers are judged again here."""
    pid, key = _space(ctx, "editor")
    data = ctx.body.get("file")
    if not isinstance(data, dict) or data.get("format") != bench_tool.FORMAT or not isinstance(data.get("tries"), list) or not re.fullmatch(r"[0-9a-f]{32}", str(data.get("run"))):
        raise ApiError(400, "Ce n'est pas un fichier de résultats du banc d'essai. Correctif : déposez le fichier « banc_resultats_… .json » écrit par le programme.")
    if str(data.get("space")) != key:
        raise ApiError(409, "Ces résultats viennent du Space « {} », et vous êtes dans « {} ». Correctif : ouvrez le banc d'essai de « {} ».".format(str(data.get("space"))[:20], key, str(data.get("space"))[:20]))
    if len(data["tries"]) > AT_ONCE:
        raise ApiError(400, "{} réponses d'un coup, {} au maximum. Correctif : envoyez-les en plusieurs fois.".format(len(data["tries"]), AT_ONCE))
    date, where = _date(str(data.get("at") or "")[:10]), {str(m.get("name")): m for m in data.get("models") or [] if isinstance(m, dict)}
    by_case = {c["number"]: c for c in bench.cases(ctx.conn, pid, True)}
    have = {(m["name"], m["place"]): m for m in bench.models(ctx.conn, pid, True)}
    added = already = older = unknown = 0
    used = {}
    for t in data["tries"]:
        c = by_case.get(t.get("case")) if isinstance(t, dict) else None
        name = " ".join(str(t.get("model") or "").split())[:TEXTS["name"]] if c else ""
        if not name:
            unknown += 1
            continue
        told = where.get(str(t["model"]), {})
        place = " ".join(str(told.get("where") or "").split())[:TEXTS["place"]]
        m = have.get((name, place))
        if m is None:
            number = _next(ctx, pid, "models")
            m = have[(name, place)] = {"id": _insert(ctx, "models", {"project_id": pid, "number": number, "name": name, "place": place, "local": 1 if told.get("local") is True else 0}).lastrowid,
                                       "number": number, "code": "MOD-{}".format(number)}
        answer, rev = str(t.get("answer") or "")[:ROOM], _whole(t.get("rev")) or 0
        got = _told(c, rev, answer, t)
        seconds = t.get("seconds") if isinstance(t.get("seconds"), (int, float)) and not isinstance(t.get("seconds"), bool) and 0 <= t["seconds"] < 1e6 else None
        new = _insert(ctx, "tries", {"model_id": m["id"], "case_id": c["id"], "rev": rev, "date": date, "state": got["state"], "note": str(got["note"])[:400], "checks": json.dumps(got["checks"], ensure_ascii=False),
                                     "answer": answer, "seconds": seconds, "tokens_in": _whole(t.get("tokens_in")), "tokens_out": _whole(t.get("tokens_out")), "source": "kit", "run": data["run"],
                                     "n": _whole(t.get("n"), 1000) or 1}).rowcount > 0
        added, already, older = added + new, already + (not new), older + (new and rev != c["rev"])
        if new:
            used[m["number"]] = m
    for m in used.values():
        _log(ctx, pid, "imported", "model", m, {"run": data["run"][:8]})
    return {"added": added, "already": already, "older": older, "unknown": unknown, "models": sorted(used)}


def _told(c, rev, answer, t):
    """The verdict of a try of the file. Numbers and words: judged again here. Code: what its tests said on the computer of the person."""
    if c["kind"] != "code" and rev == c["rev"]:
        got = bench_read.judge(c, answer)
        if t.get("cut") is True and got["state"] != "right":  # stopped before the end: not a mistake, and not right either
            return {"state": "unread", "checks": [], "note": str(t.get("note") or "")}
        return got
    state = t.get("state") if t.get("state") in ("right", "wrong", "unread", "refused") else "unread"
    checks = [{"name": str(k.get("name"))[:400], "ok": k.get("ok") is True, "got": str(k.get("got") or "")[:160]} for k in t.get("checks") or [] if isinstance(k, dict)][:60]
    if state == "right" and c["kind"] == "code" and (not checks or not all(k["ok"] for k in checks)):
        state = "unread"
    return {"state": state, "checks": checks, "note": str(t.get("note") or "")}
