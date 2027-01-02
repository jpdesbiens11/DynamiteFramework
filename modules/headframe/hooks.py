"""What Forge says to the core (0.1.0): the search of the top bar, « Changements », the Dashboard, Bob le mineur."""
from urllib.parse import quote

from . import crud, labels as L, model
from .tables import T

SEARCHED = {"processes": ("name", ("purpose", "area", "customer", "notes")), "steps": ("name", ("description", "notes")),
            "activities": ("name", ("checkpoint", "notes")), "tools": ("name", ("use", "vendor", "data_rule", "notes")),
            "pilots": ("name", ("hypothesis", "partner", "team", "learned", "benefits", "tooling", "hardware")), "gains": ("title", ("customer", "evidence", "notes")),
            "risks": ("title", ("cause", "consequence", "action", "notes")), "fmea": ("failure_mode", ("effect", "cause", "action", "notes")),
            "waves": ("name", ("goal",)), "options": ("name", ("model", "provider", "notes", "source")),
            "trainings": ("title", ("skill", "audience", "notes")), "challenges": ("title", ("story", "if_nothing", "opening", "notes")), "facts": ("question", ("text", "source"))}


def search(conn, projects, q):
    if not q.wants("process"):
        return []
    marks, ids, hits = ",".join("?" * len(projects)), list(projects), []
    for key, (title, others) in SEARCHED.items():
        table = T[key]
        for r in conn.execute("SELECT * FROM {} WHERE archived = 0 AND project_id IN ({})".format(table.name, marks), ids):
            space, code = projects[r["project_id"]], "{}-{}".format(table.prefix, r["number"])
            named = table.called(dict(r))
            h = q.hit("process", q.score(code, named, tuple(r[o] for o in others)), space, "{} {}".format(code, named),
                      "#/forge/{}/{}".format(space, table.page), r[others[0]], r["updated_at"], extra=table.one)
            if h and not crud.archived_above(conn, key, r):  # the pages no longer show it
                hits.append(dict(h, focus=code))
    return hits


def change_link(conn, entry, row, key):
    """« Changements »: the page of an audited row and its code."""
    kind = entry["object_type"]
    if not kind.startswith("headframe_") or not key:
        return None
    table = T.get(kind[len("headframe_"):])
    if table is None:
        return {"tab": "headframe", "code": "", "href": "#/forge/{}/overview".format(key)}
    code = "{}-{}".format(table.prefix, row["number"]) if row and row.get("number") is not None else entry["_details"].get("code", "")
    href = "#/forge/{}/{}".format(key, table.page)
    return {"tab": "headframe", "code": code, "href": "/?focus={}{}".format(quote(code, safe=""), href) if code else href}


def dashboard(conn, user, projects):
    """« Mes actions Forge »: the open actions of the risks and of the DFMEA given to the person, late first."""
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
                        "href": "/?focus={}#/forge/{}/{}".format(r["code"], key, name), "status": L.ACTION_STATUSES[r["action_status"]],
                        "meta": " · ".join(x for x in (r[title][:80], L.CONTROL[r["control"]]) if x)}
                if not r["ticket"]:
                    item["action"] = {"method": "PATCH", "url": "/api/headframe/p/{}/{}/{}".format(pid, name, r["id"]), "field": "action_status",
                                      "current": item["status"], "choices": [[k, v] for k, v in L.ACTION_STATUSES.items() if k != r["action_status"]]}
                items.append(item)
    items.sort(key=lambda i: (not i["late"], i["due"] or "9999", i["project"]))
    late = sum(1 for i in items if i["late"])
    return [{"key": "headframe_actions", "title": "Mes actions Forge (risques et DFMEA)", "items": items, "total": len(items),
             "list_href": "#/forge/{key}/risks", "mine": True, "empty": "Aucune action de risque ne vous est confiée.",
             "kpi": {"label": "Actions Forge", "value": len(items), "tone": "danger" if late else "neutral",
                     "note": "{} en retard".format(late) if late else ""}}]


def bot_summary(conn, pid, key, link):
    """What Bob le mineur says: the figures, the advice, the active wave, the risks to act on -- each with its pointer link."""
    d = model.build(conn, pid)

    def to(page, focus="", note=""):
        return link("#/forge/{}/{}".format(key, page), focus, note)

    active = next((w for w in d["waves"] if w["status"] == "active"), None)
    steps = {e["id"]: e for e in d["steps"]}
    ranked = sorted((e for e in d["steps"] if e["open"] and e["priority"] is not None), key=lambda e: -e["priority"])
    best = sorted((e for e in d["steps"] if e["advantage"]), key=lambda e: -e["advantage"])
    phase = {key: "{}. {}".format(n, name) for n, (key, name, *_) in enumerate(L.SITE, 1)}
    # who does what, by when, as in Diamond: « Bob, qu'est-ce qui est en retard ? » -- whatever the level of the risk
    actions = [{"code": r["code"], "action": r["action"] or r.get("title") or r.get("failure_mode"), "owner": r["owner_name"], "due": r["due_date"], "late": r["late"],
                "status": L.ACTION_STATUSES[r["action_status"]], "ticket": r["ticket"]["key"] if r["ticket"] else "", "url": to(page, r["code"])}
               for page in ("risks", "fmea") for r in d[page] if r["action_status"] != "done" and (r["action"].strip() or r["owner_id"])]
    actions.sort(key=lambda a: (not a["late"], a["due"] or "9999"))
    return {"client": d["settings"]["client"], "builds": d["settings"]["builds"], "figures": d["totals"], "satisfaction": d["satisfaction"],
            "review": [dict(a, url=to(a["page"], a["focus"])) for a in d["advice"][:12]],
            "active_wave": {"code": active["code"], "name": active["name"], "steps": [steps[i]["name"] for i in active["steps"]],
                            "open_risks": active["open_risks"], "url": to("priorities", active["code"])} if active else None,
            "challenges": [{"code": c["code"], "title": c["title"], "family": L.FAMILIES[c["family"]], "force_out_of_5": c["force"], "when": L.HORIZONS[c["horizon"]], "answer": c["reply"],
                            "hours_freed_a_year": c["figures"]["year"]["freed"] if c["figures"] else None, "money_a_year": c["figures"]["money"]["net"] if c["figures"] else None,
                            "open_questions": c["evidence"]["open"], "url": to("challenges", c["code"])} for c in d["challenges"][:12]],
            "next_steps": [{"code": e["code"], "name": e["name"], "area": e["area"], "priority": e["priority"], "url": to("priorities", e["code"])} for e in ranked[:5]],
            "branches": [{"code": r["code"], "name": r["name"], "kind_of_work": L.NATURES[r["nature"]] if r["nature"] else "", "priority": r["priority"], "hours_freed_a_year": r["year"]["freed"],
                          "money_a_year": r["money"]["net"], "to_invest": r["money"]["invest"], "days_now_and_target": [r["lead"]["before"], r["lead"]["target"]],
                          "still_to_note": [L.MISSING[k] for k in r["missing"]], "url": to("branches", r["code"])} for r in d["branches"]["rows"] if r["at"] == "site"][:12],
            "large_branches": [{"code": g["code"], "name": g["name"], "processes_best_first": g["processes"], "priority": g["priority"], "hours_freed_a_year": g["year"]["freed"],
                                "money_a_year": g["money"]["net"], "url": link("#/diamond/{}/ftree".format(key), g["code"])} for g in d["branches"]["groups"][:12]],
            "only_in_diamond": [{"code": r["code"], "name": r["name"], "url": link("#/diamond/{}/ftree".format(key), r["code"])} for r in d["branches"]["rows"] if r["at"] != "site"][:12],
            "where_ai_helps": [{"code": e["code"], "name": e["name"], "area": e["area"], "advantage": e["advantage"], "ground": e["ground"]["score"],
                                "how": L.FIT_HELP[e["ground"]["help"]], "url": to("fit", e["code"])} for e in best[:5]],
            "models_kept": [{"code": o["code"], "name": o["name"], "where": L.PLACES[o["place"]], "month": None if o["cost"]["month"] is None else round(o["cost"]["month"] + o["cost"]["people_month"], 2),
                             "month_without_people": o["cost"]["month"], "people_counted": o["cost"]["people_counted"], "three_years": o["cost"]["year3"],
                             "right_answers": o["real"], "url": to("options", o["code"])} for o in d["options"] if o["status"] == "chosen"],
            "rollout": [{"code": r["code"], "name": r["name"], "next": phase[r["next"]], "why": r["phases"][r["next"]]["text"], "url": to("rollout", r["code"])}
                        for r in d["rollout"]["steps"] if r["next"]][:12],
            "trainings": [{"code": f["code"], "title": f["title"], "status": L.TRAINING_STATUSES[f["status"]], "left": f["left"], "url": to("training", f["code"])}
                          for f in d["trainings"] if f["status"] != "done"][:10],
            "risks_to_act_on": [{"code": r["code"], "title": r.get("title") or r.get("failure_mode"), "control": L.CONTROL[r["control"]], "action": r["action"],
                                 "owner": r["owner_name"], "due": r["due_date"], "late": r["late"], "url": to(page, r["code"])}
                                for page in ("risks", "fmea") for r in d[page] if r["high"] and r["control"] != "passed"][:12],
            "actions": actions[:40],
            "pilots": [{"code": p["code"], "name": p["name"], "kind": L.PILOT_KINDS[p["kind"]], "mode": L.PILOT_MODES[p["mode_now"]], "stage": L.STAGES[p["stage"]],
                        "decision": L.DECISIONS[p["decision"]] if p["decision"] else "", "url": to("pilots", p["code"])} for p in d["pilots"][:10]]}
