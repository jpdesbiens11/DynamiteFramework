"""What Diamond studied, read for the building site (0.6.0, D-F-037, JP: « commencer à créer des fonctions hybrides ou améliorée Co-Intelligence et ces
nouvelles fonctions deviendrait le travail de formation, modifications et implantation des concepts IA »).

    in Diamond, the work as it is               in Forge, its version in co-intelligence
    a secondary function (a branch)             a process
    a tertiary function                         a step of it
    a technical function                        an activity of the step
    the brick that covers it (CB-n)             a tool or an AI agent
    an open risk, a line of the DFMEA           a risk, a line of the process DFMEA

In the tree of a whole company, a secondary function often only gathers processes (« Aider le client à décider »). Then each tertiary function is a
process, and a technical one is a step of a single activity: everything goes down one level (first). What is at the site already says which of the
two a branch is; before that, the person says it, and the rest of the tree proposes.

A hybrid function drawn in Diamond beside the one it improves (« Hybride · … », improved) is the same work, as it will be: the two share one version,
and its hours count once.

Study reads the two modules once and says what the button would add (plan): the same answer for the preview and for the write (versions.py).
Nothing is written here, and nothing of Diamond ever changes: the link is kept in headframe_functions. The state of a function:

    live    its version is at the site;
    aside   somebody archived that step or that activity, in a process that goes on: it is not made again, unless asked for by name;
    moved   its version is there, but the function changed its place in the tree since: a step can not hold what only a process holds;
    gather  it has none of its own: its tertiary functions are the processes;
    free    it has none, or its whole process was archived: it can start again.
"""
import re

from core.errors import ApiError
from modules.diamond import concepts, dfmea, dfmea_practices, functions, risks

from . import labels as L

ORDER = ("processes", "steps", "activities")  # from the function that is a process, down the tree
COLUMN = {"processes": "process_id", "steps": "step_id", "activities": "activity_id"}  # in headframe_functions
UP = {"activities": ("steps", "step_id"), "steps": ("processes", "process_id")}
READ = ("processes", "steps", "activities", "tools", "risks", "fmea")
# the words of a risk of Diamond (a product or a process) in those of Forge (a change)
CATEGORY = {"technique": "qualite", "delais": "delais", "couts": "couts", "equipe": "humain", "fournisseurs": "fournisseur", "normes": "conformite",
            "marche": "client", "securite": "securite"}
HYBRID = re.compile(r"\W*hybrid(es?)?\b", re.I)  # JP's word; « Hybrider deux maillages » is an ordinary function
# a brick says what it is by its name; an AI is asked for its rule on the data, so it must not pass for a plain software
KINDS = (("agent", r"\bagents?\b"), ("assistant", r"\b(assistants?|copilotes?|copilots?|chatbots?|ia|ai|llm)\b"), ("automation", r"\b(scripts?|automatis\w*)\b"))


def same(text):
    """Two names are the same whatever their capitals and their spaces."""
    return " ".join(str(text or "").split()).casefold()


def kind_of(brick):
    words = same("{} {}".format(brick["name"], brick["initial_name"]))
    return next((kind for kind, pattern in KINDS if re.search(pattern, words)), "software")


def improved(items):
    """{id of a hybrid function: id of the one it improves}: the one drawn just before it, under the same function. items: in the order of the tree."""
    out, last = {}, {}
    for f in items:
        if not HYBRID.match(f["text"]):
            last[f["parent_id"]] = f["id"]
        elif f["parent_id"] in last:
            out[f["id"]] = last[f["parent_id"]]
    return out


class Study:
    def __init__(self, conn, pid):
        items = functions.rows(conn, pid)
        level, tree = functions.levels(items), functions.in_tree(items)
        self.functions = {f["id"]: dict(f, code="F{}".format(f["number"]), level=level[f["id"]], branch=f["id"] in tree and level[f["id"]] in (2, 3, 4)) for f in items}
        self.below = {}
        for f in self.functions.values():
            self.below.setdefault(f["parent_id"], []).append(f)
        self.rows = {key: {r["id"]: dict(r, code="{}-{}".format(L.CODES[key], r["number"])) for r in conn.execute(
            "SELECT * FROM headframe_{} WHERE project_id = ? ORDER BY position, number".format(key), (pid,))} for key in READ}  # the archived ones too
        self.links = {r["function_id"]: dict(r) for r in conn.execute("SELECT * FROM headframe_functions WHERE project_id = ?", (pid,))}
        self.improves = {h: o for h, o in improved(items).items() if self.functions[h]["branch"] and h not in self.links}  # one linked by hand stands alone
        self.bricks = {c["id"]: c for c in concepts.rows(conn, pid) if c["status"] != "dropped"}
        self.on = {fid: c for c in self.bricks.values() for fid in c["function_ids"]}  # one brick for a function at most
        self.risks = risks.rows(conn, pid)
        self.lines = [d for d in dfmea.rows(conn, pid) if d["failure_mode"].strip() and d["failure_mode"] != dfmea_practices.RAS]
        self.tops = [f for f in self.functions.values() if f["branch"] and f["level"] == 2]
        self.chosen, self._first, self._told = {}, {}, {}  # secondary function id -> 2 or 3: what a person says, what follows, what the links say

    # ---------- where a function stands ----------
    def branch(self, fid):
        """The function, or a refusal that says which one to choose."""
        f = self.functions.get(fid)
        if f is None:
            raise ApiError(404, "Fonction introuvable dans ce Space (archivée ?). Correctif : rechargez la page.")
        if not f["branch"]:
            raise ApiError(409, "{} n'est pas une fonction à transformer : {}. Correctif : choisissez une fonction secondaire, tertiaire ou technique de l'arbre.".format(
                f["code"], "c'est la raison d'être de l'ensemble" if f["is_primary"] else "elle est hors de l'arbre"))
        return f

    def work(self, f):
        """The function that holds the version: itself or, for a hybrid one, the function it improves."""
        return self.functions[self.improves[f["id"]]] if f["id"] in self.improves else f

    def place(self, fid):
        """(table, row) of the version of a function, alive or not; None when it never had one."""
        link = self.links.get(self.improves.get(fid, fid)) or {}
        return next(((table, self.rows[table][link[col]]) for table, col in COLUMN.items() if link.get(col) in self.rows[table]), None)

    # ---------- which functions are the processes ----------
    def top(self, f):
        """The secondary function of its branch."""
        while f["level"] > 2:
            f = self.functions[f["parent_id"]]
        return f

    def told(self, f, archived=False):
        """2 or 3 when a link of the branch of f says at which level its processes stand, else None. The nearest to the process is believed first."""
        top = self.top(f)
        if (top["id"], archived) not in self._told:
            kids, answer = self.below.get(top["id"], []), None
            for group in ([top], kids, [g for c in kids for g in self.below.get(c["id"], [])]):
                places = [(g["level"], self.place(g["id"])) for g in group]
                seen = {n - ORDER.index(found[0]) for n, found in places if found and (archived or not self.held(*found)[-1]["archived"])} & {2, 3}
                answer = answer or (max(seen) if seen else None)
            self._told[(top["id"], archived)] = answer
        return self._told[(top["id"], archived)]

    def first(self, f):
        """The level of the processes in the branch of a function: 2, its secondary function, or 3, each of its tertiary ones."""
        top = self.top(f)
        if top["id"] not in self._first:
            others = [self.told(g) for g in self.tops if g["id"] != top["id"]] if self.below.get(top["id"]) else []  # with nothing under it, it gathers nothing
            self._first[top["id"]] = self.told(top) or self.chosen.get(top["id"]) or self.told(top, True) or (3 if others.count(3) > others.count(2) else 2)
        return self._first[top["id"]]

    def choose(self, f, level):
        """What the person says for a branch that has nothing at the site yet."""
        top = self.top(f)
        if level not in (2, 3) or (level == 3 and not self.below.get(top["id"])):
            raise ApiError(400, "first « {} » impossible pour {}. Correctif : 2 (elle est le processus) ou, si elle en a, 3 (chacune de ses fonctions tertiaires).".format(
                str(level)[:20], top["code"]))
        known = self.told(top)
        if known and known != level:
            raise ApiError(409, "Cette branche est déjà au chantier : {}. Correctif : rechargez la page.".format(
                "{} y est un processus".format(top["code"]) if known == 2 else "les fonctions tertiaires de {} y sont des processus".format(top["code"])))
        self.chosen[top["id"]] = level
        self._first.pop(top["id"], None)

    def table(self, f):
        """What a function is at the site; None for the one that only gathers processes."""
        n = f["level"] - self.first(f)
        return ORDER[n] if n >= 0 else None

    def tables(self, f):
        """What a function can be linked to by hand, the most likely first: both levels, as long as nothing says which one its branch is."""
        likely = self.table(f)
        if self.told(f):
            return [likely] if likely else []
        other = {2: ["processes"], 3: ["processes", "steps"], 4: ["steps", "activities"]}[f["level"]]
        return sorted(other, key=lambda t: t != likely)

    def held(self, table, row):
        """[the row, what holds it…, its process]"""
        out = [row]
        while table in UP:
            table, col = UP[table]
            row = self.rows[table][row[col]]
            out.append(row)
        return out

    def state(self, fid):
        found = self.place(fid)
        if found is None:
            return "free"
        rows, f = self.held(*found), self.functions[fid]
        if rows[-1]["archived"]:
            return "free"
        if f["branch"] and found[0] != self.table(f):
            return "moved"
        return "aside" if any(r["archived"] for r in rows) else "live"

    def alive(self, key, **where):
        return [r for r in self.rows[key].values() if not r["archived"] and all(r[k] == v for k, v in where.items())]

    # ---------- its brick, its risks ----------
    def covers(self, f):
        """The brick of a function, else the one of the function that holds it: a brick covers what hangs under it."""
        while f is not None and f["level"] > 1:
            if f["id"] in self.on:
                return self.on[f["id"]]
            f = self.functions.get(f["parent_id"])
        return None

    def tool_of(self, brick):
        """(live | aside | name | none, tool): « name » is a tool of the same name that nobody linked to the brick yet."""
        known = [t for t in self.rows["tools"].values() if t["concept_id"] == brick["id"]]
        for t in known:
            if not t["archived"] and t["status"] != "dropped":
                return "live", t
        if known:
            return "aside", known[0]
        twin = next((t for t in self.alive("tools", concept_id=None) if same(t["name"]) == same(brick["name"]) and t["status"] != "dropped"), None)
        return ("name", twin) if twin else ("none", None)

    def _process(self, key, row):
        """The process an existing risk or line speaks of; None for a risk that a person took out of every process."""
        if key == "fmea":
            return self.held("activities", self.rows["activities"][row["activity_id"]])[-1]
        step = self.rows["steps"].get(row["step_id"])
        return self.rows["processes"].get(step["process_id"] if step else row["process_id"])

    def taken(self, key, col, source_id):
        """Is it at the site already? A row that a person archived counts too: it is not brought back."""
        for row in self.rows[key].values():
            if row[col] == source_id:
                process = self._process(key, row)
                if process is None or not process["archived"]:
                    return True
        return False

    def _leaf(self, f):
        """A function that is an activity, or a step that nobody described further: it gets one of the same name."""
        table = self.table(f)
        return table == "activities" or (table == "steps" and not self.below.get(f["id"]))

    def _activity(self, f, fresh):
        """Where the tools and the DFMEA of a function go: ("new", function id), ("row", activity id), or None when several activities do it."""
        f, table = self.work(f), self.table(f)
        if table == "activities":
            return ("new", f["id"]) if f["id"] in fresh else ("row", self.place(f["id"])[1]["id"])
        if table != "steps":
            return None
        news = [c["id"] for c in self.below.get(f["id"], []) if c["id"] in fresh] or ([f["id"]] if f["id"] in fresh else [])
        olds = [] if f["id"] in fresh else [a["id"] for a in self.alive("activities", step_id=self.place(f["id"])[1]["id"])]
        return None if len(news) + len(olds) != 1 else ("new", news[0]) if news else ("row", olds[0])

    # ---------- what the button adds ----------
    def _settled(self, f):
        """Its state, once it can hold something: a function that changed its place is asked back to it first."""
        state = self.state(f["id"])
        if state == "moved":
            row = self.place(f["id"])[1]
            raise ApiError(409, "{} a changé de place dans l'arbre depuis que sa version existe ({}). Correctif : remettez-la à son niveau, ou défaites le lien puis "
                                "recommencez.".format(f["code"], row["code"]))
        return state if self.table(f) else "gather"

    def plan(self, fid, first=None):
        """{function, state, new, tools, risks, lines, aside, left, todo, count}: from the first function above that has its version, down to the last
        one under it. `new` holds the functions in the order of the tree; the rest says where it goes with the ids of the functions.
        first: the level of the processes, when a person says it (choose)."""
        f = self.work(self.branch(fid))
        if first:
            self.choose(f, first)
        state, new, aside = self._settled(f), [], []
        if state not in ("live", "gather"):
            up = self.functions.get(f["parent_id"])
            while up["level"] > 1 and self._settled(up) not in ("live", "gather"):
                new.insert(0, up)
                up = self.functions.get(up["parent_id"])
            new.append(f)
        scope = {g["id"]: g for g in new or ([] if state == "gather" else [f])}

        def walk(parent, fresh):
            for child in self.below.get(parent["id"], []):
                if child["id"] in self.improves:  # its risks and its tool come along; what hangs under it, one by one, when a person says so
                    scope.update({child["id"]: child} if self.improves[child["id"]] in scope else {})
                    continue
                there = self.state(child["id"])
                dropped = there == "aside" or (state == "gather" and parent is f and there == "free" and self.place(child["id"]))  # a process archived on purpose
                if there == "moved" or (dropped and not fresh):
                    aside.append(child["code"])
                    continue
                scope[child["id"]] = child
                if there != "live":
                    new.append(child)
                walk(child, there != "live")

        scope.update({h: self.functions[h] for h, o in self.improves.items() if o in scope})
        walk(f, state not in ("live", "gather"))
        fresh = {g["id"] for g in new}
        tools, wanted, lines, left = self._tools(scope, fresh, aside), [], [], {"closed": 0, "whole": 0, "gather": 0}
        for r in self.risks:
            if state == "gather" and r["function_id"] == f["id"] and r["status"] != "closed":
                left["gather"] += 1  # it speaks of several processes: a risk of Forge belongs to one
            if r["function_id"] not in scope or self.taken("risks", "diamond_risk_id", r["id"]):
                continue
            if r["status"] == "closed":
                left["closed"] += 1
            else:
                wanted.append(r)
        for d in self.lines:
            left["whole"] += state == "gather" and d["function_id"] == f["id"]
            if d["function_id"] not in scope or self.taken("fmea", "diamond_dfmea_id", d["id"]):
                continue
            where = self._activity(scope[d["function_id"]], fresh)
            if where:
                lines.append((d, where))
            else:
                left["whole"] += 1  # it speaks of the whole function: Forge keeps its DFMEA by activity
        kind = {table: [g for g in new if self.table(g) == table] for table in ORDER}
        count = {"processes": len(kind["processes"]), "steps": len(kind["steps"]), "activities": len(kind["activities"]) + sum(1 for g in kind["steps"] if self._leaf(g)),
                 "tools": sum(1 for t in tools if t["how"] == "none"), "reused": sum(1 for t in tools if t["how"] != "none"), "risks": len(wanted), "fmea": len(lines)}
        return {"function": f, "state": state, "new": new, "tools": tools, "risks": wanted, "lines": lines, "aside": aside, "left": left, "count": count,
                "todo": len(new) + count["tools"] + len(wanted) + len(lines)}

    def _tools(self, scope, fresh, aside):
        """[{brick, how, tool, on: [(activity, only tomorrow)]}]. A new activity takes the tool of its brick; an activity already there keeps what a
        person gave it, unless Forge never saw the brick. What covers a hybrid function serves the new way only."""
        out = {}
        for g in scope.values():
            brick = self.covers(g) if self._leaf(g) else self.on.get(g["id"])
            if brick is None or brick["id"] in out:
                continue
            how, tool = self.tool_of(brick)
            if how == "aside":
                if tool["code"] not in aside:
                    aside.append(tool["code"])
            elif self.work(g)["id"] in fresh or how == "none":
                out[brick["id"]] = {"brick": brick, "how": how, "tool": tool, "on": []}
        for g in scope.values():
            brick = self.covers(g) if self._leaf(g) else None
            use = out.get(brick["id"]) if brick else None
            if use and (self.work(g)["id"] in fresh or use["how"] == "none"):
                where = self._activity(g, fresh)
                if where:
                    use["on"].append((where, g["id"] in self.improves))
        return list(out.values())

    # ---------- the names that are the same on both sides ----------
    def twins(self):
        """[(function, table, row)]: functions without a version, whose name is the one of a process, or of a step or an activity of the version of
        the function that holds them. What a person wrote twice, in Diamond then in Forge, is linked at once (versions.api_match)."""
        out, found = [], {}
        for f in sorted((f for f in self.functions.values() if f["branch"]), key=lambda f: (f["level"], f["position"], f["number"])):
            if self.state(f["id"]) == "live":
                found[f["id"]] = self.place(f["id"])
                continue
            up = found.get(f["parent_id"])
            if up:
                table = ORDER[ORDER.index(up[0]) + 1] if up[0] != ORDER[-1] else None
                rows = self.alive(table, **{UP[table][1]: up[1]["id"]}) if table else []
            else:  # nothing above is at the site, not even by its name: this function may be a process of its own
                table, rows = "processes", self.alive("processes") if self.told(f) in (None, f["level"]) else []
            row = next((r for r in rows if same(r["name"]) == same(f["text"])), None)
            if row:
                found[f["id"]] = (table, row)
                out.append((f, table, row))
        return out

    def twin_of(self, key, col, title, source):
        """The risk or the line of Forge that says the same thing, and that nobody linked yet."""
        return next((r for r in self.alive(key, **{col: None}) if same(r[title]) == same(source[title])), None)


# ---------- read by the model of Forge at each page: light ----------
def outline(conn, pid):
    """(waiting, groups) in the order of the tree. waiting: the branches of Diamond that have no version at the site, nobody can compare them yet; a
    branch is a secondary function or, where it gathers processes, each of its tertiary ones. groups: {process id: the function that gathers it}."""
    items = functions.rows(conn, pid)
    level, tree = functions.levels(items), functions.in_tree(items)
    there = {r[0]: r[1] for r in conn.execute("SELECT l.function_id, p.id FROM headframe_functions l JOIN headframe_processes p ON p.id = l.process_id AND p.archived = 0 WHERE l.project_id = ?", (pid,))}
    there.update({h: there[o] for h, o in improved(items).items() if o in there and h not in there})
    word = lambda f: {"id": f["id"], "code": "F{}".format(f["number"]), "name": f["text"]}  # noqa: E731
    waiting, groups = [], {}
    for f in items:
        if f["id"] in tree and level[f["id"]] == 2 and f["id"] not in there:
            under = [g for g in items if g["parent_id"] == f["id"]]
            mine = {there[g["id"]]: word(f) for g in under if g["id"] in there}
            groups.update(mine)
            waiting += [word(g) for g in under if g["id"] not in there] if mine else [word(f)]
    return waiting, groups


def origins(conn, pid, data):
    """Adds to each process, step, activity, tool, risk and line what it comes from in Diamond: `diamond` = [{code, text}], empty when it was born here."""
    found, items = {}, functions.rows(conn, pid)
    links = {r["function_id"]: (table, r[col]) for r in conn.execute("SELECT * FROM headframe_functions WHERE project_id = ?", (pid,)) for table, col in COLUMN.items() if r[col]}
    shared = {h: links[o] for h, o in improved(items).items() if o in links}
    for f in sorted(items, key=lambda f: f["number"]):
        key = links.get(f["id"]) or shared.get(f["id"])
        if key:
            found.setdefault(key, []).append({"code": "F{}".format(f["number"]), "text": f["text"]})
    for table, sql, code in (("tools", "SELECT t.id, s.number, s.name AS text FROM headframe_tools t JOIN diamond_concepts s ON s.id = t.concept_id", "CB-{}"),
                             ("risks", "SELECT t.id, s.number, s.title AS text FROM headframe_risks t JOIN diamond_risks s ON s.id = t.diamond_risk_id", "R-{}")):
        for r in conn.execute(sql + " AND s.archived = 0 WHERE t.project_id = ?", (pid,)):
            found[(table, r["id"])] = [{"code": code.format(r["number"]), "text": r["text"]}]
    for r in conn.execute("SELECT t.id, f.number, f.text FROM headframe_fmea t JOIN diamond_dfmea s ON s.id = t.diamond_dfmea_id LEFT JOIN diamond_functions f ON f.id = s.function_id "
                          "WHERE t.project_id = ?", (pid,)):
        found[("fmea", r["id"])] = [{"code": "F{}".format(r["number"]) if r["number"] else "", "text": r["text"] or ""}]
    for table in READ:
        for row in data[table]:
            row["diamond"] = found.get((table, row["id"]), [])
