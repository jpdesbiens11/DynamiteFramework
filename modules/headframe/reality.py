"""Estimated, measured, proven (0.2.0, D-F-019): three words that are never mixed.

  estimé   typed in Forge: a hope;
  mesuré   typed too, after a real run: a figure somebody noted;
  prouvé   read in Testing (modules/testing/measures.py): the runs are there, before and after, and a person has concluded.
Each artefact that can be measured gets « proof » (its measure in Testing, or None) and, where Forge has a « measured » field,
« real »: the proven value when there is one, else the value typed. Nothing is copied: reopen the measure, and the proof is gone.
"""
from . import labels as L

TYPED = {"activities": "hours_measured", "criteria": "measured", "gains": "measured", "options": "quality"}
KIND_OF = {"steps": "step", "activities": "activity", "criteria": "criterion", "gains": "gain", "options": "option"}


def attach(conn, pid, data):
    from modules.testing import measures
    found = measures.by_target(conn, pid)
    for table, kind in KIND_OF.items():
        for r in data[table]:
            r["proof"] = found.get((kind, r["id"]))
            if table in TYPED:
                r["real"] = r["proof"]["after"] if closed(r["proof"]) else r[TYPED[table]]
    for p in data["processes"]:
        p["proof"], p["lead_proof"] = found.get(("process", p["id"])), found.get(("lead", p["id"]))
        p["lead_real"] = p["lead_proof"]["after"] if closed(p["lead_proof"]) else p["lead_measured"]


def closed(proof):
    return bool(proof) and proof["state"] == "closed"


def about(data, e):
    """Every measure of Testing that says something of a step: its hours, those of its process and of its activities, the delay of its process, the money of
    its gains."""
    process = next(p for p in data["processes"] if p["id"] == e["process_id"])
    acts = [a for a in data["activities"] if a["step_id"] == e["id"]]
    found = [r["proof"] for r in [e, process] + acts] + [process["lead_proof"]] + [g["proof"] for g in data["gains"] if g["step_id"] == e["id"]]
    return [m for m in found if m]


def settles(proof):
    """Concluded, and it proves something: hours and delays need their « before »; an amount of money is already a change."""
    return closed(proof) and proof["proves"]


def change(item):
    """What its concluded measure found, before less after; None while nobody concluded, or when only one side was measured."""
    return item["proof"]["change"] if closed(item["proof"]) else None


def proven(data):
    """{measured_money, proven_year, proven_money, proven_gains, proven_count}: the widest measure of the hours wins (the process, else its steps, else
    their activities), so that an hour is never counted twice. A result below the promise counts for what it is, a loss as a loss."""
    hours, money, count, rate_known = None, None, 0, False
    for p in data["processes"]:
        run = change(p)
        steps = [e for e in data["steps"] if e["process_id"] == p["id"]]
        p["proven_by"] = [p["proof"]["code"]] if run is not None else []
        for e in steps:
            mine = change(e)
            if mine is None:
                parts = [(a["proof"]["code"], change(a)) for a in data["activities"] if a["step_id"] == e["id"] and change(a) is not None]
                mine, codes = (sum(c for _code, c in parts), [code for code, _c in parts]) if parts else (None, [])
            else:
                codes = [e["proof"]["code"]]
            e["proven_run"] = mine
            e["proven_year"] = round(mine * p["runs_per_year"], 2) if mine is not None and p["runs_per_year"] is not None else None
            if not closed(p["proof"]) and mine is not None:
                run = (run or 0) + mine
                p["proven_by"] += codes
        p["proven_run"] = round(run, 4) if run is not None else None
        p["proven_year"] = round(run * p["runs_per_year"], 2) if run is not None and p["runs_per_year"] is not None else None
        count += len(p["proven_by"])
        if p["proven_year"] is None:
            continue
        hours = (hours or 0) + p["proven_year"]
        rate = p["hourly_rate"] if p["hourly_rate"] is not None else data["settings"]["hourly_rate"]
        if rate is not None:
            money, rate_known = (money or 0) + p["proven_year"] * rate, True
    gains = [L.GAIN_SIGNS[g["kind"]] * g["proof"]["after"] for g in data["gains"] if closed(g["proof"]) and L.GAIN_SIGNS[g["kind"]]]
    rates = {p["id"]: p["hourly_rate"] if p["hourly_rate"] is not None else data["settings"]["hourly_rate"] for p in data["processes"]}
    noted = [e["measured_year"] * rates[e["process_id"]] for e in data["steps"] if e["measured_year"] is not None and rates[e["process_id"]] is not None]
    noted += [g["value"] for g in data["gains"] if g["is_measured"] and g["sign"]]
    return {"measured_money": round(sum(noted), 2) if noted else None, "proven_year": round(hours, 2) if hours is not None else None, "proven_money": round(money, 2) if rate_known else None,
            "proven_gains": round(sum(gains), 2) if gains else None, "proven_count": count + len(gains)}
