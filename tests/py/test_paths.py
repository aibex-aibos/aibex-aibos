"""test_paths: the forwarder in texts, hooks and the release under Windows (spec 02, 03, 04; v0.12.0, T3)."""

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))

from aibos import core, permit  # noqa: E402

FWD = "C:/Users/HP/.aibos/bin/aibos"


def win():
    return mock.patch.object(core, "PLATFORM", "win32")


class Forms(unittest.TestCase):
    def test_to_native(self):
        with win():
            self.assertEqual(core.to_native("/c/Users/HP/x"), "C:/Users/HP/x")
            self.assertEqual(core.to_native(r"C:\Users\HP\x"), "C:/Users/HP/x")
            self.assertEqual(core.to_native("/c"), "C:/")
        self.assertEqual(core.to_native("/Users/hux/x"), "/Users/hux/x")

    def test_to_posix(self):
        with win():
            self.assertEqual(core.to_posix(r"C:\Users\HP\x"), "/c/Users/HP/x")
        self.assertEqual(core.to_posix("/Users/hux"), "/Users/hux")

    def test_home_from_git_bash(self):
        with win(), mock.patch.dict(os.environ, {"HOME": "/c/Users/HP"}):
            self.assertEqual(str(core.home()).replace("\\", "/"), "C:/Users/HP")
        with win(), mock.patch.dict(os.environ, {"HOME": "", "USERPROFILE": r"C:\Users\HP"}):
            self.assertEqual(str(core.home()).replace("\\", "/"), "C:/Users/HP")

    def test_forwarder_text(self):
        with win():
            self.assertEqual(core.forwarder_text(r"C:\Users\HP\.aibos\bin\aibos"), FWD)
            self.assertEqual(core.hook_command("--context --session").split(" ", 1)[1], "--context --session")
        self.assertEqual(core.forwarder_text("/Users/hux/.aibos/bin/aibos"), "/Users/hux/.aibos/bin/aibos")


class Release(unittest.TestCase):
    CASES_TRUE = [f"{FWD} --skill aibos-init", f'"{FWD}" --skill aibos-init',
                  "/c/Users/HP/.aibos/bin/aibos --skill aibos-init", r"C:\Users\HP\.aibos\bin\aibos --version",
                  "c:/users/hp/.aibos/bin/aibos", f"'{FWD}' --context --load x"]
    CASES_FALSE = [f"{FWD}x --skill a", "/c/Users/HP/.aibos/bin/aibos2", "aibos --skill a",
                   "C:/Users/HQ/.aibos/bin/aibos --skill a", f'"{FWD} --skill a']

    def test_windows_spellings(self):
        with win():
            for c in self.CASES_TRUE:
                self.assertTrue(core.is_forwarder_call(c, [FWD]), c)
            for c in self.CASES_FALSE:
                self.assertFalse(core.is_forwarder_call(c, [FWD]), c)

    def test_darwin_exact_only(self):
        f = "/Users/hux/.aibos/bin/aibos"
        with mock.patch.object(core, "PLATFORM", "darwin"):   # also when the suite runs on Windows (B4)
            self.assertTrue(core.is_forwarder_call(f"{f} --skill x", [f]))
            self.assertFalse(core.is_forwarder_call("/users/hux/.aibos/bin/aibos --skill x", [f]))

    def test_permit_uses_core(self):
        with win(), mock.patch("aibos.paths.forwarder", return_value=Path(r"C:\Users\HP\.aibos\bin\aibos")):
            self.assertTrue(permit.is_forwarder_call("/c/Users/HP/.aibos/bin/aibos --skill aibos-init"))

    def test_same_path(self):
        with win():
            self.assertTrue(core.same_path(r"C:\Users\HP\X", "c:/users/hp/x"))
        with mock.patch.object(core, "PLATFORM", "darwin"):   # B4
            self.assertFalse(core.same_path("/Users/HP/X", "/users/hp/x"))


class Managed(unittest.TestCase):
    def test_windows_none_without_variable(self):
        with win(), mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("AIBOS_MANAGED_SETTINGS", None)
            self.assertEqual(core.managed_settings_files(), [])

    def test_variable_wins(self):
        with mock.patch.dict(os.environ, {"AIBOS_MANAGED_SETTINGS": "/x/m.json"}):
            self.assertEqual(core.managed_settings_files(), [Path("/x/m.json")])

    def test_darwin_defaults(self):
        os.environ.pop("AIBOS_MANAGED_SETTINGS", None)
        with mock.patch.object(core, "PLATFORM", "darwin"):
            self.assertEqual(len(core.managed_settings_files()), 2)


if __name__ == "__main__":
    unittest.main()
