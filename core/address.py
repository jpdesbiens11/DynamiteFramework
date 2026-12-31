"""The word a reader sees for a module, when it is not its key (0.5.0, D-F-034).

Forge was called Headframe until 0.4.0. Its key stays « headframe »: tables, files, routes, rights, preferences, backups and packages
already sent keep working. What a person reads and shares changes: the address #/forge/KEY/…, and [[forge:R-3]] in a text. The words
written before still work: #/headframe/KEY/… opens the same page, [[headframe:R-3]] names the same risk.
The browser holds the same table (static/js/api.js); tests/test_forge_name.py compares them."""

ADDRESS = {"headframe": "forge"}
FORMER = {"Forge": "Headframe"}  # the name a reader sees now -> the one of 0.1.0 to 0.4.0
_KEY = {word: key for key, word in ADDRESS.items()}


def address_of(key):
    """« headframe » -> « forge »; every other module is its own address."""
    return ADDRESS.get(key, key)


def key_of(word):
    """« forge » -> « headframe »; the key itself, and every other word, as they are."""
    return _KEY.get(word, word)


def former(text):
    """The same text as it was written before 0.5.0: this is how a default text stored by an earlier version is told from a text that a
    person changed -- the first one takes the new name, the second one is left alone (tour.py, module_docs_pages.py, training/catalog.py)."""
    for name, old in FORMER.items():
        text = text.replace(name, old)
    for key, word in ADDRESS.items():
        text = text.replace("#/" + word, "#/" + key).replace("#/help/" + word, "#/help/" + key)
    return text
