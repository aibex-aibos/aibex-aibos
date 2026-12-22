"""aibos --workspaces: the workspace list ~/.aibos/workspaces.yaml (spec 04, aibos --workspaces;
spec 06, Arten der Führung, Erkennung; V0.8, memos 10, 11, 14: F463-F468, FL128).

The list keeps only the physical paths of the vault roots; name, version, kind and state are read
when the list is shown. Standard library only: no PyYAML, no network.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from . import core
from . import config, paths, ui
from .ui import Abort, Plan, confirm, say

HEADER = "# written by AIBOS (workspaces), edit with aibos --workspaces\n"
NET_TYPES = {"smbfs", "nfs", "afpfs", "webdav", "macfuse",                 # macOS (statfs)
             "cifs", "smb3", "nfs4", "davfs", "fuse.sshfs"}                 # Linux (/proc/mounts)
USAGE = "usage: aibos --workspaces [add <path> | remove <path> | --scan | --prune] [--json]"


def file():
    return paths.user_dir() / "workspaces.yaml"


# ---------------------------------------------------------------------------
# the file
# ---------------------------------------------------------------------------

def read():
    """The listed vault roots as strings, sorted, without doubles; [] without the file."""
    try:
        text = file().read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    out = set()
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("- "):
            continue
        v = s[2:].strip()
        if v.startswith('"'):
            try:
                v = json.loads(v)
            except ValueError:
                continue
        elif v.startswith("'") and v.endswith("'") and len(v) >= 2:
            v = v[1:-1].replace("''", "'")
        if v:
            out.add(v)
    return sorted(out)


def scalar(v):
    """A path as a YAML scalar: plain if that is safe, else double-quoted."""
    plain = v and v[0] not in "\"'&*!|>%@`#{}[],?:-" and ": " not in v and " #" not in v \
        and v == v.strip() and all(c.isprintable() for c in v)
    return v if plain else json.dumps(v, ensure_ascii=False)


def write(entries):
    entries = sorted(set(entries))
    f = file()
    f.parent.mkdir(parents=True, exist_ok=True)
    body = "workspaces:\n" + "".join(f"  - {scalar(e)}\n" for e in entries) if entries else "workspaces: []\n"
    tmp = f.with_name(f.name + ".aibos-tmp")
    core.write_text(tmp, HEADER + body)
    core.replace(tmp, f)


def add_entry(root):
    write(read() + [str(root)])


def drop_entry(root):
    write([e for e in read() if e != str(root)])


def listed(root):
    return str(root) in read()


# ---------------------------------------------------------------------------
# kind (spec 06, Erkennung) and fields
# ---------------------------------------------------------------------------

def unescape(s):
    """Octal escapes of /proc/mounts (\\040 for a space)."""
    import re
    return re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), s)


def mounts():
    """[(mount point, file system type)] of this computer; [] if it cannot be read."""
    if sys.platform.startswith("linux"):
        try:
            text = Path("/proc/mounts").read_text(encoding="utf-8", errors="replace")
        except OSError:
            return []
        out = []
        for line in text.splitlines():
            parts = line.split()
            if len(parts) >= 3:
                out.append((unescape(parts[1]), parts[2]))
        return out
    try:                                            # macOS: mount lists the statfs entries
        r = core.run(["/sbin/mount"], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return []
    out = []
    for line in r.stdout.splitlines():             # "<from> on <point> (<type>, <flags>)"
        if " on " not in line or not line.endswith(")") or " (" not in line:
            continue
        rest = line.split(" on ", 1)[1]
        point, _, opts = rest.rpartition(" (")
        out.append((point, opts[:-1].split(",")[0].strip()))
    return out


def fstype(path, table=None):
    """Type of the file system that holds path (longest mount point), or ''."""
    p = Path(os.path.realpath(path))
    while not p.exists() and p != p.parent:        # a missing vault: its nearest existing folder
        p = p.parent
    best, kind = -1, ""
    for point, t in (mounts() if table is None else table):
        mp = Path(point)
        if (p == mp or mp in p.parents) and len(str(mp)) > best:
            best, kind = len(str(mp)), t
    return kind


def kind(root, table=None):
    """cloud, netz, aibos or lokal: the first rule that applies (spec 06, Erkennung; FL128)."""
    from . import workspace
    if workspace.cloud_folder(root):
        return "cloud"
    if fstype(root, table) in NET_TYPES:
        return "netz"
    if (Path(root) / ".aibos" / "workspace.yaml").is_file():
        return "aibos"
    return "lokal"


def entry(root, table=None):
    """The five fields of a listed vault root (spec 04, aibos --workspaces)."""
    p = Path(root)
    version, state = "", "missing"
    if p.is_dir():
        cfg = config.load(p)
        version = str(cfg.aibos or "") if config.vault_root(p) == p else ""
        state = "ok" if cfg.kind == "aibos" and version else "unbound"
    return {"path": str(p), "name": p.name, "version": version, "kind": kind(p, table), "state": state}


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------

def root_of(path):
    """The physical vault root of path, or Abort."""
    p = Path(os.path.realpath(path))
    root = config.vault_root(p)
    if root is None:
        raise Abort(f"{p} is not in a vault (no directory named §… above it)")
    return root


def show(as_json):
    table = mounts()
    entries = [entry(e, table) for e in read()]
    if as_json:
        print(json.dumps(entries, ensure_ascii=False))
        return 0
    if not entries:
        say("no workspace listed; try aibos --workspaces --scan")
        return 0
    for e in entries:
        say(f"{e['state']:8} {e['kind']:6} {e['version'] or '-':10} {e['name']}  {e['path']}")
    return 0


def plan_add(plan, root, why=""):
    """Add the vault root to the list in plan, if missing; False if it is listed."""
    if listed(root):
        return False
    plan.add(f"add {root} to {file()}{why}", lambda: add_entry(root))
    return True


def plan_drop(plan, root, why=""):
    if not listed(root):
        return False
    plan.add(f"remove {root} from {file()}{why}", lambda: drop_entry(root))
    return True


def add(path):
    root = root_of(path)
    if config.load(root).kind != "aibos":
        raise Abort(f"{root} is not bound to AIBOS; bind it first: aibos --activate v<version> {root}")
    plan = Plan()
    if not plan_add(plan, root):
        say(f"=> {root} is listed: nothing to do")
        return 0
    say("=> workspace list")
    confirm(plan, "add?", "nothing added")
    return 0


def remove(path):
    p = Path(path)
    p = Path(os.path.realpath(p)) if p.exists() else Path(os.path.abspath(p))
    root = config.vault_root(p) if p.exists() else None
    target = str(root or p)
    plan = Plan()
    if not plan_drop(plan, target):
        say(f"=> {target} is not listed: nothing to do")
        return 0
    say("=> workspace list")
    confirm(plan, "remove?", "nothing removed")
    return 0


def scan():
    from . import install
    have = set(read())
    plan = Plan()
    for v in sorted(install.find_vaults(), key=str):
        if v.is_dir() and str(v) not in have and config.load(v).kind == "aibos":
            plan.add(f"add {v} to {file()}", lambda v=v: add_entry(v))
    if not plan:
        say("=> no bound vault found that is not listed: nothing to do")
        return 0
    say("=> workspace list: bound vaults found")
    confirm(plan, "add them?", "nothing added")
    return 0


def prune():
    plan = Plan()
    for e in read():
        if not Path(e).is_dir():
            plan.add(f"remove {e} from {file()} (missing)", lambda e=e: drop_entry(e))
    if not plan:
        say("=> no missing workspace: nothing to do")
        return 0
    say("=> workspace list: missing workspaces")
    confirm(plan, "remove them?", "nothing removed")
    return 0


def command(args):
    as_json = "--json" in args
    rest = [a for a in args if a != "--json"]
    if not rest:
        return show(as_json)
    if as_json:
        raise Abort(USAGE)
    if rest[0] == "add" and len(rest) == 2:
        return add(rest[1])
    if rest[0] == "remove" and len(rest) == 2:
        return remove(rest[1])
    if rest == ["--scan"]:
        return scan()
    if rest == ["--prune"]:
        return prune()
    raise Abort(USAGE)
