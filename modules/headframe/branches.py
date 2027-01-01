"""The branches of the company, side by side (0.6.0, D-F-037, JP: « comment décider dans ce cas sur quelle branche de fonctions prioriser les efforts et les
outils coûteux ($$$) »): plain dictionaries in, figures out.

  branch      a process of the site; and a secondary function of Diamond that has no version yet: it is shown, never ranked;
  money       a year of the time freed, at the hourly rate, + the gains noted - its share of the yearly cost of the new tools. Their set-up is an
              investment, said apart, with the months that pay it back. Estimated, measured and proven stand side by side, never added;
  priority    value / effort of its best steps, as many as a wave takes (compute.rank_by): the rule of the functions of the company. The delay is
              shown, and does not count: a delay is not an effort, nor a gain by itself;
  unknown     a branch without figures is not the last one: it is not ranked, and it says what is missing;
  groups      in the tree of a whole company, a secondary function gathers several processes: the same figures, added, and the same rule;
  kinds       every kind of work of a company is there (labels.NATURES), even with nothing in it;
  innovation  apart: judged on what it teaches, within a budget and a date (labels.APART);
  tools       what a new one costs, the branches that share it, and what proves that it is worth its price.
"""
from . import compute as C, labels as L
from .reality import closed

DRIVERS = ("hours_year", "money_year", "employee_effect", "customer_effect")  # one of them known, and an effort: the step says something


def _sum(values):
    """A sum of nothing is unknown, not zero."""
    known = [v for v in values if v is not None]
    return round(sum(known), 2) if known else None


def _hours(h):
    """One run: today, in the target, and once changed when every activity was timed; and the hours won."""
    seen = h["known"] or h["before"] or h["target"]
    return {"before": h["before"] if seen else None, "target": h["target"] if seen else None, "saved": h["saved"] if h["known"] else None, "known": h["known"], "total": h["total"],
            "saved_measured": h["saved_measured"] if h["measured"] else None, "measured": h["measured"]}


def _payback(invest, net):
    """In months; nothing when there is nothing to pay back, or nothing to do it with."""
    return round(12 * invest / net, 1) if invest and (net or 0) > 0 else None


def _money(time, tools, invest, rate, year, gains):
    """gains: {estimated, measured, proven}: lists. What the branch brings is unknown as long as nobody noted hours nor a gain, whatever its tools cost."""
    gross = _sum([time] + gains["estimated"])
    net = None if gross is None else round(gross - tools, 2)

    def of(hours, kind):
        return _sum([hours * rate if hours is not None and rate is not None else None] + gains[kind])
    return {"time": time, "gains": _sum(gains["estimated"]), "gross": gross, "tools": tools or None, "net": net, "measured": of(year["measured"], "measured"),
            "proven": of(year["proven"], "proven"), "invest": invest, "payback": _payback(invest, net)}


def _gains(data, process_of):
    """({("p" | "s", id): {estimated, measured, proven}}, {the same key: [invested]}): a gain belongs to the branch of its step, else to the one that
    its pilot shows; one that names neither belongs to nobody. What the client earns stays apart, as everywhere."""
    pilots, out, paid = {p["id"]: p["process_id"] for p in data["pilots"]}, {}, {}
    for g in data["gains"]:
        pid = process_of.get(g["step_id"]) or pilots.get(g["pilot_id"])
        for key in (("p", pid), ("s", g["step_id"])) if pid else ():
            if key[1] and g["sign"]:
                kinds = out.setdefault(key, {"estimated": [], "measured": [], "proven": []})
                kinds["estimated"].append(g["value"])
                kinds["measured"].append(g["value"] if g["is_measured"] else None)
                kinds["proven"].append(g["sign"] * g["proof"]["after"] if closed(g["proof"]) else None)
            elif key[1] and g["kind"] == "investment":
                paid.setdefault(key, []).append(g["real"] if g["real"] is not None else g["amount"])
    return out, paid


def _codes(proofs):
    return [p["code"] for p in proofs if closed(p)]


def facts(data):
    """{processes | steps | activities: {id: fact}}: what goes back beside the function of Diamond, and what the branches are compared on."""
    steps, acts = {}, {}
    for e in data["steps"]:
        steps.setdefault(e["process_id"], []).append(e)
    for a in data["activities"]:
        acts.setdefault(a["step_id"], []).append(a)
    links = [{"activity_id": a["id"], "tool_id": t, "state": state} for a in data["activities"] for state in ("before", "after") for t in a["tools_" + state]]
    setup = C.tool_shares(data["tools"], data["activities"], links, "setup_cost")
    gains, paid = _gains(data, {e["id"]: e["process_id"] for e in data["steps"]})
    nothing = {"estimated": [], "measured": [], "proven": []}
    phase = {r["id"]: r for r in data["rollout"]["steps"]}
    order = [key for key, *_ in L.SITE]
    out = {"processes": {}, "steps": {}, "activities": {}}
    for a in data["activities"]:
        before, target = 0 if a["actor_before"] == "none" else a["hours_before"], 0 if a["actor_after"] == "none" else a["hours_after"]
        out["activities"][a["id"]] = {"hours": {"before": before, "target": target, "saved": None if before is None or target is None else round(before - target, 4), "real": a["real"],
                                                "saved_measured": None if before is None or a["real"] is None else round(before - a["real"], 4)}, "proof": _codes([a["proof"]])}
    for p in data["processes"]:
        mine, runs = steps.get(p["id"], []), p["runs_per_year"]
        rate = p["hourly_rate"] if p["hourly_rate"] is not None else data["settings"]["hourly_rate"]
        lead = {"of": p["code"], "before": p["lead_before"], "target": p["lead_target"], "real": p["lead_real"], "proof": p["lead_proof"]["code"] if closed(p["lead_proof"]) else ""}
        for e in mine:
            here = acts.get(e["id"], [])
            real = [a["real"] for a in here if a["actor_after"] != "none"]
            year = {"freed": e["hours_year"], "measured": e["measured_year"], "proven": e["proven_year"]}
            out["steps"][e["id"]] = {
                "hours": dict(_hours(e["hours"]), real=round(sum(real), 4) if real and None not in real else None, saved_proven=e["proven_run"]), "year": year, "lead": lead,
                "money": _money(e["time_money_year"], e["tool_cost_year"], _sum([setup.get(e["id"])] + paid.get(("s", e["id"]), [])), rate, year, gains.get(("s", e["id"]), nothing)),
                "proof": _codes([e["proof"]]) or _codes([a["proof"] for a in here]), "phase": phase[e["id"]]["next"], "settled": phase[e["id"]]["settled"]}
        here = [out["steps"][e["id"]] for e in mine]
        waiting = [s["phase"] for s in here if s["phase"]]
        real = [s["hours"]["real"] for s in here]
        year = {"runs": runs, "today": round(p["hours"]["before"] * runs, 1) if runs is not None and p["hours"]["before"] else None, "freed": p["hours_year"],
                "measured": _sum([e["measured_year"] for e in mine]), "proven": p["proven_year"]}
        out["processes"][p["id"]] = fact = {
            "hours": dict(_hours(p["hours"]), real=round(sum(real), 4) if real and None not in real else None, saved_proven=p["proven_run"]), "year": year, "lead": lead,
            "money": _money(_sum([e["time_money_year"] for e in mine]), round(sum(e["tool_cost_year"] for e in mine), 2), _sum([setup.get(e["id"]) for e in mine] + paid.get(("p", p["id"]), [])),
                            rate, year, gains.get(("p", p["id"]), nothing)),
            "proof": p["proven_by"], "phase": min(waiting, key=order.index) if waiting else None, "steps": len(mine), "settled": sum(1 for s in here if not s["phase"])}
        fact["missing"] = _missing(data, p, mine, fact)
    return out


def together(facts):
    """The processes that one function of Diamond gathers: a year of hours and of money adds up, a delay does not. blind: those without hours yet."""
    year = {k: _sum([f["year"][k] for f in facts]) for k in ("today", "freed", "measured", "proven")}
    money = {k: _sum([f["money"][k] for f in facts]) for k in ("gross", "tools", "net", "measured", "proven", "invest")}
    money["payback"] = _payback(money["invest"], money["net"])
    return {"year": year, "money": money, "proof": [code for f in facts for code in f["proof"]], "blind": sum(1 for f in facts if f["year"]["freed"] is None)}


def _missing(data, p, mine, fact):
    """What a person still has to write before this branch says what it is worth: [key of labels.MISSING], the first one to write first."""
    out = []
    if not mine:
        return ["steps"]
    if p["runs_per_year"] is None:
        out.append("runs")
    if fact["hours"]["known"] < fact["hours"]["total"] or not fact["hours"]["total"]:
        out.append("hours")
    if not any(e["effort"] for e in mine):
        out.append("effort")
    used = {t for a in data["activities"] if a["step_id"] in {e["id"] for e in mine} for t in a["tools_after"]}
    if used & {t["id"] for t in data["tools"] if t["code"] in data["totals"]["tools_unpriced"]}:
        out.append("prices")
    if fact["year"]["freed"] and fact["money"]["time"] is None:
        out.append("rate")
    return out


def _trial(data, steps, processes):
    """The best proof that a tool is worth its price: {state, code, page}."""
    found = []
    for e in data["steps"]:
        if e["id"] in steps:
            proofs = [x["proof"] for x in [e] + [a for a in data["activities"] if a["step_id"] == e["id"]] if closed(x["proof"]) and x["proof"]["verdict"] == "passed"]
            found += [{"state": "proven", "code": m["code"], "page": "measures"} for m in proofs[:1]]
    for p in data["pilots"]:
        if p["step_id"] in steps or (p["step_id"] is None and p["process_id"] in processes):
            state = {"extend": "extended", "stop": "stopped", "pivot": "planned"}.get(p["decision"]) or ("running" if p["stage"] in ("running", "done") else "planned")
            found.append({"state": state, "code": p["code"], "page": "pilots"})
    order = list(L.TRIALS)
    return min(found, key=lambda t: order.index(t["state"])) if found else {"state": "none", "code": "", "page": "pilots"}


def _tools(data):
    """The new tools that cost something, or that nobody priced yet, the dearest first: a tool already used today, or free, asks for no decision."""
    steps = {e["id"]: e for e in data["steps"]}
    today = {t for a in data["activities"] for t in a["tools_before"]}
    out = []
    for t in data["tools"]:
        used = {a["step_id"] for a in data["activities"] if t["id"] in a["tools_after"]}
        known = [v for v in (t["annual_cost"], t["setup_cost"]) if v is not None]
        if t["status"] == "dropped" or t["id"] in today or (known and not any(known)) or (not known and not used):
            continue
        processes = {steps[s]["process_id"] for s in used}
        branches = [p["code"] for p in data["processes"] if p["id"] in processes]
        out.append({"id": t["id"], "code": t["code"], "name": t["name"], "kind": t["kind"], "status": t["status"], "annual": t["annual_cost"], "setup": t["setup_cost"], "branches": branches,
                    "share": round(t["annual_cost"] / len(branches), 2) if t["annual_cost"] and branches else None, "trial": _trial(data, used, processes)})
    return sorted(out, key=lambda t: (t["annual"] is None and t["setup"] is None, -((t["annual"] or 0) + (t["setup"] or 0)), t["code"]))


def _apart(data, rows):
    """Innovation: its processes, and the pilots that The Innovator's Dilemma sets apart. No rank: a question, its criteria, a budget, a date."""
    pilots = [{"code": p["code"], "name": p["name"], "stage": p["stage"], "decision": p["decision"], "question": p["hypothesis"], "budget": p["budget"], "end": p["end_date"], "process_id": p["process_id"],
               "met": sum(1 for c in p["criteria"] if c["met"]), "criteria": len(p["criteria"]), "kept": sum(1 for r in p["rules"] if r["kept"]), "rules": len(p["rules"])}
              for p in data["pilots"] if p["mode_now"] == "disruptive"]
    return {"branches": [r["code"] for r in rows if r["nature"] == L.APART], "pilots": pilots}


def _groups(data, known, rows, told, groups):
    """The functions that gather processes, best first: where to look before choosing a process. What innovates adds up with the rest, and ranks nothing."""
    out, limit = {}, data["settings"]["wave_limit"]
    for r in rows:
        if r["at"] == "site" and r["id"] in groups:
            g = groups[r["id"]]
            out.setdefault(g["id"], dict(g, processes=[], ids=[]))
            out[g["id"]]["processes"].append(r["code"])  # the rows come ranked: the first one is where to start
            out[g["id"]]["ids"].append(r["id"])
    apart = {r["id"] for r in rows if r["nature"] == L.APART and r["at"] == "site"}
    steps = [dict(e, group=groups[e["process_id"]]["id"]) for e in told if e["process_id"] in groups and e["process_id"] not in apart]
    ranks = {g["group"]: g["priority"] for g in C.rank_by(steps, "group", limit)}
    found = [dict(g, priority=ranks.get(g["id"]), **together([known[i] for i in g.pop("ids")])) for g in out.values()]
    return sorted(found, key=lambda g: (g["priority"] is None, -(g["priority"] or 0), g["id"]))


def build(data, told_of, waiting, groups):
    """{rows, groups, natures, apart, tools}: the page « Comparer les branches ». told_of: facts(data); waiting: the branches of Diamond without a version; groups: {process id:
    the function that gathers it} (study.outline)."""
    known = told_of["processes"]
    told = [e for e in data["steps"] if e["effort"] and any(e[k] is not None for k in DRIVERS)]
    ranks = {g["process_id"]: g for g in C.rank_by(told, "process_id", data["settings"]["wave_limit"])}
    rows = []
    for p in data["processes"]:
        mine, fact = [e for e in data["steps"] if e["process_id"] == p["id"]], known[p["id"]]
        rank = ranks.get(p["id"]) if p["nature"] != L.APART else None
        rated = [e for e in mine if e["ground"]["score"] is not None]
        rows.append(dict(fact, at="site", id=p["id"], code=p["code"], name=p["name"], area=p["area"], nature=p["nature"], group=groups.get(p["id"], {}).get("code", ""), priority=rank["priority"] if rank else None,
                         value=rank["value"] if rank else None, effort=rank["effort"] if rank else None,
                         ground={"good": sum(1 for e in rated if e["ground"]["verdict"] == "good"), "rated": len(rated)}))
    rows += [dict(f, at="diamond", nature="", priority=None) for f in waiting]
    rows.sort(key=lambda r: (r["at"] != "site", r["nature"] == L.APART, r["priority"] is None, -(r["priority"] or 0), r["id"]))
    natures = []
    for key, label in L.NATURES.items():
        mine = [r for r in rows if r["nature"] == key]
        natures.append({"key": key, "count": len(mine), "today": _sum([r["year"]["today"] for r in mine if r["at"] == "site"]), "freed": _sum([r["year"]["freed"] for r in mine if r["at"] == "site"]),
                        "blind": sum(1 for r in mine if r["at"] != "site" or r["year"]["today"] is None)})
    return {"rows": rows, "groups": _groups(data, known, rows, told, groups), "natures": sorted(natures, key=lambda n: n["key"] == ""), "apart": _apart(data, rows), "tools": _tools(data)}
