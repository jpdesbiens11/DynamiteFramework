"""The challenges of the company (0.6.0, D-F-039, JP: « les défis actuels d'une compagnie de logiciel de Simulation… je veux les voir dans dynamiteframework svp.
pour aligner les analyses et les solutions chiffrées en conséquence »): the page that stands before the seven phases.

  challenge   what happens to the company, how strong the wind blows (1 to 5, or not judged yet), and when it arrives;
  fact        what is known of it, with its source and how sure it is; a question is a fact that waits for its text;
  answer      what already stands on the site and answers it: processes, steps, pilots, tools, trainings. Nothing is copied: a figure shown beside a
              challenge is the figure of the branch (branches.facts), and a step that two lines name is counted once;
  both ways   a challenge that nothing answers, and a process or a pilot that answers none, are both said: an analysis and a work plan that do not
              speak of the same thing are two documents, not a strategy.
"""
from core.errors import ApiError

from . import labels as L
from .branches import together

ANSWERS = (("processes", "process_id"), ("steps", "step_id"), ("pilots", "pilot_id"), ("tools", "tool_id"), ("trainings", "training_id"))


def check_fact(values):
    """A question, or what is known; a page has a real address; « lu » says where."""
    if not values.get("question") and not values.get("text"):
        raise ApiError(400, "Une question ou un fait est obligatoire. Correctif : écrivez la question à poser, ou ce qu'on sait déjà.")
    url = values.get("url") or ""
    if url and not url.lower().startswith(("https://", "http://")):
        raise ApiError(400, "Adresse « {} » : elle commence par https://. Correctif : copiez-la depuis votre navigateur.".format(url[:60]))
    if values.get("text") and values.get("level") in ("read", "extract") and not (url or values.get("source")):
        raise ApiError(400, "« {} » sans source. Correctif : dites où (un titre ou une adresse), ou choisissez « {} ».".format(L.EVIDENCE[values["level"]], L.EVIDENCE["guess"]))


def answer(conn, pid, challenge_id, body):
    """The lists given replace the lists kept (api._links)."""
    for key, column in ANSWERS:
        if key not in body:
            continue
        wanted = body[key] if isinstance(body[key], list) else []
        try:
            wanted = list(dict.fromkeys(int(x) for x in wanted))
        except (TypeError, ValueError, OverflowError):
            wanted = [-1]
        known = {r[0] for r in conn.execute("SELECT id FROM headframe_{} WHERE project_id = ? AND archived = 0".format(key), (pid,))}
        if set(wanted) - known:
            raise ApiError(400, "Une des réponses est introuvable dans ce Space (archivée ?). Correctif : choisissez dans la liste.")
        conn.execute("DELETE FROM headframe_answers WHERE challenge_id = ? AND {} IS NOT NULL".format(column), (challenge_id,))
        conn.executemany("INSERT INTO headframe_answers (project_id, challenge_id, {}) VALUES (?, ?, ?)".format(column), [(pid, challenge_id, i) for i in wanted])


def figures(data, known, rows):
    """What the answers of these challenges are worth, each step counted once: a year of hours and of money, what is measured, what is proven; the delay of
    each process; the budget of the pilots, apart. None when nothing that can be counted answers them."""
    processes = {i for c in rows for i in c["processes"]}
    steps = [e for e in data["steps"] if e["id"] in {i for c in rows for i in c["steps"]} and e["process_id"] not in processes]
    runs = {p["id"]: p["runs_per_year"] for p in data["processes"]}
    parts = [known["processes"][p["id"]] for p in data["processes"] if p["id"] in processes]
    lead = [f["lead"] for f in parts if f["lead"]["before"] is not None or f["lead"]["target"] is not None]
    for e in steps:
        fact, n = known["steps"][e["id"]], runs[e["process_id"]]
        today = fact["hours"]["today"]
        parts.append(dict(fact, year=dict(fact["year"], today=None if today is None or n is None else round(today * n, 1))))
    budget = [p["budget"] for p in data["pilots"] if p["id"] in {i for c in rows for i in c["pilots"]} and p["budget"] is not None]
    if not parts and not budget:
        return None
    return dict(together(parts), lead=lead, parts=len(parts), budget=round(sum(budget), 2) if budget else None)


def _reply(data, c):
    """planned: it is on the site; doing: a wave, a pilot or a training has started; proven: Testing concluded one of its gains."""
    if not any(c[key] for key, _ in ANSWERS):
        return "none"
    if c["figures"] and c["figures"]["proof"]:
        return "proven"
    steps = [e for e in data["steps"] if e["id"] in c["steps"] or e["process_id"] in c["processes"]]
    started = (any(e["wave_status"] in ("active", "done") for e in steps) or any(p["stage"] in ("running", "done") for p in data["pilots"] if p["id"] in c["pilots"])
               or any(t["status"] in ("running", "done") for t in data["trainings"] if t["id"] in c["trainings"]))
    return "doing" if started else "planned"


def attach(conn, pid, data, known):
    """Writes on every challenge its answers, its figures and how well it is known; gives back what the page says of them all. known: branches.facts(data)."""
    live = {key: {r["id"] for r in data[key]} for key, _ in ANSWERS}
    links = {}
    for r in conn.execute("SELECT * FROM headframe_answers WHERE project_id = ? ORDER BY id", (pid,)):
        for key, column in ANSWERS:
            if r[column] in live[key]:  # an answer that was archived is no answer any more, and comes back with it
                links.setdefault((r["challenge_id"], key), []).append(r[column])
    rows = data["challenges"]
    data["facts"] = [f for f in data["facts"] if f["challenge_id"] in {c["id"] for c in rows}]
    for f in data["facts"]:
        f["open"] = not f["text"]
    for c in rows:
        mine = [f for f in data["facts"] if f["challenge_id"] == c["id"]]
        said = [f["level"] for f in mine if not f["open"]]
        c.update({key: links.get((c["id"], key), []) for key, _ in ANSWERS})
        c["evidence"] = {"solid": sum(1 for v in said if v in L.SOLID), "extract": said.count("extract"), "guess": said.count("guess"), "open": len(mine) - len(said)}
        c["figures"] = figures(data, known, [c])
        c["reply"] = _reply(data, c)
    when = list(L.HORIZONS)
    rows.sort(key=lambda c: (c["force"] is None, -(c["force"] or 0), when.index(c["horizon"]), c["number"]))
    steps = {e["id"]: e["process_id"] for e in data["steps"]}
    told = {i for c in rows for i in c["processes"]} | {steps[i] for c in rows for i in c["steps"]}
    shown = {i for c in rows for i in c["pilots"]}
    return {"count": len(rows), "answered": sum(1 for c in rows if c["reply"] != "none"), "strong": [c["code"] for c in rows if (c["force"] or 0) >= L.STRONG],
            "bare": [c["code"] for c in rows if c["reply"] == "none"], "open": sum(1 for f in data["facts"] if f["open"]),
            "figures": figures(data, known, rows) if rows else None,  # a process that answers two challenges is there once
            "idle": {"processes": [p["id"] for p in data["processes"] if p["id"] not in told], "pilots": [p["id"] for p in data["pilots"] if p["id"] not in shown and p["process_id"] not in told]}
            if rows else {"processes": [], "pilots": []}}
