"""test_python: finding Python and the forwarder for PowerShell (spec 04, Plattformen und Core; v0.12.0, T2)."""

import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))

from aibos import core, install  # noqa: E402


def which_from(table):
    return lambda name, path=None: table.get(name)


def done(out, code=0):
    return subprocess.CompletedProcess([], code, stdout=out, stderr="")


class Candidates(unittest.TestCase):
    def test_darwin_python3(self):
        with mock.patch.object(core, "PLATFORM", "darwin"), \
                mock.patch("shutil.which", which_from({"python3": "/opt/homebrew/bin/python3"})):
            self.assertEqual(core.python_candidates(), [["/opt/homebrew/bin/python3"]])

    def test_win32_python_then_py(self):
        table = {"python": r"C:\Python314\python.exe", "py": r"C:\Windows\py.exe"}
        with mock.patch.object(core, "PLATFORM", "win32"), mock.patch("shutil.which", which_from(table)):
            self.assertEqual(core.python_candidates(),
                             [[r"C:\Python314\python.exe"], [r"C:\Windows\py.exe", "-3"]])

    def test_win32_store_placeholder_skipped(self):
        table = {"python": r"C:\Users\HP\AppData\Local\Microsoft\WindowsApps\python.exe"}
        with mock.patch.object(core, "PLATFORM", "win32"), mock.patch("shutil.which", which_from(table)):
            self.assertEqual(core.python_candidates(), [])

    def test_win32_no_python3_asked(self):
        asked = []
        with mock.patch.object(core, "PLATFORM", "win32"), \
                mock.patch("shutil.which", lambda n, path=None: asked.append(n)):
            core.python_candidates()
        self.assertNotIn("python3", asked)


class Find(unittest.TestCase):
    def test_first_good_version(self):
        with mock.patch.object(core, "python_candidates", return_value=[["old"], ["new"]]), \
                mock.patch.object(core, "run", side_effect=[done("3 9\n"), done("3 14\n")]):
            self.assertEqual(core.find_python((3, 11)), ["new"])

    def test_none_without_venv(self):
        with mock.patch.object(core, "python_candidates", return_value=[["p"]]), \
                mock.patch.object(core, "run", return_value=done("", 1)):
            self.assertIsNone(core.find_python())

    def test_broken_candidate_skipped(self):
        with mock.patch.object(core, "python_candidates", return_value=[["gone"], ["ok"]]), \
                mock.patch.object(core, "run", side_effect=[OSError("gone"), done("3 13\n")]):
            self.assertEqual(core.find_python(), ["ok"])

    def test_real_python_here(self):
        self.assertIsNotNone(core.find_python((3, 0)))


class Venv(unittest.TestCase):
    def test_venv_python(self):
        with mock.patch.object(core, "PLATFORM", "win32"):
            self.assertEqual(core.venv_python("/i/python"), Path("/i/python/Scripts/python.exe"))
        with mock.patch.object(core, "PLATFORM", "darwin"):
            self.assertEqual(core.venv_python("/i/python"), Path("/i/python/bin/python"))


class Hints(unittest.TestCase):
    def test_kit_key_and_hints(self):
        with mock.patch.object(core, "PLATFORM", "win32"):
            self.assertEqual(core.kit_key(), "win32")
            lines = install.kit_lines(["python3", "git"])
        self.assertTrue(any("winget" in x or "python.org" in x for x in lines))
        self.assertTrue(any("Git for Windows" in x for x in lines))
        for key in ("darwin", "linux", "win32"):
            self.assertEqual(set(install.KIT_HINTS[key]), {"python3", "git", "gh"})


class CmdForwarder(unittest.TestCase):
    def test_only_on_windows(self):
        with mock.patch.object(core, "PLATFORM", "darwin"):
            self.assertIsNone(core.cmd_forwarder())
        with mock.patch.object(core, "PLATFORM", "win32"):
            name, text = core.cmd_forwarder()
        self.assertEqual(name, "aibos.cmd")
        self.assertIn(core.CMD_MARK, text)
        self.assertIn('"%~dp0aibos" %*', text)
        self.assertIn(r"Git\bin\bash.exe", text)

    def test_plan_has_cmd_on_windows(self):
        import tempfile
        tmp = Path(tempfile.mkdtemp(prefix="aibos-cmd-"))
        try:
            src = Path(__file__).resolve().parents[2]
            with mock.patch.object(core, "PLATFORM", "win32"), \
                    mock.patch("aibos.paths.forwarder", return_value=tmp / "bin" / "aibos"), \
                    mock.patch("aibos.paths.bin_dir", return_value=tmp / "nobin"), \
                    mock.patch.object(install, "plan_worker_forwarders"):
                plan = install.Plan()
                install.plan_forwarders(plan, src)
                lines = [text for text, _ in plan.steps]
                plan.run()
            self.assertTrue(any("aibos.cmd" in (x or "") for x in lines), lines)
            self.assertTrue((tmp / "bin" / "aibos.cmd").is_file(), lines)
            self.assertNotIn(b"\r\n", (tmp / "bin" / "aibos.cmd").read_bytes())
        finally:
            core.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
