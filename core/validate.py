"""Small helpers to validate JSON request bodies and URL parameters."""
import json
import math
import re

from .errors import ApiError

MAX_INT = 2 ** 63 - 1  # what the database can hold
HALF = re.compile("[\ud800-\udfff]")


def json_value(text, number=None):
    """The value of a JSON text that came from outside; ValueError when it is not JSON. What reads but cannot be kept or sent back is
    refused here: nesting without end, and half a character (« \\ud83d » alone, left by a text cut in the middle of an emoji).
    `number` reads a decimal, NaN or 1e999; without it they pass, for the one who reads line by line to refuse that line."""
    try:
        data = json.loads(text, parse_float=number, parse_constant=number)
    except RecursionError:
        raise ApiError(400, "JSON illisible : des listes ou des objets imbriqués sans fin. Correctif : gardez quelques niveaux seulement.")
    todo = [("", data)] if "\\ud" in text.lower() else []
    while todo:
        where, value = todo.pop()
        if isinstance(value, dict):
            todo += [(k, k) for k in value] + [("{}.{}".format(where, k) if where else k, v) for k, v in value.items()]
        elif isinstance(value, list):
            todo += [("{}[{}]".format(where, n), v) for n, v in enumerate(value)]
        elif isinstance(value, str) and HALF.search(value):
            raise ApiError(400, "{} « {} » : un caractère est coupé en deux. Correctif : tapez-le de nouveau, ou retirez-le.".format(
                HALF.sub("?", where)[:120] or "Texte", HALF.sub("?", value)[:60]))
    return data


def json_object(text, wanted=lambda data: True):
    """The JSON object in the answer of an assistant: the last ``` block that holds one, else the text itself. Read from its first brace to
    the one that closes it, so a ``` block written inside one of its texts does not cut it. None when there is none."""
    starts = [(m.start(1), m.end(1)) for m in re.finditer(r"```(?:json)?[ \t]*\n(.*?)```", text, re.S)]
    for start, end in list(reversed(starts)) + [(0, len(text))]:
        at = text.find("{", start, end)
        if at < 0:
            continue
        try:
            end = json.JSONDecoder().raw_decode(text, at)[1]
        except RecursionError:
            end = len(text)  # said by json_value
        except ValueError:
            continue
        data = json_value(text[at:end])
        if isinstance(data, dict) and wanted(data):
            return data
    return None


def finite(text):
    """A number of a JSON body. Python reads NaN, Infinity and 1e999, but no browser can read them back: refused at the door."""
    value = float(text)
    if not math.isfinite(value):
        raise ApiError(400, "JSON invalide : {} n'est pas un nombre. Correctif : envoyez un nombre, ou null si la valeur est inconnue.".format(text[:40]))
    return value


def text(body, name, max_len, required=True):
    """Return a stripped string field, enforcing presence and length."""
    value = body.get(name, "")
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ApiError(400, "Champ invalide : {}. Correctif : un texte.".format(name))
    value = value.strip()
    if required and not value:
        raise ApiError(400, "Champ requis : {}. Correctif : remplissez-le.".format(name))
    if len(value) > max_len:
        raise ApiError(400, "Champ trop long : {} (maximum {} caractères). Correctif : raccourcissez-le.".format(name, max_len))
    return value


def boolean(body, name, default=None):
    """Return a JSON boolean field; `default` is used when it is absent."""
    if name not in body:
        if default is None:
            raise ApiError(400, "Champ requis : {}. Correctif : remplissez-le.".format(name))
        return default
    value = body[name]
    if not isinstance(value, bool):
        raise ApiError(400, "Champ invalide : {} = « {} ». Correctif : true ou false.".format(name, str(value)[:40]))
    return value


def known(value, options):
    """True for a text that is one of `options`; a list or an object in its place is refused like any other value, not an error."""
    return isinstance(value, str) and value in options


def number(body, name):
    """The whole number of a field (an identifier), 0 when it is absent."""
    value = body.get(name) or 0
    if isinstance(value, str) and value.strip().isascii() and value.strip().isdigit():
        value = int(value.strip()[:19])
    if isinstance(value, bool) or not isinstance(value, int) or abs(value) > MAX_INT:
        raise ApiError(400, "Champ invalide : {} = « {} ». Correctif : un nombre entier.".format(name, str(value)[:40]))
    return value


def choice(body, name, options):
    """Return a string field that must be one of `options`."""
    value = body.get(name)
    if not known(value, options):
        raise ApiError(400, "Valeur « {} » invalide pour {}. Correctif : {}.".format(str(value)[:60], name, ", ".join(options)))
    return value


def int_param(params, name):
    """Return an integer captured from the URL pattern."""
    try:
        value = int(params[name])
    except (KeyError, TypeError, ValueError):
        raise ApiError(400, "Paramètre invalide : {}. Correctif : rechargez la page.".format(name))
    if abs(value) > MAX_INT:
        raise ApiError(404, "Numéro « {}… » introuvable : aucun élément n'en a un si grand. Correctif : rechargez la page.".format(str(value)[:20]))
    return value
