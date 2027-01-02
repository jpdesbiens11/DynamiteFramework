"""The arithmetic of Forge, without a database (0.1.0): plain dictionaries in, figures out -- so that every rule can be read
and tested on its own (tests/test_headframe_compute.py).

  hours      one run of a process: before - target, over the activities whose two values are known (« known » of « total »); the two sums that
             compare are over these activities too (« known_before », « known_target »: an hour that nobody gave is not an hour won, D-F-054);
  a year     hours x runs per year; money = hours a year x hourly rate, None while no rate is given (never an invented rate);
  measured   the difference of a concluded measure, whose « before » was measured too; else the hours of today less a value noted by hand;
  gains      amount x confidence; a measured amount replaces the estimate; what the CUSTOMER earns is shown apart;
  priority   value = the four criteria, each on a 0-1 scale against the best step, by their weights; priority = value / effort
             (the principle of WSJF, « weighted shortest job first »); the weights and the scales are a home choice, shown and
             editable. A step without an effort is not ranked: an unknown is never read as « easy ». A step of which none of the four is known has no
             value, and no rank either: an unknown is not « worth nothing »;
  functions  a function of the company is ranked on its best steps, as many as a wave takes (0.2.1, D-F-024): describing it more
             finely never lifts it.
"""
from . import labels as L

DRIVERS = ("hours_year", "money_year", "employee_effect", "customer_effect")  # what a value is made of: one of them known, and the step says something
HIGH_SCORE = 10  # P x I: « Élevé » or « Critique » (labels.LEVELS); such a risk needs a passed test before its wave ends


def _sum(values):
    return round(sum(values), 4)


def both_hours(a):
    """(today, in the target) of one activity; None: nobody said. What nobody does takes no time."""
    return (0 if a["actor_before"] == "none" else a["hours_before"]), (0 if a["actor_after"] == "none" else a["hours_after"])


def won(before, real, change=None):
    """Hours really saved by one activity. change: the difference that a concluded measure found, with its own « before » (FGA-11)."""
    if change is not None:
        return change
    return None if before is None or real is None else round(before - real, 4)


def step_hours(activities):
    """Hours of one run of the process for a step."""
    before = [a["hours_before"] for a in activities if a["actor_before"] != "none" and a["hours_before"] is not None]
    target = [a["hours_after"] for a in activities if a["actor_after"] != "none" and a["hours_after"] is not None]
    pairs = [(b, t) for b, t in map(both_hours, activities) if b is not None and t is not None]
    real = [v for v in (won(both_hours(a)[0], a["hours_measured"], a.get("change")) for a in activities) if v is not None]
    return {"before": _sum(before), "target": _sum(target), "saved": _sum(b - t for b, t in pairs), "known": len(pairs), "total": len(activities),
            "known_before": _sum(b for b, _t in pairs), "known_target": _sum(t for _b, t in pairs), "measured": len(real), "saved_measured": _sum(real)}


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


def estimate(gains):
    """The money a year that was hoped for: amount x confidence, whatever was measured since (FGA-1). None when nobody wrote an amount."""
    told = [gain_value(dict(g, measured=None))[0] for g in gains if L.GAIN_SIGNS[g["kind"]] and g["amount"] is not None]
    return round(sum(told), 2) if told else None


def tool_shares(tools, activities, links, field="annual"):
    """{step_id: yearly cost of the tools its target uses}: the cost of a tool is split evenly between the steps that use it. The set-up of a tool
    (field « setup ») is split the same way (0.6.0)."""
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
    """steps: [{id, hours_year, money_year, employee_effect, customer_effect, effort}] -> {id: {value, priority, parts}}; value: None while
    nothing of the step is known."""
    total = float(sum(weights.values())) or 1.0
    best_h = max([s["hours_year"] or 0 for s in steps] or [0])
    best_m, worst_m = (f([s["money_year"] or 0 for s in steps] or [0]) for f in (max, min))
    out = {}
    for s in steps:
        parts = {"time": weights["time"] * _scaled(s["hours_year"], best_h), "money": weights["money"] * _money_share(s["money_year"], best_m, worst_m),
                 "employees": weights["employees"] * (s["employee_effect"] or 0) / 2.0,
                 "customers": weights["customers"] * (s["customer_effect"] or 0) / 2.0}
        parts = {k: round(100 * v / total, 1) for k, v in parts.items()}
        value = max(0.0, round(sum(parts.values()), 1)) if any(s[k] is not None for k in DRIVERS) else None
        out[s["id"]] = {"parts": parts, "value": value, "priority": round(value / s["effort"], 1) if s["effort"] and value is not None else None}
    return out


def next_wave(steps, limit):
    """The steps a wave takes first: the best priorities, as many as a wave holds."""
    return sorted(steps, key=lambda s: (-s["priority"], s["number"]))[:limit]


def rank_by(steps, key, limit):
    """Groups of steps (by function of the company, by process), best first: the value of the wave each one would do next, for one unit of effort.
    The hours and the money are those of all its steps given here."""
    groups = {}
    for s in steps:
        if s["effort"] and s["value"] is not None:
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


def _mark(rows):
    """(mean of these marks weighted by the number of answers, that number)"""
    weight = sum(p["responses"] or 1 for p in rows)
    return sum(p["score"] * (p["responses"] or 1) for p in rows) / weight, weight


def satisfaction(pulses):
    """{audience: {phases: {phase: {score, count, responses}}, last, last_date, now, change}}. now: the mark to show beside « change », which compares like
    with like: each process measured before, then during or after, with itself. Nothing compares yet: now is the mean of the latest phase."""
    out = {}
    for audience in L.AUDIENCES:
        mine = sorted((p for p in pulses if p["audience"] == audience), key=lambda p: (p["date"], p["number"]))
        phases = {}
        for phase in L.PHASES:
            rows = [p for p in mine if p["phase"] == phase]
            if rows:
                phases[phase] = {"score": round(_mark(rows)[0], 1), "count": len(rows),
                                 "responses": sum(p["responses"] or 0 for p in rows)}
        places, pairs = {}, []
        for p in mine:
            places.setdefault(p.get("process_id"), {}).setdefault(p["phase"], []).append(p)
        for here in places.values():
            then = here.get("after") or here.get("during")
            if then and "before" in here:
                pairs.append((_mark(here["before"])[0],) + _mark(then))
        people = sum(n for _b, _t, n in pairs)
        latest = next((phases[k]["score"] for k in ("after", "during", "before") if k in phases), None)
        out[audience] = {"phases": phases, "last": mine[-1]["score"] if mine else None, "last_date": mine[-1]["date"] if mine else "",
                         "now": round(sum(t * n for _b, t, n in pairs) / people, 1) if pairs else latest,
                         "change": round(sum((t - b) * n for b, t, n in pairs) / people, 1) if pairs else None}
    return out
