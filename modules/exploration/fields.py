"""Exploration (0.60.137 / 0.60.138): the fields added to a task after D-B-019 -- countries, effort, assignee -- and
the country tag at the start of a title. Called by plan.clean() so that every write (dialog, grid, import) agrees.

- country: one or several ISO codes, « CA, CH » (D-O-151); names in French or English accepted.
- a title that starts with a tag -- [Ca], [Sa], [Ca+Sa], [CH] -- gives its countries; the tag leaves the title.
- assignee_id: a person of the plan's assignee list (exploration_people, D-O-151), with or without an account.
- skill: one or several words, « CFD, C++ », kept as typed; the competencies of Diamond's catalogue (PCB, FEA…) are proposed with
  their icon, by their code (0.4.0, D-F-032).
"""
import re
import sqlite3

from core.errors import ApiError

from . import countries

MAX_SKILLS = 8
SKILL_SPLIT = re.compile(r"\s*[,;+/]\s*")


def assignees(conn, project_id):
    return [dict(r) for r in conn.execute("SELECT id, name, country, user_id FROM exploration_people WHERE project_id = ? "
                                          "ORDER BY position, lower(name)", (project_id,))]


def _competencies(conn, project_id):
    """The competencies of Diamond (code, name, icon), those of this Space's grid first (`grid`)."""
    try:
        from modules.diamond import competencies
        grid = competencies.columns(conn, project_id)
        out = [{"code": c["code"], "name": c["name"], "icon": c["icon"], "grid": c["code"] in grid}
               for c in competencies.catalog(conn, active_only=True)]
    except (ImportError, sqlite3.Error, KeyError):
        return []
    return sorted(out, key=lambda c: (not c["grid"], grid.index(c["code"]) if c["grid"] else 0))


def skill_catalog(conn, project_id):
    """The skills proposed by the plan: the words already typed in this Space (a skill is free text), then Diamond's competencies."""
    known = _competencies(conn, project_id)
    codes = {c["code"].lower() for c in known}
    words = {}
    for row in conn.execute("SELECT skill FROM exploration_tasks WHERE project_id = ? AND skill <> ''", (project_id,)):
        for word in SKILL_SPLIT.split(row[0].strip()):
            word = " ".join(word.split())
            if word and word.lower() not in codes:
                words.setdefault(word.lower(), word)
    return [{"code": w, "name": w} for _, w in sorted(words.items())] + known


def extra(conn, project_id):
    return {"assignees": assignees(conn, project_id), "skills": skill_catalog(conn, project_id)}


def skills_key(value, catalog):
    """'pcb, cfd' -> 'PCB, CFD' (the code of a competency, a word of the Space whatever its accents); another word stays as typed."""
    by = {}
    for c in catalog or []:
        by[c["code"].lower()] = c["code"]
        if not c.get("icon"):  # the full name of a competency is a word like any other: « Mécanique » is not turned into MECH
            by[countries._norm(c["name"])] = c["code"]
    parts = value if isinstance(value, (list, tuple)) else SKILL_SPLIT.split(str(value or "").strip())
    out = []
    for part in parts:
        part = " ".join(str(part or "").split())
        if not part:
            continue
        if len(part) > 40:
            raise ApiError(400, "Skill « {}… » : 40 caractères au maximum. Correctif : raccourcissez-le, ou séparez deux skills par une virgule."
                                .format(part[:20]))
        code = by.get(part.lower()) or by.get(countries._norm(part)) or part
        if code not in out:
            out.append(code)
    if len(out) > MAX_SKILLS:
        raise ApiError(400, "{} skills au maximum par task ({} reçus). Correctif : gardez les plus importants.".format(MAX_SKILLS, len(out)))
    return ", ".join(out)


BUY = "buy"  # 0.60.142 (D-O-155): a purchase with a supplier lead time
BUY_DEFAULTS = {"burst_weeks": 1.0, "receipt_weeks": 0.4}
BUY_FIELDS = ("burst_weeks", "lead_weeks", "receipt_weeks")


def clean_buy(body, out, current=None):
    """« Achat — délai fournisseur » (0.60.142, D-O-155): a burst of work (quote, order), a supplier lead time with no
    hours and no HR cost, then a short receipt / inspection that ends on a milestone. The task's duration is the sum of
    the three, so the schedule and the critical path keep working on durations; the effort counts only the burst and the
    receipt. Back to « normale »: the duration stays as it was, the three parts are kept for a later switch. A duration
    given without any part (grid, file whose three cells are empty) on a purchase moves its supplier lead time; an empty
    part keeps its value (or its default)."""
    old = (lambda k: current[k] if current is not None and k in current.keys() else None)
    given = {}
    for k in BUY_FIELDS:
        if k in body:
            raw = str(body.get(k) if body.get(k) is not None else "").replace(",", ".").strip()
            try:
                given[k] = round(float(raw), 2) if raw else None
            except ValueError:
                raise ApiError(400, "Achat : nombre de semaines invalide « {} ». Correctif : un nombre, ex. 8 ou 0,5.".format(str(body.get(k))[:60]))
            if given[k] is not None and not 0 <= given[k] <= 520:
                raise ApiError(400, "Achat : « {} » semaines, hors limites. Correctif : de 0 à 520 semaines.".format(raw[:60]))
    typed = "duration_weeks" in out and all(v is None for v in given.values())
    if "kind" not in body and not given and not (typed and old("kind") == BUY):
        return out
    kind = str(body.get("kind") if "kind" in body else (old("kind") or "")).strip().lower()
    kind = {"achat": BUY, "buy": BUY, "purchase": BUY, "procurement": BUY, "normale": "", "normal": "", "": ""}.get(kind)
    if kind is None:
        raise ApiError(400, "Type de task inconnu. Correctif : « normale » ou « achat ».")
    out["kind"] = kind
    if kind != BUY:
        out.update(given)
        return out
    parts = {k: given[k] if given.get(k) is not None else old(k) for k in BUY_FIELDS}
    for k, default in BUY_DEFAULTS.items():
        if parts[k] is None:
            parts[k] = default
    if typed:
        parts["lead_weeks"] = round(out["duration_weeks"] - parts["burst_weeks"] - parts["receipt_weeks"], 2)
        if parts["lead_weeks"] <= 0:
            raise ApiError(400, "Achat : la durée ({:g} sem.) doit dépasser commande + réception ({:g} sem.). "
                                "Correctif : allongez la durée, ou raccourcissez la commande ou la réception.".format(
                out["duration_weeks"], parts["burst_weeks"] + parts["receipt_weeks"]))
    if not parts["lead_weeks"]:
        raise ApiError(400, "Achat : le délai fournisseur (semaines) est obligatoire. Correctif : ex. 8.")
    out.update(parts)
    out["duration_weeks"] = round(sum(parts.values()), 2)
    return out


def clean_extra(body, out, lists, current=None):
    clean_buy(body, out, current)
    if "skill" in body:
        out["skill"] = skills_key(body.get("skill"), lists.get("skills"))
    if "country" in body:
        code = countries.countries_key(body.get("country"))
        if code is None:
            raise ApiError(400, "Pays inconnu « {} ». Correctif : {} (plusieurs : séparés par des virgules).".format(
                body.get("country"), ", ".join(countries.COUNTRIES)))
        out["country"] = code
    if out.get("title"):
        tagged, rest = countries.split_title(out["title"])
        if tagged:  # D-O-151: [Ca] Essais -> flag of Canada, title « Essais »
            out["title"] = rest
            had = out["country"] if "country" in out else (current["country"] if current is not None else "")
            out["country"] = ", ".join(dict.fromkeys(countries.codes(had) + tagged))
    if "effort_hours" in body:
        raw = str(body.get("effort_hours") if body.get("effort_hours") is not None else "").replace(",", ".").strip()
        try:
            hours = round(float(raw), 1) if raw else None
        except ValueError:
            raise ApiError(400, "Effort invalide. Correctif : un nombre d'heures, ou vide (durée x heures par semaine).")
        if hours is not None and not 0 <= hours <= 100000:
            raise ApiError(400, "Effort « {} » h hors limites. Correctif : de 0 à 100 000 h, ou vide (durée x heures par semaine).".format(raw[:60]))
        out["effort_hours"] = hours
    if "assignee_id" in body:
        value = body.get("assignee_id")
        if value in (None, ""):
            out["assignee_id"] = None
        else:
            try:
                value = int(value)
            except (TypeError, ValueError):
                raise ApiError(400, "Assignee « {} » invalide. Correctif : choisissez-le dans la liste du plan.".format(str(value)[:60]))
            if not any(a["id"] == value for a in lists.get("assignees") or []):
                raise ApiError(400, "Cet assignee n'est pas dans la liste du plan. Correctif : ajoutez-le dans « Assignees ».")
            out["assignee_id"] = value
    return out


def follow_assignee(body, changes, assignees, current_country=""):
    """An assignee chosen without an explicit owner: the owner (follow-up rights) is the assignee's account, or nobody;
    a task without a country takes the assignee's country."""
    if "assignee_id" not in changes:
        return changes
    person = next((a for a in assignees if a["id"] == changes["assignee_id"]), None)
    if "owner_id" not in body:
        changes["owner_id"] = person["user_id"] if person else None
    if person and person["country"] and not (changes.get("country") or current_country):
        changes["country"] = person["country"]
    return changes
