"""« Déploiement » (0.2.0, D-F-019, JP: « gérer les preuves de concepts et le déploiement »): the gates that a changed step passes, from
the idea to the proven gain. Nothing is typed here: each gate reads what the other pages already say, and names the page that settles it.

  Terrain -> Outil et coût -> Preuve de concept -> Risques -> Formation -> Déploiement -> Gain prouvé
  ok done · doing under way · todo to do · stop blocked · skip not needed for this step
"""
from . import labels as L


def _codes(rows, limit=3):
    return ", ".join(r["code"] for r in rows[:limit]) + ("…" if len(rows) > limit else "")


def _gate(state, text, focus=""):
    return {"state": state, "text": text, "focus": focus}


def _known(e, acts, gate):
    """« Not needed » is read on the target: a step whose activities are not written yet has none, and an unknown is never settled (0.2.1, D-F-026)."""
    return gate if acts or gate["state"] != "skip" else dict(_gate("todo", "Activités à décrire", e["code"]), page="tree")


def _fit(e):
    g = e["ground"]
    if g["verdict"] == "blocked":
        return _gate("stop", L.FIT_FIRST[g["blocked"][0]], e["code"])
    if g["score"] is None:
        return _gate("doing" if g["answered"] else "todo", "{} réponse(s) sur 5".format(g["answered"]) if g["answered"] else "Cinq questions à répondre", e["code"])
    return _gate("ok", "{} · {}\u00a0%".format(L.FIT_VERDICTS[g["verdict"]], g["score"]), e["code"])


def _tool(e, tools, options):
    """New tools of the target. A tool is settled when it is in use, or when one option was kept for it."""
    if e["leak"] in ("alone", "outside"):
        return dict(_gate("stop", L.LEAKS[e["leak"]], e["code"]), page="fit")  # 0.3.0 (D-F-028)
    if not tools:
        return _gate("skip", "Aucun nouvel outil dans la cible")
    chosen = {o["tool_id"] for o in options if o["status"] == "chosen"}
    waiting = [t for t in tools if t["status"] == "idea" and t["id"] not in chosen]
    if not waiting:
        return _gate("ok", _codes(tools), tools[0]["code"])
    compared = [o for o in options if o["status"] == "idea" and o["tool_id"] in {t["id"] for t in waiting}]
    if compared:
        rivals = {o["tool_id"] for o in compared}
        return _gate("doing", "{} : {} option(s) à comparer".format(_codes([t for t in waiting if t["id"] in rivals]), len(compared)), compared[0]["code"])
    unknown = [t for t in waiting if t["annual_cost"] is None]
    if unknown:
        return _gate("todo", "Comparez les options de {}".format(_codes(unknown)), unknown[0]["code"])
    return _gate("todo", "À essayer ou à adopter : {}".format(_codes(waiting)), waiting[0]["code"])  # its cost is known: only its status is left


def _pilot(pilots, uses_ai):
    """Of several demonstrations of a step, the most advanced one speaks: extended, under way, being prepared, then stopped."""
    if not pilots:
        return _gate("todo", "Aucun projet pilote ne démontre cette étape") if uses_ai else _gate("skip", "Pas d'IA dans la cible : facultatif")
    p = min(pilots, key=lambda x: ({"extend": 0, "": 1, "pivot": 3, "stop": 4}[x["decision"]] + (x["decision"] == "" and x["stage"] not in ("running", "done")), -x["number"]))
    if p["decision"] in ("extend", "stop", "pivot"):
        return _gate({"extend": "ok", "stop": "stop", "pivot": "todo"}[p["decision"]], "{} : {}".format(p["code"], L.DECISIONS[p["decision"]].lower()), p["code"])
    if p["stage"] in ("running", "done"):
        return _gate("doing", "{} : {}".format(p["code"], "à décider" if p["stage"] == "done" else "en cours"), p["code"])
    return _gate("todo", "{} : {}".format(p["code"], L.STAGES[p["stage"]].lower()), p["code"])


def _of(e, rows):
    """What is said of this step, or of its process as a whole."""
    return [r for r in rows if r["step_id"] == e["id"] or (r["step_id"] is None and r["process_id"] == e["process_id"])]


def _risk(mine):
    if not mine:
        return _gate("todo", "Aucun risque noté")
    failed = [r for r in mine if r["control"] == "failed"]
    if failed:
        return _gate("stop", "{} : l'essai a échoué".format(_codes(failed)), failed[0]["code"])
    naked = [r for r in mine if r["high"] and r["control"] != "passed"]
    if naked:
        return _gate("doing" if all(r["control"] == "todo" for r in naked) else "todo", "{} à prouver par un essai".format(_codes(naked)), naked[0]["code"])
    return _gate("ok", "{} risque(s), aucun élevé sans preuve".format(len(mine)), mine[0]["code"])


def _people(trainings, changed):
    if not trainings:
        return _gate("todo", "Qui doit apprendre quoi\u00a0?") if changed else _gate("skip", "Le travail des gens ne change pas")
    left = [f for f in trainings if f["status"] != "done"]
    if not left:
        return _gate("ok", _codes(trainings), trainings[0]["code"])
    begun = any(f["status"] == "running" or f["trained"] for f in trainings)
    return _gate("doing" if begun else "todo", "{} : {}".format(_codes(left), "en cours" if begun else "prévue"), left[0]["code"])


def _wave(e, waves):
    w = waves.get(e["wave_id"])
    if not w:
        return _gate("todo", "Dans aucune vague", e["code"])
    return _gate({"done": "ok", "active": "doing", "planned": "todo"}[w["status"]], "{} : {}".format(w["code"], L.WAVE_STATUSES[w["status"]].lower()), w["code"])


def _gain(e, process, activities):
    proofs = [x["proof"] for x in [e, process] + activities if x["proof"]]
    done = [m for m in proofs if m["state"] == "closed"]
    if done:
        failed = [m for m in done if m["verdict"] == "failed"]
        return _gate("stop" if failed else "ok", "{} : {}".format((failed or done)[0]["code"], "sous la promesse" if failed else "prouvé"), (failed or done)[0]["code"])
    if proofs:
        return _gate("doing", "{} : {} avant, {} après".format(proofs[0]["code"], *proofs[0]["runs"]), proofs[0]["code"])
    return _gate("todo", "Rien n'est mesuré dans Testing")


def build(data):
    """{steps: [{id, code, name, area, gates: {key: gate}, next}], counts: {gate: {state: n}}}: `next` is the first gate not settled."""
    procs = {p["id"]: p for p in data["processes"]}
    waves = {w["id"]: w for w in data["waves"]}
    tools = {t["id"]: t for t in data["tools"]}
    out, counts = [], {key: dict.fromkeys(L.GATE_STATES, 0) for key, _label, _page in L.GATES}
    for e in data["steps"]:
        acts = [a for a in data["activities"] if a["step_id"] == e["id"]]
        used = {t for a in acts for t in a["tools_before"]}
        new = [tools[t] for t in dict.fromkeys(t for a in acts for t in a["tools_after"]) if t not in used]
        uses_ai = any(a["actor_after"] in ("both", "ai") for a in acts)
        changed = any(a["actor_after"] != a["actor_before"] or set(a["tools_after"]) - set(a["tools_before"]) for a in acts)
        gates = {"fit": _fit(e), "tool": _known(e, acts, _tool(e, new, data["options"])),
                 "pilot": _known(e, acts, _pilot(_of(e, data["pilots"]), uses_ai)),
                 "risk": _risk(_of(e, data["risks"] + data["fmea"])), "people": _known(e, acts, _people(_of(e, data["trainings"]), changed)),
                 "wave": _wave(e, waves), "gain": _gain(e, procs[e["process_id"]], acts)}
        for key, gate in gates.items():
            counts[key][gate["state"]] += 1
        stop = next((k for k in gates if gates[k]["state"] == "stop"), None)
        out.append({"id": e["id"], "code": e["code"], "name": e["name"], "area": e["area"], "process_id": e["process_id"], "gates": gates,
                    "next": stop or next((k for k in gates if gates[k]["state"] in ("doing", "todo")), None),
                    "settled": sum(g["state"] in ("ok", "skip") for g in gates.values())})
    return {"steps": out, "counts": counts}
