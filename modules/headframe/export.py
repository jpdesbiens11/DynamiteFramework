"""CSV of Forge for a spreadsheet (0.1.0): the before / after, the priorities, the gains, the risks and the process DFMEA.
The way back is « ↔ IA » (JSON, with a preview); a CSV only leaves."""
import csv
import io

from core.errors import ApiError
from core.files import RawFile

from . import costs, crud, labels as L, model, reality
from .tables import T


def _names(rows, ids, field="name"):
    return ", ".join(r[field] for r in rows if r["id"] in ids)


def _one(rows, item_id, field="code"):
    return next((r[field] for r in rows if r["id"] == item_id), "")


def _tests(r):
    return ", ".join("{} ({})".format(t["test_id"], t["verdict_label"]) for t in r["tests"])


def compare(d):
    head = ["Processus", "Étape", "Activité", "Nom", "Qui aujourd'hui", "Outils aujourd'hui", "Heures aujourd'hui", "Qui dans la cible", "Outils cible",
            "Heures cible", "Heures mesurées", "Contrôle humain"]
    rows = []
    for e in d["steps"]:
        for a in (a for a in d["activities"] if a["step_id"] == e["id"]):
            rows.append([_one(d["processes"], e["process_id"], "name"), "{} {}".format(e["code"], e["name"]), a["code"], a["name"], L.ACTORS[a["actor_before"]],
                         _names(d["tools"], a["tools_before"]), a["hours_before"], L.ACTORS[a["actor_after"]], _names(d["tools"], a["tools_after"]),
                         a["hours_after"], a["hours_measured"], a["checkpoint"]])
    return head, rows


def priorities(d):
    head = ["Rang", "Étape", "Nom", "Fonction", "Heures par an", "Argent par an", "Effet employés", "Effet clients", "Effort", "Valeur", "Priorité", "Vague"]
    ranked = sorted(d["steps"], key=lambda e: (e["priority"] is None, -(e["priority"] or 0), e["number"]))
    return head, [[n if e["priority"] is not None else "", e["code"], e["name"], e["area"], e["hours_year"], e["money_year"], e["employee_effect"],
                   e["customer_effect"], e["effort"], e["value"], e["priority"], _one(d["waves"], e["wave_id"])] for n, e in enumerate(ranked, start=1)]


def challenges(d):  # 0.6.0 (D-F-039)
    head = ["Défi", "Titre", "D'où il vient", "Force (1 à 5)", "Quand", "Ce qui se passe", "Si on ne fait rien", "L'ouverture", "Ce qui y répond", "Heures libérées par an", "Argent par an, outils payés",
            "Argent mesuré par an", "Argent prouvé par an", "À investir une fois", "Faits sûrs", "Questions ouvertes"]
    rows = []
    for c in d["challenges"]:
        f = c["figures"] or {"year": {}, "money": {}}
        rows.append([c["code"], c["title"], L.FAMILIES[c["family"]], c["force"], L.HORIZONS[c["horizon"]], c["story"], c["if_nothing"], c["opening"],
                     ", ".join(r["code"] for key in ("processes", "steps", "pilots", "tools", "trainings") for r in d[key] if r["id"] in c[key]),
                     f["year"].get("freed"), f["money"].get("net"), f["money"].get("measured"), f["money"].get("proven"), f["money"].get("invest"), c["evidence"]["solid"], c["evidence"]["open"]])
    return head, rows


def questions(d):
    """What to ask, the strongest challenge first, with an empty column: the sheet one takes to a meeting."""
    head = ["Défi", "Titre", "Question", "Code", "Réponse", "Niveau", "Source"]
    return head, [[c["code"], c["title"], f["question"], f["code"], f["text"], "" if f["open"] else L.EVIDENCE[f["level"]], f["source"]]
                  for c in d["challenges"] for f in sorted(d["facts"], key=lambda f: not f["open"]) if f["challenge_id"] == c["id"] and f["question"]]


def branches(d):  # 0.6.0 (D-F-037)
    head = ["Rang", "Branche", "Nom", "Fonction", "Nature du travail", "Où", "Grande branche", "Fois par an", "Heures par an, aujourd'hui", "Heures libérées par an", "Heures mesurées par an", "Heures prouvées par an",
            "Argent par an, outils payés", "Argent mesuré par an", "Argent prouvé par an", "Outils par an", "À investir une fois", "Remboursé en mois", "Délai aujourd'hui (jours)", "Délai cible", "Délai mesuré",
            "Bon terrain", "Étapes évaluées", "Effort", "Priorité", "À noter"]
    rows, rank = [], 0
    for r in d["branches"]["rows"]:
        if r["at"] != "site":
            rows.append(["", r["code"], r["name"], "", "", "Diamond"] + [None] * (len(head) - 6))
            continue
        rank += r["priority"] is not None
        year, money, lead = r["year"], r["money"], r["lead"]
        rows.append([rank if r["priority"] is not None else "", r["code"], r["name"], r["area"], L.NATURES[r["nature"]], "Forge", r["group"], year["runs"], year["today"], year["freed"], year["measured"], year["proven"],
                     money["net"], money["measured"], money["proven"], money["tools"], money["invest"], money["payback"], lead["before"], lead["target"], lead["real"],
                     r["ground"]["good"], r["ground"]["rated"], r["effort"], r["priority"], ", ".join(L.MISSING[k] for k in r["missing"])])
    return head, rows


def gains(d):
    head = ["Code", "Gain", "Nature", "Client", "Montant par an", "Confiance (%)", "Compté", "Mesuré", "Prouvé dans Testing", "Mesure dans Testing", "Étape", "Pilote", "S'appuie sur"]
    return head, [[g["code"], g["title"], L.GAIN_KINDS[g["kind"]], g["customer"], g["amount"], g["confidence"], None if g["value"] is None else round(g["value"], 2), g["measured"],
                   g["proof"]["after"] if reality.closed(g["proof"]) else None, g["proof"]["code"] if g["proof"] else "",
                   _one(d["steps"], g["step_id"]), _one(d["pilots"], g["pilot_id"]), g["evidence"]] for g in d["gains"]]


def risks(d):
    head = ["Code", "Risque", "Cause", "Conséquence", "Catégorie", "P", "I", "Score", "Niveau", "Réponse", "Action", "Statut", "Responsable", "Échéance",
            "Essais", "Contrôle", "Score résiduel"]
    return head, [[r["code"], r["title"], r["cause"], r["consequence"], L.RISK_CATEGORIES[r["category"]], r["probability"], r["impact"], r["score"],
                   r["level"]["label"], L.RESPONSES[r["response"]], r["action"], L.ACTION_STATUSES[r["action_status"]], r["owner_name"], r["due_date"],
                   _tests(r), L.CONTROL[r["control"]], r["residual_score"]] for r in d["risks"]]


def fmea(d):
    head = ["Code", "Activité", "Mode de défaillance", "Effet", "S", "Cause", "O", "Prévention", "Contrôle actuel", "D", "RPN", "AP", "Action", "Statut",
            "Responsable", "Échéance", "Essais", "Contrôle"]
    return head, [[x["code"], "{} {}".format(_one(d["activities"], x["activity_id"]), _one(d["activities"], x["activity_id"], "name")), x["failure_mode"],
                   x["effect"], x["severity"], x["cause"], x["occurrence"], x["prevention"], x["current_control"], x["detection"], x["rpn"], x["ap"], x["action"],
                   L.ACTION_STATUSES[x["action_status"]], x["owner_name"], x["due_date"], _tests(x), L.CONTROL[x["control"]]] for x in d["fmea"]]


def fit(d):  # 0.2.0
    head = ["Étape", "Nom", "Fonction"] + [short for _key, short, _question in L.FIT] + ["Terrain (%)", "Verdict", "Valeur (%)", "Avantage", "Forme d'aide", "Peut sortir"]
    return head, [[e["code"], e["name"], e["area"]] + [L.FIT_ANSWERS.get(e[key], "") for key, _short, _question in L.FIT]
                  + [e["ground"]["score"], L.FIT_VERDICTS[e["ground"]["verdict"]], e["relative"], e["advantage"], L.FIT_HELP[e["ground"]["help"]], L.LEAVES[e["leaves"]]] for e in d["steps"]]


def options(d):
    head = ["Code", "Option", "Outil ou agent", "Où ça tourne", "Modèle d'IA", "Fournisseur", "Statut", "Payé par mois", "Payé au départ", "Travail des gens par mois", "Travail des gens au départ",
            "Première année", "Trois ans", "Par demande", "Données", "Permis", "Bonnes réponses (%)", "Source", "Prix vérifié le", "Il manque"]
    cols = T["options"].cols
    return head, [[o["code"], o["name"], _one(d["tools"], o["tool_id"], "name"), L.PLACES[o["place"]], o["model"], o["provider"], L.OPTION_STATUSES[o["status"]]]
                  + [o["cost"][k] for k in ("month", "first", "people_month", "people_first", "year1", "year3", "per_request")]
                  + [L.DATA_PLACES[o["data_place"]], L.YESNO[o["data_ok"]], o["real"], o["source"], o["price_date"], ", ".join(cols[f].label for f in o["cost"]["missing"])] for o in d["options"]]


def curves(d):
    """The money spent month after month by each option, for the use typed: ready for a chart in a spreadsheet."""
    ready = [o for o in d["options"] if o["cost"]["month"] is not None]
    return ["Mois"] + [o["code"] + " " + o["name"] for o in ready], [
        [month] + [round(costs.spent(o["cost"], o["life_years"], month), 2) for o in ready] for month in range(costs.MONTHS + 1)] if ready else []


def training(d):
    head = ["Code", "Formation", "Pour qui", "Savoir-faire", "Forme", "Avancement", "Personnes", "Formées", "Heures par personne", "Heures en tout", "Date", "Étape", "Outil", "Questions du test"]
    return head, [[f["code"], f["title"], f["audience"], f["skill"], L.FORMATS[f["format"]], L.TRAINING_STATUSES[f["status"]], f["people"], f["trained"], f["hours"], f["hours_total"], f["date"],
                   _one(d["steps"], f["step_id"]), _one(d["tools"], f["tool_id"], "name"), f["topic"]["questions"] if f["topic"] else None] for f in d["trainings"]]


def rollout(d):
    head = ["Étape", "Nom", "Fonction"] + ["{}. {}".format(n, name) for n, (_key, name, *_) in enumerate(L.SITE, 1)]
    return head, [[r["code"], r["name"], r["area"]] + ["{} · {}".format(L.PHASE_STATES[p["state"]], p["text"]) for p in (r["phases"][key] for key, *_ in L.SITE)] for r in d["rollout"]["steps"]]


SHEETS = {"challenges": challenges, "questions": questions, "compare": compare, "branches": branches, "priorities": priorities, "gains": gains, "risks": risks, "fmea": fmea, "fit": fit, "options": options, "curves": curves, "training": training,
          "rollout": rollout}


def _cell(value):
    if value is None:
        return ""
    if isinstance(value, float):
        value = int(value) if value.is_integer() else value
        return str(value).replace(".", ",")
    if isinstance(value, int):
        return str(value)
    text = str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text  # a text never becomes a formula in the spreadsheet


def api_export(ctx):
    pid = crud.access(ctx)
    what = ctx.params["what"]
    if what not in SHEETS:
        raise ApiError(404, "Export « {} » inconnu. Correctif : {}.".format(what[:20], ", ".join(SHEETS)))
    head, rows = SHEETS[what](model.build(ctx.conn, pid))
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";")
    writer.writerow(head)
    writer.writerows([[_cell(v) for v in r] for r in rows])
    key = ctx.conn.execute("SELECT key FROM projects WHERE id = ?", (pid,)).fetchone()["key"]
    return RawFile(("\ufeff" + out.getvalue()).encode("utf-8"), "{}_headframe_{}.csv".format(key, what), "text/csv")
