"""The two examples the tests of Diamond were written on in DynamiteAgile (0.4.0, D-F-032). The Framework ships neither -- its
own DEMO is a company -- so the tests bring them into a Space of their own:
  lamp(admin)  the connected desk lamp (tests/samples/lampe.json), through the import of « ↔ IA » / Project Starter files;
  rover()      the Rover (tests/samples/rover.json): the Space DEMO of DynamiteAgile 0.60.147 as Admin → Données exports it, cut
               down to Diamond and what Diamond points to. `package()` gives it back as the .zip an administrator imports."""
import io
import json
import zipfile
from pathlib import Path
from types import SimpleNamespace

from core import backup, datapack, db, seal

DATA = Path(__file__).resolve().parent / "samples"  # not « data »: .gitignore keeps every data/ folder out of the repository
LAMPE = json.loads((DATA / "lampe.json").read_text("utf-8"))


def lamp(admin, key="LAMPE"):
    """A Space holding the lamp; returns its id."""
    pid = admin.post("/api/admin/projects", {"key": key, "name": LAMPE["project"]["name"]})["project"]["id"]
    diamond = dict(LAMPE["diamond"], dfmea=[{k: v for k, v in r.items() if k != "test"} for r in LAMPE["diamond"]["dfmea"]])
    admin.post("/api/diamond/p/{}/import".format(pid), {"file": json.dumps({"diamond": diamond}, ensure_ascii=False)})
    return pid


def rover_rows():
    raw = json.loads((DATA / "rover.json").read_text("utf-8"))
    return raw, {t: [dict(zip(v["cols"], row)) for row in v["rows"]] for t, v in raw["tables"].items()}


def package():
    """The Rover as the package DynamiteAgile exports (Admin → Update → Données, without a passphrase)."""
    raw, tables = rover_rows()
    accounts = raw["accounts"] + [dict(raw["accounts"][0], id=raw["admin_id"], username="admin", display_name="Administrateur", is_admin=1)]
    spaces = [{"key": "DEMO", "name": tables["projects"][0]["name"], "counts": datapack._counts(tables)}]
    out = io.BytesIO()
    seal.write(out, datapack.FMT, [("accounts.json", json.dumps(accounts).encode("utf-8")), ("spaces/DEMO.json", json.dumps(tables).encode("utf-8"))],
               "", optional=True, extra={"created_by": "Administrateur", "spaces": spaces, "accounts": len(accounts), "migrations": [["diamond", 23]]})
    return out.getvalue()


def rover(key="ROVER"):
    """A Space holding the Rover, written straight into the database of the test; returns its id."""
    raw, tables = rover_rows()
    with db.connect() as conn:
        users = {raw["admin_id"]: conn.execute("SELECT id FROM users WHERE username = 'admin'").fetchone()[0]}
        for a in raw["accounts"]:
            users[a["id"]] = conn.execute(
                "INSERT INTO users (username, display_name, password_hash, must_change_password, is_admin, is_active, created_at) VALUES (?, ?, '!', 1, 0, 0, ?)",
                (a["username"], a["display_name"], a["created_at"])).lastrowid
        info = backup._tables(conn)
        with zipfile.ZipFile(io.BytesIO(), "w") as z:
            pid, _counts, lost = datapack._insert_space(SimpleNamespace(conn=conn, data_dir=None), z, tables, info, {}, users, key, [k for k, _l, _p in datapack.TYPES])
    assert not lost, lost
    return pid


def rover_file():
    """The Rover's Diamond in the format an AI assistant returns (Project Starter), from the Space ROVER of the test."""
    from core.starter_export_more import diamond
    from modules.diamond.import_merge import BIG
    with db.connect() as conn:
        return diamond(conn, conn.execute("SELECT id FROM projects WHERE key = 'ROVER'").fetchone()[0], {}, set(), BIG)
