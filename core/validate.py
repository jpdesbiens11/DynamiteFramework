"""Small helpers to validate JSON request bodies and URL parameters."""
import math

from .errors import ApiError

MAX_INT = 2 ** 63 - 1  # what the database can hold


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
        raise ApiError(400, "Champ invalide : {}.".format(name))
    value = value.strip()
    if required and not value:
        raise ApiError(400, "Champ requis : {}.".format(name))
    if len(value) > max_len:
        raise ApiError(400, "Champ trop long : {} (maximum {} caractères).".format(name, max_len))
    return value


def boolean(body, name, default=None):
    """Return a JSON boolean field; `default` is used when it is absent."""
    if name not in body:
        if default is None:
            raise ApiError(400, "Champ requis : {}.".format(name))
        return default
    value = body[name]
    if not isinstance(value, bool):
        raise ApiError(400, "Champ invalide : {} (vrai/faux attendu).".format(name))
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
        raise ApiError(400, "Valeur invalide pour {}.".format(name))
    return value


def int_param(params, name):
    """Return an integer captured from the URL pattern."""
    try:
        value = int(params[name])
    except (KeyError, TypeError, ValueError):
        raise ApiError(400, "Paramètre invalide : {}.".format(name))
    if abs(value) > MAX_INT:
        raise ApiError(404, "Numéro « {}… » introuvable : aucun élément n'en a un si grand. Correctif : rechargez la page.".format(str(value)[:20]))
    return value
