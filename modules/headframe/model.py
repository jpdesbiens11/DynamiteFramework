"""The whole Forge of a Space, read once and figured out once (0.1.0): the screens, the « ↔ IA », Bob, the Dashboard and the
spreadsheet export all read the same model, so a figure is the same everywhere."""
import datetime as dt
import json

from . import advice, branches, challenges, compute as C, costs, fit, fmea_ap, keeps, labels as L, learn, options, reality, rollout, scaffold, study
from .crud import members

SETTINGS = {"client": "", "builds": "", "hourly_rate": None, "currency": "CAD", "w_time": 30, "w_money": 40, "w_employees": 15,
            "w_customers": 15, "wave_limit": 3, "audience": "", "message": "", "decision": ""}
FROM_CATEGORY = {"todo": "open", "in_progress": "in_progress", "done": "done"}


def settings(conn, pid):
    row = conn.execute("SELECT * FROM headframe_settings WHERE project_id = ?", (pid,)).fetchone()
    return {k: row[k] for k in SETTINGS} if row else dict(SETTINGS)


def _rows(conn, pid, key):
    items = [dict(r) for r in conn.execute("SELECT * FROM headframe_{} WHERE project_id = ? AND archived = 0 ORDER BY position, number".format(key), (pid,))]
    for r in items:
        r["code"] = "{}-{}".format(L.CODES[key], r["number"])
        for name in ("created_by", "created_at", "updated_by", "archived", "project_id"):
            r.pop(name, None)
    return items


def tickets(conn, ids):
    ids = sorted({i for i in ids if i})
    if not ids:
        return {}
    rows = conn.execute(
        "SELECT i.id, i.number, i.title, i.due_date, p.key AS space, s.name AS status, s.category, u.display_name AS assignee "
        "FROM agile_issues i JOIN projects p ON p.id = i.project_id JOIN agile_statuses s ON s.id = i.status_id "
        "LEFT JOIN users u ON u.id = i.assignee_id WHERE i.id IN ({})".format(",".join("?" * len(ids))), ids).fetchall()
    return {r["id"]: dict(r, key="{}-{}".format(r["space"], r["number"]), href="#/agile/{}/issue/{}".format(r["space"], r["number"])) for r in rows}


def _about(data, kind, target):
    """[(step or None, process)] a measure speaks of; empty when nothing says where: a model that no activity uses, a pilot that names no step,
    an artefact gone since. Such a measure proves the risks that name no place, and no other (FGA-2)."""
    from modules.testing.measures import KINDS
    if kind in ("process", "lead"):
        return [(None, target)]
    steps = {e["id"]: e["process_id"] for e in data["steps"]}
    item = next((r for r in data[KINDS[kind][0]] if r["id"] == target), {})
    if kind == "option":
        ids = [a["step_id"] for a in data["activities"] if item.get("tool_id") in a["tools_before"] + a["tools_after"]]
    elif kind == "step":
        ids = [target]
    else:  # an activity and a gain name their step; a criterion, and a gain that names none, take the step of their pilot
        ids = [item.get("step_id") or next((p["step_id"] for p in data["pilots"] if p["id"] == item.get("pilot_id")), None)]
    return [(i, steps[i]) for i in ids if i in steps]


def _proves(places, step_id, process_id):
    """A measure proves a risk of what it measured, not of the whole Space: every measure of hours shares one default test (FGA-2)."""
    if not (step_id or process_id):
        return True
    return any(s == step_id or (s is None and p == process_id) if step_id else p == process_id for s, p in places)


def _tests(conn, pid, data):
    """{("risk" | "fmea", id): [{test_id, title, verdict}]}; the verdict is the one of Testing, never a copy."""
    from modules.testing import verification
    links = [dict(r) for r in conn.execute(
        "SELECT l.risk_id, l.fmea_id, t.test_id, t.title, t.status FROM headframe_risk_tests l JOIN testing_tests t ON t.id = l.test_row_id "
        "WHERE l.project_id = ? ORDER BY t.test_id", (pid,))]
    if not links:
        return {}
    runs = verification.executions(conn, pid)
    places = {r["measured"]: _about(data, *r["measured"]) for r in runs if r.get("measured")}
    acts, steps = {a["id"]: a["step_id"] for a in data["activities"]}, {e["id"]: e["process_id"] for e in data["steps"]}
    where = {("risk", r["id"]): (r["step_id"], r["process_id"]) for r in data["risks"]}
    where.update({("fmea", d["id"]): (acts[d["activity_id"]], steps[acts[d["activity_id"]]]) for d in data["fmea"]})
    known = {}
    out = {}
    for link in links:
        key = ("risk", link["risk_id"]) if link["risk_id"] else ("fmea", link["fmea_id"])
        spot = where.get(key, (None, None))
        if spot not in known:
            known[spot] = verification.verdicts([r for r in runs if not r.get("measured") or _proves(places[r["measured"]], *spot)])
        verdict = known[spot].get(link["test_id"], "not_run")
        away = [r["plan"] for r in runs if verdict == "not_run" and r["test_id"] == link["test_id"] and r.get("measured")]  # Testing says « passed », here it is to do: why
        out.setdefault(key, []).append({"test_id": link["test_id"], "title": link["title"], "status": link["status"], "verdict": verdict,
                                        "verdict_label": verification.TEST_LABELS[verdict], "elsewhere": away})
    return out


def _action(rows, found, today):
    for r in rows:
        t = found.get(r["issue_id"])
        r["ticket"] = t
        if t:  # the ticket carries the action: its status is read there, never copied
            r["action_status"] = FROM_CATEGORY.get(t["category"], r["action_status"])
        r["late"] = bool(r["due_date"]) and r["due_date"] < today and r["action_status"] != "done"


def build(conn, pid, today=None):
    today = today or dt.date.today().isoformat()
    s = settings(conn, pid)
    names = {m["id"]: m["display_name"] for m in members(conn, pid)}
    data = {k: _rows(conn, pid, k) for k in L.CODES}
    data["settings"], data["members"] = s, [{"id": k, "display_name": v} for k, v in names.items()]
    procs = {p["id"]: p for p in data["processes"]}
    data["steps"] = [e for e in data["steps"] if e["process_id"] in procs]
    steps = {e["id"]: e for e in data["steps"]}
    data["activities"] = [a for a in data["activities"] if a["step_id"] in steps]
    acts = {a["id"]: a for a in data["activities"]}
    tools = {t["id"]: t for t in data["tools"]}
    pilots = {p["id"]: p for p in data["pilots"]}
    data["criteria"] = [c for c in data["criteria"] if c["pilot_id"] in pilots]
    data["fmea"] = [d for d in data["fmea"] if d["activity_id"] in acts]
    for rows in (data["risks"], data["gains"], data["pilots"], data["pulses"], data["options"], data["trainings"]):
        for r in rows:  # a link to something archived is no link any more
            for name, known in (("step_id", steps), ("process_id", procs), ("pilot_id", pilots), ("tool_id", tools)):
                if name in r and r[name] not in known:
                    r[name] = None
    links = [dict(r) for r in conn.execute("SELECT activity_id, tool_id, state FROM headframe_activity_tools WHERE project_id = ?", (pid,))
             if r["activity_id"] in acts and r["tool_id"] in tools]
    for rows in (data["risks"], data["pilots"], data["trainings"]):  # what is said of a step is said of its process
        for r in rows:
            if r["step_id"]:
                r["process_id"] = steps[r["step_id"]]["process_id"]
    owned = [r for k in ("processes", "tools", "pilots", "risks", "fmea", "trainings") for r in data[k]]
    gone = {r["owner_id"] for r in owned} - set(names) - {None}  # no longer a member, still named: nobody else has taken the work
    names.update((r[0], r[1]) for r in conn.execute("SELECT id, display_name FROM users WHERE id IN ({})".format(",".join("?" * len(gone))), list(gone)))
    for r in owned:
        r["owner_name"] = names.get(r["owner_id"], "")

    # ---- activities, steps, processes
    for a in data["activities"]:
        a["tools_before"] = [x["tool_id"] for x in links if x["activity_id"] == a["id"] and x["state"] == "before"]
        a["tools_after"] = [x["tool_id"] for x in links if x["activity_id"] == a["id"] and x["state"] == "after"]
    waves = {w["id"]: w for w in data["waves"]}
    reality.attach(conn, pid, data)  # the measures of Testing: « proof », and « real », the value in force (0.2.0, D-F-019)
    for o in data["options"]:  # what a model costs where it runs (0.2.0, D-F-017), then what each tool costs, the option kept for it first
        o["cost"] = costs.cost(o, s["hourly_rate"], today)
    options.price(data)
    unpriced = _unpriced(data)
    shares = C.tool_shares(data["tools"], data["activities"], links)
    for g in data["gains"]:
        g["value"], g["is_measured"] = C.gain_value(dict(g, measured=g["real"]))
        g["sign"] = L.GAIN_SIGNS[g["kind"]]
    for e in data["steps"]:
        p = procs[e["process_id"]]
        e["area"] = p["area"] or "Sans fonction"
        here = [a for a in data["activities"] if a["step_id"] == e["id"]]
        e["hours"] = C.step_hours([dict(a, hours_measured=a["real"], change=reality.change(a)) for a in here])
        e["tools_unpriced"] = [t["code"] for t in unpriced if any(t["id"] in a["tools_after"] for a in here)]
        rate = p["hourly_rate"] if p["hourly_rate"] is not None else s["hourly_rate"]
        ready = e["hours"]["known"] > 0
        e["hours_year"], e["time_money_year"] = C.yearly(e["hours"]["saved"], p["runs_per_year"], rate) if ready else (None, None)
        e["measured_year"], _m = C.yearly(e["hours"]["saved_measured"], p["runs_per_year"], rate) if e["hours"]["measured"] else (None, None)
        mine = [g["value"] for g in data["gains"] if g["step_id"] == e["id"] and g["sign"] and g["value"] is not None]
        e["tool_cost_year"] = shares.get(e["id"], 0)
        e["money_year"] = round(sum(mine) - e["tool_cost_year"], 2) if mine or e["tool_cost_year"] else None
        if e["wave_id"] not in waves:
            e["wave_id"] = None
        e["wave_status"] = waves[e["wave_id"]]["status"] if e["wave_id"] else ""
        e["open"] = e["wave_status"] not in ("active", "done")
    found = tickets(conn, [r["issue_id"] for k in ("steps", "risks", "fmea") for r in data[k]])
    for e in data["steps"]:
        e["ticket"] = found.get(e["issue_id"])
    ranks = C.rank(data["steps"], {"time": s["w_time"], "money": s["w_money"], "employees": s["w_employees"], "customers": s["w_customers"]})
    for e in data["steps"]:
        e.update(ranks[e["id"]])
    fit.advantages(data["steps"])  # where an AI helps most (0.2.0, D-F-016)
    data["functions"] = fit.functions(data["steps"], {e["id"]: procs[e["process_id"]]["runs_per_year"] for e in data["steps"]}, s["wave_limit"])
    for p in data["processes"]:
        mine = [e for e in data["steps"] if e["process_id"] == p["id"]]
        p["hours"] = {k: round(sum(e["hours"][k] for e in mine), 4) for k in ("before", "target", "saved", "known", "total", "known_before", "known_target", "measured", "saved_measured")}
        p["hours_year"] = round(sum(e["hours_year"] or 0 for e in mine), 2) if any(e["hours_year"] is not None for e in mine) else None

    # ---- risks and DFMEA
    tests = _tests(conn, pid, data)
    _action(data["risks"], found, today)
    _action(data["fmea"], found, today)
    for r in data["risks"]:
        r["score"] = r["probability"] * r["impact"]
        r["level"] = C.level(r["score"])
        r["residual_score"] = r["residual_p"] * r["residual_i"] if r["residual_p"] and r["residual_i"] else None
        r["tests"] = tests.get(("risk", r["id"]), [])
        r["control"] = C.control([t["verdict"] for t in r["tests"]])
        r["high"] = r["score"] >= C.HIGH_SCORE
    for d in data["fmea"]:
        d["ap"] = fmea_ap.action_priority(d["severity"], d["occurrence"], d["detection"])
        d["rpn"] = fmea_ap.rpn(d["severity"], d["occurrence"], d["detection"])
        d["after_ap"] = fmea_ap.action_priority(d["severity"], d["after_o"], d["after_d"])
        d["step_id"] = acts[d["activity_id"]]["step_id"]
        d["process_id"] = steps[d["step_id"]]["process_id"]
        d["tests"] = tests.get(("fmea", d["id"]), [])
        d["control"] = C.control([t["verdict"] for t in d["tests"]])
        d["high"] = d["ap"] == "H"

    # ---- waves, pilots, satisfaction
    for w in data["waves"]:
        w["steps"] = [e["id"] for e in data["steps"] if e["wave_id"] == w["id"]]
        w["open_risks"] = open_risks(data, w["steps"])
        w["late"] = bool(w["end_date"]) and w["end_date"] < today and w["status"] == "active"
    for p in data["pilots"]:
        p.update(C.pilot_mode(p))
        p["criteria"] = [dict(c, met=C.criterion_met(dict(c, measured=c["real"]))) for c in data["criteria"] if c["pilot_id"] == p["id"]]
        p["rules"] = C.dilemma(p) if p["mode_now"] == "disruptive" else []
        p["apart"] = bool(p["separate_team"]) and p["mode_now"] == "disruptive" and p["stage"] != "done"  # it does not wait for the waves (0.3.0, D-F-027)
    data["compared"] = options.compared(data)
    keeps.attach(data)  # what may leave the company, and what contradicts it (0.3.0, D-F-028)
    learn.attach(conn, pid, data)  # who learned what, with Training (0.2.0, D-F-018)
    data["satisfaction"] = C.satisfaction(data["pulses"])
    data["areas"] = C.rank_areas([e for e in data["steps"] if not e["wave_id"]], s["wave_limit"])  # what a wave holds is already chosen
    data["totals"] = dict(totals(data), tools_unpriced=[t["code"] for t in unpriced], **reality.proven(data))
    data["rollout"] = rollout.build(data)
    study.origins(conn, pid, data)  # what comes from Diamond, and the branches compared (0.6.0, D-F-037)
    known = branches.facts(data)
    data["branches"] = branches.build(data, known, *study.outline(conn, pid))
    data["weather"] = challenges.attach(conn, pid, data, known)  # what threatens the company, and what answers it here (0.6.0, D-F-039)
    data["scaffold"] = scaffold.build(data)
    data["advice"] = advice.build(data, today)
    data["today"] = today
    return data


def open_risks(data, step_ids):
    """Codes of the high risks of these steps that no passed test proves under control: what stops the end of a wave. A risk of the
    process as a whole (no step named) counts for every step of the process."""
    ids = set(step_ids)
    procs = {e["process_id"] for e in data["steps"] if e["id"] in ids}
    out = [r["code"] for r in data["risks"] if r["high"] and r["control"] != "passed"
           and (r["step_id"] in ids or (r["step_id"] is None and r["process_id"] in procs))]
    return out + [d["code"] for d in data["fmea"] if d["high"] and d["control"] != "passed" and d["step_id"] in ids]


def _share(activities, field, hours, times):
    """Hours by who does the work: {actor: hours}. times: {step id: how many runs to count}."""
    out = {}
    for a in activities:
        if a[field] != "none":
            out[a[field]] = round(out.get(a[field], 0) + (a[hours] or 0) * times[a["step_id"]], 4)
    return out


def _unpriced(data):
    """The new tools of the target whose yearly cost nobody knows yet: the total of the tools is not complete without them."""
    before = {t for a in data["activities"] for t in a["tools_before"]}
    after = {t for a in data["activities"] for t in a["tools_after"]}
    return [t for t in data["tools"] if t["id"] in after - before and t["status"] != "dropped" and t["annual"] is None]


def totals(data):
    def total(rows, name):
        known = [r[name] for r in rows if r[name] is not None]
        return round(sum(known), 2) if known else None
    gains = [dict(g, measured=g["real"]) for g in data["gains"]]
    kinds = {k: {"estimated": None, "measured": None, "count": 0} for k in L.GAIN_KINDS}
    for g in gains:
        k = kinds[g["kind"]]
        k["count"] += 1
        for name, v in (("estimated", None if g["amount"] is None else g["amount"] * g["confidence"] / 100.0), ("measured", g["measured"])):
            k[name] = k[name] if v is None else round((k[name] or 0) + v, 2)
    # a sum of nothing is unknown, not zero: 0 $ is said only when someone wrote 0
    tools = [t for t in data["tools"] if t["status"] != "dropped"]
    priced = any(t["annual"] is not None for t in tools)
    tool_cost = round(sum(e["tool_cost_year"] for e in data["steps"]), 2) if priced else None
    paid = [g["measured"] if g["measured"] is not None else g["amount"] for g in gains if g["kind"] == "investment"]
    before, after = ({i for a in data["activities"] for i in a[k]} for k in ("tools_before", "tools_after"))
    new = [t for t in tools if t["id"] in after - before]  # FGA-10: what the target adds, as tool_shares counts it
    spent = [v for v in [t["setup"] for t in new] + paid if v is not None]
    invest = round(sum(spent), 2) if spent else None
    time_money = total(data["steps"], "time_money_year")
    hoped = C.estimate(gains)  # FGA-1: beside « mesuré » and « prouvé », an estimate without what was measured since; the tools are in none of the three
    counted = [e for e in data["steps"] if e["hours_year"] is not None]
    known = [g for g in gains if g["value"] is not None]  # a gain without an amount waits for one
    signed = [g["value"] for g in known if g["sign"]]
    client = [g["value"] for g in known if g["kind"].startswith("client_") and g["sign"]]
    theirs = [g["measured"] if g["measured"] is not None else g["amount"] * g["confidence"] / 100.0 for g in known if g["kind"] == "client_value"]
    money = round(sum(signed) - (tool_cost or 0), 2) if signed or tool_cost else None  # free tools alone say nothing of what the change brings
    balance = round((money or 0) + (time_money or 0), 2) if money is not None or time_money is not None else None
    acts = data["activities"]
    both = [a for a in acts if None not in C.both_hours(a)]  # who works today and in the target: the same activities on each side (JSA-9)
    runs = {p["id"]: p["runs_per_year"] for p in data["processes"]}
    times = {e["id"]: runs[e["process_id"]] for e in data["steps"]}
    by_year = bool(both) and all(times[a["step_id"]] is not None for a in both)  # a yearly study and a daily answer only add up over a year
    times = times if by_year else dict.fromkeys(times, 1)
    return {"hours_year": total(data["steps"], "hours_year"), "measured_year": total(data["steps"], "measured_year"),
            "time_money_year": time_money, "client_year": round(sum(client), 2) if client else None,
            "client_value": round(sum(theirs), 2) if theirs else None,
            "estimated_money": None if hoped is None and time_money is None else round((hoped or 0) + (time_money or 0), 2),
            "activities_counted": sum(e["hours"]["known"] for e in counted), "hours_unrated": round(sum(e["hours_year"] for e in counted if e["time_money_year"] is None), 2),
            "tool_cost_year": tool_cost, "investment": invest, "money_year": money, "balance_year": balance,
            "payback_months": round(12 * invest / balance, 1) if invest and (balance or 0) > 0 else None,
            "kinds": kinds,
            "actors_by_year": by_year, "actors_before": _share(both, "actor_before", "hours_before", times), "actors_after": _share(both, "actor_after", "hours_after", times),
            "activities_known": sum(e["hours"]["known"] for e in data["steps"]), "activities": len(acts),
            "high_risks": sum(1 for r in data["risks"] + data["fmea"] if r["high"]),
            "open_high_risks": sum(1 for r in data["risks"] + data["fmea"] if r["high"] and r["control"] != "passed")}


def dumps(data):
    return json.dumps(data, ensure_ascii=False)
