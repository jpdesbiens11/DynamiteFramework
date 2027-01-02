"""Exploration (0.60.137, D-O-150): critical path, effort, HR cost and schedule contingency of a plan.

Critical path: a backward pass over the finish-to-start links. A task's late finish is the earliest late start of
its successors (the plan finish for a task nobody waits for); its slack is late start - early start, in days. Slack 0
= on the critical path: one day late on it moves the plan finish by one day.

Effort of a task: its own `effort_hours`, otherwise duration (weeks) x the plan's hours per week (one person full
time). Milestones weigh nothing. HR cost = effort x the plan's average hourly rate; both contingencies are
percentages of the plan settings (schedule: of the plan duration, added after the finish; cost: of the HR cost).
0.60.139 (D-O-152): an hourly rate per country (JP: Switzerland 160 $/h, Canada 110 $/h -- one rate skewed the plan);
the plan's rate is the default (a task without a country, a country without its own rate). Each task carries its
cost: its effort shared equally between its countries, each share at its country's rate; every total adds them up.
0.60.140 (D-O-153): non-HR costs of the tasks (nonhr.py) by tag; program = HR + non-HR; the cost contingency (reserve)
is a percentage of the program.
0.7.3 (D-F-054): a country without a rate has no HR cost (None, « — » on screen), never 0 $; the total keeps what is known and
says the hours it leaves out (`unrated`). The plan's rate of 0 is « not given yet »: a real rate of 0 is written for its country.
"""
import datetime as dt
import json

from core.errors import ApiError

from . import countries, nonhr

SETTINGS = {  # column: (default, minimum, maximum)
    "hourly_rate": (0.0, 0.0, 100000.0),
    "hours_per_week": (40.0, 1.0, 168.0),
    "contingency_pct": (15.0, 0.0, 300.0),
    "cost_contingency_pct": (15.0, 0.0, 300.0),
}
NAMES = {"hourly_rate": "Taux par défaut", "hours_per_week": "Heures par semaine", "contingency_pct": "Contingence calendrier (%)",
         "cost_contingency_pct": "Contingence coût (%)"}  # as the page names them
CURRENCIES = ("CAD", "CHF", "USD", "EUR", "GBP", "MXN", "JPY", "CNY", "INR", "SEK")


def mark_critical(tasks):
    """tasks: dicts with code, start, end (ISO) and predecessors (list of codes). Sets `slack_days` and `critical`."""
    if not tasks:
        return None
    by_code = {t["code"]: t for t in tasks}
    successors = {t["code"]: [] for t in tasks}
    for t in tasks:
        for p in t["predecessors"]:
            if p in successors:
                successors[p].append(t["code"])
    finish = max(dt.date.fromisoformat(t["end"]) for t in tasks)
    late_start = {}

    def ls(code):  # iterative-safe enough: plans hold 500 tasks at most and have no loop (checked on write)
        if code not in late_start:
            t = by_code[code]
            length = dt.date.fromisoformat(t["end"]) - dt.date.fromisoformat(t["start"])
            late_finish = min([ls(s) for s in successors[code]] or [finish])
            late_start[code] = late_finish - length
        return late_start[code]

    for t in sorted(tasks, key=lambda x: x["end"], reverse=True):
        ls(t["code"])
    for t in tasks:
        t["slack_days"] = max(0, (late_start[t["code"]] - dt.date.fromisoformat(t["start"])).days)
        t["critical"] = t["slack_days"] == 0
    return finish


def read_settings(conn, project_id):
    row = conn.execute("SELECT * FROM exploration_plans WHERE project_id = ?", (project_id,)).fetchone()
    keys = row.keys() if row else []
    out = {k: (float(row[k]) if row and k in keys and row[k] is not None else d) for k, (d, _lo, _hi) in SETTINGS.items()}
    out["currency"] = row["currency"] if row and "currency" in keys and row["currency"] else "CAD"
    try:
        rates = json.loads(row["country_rates"]) if row and "country_rates" in keys and row["country_rates"] else {}
    except ValueError:
        rates = {}
    out["country_rates"] = {c: float(v) for c, v in rates.items() if c in countries.COUNTRIES and v is not None}
    return out


def clean_settings(body):
    out = {}
    for key, (_d, lo, hi) in SETTINGS.items():
        if key in body:
            try:
                value = round(float(str(body.get(key)).replace(",", ".").replace("%", "").strip() or 0), 2)
            except ValueError:
                raise ApiError(400, "{} « {} » : un nombre est attendu. Correctif : de {:g} à {:g}."
                                    .format(NAMES[key], str(body.get(key))[:60], lo, hi))
            if not lo <= value <= hi:
                raise ApiError(400, "{} « {} » hors limites. Correctif : de {:g} à {:g}.".format(NAMES[key], str(body.get(key))[:60], lo, hi))
            out[key] = value
    if "currency" in body:
        currency = str(body.get("currency") or "").strip().upper()
        if currency not in CURRENCIES:
            raise ApiError(400, "Devise inconnue. Correctif : " + ", ".join(CURRENCIES) + ".")
        out["currency"] = currency
    if "country_rates" in body:  # {code or name: rate, or "" / None to use the plan's rate}
        given = body.get("country_rates")
        if not isinstance(given, dict):
            raise ApiError(400, "Taux par pays : un objet {pays: taux} est attendu. Correctif : rechargez la page, puis recommencez.")
        rates = {}
        for name, raw in given.items():
            code = countries.country_key(name)
            if not code:
                raise ApiError(400, "Taux par pays : pays inconnu « {} ». Correctif : {}.".format(str(name)[:60], ", ".join(countries.COUNTRIES)))
            if raw in (None, ""):
                continue
            try:
                value = round(float(str(raw).replace(",", ".").strip()), 2)
            except ValueError:
                raise ApiError(400, "Taux de {} « {} » : un nombre est attendu. Correctif : un nombre, ou vide pour le taux par défaut."
                               .format(code, str(raw)[:60]))
            if not 0 <= value <= SETTINGS["hourly_rate"][2]:
                raise ApiError(400, "Taux de {} « {} » hors limites. Correctif : de 0 à {:g}."
                                    .format(code, str(raw)[:60], SETTINGS["hourly_rate"][2]))
            rates[code] = value
        out["country_rates"] = json.dumps(dict(sorted(rates.items())))
    return out


def rate_of(code, settings):
    """Hourly rate of a country: its own, otherwise the plan's (default) rate; None while nobody has given one."""
    return settings.get("country_rates", {}).get(code or "", settings["hourly_rate"] or None)


def effort(task, settings):
    """Hours of a task: its own estimate, otherwise duration x hours per week (a milestone weighs 0)."""
    if task.get("effort_hours") not in (None, ""):
        return float(task["effort_hours"])
    if task.get("kind") == "buy":  # 0.60.142 (D-O-155): the supplier lead time costs no hours
        return float((task.get("burst_weeks") or 0) + (task.get("receipt_weeks") or 0)) * settings["hours_per_week"]
    return float(task.get("duration_weeks") or 0) * settings["hours_per_week"]


def borne_by(line, codes):
    """Countries that pay a non-HR line, in equal shares: the one it names, otherwise those of its task."""
    return [line["country"]] if line.get("country") else codes


def _group(groups, code):
    return groups.setdefault(code, {"code": code, "tasks": 0, "hours": 0.0, "cost": 0.0, "non_hr": 0.0, "moved": 0.0, "tags": {}})


def _hr(cost, hours, unrated):
    """An HR cost where some hours may have no rate: what is known, or None when nothing of it is."""
    return None if unrated and unrated >= hours else round(cost, 2)


def summary(tasks, start, settings):
    """Totals for the folding « Synthèse » panel at the top of the Gantt."""
    groups, without = {}, 0.0  # the hours that no rate prices
    for t in tasks:
        t["effort"] = round(effort(t, settings), 1)
        t["effort_auto"] = t.get("effort_hours") in (None, "")
        # 0.60.138-139 (D-O-151/152): a task of several countries shares its effort equally, each share at its rate
        codes = countries.codes(t.get("country")) or [""]
        cost = unrated = 0.0
        for code in codes:
            share, rate = t["effort"] / len(codes), rate_of(code, settings)
            g = _group(groups, code)
            g["tasks"] += 1
            g["hours"] += share
            g["cost"] += share * (rate or 0)
            cost += share * (rate or 0)
            unrated += share if rate is None else 0
        for x in t.get("costs") or []:  # 0.60.141 (D-O-154): non-HR per country, line by line
            targets = borne_by(x, codes)
            for code in targets:
                g = _group(groups, code)
                part = x["amount"] / len(targets)
                g["non_hr"] += part
                g["tags"][x["category"]] = g["tags"].get(x["category"], 0.0) + part
                if x.get("country") and x["country"] not in codes:
                    g["moved"] += part  # borne by this country for a task of another country
        without += unrated
        t["cost"], t["unrated"] = _hr(cost, t["effort"] - 1e-6, unrated), round(unrated, 1)
        t["rate"] = None if unrated else round(cost / t["effort"], 2) if t["effort"] else rate_of(codes[0], settings)
    hours = sum(t["effort"] for t in tasks)
    first = min([dt.date.fromisoformat(t["start"]) for t in tasks] + [start])
    finish = max([dt.date.fromisoformat(t["end"]) for t in tasks] + [start])
    span = (finish - first).days
    buffer = round(span * settings["contingency_pct"] / 100)
    cost = _hr(sum(t["cost"] or 0 for t in tasks), hours - 1e-6, without)
    non_hr = round(sum(t.get("non_hr") or 0 for t in tasks), 2)
    program = None if cost is None and not non_hr else (cost or 0) + non_hr
    reserve = (program or 0) * settings["cost_contingency_pct"] / 100
    by_country = sorted(groups.values(), key=lambda g: (g["code"] == "", -(g["cost"] + g["non_hr"])))
    for g in by_country:
        g["label"] = countries.label(g["code"]) or "Sans pays"
        g["hours"] = round(g["hours"], 1)
        g["rate"] = rate_of(g["code"], settings)
        g["unrated"] = g["hours"] if g["rate"] is None else 0.0
        g["cost"] = _hr(g["cost"], g["hours"], g["unrated"])
        g["non_hr"] = round(g["non_hr"], 2)
        g["moved"] = round(g["moved"], 2)
        g["total"] = None if g["cost"] is None and not g["non_hr"] else round((g["cost"] or 0) + g["non_hr"], 2)
        g["tags"] = [{"code": c, "label": nonhr.CATEGORIES[c][0], "amount": round(g["tags"][c], 2)}
                     for c in nonhr.CATEGORIES if g["tags"].get(c)]
    critical = [t for t in tasks if t.get("critical")]
    return {"hours": round(hours, 1), "person_weeks": round(hours / settings["hours_per_week"], 1),
            "cost": cost, "unrated": round(without, 1), "non_hr": non_hr, "non_hr_by_tag": nonhr.compile_(tasks),
            "program": None if program is None else round(program, 2),
            "cost_contingency": None if program is None else round(reserve, 2),
            "cost_total": None if program is None else round(program + reserve, 2),
            "start": first.isoformat(), "finish": finish.isoformat(), "weeks": round(span / 7, 1),
            "buffer_days": buffer, "buffer_weeks": round(buffer / 7, 1),
            "finish_with_contingency": (finish + dt.timedelta(days=buffer)).isoformat(),
            "weeks_with_contingency": round((span + buffer) / 7, 1),
            "critical_count": len(critical), "by_country": by_country,
            "priced": bool(settings["hourly_rate"] or settings.get("country_rates") or non_hr)}
