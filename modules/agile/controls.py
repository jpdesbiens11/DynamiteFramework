"""Statuses the code recognises by their name: the checks before a step, the gaps Goldmine lists, the lists that leave
a rejected item out. Renamed in the settings, such a status would lose its check without a word, so its name is kept
(workflow.api_update_status); any other status is renamed freely.
"""
from core.errors import ApiError

REQUIREMENT, PROBLEM, ECN = "requirement", "problem", "ecn"
CONTROLS = {  # {who uses the workflow: {status: what depends on its name}}
    REQUIREMENT: {
        "Customer Clarification": "on n'en sort que si toutes les questions sont fermées",
        "Accepted": "la norme proposée par une IA doit être confirmée avant",
        "Allocated": "Goldmine liste ce qui manque",
        "Implemented": "Goldmine liste ce qui manque",
        "In Verification": "Goldmine liste les références de vérification qui manquent",
        "Verified": "la méthode et la référence de vérification sont exigées avant",
        "Rejected": "Testing et Pugh laissent ce requirement de côté",
        "Obsolete": "Testing et Pugh laissent ce requirement de côté"},
    PROBLEM: {
        "In Analysis": "un ECN se dérive à partir d'ici",
        "Derived to ECN": "un ECN lié est exigé avant",
        "Closed": "l'ECN fermé ou la cause racine est exigé avant"},
    ECN: {
        "Submitted": "la fiche ECN complète est exigée avant",
        "CCB Review": "le Dashboard liste les ECN à revoir",
        "Approved": "les approbateurs CCB sont exigés avant",
        "In Verification": "les Sub-tasks terminées sont exigées avant",
        "Closed": "l'effectivité et la référence de vérification sont exigées avant"},
}
USERS = {"pr": PROBLEM, "bug": PROBLEM, "ecn": ECN}


def of_workflow(conn, workflow_id):
    """{status name: what depends on it} for the types that use this workflow."""
    out = {}
    for r in conn.execute("SELECT is_requirement, change_role FROM agile_issue_types WHERE workflow_id = ?", (workflow_id,)):
        out.update(CONTROLS[REQUIREMENT] if r["is_requirement"] else CONTROLS.get(USERS.get(r["change_role"]), {}))
    return out


def describe(conn, workflow_id):
    """For the settings: what each status carries, and the checks that no status carries any more (renamed or deleted)."""
    wanted = of_workflow(conn, workflow_id)
    names = {r[0] for r in conn.execute("SELECT name FROM agile_statuses WHERE workflow_id = ?", (workflow_id,))}
    kept = {n: what for n, what in wanted.items() if n in names}
    return {"controls": kept, "lost_controls": {n: what for n, what in wanted.items() if n not in names} if kept else {}}


def check_rename(conn, status, name):
    what = of_workflow(conn, status["workflow_id"]).get(status["name"])
    if what and name != status["name"]:
        raise ApiError(409, "Le status « {} » porte un contrôle : {}. Renommé « {} », il ne le ferait plus. Correctif : gardez son nom, ou "
                            "ajoutez un autre status à côté.".format(status["name"], what, name))
