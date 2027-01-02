"""Set settings in data/config.json from the command line (0.60.10, D-O-022) -- for a server installation (deploy/DEPLOIEMENT_VPS.md).

    python tools/write_config.py --data-dir C:\\DynamiteFramework\\data host=0.0.0.0 port=443 dev_mode=false

Each value is read as JSON when it can be (443, false, "x", [..]), as text otherwise. The other settings are kept.
The file is written in UTF-8 without BOM.
"""
import argparse
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
from core import config  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description="Set settings in data/config.json.")
    parser.add_argument("--data-dir", type=Path, default=BASE / "data")
    parser.add_argument("settings", nargs="+", help="key=value")
    args = parser.parse_args(argv)
    path = args.data_dir / "config.json"
    cfg = config.read(path) if path.exists() else {}
    for item in args.settings:
        key, sep, raw = item.partition("=")
        if not sep or not key.strip():
            raise SystemExit("Réglage « {} » illisible. Correctif : écrivez clé=valeur, ex. port=443.".format(item))
        try:
            value = json.loads(raw)
        except ValueError:
            value = raw
        problem = config.wrong_type(key.strip(), value)
        if problem:
            raise SystemExit(problem)
        cfg[key.strip()] = value
    try:
        args.data_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError as exc:
        raise SystemExit("{} impossible à écrire ({}). Correctif : lancez la commande avec le compte du service.".format(path, exc))
    print("{} : {}".format(path, ", ".join(sorted(k.partition("=")[0] for k in args.settings))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
