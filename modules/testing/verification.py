"""Verification status of tests and Goldmine requirements, from the results of the test plans (0.60.91, D-O-097).

A test's **verdict** comes from the latest result on each prototype (a later plan, by its number, replaces an earlier one for the same
prototype, even when a note or an evidence was added to the earlier one since): Failed if any prototype failed, else Passed with derogation if any needed one, else Passed if at least one
passed, else Not run (abandoned results do not verify anything). A requirement's verdict combines the verdicts of the
tests it cites in « Test Procedure »: Failed, Verified, Verified with derogation, Partially verified or Not run.
Plans that were cancelled, or brought back to Draft (their page shows no result then), are ignored. A verdict says what somebody
recorded; `no_evidence` says that no file supports it yet (only closing the plan requires one). Since 0.2.0 (D-F-019) a concluded measure (measures.py: before / after, run by run) is a result
of its test too: the « prototype » is then what was measured.
"""
from . import bundles, catalog, measures, tests_api

TEST_LABELS = {"passed": "Passed", "derogation": "Passed with derogation", "failed": "Failed", "not_run": "Not run"}
REQ_LABELS = {"verified": "Verified", "derogation": "Verified with derogation", "failed": "Failed",
              "partial": "Partially verified", "not_run": "Not run"}
SET_ASIDE = ("Rejected", "Obsolete")  # 0.60.99 (D-O-106): a rejected or replaced requirement has nothing left to verify


def executions(conn, pid, test_id=None):
    """Every recorded result of the Space's plans (oldest first), optionally for one test."""
    sql = ("SELECT r.test_id, r.result, r.note, r.criterion, r.evidence, r.updated_at AS at, b.proto, b.serial, p.id AS plan_rank, p.code AS plan, p.status AS plan_status "
           "FROM testing_results r JOIN testing_bundles b ON b.id = r.bundle_id JOIN testing_plans p ON p.id = b.plan_id "
           "WHERE p.project_id = ? AND p.status NOT IN ('cancelled', 'draft') AND r.result != ''")
    args = [pid]
    if test_id:
        sql += " AND r.test_id = ?"
        args.append(test_id)
    today = bundles.criteria(conn, pid)
    filed = {e["id"] for e in conn.execute("SELECT e.id FROM testing_evidence e JOIN testing_plans p ON p.id = e.plan_id WHERE p.project_id = ?", (pid,))}
    plans = [dict(r, result_label=bundles.RESULTS[r["result"]], evidence=None, no_evidence=bundles.unsupported(r, filed),
                  **bundles.judged(r["criterion"], today.get(r["test_id"]))) for r in conn.execute(sql + " ORDER BY r.updated_at, r.id", args)]
    return in_order(plans + measures.executions(conn, pid, bundles.RESULTS, test_id))


def _key(r):
    return r["test_id"], r["proto"].lower()


def in_order(rows):
    """Oldest first. `at` is the last change of a result, a note included: for the same test and prototype, a result never comes
    after the one of a later plan, whatever was touched since. A concluded measure (no plan_rank) stays at its date."""
    before, placed = {}, []
    for r in sorted(rows, key=lambda r: (r.get("plan_rank", 0), r["at"]), reverse=True):
        at = r["at"]
        if r.get("plan_rank"):
            at = before[_key(r)] = min(at, before.get(_key(r), at))
        placed.append((at, r.get("plan_rank", 0), r))
    return [r for _at, _rank, r in sorted(placed, key=lambda x: x[:2])]


def latest(rows):
    """{(test_id, prototype): the row that decides for it}: the last of executions(), which are in order."""
    out = {}
    for r in rows:  # oldest first: a later row replaces the earlier one for the same prototype
        key = _key(r)
        if r["result"] != "abandoned" or key not in out:  # a test given up proves nothing, and erases nothing
            out[key] = r
    return out


def verdicts(rows):
    """{test_id: verdict} from executions(): the latest result per prototype, then the worst of them."""
    by_test = {}
    for (test_id, _proto), r in latest(rows).items():
        by_test.setdefault(test_id, set()).add(r["result"])
    out = {}
    for test_id, seen in by_test.items():
        out[test_id] = ("failed" if "failed" in seen else "derogation" if "derogation" in seen
                        else "passed" if "passed" in seen else "not_run")
    return out


def requirement_verdict(tests):
    seen = [v for _t, v in tests]
    if "failed" in seen:
        return "failed"
    if all(v == "not_run" for v in seen):
        return "not_run"
    if "not_run" in seen:
        return "partial"
    return "derogation" if "derogation" in seen else "verified"


def api_verification(ctx):
    """GET /api/testing/verification?space=KEY: one line per requirement that cites tests."""
    pid, key = tests_api.space(ctx)
    runs = executions(ctx.conn, pid)
    by_test = verdicts(runs)
    deciding = latest(runs).items()
    changed = {test_id for (test_id, _proto), r in deciding if r.get("criterion_changed")}
    bare = {test_id for (test_id, _proto), r in deciding if r.get("no_evidence")}
    linked = tests_api._visible_requirements(ctx.conn, ctx.user, pid, own=True)  # judged with the results of this Space
    reqs = {}
    for test_id, items in linked.items():
        for item in items:
            if item["status"] in SET_ASIDE:
                continue
            reqs.setdefault(item["key"], dict(item, tests=[]))["tests"].append((test_id, by_test.get(test_id, "not_run")))
    rows = []
    for r in sorted(reqs.values(), key=lambda x: (x["key"].split("-")[0], int(x["key"].rsplit("-", 1)[1]))):
        r["tests"].sort()
        verdict = requirement_verdict(r["tests"])
        rows.append(dict(r, tests=[{"test_id": t, "verdict": v, "criterion_changed": t in changed, "no_evidence": t in bare} for t, v in r["tests"]], verdict=verdict, verdict_label=REQ_LABELS[verdict]))
    counts = {k: sum(1 for r in rows if r["verdict"] == k) for k in REQ_LABELS}
    return {"space": key, "requirements": rows, "counts": counts, "labels": REQ_LABELS, "test_labels": TEST_LABELS}
