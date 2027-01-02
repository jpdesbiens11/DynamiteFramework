"""What the server accepts from a connection before it knows who is there: the size of a body, how long a silent client may
stay, and how many connections are open at once.

- A body length is a number from 0 to the limit; anything else is refused before a byte is read.
- A connection that sends nothing (or reads nothing) for TIMEOUT seconds is closed.
- At most MAX_CONNECTIONS are open. When they are all taken, the one that has waited the longest WITHOUT having sent its
  request makes room for the newcomer: silent connections never keep a visitor out, and a request of /api/ being answered is never cut.
"""
import json
import logging
import re
import socket
import sqlite3
import threading
import time
from urllib.parse import urlsplit

from . import validate
from .errors import ApiError

log = logging.getLogger("dynamite_framework.http")

TIMEOUT = 30            # seconds without a byte, in either direction
MAX_CONNECTIONS = 400   # one thread and a few files each; a service has 1024 files when its unit says nothing
CHUNK = 64 * 1024
HALF = ("Texte refusé : il contient la moitié d'un émoji (un caractère coupé en deux). Correctif : retirez ou retapez l'émoji, puis "
        "recommencez.")
WRONG_TYPE = ("Demande refusée : une valeur n'a pas le type attendu (une liste ou un objet à la place d'un texte ou d'un nombre). Correctif : "
              "rechargez la page et recommencez ; si cela revient, le détail est dans le journal du serveur.")
UNEXPECTED = re.compile(r"unhashable type: '(list|dict)'|int\(\) argument must be .*not '(list|dict|NoneType)'|Error binding parameter .*(list|dict|unsupported type)"
                        r"|'(int|float|bool|list|dict)' object (is not iterable|has no attribute '(strip|get|items)')")
TOO_BIG = "Nombre trop grand pour être enregistré. Correctif : 18 chiffres au maximum."


def cannot_hold(exc):
    """What to tell the person whose value the database cannot hold (half an emoji in a pasted file, a number over 64 bits), or None: the
    error is ours."""
    if isinstance(exc, UnicodeEncodeError) and "surrogate" in exc.reason:
        return HALF
    if isinstance(exc, OverflowError) and ("SQLite INTEGER" in str(exc) or "infinity" in str(exc)):
        return TOO_BIG
    return None


def wrong_type(exc):
    """The same when a list or an object came in place of a text or a number, and the route did not look (its trace stays in the log)."""
    return WRONG_TYPE if isinstance(exc, (TypeError, AttributeError, sqlite3.Error)) and UNEXPECTED.search(str(exc)) else None


def address(target):
    """The path asked for; « http://[ » is an address nobody can read."""
    try:
        return urlsplit(target).path
    except ValueError:
        raise ApiError(400, "Adresse « {} » illisible. Correctif : commencez-la par « / ».".format(target[:80]))


def json_object(raw):
    """The JSON object of a request. Half an emoji (\\ud800 alone) is valid JSON, but neither the database nor an answer can hold it."""
    try:
        data = json.loads(raw.decode("utf-8"), parse_float=validate.finite, parse_constant=validate.finite)
        if b"\\u" in raw:
            json.dumps(data, ensure_ascii=False).encode("utf-8")
    except UnicodeEncodeError:
        raise ApiError(400, HALF)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise ApiError(400, "JSON invalide. Correctif : envoyez un objet JSON en UTF-8.")
    if not isinstance(data, dict):
        raise ApiError(400, "Objet JSON attendu. Correctif : { … }, pas une liste ni un texte seul.")
    return data


def length(headers):
    """The announced size of the body, 0 when there is none."""
    raw = (headers.get("Content-Length") or "0").strip()
    if not (raw.isascii() and raw.isdigit()):  # « -1 » would read until the client stops sending
        raise ApiError(400, "En-tête Content-Length « {} » invalide. Correctif : envoyez la taille exacte du contenu, "
                            "en octets.".format(raw[:40]))
    return int(raw[:20])


def read(stream, size):
    """The whole body; a client that stops in the middle gets an answer, not an incomplete file taken as good."""
    try:
        data = stream.read(size) if size else b""
    except TimeoutError:
        raise ApiError(408, "Envoi interrompu : plus rien reçu depuis {} secondes. Correctif : vérifiez la connexion, puis "
                            "recommencez.".format(TIMEOUT))
    if len(data) < size:
        raise ApiError(400, "Envoi incomplet : {} octets reçus sur {}. Correctif : recommencez l'envoi.".format(len(data), size))
    return data


def drain(stream, size):
    """Read and throw away (nothing is kept), so the browser reads our refusal instead of a reset connection."""
    try:
        while size > 0:
            chunk = stream.read(min(CHUNK, size))
            if not chunk:
                break
            size -= len(chunk)
    except OSError:
        pass


def write(stream, data):
    """By pieces: the time limit of a socket covers a whole sendall(), and a big backup on a slow line takes longer."""
    view = memoryview(data)
    for start in range(0, len(view), CHUNK):
        stream.write(view[start:start + CHUNK])


def received(handler):
    """The request is there, and the person may send it: its connection is no longer one that makes room."""
    if getattr(handler, "command", "GET") not in ("GET", "HEAD"):
        handler.server.last_write = time.monotonic()  # 0.7.2: an automatic update waits for a calm moment (core/update_auto.py)
    mark = getattr(handler.server, "request_received", None)
    if mark:
        mark(getattr(handler, "connection", None))


class ConnectionCap:
    """Mixin of a ThreadingHTTPServer."""
    max_connections = MAX_CONNECTIONS
    request_queue_size = 128  # connections waiting to be taken: Python's 5 overflows with three browsers, each late one tries again 1 s later

    def __init__(self, *args, **kwargs):
        self._open = {}  # id(socket) -> [socket, still waiting for its request]; oldest first
        self._open_lock = threading.Lock()
        super().__init__(*args, **kwargs)

    def request_received(self, request):
        with self._open_lock:
            entry = self._open.get(id(request))
            if entry:
                entry[1] = False

    def process_request(self, request, client_address):
        with self._open_lock:
            full, oldest = len(self._open) >= self.max_connections, None
            if full:
                oldest = next((key for key, entry in self._open.items() if entry[1]), None)
                if oldest is not None:
                    self._hang_up(self._open.pop(oldest)[0])
            if not full or oldest is not None:
                self._open[id(request)] = [request, True]
        if full and oldest is None:
            log.warning("Connection refused from %s: %d requests already being answered", client_address[0], self.max_connections)
            self.shutdown_request(request)
            return
        super().process_request(request, client_address)

    def shutdown_request(self, request):
        with self._open_lock:
            entry = self._open.get(id(request))
            if entry and entry[0] is request:
                del self._open[id(request)]
        super().shutdown_request(request)

    @staticmethod
    def _hang_up(request):
        try:
            socket.socket.shutdown(request, socket.SHUT_RDWR)  # not SSLSocket.shutdown: its thread still uses the TLS object
        except OSError:
            pass
