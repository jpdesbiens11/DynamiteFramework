"""What a Space's backup carries that belongs to a PERSON: hours in their week, lessons in their training plan (DAT-2).

A Space brought back beside the original must not add them to the same week or plan a second time. They are left out when the
originals are still here -- under their own number, or already brought back by an earlier restore -- and counted in « skipped »;
when the original is gone, they come back with the Space."""

# table -> SQL finding the row, by its number on this site, or by what it says
HERE = {
    "timesheet_entries": "SELECT 1 FROM timesheet_entries WHERE (id = :id AND created_at = :created_at) OR (week_id = :week_id "
                         "AND work_date = :work_date AND task_key = :task_key AND hours = :hours AND description = :description "
                         "AND created_at = :created_at)",
    "training_items": "SELECT 1 FROM training_items i JOIN training_topics t ON t.id = i.topic_id WHERE (i.id = :id AND i.created_at = "
                      ":created_at) OR (i.user_id = :user_id AND i.year = :year AND i.created_at = :created_at AND t.title = :title)",
}


def still_here(conn, tables):
    """{table: {numbers (in the backup) of the rows whose original is on this site}}, read before anything is written."""
    titles = {t["id"]: t.get("title", "") for t in tables.get("training_topics", [])}
    out = {}
    for table, sql in HERE.items():
        out[table] = {row.get("id") for row in tables.get(table, [])
                      if conn.execute(sql, _values(row, titles)).fetchone()}
    return out


def _values(row, titles):
    """Every name the two queries use, None when an older backup does not have it."""
    names = ("id", "created_at", "week_id", "work_date", "task_key", "hours", "description", "user_id", "year")
    return dict({n: row.get(n) for n in names}, title=titles.get(row.get("topic_id"), ""))
