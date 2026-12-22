"""test_core: the core of AIBOS on every platform (spec 04, Plattformen und Core; v0.12.0, T1).

Run from the repo root with a Python >= 3.11 (an installation's python/bin or Scripts, or a system
Python with PyYAML):  python3 -m unittest discover -s tests/py -v
"""

import errno
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))

from aibos import core  # noqa: E402


class Platform(unittest.TestCase):
    def test_platform_is_known(self):
        self.assertIn(core.PLATFORM, ("darwin", "win32"))
        self.assertEqual(core.PLATFORM == "win32", sys.platform == "win32")


class Writing(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aibos-core-"))

    def tearDown(self):
        core.rmtree(self.tmp)

    def test_write_text_lf_and_utf8(self):
        f = self.tmp / "a.txt"
        core.write_text(f, "§ Größe „Zitat“\nzweite Zeile\n")
        raw = f.read_bytes()
        self.assertNotIn(b"\r\n", raw)
        self.assertEqual(raw.decode("utf-8"), "§ Größe „Zitat“\nzweite Zeile\n")

    def test_write_script(self):
        f = self.tmp / "s"
        core.write_script(f, "#!/bin/bash\necho ok\n")
        self.assertNotIn(b"\r\n", f.read_bytes())
        if core.PLATFORM != "win32":
            self.assertTrue(os.access(f, os.X_OK))


class Running(unittest.TestCase):
    def test_run_text_is_utf8(self):
        r = core.run([sys.executable, "-c", "import sys; sys.stdout.buffer.write('§ä\\n'.encode('utf-8'))"],
                     capture_output=True, text=True)
        self.assertEqual(r.stdout, "§ä\n")

    def test_run_keeps_given_encoding(self):
        with mock.patch("subprocess.run") as run:
            core.run(["x"], text=True, encoding="latin-1")
            self.assertEqual(run.call_args.kwargs["encoding"], "latin-1")

    def test_run_binary_untouched(self):
        with mock.patch("subprocess.run") as run:
            core.run(["x"], capture_output=True)
            self.assertNotIn("encoding", run.call_args.kwargs)


class Permissions(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aibos-core-"))
        (self.tmp / "tree" / ".git" / "objects").mkdir(parents=True)
        core.write_text(self.tmp / "tree" / "f.txt", "x\n")
        core.write_text(self.tmp / "tree" / ".git" / "objects" / "o", "y\n")

    def tearDown(self):
        core.rmtree(self.tmp)

    def test_readonly_then_writable(self):
        t = self.tmp / "tree"
        core.make_readonly(t)
        self.assertFalse(os.stat(t / "f.txt").st_mode & stat.S_IWUSR)
        core.make_writable(t)
        self.assertTrue(os.stat(t / "f.txt").st_mode & stat.S_IWUSR)

    def test_rmtree_readonly_tree(self):
        t = self.tmp / "tree"
        core.make_readonly(t)
        core.rmtree(t)
        self.assertFalse(t.exists())

    def test_rmtree_missing(self):
        core.rmtree(self.tmp / "nothing")
        with self.assertRaises(FileNotFoundError):
            core.rmtree(self.tmp / "nothing", missing_ok=False)


class Retry(unittest.TestCase):
    def test_replace_retries_on_windows_lock(self):
        err = PermissionError(errno.EACCES, "locked")
        err.winerror = 32
        calls = []

        def flaky(src, dst):
            calls.append(1)
            if len(calls) < 3:
                raise err

        with mock.patch.object(core, "PLATFORM", "win32"), mock.patch("time.sleep"), \
                mock.patch("os.replace", flaky):
            core.replace("a", "b")
        self.assertEqual(len(calls), 3)

    def test_no_retry_on_darwin(self):
        err = PermissionError(errno.EACCES, "denied")
        with mock.patch.object(core, "PLATFORM", "darwin"), mock.patch("os.rename", side_effect=err):
            with self.assertRaises(PermissionError):
                core.rename_dir("a", "b")

    def test_retry_gives_up(self):
        err = PermissionError(errno.EACCES, "locked")
        err.winerror = 5
        with mock.patch.object(core, "PLATFORM", "win32"), mock.patch("time.sleep"), \
                mock.patch("os.replace", side_effect=err) as rep:
            with self.assertRaises(PermissionError):
                core.replace("a", "b")
        self.assertEqual(rep.call_count, core.RETRIES)


if __name__ == "__main__":
    unittest.main()
