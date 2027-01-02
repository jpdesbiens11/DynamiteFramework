"""Nobody saves while the whole database is replaced (« Revenir à ce point »).

Without it, a page saved between the safety point and the end of the return was answered « 200 », then existed nowhere. The router opens
every request with `request(method)`; the return runs inside `alone()`: it waits for the writes already started, refuses the new ones with
a message, and makes the reads wait for the returned site.
"""
import contextlib
import threading

from .errors import ApiError

BUSY = "Retour de tout le site à un point en cours : rien n'a été enregistré. Correctif : reconnectez-vous dans un instant, puis recommencez."
WAIT = 30  # seconds: the longest a return waits for a write already started, and a read for the return
_turn = threading.Condition()
_state = {"writes": 0, "closed": False}


@contextlib.contextmanager
def request(method):
    write = method != "GET"
    with _turn:
        if write and _state["closed"] or not _turn.wait_for(lambda: not _state["closed"], WAIT):
            raise ApiError(503, BUSY)
        _state["writes"] += write
    try:
        yield
    finally:
        with _turn:
            _state["writes"] -= write
            _turn.notify_all()


@contextlib.contextmanager
def alone():
    """Around the replacement, called by a request that is itself a write."""
    with _turn:
        if _state["closed"]:
            raise ApiError(503, BUSY)
        _state["closed"] = True
    try:
        with _turn:
            if not _turn.wait_for(lambda: _state["writes"] <= 1, WAIT):
                raise ApiError(503, "Un enregistrement est encore en cours depuis {} secondes : rien n'a été changé. Correctif : attendez la fin de "
                                    "l'import ou du dépôt de fichier en cours, puis recommencez.".format(WAIT))
        yield
    finally:
        with _turn:
            _state["closed"] = False
            _turn.notify_all()
