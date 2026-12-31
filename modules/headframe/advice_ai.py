"""« Conseils » about the AI itself (0.2.0): where it helps, what it costs, who learns, what is proven, what is shown to the management.
Same lines as advice.py (which calls build() with its own `say`), same rule: what is missing, and one click to the place."""
from . import costs, keeps, labels as L


def _codes(rows, limit=5):
    codes = [r["code"] for r in rows]
    return ", ".join(codes[:limit]) + (" et {} autres".format(len(codes) - limit) if len(codes) > limit else "")


def build(d, say):
    with_ai = {a["step_id"] for a in d["activities"] if a["actor_after"] in ("both", "ai")}
    waves = {w["id"]: w for w in d["waves"]}
    _fit(d, say, with_ai)
    _options(d, say)
    _leaves(d, say)
    _trainings(d, say, waves)
    _proof(d, say, waves)
    s = d["settings"]
    if d["steps"] and not (s["message"] and s["decision"]):
        say("tip", "strategy", "Pour la direction, écrivez le message en une phrase et la décision demandée.")


def _fit(d, say, with_ai):
    rated = [e for e in d["steps"] if e["ground"]["answered"]]
    if d["steps"] and not rated:
        say("do", "fit", "Où une IA aiderait-elle le plus ? Cinq questions par étape suffisent pour le voir.", d["steps"][0]["code"])
        return
    unready = [e for e in d["steps"] if e["ground"]["verdict"] == "blocked" and e["id"] in with_ai]
    for e in unready[:3]:
        say("stop", "fit", "{} : une IA y est prévue, mais le terrain n'est pas prêt. {}".format(e["code"], L.FIT_FIRST[e["ground"]["blocked"][0]]), e["code"])
    blind = [e for e in d["steps"] if e["ground"]["score"] is None]
    if blind:
        say("do" if any(e["id"] in with_ai for e in blind) else "tip", "fit", "{} : cinq questions à répondre, pour savoir si une IA y aide.".format(_codes(blind)), blind[0]["code"])
    elif len(d["functions"]) == 1:
        say("tip", "fit", "Une seule fonction de l'entreprise est décrite : décrivez les autres en gros pour les comparer. « Survol avec une IA » pose les questions.")


def _options(d, say):
    options = [o for o in d["options"] if o["status"] != "dropped"]
    wanted = {t for a in d["activities"] for t in a["tools_after"]}
    of_tool = {}
    for o in options:
        of_tool.setdefault(o["tool_id"], []).append(o)
    alone = [t for t in d["tools"] if t["kind"] in L.AI_KINDS and t["status"] in ("idea", "pilot") and t["id"] in wanted and len(of_tool.get(t["id"], [])) < 2]
    if alone:
        say("do", "options", "{} : comparez au moins deux façons de le faire tourner, avec leur coût.".format(_codes(alone)))
    unknown = [o for o in options if o["cost"]["missing"]]
    if unknown:
        say("do", "options", "{} : le coût reste inconnu. Complétez ce qui manque sur la fiche.".format(_codes(unknown)), unknown[0]["code"])
    small = [o for o in options if o["cost"]["fits"] is False]
    if small:
        say("stop", "options", "{} : le modèle demande plus de mémoire que le GPU n'en a.".format(_codes(small)), small[0]["code"])
    refused = [o for o in options if o["data_ok"] == "no"]
    if refused:
        say("stop", "options", "{} : la règle sur les données l'interdit. Écartez-la, ou changez l'endroit où elle tourne.".format(_codes(refused)), refused[0]["code"])
    unsure = [o for o in options if not o["data_ok"]]
    if unsure:
        say("do", "options", "{} : vos données ont-elles le droit d'aller là ? Vérifiez avant de retenir.".format(_codes(unsure)), unsure[0]["code"])
    priced = [o for o in options if (o["cost"]["month"] or o["cost"]["first"]) and not o["cost"]["sourced"]]
    if priced:
        say("do", "options", "{} : d'où vient ce prix ? Donnez la page et la date.".format(_codes(priced)), priced[0]["code"])
    stale = [o for o in options if o["cost"]["stale"]]
    if stale:
        say("tip", "options", "{} : prix vérifié il y a plus de {} jours. Revoyez-le avant de décider.".format(_codes(stale), costs.STALE_DAYS), stale[0]["code"])
    talks = {t["id"] for t in d["tools"] if t["kind"] in L.AI_KINDS} | {None}  # a server or a repository gives no « good answers »
    unproved = [o for o in options if o["status"] == "chosen" and o["real"] is None and o["tool_id"] in talks]
    if unproved:
        say("do", "options", "{} : retenue, mais jamais essayée sur vos cas. Mesurez ses bonnes réponses dans Testing.".format(_codes(unproved)), unproved[0]["code"])


def _leaves(d, say):
    """0.3.0 (D-F-028): an AI outside the company gets what the step allows, no more."""
    for leak, text in (("alone", "{} : les experts gardent cette étape, mais une IA la ferait seule. Remettez-y une personne."),
                       ("outside", "{} : rien ne doit sortir, mais un outil envoie les données dehors. Choisissez une option qui reste dans l'entreprise."),
                       ("undecided", "{} : une IA externe y aide. Dites ce qui peut sortir : rien, des morceaux, ou ce que permet la règle de l'outil.")):
        rows = [e for e in d["steps"] if e["leak"] == leak]
        if rows:
            say("do" if leak == "undecided" else "stop", "fit", text.format(_codes(rows)), rows[0]["code"])
    cut = [e for e in d["steps"] if e["leaves"] == "pieces" and e["outside"]]
    if cut and not any(t["test_id"] == keeps.PROOF for r in d["risks"] + d["fmea"] for t in r["tests"]):
        say("do", "risks", "{} : des morceaux sortent. Notez le risque qu'on les remette ensemble, et liez-y l'essai {}.".format(_codes(cut), keeps.PROOF))


def _trainings(d, say, waves):
    people = {r["id"]: r["checks"]["people"] for r in d["rollout"]["steps"]}
    alone = [e for e in d["steps"] if e["wave_id"] in waves and waves[e["wave_id"]]["status"] != "done" and people[e["id"]]["state"] == "todo" and not people[e["id"]]["focus"]]
    if alone:
        say("do", "training", "{} : le travail change, mais aucune formation n'est prévue.".format(_codes(alone)))
    empty = [f for f in d["trainings"] if not f["topic"]]
    if empty:
        say("tip", "training", "{} : la leçon n'est pas écrite. Une page suffit pour commencer.".format(_codes(empty)), empty[0]["code"])
    untested = [f for f in d["trainings"] if f["topic"] and not f["topic"]["questions"]]
    if untested:
        say("tip", "training", "{} : sans test, on ne sait pas ce qui est compris. Dix questions suffisent.".format(_codes(untested)), untested[0]["code"])
    short = [f for f in d["trainings"] if f["status"] == "done" and f["left"]]
    if short:
        say("tip", "training", "{} : terminée, mais tout le monde ne fait pas encore l'étape sans aide.".format(_codes(short)), short[0]["code"])


def _measured(d, e):
    """The measures of Testing that say something of this step: its own, its process's, its activities'."""
    process = next(p for p in d["processes"] if p["id"] == e["process_id"])
    return [r["proof"] for r in [e, process] + [a for a in d["activities"] if a["step_id"] == e["id"]] if r["proof"]]


def _proof(d, say, waves):
    steps, late = {e["id"]: e for e in d["steps"]}, []
    for w in d["waves"]:
        mine = [steps[i] for i in w["steps"]]
        if w["status"] == "done":
            blind = [e for e in mine if not any(p["state"] == "closed" for p in _measured(d, e))]
            if blind:
                say("do", "rollout", "{} : la vague est terminée, mais aucun gain n'est prouvé. Concluez la mesure dans Testing.".format(_codes(blind)), blind[0]["code"], phase="handover")
            continue
        late += [e for e in mine if not any(p["runs"][0] or p["state"] == "closed" for p in _measured(d, e))]
    if late:
        say("do", "rollout", "{} : chronométrez avant de changer. Après, il sera trop tard.".format(_codes(late)), late[0]["code"], phase="survey")
    below = [r["proof"]["code"] for table in ("processes", "steps", "activities", "gains") for r in d[table] if r["proof"] and r["proof"]["state"] == "closed" and r["proof"]["verdict"] == "failed"]
    if below:
        say("stop", "gains", "{} : le gain mesuré reste sous la promesse. Corrigez l'étape ou l'estimation avant d'étendre.".format(", ".join(below[:5])))
