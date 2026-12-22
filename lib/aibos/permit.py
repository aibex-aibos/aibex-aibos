"""aibos --context --permit: PreToolUse hook for Bash, Skill and Read (spec 02, Freigabe; V0.6, memos 20-23,
47, 65, 101).

Standard library only. In an A/W a single command of the forwarder is allowed without a question
(E1-E3), since v0.7.3 also one of the forwarder of a workhorse that lock.yaml of the chain names, unless a deny or ask rule of the user matches it (E4); so is the Skill tool for a registered
wrapper of the kernel (S1-S3) and the Read tool for a part file under ~/.aibos/cache, the doc/
of the bound installation or, since v0.7.1, a ticket in the mailbox of the vault (R1-R3). Otherwise,
and on every error, the hook prints nothing and the host asks as usual.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import sys
from pathlib import Path

from . import config, core, paths
from . import legacy

FORBIDDEN = (";", "&", "|", "`", "$(", ">", "<", "\n", "\r")      # E3: a single command only
MANAGED = (Path("/Library/Application Support/ClaudeCode/managed-settings.json"),   # macOS
           Path("/etc/claude-code/managed-settings.json"))                          # Linux


class Unreadable(Exception):
    """A settings file that cannot be read: never allow (spec 02, E4)."""


def forwarders():
    """Absolute paths of the forwarders of the kernel (E2)."""
    return [str(paths.forwarder()), core.forwarder_text(), str(paths.prefix() / "bin" / "aibos")]


def is_forwarder_call(command):
    """E2: the command starts with the absolute path of a forwarder, bare or in quotes (V0.6, B5),
    then a blank or the end; under Windows in every spelling (core.is_forwarder_call; W10)."""
    return core.is_forwarder_call(command, forwarders())


def single(command):
    """E3: no chaining, pipe, substitution or redirection."""
    return not any(x in command for x in FORBIDDEN)


# ---------------------------------------------------------------------------
# E2 since v0.7.3: forwarders of workhorses (spec 02, Freigabe; spec 07; V0.7, memos 117, 122: F432, F438)
# ---------------------------------------------------------------------------

WORKER_MARK = "# worker-forwarder: ~/.aibos/bin/<program>"


def _worker_state():
    """workers.yaml as the worker forwarders read it: AIBOS_PREFIX if its workers.yaml exists, else ~/.aibos."""
    pre = paths.prefix() / "workers.yaml"
    return pre if pre.is_file() else paths.user_dir() / "workers.yaml"


def _programs():
    """Section programs of workers.yaml (subset of spec 04): program -> [packages], without PyYAML."""
    f = _worker_state()
    if not f.is_file():
        return {}
    found, inside = {}, False
    for line in f.read_text(encoding="utf-8").splitlines():
        if line == "programs:":
            inside = True
            continue
        if line and not line.startswith(" "):
            inside = False
        m = re.match(r"^  ([^ :]+): \[(.*)\]$", line) if inside else None
        if m:
            found[m.group(1).strip('"')] = [p.strip(' "') for p in m.group(2).split(",") if p.strip(' "')]
    return found


def _locked(lock, pkg):
    """Version of pkg in a lock.yaml (subset of spec 04), or None; like the worker forwarder."""
    inside = found = False
    for line in lock.read_text(encoding="utf-8").splitlines():
        if line == "packages:":
            inside = True
            continue
        if line and not line.startswith(" "):
            inside = False
        if not inside:
            continue
        if line == f"  {pkg}:":
            found = True
            continue
        if found and line.startswith("    version:"):
            return line.split(":", 1)[1].strip().strip('"')
        if found and re.match(r"^  [^ ]", line):
            return None
    return None


def chosen(cwd, program, packages):
    """The package whose version the forwarder of program would choose for cwd (spec 07, steps 1, 2)."""
    d = Path(os.path.realpath(cwd))
    for p in (d, *d.parents):
        lock = p / ".aibos" / "lock.yaml"
        if lock.is_file():
            for pkg in packages:
                if _locked(lock, pkg):
                    return pkg
    return None


def workers(cwd):
    """Programs of workhorses permitted for cwd, sorted: [(program, forwarder path)] (E2, FL119).
    A program counts if its forwarder ~/.aibos/bin/<program> exists and would choose a version."""
    out = []
    for prog, pkgs in sorted(_programs().items()):
        fwd = paths.user_dir() / "bin" / prog
        if prog == "aibos" or not fwd.is_file():
            continue
        try:
            if WORKER_MARK not in fwd.read_text(encoding="utf-8", errors="replace")[:400]:
                continue
        except OSError:
            continue
        if chosen(cwd, prog, pkgs):
            out.append((prog, str(fwd)))
    return out


def is_worker_call(cwd, command):
    """E2 (v0.7.3): the command starts with the absolute path of a permitted worker forwarder under
    ~/.aibos/bin, bare or in quotes, then a blank or the end; never one under AIBOS_PREFIX (F440)."""
    c = command.strip()
    return any(c == p or c.startswith(p + " ")
               for _, f in workers(cwd) for p in (f, f'"{f}"', f"'{f}'"))


def managed_files():
    return core.managed_settings_files()              # under Windows only AIBOS_MANAGED_SETTINGS (FL9)


def settings_files(cwd):
    """User, project (shared and local) and managed settings (E4)."""
    d = Path(cwd)
    return [paths.claude_dir() / "settings.json", d / ".claude" / "settings.json",
            d / ".claude" / "settings.local.json", *managed_files()]


def rules(cwd):
    """deny and ask rules of all settings files; an unreadable file raises Unreadable."""
    found = []
    for f in settings_files(cwd):
        if not f.is_file():
            continue
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError) as e:
            raise Unreadable(f"{f}: {e}")
        perm = data.get("permissions") if isinstance(data, dict) else None
        if not isinstance(perm, dict):
            continue
        for key in ("deny", "ask"):
            entries = perm.get(key) or []
            if not isinstance(entries, list):
                raise Unreadable(f"{f}: permissions.{key} is not a list")
            found += [str(e) for e in entries]
    return found


def hits(rule, command):
    """True if a rule may match the command: Bash, Bash(<exact>), Bash(<prefix>:*), Bash(<glob *>);
    a pattern of unknown form counts as a hit (cautious, V0.6, memo 47)."""
    rule = rule.strip()
    if rule == "Bash":
        return True
    if not rule.startswith("Bash(") or not rule.endswith(")"):
        return False                                # rule for another tool
    pat = rule[len("Bash("):-1].strip()
    c = command.strip()
    if pat.endswith(":*"):
        return c.startswith(pat[:-2])
    if any(x in pat for x in "[]?"):
        return True                                 # unknown form: do not allow
    return fnmatch.fnmatchcase(c, pat)


def kernel_skills():
    """Names of the kernel skills of this kernel and the alias gui (S2)."""
    d = Path(__file__).resolve().parents[2] / "skills" / "aibos"
    return {p.name for p in d.iterdir() if (p / "SKILL.md").is_file()} | {"gui"}


def registered_kernel(cwd, name):
    """S2: name is registered as a wrapper of the kernel in .aibos/registry of cwd or a folder above."""
    entry = re.compile(r"^  " + re.escape(name) + r':\n    source: "kernel"$', re.M)
    d = Path(cwd)
    for p in (d, *d.parents):
        f = p / ".aibos" / "registry"
        if f.is_file() and entry.search(f.read_text(encoding="utf-8")):
            return True
    return False


def hits_skill(rule, name):
    """S3: Skill, Skill(<name>), Skill(<prefix>:*), Skill(<glob *>); another form counts as a hit."""
    rule = rule.strip()
    if rule == "Skill":
        return True
    if not rule.startswith("Skill(") or not rule.endswith(")"):
        return False
    pat = rule[len("Skill("):-1].strip()
    if pat.endswith(":*"):
        return name.startswith(pat[:-2])
    if any(x in pat for x in "[]?"):
        return True
    return fnmatch.fnmatchcase(name, pat)


def below(folder, file_path):
    """An absolute path that lies below folder after resolving .. and symlinks (not folder itself)."""
    if folder is None or not isinstance(file_path, str) or not os.path.isabs(file_path):
        return False
    top = Path(os.path.realpath(folder))
    p = Path(os.path.realpath(file_path))
    if core.PLATFORM == "win32":                      # FL14: separators and case do not count
        return not core.same_path(p, top) and any(core.same_path(top, x) for x in p.parents)
    return p != top and top in p.parents


def in_cache(file_path):
    """R2: below ~/.aibos/cache."""
    return below(paths.cache_dir(), file_path)


def doc_dir(cwd):
    """R2: <installation>/doc of the version the vault of cwd is bound to, from installations.yaml
    (V0.6, memos 116, 120: H9); None if that version is not installed."""
    from . import install
    entry = install.installations().get(f"v{config.load(cwd).aibos}")
    return entry[0] / "doc" if entry else None


def mailboxes(cwd):
    """R2 (v0.7.1): @/@!Ticket/ of the vault of cwd (spec 06, Tickets)."""
    from . import ticket
    vault = config.load(cwd).vault
    return ticket.folders(vault) if vault else []


def hits_read(rule, file_path):
    """R3: Read, Read(~/<glob>), Read(//<glob>); a pattern with [ ] ? counts as a hit; other forms
    are relative to a project or a settings file and cannot cover ~/.aibos/cache or an installation."""
    rule = rule.strip()
    if rule == "Read":
        return True
    if not rule.startswith("Read(") or not rule.endswith(")"):
        return False
    pat = rule[len("Read("):-1].strip()
    if pat in ("**", "*") or any(x in pat for x in "[]?"):
        return True
    if pat.startswith("~/"):
        pat = str(paths.home()) + pat[1:]
    elif pat.startswith("//"):
        pat = pat[1:]
    else:
        return False
    p = os.path.realpath(file_path)
    if core.PLATFORM == "win32":                      # FL14: / and no case
        pat = core.to_native(pat).lower()
        return any(fnmatch.fnmatchcase(core.to_native(f).lower(), pat) for f in (file_path, p))
    return any(fnmatch.fnmatchcase(f, pat) for f in (file_path, p))


def read_decision(cwd, file_path):
    """Read tool: a part file of the master context or an assistant (R1-R3; V0.6, memos 100, 101, B18),
    or the spec and tutorials of the bound version (H9)."""
    if in_cache(file_path):                                                      # R2
        reason = "AIBOS: part file of the master context"
    elif below(doc_dir(cwd), file_path):
        reason = "AIBOS: documentation of the bound version of AIBOS"
    elif any(below(d, file_path) for d, _ in mailboxes(cwd)):                   # R2, v0.7.1 (F392)
        reason = "AIBOS: ticket in the mailbox of this vault"
    else:
        return None
    if any(hits_read(r, file_path) for r in rules(cwd)):                         # R3
        return None
    return allow(reason)


def allow(reason):
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                              "permissionDecision": "allow",
                                              "permissionDecisionReason": reason}})


def skill_decision(cwd, name):
    """Skill tool: a registered wrapper of the kernel in an A/W (S1-S3; V0.6, memo 65, B10)."""
    if not isinstance(name, str) or name not in kernel_skills():                 # S2
        return None
    if not registered_kernel(cwd, name):
        return None
    if any(hits_skill(r, name) for r in rules(cwd)):                           # S3
        return None
    return allow("AIBOS: kernel skill in an AIBOS workspace")


def decision(raw):
    """The JSON line that allows the command, the skill or the read, or None (E1-E4, S1-S3, R1-R3)."""
    d = json.loads(raw or "{}")
    if not isinstance(d, dict):
        return None
    tool = d.get("tool_name")
    if tool not in (None, "Bash", "Skill", "Read"):
        return None
    cwd = d.get("cwd")                              # a Git Bash path /c/… counts as C:/… (v0.12.0);
    cwd = core.to_native(cwd) if cwd else str(paths.cwd())    # a missing folder still allows nothing (E1)
    if tool == "Read":
        if not os.path.isdir(cwd) or config.load(cwd).kind != "aibos":       # R1
            return None
        return read_decision(cwd, (d.get("tool_input") or {}).get("file_path"))
    if tool == "Skill":
        if not os.path.isdir(cwd) or config.load(cwd).kind != "aibos":       # S1
            return None
        return skill_decision(cwd, (d.get("tool_input") or {}).get("skill"))
    command = (d.get("tool_input") or {}).get("command") or ""
    if not os.path.isdir(cwd) or config.load(cwd).kind != "aibos":           # E1
        return None
    if not single(command):                                                # E3
        return None
    if is_forwarder_call(command):                                         # E2
        reason = "AIBOS: command of AIBOS in an AIBOS workspace"
    elif is_worker_call(cwd, command):                                     # E2, v0.7.3 (F432)
        reason = "AIBOS: workhorse of this project in an AIBOS workspace"
    else:
        return None
    if any(hits(r, command) for r in rules(cwd)):                          # E4
        return None
    return allow(reason)


def main():
    """Read the hook JSON from stdin; never fails, errors go to the log only (spec 02)."""
    core.stdio_utf8()                               # hook JSON in UTF-8 (W12)
    raw = "" if sys.stdin is None or sys.stdin.isatty() else sys.stdin.read()
    try:
        out = decision(raw)
    except Exception as e:                          # noqa: BLE001 - an error never allows
        try:
            cwd = (json.loads(raw or "{}") or {}).get("cwd") or paths.cwd()
        except Exception:                           # noqa: BLE001
            cwd = paths.cwd()
        paths.log("--permit", cwd, f"aibos --context --permit failed: {e}")
        return 0
    if out:
        print(out)
    return 0
