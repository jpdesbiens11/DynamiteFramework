"""The scaffolding of the company (0.1.0, D-F-006, JP's idea): its processes are the scaffold that rises around what is being built,
for the customer it is built for. One level per function of the company, one bay per process; the drawing (static/js/tools/scaffold.js)
shows nothing that the Space does not say."""

ORDER = {"done": 3, "active": 2, "planned": 1, "todo": 0}


def _state(steps):
    """active: a step in the active wave; done: every step in a finished wave; planned: a step in a wave to come; todo."""
    states = [e["wave_status"] for e in steps]
    if "active" in states:
        return "active"
    if states and all(s == "done" for s in states):
        return "done"
    return "planned" if "planned" in states or "done" in states else "todo"


def build(data):
    levels = []
    for p in data["processes"]:
        area = p["area"] or "Sans fonction"
        level = next((x for x in levels if x["area"] == area), None)
        if level is None:
            level = {"area": area, "bays": []}
            levels.append(level)
        steps = [e for e in data["steps"] if e["process_id"] == p["id"]]
        risky = sum(1 for r in data["risks"] + data["fmea"] if r["process_id"] == p["id"] and r["high"] and r["control"] != "passed")
        level["bays"].append({"code": p["code"], "name": p["name"], "state": _state(steps), "steps": len(steps),
                              "done": sum(1 for e in steps if e["wave_status"] == "done"), "open_risks": risky})
    for level in levels:
        states = [b["state"] for b in level["bays"]]
        level["state"] = ("active" if "active" in states else "done" if all(s == "done" for s in states)
                          else "planned" if "planned" in states or "done" in states else "todo")
        level["open_risks"] = sum(b["open_risks"] for b in level["bays"])
    steps = len(data["steps"])
    done = sum(1 for e in data["steps"] if e["wave_status"] == "done")
    return {"client": data["settings"]["client"], "builds": data["settings"]["builds"], "levels": levels, "steps": steps, "done": done}
