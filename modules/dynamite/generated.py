"""Is a page still the one the software wrote? Only such a page is rewritten (or removed) by a later start-up; a page somebody
completed is his, whatever he typed -- or did not type -- as its version note."""

FIRST = ("Création", "Modèle de base du projet")  # the note of a page just created, never of a later version


def untouched(conn, page_id, author_id, note, also=()):
    """True when the start-up account created the page and every later version is a refresh by the software: its note starts with
    `note` (or is one of `also`, the notes of an older catalogue). That account is a real administrator: an empty note is his."""
    for v in conn.execute("SELECT version, author_id, note FROM dynamite_versions WHERE page_id = ?", (page_id,)):
        said = v["note"] or ""
        if v["author_id"] != author_id or not (said.startswith(note) or said in also or (v["version"] == 1 and said in FIRST)):
            return False
    return True
