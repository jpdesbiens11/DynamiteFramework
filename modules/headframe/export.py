"""CSV of Headframe for a spreadsheet (0.1.0): the before / after, the priorities, the gains, the risks and the process DFMEA.
The way back is « ↔ IA » (JSON, with a preview); a CSV only leaves."""
import csv
import io

from core.errors import ApiError
from core.files import RawFile

from . import crud, labels as L, model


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


def gains(d):
    head = ["Code", "Gain", "Nature", "Client", "Montant par an", "Confiance (%)", "Compté", "Mesuré", "Étape", "Pilote", "S'appuie sur"]
    return head, [[g["code"], g["title"], L.GAIN_KINDS[g["kind"]], g["customer"], g["amount"], g["confidence"], round(g["value"], 2), g["measured"],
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


SHEETS = {"compare": compare, "priorities": priorities, "gains": gains, "risks": risks, "fmea": fmea}


def _cell(value):
    if value is None:
        return ""
    if isinstance(value, float):
        value = int(value) if value.is_integer() else value
        return str(value).replace(".", ",")
    text = str(value)
    return "'" + text if text[:1] in "=+-@\t\r" else text  # a text never becomes a formula in the spreadsheet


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
