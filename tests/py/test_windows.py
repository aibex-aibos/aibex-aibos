"""test_windows: basic scope, places and links under Windows (spec 04, Windows; v0.12.0, T4; A5, A6)."""

import errno
import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))

from aibos import cli, core, paths  # noqa: E402


def win():
    return mock.patch.object(core, "PLATFORM", "win32")


class Scope(unittest.TestCase):
    def test_basic_commands_pass(self):
        with win():
            for cmd, args in [("--context", ["--session"]), ("--init", []), ("--fetch", ["skill-memo"]),
                              ("--install", ["v0.12.0"]), ("--workspaces", []), ("--workspaces", ["--json"]),
                              ("--integrity", []), ("--skill", ["aibos-init"]), ("--version", [])]:
                self.assertIsNone(core.out_of_scope(cmd, args), cmd)

    def test_other_commands_blocked(self):
        with win():
            for cmd, args, name in [("--workspace", ["sync"], "--workspace"), ("--worker", [], "--worker"),
                                    ("--mod", [], "--mod"), ("--run", ["x"], "--run"),
                                    ("--contribute", ["f"], "--contribute"), ("--prepare", [], "--prepare"),
                                    ("--install", ["--system"], "--install --system"),
                                    ("--workspaces", ["add", "x"], "--workspaces add")]:
                self.assertEqual(core.out_of_scope(cmd, args), name)

    def test_never_on_macos(self):
        with mock.patch.object(core, "PLATFORM", "darwin"):
            self.assertIsNone(core.out_of_scope("--workspace", ["sync"]))

    def test_fixed_sentence_from_cli(self):
        err = io.StringIO()
        with win(), redirect_stderr(err):
            code = cli.main(["--workspace", "sync", "--plan"])
        self.assertEqual(code, 1)
        self.assertEqual(err.getvalue().strip(),
                         f'*** aibos --workspace: not available on Windows in AIBOS {core.version()}; '
                         'see the spec 04, "Plattformen und Core"')


class Places(unittest.TestCase):
    def test_prefix(self):
        with win(), mock.patch.dict(os.environ, {"HOME": "/c/Users/HP"}):
            os.environ.pop("AIBOS_PREFIX", None)
            self.assertIsNone(core.prefix())
            self.assertEqual(paths.prefix(), paths.user_dir())
        with mock.patch.object(core, "PLATFORM", "darwin"):
            os.environ.pop("AIBOS_PREFIX", None)
            self.assertEqual(paths.prefix(), Path("/opt/aibos"))   # as a path: \ under Windows (B4)

    def test_uid(self):
        with win():
            self.assertIsNone(core.uid())

    def test_cloud_roots(self):
        with win():
            self.assertIn("OneDrive", core.cloud_roots())
        with mock.patch.object(core, "PLATFORM", "darwin"):
            self.assertIn("Library/CloudStorage", core.cloud_roots())

    def test_folder_names(self):
        with win():
            for bad in ["CON", "nul.txt", "a:b", "x?", "trailing.", "a\\b", "", "a/b"]:
                self.assertFalse(core.valid_folder_name(bad), bad)
            for good in ["P-Probe-Windows", "§Probe", "Größe"]:
                self.assertTrue(core.valid_folder_name(good), good)
        with mock.patch.object(core, "PLATFORM", "darwin"):
            self.assertTrue(core.valid_folder_name("CON"))


class Links(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aibos-link-"))
        core.write_text(self.tmp / "python", "#!x\n")
        (self.tmp / "dir").mkdir()
        core.write_text(self.tmp / "dir" / "f", "y\n")

    def tearDown(self):
        core.rmtree(self.tmp)

    def test_symlink_where_allowed(self):
        core.link("python", self.tmp / "python3")
        self.assertTrue((self.tmp / "python3").exists())

    def test_copy_without_right(self):                          # A6: WinError 1314 simulated
        err = OSError(errno.EPERM, "A required privilege is not held by the client")
        err.winerror = 1314
        with win(), mock.patch("os.symlink", side_effect=err):
            core.link("python", self.tmp / "python3")
            core.link(str(self.tmp / "dir"), self.tmp / "dir2")
        self.assertFalse((self.tmp / "python3").is_symlink())
        self.assertEqual((self.tmp / "python3").read_text(encoding="utf-8"), "#!x\n")
        self.assertTrue((self.tmp / "dir2" / "f").is_file())

    def test_other_errors_raise(self):
        err = OSError(errno.EEXIST, "exists")
        with win(), mock.patch("os.symlink", side_effect=err):
            with self.assertRaises(OSError):
                core.link("python", self.tmp / "python3")


class GitIdentity(unittest.TestCase):
    def test_reports_failure(self):
        with mock.patch.object(core, "run", return_value=subprocess.CompletedProcess([], 128, "", "who?")):
            self.assertFalse(core.git_identity_ok())
        with mock.patch.object(core, "run", return_value=subprocess.CompletedProcess([], 0, "A <a@b> 1 +0", "")):
            self.assertTrue(core.git_identity_ok())


if __name__ == "__main__":
    unittest.main()
