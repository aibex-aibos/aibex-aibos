"""Names of AIbex AIOS after the end of the transition (spec 04, Umstieg auf v0.8; V0.8, memo 13: F471).

Until v0.7.3 AIBOS read the names of AIOS as well (AIOS_*, .aios/, aios:, requires.aios, .aios-deploy,
aibex-aios as the same hub). From v0.8 on it reads only the new names. The old names stay here only
to recognise what is left: an Altbindung for its message (FL137), the link ~/.aios and the alias
~/.aibos/bin/aios for the changeover of the machine (FL136), hooks of AIOS 0.4 to 0.6 to replace them.
"""

import os
import re
from pathlib import Path

OLD_ORG, NEW_ORG = "aibex-aios", "aibex-aibos"      # GitHub organisation (F264)
OLD_PREFIX, NEW_PREFIX = "AIOS_", "AIBOS_"          # environment (F268)
OLD_DIR, NEW_DIR = ".aios", ".aibos"                # vaults and projects (F270)
OLD_KEY, NEW_KEY = "aios", "aibos"                  # binding, requires (F272)
OLD_MARKER, NEW_MARKER = ".aios-deploy", ".aibos-deploy"   # marker of a fetched package (V0.7, memo 43: B50)


def env(name, default=None):
    """AIBOS_<x> from the environment; AIOS_<x> is not read from v0.8 on (F471)."""
    return os.environ.get(name, default)


def package_env(**values):
    """Variables for packages (setup and remove of workhorses, commands): only AIBOS_<x> (F471)."""
    return dict(values)


def marker_file(d):
    """The marker .aibos-deploy of a package folder; None without (.aios-deploy is not read, F471)."""
    f = Path(d) / NEW_MARKER
    return f if f.is_file() else None


def hub(name):
    """The name of a hub, unchanged: aibex-aios is no longer the same hub as aibex-aibos (F471)."""
    return name


def url(text):
    """A remote address, unchanged (F471)."""
    return text


def old_command(cmd):
    """The hook command of AIOS 0.4 to 0.6 for a hook command of AIBOS: aios --context --… (F269);
    only to replace such hooks, never to call them."""
    return OLD_KEY + cmd[len(NEW_KEY):] if cmd.startswith(NEW_KEY + " ") else cmd


def requires_key(requires):
    """The key of requires: aibos; None without it (requires.aios is not read, F471)."""
    if not isinstance(requires, dict):
        return None
    return NEW_KEY if NEW_KEY in requires else None


def alt_binding(root):
    """The version of an Altbindung aios: in <root>/.aios/config.yaml when <root>/.aibos/config.yaml
    is missing; None otherwise. Read only for the message (spec 02, Arten von Vaults; FL137)."""
    root = Path(root)
    if (root / NEW_DIR / "config.yaml").is_file():
        return None
    f = root / OLD_DIR / "config.yaml"
    try:
        text = f.read_text(encoding="utf-8", errors="replace") if f.is_file() else ""
    except OSError:
        return None
    m = re.search(r"^" + OLD_KEY + r":\s*[\"']?v?([0-9][^\"'\s#]*)", text, re.M)
    return m.group(1) if m else None


def alt_message(root, version):
    """The message for a vault with Altbindung (FL137)."""
    return (f"*** aibos: {root} is still bound with aios: {version}; rebind it with AIBOS v0.7.3 first "
            f"(aibos --activate v0.7.3 {root})")
