"""Where each step of a process stands on the building site (0.2.0, D-F-019, JP: « gérer les preuves de concepts et le déploiement »; 0.4.0, D-F-033,
JP: « les étapes de l'espace/module doivent être chronologique comme les étapes d'un chantier de construction »).

  1 Relevé -> 2 Plans -> 3 Budget -> 4 Sécurité -> 5 Pièce témoin -> 6 Travaux -> 7 Réception        (labels.SITE)
  ok done · doing under way · todo to do · stop blocked · skip not needed for this step

Nothing is typed here. A phase holds a few checks, each one reads what the other pages already say and names the page that settles it. A
phase is done when all of them are; until then it speaks with the first one that is left, a blocked one before the others.
"""
from . import labels as L, reality


def _codes(rows, limit=3):
    return ", ".join(r["code"] for r in rows[:limit]) + ("…" if len(rows) > limit else "")


def _check(state, text, page, focus=""):
    return {"state": state, "text": text, "page": page, "focus": focus}


def _undescribed(e):
    return _check("todo", "Activités à décrire", "tree", e["code"])


def _known(e, acts, check):
    """« Not needed » is read on the target: a step whose activities are not written yet has none, and an unknown is never settled (0.2.1, D-F-026)."""
    return check if acts or check["state"] != "skip" else _undescribed(e)


# ---------- 1. the survey ----------
def _today(e, process, acts):
    if not acts:
        return _undescribed(e)
    blind = [a for a in acts if a["actor_before"] != "none" and a["hours_before"] is None]
    if blind:
        return _check("doing", "{} : heures d'aujourd'hui à donner".format(_codes(blind)), "compare", blind[0]["code"])
    if process["runs_per_year"] is None:
        return _check("doing", "{} : combien de fois par an\u00a0?".format(process["code"]), "tree", process["code"])
    return _check("ok", "{} activité(s) et leurs heures".format(len(acts)), "compare", acts[0]["code"])


# ---------- 2. the plans ----------
def _fit(e):
    g = e["ground"]
    if g["verdict"] == "blocked":
        return _check("stop", L.FIT_FIRST[g["blocked"][0]], "fit", e["code"])
    if g["score"] is None:
        return _check("doing" if g["answered"] else "todo", "{} réponse(s) sur 5".format(g["answered"]) if g["answered"] else "Cinq questions à répondre", "fit", e["code"])
    return _check("ok", "{} · {}\u00a0%".format(L.FIT_VERDICTS[g["verdict"]], g["score"]), "fit", e["code"])


def _leaves(e):
    """What may be given outside (0.3.0, D-F-028)."""
    if not e["leak"]:
        return _check("skip", "", "fit", e["code"])
    return _check("doing" if e["leak"] == "undecided" else "stop", L.LEAKS[e["leak"]], "fit", e["code"])


def _target(e, acts):
    """Who will act, how long, with what, and who checks what an AI does."""
    if not acts:
        return _undescribed(e)
    for state, text, rows in (
            ("stop", "{} : personne ne vérifie l'IA", [a for a in acts if a["ai_acts"] and not a["checkpoint"]]),
            ("todo", "{} : heures de la cible à donner", [a for a in acts if a["actor_after"] != "none" and a["hours_after"] is None]),
            ("todo", "{} : avec quel outil\u00a0?", [a for a in acts if a["actor_after"] in ("both", "ai", "auto") and not a["tools_after"]])):
        if rows:
            return _check(state, text.format(_codes(rows)), "compare", rows[0]["code"])
    return _check("ok", "cible dessinée", "compare", acts[0]["code"])


# ---------- 3. the budget and the schedule ----------
def _tool(tools, options, lost, acts):
    """New tools of the target. A tool is settled when it is in use, or when one option was kept for it. lost: the tools of the target given up since:
    its hours still count on them."""
    if lost:
        user = next(a for a in acts if lost[0]["id"] in a["tools_after"])
        return _check("todo", "{} : abandonné, à remplacer dans la cible".format(_codes(lost)), "compare", user["code"])
    if not tools:
        return _check("skip", "aucun nouvel outil", "tools")
    chosen = {o["tool_id"] for o in options if o["status"] == "chosen"}
    waiting = [t for t in tools if t["status"] == "idea" and t["id"] not in chosen]
    if not waiting:
        return _check("ok", _codes(tools), "tools", tools[0]["code"])
    compared = [o for o in options if o["status"] == "idea" and o["tool_id"] in {t["id"] for t in waiting}]
    if compared:
        rivals = {o["tool_id"] for o in compared}
        return _check("doing", "{} : {} option(s) à comparer".format(_codes([t for t in waiting if t["id"] in rivals]), len(compared)), "options", compared[0]["code"])
    unknown = [t for t in waiting if t["annual"] is None]
    if unknown:
        return _check("todo", "Comparez les options de {}".format(_codes(unknown)), "tools", unknown[0]["code"])
    return _check("todo", "À essayer ou à adopter : {}".format(_codes(waiting)), "tools", waiting[0]["code"])  # its cost is known: only its status is left


def _placed(e, waves):
    w = waves.get(e["wave_id"])
    return _check("ok", w["code"], "priorities", w["code"]) if w else _check("todo", "Dans aucune vague", "priorities", e["code"])


# ---------- 4. safety ----------
def _of(e, rows):
    """What is said of this step, or of its process as a whole."""
    return [r for r in rows if r["step_id"] == e["id"] or (r["step_id"] is None and r["process_id"] == e["process_id"])]


def _risk(mine):
    def check(state, text, rows):
        return _check(state, text, "fmea" if rows[0]["code"].startswith("D-") else "risks", rows[0]["code"])

    if not mine:
        return _check("todo", "Aucun risque noté", "risks")
    failed = [r for r in mine if r["control"] == "failed"]
    if failed:
        return check("stop", "{} : l'essai a échoué".format(_codes(failed)), failed)
    naked = [r for r in mine if r["high"] and r["control"] != "passed"]
    if naked:
        return check("doing" if all(r["control"] == "todo" for r in naked) else "todo", "{} à prouver par un essai".format(_codes(naked)), naked)
    unrated = [r for r in mine if r.get("ap", "-") == ""]  # FGA-4: a row of the DFMEA nobody has rated
    if unrated:
        return check("todo", "{} à coter (gravité, occurrence, détection)".format(_codes(unrated)), unrated)
    return check("ok", "{} risque(s), aucun élevé sans preuve".format(len(mine)), mine)


# ---------- 5. the sample room ----------
def _pilot(pilots, uses_ai):
    """Of several demonstrations of a step, the most advanced one speaks: extended, under way, being prepared, then stopped."""
    if not pilots:
        return _check("todo", "Aucun projet pilote ne démontre cette étape", "pilots") if uses_ai else _check("skip", "Pas d'IA dans la cible : facultatif", "pilots")
    p = min(pilots, key=lambda x: ({"extend": 0, "": 1, "pivot": 3, "stop": 4}[x["decision"]] + (x["decision"] == "" and x["stage"] not in ("running", "done")), -x["number"]))
    if p["decision"] in ("extend", "stop", "pivot"):
        return _check({"extend": "ok", "stop": "stop", "pivot": "todo"}[p["decision"]], "{} : {}".format(p["code"], L.DECISIONS[p["decision"]].lower()), "pilots", p["code"])
    if p["stage"] in ("running", "done"):
        return _check("doing", "{} : {}".format(p["code"], "à décider" if p["stage"] == "done" else "en cours"), "pilots", p["code"])
    return _check("todo", "{} : {}".format(p["code"], L.STAGES[p["stage"]].lower()), "pilots", p["code"])


# ---------- 6. the works ----------
def _people(trainings, changed):
    if not trainings:
        return _check("todo", "Qui doit apprendre quoi\u00a0?", "training") if changed else _check("skip", "le travail des gens ne change pas", "training")
    left = [f for f in trainings if f["status"] != "done"]
    if not left:
        return _check("ok", _codes(trainings), "training", trainings[0]["code"])
    begun = any(f["status"] == "running" or f["trained"] for f in trainings)
    return _check("doing" if begun else "todo", "{} : {}".format(_codes(left), "en cours" if begun else "prévue"), "training", left[0]["code"])


def _wave(e, waves):
    w = waves.get(e["wave_id"])
    if not w:
        return _check("todo", "Dans aucune vague", "priorities", e["code"])
    return _check({"done": "ok", "active": "doing", "planned": "todo"}[w["status"]], "{} : {}".format(w["code"], L.WAVE_STATUSES[w["status"]].lower()), "priorities", w["code"])


# ---------- 7. the handover ----------
def _gain(proofs, e):
    done = [m for m in proofs if reality.settles(m)]
    if done:
        failed = [m for m in done if m["verdict"] == "failed"]
        return _check("stop" if failed else "ok", "{} : {}".format((failed or done)[0]["code"], "sous la promesse" if failed else "prouvé"), "measures", (failed or done)[0]["code"])
    if proofs:
        m = proofs[0]
        said = "{} avant, {} après".format(*m["runs"]) if m["compare"] else "{} valeur(s) après le changement".format(m["runs"][1]) if m["proves"] else "rien n'est prouvé sans l'avant"
        return _check("doing", "{} : {}".format(m["code"], said), "measures", m["code"])
    return _check("todo", "Rien n'est mesuré dans Testing", "tree", e["code"])  # « Mesurer dans Testing » is on the panel of the step


def _phase(checks):
    """Several checks as one: {state, text, page, focus} of the first one left, or of all of them once they are settled."""
    left = next((c for c in checks if c["state"] == "stop"), None) or next((c for c in checks if c["state"] in ("doing", "todo")), None)
    if left is None:
        said = [c for c in checks if c["state"] == "ok"] or [c for c in checks if c["text"]]
        return dict(said[0], text=" · ".join(c["text"] for c in said))
    begun = any(c["state"] in ("ok", "doing") for c in checks)
    return dict(left, state="doing" if left["state"] == "todo" and begun else left["state"])


def build(data):
    """{steps: [{id, code, name, area, phases: {key: phase}, checks, next, settled}], counts: {key: {state: n}}}: `next` is the phase where the
    step stands: the first one not settled, a blocked one before the others."""
    procs = {p["id"]: p for p in data["processes"]}
    waves = {w["id"]: w for w in data["waves"]}
    tools = {t["id"]: t for t in data["tools"]}
    out, counts = [], {key: dict.fromkeys(L.PHASE_STATES, 0) for key, *_ in L.SITE}
    for e in data["steps"]:
        acts = [a for a in data["activities"] if a["step_id"] == e["id"]]
        used = {t for a in acts for t in a["tools_before"]}
        target = [tools[t] for t in dict.fromkeys(t for a in acts for t in a["tools_after"])]
        new, lost = [t for t in target if t["id"] not in used], [t for t in target if t["status"] == "dropped"]
        uses_ai = any(a["ai_acts"] for a in acts)
        changed = any(a["actor_after"] != a["actor_before"] or set(a["tools_after"]) - set(a["tools_before"]) for a in acts)
        process = procs[e["process_id"]]
        checks = {"survey": {"today": _today(e, process, acts)},
                  "plans": {"fit": _fit(e), "leaves": _leaves(e), "target": _target(e, acts)},
                  "budget": {"tool": _known(e, acts, _tool(new, data["options"], lost, acts)), "placed": _placed(e, waves)},
                  "safety": {"risk": _risk(_of(e, data["risks"] + data["fmea"]))},
                  "sample": {"pilot": _known(e, acts, _pilot(_of(e, data["pilots"]), uses_ai))},
                  "works": {"people": _known(e, acts, _people(_of(e, data["trainings"]), changed)), "wave": _wave(e, waves)},
                  "handover": {"gain": _gain(reality.about(data, e), e)}}
        phases = {key: _phase(list(checks[key].values())) for key, *_ in L.SITE}
        for key, phase in phases.items():
            counts[key][phase["state"]] += 1
        stop = next((k for k in phases if phases[k]["state"] == "stop"), None)
        out.append({"id": e["id"], "code": e["code"], "name": e["name"], "area": e["area"], "process_id": e["process_id"], "phases": phases,
                    "checks": {name: check for group in checks.values() for name, check in group.items()},
                    "next": stop or next((k for k in phases if phases[k]["state"] in ("doing", "todo")), None),
                    "settled": sum(p["state"] in ("ok", "skip") for p in phases.values())})
    return {"steps": out, "counts": counts}
