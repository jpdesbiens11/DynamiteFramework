"""The arithmetic of Forge, without a database (0.1.0): plain dictionaries in, figures out -- so that every rule can be read
and tested on its own (tests/test_headframe_compute.py).

  hours      one run of a process: before - target, over the activities whose two values are known (« known » of « total »);
  a year     hours x runs per year; money = hours a year x hourly rate, None while no rate is given (never an invented rate);
  gains      amount x confidence; a measured amount replaces the estimate; what the CUSTOMER earns is shown apart;
  priority   value = the four criteria, each on a 0-1 scale against the best step, by their weights; priority = value / effort
             (the principle of WSJF, « weighted shortest job first »); the weights and the scales are a home choice, shown and
             editable. A step without an effort is not ranked: an unknown is never read as « easy »;
  functions  a function of the company is ranked on its best steps, as many as a wave takes (0.2.1, D-F-024): describing it more
             finely never lifts it.
"""
from . import labels as L

HIGH_SCORE = 10  # P x I: « Élevé » or « Critique » (labels.LEVELS); such a risk needs a passed test before its wave ends


def _sum(values):
    return round(sum(values), 4)


def step_hours(activities):
    """Hours of one run of the process for a step."""
    before = [a["hours_before"] for a in activities if a["actor_before"] != "none" and a["hours_before"] is not None]
    target = [a["hours_after"] for a in activities if a["actor_after"] != "none" and a["hours_after"] is not None]
    known, saved, measured, saved_measured = 0, 0.0, 0, 0.0
    for a in activities:
        b = 0 if a["actor_before"] == "none" else a["hours_before"]
        t = 0 if a["actor_after"] == "none" else a["hours_after"]
        if b is not None and t is not None:
            known += 1
            saved += b - t
        if b is not None and a["hours_measured"] is not None:
            measured += 1
            saved_measured += b - a["hours_measured"]
    return {"before": _sum(before), "target": _sum(target), "saved": round(saved, 4), "known": known, "total": len(activities),
            "measured": measured, "saved_measured": round(saved_measured, 4)}


def yearly(hours, runs, rate):
    """(hours a year, money a year); None where a figure is missing."""
    if runs is None:
        return None, None
    per_year = round(hours * runs, 2)
    return per_year, (round(per_year * rate, 2) if rate is not None else None)


def gain_value(g):
    """(money a year in the company's balance, measured?); None while nobody wrote an amount: an unknown is never read as 0 $."""
    sign = L.GAIN_SIGNS[g["kind"]]
    if g["measured"] is not None:
        return sign * g["measured"], True
    return None if g["amount"] is None else sign * g["amount"] * g["confidence"] / 100.0, False


def tool_shares(tools, activities, links, field="annual_cost"):
    """{step_id: yearly cost of the tools its target uses}: the cost of a tool is split evenly between the steps that use it. The set-up of a tool
    (field « setup_cost ») is split the same way (0.6.0)."""
    step_of = {a["id"]: a["step_id"] for a in activities}
    users = {}
    for link in links:
        if link["state"] == "after" and link["activity_id"] in step_of:
            users.setdefault(link["tool_id"], set()).add(step_of[link["activity_id"]])
    before = {link["tool_id"] for link in links if link["state"] == "before"}
    out = {}
    for t in tools:
        steps = users.get(t["id"])
        if not steps or not t[field] or t["status"] == "dropped" or t["id"] in before:
            continue  # a tool already used today costs nothing more
        for sid in steps:
            out[sid] = round(out.get(sid, 0) + t[field] / len(steps), 2)
    return out


def _scaled(value, best):
    return max(0.0, value / best) if best and best > 0 and value is not None else 0.0


def _money_share(value, best, worst):
    """-1 to 1: a step that loses money goes down by as much (FGA-12). Measured against the best gain, or the worst loss when nothing gains."""
    scale = best if best > 0 else -worst
    return max(-1.0, min(1.0, value / scale)) if scale > 0 and value is not None else 0.0


def rank(steps, weights):
    """steps: [{id, hours_year, money_year, employee_effect, customer_effect, effort}] -> {id: {value, priority, parts}}."""
    total = float(sum(weights.values())) or 1.0
    best_h = max([s["hours_year"] or 0 for s in steps] or [0])
    best_m, worst_m = (f([s["money_year"] or 0 for s in steps] or [0]) for f in (max, min))
    out = {}
    for s in steps:
        parts = {"time": weights["time"] * _scaled(s["hours_year"], best_h), "money": weights["money"] * _money_share(s["money_year"], best_m, worst_m),
                 "employees": weights["employees"] * (s["employee_effect"] or 0) / 2.0,
                 "customers": weights["customers"] * (s["customer_effect"] or 0) / 2.0}
        parts = {k: round(100 * v / total, 1) for k, v in parts.items()}
        value = max(0.0, round(sum(parts.values()), 1))
        out[s["id"]] = {"parts": parts, "value": value, "priority": round(value / s["effort"], 1) if s["effort"] else None}
    return out


def next_wave(steps, limit):
    """The steps a wave takes first: the best priorities, as many as a wave holds."""
    return sorted(steps, key=lambda s: (-s["priority"], s["number"]))[:limit]


def rank_by(steps, key, limit):
    """Groups of steps (by function of the company, by process), best first: the value of the wave each one would do next, for one unit of effort.
    The hours and the money are those of all its steps given here."""
    groups = {}
    for s in steps:
        if s["effort"]:
            groups.setdefault(s[key], []).append(s)
    out = []
    for name, mine in groups.items():
        wave = next_wave(mine, limit)
        value, effort = sum(s["value"] for s in wave), sum(s["effort"] for s in wave)
        out.append({key: name, "steps": [s["id"] for s in mine], "value": round(value, 1), "effort": effort, "priority": round(value / effort, 1),
                    "hours_year": round(sum(s["hours_year"] or 0 for s in mine), 1), "money_year": round(sum(s["money_year"] or 0 for s in mine), 2)})
    return sorted(out, key=lambda g: (-g["priority"], g[key]))


def rank_areas(steps, limit):
    """The functions of the company: what a wave under way or done holds is chosen already."""
    return rank_by([s for s in steps if s["open"]], "area", limit)


def control(verdicts):
    """State of a risk from the verdicts of its tests: none | failed | todo | passed (a derogation counts as passed, and is said)."""
    if not verdicts:
        return "none"
    if "failed" in verdicts:
        return "failed"
    return "passed" if all(v in ("passed", "derogation") for v in verdicts) else "todo"


def level(score):
    for low, key, label in L.LEVELS:
        if score and score >= low:
            return {"key": key, "label": label}
    return {"key": "none", "label": "—"}


def pilot_mode(p):
    """The mode the five answers propose (« » until three answers decide) -- the person keeps the last word (« mode »)."""
    answers = [p["q{}".format(n)] for n in range(1, 6)]
    yes, no = answers.count(1), answers.count(0)
    proposed = "disruptive" if yes >= L.DISRUPTIVE_FROM else "sustaining" if no >= 6 - L.DISRUPTIVE_FROM else ""
    return {"yes": yes, "answered": yes + no, "proposed": proposed, "mode_now": p["mode"] or proposed}


def dilemma(p):
    """What The Innovator's Dilemma asks of a disruptive pilot (0.3.0, D-F-027): [{text, kept}]. A rule is kept once its fields are filled."""
    told = dict(p, budget=p["budget"] is not None)  # a budget of 0 is a limit too
    return [{"text": text, "kept": all(told[k] for k in fields)} for fields, text in L.DILEMMA]


def criterion_met(c):
    if c["measured"] is None or c["target"] is None:
        return None
    return c["measured"] <= c["target"] if c["direction"] == "down" else c["measured"] >= c["target"]


def satisfaction(pulses):
    """{audience: {phase: {score, count, responses}, first, last, change}} -- a mean weighted by the number of answers."""
    out = {}
    for audience in L.AUDIENCES:
        mine = sorted((p for p in pulses if p["audience"] == audience), key=lambda p: (p["date"], p["number"]))
        phases = {}
        for phase in L.PHASES:
            rows = [p for p in mine if p["phase"] == phase]
            if rows:
                weight = sum(p["responses"] or 1 for p in rows)
                phases[phase] = {"score": round(sum(p["score"] * (p["responses"] or 1) for p in rows) / weight, 1), "count": len(rows),
                                 "responses": sum(p["responses"] or 0 for p in rows)}
        now = phases.get("after") or phases.get("during")
        out[audience] = {"phases": phases, "last": mine[-1]["score"] if mine else None, "last_date": mine[-1]["date"] if mine else "",
                         "change": round(now["score"] - phases["before"]["score"], 1) if now and "before" in phases else None}
    return out
