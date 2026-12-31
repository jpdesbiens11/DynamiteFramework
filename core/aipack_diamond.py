"""« Paquet IA » of a Space (0.4.0, D-F-032): Diamond's sections, carried by the package beside those of Headframe.

Each of the two modules has its own « ↔ IA » (modules/headframe/rt.py and modules/diamond/rt.py: one engine, two sets of pages). The
package runs on Headframe's. A section of Diamond joins it as a copy: its paths are Diamond's routes, and its functions receive the
trip as Diamond knows it (Inside), where « /functions » is a route of Diamond and « risks » are the project risks of Diamond -- the
package calls them « project_risks », since « risks » are Headframe's there. Diamond's own files do not know about it.
"""
from modules.diamond import rt as diamond
from modules.diamond import rt_dup
from modules.headframe.rt import Field, Section

RENAMED = {"risks": "project_risks"}  # {key in Diamond: key in the package}
AFTER = 100  # Diamond's sections come after Headframe's (9 to 22) and before the pages (900)
BASE = "/api/diamond/p/{}"


def name(key):
    return RENAMED.get(key, key)


class Inside(diamond.RoundTrip):
    """The trip of the package as a section of Diamond sees it: Diamond's routes and Diamond's keys, the package's own records."""

    def __init__(self, trip):
        self.trip, self.ctx, self.pid, self.temp, self.sections = trip, trip.ctx, trip.pid, trip.temp, trip.sections

    def records(self, key):
        return self.trip.records(name(key))

    def codes(self, key):
        return self.trip.codes(name(key))

    def code_of(self, key, item_id):
        return self.trip.code_of(name(key), item_id)

    def forget(self, key):
        self.trip.forget(name(key))


def _inside(trip):
    if "_diamond" not in trip.temp:
        trip.temp["_diamond"] = Inside(trip)
    return trip.temp["_diamond"]


def _fn(fn):
    """A function of a section, given the trip as Diamond knows it."""
    return fn and (lambda trip, *args: fn(_inside(trip), *args))


def _check(fn):
    def check(trip, value, temps):
        return fn(_inside(trip), value, dict(temps, **{k: temps.get(v, set()) for k, v in RENAMED.items()}))
    return fn and check


def _write(way, pid):
    return _fn(way) if callable(way) else way and BASE.format(pid) + way


def _field(f):
    return Field(f.key, src=f.src, api=f.api, kind=f.kind, ref=name(f.ref), values=f.values, ro=f.ro, setter=_fn(f.setter), note=f.note,
                 out=_fn(f.out), check=_check(f.check), to_api=_fn(f.to_api), create_only=f.create_only)


def _copy(s, pid):
    out = Section(name(s.key), s.label, s.pages, [_field(f) for f in s.fields], _fn(s.items), s.code, s.table,
                  create=_write(s.create, pid), update=_write(s.update, pid), remove=_write(s.remove, pid), removes=s.removes,
                  prefix=s.prefix, guide=s.guide, new_id=_fn(s.new_id), create_body=_fn(s.create_body), order=AFTER + s.order,
                  removable=s.removable, listed=s.listed, writes=s.writes, named=s.named)
    out.module = "diamond"
    out.dup = (rt_dup.DUP.get(s.key, ()), rt_dup.WORDS)
    return out


def sections(pid):
    return [_copy(s, pid) for s in diamond.registry().values()]
