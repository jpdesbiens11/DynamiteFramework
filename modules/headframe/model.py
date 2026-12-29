"""The whole Headframe of a Space, read once and figured out once (0.1.0): the screens, the « ↔ IA », Bob, the Dashboard and the
spreadsheet export all read the same model, so a figure is the same everywhere."""
import datetime as dt
import json

from . import advice, compute as C, fmea_ap, labels as L, scaffold
from .crud import members

SETTINGS = {"client": "", "builds": "", "hourly_rate": None, "currency": "CAD", "w_time": 30, "w_money": 40, "w_employees": 15,
            "w_customers": 15, "wave_limit": 3}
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


def _tests(conn, pid):
    """{("risk" | "fmea", id): [{test_id, title, verdict}]}; the verdict is the one of Testing, never a copy."""
    from modules.testing import verification
    links = [dict(r) for r in conn.execute(
        "SELECT l.risk_id, l.fmea_id, t.test_id, t.title, t.status FROM headframe_risk_tests l JOIN testing_tests t ON t.id = l.test_row_id "
        "WHERE l.project_id = ? ORDER BY t.test_id", (pid,))]
    if not links:
        return {}
    verdicts = verification.verdicts(verification.executions(conn, pid))
    out = {}
    for link in links:
        key = ("risk", link["risk_id"]) if link["risk_id"] else ("fmea", link["fmea_id"])
        verdict = verdicts.get(link["test_id"], "not_run")
        out.setdefault(key, []).append({"test_id": link["test_id"], "title": link["title"], "status": link["status"], "verdict": verdict,
                                        "verdict_label": verification.TEST_LABELS[verdict]})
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
    procs = {p["id"]: p for p in data["processes"]}
    data["steps"] = [e for e in data["steps"] if e["process_id"] in procs]
    steps = {e["id"]: e for e in data["steps"]}
    data["activities"] = [a for a in data["activities"] if a["step_id"] in steps]
    acts = {a["id"]: a for a in data["activities"]}
    tools = {t["id"]: t for t in data["tools"]}
    pilots = {p["id"]: p for p in data["pilots"]}
    data["criteria"] = [c for c in data["criteria"] if c["pilot_id"] in pilots]
    data["fmea"] = [d for d in data["fmea"] if d["activity_id"] in acts]
    for rows in (data["risks"], data["gains"], data["pilots"], data["pulses"]):  # a link to something archived is no link any more
        for r in rows:
            for name, known in (("step_id", steps), ("process_id", procs), ("pilot_id", pilots)):
                if name in r and r[name] not in known:
                    r[name] = None
    links = [dict(r) for r in conn.execute("SELECT activity_id, tool_id, state FROM headframe_activity_tools WHERE project_id = ?", (pid,))
             if r["activity_id"] in acts and r["tool_id"] in tools]
    for rows in (data["processes"], data["tools"], data["pilots"], data["risks"], data["fmea"]):
        for r in rows:
            r["owner_name"] = names.get(r["owner_id"], "") if r["owner_id"] else ""

    # ---- activities, steps, processes
    for a in data["activities"]:
        a["tools_before"] = [x["tool_id"] for x in links if x["activity_id"] == a["id"] and x["state"] == "before"]
        a["tools_after"] = [x["tool_id"] for x in links if x["activity_id"] == a["id"] and x["state"] == "after"]
    waves = {w["id"]: w for w in data["waves"]}
    shares = C.tool_shares(data["tools"], data["activities"], links)
    for g in data["gains"]:
        g["value"], g["is_measured"] = C.gain_value(g)
        g["sign"] = L.GAIN_SIGNS[g["kind"]]
    for e in data["steps"]:
        p = procs[e["process_id"]]
        e["area"] = p["area"] or "Sans fonction"
        e["hours"] = C.step_hours([a for a in data["activities"] if a["step_id"] == e["id"]])
        rate = p["hourly_rate"] if p["hourly_rate"] is not None else s["hourly_rate"]
        ready = e["hours"]["known"] > 0
        e["hours_year"], e["time_money_year"] = C.yearly(e["hours"]["saved"], p["runs_per_year"], rate) if ready else (None, None)
        e["measured_year"], _m = C.yearly(e["hours"]["saved_measured"], p["runs_per_year"], rate) if e["hours"]["measured"] else (None, None)
        mine = [g for g in data["gains"] if g["step_id"] == e["id"] and g["sign"]]
        e["tool_cost_year"] = shares.get(e["id"], 0)
        e["money_year"] = round(sum(g["value"] for g in mine) - e["tool_cost_year"], 2) if mine or e["tool_cost_year"] else None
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
    for p in data["processes"]:
        mine = [e for e in data["steps"] if e["process_id"] == p["id"]]
        p["hours"] = {k: round(sum(e["hours"][k] for e in mine), 4) for k in ("before", "target", "saved", "known", "total", "measured", "saved_measured")}
        p["hours_year"] = round(sum(e["hours_year"] or 0 for e in mine), 2) if any(e["hours_year"] is not None for e in mine) else None

    # ---- risks and DFMEA
    tests = _tests(conn, pid)
    _action(data["risks"], found, today)
    _action(data["fmea"], found, today)
    for r in data["risks"]:
        r["score"] = r["probability"] * r["impact"]
        r["level"] = C.level(r["score"])
        r["residual_score"] = r["residual_p"] * r["residual_i"] if r["residual_p"] and r["residual_i"] else None
        r["tests"] = tests.get(("risk", r["id"]), [])
        r["control"] = C.control([t["verdict"] for t in r["tests"]])
        if r["step_id"] and not r["process_id"]:
            r["process_id"] = steps[r["step_id"]]["process_id"]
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
        p["criteria"] = [dict(c, met=C.criterion_met(c)) for c in data["criteria"] if c["pilot_id"] == p["id"]]
    data["satisfaction"] = C.satisfaction(data["pulses"])
    data["areas"] = C.rank_areas(data["steps"])
    data["settings"], data["members"] = s, [{"id": k, "display_name": v} for k, v in names.items()]
    data["totals"] = totals(data)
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


def _share(activities, field, hours):
    """Hours of one run by who does the work: {actor: hours}."""
    out = {}
    for a in activities:
        if a[field] != "none":
            out[a[field]] = round(out.get(a[field], 0) + (a[hours] or 0), 4)
    return out


def totals(data):
    def total(rows, name):
        known = [r[name] for r in rows if r[name] is not None]
        return round(sum(known), 2) if known else None
    gains = data["gains"]
    kinds = {k: {"estimated": 0.0, "measured": 0.0, "count": 0} for k in L.GAIN_KINDS}
    for g in gains:
        k = kinds[g["kind"]]
        k["count"] += 1
        k["estimated"] += (g["amount"] or 0) * g["confidence"] / 100.0
        k["measured"] += g["measured"] or 0
    tool_cost = round(sum(e["tool_cost_year"] for e in data["steps"]), 2)
    setup = round(sum(t["setup_cost"] or 0 for t in data["tools"] if t["status"] != "dropped"), 2)
    invest = round(setup + sum((g["measured"] if g["measured"] is not None else g["amount"] or 0) for g in gains if g["kind"] == "investment"), 2)
    time_money = total(data["steps"], "time_money_year")
    money = round(sum(g["value"] for g in gains if g["sign"]) - tool_cost, 2)
    balance = round(money + (time_money or 0), 2)
    acts = data["activities"]
    return {"hours_year": total(data["steps"], "hours_year"), "measured_year": total(data["steps"], "measured_year"),
            "time_money_year": time_money, "client_year": round(sum(g["value"] for g in gains if g["kind"].startswith("client_") and g["sign"]), 2),
            "client_value": round(sum((g["measured"] if g["measured"] is not None else (g["amount"] or 0) * g["confidence"] / 100.0)
                                      for g in gains if g["kind"] == "client_value"), 2),
            "tool_cost_year": tool_cost, "investment": invest, "money_year": money, "balance_year": balance,
            "payback_months": round(12 * invest / balance, 1) if invest and balance > 0 else None,
            "kinds": {k: dict(v, estimated=round(v["estimated"], 2), measured=round(v["measured"], 2)) for k, v in kinds.items()},
            "actors_before": _share(acts, "actor_before", "hours_before"), "actors_after": _share(acts, "actor_after", "hours_after"),
            "activities_known": sum(e["hours"]["known"] for e in data["steps"]), "activities": len(acts),
            "high_risks": sum(1 for r in data["risks"] + data["fmea"] if r["high"]),
            "open_high_risks": sum(1 for r in data["risks"] + data["fmea"] if r["high"] and r["control"] != "passed")}


def dumps(data):
    return json.dumps(data, ensure_ascii=False)
