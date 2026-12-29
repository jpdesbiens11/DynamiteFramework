"""Run the whole test suite, one process per file, several at a time (0.1.0).

    python tools/run_tests.py            every tests/test_*.py, then tests/js/*.js when node is installed
    python tools/run_tests.py headframe  only the files whose name holds « headframe »

Same tests as `python -m unittest discover -s tests -t .`, in a fraction of the time. Exit code 1 as soon as one file fails.
"""
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
TIMEOUT = 300


def run(job):
    name, command = job
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    try:
        done = subprocess.run(command, cwd=str(BASE_DIR), capture_output=True, text=True, timeout=TIMEOUT, env=env, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return name, 1, "no answer after {} s".format(TIMEOUT), 0
    text = done.stdout + done.stderr
    count = re.search(r"^Ran (\d+) test", text, re.M)
    return name, done.returncode, text, int(count.group(1)) if count else 0


def main(argv):
    words = argv[1:]
    keep = lambda p: not words or any(w in p.stem for w in words)  # noqa: E731
    jobs = [(p.stem, [sys.executable, "-m", "unittest", "tests." + p.stem]) for p in sorted((BASE_DIR / "tests").glob("test_*.py")) if keep(p)]
    if shutil.which("node"):
        jobs += [("js/" + p.name, ["node", str(p)]) for p in sorted((BASE_DIR / "tests" / "js").glob("*.js")) if keep(p)]
    failed, total = [], 0
    with ThreadPoolExecutor(max_workers=max(1, os.cpu_count() or 1)) as pool:
        for name, code, text, count in pool.map(run, jobs):
            total += count
            if code:
                failed.append(name)
                print("=" * 20, name, "\n" + text[-3000:], flush=True)
    print("{} file(s), {} test(s), {} failed{}".format(len(jobs), total, len(failed), ": " + ", ".join(failed) if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
