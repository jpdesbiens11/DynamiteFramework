"""Search hook (D-B-076, D-B-079): the tests of the Test Bases. D-B-097: one base per Space -- a test is found in
the Spaces the search covers (the reference catalogue is the Space TESTING)."""


def search(conn, projects, q):
    hits = []
    if not q.wants("test") or not projects:
        return hits
    marks = ",".join("?" * len(projects))
    for r in conn.execute("SELECT * FROM testing_tests WHERE project_id IN ({})".format(marks), list(projects)):
        key = projects[r["project_id"]]
        body = (r["standard"], r["section"], r["objective"], r["acceptance"], r["means"], r["notes"])
        h = q.hit("test", q.score(r["test_id"], r["title"], body), key, "{} · {}".format(r["test_id"], r["title"]),
                  "#/testing/{}/test/{}".format(key, r["test_id"]), " — ".join(filter(None, (r["standard"], r["section"], r["objective"]))),
                  r["updated_at"], closed=r["status"] == "Obsolete", extra=r["status"])
        if h:
            hits.append(h)
    for r in conn.execute("SELECT * FROM testing_measures WHERE project_id IN ({})".format(marks), list(projects)):  # 0.2.0 (D-F-019)
        key, code = projects[r["project_id"]], "ME-{}".format(r["number"])
        h = q.hit("test", q.score(code, r["title"], (r["conclusion"], r["notes"])), key, "{} · {}".format(code, r["title"]),
                  "#/testing/{}/measures/{}".format(key, code), r["conclusion"], r["updated_at"], extra="Mesure")
        if h:
            hits.append(h)
    for kind, letters in (("case", "CAS"), ("model", "MOD")):  # 0.8.0 (D-F-065): the test bench of the AI models
        for r in conn.execute("SELECT * FROM testing_bench_{}s WHERE project_id IN ({})".format(kind, marks), list(projects)):
            key, code = projects[r["project_id"]], "{}-{}".format(letters, r["number"])
            title, body = (r["title"], (r["adds"], r["prompt"])) if kind == "case" else (r["name"], (r["place"], r["note"]))
            h = q.hit("test", q.score(code, title, body), key, "{} · {}".format(code, title), "#/testing/{}/bench/{}/{}".format(key, kind, r["number"]), body[0], r["updated_at"],
                      closed=bool(r["archived"]), extra="Banc d'essai")
            if h:
                hits.append(h)
    return hits


def change_link(conn, entry, row, key):
    """« Changements » (core lot v0.39, 0.60.120): a test of the Test Base opens on its card."""
    if entry["object_type"] == "testing_measure" and key:
        code = entry["_details"].get("code", "")
        return {"tab": "testing", "code": code, "title": row["title"] if row else "", "href": "#/testing/{}/measures/{}".format(key, code)}
    if entry["object_type"] in ("testing_bench_case", "testing_bench_model") and key:
        code = entry["_details"].get("code", "")
        return {"tab": "testing", "code": code, "title": row["title" if entry["object_type"] == "testing_bench_case" else "name"] if row else "",
                "href": "#/testing/{}/bench/{}/{}".format(key, entry["object_type"][14:], code[4:])}
    if entry["object_type"] != "testing_test" or not row or not key:
        return None
    return {"tab": "testing", "code": row["test_id"], "title": row["title"], "href": "#/testing/{}/test/{}".format(key, row["test_id"])}
