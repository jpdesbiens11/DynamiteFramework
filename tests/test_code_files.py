"""New code is put in place whole or not at all (INS-3, INS-7); settings of the wrong type (INS-5); full disk (INS-10)."""
import io
import json
import subprocess
import sys
import tempfile
import types
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from core import config, restorepoints, update
from core.errors import ApiError
from tests.server import BASE_DIR, ServerCase


class CodeFilesCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ("a.py", "b.py", "old.py"):
            (self.root / name).write_text("ancien " + name)

    def report(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as z:
            for name in ("a.py", "b.py", "new/c.py"):
                z.writestr(name, "nouveau " + name)
        z = zipfile.ZipFile(buffer)
        return {"zip": z, "files": {i.filename: i for i in z.infolist()}, "removed": ["old.py"]}

    def state(self):
        return {str(p.relative_to(self.root)): p.read_text().split()[0] for p in self.root.rglob("*") if p.is_file()}

    def test_everything_is_replaced(self):
        update._write(self.root, self.report())
        self.assertEqual(self.state(), {"a.py": "nouveau", "b.py": "nouveau", "new/c.py": "nouveau"})

    def test_an_error_in_the_middle_leaves_the_old_code(self):
        old, calls = self.state(), []
        real = {"write_bytes": Path.write_bytes, "replace": Path.replace}
        for method in real:
            del calls[:]

            def broken(path, *args, _m=method):
                if path.name == "b.py.part":
                    calls.append(path)
                    raise OSError(28, "No space left on device")
                return real[_m](path, *args)
            with mock.patch.object(Path, method, broken):
                with self.assertRaises((ApiError, OSError)):
                    update._write(self.root, self.report())
            self.assertEqual((self.state(), len(calls)), (old, 1), method)

    def test_dev_mode_with_a_capital_is_refused(self):
        tool = [sys.executable, str(BASE_DIR / "tools" / "write_config.py"), "--data-dir", str(self.root)]
        run = subprocess.run(tool + ["dev_mode=False"], capture_output=True, text=True, encoding="utf-8")
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("dev_mode=false", run.stderr)
        self.assertEqual(subprocess.run(tool + ["dev_mode=false", "port=443", "host=0.0.0.0"], capture_output=True).returncode, 0)
        self.assertEqual(config.load_config(self.root)["port"], 443)
        for bad in ({"dev_mode": "False"}, {"dev_mode": 0}, {"port": "443"}, {"trusted_proxies": "10.0.0.1"}):
            (self.root / "config.json").write_text(json.dumps(bad))
            with self.assertRaises(SystemExit):
                config.load_config(self.root)


class ServerSideCase(ServerCase):
    def test_a_read_only_code_folder_is_told_before_any_copy(self):
        root = self.data / "code"
        (root / "core").mkdir(parents=True)
        ctx = types.SimpleNamespace(config={"code_root": str(root)}, data_dir=self.data)
        with mock.patch("core.update.check", return_value={"problems": [], "version": "9.9"}), mock.patch("os.access", return_value=False):
            with self.assertRaises(ApiError) as refused:
                update._apply(ctx, b"", "update")
        self.assertIn("git -C", str(refused.exception))
        self.assertEqual(list((self.data / "updates").glob("backups/*")), [])

    def test_a_full_disk(self):
        usage = mock.Mock(free=1000)
        folder = restorepoints.folder(self.data)
        with mock.patch("shutil.disk_usage", return_value=usage):
            status, answer = self.admin("POST", "/api/admin/restore-points", {})
        self.assertEqual(status, 507)
        self.assertIn("Correctif", answer["error"])
        with mock.patch.object(restorepoints, "_copy", side_effect=lambda path: (path.write_bytes(b"x"), (_ for _ in ()).throw(OSError(28, "full")))):
            for point in restorepoints.points(self.data):
                (folder / (point["name"] + ".sqlite")).unlink()
            (folder / restorepoints.DAILY).unlink(missing_ok=True)  # another day: the one of this day is done
            restorepoints._checked.clear()
            with self.assertRaises(OSError):
                restorepoints.daily(self.data, {})
            self.assertIsNone(restorepoints.daily(self.data, {}))  # not again at every request
        self.assertEqual([p for p in folder.iterdir() if p.suffix == ".sqlite"], [])
        restorepoints._retry.clear()


if __name__ == "__main__":
    unittest.main()
