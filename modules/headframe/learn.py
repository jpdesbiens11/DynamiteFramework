"""« Formation » (0.2.0, D-F-018, JP: « aider les gens à se former »): who must learn what for a step to change, and the lesson itself.

A training of Forge says who, how, when and for which step; its content and its test are a topic of Training that belongs to the
Space (so it travels with the backup and with « Copier un Space »). A person adds it to their own plan and passes the test there;
Forge shows how many people passed, never who: a plan is between a person and their manager.
"""
from core import audit, db, permissions
from core.errors import ApiError

from . import api, crud  # api: loaded by name only, it reads the model that calls attach()
from .tables import T

FEW = 3  # below, « 1 person passed » would point at somebody: the count is hidden, whoever started; nobody at all points at no one


def attach(conn, pid, data):
    """Adds to each training {topic: {id, code, title, questions, passed, started} | None, cost}."""
    from modules.training import quiz
    topics = {r["id"]: dict(r) for r in conn.execute(
        "SELECT t.id, t.code, t.title, t.content, t.reference, t.quiz_md, (SELECT COUNT(DISTINCT i.user_id) FROM training_items i WHERE i.topic_id = t.id) AS started, "
        "(SELECT COUNT(DISTINCT i.user_id) FROM training_items i WHERE i.topic_id = t.id AND i.quiz_passed = 1) AS passed "
        "FROM training_topics t WHERE t.project_id = ? AND t.active = 1", (pid,))}
    rate = data["settings"]["hourly_rate"]
    for f in data["trainings"]:
        t = topics.get(f["topic_id"])
        f["topic"] = None
        if t:
            parsed, problems = quiz.parse(t["quiz_md"]) if t["quiz_md"].strip() else ({"questions": []}, [])
            f["topic"] = {"id": t["id"], "code": t["code"], "title": t["title"], "content": t["content"], "reference": t["reference"], "quiz_md": t["quiz_md"],
                          "questions": 0 if problems else len(parsed["questions"]), "started": t["started"] if t["started"] >= FEW else None,
                          "passed": t["passed"] if t["started"] >= FEW and not 0 < t["passed"] < FEW else None}
        f["hours_total"] = round(f["people"] * f["hours"], 1) if f["people"] is not None and f["hours"] is not None else None
        f["cost"] = round(f["hours_total"] * rate, 2) if f["hours_total"] is not None and rate is not None else None
        trained = 0 if f["trained"] is None and f["status"] == "planned" else f["trained"]  # not begun: every place is still to fill; begun and not counted: unknown
        f["left"] = max(0, f["people"] - trained) if f["people"] is not None and trained is not None else None


def without_answers(ctx, pid, data):
    """The test of a lesson holds its answers: only who may write the lesson reads it, as in Training. The others know it exists."""
    if permissions.project_role(ctx.conn, ctx.user, pid) in (None, "reader"):
        for f in data["trainings"]:
            if f["topic"]:
                f["topic"]["quiz_md"] = ""
    return data


def topic_code(training):
    return "F-{}".format(training["number"])


def save_topic(ctx, pid, training, values):
    """Writes the lesson of a training: creates its topic the first time. values: {content, reference, quiz_md}."""
    from modules.training import plan
    clean = plan._topic_values(ctx.conn, dict(values, title=training["title"], code=topic_code(training)))
    now, topic = db.utc_now(), None
    if training["topic_id"]:
        topic = ctx.conn.execute("SELECT id FROM training_topics WHERE id = ? AND project_id = ?", (training["topic_id"], pid)).fetchone()
    clean["updated_at"] = now
    if topic:
        clean = {k: v for k, v in clean.items() if k in values or k in ("title", "code", "updated_at")}
        ctx.conn.execute("UPDATE training_topics SET {} WHERE id = ?".format(", ".join(k + " = ?" for k in clean)), list(clean.values()) + [topic["id"]])
        topic_id = topic["id"]
    else:
        clean.update(project_id=pid, created_at=now, position=1 + ctx.conn.execute("SELECT COALESCE(MAX(position), 0) FROM training_topics").fetchone()[0],
                     ref_label=clean.get("ref_label") or ("Référence" if clean.get("reference") else ""))
        topic_id = ctx.conn.execute("INSERT INTO training_topics ({}) VALUES ({})".format(", ".join(clean), ", ".join("?" * len(clean))),
                                    list(clean.values())).lastrowid
        ctx.conn.execute("UPDATE headframe_trainings SET topic_id = ? WHERE id = ?", (topic_id, training["id"]))
    audit.log_action(ctx.conn, ctx.user["id"], "headframe_trainings_topic", "headframe_trainings", training["id"],
                     {"code": crud.code("trainings", training["number"]), "topic": topic_id, "fields": sorted(values)}, ctx.ip)
    return topic_id


def lesson(conn, training_id):
    """{content, reference, quiz_md} as Training keeps them; {} when nothing is written yet."""
    row = conn.execute("SELECT t.content, t.reference, t.quiz_md FROM training_topics t JOIN headframe_trainings f ON f.topic_id = t.id "
                       "AND f.project_id = t.project_id WHERE f.id = ?", (training_id,)).fetchone()
    return dict(row) if row else {}


def api_topic(ctx):
    """POST /trainings/<id>/topic {content, reference, quiz_md}: the lesson, kept in Training. One part can be emptied, not the whole lesson."""
    pid = crud.access(ctx, "editor")
    training = api.item_of(ctx, pid, T["trainings"])
    values = {k: ctx.body[k] for k in ("content", "reference", "quiz_md") if k in ctx.body}
    kept = lesson(ctx.conn, training["id"])
    if not any(str(v or "").strip() for v in dict(kept, **values).values()):
        raise ApiError(400, "La leçon n'aurait plus rien. Correctif : gardez un contenu, un lien ou un test." if any(kept.values()) else
                       "Rien à enregistrer. Correctif : écrivez le contenu, un lien ou un test.")
    return api.answer(ctx, pid, topic=save_topic(ctx, pid, training, values))


def api_plan(ctx):
    """POST /trainings/<id>/plan: the reader adds the lesson to their OWN training plan of the year."""
    from modules.training import plan
    pid = crud.access(ctx)
    training = api.item_of(ctx, pid, T["trainings"])
    if not training["topic_id"]:
        raise ApiError(409, "{} n'a pas encore de contenu. Correctif : écrivez-le d'abord.".format(crud.code("trainings", training["number"])))
    ctx.params, ctx.body = {"uid": str(ctx.user["id"])}, {"topic_id": training["topic_id"]}
    return plan.api_add(ctx)

