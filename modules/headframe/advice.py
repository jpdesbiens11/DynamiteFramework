"""« Conseils » of Forge (0.1.0): what is missing or does not hold, said live, each line with the page where it is fixed.

  stop   must be settled before going on;   do   the next thing to do;   tip   worth a look;   ok   it holds.
Within a level, the lines stand in the order of the building site (labels.SITE, 0.4.0, D-F-033): survey, plans, budget, safety, sample room,
works, handover. A line belongs to the phase of its page, unless it says another one: the satisfaction « before » is part of the survey.
"""
from . import advice_ai, labels as L, reality

FEW_ANSWERS = 5  # below, a person may be recognised in the mean (home choice)


def _codes(rows, limit=5):
    codes = [r["code"] for r in rows]
    return ", ".join(codes[:limit]) + (" et {} autres".format(len(codes) - limit) if len(codes) > limit else "")


def _many(rows, one, many):
    return one if len(rows) == 1 else many


def _challenges(d, say):
    """0.6.0 (D-F-039): why this site exists, before the survey."""
    rows = {c["code"]: c for c in d["challenges"]}
    if not rows:
        say("tip", "challenges", "Aucun défi noté. Dites d'abord ce qui menace l'entreprise : c'est à cela que le chantier doit répondre.")
        return
    calm = [c for c in rows.values() if c["force"] is None]
    if calm:
        say("do", "challenges", "{} : force à juger, de 1 à 5. Sans elle, le défi ne se classe pas.".format(_codes(calm)), calm[0]["code"])
    bare = [rows[code] for code in d["weather"]["bare"] if code in d["weather"]["strong"]]
    if bare and d["processes"]:
        say("do", "challenges", "{} : défi majeur, et rien n'y répond. Reliez un processus ou un projet pilote, ou créez-en un.".format(_codes(bare)), bare[0]["code"])
    dark = [c for c in rows.values() if not any(c["evidence"].values())]
    if dark:
        say("tip", "challenges", "{} : ni fait, ni question. Sur quoi ce défi s'appuie-t-il ?".format(_codes(dark)), dark[0]["code"])
    guesses = [c for c in rows.values() if c["evidence"]["guess"] and not c["evidence"]["solid"] and (c["force"] or 0) >= L.STRONG]
    if guesses:
        say("tip", "challenges", "{} : un vent fort qui ne repose que sur des suppositions. Trouvez une source, ou posez la question.".format(_codes(guesses)), guesses[0]["code"])


def build(d, today):
    out = []

    def say(level, page, text, focus="", topic="", phase=""):
        out.append({"level": level, "page": page, "text": text, "focus": focus, "topic": topic or page, "phase": rank[phase] if phase else L.PHASE_OF.get(page, 0)})

    rank = {key: n for n, (key, *_) in enumerate(L.SITE, 1)}

    s = d["settings"]
    if not s["client"] or not s["builds"]:
        say("do", "overview", "Dites ce que l'entreprise construit et pour quel client : c'est ce que l'échafaudage entoure.", topic="scaffold")
    _challenges(d, say)
    if not d["processes"]:
        say("do", "tree", "Ajoutez le premier processus : choisissez celui qui fait le plus attendre un client.")
        return out
    empty = [p for p in d["processes"] if not any(e["process_id"] == p["id"] for e in d["steps"])]
    if empty:
        say("do", "tree", "{} : sans étape. Découpez-le en 3 à 8 étapes.".format(_codes(empty)), empty[0]["code"])
    hollow = [e for e in d["steps"] if not e["hours"]["total"]]
    if hollow:
        say("do", "tree", "{} : sans activité. Dites ce qui s'y fait et qui le fait.".format(_codes(hollow)), hollow[0]["code"])
    no_runs = [p for p in d["processes"] if p["runs_per_year"] is None and p["hours"]["total"]]
    if no_runs:
        say("do", "tree", "{} : combien de fois par an ? Sans ce nombre, les heures par an ne se calculent pas.".format(_codes(no_runs)), no_runs[0]["code"])
    unknown = [a for a in d["activities"] if (a["actor_before"] != "none" and a["hours_before"] is None)
               or (a["actor_after"] != "none" and a["hours_after"] is None)]
    if unknown:
        say("do", "compare", "{} : heures d'aujourd'hui ou de la cible à donner.".format(_codes(unknown)), unknown[0]["code"])
    if s["hourly_rate"] is None and any(p["hourly_rate"] is None for p in d["processes"]):
        say("do", "gains", "Donnez le taux horaire moyen pour traduire les heures en argent. L'outil n'en invente pas.", phase="budget")
    unchecked = [a for a in d["activities"] if a["ai_acts"] and not a["checkpoint"]]
    if unchecked:
        say("stop", "compare", "{} : une IA y participe, mais personne ne vérifie. Écrivez le contrôle humain.".format(_codes(unchecked)), unchecked[0]["code"])
    toolless = [a for a in d["activities"] if a["actor_after"] in ("both", "ai", "auto") and not a["tools_after"]]
    if toolless:
        say("do", "compare", "{} : avec quel outil ou quel agent ? Choisissez-le dans la cible.".format(_codes(toolless)), toolless[0]["code"])
    given_up = {t["id"] for t in d["tools"] if t["status"] == "dropped"}
    orphans = [a for a in d["activities"] if given_up & set(a["tools_after"])]
    if orphans:
        say("do", "compare", "{} : compte sur un outil abandonné. Choisissez-en un autre, ou revoyez les heures de la cible.".format(_codes(orphans)), orphans[0]["code"], phase="budget")
    ruleless = [t for t in d["tools"] if t["kind"] in L.AI_KINDS and t["status"] != "dropped" and not t["data_rule"]]
    if ruleless:
        say("stop", "tools", "{} : quelles données peut-on lui donner ? Écrivez la règle avant de l'utiliser.".format(_codes(ruleless)), ruleless[0]["code"])
    lone = [t for t in d["tools"] if t["kind"] == "agent" and t["autonomy"] == "auto" and t["status"] in ("pilot", "adopted")]
    if lone:
        say("tip", "tools", "{} : agent qui agit seul. Vérifiez qu'un essai prouve son contrôle.".format(_codes(lone)), lone[0]["code"])

    # 0.6.0 (D-F-037): the branches -- all the work of the company, then what Diamond describes and the site does not have yet
    vague = [p for p in d["processes"] if not p["nature"]]
    if vague and len(d["processes"]) > 1:
        say("tip", "branches", "{} : quelle nature de travail ? Soutenir, gérer les changements, améliorer, créer ou innover ne se comparent pas de la même façon.".format(_codes(vague)))
    outside = [r for r in d["branches"]["rows"] if r["at"] != "site"]
    if outside:
        say("tip", "branches", "{} : dans Diamond seulement. Une branche sans version ne se compare pas encore.".format(_codes(outside)))
    dear = [t for t in d["branches"]["tools"] if t["trial"]["state"] == "none" and t["annual"]]
    if dear:
        say("tip", "branches", "{} : outil payant sans aucun essai. Un projet pilote sur un seul cas dira s'il vaut son prix.".format(_codes(dear)))

    # one function, one wave at a time
    active = [w for w in d["waves"] if w["status"] == "active"]
    unranked = [e for e in d["steps"] if e["open"] and not e["effort"]]
    if unranked:
        say("do", "priorities", "{} : effort à estimer (1 à 5) pour {} dans l'ordre.".format(
            _codes(unranked), _many(unranked, "classer l'étape", "classer ces étapes")), unranked[0]["code"])
    silent = [e for e in d["steps"] if e["open"] and e["effort"] and e["value"] is None]
    if silent:
        say("do", "priorities", "{} : valeur inconnue, donc sans rang. Donnez ses heures, son argent, ou son effet sur les gens.".format(_codes(silent)), silent[0]["code"])
    if d["areas"] and not any(w["status"] != "done" and w["steps"] for w in d["waves"]):  # a wave holds steps already: the choice is made
        if len(d["areas"]) > 1:
            say("do", "priorities", "Commencez par la fonction qui rapporte le plus pour l'effort demandé · {}".format(d["areas"][0]["area"]))
        else:
            best = max((e for e in d["steps"] if e["open"] and e["priority"] is not None), key=lambda e: (e["priority"], -e["number"]))
            say("do", "priorities", "{} : commencez par cette étape. C'est elle qui rapporte le plus pour l'effort demandé.".format(best["code"]), best["code"])
    runs = {p["id"] for p in d["processes"] if reality.closed(p["proof"])}
    proven = {e["id"] for e in d["steps"] if reality.closed(e["proof"]) or e["process_id"] in runs}  # timed as a whole: its activities need no time of their own
    for w in active:
        if w["open_risks"]:
            say("stop", "risks", "{} : sans essai réussi, la vague {} ne peut pas se terminer.".format(", ".join(w["open_risks"][:6]), w["code"]), w["open_risks"][0])
        if w["late"]:
            say("tip", "priorities", "{} : date de fin dépassée. Terminez-la ou repoussez-la.".format(w["code"]), w["code"])
        if not w["steps"]:
            say("do", "priorities", "{} est en cours sans étape.".format(w["code"]), w["code"])
        crowd = len(w["steps"]) - s["wave_limit"]
        if crowd > 0:
            say("tip", "priorities", "{} porte {} étapes, {} de plus que votre limite. Gardez les meilleures.".format(w["code"], len(w["steps"]), crowd), w["code"])
        blind = [a for a in d["activities"] if a["step_id"] in w["steps"] and a["actor_after"] != "none" and a["real"] is None and a["step_id"] not in proven]
        if blind:
            say("tip", "compare", "{} est en cours : notez les heures réelles de {}, pour remplacer l'estimation par une mesure.".format(w["code"], _codes(blind, 3)), blind[0]["code"], phase="works")

    # pilots
    if d["steps"] and not d["pilots"]:
        say("tip", "pilots", "Aucun projet pilote. Une démonstration courte prouve l'idée avant de changer l'entreprise.")
    for p in d["pilots"]:
        if p["stage"] == "done" and not p["decision"]:
            say("stop", "pilots", "{} est terminé : étendre, pivoter ou arrêter ?".format(p["code"]), p["code"])
        if p["mode_now"] == "disruptive" and p["stage"] != "done":
            if not p["separate_team"]:
                say("do", "pilots", "{} est disruptif : donnez-lui une petite équipe à part, sinon l'urgence du quotidien le mangera.".format(p["code"]), p["code"])
            if not p["sponsor"]:
                say("do", "pilots", "{} est disruptif : nommez la personne de la direction qui le protège.".format(p["code"]), p["code"])
        if p["apart"] and not p["fences"]:
            say("do", "pilots", "{} n'attend pas les vagues : écrivez ses clôtures, ce que même cette équipe ne fait pas.".format(p["code"]), p["code"])
        if p["stage"] in ("ready", "running") and not p["criteria"]:
            say("stop", "pilots", "{} n'a aucun critère de succès : on ne saura pas s'il a réussi.".format(p["code"]), p["code"])
        if p["kind"] == "external" and not p["partner"]:
            say("do", "pilots", "{} est externe : avec quel client ?".format(p["code"]), p["code"])
        if p["stage"] != "done" and not p["benefits"] and not any(g["pilot_id"] == p["id"] and g["kind"] not in L.COST_KINDS for g in d["gains"]):
            say("tip", "pilots", "{} ne dit pas ce qu'il rapporterait : écrivez ses retombées attendues.".format(p["code"]), p["code"])  # 0.5.0

    # risks and their proof
    if d["steps"] and not d["risks"] and not d["fmea"]:
        say("do", "risks", "Aucun risque noté. Demandez à l'équipe ce qui peut mal tourner pour le client.")
    naked = [r for r in d["risks"] + d["fmea"] if r["high"] and r["control"] == "none"]
    if naked:
        page = "risks" if naked[0]["code"].startswith("R-") else "fmea"
        say("stop", page, "{} : risque élevé sans essai. Un risque n'est contrôlé que lorsqu'un essai le prouve.".format(_codes(naked)), naked[0]["code"])
    unrated = [r for r in d["fmea"] if not r["ap"]]
    if unrated:  # FGA-4: unknown is not « low »
        say("do", "fmea", "{} : jamais coté. Donnez la gravité, l'occurrence et la détection pour savoir si le risque est élevé.".format(_codes(unrated)), unrated[0]["code"])
    failed = [r for r in d["risks"] + d["fmea"] if r["control"] == "failed"]
    if failed:
        page = "risks" if failed[0]["code"].startswith("R-") else "fmea"
        say("stop", page, "{} : l'essai a échoué, le risque n'est pas contrôlé.".format(_codes(failed)), failed[0]["code"])
    for field, what in (("action", "il manque l'action."), ("owner_id", "il manque la personne responsable.")):
        idle = [r for r in d["risks"] + d["fmea"] if r["high"] and not r[field]]
        if idle:
            say("do", "risks" if idle[0]["code"].startswith("R-") else "fmea", "{} : {}".format(_codes(idle), what), idle[0]["code"])
    late = [r for r in d["risks"] + d["fmea"] if r["late"]]
    if late:
        page = "risks" if late[0]["code"].startswith("R-") else "fmea"
        say("tip", page, "{} : échéance dépassée.".format(_codes(late)), late[0]["code"])

    # people: the key of the transformation
    for audience, who in (("employees", "des employés"), ("customers", "des clients")):
        sat = d["satisfaction"][audience]
        if "before" not in sat["phases"]:
            say("do" if active else "tip", "pulse", "Mesurez la satisfaction {} avant de changer : sans départ, pas de comparaison.".format(who), phase="survey")
        elif active and not ({"during", "after"} & set(sat["phases"])):
            say("do", "pulse", "Une vague est en cours : reprenez la mesure de la satisfaction {}.".format(who), phase="works")
        if sat["change"] is not None and sat["change"] <= -1:
            say("stop", "pulse", "La satisfaction {} a baissé de {} point(s). Ralentissez et écoutez avant la prochaine vague.".format(
                who, str(abs(sat["change"])).replace(".", ",")))
    small = [p for p in d["pulses"] if p["responses"] is not None and p["responses"] < FEW_ANSWERS]
    if small:
        say("tip", "pulse", "{} : moins de {} réponses, une personne peut se reconnaître. Regroupez les équipes.".format(_codes(small), FEW_ANSWERS), small[0]["code"])
    blank = [g for g in d["gains"] if g["amount"] is None and g["real"] is None]
    if blank:
        say("tip", "gains", "{} : montant à chiffrer, même en ordre de grandeur. Sans lui, le gain ne compte pas.".format(_codes(blank)), blank[0]["code"], phase="budget")
    unproved = [g for g in d["gains"] if g["amount"] and not g["evidence"] and g["real"] is None]
    if unproved:
        say("tip", "gains", "{} : sur quoi s'appuie ce montant ? Écrivez-le, même en une phrase.".format(_codes(unproved)), unproved[0]["code"], phase="budget")
    halted = {p["id"] for p in d["pilots"] if p["decision"] == "stop"}
    hoped = [g for g in d["gains"] if g["pilot_id"] in halted and g["sign"] and g["value"] and g["real"] is None]
    if hoped:
        say("do", "gains", "{} : relié à un projet pilote arrêté, et toujours compté dans le solde. Reliez-le à autre chose, ou archivez-le.".format(_codes(hoped)), hoped[0]["code"], phase="budget")
    advice_ai.build(d, say)  # 0.2.0: the AI itself -- where it helps, its cost, the lessons, the proof, the strategy
    if not any(a["level"] in ("stop", "do") for a in out):
        say("ok", "overview", "Rien ne bloque. Relisez les conseils après la prochaine mesure.")
    order = {"stop": 0, "do": 1, "tip": 2, "ok": 3}
    return sorted(out, key=lambda a: (order[a["level"]], a["phase"]))
