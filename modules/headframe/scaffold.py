"""The scaffolding of the company (0.1.0, D-F-006, JP's idea): its processes are the scaffold that rises around what is being built,
for the customer it is built for. One level per function of the company, one bay per process; the drawing (static/js/tools/scaffold.js)
shows nothing that the Space does not say."""

BAYS = 4    # bays of one floor, two on each side of the tower: the drawing cuts the levels the same way
FLOORS = 4  # floors whose words can still be read on a slide
WORDS = {"done": "En place", "active": "En cours", "planned": "Prévu", "todo": "À venir"}  # the screen says the same


def _together(states):
    """active: one of them is under way; done: all of them are; planned: one is planned, or done while the others wait; todo."""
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
        level["bays"].append({"code": p["code"], "name": p["name"], "state": _together([e["wave_status"] for e in steps]), "steps": len(steps),
                              "done": sum(1 for e in steps if e["wave_status"] == "done"), "open_risks": risky})
    for level in levels:
        level["state"] = _together([b["state"] for b in level["bays"]])
        level["open_risks"] = sum(b["open_risks"] for b in level["bays"])
    steps = len(data["steps"])
    done = sum(1 for e in data["steps"] if e["wave_status"] == "done")
    return {"client": data["settings"]["client"], "builds": data["settings"]["builds"], "levels": levels, "steps": steps, "done": done}


def for_slide(whole):
    """The same scaffold on a slide (0.2.1, D-F-025), one level per floor. Past four floors, one bay per function of the company in place of
    one per process: the whole company still stands there, in words one can read."""
    floors = [{"area": level["area"], "bays": level["bays"][i:i + BAYS]} for level in whole["levels"] for i in range(0, len(level["bays"]), BAYS)]
    if len(floors) > FLOORS:
        bays = [{"code": "", "area": "{} processus".format(len(level["bays"])), "name": level["area"], "state": level["state"], "word": WORDS[level["state"]],
                 "open_risks": level["open_risks"], "steps": sum(b["steps"] for b in level["bays"]), "done": sum(b["done"] for b in level["bays"])} for level in whole["levels"]]
        floors = [{"area": "", "bays": bays[i:i + BAYS]} for i in range(0, len(bays), BAYS)]
    states = [_together([b["state"] for b in floor["bays"]]) for floor in floors]
    return dict(whole, levels=[dict(floor, state=state, word=WORDS[state]) for floor, state in zip(floors, states)])
