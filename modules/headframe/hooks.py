"""What Headframe says to the core (0.1.0): the search of the top bar, « Changements », the Dashboard, Bob le mineur."""
from urllib.parse import quote

from . import labels as L, model
from .tables import T

SEARCHED = {"processes": ("name", ("purpose", "area", "customer", "notes")), "steps": ("name", ("description", "notes")),
            "activities": ("name", ("checkpoint", "notes")), "tools": ("name", ("use", "vendor", "data_rule", "notes")),
            "pilots": ("name", ("hypothesis", "partner", "team", "learned")), "gains": ("title", ("customer", "evidence", "notes")),
            "risks": ("title", ("cause", "consequence", "action", "notes")), "fmea": ("failure_mode", ("effect", "cause", "action", "notes")),
            "waves": ("name", ("goal",)), "options": ("name", ("model", "provider", "notes", "source")),
            "trainings": ("title", ("skill", "audience", "notes"))}


def search(conn, projects, q):
    if not q.wants("process"):
        return []
    marks, ids, hits = ",".join("?" * len(projects)), list(projects), []
    for key, (title, others) in SEARCHED.items():
        table = T[key]
        for r in conn.execute("SELECT * FROM {} WHERE archived = 0 AND project_id IN ({})".format(table.name, marks), ids):
            space, code = projects[r["project_id"]], "{}-{}".format(table.prefix, r["number"])
            h = q.hit("process", q.score(code, r[title], tuple(r[o] for o in others)), space, "{} {}".format(code, r[title]),
                      "#/headframe/{}/{}".format(space, table.page), r[others[0]], r["updated_at"], extra=table.one)
            if h:
                hits.append(dict(h, focus=code))
    return hits


def change_link(conn, entry, row, key):
    """« Changements »: the page of an audited row and its code."""
    kind = entry["object_type"]
    if not kind.startswith("headframe_") or not key:
        return None
    table = T.get(kind[len("headframe_"):])
    if table is None:
        return {"tab": "headframe", "code": "", "href": "#/headframe/{}/overview".format(key)}
    code = "{}-{}".format(table.prefix, row["number"]) if row and row.get("number") is not None else entry["_details"].get("code", "")
    href = "#/headframe/{}/{}".format(key, table.page)
    return {"tab": "headframe", "code": code, "href": "/?focus={}{}".format(quote(code, safe=""), href) if code else href}


def dashboard(conn, user, projects):
    """« Mes actions Headframe »: the open actions of the risks and of the DFMEA given to the person, late first."""
    items = []
    for pid, key in projects.items():
        if not conn.execute("SELECT 1 FROM headframe_risks WHERE project_id = ? AND owner_id = ? UNION SELECT 1 FROM headframe_fmea WHERE project_id = ? "
                            "AND owner_id = ?", (pid, user["id"], pid, user["id"])).fetchone():
            continue
        data = model.build(conn, pid)
        for name, title in (("risks", "title"), ("fmea", "failure_mode")):
            for r in data[name]:
                if r["owner_id"] != user["id"] or r["action_status"] == "done":
                    continue
                item = {"title": "{} · {}".format(r["code"], r["action"] or r[title])[:160], "project": key, "due": r["due_date"], "late": r["late"],
                        "href": "/?focus={}#/headframe/{}/{}".format(r["code"], key, name), "status": L.ACTION_STATUSES[r["action_status"]],
                        "meta": " · ".join(x for x in (r[title][:80], L.CONTROL[r["control"]]) if x)}
                if not r["ticket"]:
                    item["action"] = {"method": "PATCH", "url": "/api/headframe/p/{}/{}/{}".format(pid, name, r["id"]), "field": "action_status",
                                      "current": item["status"], "choices": [[k, v] for k, v in L.ACTION_STATUSES.items() if k != r["action_status"]]}
                items.append(item)
    items.sort(key=lambda i: (not i["late"], i["due"] or "9999", i["project"]))
    late = sum(1 for i in items if i["late"])
    return [{"key": "headframe_actions", "title": "Mes actions Headframe (risques et DFMEA)", "items": items, "total": len(items),
             "list_href": "#/headframe/{key}/risks", "mine": True, "empty": "Aucune action de risque ne vous est confiée.",
             "kpi": {"label": "Actions Headframe", "value": len(items), "tone": "danger" if late else "neutral",
                     "note": "{} en retard".format(late) if late else ""}}]


def bot_summary(conn, pid, key, link):
    """What Bob le mineur says: the figures, the advice, the active wave, the risks to act on -- each with its pointer link."""
    d = model.build(conn, pid)

    def to(page, focus="", note=""):
        return link("#/headframe/{}/{}".format(key, page), focus, note)

    active = next((w for w in d["waves"] if w["status"] == "active"), None)
    steps = {e["id"]: e for e in d["steps"]}
    ranked = sorted((e for e in d["steps"] if e["open"] and e["priority"] is not None), key=lambda e: -e["priority"])
    best = sorted((e for e in d["steps"] if e["advantage"]), key=lambda e: -e["advantage"])
    phase = {key: "{}. {}".format(n, name) for n, (key, name, *_) in enumerate(L.SITE, 1)}
    return {"client": d["settings"]["client"], "builds": d["settings"]["builds"], "figures": d["totals"], "satisfaction": d["satisfaction"],
            "review": [dict(a, url=to(a["page"], a["focus"])) for a in d["advice"][:12]],
            "active_wave": {"code": active["code"], "name": active["name"], "steps": [steps[i]["name"] for i in active["steps"]],
                            "open_risks": active["open_risks"], "url": to("priorities", active["code"])} if active else None,
            "next_steps": [{"code": e["code"], "name": e["name"], "area": e["area"], "priority": e["priority"], "url": to("priorities", e["code"])} for e in ranked[:5]],
            "where_ai_helps": [{"code": e["code"], "name": e["name"], "area": e["area"], "advantage": e["advantage"], "ground": e["ground"]["score"],
                                "how": L.FIT_HELP[e["ground"]["help"]], "url": to("fit", e["code"])} for e in best[:5]],
            "models_kept": [{"code": o["code"], "name": o["name"], "where": L.PLACES[o["place"]], "month": o["cost"]["month"], "three_years": o["cost"]["year3"],
                             "right_answers": o["real"], "url": to("options", o["code"])} for o in d["options"] if o["status"] == "chosen"],
            "rollout": [{"code": r["code"], "name": r["name"], "next": phase[r["next"]], "why": r["phases"][r["next"]]["text"], "url": to("rollout", r["code"])}
                        for r in d["rollout"]["steps"] if r["next"]][:12],
            "trainings": [{"code": f["code"], "title": f["title"], "status": L.TRAINING_STATUSES[f["status"]], "left": f["left"], "url": to("training", f["code"])}
                          for f in d["trainings"] if f["status"] != "done"][:10],
            "risks_to_act_on": [{"code": r["code"], "title": r.get("title") or r.get("failure_mode"), "control": L.CONTROL[r["control"]], "action": r["action"],
                                 "owner": r["owner_name"], "due": r["due_date"], "late": r["late"], "url": to(page, r["code"])}
                                for page in ("risks", "fmea") for r in d[page] if r["high"] and r["control"] != "passed"][:12],
            "pilots": [{"code": p["code"], "name": p["name"], "kind": L.PILOT_KINDS[p["kind"]], "mode": L.PILOT_MODES[p["mode_now"]], "stage": L.STAGES[p["stage"]],
                        "decision": L.DECISIONS[p["decision"]] if p["decision"] else "", "url": to("pilots", p["code"])} for p in d["pilots"][:10]]}
