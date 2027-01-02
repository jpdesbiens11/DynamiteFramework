"""What stays in the company (0.3.0, D-F-028, JP: « scinder leur travail au point que chaque morceau, même donné à une IA, ne permettrait pas
de rien faire et protégerait leur expertise »): plain dictionaries in, figures out.

  leaves   a person says, step by step, what may be given outside: nothing (the experts keep it: the management may change its mind),
           nothing (it belongs to the client: only the client may), pieces only, or what the rule of the tool allows; « » = undecided;
  outside  an AI tool sends its data out when the option kept runs at a supplier or on a rented server; while none is kept, when every
           option compared does. « Où vont les données » says it; left empty, the place where the model runs does;
  ai_acts  an AI acts in this activity of the target: « Humain + IA », « IA », or « Automatisé » with an assistant or an agent as its tool. Every
           rule about an AI reads this, and no page keeps its own list;
  leak     what contradicts the choice (labels.LEAKS): said on the step, in the guide and in the phase « Plans » of the rollout.
A piece protects by what it does not hold, not by its size: its three rules are labels.PIECE_RULES, and a test proves them (PROOF).
"""
from . import labels as L

HOME = ("gpu_local", "pc")  # the machines of the company
PROOF = "TST-PRO-14"  # the pieces put back together must not give back the method
STAYS = ("nothing", "client")  # an AI of the company may do alone what belongs to the client, never what the experts keep


def _leaves(o):
    return o["data_place"] != "inside" if o["data_place"] else o["place"] not in HOME


def outside(data):
    """Ids of the AI tools whose data leave the company."""
    out = set()
    for t in data["tools"]:
        mine = [o for o in data["options"] if o["tool_id"] == t["id"] and o["status"] != "dropped"]
        told = [o for o in mine if o["status"] == "chosen"] or mine
        if t["kind"] in L.AI_KINDS and t["status"] != "dropped" and told and all(_leaves(o) for o in told):
            out.add(t["id"])
    return out


def ai_acts(a, ai):
    """ai: ids of the AI tools."""
    return a["actor_after"] in ("both", "ai") or (a["actor_after"] == "auto" and any(t in ai for t in a["tools_after"]))


def attach(data):
    """Adds ai_acts to each activity, and to each step {outside: [codes of its tools that send data out], leak}."""
    out, ai = outside(data), {t["id"] for t in data["tools"] if t["kind"] in L.AI_KINDS}
    for a in data["activities"]:
        a["ai_acts"] = ai_acts(a, ai)
    for e in data["steps"]:
        mine = [a for a in data["activities"] if a["step_id"] == e["id"]]
        used = {t for a in mine for t in a["tools_after"]} & out
        e["outside"] = [t["code"] for t in data["tools"] if t["id"] in used]
        if e["leaves"] == "nothing" and any(a["ai_acts"] and a["actor_after"] != "both" for a in mine):
            e["leak"] = "alone"
        else:
            e["leak"] = "" if not used else "outside" if e["leaves"] in STAYS else "" if e["leaves"] else "undecided"
