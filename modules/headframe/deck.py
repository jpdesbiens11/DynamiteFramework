"""« Stratégie » (0.2.0, D-F-020, JP: « afin de présenter la stratégie aux dirigeants »): one question per slide, worked out from the
Space. The screen (static/js/headframe/strategy.js) and the PowerPoint file (pptx.py) draw the same blocks, so a figure shown to the
management is the figure of the tool.

  slide  {key, title, lead, blocks, note}
  block  {type: big | tiles | bars | shares | table | more | list | columns | scaffold, …}   numbers are already written for a person, in `lang`
A slide without data is not shown: `missing` says which one, and on which page it is filled; a builder that returns False says that this
company does not need its slide. Only two things are typed: the message
and the decision asked for. A slide too full for its page gets smaller letters, on the screen as in the file (0.2.1, D-F-025).
"""
import re
from decimal import ROUND_HALF_UP, Decimal

from . import costs, labels as L, scaffold

ROWS = 6     # rows of a table: what a room can read
TOOLS = 3    # tools whose options are compared
STAIRS = 5   # waves on the stair of « Deux voies »
STATUS = {"none": "bad", "failed": "bad", "todo": "warn", "passed": "good"}
SYMBOL = {"CAD": "$", "USD": "$", "EUR": "€", "CHF": "CHF", "GBP": "£"}


class Numbers:
    """12500.5 -> « 12 501 » in French, « 12,501 » in English."""

    def __init__(self, lang, currency):
        self.en, self.symbol = lang == "en", SYMBOL[currency]

    def num(self, v, digits=1):
        if v is None:
            return "—"
        text = "{:,.{}f}".format(Decimal(repr(abs(v))).quantize(Decimal(1).scaleb(-digits), ROUND_HALF_UP), digits)  # a half goes up, as in the browser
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
            return ("−" if self.num(v, digits).startswith("−") else "") + self.symbol + ("\u00a0" if len(self.symbol) > 1 else "") + self.num(abs(v), digits)
        return self.num(v, digits) + "\u00a0" + self.symbol

    def percent(self, v):
        return "—" if v is None else self.num(v, 0) + ("%" if self.en else "\u00a0%")


# small words that announce the next one: a sentence cut after them reads as a mistake (« … un poste, ou une… »)
HANGING = re.compile(r"(?:[ ,;:.(]+(?:à|au|aux|avec|ce|dans|de|des|du|en|et|la|le|les|leur|leurs|ne|ou|où|par|pour|que|qui|sa|sans|se|ses|son|sous|sur|un|une|"
                     r"a|an|and|for|in|of|on|or|the|to|with))+$", re.I)


def _cut(text, limit=110):
    """The text on one line, cut between two words when it is too long, and never after a word that announces another."""
    text = " ".join(str(text or "").split())
    if len(text) <= limit:
        return text
    head = text[:limit - 1]
    head = head[:head.rfind(" ")] if " " in head[limit // 2:] and text[limit - 1] != " " else head
    return HANGING.sub("", head.rstrip(" ,;:.(")).rstrip(" ,;:.(") + "…"


def _tile(label, value, sub="", tone=""):
    return {"label": label, "value": value, "sub": sub, "tone": tone}


def _cell(text, tone="", code="", num=False, sub=""):
    return {"text": text, "tone": tone, "code": code, "num": num, "sub": sub}


def _more(rows, shown):
    """What a slide has no room for is counted, never left out in silence."""
    return [{"type": "more", "count": len(rows) - shown}] if len(rows) > shown else []


def _list(title, items, shown):
    return [{"type": "list", "title": title, "items": items[:shown]}] + _more(items, shown) if items else []


def _people(d, n):
    out = []
    for key, label in (("employees", "Satisfaction des employés"), ("customers", "Satisfaction des clients")):
        s = d["satisfaction"][key]
        change = s["change"]
        out.append(_tile(label, "—" if s["now"] is None else n.num(s["now"]) + " / 10", "à mesurer avant de changer" if s["now"] is None else
                         ("point de départ" if list(s["phases"]) == ["before"] else "sans départ à comparer") if change is None else "écart : " + ("+" if change > 0 else "") + n.num(change),
                         "" if change is None else "bad" if change <= -1 else "good" if change > 0 else ""))
    return out


def cover(d, n):
    s = d["settings"]
    return {"key": "cover", "title": s["message"] or "Où l'IA aide nos processus, et ce que ça change",
            "lead": s["builds"], "client": s["client"], "audience": s["audience"], "date": d["today"],
            "blocks": [{"type": "scaffold", "scaffold": scaffold.for_slide(d["scaffold"])}]}


def counted(known, total):
    """« 1 activité chiffrée sur 4 » beside a figure that leaves some out; nothing when they are all there (FGA-9, JSA-9)."""
    return "" if known >= total else "{} activité{s} chiffrée{s} sur {}".format(known, total, s="s" if known > 1 else "")


def unpaid(t):
    """The new tools that no total can count yet: a balance says which ones."""
    codes = t["tools_unpriced"]
    return "sans le coût de " + ", ".join(codes[:4]) + (" et de {} autre(s)".format(len(codes) - 4) if len(codes) > 4 else "") if codes else ""


def _said(*parts):
    return " · ".join(p for p in parts if p)


def _invest(t, n):
    back = _said("remboursé en {} mois si tout se réalise".format(n.num(t["payback_months"])), unpaid(t)) if t["payback_months"] is not None else ""
    return _tile("À investir, une fois", n.money(t["investment"]), "aucun montant noté" if t["investment"] is None else back)


def essential(d, n):
    t = d["totals"]
    part = counted(t["activities_counted"], t["activities"]) if t["hours_year"] is not None else ""
    freed = _tile("Temps libéré par an", n.hours(t["hours_year"]), _said("prouvé : " + n.hours(t["proven_year"]) if t["proven_year"] is not None else
                  "à mesurer" if t["hours_year"] is None else "estimé", part))
    hoped = "estimé, sauf ce qui est mesuré" if any(g["is_measured"] and g["sign"] for g in d["gains"]) else "estimé"  # an amount measured replaces its estimate in the balance
    balance = _tile("Solde par an, une fois déployé", n.money(t["balance_year"]), _said(hoped + ", temps libéré compris" if t["time_money_year"] is not None else
                    "les heures restent à mesurer" if t["hours_year"] is None else "le taux horaire reste à donner", unpaid(t) if t["balance_year"] is not None else ""))
    risks = _tile("Risques élevés sans preuve", str(t["open_high_risks"]), "sur {} risques élevés".format(t["high_risks"]) if t["high_risks"] else "aucun risque élevé noté",
                  "bad" if t["open_high_risks"] else "")
    return {"key": "essential", "title": "L'essentiel en une page", "lead": "Ce qu'on attend, ce que ça coûte, ce qui reste à prouver.",
            "blocks": [{"type": "tiles", "items": [freed, balance, _invest(t, n)] + _people(d, n) + [risks]}] + _choices(d)}


def winds(d, n):
    """Why now (0.6.0, D-F-039): the strongest challenges, and what on the site answers each one. The rest of the slides is that answer."""
    if not d["challenges"]:
        return None
    rows = []
    for c in d["challenges"][:ROWS]:
        codes = [r["code"] for key in ("processes", "steps", "pilots", "tools", "trainings") for r in d[key] if r["id"] in c[key]]
        money = c["figures"]["money"]["net"] if c["figures"] else None
        hours = c["figures"]["year"]["freed"] if c["figures"] else None
        rows.append([_cell(_cut(c["title"], 80), code=c["code"]), _cell(L.FORCES[c["force"]] if c["force"] else "à juger", "bad" if (c["force"] or 0) >= L.STRONG else ""), _cell(L.HORIZONS[c["horizon"]]),
                     _cell(", ".join(codes[:4]) + (" + {}".format(len(codes) - 4) if len(codes) > 4 else "") if codes else "rien encore", "" if codes else "bad"),
                     _cell(n.money(money) if money is not None else n.hours(hours), num=True)])
    left = unpaid(d["totals"])
    told = "Par an : ce que rapportent les réponses, une fois les outils payés. Un processus qui répond à deux défis paraît sur deux lignes, et ne compte qu'une fois dans le total"
    return {"key": "winds", "title": "Pourquoi maintenant", "lead": "Ce qui arrive à l'entreprise, du plus fort au plus faible, et ce que ce chantier y répond.",
            "blocks": [{"type": "table", "head": ["Défi", "Force", "Quand", "Ce qui y répond", "Par an"], "wide": [5, 2, 2, 3, 1.8], "rows": rows}] + _more(d["challenges"], ROWS),
            "note": _said(told, left) if left else told + "."}


def _apart(d):
    """The pilots of a team apart (0.3.0): the one at work first, then the one with a customer."""
    return sorted((p for p in d["pilots"] if p["apart"]), key=lambda p: ({"running": 0, "ready": 1}.get(p["stage"], 2), p["kind"] != "external", p["number"]))


def _choices(d):
    """The choices of the moment, each with its code: where, with what, proven how, deployed when, and what a team apart builds meanwhile."""
    steps = sorted((e for e in d["steps"] if e["advantage"]), key=lambda e: (-e["advantage"], e["number"]))
    kept = next((o for o in d["options"] if o["status"] == "chosen"), None)
    near = [p for p in d["pilots"] if not p["apart"]]
    pilot = next((p for p in near if p["stage"] in ("running", "ready")), None) or (near[0] if near else None)
    items = [{"label": label, "code": r["code"], "text": _cut(r["name"], 90)} for label, r in
             (("On commence par", steps[0] if steps else None), ("Avec", kept), ("On le prouve par", pilot), ("On déploie", _first_wave(d)),
              ("Une équipe à part bâtit", next(iter(_apart(d)), None))) if r]
    return [{"type": "list", "title": "Les choix d'aujourd'hui", "items": items}] if items else []


def _first_wave(d):
    return next((w for w in d["waves"] if w["status"] == "active"), None) or next((w for w in d["waves"] if w["status"] == "planned"), None)


def _column(title, lead, items, shown, shape="", count=None):
    """One of the columns side by side (0.3.0): « stairs » stands its lines one a step above the other, « fence » draws the edge of a place apart."""
    return {"title": title, "lead": lead, "shape": shape, "count": count, "items": items[:shown], "more": max(0, len(items) - shown)}


def _line(text, code="", label="", sub="", tone=""):
    return {"text": text, "code": code, "label": label, "sub": sub, "tone": tone}


def tracks(d, n):
    """Two tracks at the same time (0.3.0, D-F-027, after The Innovator's Dilemma): what exists gets better one wave at a time; a team apart
    builds what comes next and does not wait for the waves."""
    apart = _apart(d)
    if not apart:  # asked for only when a disruptive change waits for its team
        return None if any(p["mode_now"] == "disruptive" and p["stage"] != "done" for p in d["pilots"]) else False
    waves = sorted(d["waves"], key=lambda w: ({"done": 0, "active": 1}.get(w["status"], 2), w["position"], w["number"]))
    stair = [_line(_cut(w["name"], 70), w["code"], sub=L.WAVE_STATUSES[w["status"]], tone={"done": "good", "active": "now"}.get(w["status"], "")) for w in waves]
    p, others = apart[0], ", ".join("{} {}".format(x["code"], x["name"]) for x in apart[1:])
    team = [_line(_cut(p["name"], 90), p["code"], tone="strong")] + [_line(_cut(text, 170) or "à écrire", label=label, tone="" if text else "bad") for label, text in (
        ("Premier client", p["partner"]), ("Équipe", p["team"]), ("Protégée par", p["sponsor"]), ("Rythme", p["pace"]), ("Emprunte", p["borrows"]),
        ("Ne suit pas", p["skips"]), ("Clôtures", p["fences"]))] + ([_line(_cut(others, 90), label="Aussi à part")] if others else [])
    return {"key": "tracks", "title": "Deux voies en même temps", "lead": "Ce qui existe s'améliore une vague à la fois. Une petite équipe à part bâtit la suite, sans attendre les vagues.",
            "blocks": [{"type": "columns", "columns": [
                _column("Ce qui existe, marche par marche", "Une seule vague à la fois, avec toutes les vérifications.", stair or [_line("La première vague est à préparer.")], STAIRS, "stairs"),
                _column("Ce qui vient, sans attendre", "", team, len(team), "fence")]}],
            "note": "D'après The Innovator's Dilemma, de Clayton M. Christensen. Les clôtures sont un ajout maison."}


def where(d, n):
    rated = [f for f in d["functions"] if f["rated"]]
    if not rated:
        return None
    best = sorted((e for e in d["steps"] if e["advantage"]), key=lambda e: (-e["advantage"], e["number"]))
    blocked = [{"code": e["code"], "text": L.FIT_FIRST[e["ground"]["blocked"][0]]} for e in d["steps"] if e["ground"]["verdict"] == "blocked"]
    several = len(rated) > 1 or len(best) < 2  # with one function, its only bar would compare nothing: the steps do
    title, shown = ("Avantage de l'IA par fonction, sur 100", [(f["area"], f["advantage"]) for f in rated]) if several else ("Avantage de l'IA par étape, sur 100", [(e["name"], e["advantage"]) for e in best])
    top = max(v or 0 for _, v in shown) or 1
    blocks = [{"type": "bars", "title": title, "items": [{"label": _cut(label, 40), "value": round(100 * (v or 0) / top), "text": "à chiffrer" if v is None else n.num(v, 0)} for label, v in shown[:ROWS]]}] + _more(shown, ROWS)
    if best:
        blocks.append({"type": "table", "head": ["Par où commencer"] + ["Fonction"] * several + ["Terrain", "Forme d'aide"], "wide": [4] + [3] * several + [1.4, 4],
                       "rows": [[_cell(_cut(e["name"], 70), code=e["code"])] + [_cell(e["area"])] * several + [
                           _cell(n.percent(e["ground"]["score"]), num=True), _cell(L.FIT_HELP[e["ground"]["help"]])] for e in best[:4]]})
    blocks += _list("À préparer d'abord", blocked, 3)
    return {"key": "where", "title": "Où l'IA aide le plus", "lead": "La valeur de chaque étape, croisée avec la qualité du terrain : répétition, données, vérification, erreur rattrapable.",
            "blocks": blocks, "note": "Avantage = valeur de l'étape × terrain{}. Méthode maison, d'après Brynjolfsson et Mitchell (Science, 2017).".format(
                " ; une fonction, ses meilleures étapes (une vague)" if several else "")}


def _who(d, n):
    """Who does the work, before and after: in hours a year once every process says how often it comes back, else in hours of one run of each, over the
    activities where both are known; or in number of activities as long as nobody has given the hours."""
    t, acts = d["totals"], d["activities"]
    if all(sum(t[k].values()) for k in ("actors_before", "actors_after")):
        title, show, sides = _said("Qui fait le travail, en heures par an" if t["actors_by_year"] else "Qui fait le travail, en heures pour une fois de chaque processus", counted(t["activities_known"], t["activities"])), n.hours, (t["actors_before"], t["actors_after"])
    else:
        title, show = "Qui fait le travail, en nombre d'activités", lambda v: "{} activité(s)".format(v)
        sides = [{k: sum(1 for a in acts if a[side] == k) for k in L.ACTORS if k != "none"} for side in ("actor_before", "actor_after")]
    if not all(sum(s.values()) for s in sides):
        return []
    return [{"type": "shares", "title": title, "rows": [
        {"label": label, "total": show(sum(side.values())), "parts": [{"key": k, "label": L.ACTORS[k], "value": side[k], "text": show(side[k])} for k in L.ACTORS if side.get(k)]}
        for label, side in zip(("Aujourd'hui", "Dans la cible"), sides)]}]


def change(d, n):
    rows = [p for p in d["processes"] if p["hours"]["known"] or p["lead_before"] is not None or p["runs_per_year"] is not None]
    if not rows:
        return None
    blocks = [{"type": "table", "head": ["Processus", "Fois par an", "Heures par fois", "Délai (jours)"], "wide": [5, 1.6, 2.6, 2.6], "rows": [
        [_cell(_cut(p["name"], 80), code=p["code"]), _cell(n.num(p["runs_per_year"], 0), num=True),
         _cell("{} → {}".format(n.num(p["hours"]["known_before"]), n.num(p["hours"]["known_target"])), num=True, sub=counted(p["hours"]["known"], p["hours"]["total"]))
         if p["hours"]["known"] else _cell("à mesurer", num=True),
         _cell("{} → {}".format(n.num(p["lead_before"]), "à fixer" if p["lead_target"] is None else n.num(p["lead_target"])) if p["lead_before"] is not None else "à mesurer", num=True)]
        for p in rows[:ROWS]]}] + _more(rows, ROWS) + _who(d, n)
    kept = [{"code": a["code"], "text": _cut(a["checkpoint"])} for a in d["activities"] if a["ai_acts"] and a["checkpoint"]]
    blocks += _list("Ce qu'une personne vérifie", kept, max(2, ROWS - len(rows)))
    return {"key": "change", "title": "Ce qui change dans le travail", "lead": "D'aujourd'hui à la cible, avec toujours une personne qui vérifie.", "blocks": blocks,
            "note": "Ces heures sont une estimation, tant que Testing ne les a pas prouvées." if any(p["hours"]["known"] for p in rows) else
                    "Les heures viendront de la première mesure."}


def keeps(d, n):
    """What the experts keep, and what may be given outside (0.3.0, D-F-028)."""
    told = {key: [_line(_cut(e["name"], 70), e["code"], sub="au client" if key == "client" else "") for e in d["steps"] if e["leaves"] == key] for key in L.LEAVES}
    if not any(told[key] for key in L.LEAVES if key):  # asked for as soon as an AI takes part
        return None if any(t["kind"] in L.AI_KINDS and t["status"] != "dropped" for t in d["tools"]) else False
    ours, theirs = len(told["nothing"]), len(told["client"])
    told["nothing"] += told["client"]
    why = "Gardées par les experts : {}. Au client : {}.".format(ours, theirs) if ours and theirs else "Cela appartient au client." if theirs else "Les experts le gardent."
    blocks = [{"type": "columns", "columns": [_column(title, lead, told[key] or [_line("aucune étape")], ROWS, count=len(told[key])) for key, title, lead in (
        ("nothing", "Rien ne sort", why), ("pieces", "Des morceaux seulement", "Aucun ne sert à rien seul."),
        ("rule", "Selon la règle de l'outil", "Elle est écrite sur sa fiche."))]}]
    if told["pieces"]:
        blocks += _list("Un morceau peut sortir à trois conditions", [{"code": "", "text": text} for text in L.PIECE_RULES], 3)
    return {"key": "keeps", "title": "Ce qui reste dans l'entreprise", "lead": "Étape par étape, ce qu'une IA ou un fournisseur externe peut recevoir.", "blocks": blocks,
            "note": "Étapes encore à décider : {}.".format(len(told[""])) if told[""] else ""}


def models(d, n):
    """One slide while a room can read all the options; else one per tool, the tools with the most options first in the choice."""
    rows = [o for o in d["options"] if o["status"] != "dropped"]
    groups = [g for g in ([o for o in rows if o["tool_id"] == g["tool_id"]] for g in d["compared"]) if g]
    if len(rows) <= ROWS or len(groups) < 2:
        return _models(d, n, rows, "") if rows else None
    names = {t["id"]: t["name"] for t in d["tools"]}
    top = sorted(groups, key=len, reverse=True)[:TOOLS]
    return [_models(d, n, g, names.get(g[0]["tool_id"], "Sans outil précis")) for g in groups if g in top]


def _models(d, n, rows, tool):
    rows = sorted(rows, key=lambda o: (o["status"] != "chosen", o["cost"]["year3"] is None, o["cost"]["year3"] or 0))
    tools = {t["id"]: t for t in d["tools"]}
    ai = any(o["tool_id"] is None or tools[o["tool_id"]]["kind"] in L.AI_KINDS for o in rows)  # only an AI gives « good answers »

    def name(tool_id):
        return "" if tool or tool_id is None else tools[tool_id]["name"]
    blocks = [{"type": "table", "head": ["Option", "Où ça tourne", "Par mois", "Au départ", "Sur 3 ans", "Les données"] + ["Bonnes réponses"] * ai, "wide": [4, 2.3, 1.5, 1.6, 1.6, 2.4] + [2.1] * ai,
               "marked": [i for i, o in enumerate(rows[:ROWS]) if o["status"] == "chosen"],
               "rows": [[_cell(_cut(o["name"], 60), code=o["code"], sub=name(o["tool_id"])), _cell(L.PLACES[o["place"]])]
                        + [_cell(n.money(v), num=True, sub=_work(o, months, start, n)) for v, months, start in ((_month(o), 1, 0), (_first(o), 0, 1), (o["cost"]["year3"], costs.MONTHS, 1))] + [_cell(L.DATA_PLACES[o["data_place"]], tone="bad" if o["data_ok"] == "no" else "")]
                        + [_cell(n.percent(o["real"]) if o["real"] is not None else "à mesurer", num=True)] * ai for o in rows[:ROWS]]}] + _more(rows, ROWS)
    mine = {o["tool_id"] for o in rows}
    blind = {o["tool_id"] for o in rows if costs.allowed(o) and not o["cost"]["people_counted"]}  # hours that nobody can price yet: which one is the cheapest is unknown
    turns = [(name(g["tool_id"]), g["leaders"]["1"]) for g in d["compared"] if g["leaders"]["1"] and g["tool_id"] in mine - blind]
    if turns:
        blocks.append({"type": "list", "title": "La moins chère, de mois en mois", "items": [
            {"label": label, "code": ", ".join([step["code"]] + step["ties"]), "text": ("à partir du mois {}".format(step["start"]) if step["start"] else "du début") + (", à égalité" if step["ties"] else "")}
            for label, steps in turns[:TOOLS] for step in steps[:3]]})
    people = "" if all(o["cost"]["people_counted"] for o in rows) else "Travail des gens non compté : aucun taux horaire"
    note = _said(_prices(rows), people)
    return {"key": "models", "title": "Où et à quel prix · " + tool if tool else "Modèles et infrastructures", "lead": "Le même travail, dans plusieurs endroits et à plusieurs prix.", "blocks": blocks, "note": note}


def _work(o, months, start, n):
    """« + 40 h »: the work of people that the amount above leaves out, as long as no hourly rate is given."""
    c = o["cost"]
    hours = 0 if c["people_counted"] or c["month"] is None else months * (c["hours"]["admin"] or 0) + start * (c["hours"]["setup"] or 0)
    return "+ " + n.hours(hours) if hours else ""


def _prices(rows):
    """How far the prices of the slide can be checked: a date and a source are said of all of them only when all have one."""
    priced = [o for o in rows if any(o[f] is not None for f in costs.PRICES)]
    dates, sources = sorted(o["price_date"] for o in priced if o["price_date"]), sum(1 for o in priced if o["source"])
    if not priced:
        return ""
    if len(dates) == sources == len(priced):
        return "Prix vérifiés le {}. Leurs sources sont dans l'outil.".format(dates[0])
    return "Prix datés : {1} sur {0} · Sources notées : {2} sur {0}".format(len(priced), len(dates), sources)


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
            + [{"type": "tiles", "items": [_tile("Heures de formation", n.hours(sum(total)) if total else "—", "pour tous" if len(total) == len(rows) else "{} formation(s) chiffrée(s) sur {}".format(len(total), len(rows)))] + _people(d, n)}]}


def ideas(d, n):
    """The proofs of concept that wait for their answer (0.5.0, D-F-035): what each should bring, and what it is set up with. Shown once one of
    them says it; what the others have not written yet is said, never hidden."""
    rows = sorted((p for p in d["pilots"] if p["stage"] != "done"), key=lambda p: ({"idea": 0, "ready": 1}.get(p["stage"], 2), p["number"]))
    if not any(p["benefits"] or p["tooling"] or p["hardware"] for p in rows):
        return False
    few = len(rows) <= 3  # a full sentence while there is room for it
    name, gain, means, team = (70, 170, 110, 90) if few else (48, 110, 60, 45)

    def said(text, limit, empty="à écrire", sub=""):
        return _cell(_cut(text, limit) or empty, tone="" if text else "bad", sub=_cut(sub, limit))
    return {"key": "ideas", "title": "Les idées à prouver", "lead": "Ce que chacune rapporterait, et avec quoi on la met en place.",
            "blocks": [{"type": "table", "head": ["Idée", "Retombées attendues", "Outils et matériel", "Équipe", "Budget"], "wide": [2.8, 4.2, 4, 2.1, 1.2], "rows": [
                [_cell(_cut(p["name"], name), code=p["code"], sub=L.STAGES[p["stage"]]), said(p["benefits"], gain),
                 said(p["tooling"] or p["hardware"], means, sub=p["hardware"] if p["tooling"] else ""), said(p["team"], team, "à nommer"),
                 _cell(n.money(p["budget"]), num=True)] for p in rows[:ROWS]]}]
            + _more(rows, ROWS)}


def proof(d, n):
    if not d["pilots"]:
        return None
    rows, criteria = [], []
    for of, p in enumerate(d["pilots"][:ROWS]):
        met = sum(1 for c in p["criteria"] if c["met"])
        rows.append([_cell(_cut(p["name"], 80), code=p["code"]), _cell(L.PILOT_KINDS[p["kind"]]),
                     _cell("{} sur {}".format(met, len(p["criteria"])) if p["criteria"] else "aucun critère", tone="" if p["criteria"] else "bad", num=True),
                     _cell(L.STAGES[p["stage"]]), _cell(L.DECISIONS[p["decision"]] if p["decision"] else "à prendre",
                                                        tone={"extend": "good", "stop": "bad"}.get(p["decision"], ""))])
        for rank, c in enumerate(p["criteria"]):
            unit = "\u00a0" + c["unit"] if c["unit"] else ""
            state = ("à mesurer", "") if c["met"] is None else ("atteint", "good") if c["met"] else ("pas encore", "warn")
            criteria.append((rank, of, [_cell(_cut(c["name"], 80), code=c["code"], sub=p["code"])]
                             + [_cell(n.num(c[k]) + (unit if c[k] is not None else ""), num=True) for k in ("baseline", "target", "real")] + [_cell(state[0], tone=state[1])]))
    blocks = [{"type": "table", "head": ["Preuve de concept", "Chez qui", "Critères atteints", "Avancement", "Décision"], "wide": [5, 2.4, 2, 2, 1.8], "rows": rows}] + _more(d["pilots"], ROWS)
    if criteria:  # the first criterion of each pilot before the second of any: none is left out because another has a long list
        shown = sorted(sorted(criteria, key=lambda c: c[:2])[:5], key=lambda c: (c[1], c[0]))
        blocks += [{"type": "table", "head": ["Critère écrit d'avance", "Avant", "Cible", "Mesuré", "État"], "wide": [5.6, 1.7, 1.7, 1.7, 2], "rows": [row for *_, row in shown]}] + _more(criteria, 5)
    return {"key": "proof", "title": "Prouver avant de déployer", "lead": "Une démonstration courte, avec ses critères écrits d'avance.", "blocks": blocks}


def risks(d, n):
    high = sorted((r for r in d["risks"] + d["fmea"] if r["high"]), key=lambda r: (r["control"] == "passed", -(r.get("score") or r.get("rpn") or 0)))
    rows = high or sorted(d["risks"], key=lambda r: -r["score"])
    if not rows:
        return None
    return {"key": "risks", "title": "Les risques, et ce qui prouve qu'on les contrôle", "lead": "Un risque élevé n'est contrôlé que lorsqu'un essai le prouve.",
            "blocks": [{"type": "table", "head": ["Ce qui peut mal tourner", "Ce qu'on fait", "Essai", "Contrôle"], "wide": [4.2, 4.2, 2.9, 1.7], "rows": [
                [_cell(_cut(r.get("title") or r.get("failure_mode"), 90), code=r["code"]), _cell(_cut(r["action"], 130) or "à décider", tone="" if r["action"] else "bad"),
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
            + [{"type": "bars", "title": "Où en est le chantier : étapes qui ont franchi chaque phase", "items": [
                {"label": name, "value": round(100 * (counts[key]["ok"] + counts[key]["skip"]) / total), "text": "{} sur {}".format(counts[key]["ok"] + counts[key]["skip"], total)}
                for key, name, *_ in L.SITE]}] if total else []}


def gains(d, n):
    t = d["totals"]
    if not d["gains"] and t["hours_year"] is None:
        return None
    blocks = []
    tools = t["tool_cost_year"] or t["tools_unpriced"]  # the tools are in none of the three bars: an estimate without them would look smaller than its proof (FGA-1)
    for title, show, values in ((_said("Heures par an", counted(t["activities_counted"], t["activities"])), n.hours, (t["hours_year"], t["measured_year"], t["proven_year"])),
                                ("Argent par an, avant le coût des outils" if tools else "Argent par an", n.money, (t["estimated_money"], t["measured_money"], _add(t["proven_money"], t["proven_gains"])))):
        top = max([abs(v) for v in values if v is not None] or [0])
        if top:
            blocks.append({"type": "bars", "title": title, "items": [{"label": label, "value": round(100 * max(0, v or 0) / top), "text": show(v)}
                                                                    for label, v in zip(("Estimé", "Mesuré", "Prouvé dans Testing"), values)]})
    best = sorted((g for g in d["gains"] if g["sign"] > 0), key=lambda g: (g["value"] is None, -(g["value"] or 0)))
    room = 3 if blocks else ROWS  # under the charts, three rows
    if best:
        blocks += [{"type": "table", "head": ["Face aux clients et aux coûts", "Nature", "Compte pour", "S'appuie sur"], "wide": [3.8, 2.4, 2.4, 3.8],
                       "rows": [[_cell(_cut(g["title"], 70), code=g["code"]), _cell(L.GAIN_KINDS[g["kind"]]), _cell("à chiffrer" if g["value"] is None else n.money(g["value"]), num=True),
                                 _cell(_cut(g["evidence"], 130) or "à écrire", tone="" if g["evidence"] else "bad")] for g in best[:room]]}] + _more(best, room)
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
    open_costs = "coût à choisir pour " + ", ".join(t["tools_unpriced"][:4]) if t["tools_unpriced"] else ""
    blocks = [{"type": "big", "text": s["decision"]},
              {"type": "tiles", "items": [_invest(t, n), _tile("Nouveaux outils, par an", n.money(t["tool_cost_year"]), open_costs),
                                          _tile("Première vague", first["code"] if first else "—", _cut(first["name"], 60) if first else "à choisir")]}]
    if todo:
        blocks.append({"type": "list", "title": "Ce qui vient ensuite", "items": [{"code": "", "text": a["text"]} for a in todo]})
    return {"key": "decision", "title": "La décision demandée", "lead": "", "blocks": blocks}


# key, builder, what is missing when it does not show, page that fills it. After the essential, the order of the building site (0.4.0, D-F-033)
SLIDES = (("cover", cover, "", ""), ("essential", essential, "", ""), ("winds", winds, "Pourquoi maintenant : notez ce qui menace l'entreprise.", "challenges"),
          ("tracks", tracks, "Deux voies en même temps : une équipe à part, dans un projet pilote disruptif.", "pilots"),
          ("where", where, "Où l'IA aide le plus : répondez aux cinq questions d'une étape.", "fit"),
          ("change", change, "Ce qui change dans le travail : décrivez un premier processus.", "tree"),
          ("keeps", keeps, "Ce qui reste dans l'entreprise : dites, étape par étape, ce qui peut sortir.", "fit"),
          ("models", models, "Modèles et infrastructures : comparez au moins deux options.", "options"),
          ("deploy", deploy, "Déployer une vague à la fois : préparez la première vague.", "priorities"),
          ("risks", risks, "Les risques et leur preuve : notez ce qui peut mal tourner.", "risks"),
          ("ideas", ideas, "", ""), ("proof", proof, "Prouver avant de déployer : ajoutez une preuve de concept.", "pilots"),
          ("learn", learn, "Former les gens d'abord : dites qui doit apprendre quoi.", "training"),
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
        made = make(data, n)
        if made:
            slides += made if isinstance(made, list) else [made]
        elif made is None:  # False: this company does not need it
            missing.append({"key": key, "text": text, "page": page})
    return {"slides": _tidy(slides), "missing": missing}
