"""Waves (0.1.0, JP: « travailler par priorité fonctionnelle selon les gains possibles, pas tout en même temps »).

A wave carries a few steps, of one function by preference. Rules held here, whatever the screen:
  - one active wave at a time in a Space;
  - a wave starts with at least one step;
  - a wave does not end while a high risk of its steps has no passed test, unless a person writes why (kept with the wave).
"""
from core import audit, db
from core.errors import ApiError

from . import compute, crud, labels as L, model
from .api import answer, item_of
from .tables import T

WHY = 15  # letters a reason needs, at least


def _wave(ctx, pid):
    return item_of(ctx, pid, T["waves"])


def api_place(ctx):
    """PUT /steps/<id>/wave {wave_id | null}: the step joins a wave, or leaves it."""
    pid = crud.access(ctx, "editor")
    step = item_of(ctx, pid, T["steps"])
    wave_id = ctx.body.get("wave_id")
    wave = crud.row(ctx.conn, pid, T["waves"], int(wave_id)) if str(wave_id or "").isdigit() else None
    if wave and wave["status"] == "done":
        raise ApiError(409, "La vague {} est terminée. Correctif : placez l'étape dans une vague planifiée ou en cours.".format(crud.code("waves", wave["number"])))
    now = ctx.conn.execute("SELECT number, status FROM headframe_waves WHERE id = ? AND archived = 0", (step["wave_id"],)).fetchone()
    if now and now["status"] == "done":  # nothing could put it back
        raise ApiError(409, "{} fait partie de la vague {}, terminée : elle y reste. Correctif : pour la changer encore, ajoutez une nouvelle étape dans une autre vague.".format(
            crud.code("steps", step["number"]), crud.code("waves", now["number"])))
    place(ctx, step, wave)
    return answer(ctx, pid)


def place(ctx, step, wave):
    ctx.conn.execute("UPDATE headframe_steps SET wave_id = ?, updated_by = ?, updated_at = ? WHERE id = ?",
                     (wave["id"] if wave else None, ctx.user["id"], db.utc_now(), step["id"]))
    audit.log_action(ctx.conn, ctx.user["id"], "headframe_steps_wave", "headframe_steps", step["id"],
                     {"code": crud.code("steps", step["number"]), "wave": crud.code("waves", wave["number"]) if wave else ""}, ctx.ip)


def api_status(ctx):
    """PUT /waves/<id>/status {status, note}: planned | active | done."""
    pid = crud.access(ctx, "editor")
    wave = _wave(ctx, pid)
    status = str(ctx.body.get("status") or "")
    if status not in L.WAVE_STATUSES:
        raise ApiError(400, "Statut « {} » inconnu. Correctif : {}.".format(status[:20], ", ".join(L.WAVE_STATUSES)))
    data = model.build(ctx.conn, pid)
    now = next(w for w in data["waves"] if w["id"] == wave["id"])
    note = str(ctx.body.get("note") or "").strip()[:2000]
    if status == "active":
        other = next((w for w in data["waves"] if w["status"] == "active" and w["id"] != wave["id"]), None)
        if other:
            raise ApiError(409, "La vague {} « {} » est déjà en cours : une seule à la fois. Correctif : terminez-la d'abord.".format(other["code"], other["name"]))
        if not now["steps"]:
            raise ApiError(409, "La vague {} n'a aucune étape. Correctif : placez-y au moins une étape avant de la démarrer.".format(now["code"]))
    if status == "done" and wave["status"] != "active":
        raise ApiError(409, "La vague {} n'a pas démarré. Correctif : démarrez-la avant de la terminer.".format(now["code"]))
    if status == "done" and now["open_risks"] and len(note) < WHY:
        raise ApiError(409, "Risque(s) élevé(s) sans essai réussi : {}. Correctif : réussissez l'essai lié, ou écrivez pourquoi vous terminez quand "
                            "même (une phrase).".format(", ".join(now["open_risks"][:12])))
    ctx.conn.execute("UPDATE headframe_waves SET status = ?, closing_note = ?, closed_at = ?, updated_by = ?, updated_at = ? WHERE id = ?",
                     (status, note if status == "done" else "", db.utc_now() if status == "done" else "", ctx.user["id"], db.utc_now(), wave["id"]))
    audit.log_action(ctx.conn, ctx.user["id"], "headframe_waves_" + status, "headframe_waves", wave["id"],
                     {"code": now["code"], "open_risks": now["open_risks"] if status == "done" else [], "note": note[:200]}, ctx.ip)
    return answer(ctx, pid)


def api_suggest(ctx):
    """POST /waves/suggest {area?}: a planned wave with the best steps of one function -- the best function when none is given."""
    pid = crud.access(ctx, "editor")
    data = model.build(ctx.conn, pid)
    free = [e for e in data["steps"] if e["open"] and not e["wave_id"] and e["priority"] is not None]
    area = str(ctx.body.get("area") or "") or (data["areas"][0]["area"] if data["areas"] else "")
    steps = compute.next_wave([e for e in free if e["area"] == area], data["settings"]["wave_limit"])
    if not steps:
        raise ApiError(409, "Aucune étape à proposer{}. Correctif : donnez l'effort (1 à 5), et les heures ou l'argent, des étapes qui ne sont pas encore dans une vague.".format(
            " pour « {} »".format(area) if area else ""))
    number = ctx.conn.execute("SELECT COALESCE(MAX(number), 0) + 1 FROM headframe_waves WHERE project_id = ?", (pid,)).fetchone()[0]
    wave_id = crud.insert(ctx.conn, ctx.user["id"], pid, T["waves"], {"name": "Vague {} · {}".format(number, area)[:120]}, ctx.ip)
    wave = crud.row(ctx.conn, pid, T["waves"], wave_id)
    for e in steps:
        place(ctx, e, wave)
    return answer(ctx, pid, created=wave_id, placed=[e["code"] for e in steps])
