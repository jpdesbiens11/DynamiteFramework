"""What « Anglais du contenu » never hands to a person who cannot open it on screen (AIP-1).

core/space_i18n.py reads every text column of a Space's rows. Some of those rows are not for every reader: a training plan (the
employee's notes, the manager's evaluation), the answers of a test, the ideas of a brainwriting still in its rounds, the
messages of « Mentions », and the process side of Diamond, open to chosen members. tests/test_i18n_private.py lists every table
that was looked at and fails when a new one appears, so that someone decides where it goes."""

NEVER = {"training_items", "training_attempts", "mentions"}            # one person's own
NEVER_COLUMNS = {("training_topics", "quiz_md")}                       # the answers of the tests
PROCESS = {"diamond_lines", "diamond_operations", "diamond_control_points", "diamond_pfmea", "diamond_control_plans",
           "diamond_cp_items", "diamond_measurements", "diamond_process_access"}  # modules/diamond/process.py allowed()


def hidden_row(conn, user, pid):
    """A function (table, row, column) -> True when this person may not read that text."""
    from modules.diamond import process
    from modules.toolbox import ideation_bw
    closed = NEVER if process.allowed(conn, user, pid) else NEVER | PROCESS
    running = {r["id"] for r in conn.execute("SELECT * FROM tools_ideation WHERE project_id = ? AND method = 'brainwriting'", (pid,))
               if ideation_bw.clock(r)["phase"] == "running"}

    def hidden(table, row, column):
        if table in closed or (table, column) in NEVER_COLUMNS:
            return True
        return table == "tools_ideas" and row["session_id"] in running and row["author_id"] != user["id"]
    return hidden
