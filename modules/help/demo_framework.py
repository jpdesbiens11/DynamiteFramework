"""Fills Forge of the DEMO Space with the fictitious simulation team of demo_framework_data.py (then demo_framework_ai.py, demo_framework_tracks.py
and demo_framework_ideas.py; Diamond with demo_framework_diamond.py; the two linked by demo_framework_branches.py; its challenges with demo_framework_challenges.py;
the test bench of the AI models with demo_framework_bench.py), once, through the routes of the
screens (LocalApi): every rule is checked and every write journalled, as for a person."""
import copy
import datetime as dt

from core import db

from . import demo_framework_ai, demo_framework_bench, demo_framework_branches, demo_framework_challenges, demo_framework_data as D, demo_framework_diamond, demo_framework_ideas, demo_framework_tracks
from .local_api import LocalApi

SETTING = "demo_framework"
SETTING_AI = "demo_framework_ai"  # 0.2.0: the second part, added to a DEMO of 0.1.0 as well
SETTING_TRACKS = "demo_framework_tracks"  # 0.3.0: the third part, the same way
SETTING_IDEAS = "demo_framework_ideas"  # 0.5.0: what each proof of concept should bring
SETTING_DIAMOND = "demo_framework_diamond"  # 0.5.0: the same team seen in Diamond, by its functions
SETTING_BRANCHES = "demo_framework_branches"  # 0.6.0: Diamond and Forge linked, and two more kinds of work
SETTING_CHALLENGES = "demo_framework_challenges"  # 0.6.0: why this team renovates at all
SETTING_BENCH = "demo_framework_bench"  # 0.8.0: the test bench, with invented models


def ensure(ctx):
    from .headlamp import project_id
    pid = project_id(ctx.conn)
    if pid is None:
        return False
    parts = ((SETTING, fill), (SETTING_AI, demo_framework_ai.fill), (SETTING_TRACKS, demo_framework_tracks.fill), (SETTING_IDEAS, demo_framework_ideas.fill),
             (SETTING_DIAMOND, demo_framework_diamond.fill), (SETTING_BRANCHES, demo_framework_branches.fill), (SETTING_CHALLENGES, demo_framework_challenges.fill),
             (SETTING_BENCH, demo_framework_bench.fill))
    done = {r["key"] for r in ctx.conn.execute("SELECT key FROM app_settings WHERE key IN ({})".format(", ".join("?" * len(parts))), tuple(key for key, _part in parts))}
    if len(done) == len(parts):
        return False
    if SETTING not in done and ctx.conn.execute("SELECT 1 FROM headframe_processes WHERE project_id = ?", (pid,)).fetchone():
        return False  # a team already works there
    child = copy.copy(ctx)
    child.internal = True  # nobody reads the model after each write
    api = LocalApi(child)
    for key, part in parts:
        if key not in done:
            part(api, pid)
            ctx.conn.execute("INSERT INTO app_settings (key, value, updated_at) VALUES (?, '1', ?)", (key, db.utc_now()))
    return True


def _day(ago):
    return (dt.date.today() - dt.timedelta(days=ago)).isoformat()


def fill(api, pid):
    base = "/api/headframe/p/{}".format(pid)

    def new(table, body):
        return api.post("{}/{}".format(base, table), {k: v for k, v in body.items() if v is not None})["created"]

    api.put(base + "/settings", D.SETTINGS)
    tools = {}
    for key, name, kind, vendor, use, annual, setup, autonomy, connection, rule, status in D.TOOLS:
        tools[key] = new("tools", {"name": name, "kind": kind, "vendor": vendor, "use": use, "annual_cost": annual, "setup_cost": setup,
                                   "autonomy": autonomy, "connection": connection, "data_rule": rule, "status": status})
    steps, acts = {}, {}
    for _key, process, its_steps in D.PROCESSES:
        process_id = new("processes", process)
        for key, step, activities in its_steps:
            steps[key] = new("steps", dict(step, process_id=process_id))
            for name, who, with_what, hours, who_next, with_next, hours_next, checkpoint, measured in activities:
                acts[name] = new("activities", {
                    "step_id": steps[key], "name": name, "actor_before": who, "tools_before": [tools[t] for t in with_what], "hours_before": hours,
                    "actor_after": who_next, "tools_after": [tools[t] for t in with_next], "hours_after": hours_next, "checkpoint": checkpoint,
                    "hours_measured": measured})
    pilots = {}
    for key, pilot, criteria in D.PILOTS:
        body = dict(pilot, step_id=steps[pilot["step"]], start_date=_day(45), end_date=_day(-45))
        body.pop("step")
        pilots[key] = new("pilots", body)
        for name, unit, direction, baseline, target, measured in criteria:
            new("criteria", {"pilot_id": pilots[key], "name": name, "unit": unit, "direction": direction, "baseline": baseline, "target": target,
                             "measured": measured})
    for body, step, pilot in D.GAINS:
        new("gains", dict(body, step_id=steps[step] if step else None, pilot_id=pilots[pilot] if pilot else None))
    for audience, ago, phase, score, responses, comment, pilot in D.PULSES:
        new("pulses", {"audience": audience, "date": _day(ago), "phase": phase, "score": score, "responses": responses, "comment": comment,
                       "pilot_id": pilots[pilot] if pilot else None})
    for body, step, tests in D.RISKS:
        risk = new("risks", dict(body, step_id=steps[step] if step else None))
        api.put("{}/risks/{}/tests".format(base, risk), {"tests": tests})
    for activity, body, tests in D.FMEA:
        row = new("fmea", dict(body, activity_id=acts[activity]))
        api.put("{}/fmea/{}/tests".format(base, row), {"tests": tests})
    for _key, wave, its_steps, status in D.WAVES:
        wave_id = new("waves", dict(wave, start_date=_day(40), end_date=_day(-50)) if status == "active" else wave)
        for step in its_steps:
            api.put("{}/steps/{}/wave".format(base, steps[step]), {"wave_id": wave_id})
        if status != "planned":
            api.put("{}/waves/{}/status".format(base, wave_id), {"status": status})
    _tests(api)


def _tests(api):
    """One Test Plan with some of its results: the state of the risks is read there."""
    title, tests, proto, results = D.PLAN
    code = api.call("POST", "/api/testing/plans", {"title": title, "tests": tests, "location": "LAB",
                                                   "purpose": "Exemple fictif : ce que l'équipe vérifie avant de terminer la vague."}, {"space": "DEMO"})["code"]
    where = "/api/testing/plans/{}".format(code)
    api.call("POST", where + "/status", {"status": "sent"}, {"space": "DEMO"})
    bundle = api.call("POST", where + "/bundles", {"proto": proto, "note": "Exemple fictif"}, {"space": "DEMO"})["id"]
    for test_id, (result, note) in results.items():
        api.call("PUT", "{}/bundles/{}/results/{}".format(where, bundle, test_id), {"result": result, "note": note}, {"space": "DEMO"})
