"""Where an AI helps most (0.2.0, D-F-016, JP: « évaluer dans quelle section du framework d'une entreprise l'utilisation de l'IA est
la plus avantageuse »): plain dictionaries in, figures out.

  ground     five answers per step, 0 (no) to 2 (yes) -> 0-100; nothing is said before the five are given;
  a « no »   to the data, the check or the error stops everything: the step is « À préparer », whatever the total;
  advantage  value of the step (compute.rank, against the best step) x ground: a rich step on bad ground, or the reverse, waits;
  a function of the company is worth its best steps, as many as a wave takes, on 100 (0.2.1, D-F-024): cut in eight steps instead of
  three, it stays where it was.
The questions shorten the criteria of Brynjolfsson and Mitchell (Science, 2017); the scale and the limits below are a home choice.
"""
from . import labels as L

KEYS = tuple(f[0] for f in L.FIT)


def ground(step):
    """{score, answered, blocked: [keys], verdict, help}: score is None until the five answers are there."""
    answers = {k: step.get(k) for k in KEYS}
    given = [v for v in answers.values() if v is not None]
    blocked = [k for k in L.FIT_FIRST if answers[k] == 0]
    if len(given) < len(KEYS):
        return {"score": None, "answered": len(given), "blocked": blocked, "verdict": "", "help": ""}
    score = round(100 * sum(given) / (2 * len(KEYS)))
    verdict = "blocked" if blocked else "good" if score >= L.FIT_GOOD else "careful" if score >= L.FIT_CAREFUL else "low"
    if verdict in ("blocked", "low"):
        form = "human"
    else:  # work that repeats, is checked at once and forgives an error can run by itself between two approvals
        alone = answers["fit_repeat"] == 2 and answers["fit_check"] == 2 and answers["fit_error"] >= 1
        form = "agent" if alone and step.get("leaves") != "nothing" else "assistant"  # what the experts keep never runs by itself (0.3.0, D-F-028)
    return {"score": score, "answered": len(given), "blocked": blocked, "verdict": verdict, "help": form}


def advantages(steps):
    """Adds to each step {ground, relative, advantage}: relative = value against the best step (0-100), None while its value is unknown."""
    best = max([s["value"] or 0 for s in steps] or [0])
    for s in steps:
        s["ground"] = ground(s)
        s["relative"] = None if s["value"] is None else round(100 * s["value"] / best) if best else 0
        s["advantage"] = round(s["relative"] * s["ground"]["score"] / 100) if None not in (s["ground"]["score"], s["relative"]) and s["ground"]["verdict"] != "blocked" else None


def functions(steps, runs, limit):
    """The functions of the company, the most advantageous first. runs: {step id: times a year} for the hours spent today; limit: the steps
    of a wave -- a function with fewer has less to give, the missing ones count for nothing. Its advantage is None when none of its steps rated has a
    known value."""
    groups = {}
    for s in steps:
        g = groups.setdefault(s["area"], {"area": s["area"], "steps": [], "rated": 0, "good": 0, "blocked": 0, "hours": None, "_best": [], "_ground": []})
        g["steps"].append(s["id"])
        spent = s["hours"]["before"] * runs[s["id"]] if s["hours"]["before"] and runs.get(s["id"]) else None
        if spent is not None:
            g["hours"] = round((g["hours"] or 0) + spent, 1)
        if s["ground"]["score"] is None:
            continue
        g["rated"] += 1
        g["good"] += s["ground"]["verdict"] == "good"
        g["blocked"] += s["ground"]["verdict"] == "blocked"
        g["_ground"].append(s["ground"]["score"])
        if s["relative"] is not None:
            g["_best"].append(s["advantage"] or 0)
    out = []
    for g in groups.values():
        marks, best = g.pop("_ground"), sorted(g.pop("_best"), reverse=True)[:limit]
        out.append(dict(g, ground=round(sum(marks) / len(marks)) if marks else None, advantage=round(sum(best) / limit) if best or not g["rated"] else None))
    return sorted(out, key=lambda g: (g["rated"] == 0, g["advantage"] is None, -(g["advantage"] or 0), g["area"]))
