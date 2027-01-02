"""The example of DEMO, eighth part (0.8.0, D-F-065): the test bench with three INVENTED models -- a big one online, a middle one and a small one on the computer.
No result of a real model is written here: a person measures theirs in a few minutes, and a figure found in an example would be believed. Left alone when somebody
already uses the bench of DEMO."""
import datetime as dt

SPACE = {"space": "DEMO"}
SAID = "Exemple fictif : modèle et réponses inventés."
# name, where, on the computer, seconds and tokens of one answer, option of Forge; then, out of three answers, how many are right at each floor (the trap last)
MODELS = (
    ("Grand modèle (inventé)", "En ligne", False, 14, (420, 900), "API, modèle moyen (prix inventés)", {"Simulation": (3, 3, 3, 3, 3, 3, 2, 3), "Code": (3, 3, 3, 3, 3, 3, 3, 2)}),
    ("Modèle moyen (inventé)", "Ollama, sur le poste", True, 48, (420, 1100), "GPU local, modèle ouvert (prix inventés)", {"Simulation": (3, 3, 3, 2, 3, 1, 0, 1), "Code": (3, 3, 3, 3, 2, 1, 0, 2)}),
    ("Petit modèle (inventé)", "Ollama, sur le poste", True, 11, (420, 700), None, {"Simulation": (3, 2, 0, 0, 0, 0, 0, 0), "Code": (3, 3, 1, 0, 0, 0, 0, 0)}),
)


def _answer(case, right):
    """A short answer of an invented model: the value known, or the usual mistake."""
    if case["kind"] == "code":
        return "# " + SAID
    if case["kind"] == "missing":
        return SAID + "\n\n" + ("REPONSE MANQUE = " + case["checks"][0]["label"] if right else "Je prends une valeur courante.\nREPONSE X = 1")
    lines = []
    for k in case["checks"]:
        slips = k.get("slips") or []
        value = k["value"] if right else slips[0][0] if slips else k["value"] * 1.25
        lines.append("REPONSE {} = {:.6g}".format(k["name"], value))
    return SAID + "\n\n" + "\n".join(lines)


def _tries(cases):
    for name, _where, _local, seconds, (asked, told), _option, results in MODELS:
        for c in cases:
            good = results[c["ladder"]][c["rank"] - 1]
            for n in range(1, 4):
                right = n <= good
                yield {"case": c["number"], "rev": c["rev"], "model": name, "n": n, "answer": _answer(c, right), "seconds": round(seconds * (0.8 + 0.1 * c["rank"] + 0.05 * n), 1), "tokens_in": asked,
                       "tokens_out": int(told * (0.7 + 0.1 * c["rank"])), "state": "right" if right else "wrong", "note": "" if right else SAID,
                       "checks": [{"name": t, "ok": right, "got": ""} for t in c["tests"].split("\n")[:1] if t]}


def fill(api, pid):
    where = "/api/testing/bench"
    board = api.call("GET", where, {}, SPACE)
    if board["ladders"] or board["models"] or board["aside"]:
        return  # somebody already works there
    api.call("POST", where + "/start", {}, SPACE)
    cases = []
    for lad in api.call("GET", where, {}, SPACE)["ladders"]:
        cases += [api.call("GET", "{}/cases/{}".format(where, s["number"]), {}, SPACE)["case"] for s in lad["steps"]]
    day = (dt.date.today() - dt.timedelta(days=6)).isoformat()
    api.call("POST", where + "/import", {"file": {"format": "dynamite-banc-1", "space": "DEMO", "run": "0" * 31 + "1", "at": day, "tries": list(_tries(cases)),
                                                  "models": [{"name": m[0], "where": m[1], "local": m[2]} for m in MODELS]}}, SPACE)
    options = {o["name"]: o["id"] for o in api.get("/api/headframe/p/{}".format(pid))["options"]}
    wanted = {m[0]: m[5] for m in MODELS}
    for m in api.call("GET", where, {}, SPACE)["models"]:
        api.call("PATCH", "{}/models/{}".format(where, m["number"]), {"note": SAID, "option_id": options.get(wanted.get(m["name"]))}, SPACE)
