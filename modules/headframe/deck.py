"""« Stratégie » (0.2.0, D-F-020, JP: « afin de présenter la stratégie aux dirigeants »): one question per slide, worked out from the
Space. The screen (static/js/headframe/strategy.js) and the PowerPoint file (pptx.py) draw the same blocks, so a figure shown to the
management is the figure of the tool.

  slide  {key, title, lead, blocks, note}
  block  {type: big | tiles | bars | shares | table | more | list | scaffold, …}      numbers are already written for a person, in `lang`
A slide without data is not shown: `missing` says which one, and on which page it is filled. Only two things are typed: the message
and the decision asked for.
"""
import re

from . import labels as L

ROWS = 6     # rows of a table: what a room can read
STATUS = {"none": "bad", "failed": "bad", "todo": "warn", "passed": "good"}
SYMBOL = {"CAD": "$", "USD": "$", "EUR": "€", "CHF": "CHF", "GBP": "£"}


class Numbers:
    """12500.5 -> « 12 501 » in French, « 12,501 » in English."""

    def __init__(self, lang, currency):
        self.en, self.symbol = lang == "en", SYMBOL[currency]

    def num(self, v, digits=1):
        if v is None:
            return "—"
        text = "{:,.{}f}".format(abs(v), digits)
        if digits:
            text = text.rstrip("0").rstrip(".")
        text = text if self.en else text.replace(",", "\u202f").replace(".", ",")
        return ("−" if v < 0 and text.strip("0,. ") else "") + text

    def hours(self, v):
        return "—" if v is None else self.num(v, 0 if abs(v) >= 100 else 1) + "\u00a0h"

    def money(self, v, digits=0):
        if v is None:
            return "—"
        if self.en:
            return ("−" if v < 0 else "") + self.symbol + ("\u00a0" if len(self.symbol) > 1 else "") + self.num(abs(v), digits)
        return self.num(v, digits) + "\u00a0" + self.symbol

    def percent(self, v):
        return "—" if v is None else self.num(v, 0) + ("%" if self.en else "\u00a0%")


def _cut(text, limit=110):
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[:limit - 1].rstrip(" ,;:.") + "…"


def _tile(label, value, sub="", tone=""):
    return {"label": label, "value": value, "sub": sub, "tone": tone}


def _cell(text, tone="", code="", num=False, sub=""):
    return {"text": text, "tone": tone, "code": code, "num": num, "sub": sub}


def _more(rows, shown):
    return [{"type": "more", "count": len(rows) - shown}] if len(rows) > shown else []


def _people(d, n):
    out = []
    for key, label in (("employees", "Satisfaction des employés"), ("customers", "Satisfaction des clients")):
        s = d["satisfaction"][key]
        change = s["change"]
        out.append(_tile(label, "—" if s["last"] is None else n.num(s["last"]) + " / 10",
                         "à mesurer avant de changer" if s["last"] is None else "point de départ" if change is None else "écart : " + ("+" if change > 0 else "") + n.num(change),
                         "" if change is None else "bad" if change <= -1 else "good" if change > 0 else ""))
    return out


def cover(d, n):
    s = d["settings"]
    return {"key": "cover", "title": s["message"] or "Où l'IA aide nos processus, et ce que ça change",
            "lead": s["builds"], "client": s["client"], "audience": s["audience"], "date": d["today"],
            "blocks": [{"type": "scaffold", "scaffold": d["scaffold"]}]}


def essential(d, n):
    t = d["totals"]
    freed = _tile("Temps libéré par an", n.hours(t["hours_year"]), "estimé" if t["proven_year"] is None else "prouvé : " + n.hours(t["proven_year"]))
    balance = _tile("Solde par an, une fois déployé", n.money(t["balance_year"]),
                    "estimé, temps libéré compris" if t["time_money_year"] is not None else "le taux horaire reste à donner")
    invest = _tile("À investir, une fois", n.money(t["investment"]), "remboursé en {} mois si tout se réalise".format(n.num(t["payback_months"])) if t["payback_months"] is not None else "")
    risks = _tile("Risques élevés sans preuve", str(t["open_high_risks"]), "sur {} risques élevés".format(t["high_risks"]) if t["high_risks"] else "aucun risque élevé noté",
                  "bad" if t["open_high_risks"] else "")
    return {"key": "essential", "title": "L'essentiel en une page", "lead": "Ce qu'on attend, ce que ça coûte, ce qui reste à prouver.",
            "blocks": [{"type": "tiles", "items": [freed, balance, invest] + _people(d, n) + [risks]}] + _choices(d)}


def _choices(d):
    """The four choices of the moment, each with its code: where, with what, proven how, deployed when."""
    steps = sorted((e for e in d["steps"] if e["advantage"]), key=lambda e: (-e["advantage"], e["number"]))
    kept = next((o for o in d["options"] if o["status"] == "chosen"), None)
    pilot = next((p for p in d["pilots"] if p["stage"] in ("running", "ready")), None) or (d["pilots"][0] if d["pilots"] else None)
    wave = _first_wave(d)
    items = [{"label": label, "code": r["code"], "text": _cut(r["name"], 90)} for label, r in
             (("On commence par", steps[0] if steps else None), ("Avec", kept), ("On le prouve par", pilot), ("On déploie", wave)) if r]
    return [{"type": "list", "title": "Les choix d'aujourd'hui", "items": items}] if items else []


def _first_wave(d):
    return next((w for w in d["waves"] if w["status"] == "active"), None) or next((w for w in d["waves"] if w["status"] == "planned"), None)


def where(d, n):
    rated = [f for f in d["functions"] if f["rated"]]
    if not rated:
        return None
    top = max(f["advantage"] for f in rated) or 1
    best = sorted((e for e in d["steps"] if e["advantage"]), key=lambda e: (-e["advantage"], e["number"]))[:4]
    blocked = [e for e in d["steps"] if e["ground"]["verdict"] == "blocked"][:3]
    blocks = [{"type": "bars", "title": "Avantage de l'IA par fonction", "items": [
        {"label": f["area"], "value": round(100 * f["advantage"] / top), "text": n.num(f["advantage"], 0)} for f in rated[:6]]}]
    if best:
        blocks.append({"type": "table", "head": ["Par où commencer", "Fonction", "Terrain", "Forme d'aide"], "wide": [4, 3, 1.4, 4],
                       "rows": [[_cell(_cut(e["name"], 70), code=e["code"]), _cell(e["area"]), _cell(n.percent(e["ground"]["score"]), num=True),
                                 _cell(L.FIT_HELP[e["ground"]["help"]])] for e in best]})
    if blocked:
        blocks.append({"type": "list", "title": "À préparer d'abord", "items": [{"code": e["code"], "text": L.FIT_FIRST[e["ground"]["blocked"][0]]} for e in blocked]})
    return {"key": "where", "title": "Où l'IA aide le plus", "lead": "La valeur de chaque étape, croisée avec la qualité du terrain : répétition, données, vérification, erreur rattrapable.",
            "blocks": blocks, "note": "Avantage = valeur de l'étape × terrain. Méthode maison, d'après Brynjolfsson et Mitchell (Science, 2017)."}


def change(d, n):
    rows = [p for p in d["processes"] if p["hours"]["known"] or p["lead_before"] is not None or p["runs_per_year"] is not None]
    if not rows:
        return None
    t = d["totals"]
    blocks = [{"type": "table", "head": ["Processus", "Fois par an", "Heures par fois", "Délai (jours)"], "wide": [5, 1.6, 2.6, 2.6], "rows": [
        [_cell(_cut(p["name"], 80), code=p["code"]), _cell(n.num(p["runs_per_year"], 0), num=True),
         _cell("{} → {}".format(n.num(p["hours"]["before"]), n.num(p["hours"]["target"])) if p["hours"]["known"] else "à mesurer", num=True),
         _cell("{} → {}".format(n.num(p["lead_before"]), n.num(p["lead_target"])), num=True)] for p in rows[:ROWS]]}] + _more(rows, ROWS)
    shares = [{"label": label, "total": n.hours(sum(hours.values())), "parts": [{"key": k, "label": L.ACTORS[k], "value": hours[k], "text": n.hours(hours[k])}
                                                                              for k in L.ACTORS if hours.get(k)]}
              for label, hours in (("Aujourd'hui", t["actors_before"]), ("Dans la cible", t["actors_after"])) if sum(hours.values())]
    if len(shares) == 2:
        blocks.append({"type": "shares", "title": "Qui fait le travail, en heures de personnes", "rows": shares})
    return {"key": "change", "title": "Ce qui change dans le travail", "lead": "D'aujourd'hui à la cible, avec toujours une personne qui vérifie.", "blocks": blocks,
            "note": "Heures d'une fois du processus : une estimation, tant que Testing ne les a pas prouvées."}


def models(d, n):
    rows = sorted((o for o in d["options"] if o["status"] != "dropped"), key=lambda o: (o["status"] != "chosen", o["cost"]["year3"] is None, o["cost"]["year3"] or 0))
    if not rows:
        return None
    names = {t["id"]: t["name"] for t in d["tools"]}
    blocks = [{"type": "table", "head": ["Option", "Où ça tourne", "Par mois", "Au départ", "Sur 3 ans", "Les données", "Bonnes réponses"], "wide": [4, 2.3, 1.5, 1.6, 1.6, 2.4, 2.1],
               "marked": [i for i, o in enumerate(rows[:ROWS]) if o["status"] == "chosen"],
               "rows": [[_cell(_cut(o["name"], 60), code=o["code"], sub=names.get(o["tool_id"], "")), _cell(L.PLACES[o["place"]]), _cell(n.money(_month(o)), num=True), _cell(n.money(_first(o)), num=True),
                         _cell(n.money(o["cost"]["year3"]), num=True), _cell(L.DATA_PLACES[o["data_place"]], tone="bad" if o["data_ok"] == "no" else ""),
                         _cell(n.percent(o["real"]) if o["real"] is not None else "à mesurer", num=True)] for o in rows[:ROWS]]}] + _more(rows, ROWS)
    turns = [(names.get(g["tool_id"], ""), g["leaders"]["1"]) for g in d["compared"] if g["leaders"]["1"]]
    if turns:
        blocks.append({"type": "list", "title": "La moins chère, de mois en mois", "items": [
            {"label": tool, "code": step["code"], "text": "du début" if not step["start"] else "à partir du mois {}".format(step["start"])}
            for tool, steps in turns[:3] for step in steps[:3]]})
    dates = sorted(o["price_date"] for o in rows if o["price_date"])
    note = "Prix vérifiés le {}. Leurs sources sont dans l'outil.".format(dates[0]) if dates else "Prix sans date de vérification."
    return {"key": "models", "title": "Modèles et infrastructures", "lead": "Le même travail, dans plusieurs endroits et à plusieurs prix.", "blocks": blocks, "note": note}


def _month(o):
    c = o["cost"]
    return None if c["month"] is None else c["month"] + c["people_month"]


def _first(o):
    c = o["cost"]
    return None if c["month"] is None else c["first"] + c["people_first"]


def learn(d, n):
    rows = d["trainings"]
    if not rows:
        return None
    total = [f["hours_total"] for f in rows if f["hours_total"] is not None]
    return {"key": "learn", "title": "Former les gens d'abord", "lead": "Un outil ne rapporte que si les gens s'en servent bien, et lui disent non quand il le faut.",
            "blocks": [{"type": "table", "head": ["Ce qu'on apprend", "Pour qui", "Personnes", "Heures par personne", "Avancement"], "wide": [4.6, 2.8, 1.5, 2.3, 1.8], "rows": [
                [_cell(_cut(f["title"], 80), code=f["code"]), _cell(_cut(f["audience"], 60) or "—"), _cell(n.num(f["people"], 0), num=True), _cell(n.num(f["hours"]), num=True),
                 _cell(L.TRAINING_STATUSES[f["status"]], tone="good" if f["status"] == "done" else "")] for f in rows[:ROWS]]}] + _more(rows, ROWS)
            + [{"type": "tiles", "items": [_tile("Heures de formation", n.hours(sum(total)) if total else "—", "pour tous")] + _people(d, n)}]}


def proof(d, n):
    if not d["pilots"]:
        return None
    rows, criteria = [], []
    for p in d["pilots"][:ROWS]:
        met = sum(1 for c in p["criteria"] if c["met"])
        rows.append([_cell(_cut(p["name"], 80), code=p["code"]), _cell(L.PILOT_KINDS[p["kind"]]),
                     _cell("{} sur {}".format(met, len(p["criteria"])) if p["criteria"] else "aucun critère", tone="" if p["criteria"] else "bad", num=True),
                     _cell(L.STAGES[p["stage"]]), _cell(L.DECISIONS[p["decision"]] if p["decision"] else "à prendre",
                                                        tone={"extend": "good", "stop": "bad"}.get(p["decision"], ""))])
        for c in p["criteria"]:
            unit = "\u00a0" + c["unit"] if c["unit"] else ""
            state = ("à mesurer", "") if c["met"] is None else ("atteint", "good") if c["met"] else ("pas encore", "warn")
            criteria.append([_cell(_cut(c["name"], 80), code=c["code"], sub=p["code"])] + [_cell(n.num(c[k]) + (unit if c[k] is not None else ""), num=True) for k in ("baseline", "target", "real")]
                            + [_cell(state[0], tone=state[1])])
    blocks = [{"type": "table", "head": ["Preuve de concept", "Chez qui", "Critères atteints", "Avancement", "Décision"], "wide": [5, 2.4, 2, 2, 1.8], "rows": rows}] + _more(d["pilots"], ROWS)
    if criteria:
        blocks += [{"type": "table", "head": ["Critère écrit d'avance", "Avant", "Cible", "Mesuré", "État"], "wide": [5.6, 1.7, 1.7, 1.7, 2], "rows": criteria[:5]}] + _more(criteria, 5)
    return {"key": "proof", "title": "Prouver avant de déployer", "lead": "Une démonstration courte, avec ses critères écrits d'avance.", "blocks": blocks}


def risks(d, n):
    high = sorted((r for r in d["risks"] + d["fmea"] if r["high"]), key=lambda r: (r["control"] == "passed", -(r.get("score") or r.get("rpn") or 0)))
    rows = high or sorted(d["risks"], key=lambda r: -r["score"])
    if not rows:
        return None
    return {"key": "risks", "title": "Les risques, et ce qui prouve qu'on les contrôle", "lead": "Un risque élevé n'est contrôlé que lorsqu'un essai le prouve.",
            "blocks": [{"type": "table", "head": ["Ce qui peut mal tourner", "Ce qu'on fait", "Essai", "Contrôle"], "wide": [4.3, 4.3, 2.6, 1.8], "rows": [
                [_cell(_cut(r.get("title") or r.get("failure_mode"), 90), code=r["code"]), _cell(_cut(r["action"], 90) or "à décider", tone="" if r["action"] else "bad"),
                 _cell(", ".join(t["test_id"] for t in r["tests"][:2]) or "aucun", tone="" if r["tests"] else "bad"),
                 _cell(L.CONTROL[r["control"]], tone=STATUS[r["control"]])] for r in rows[:ROWS]]}] + _more(rows, ROWS)}


def deploy(d, n):
    if not d["waves"]:
        return None
    steps = {e["id"]: e for e in d["steps"]}
    order = {"active": 0, "planned": 1, "done": 2}
    waves = sorted(d["waves"], key=lambda w: (order[w["status"]], w["position"], w["number"]))
    counts, total = d["rollout"]["counts"], len(d["steps"])
    return {"key": "deploy", "title": "Déployer une vague à la fois", "lead": "Une vague change quelques étapes, se mesure, se termine ; puis on choisit la suivante.",
            "blocks": [{"type": "table", "head": ["Vague", "Étapes", "Dates", "État"], "wide": [3.8, 4.6, 3.4, 1.6], "rows": [
                [_cell(_cut(w["name"], 60), code=w["code"]), _cell(" · ".join([_cut(steps[i]["name"], 60) for i in w["steps"][:4]] + ["…"] * (len(w["steps"]) > 4)) or "—"),
                 _cell("{} → {}".format(w["start_date"] or "…", w["end_date"] or "…") if w["start_date"] or w["end_date"] else "à fixer"),
                 _cell(L.WAVE_STATUSES[w["status"]], tone={"done": "good"}.get(w["status"], ""))] for w in waves[:4]]}] + _more(waves, 4)
            + [{"type": "bars", "title": "Ce qui est réglé, porte par porte", "items": [
                {"label": label, "value": round(100 * (counts[key]["ok"] + counts[key]["skip"]) / total), "text": "{} sur {}".format(counts[key]["ok"] + counts[key]["skip"], total)}
                for key, label, _page in L.GATES]}] if total else []}


def gains(d, n):
    t = d["totals"]
    if not d["gains"] and t["hours_year"] is None:
        return None
    blocks = []
    for title, show, values in (("Heures par an", n.hours, (t["hours_year"], t["measured_year"], t["proven_year"])),
                                ("Argent par an", n.money, (t["balance_year"] if d["gains"] or t["time_money_year"] is not None else None, t["measured_money"],
                                                            _add(t["proven_money"], t["proven_gains"])))):
        top = max([abs(v) for v in values if v is not None] or [0])
        if top:
            blocks.append({"type": "bars", "title": title, "items": [{"label": label, "value": round(100 * max(0, v or 0) / top), "text": show(v)}
                                                                    for label, v in zip(("Estimé", "Mesuré", "Prouvé dans Testing"), values)]})
    best = sorted((g for g in d["gains"] if g["sign"] > 0), key=lambda g: -g["value"])[:3]
    if best:
        blocks.append({"type": "table", "head": ["Face aux clients et aux coûts", "Nature", "Compte pour", "S'appuie sur"], "wide": [4, 2.6, 1.8, 4],
                       "rows": [[_cell(_cut(g["title"], 70), code=g["code"]), _cell(L.GAIN_KINDS[g["kind"]]), _cell(n.money(g["value"]), num=True),
                                 _cell(_cut(g["evidence"], 80) or "à écrire", tone="" if g["evidence"] else "bad")] for g in best]})
    if not blocks:
        return None
    return {"key": "gains", "title": "Les gains : estimés, mesurés, prouvés", "lead": "Une estimation est un espoir. Seul un gain mesuré avant et après, puis conclu par une personne, est prouvé.",
            "blocks": blocks, "note": "Une heure libérée ne devient de l'argent que si elle sert à autre chose."}


def _add(a, b):
    return None if a is None and b is None else (a or 0) + (b or 0)


def decision(d, n):
    s, t = d["settings"], d["totals"]
    if not s["decision"]:
        return None
    first = _first_wave(d)
    todo = [a for a in d["advice"] if a["level"] in ("stop", "do")][:3]
    blocks = [{"type": "big", "text": s["decision"]},
              {"type": "tiles", "items": [_tile("À investir, une fois", n.money(t["investment"])), _tile("Nouveaux outils, par an", n.money(t["tool_cost_year"])),
                                          _tile("Première vague", first["code"] if first else "—", _cut(first["name"], 60) if first else "à choisir")]}]
    if todo:
        blocks.append({"type": "list", "title": "Ce qui vient ensuite", "items": [{"code": "", "text": a["text"]} for a in todo]})
    return {"key": "decision", "title": "La décision demandée", "lead": "", "blocks": blocks}


# key, builder, what is missing when it does not show, page that fills it
SLIDES = (("cover", cover, "", ""), ("essential", essential, "", ""),
          ("where", where, "Où l'IA aide le plus : répondez aux cinq questions d'une étape.", "fit"),
          ("change", change, "Ce qui change dans le travail : décrivez un premier processus.", "tree"),
          ("models", models, "Modèles et infrastructures : comparez au moins deux options.", "options"),
          ("learn", learn, "Former les gens d'abord : dites qui doit apprendre quoi.", "training"),
          ("proof", proof, "Prouver avant de déployer : ajoutez une preuve de concept.", "pilots"),
          ("risks", risks, "Les risques et leur preuve : notez ce qui peut mal tourner.", "risks"),
          ("deploy", deploy, "Déployer une vague à la fois : préparez la première vague.", "priorities"),
          ("gains", gains, "Les gains : donnez les heures d'aujourd'hui et de la cible, ou un gain.", "gains"),
          ("decision", decision, "La décision demandée : écrivez-la en une ou deux phrases.", "strategy"))


def _tidy(value):
    """No line of a slide starts with « : », « ; », « ? » or « » »: the space before them does not break (the dictionary of the screen
    reads both spaces as one)."""
    if isinstance(value, str):
        return re.sub(r" ([:;?!»])", "\u00a0\\1", value).replace("« ", "«\u00a0")
    if isinstance(value, dict):
        return {k: _tidy(v) for k, v in value.items()}
    return [_tidy(v) for v in value] if isinstance(value, list) else value


def build(data, lang="fr"):
    n = Numbers(lang, data["settings"]["currency"])
    slides, missing = [], []
    for key, make, text, page in SLIDES:
        slide = make(data, n)
        if slide:
            slides.append(slide)
        else:
            missing.append({"key": key, "text": text, "page": page})
    return {"slides": _tidy(slides), "missing": missing}
