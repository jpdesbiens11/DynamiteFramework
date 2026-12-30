"""« Stratégie » (0.2.0, D-F-020): the slides for the management (deck.py) and their PowerPoint file (pptx.py).

The interface is written in French and translated on screen by its dictionary (static/js/tools/i18n_dom.js). For a file in English the
screen sends back the words it shows, {French: English}: the file then says exactly what the screen says, and the numbers still come from
the server.
"""
import re

from core import db
from core.errors import ApiError
from core.files import RawFile

from . import crud, deck, model, pptx

WORDS, LENGTH = 2000, 2000  # sentences the screen may send, and their length


def _lang(value):
    return "en" if value == "en" else "fr"


def api_deck(ctx):
    """GET /strategy?lang=fr|en -> {slides, missing, own: the words the file adds, for the screen to translate them with the others}"""
    pid = crud.access(ctx)
    return dict(deck.build(model.build(ctx.conn, pid), _lang(ctx.query.get("lang"))), own=list(pptx.OWN.values()))


def _words(value):
    if value in (None, ""):
        return {}
    if not isinstance(value, dict) or len(value) > WORDS or any(not isinstance(v, str) or len(k) + len(v) > 2 * LENGTH for k, v in value.items()):
        raise ApiError(400, "Traductions illisibles. Correctif : rechargez la page, puis exportez de nouveau.")
    return value


def api_pptx(ctx):
    """POST /strategy.pptx {lang, words} -> the file"""
    pid = crud.access(ctx)
    data = model.build(ctx.conn, pid)
    words = _words(ctx.body.get("words"))
    slides = deck.build(data, _lang(ctx.body.get("lang")))["slides"]
    key = ctx.conn.execute("SELECT key FROM projects WHERE id = ?", (pid,)).fetchone()["key"]
    title = words.get(slides[0]["title"], slides[0]["title"])
    return RawFile(pptx.build(slides, words, title, re.sub(r"\.\d+", "", db.utc_now()).replace("+00:00", "Z")), "{}_{}.pptx".format(key, "Strategy" if ctx.body.get("lang") == "en" else "Strategie"),
                   "application/vnd.openxmlformats-officedocument.presentationml.presentation")
