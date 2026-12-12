"""Dialog style: the style settings of a working directory (spec 02, Dialog-Stil; spec 03, Style-Schlüssel;
spec 04, aibos --style; V0.9, memos 01, 06, 08: FL175-FL192).

Source is settings: in the frontmatter of @/@Style/style.md in every masterspace of the chain; per key the
deepest masterspace wins. Read without PyYAML: settings: holds `key: value` lines, keys with dots
(trust.general) or one nested level (trust: / general: high). The text below the frontmatter is not read.
Until v0.10 the old keys are read as well: verbose and yes of the rule "Geführter Dialog — Schalter" in
@/@Rule/ of the chain and sync: auto-push at the vault root (FL176, FL183).
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from . import config, paths, ui

STYLE_DIR = "@Style"                                # K7: no knowledge, only settings: of style.md (FL175)
STYLE_FILE = "style.md"
SWITCH_RULE = "Geführter Dialog — Schalter.md"      # old switches verbose, yes (FL183)
VALUES = {"output": ("brief", "standard", "detailed"),
          "trust.general": ("low", "standard", "high")}
TRUST_VALUES = ("auto", "ask")
DEFAULTS = {"output": "standard", "trust.general": "standard"}
TRUST_KEY = re.compile(r"^trust\.([a-z0-9][a-z0-9-]*)$")
LINE = re.compile(r"^(\s*)([A-Za-z0-9_][\w.-]*):(?:\s+(.*?))?\s*$")
SWITCH = re.compile(r"^\s*(verbose|yes):\s*(an|aus)\s*$")


class Unreadable(Exception):
    """settings: of a style.md outside the supported subset."""


# ---------------------------------------------------------------------------
# reading
# ---------------------------------------------------------------------------

def frontmatter_lines(text):
    """Lines between the opening and the closing ---; None without a frontmatter."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            return lines[1:i]
    raise Unreadable("frontmatter without closing ---")


def parse_settings(text):
    """{key: value} of settings: in the frontmatter of a style.md; {} without frontmatter or settings:."""
    lines = frontmatter_lines(text)
    if lines is None:
        return {}
    out, inside, parent, base = {}, False, None, None
    for raw in lines:
        line = config.strip_comment(raw)
        if not line.strip():
            continue
        m = LINE.match(line)
        indent = len(line) - len(line.lstrip())
        if indent == 0:
            if inside:
                break
            if m and m.group(2) == "settings":
                if m.group(3):
                    raise Unreadable("settings: is not a mapping")
                inside = True
            continue
        if not inside:
            continue
        if not m:
            raise Unreadable(f"line not understood: {raw.strip()}")
        key, val = m.group(2), config.scalar(m.group(3) or "")
        if base is None:
            base = indent
        if indent == base:
            parent = None
            if val:
                out[key] = val
            else:
                parent = key                        # one nested level: trust: / general: high
        elif parent is not None and val:
            out[f"{parent}.{key}"] = val
        else:
            raise Unreadable(f"line not understood: {raw.strip()}")
    return out


def masterspaces(path):
    """Masterspaces D/@ of the chain of path, deepest first."""
    return [d / "@" for d in config.chain_dirs(path) if (d / "@").is_dir()]


def project_of(path):
    """Nearest directory with @/ at or above path, None outside a project."""
    for d in config.chain_dirs(path):
        if (d / "@").is_dir():
            return d
    return None


def style_keys(skill_md):
    """Keys of the dialog style that a SKILL.md names in style: (spec 03, Style-Schlüssel)."""
    try:
        lines = frontmatter_lines(Path(skill_md).read_text(encoding="utf-8")) or []
    except (OSError, UnicodeDecodeError, Unreadable):
        return []
    keys, listing = [], False
    for raw in lines:
        line = config.strip_comment(raw)
        if listing:
            m = re.match(r"^\s+-\s+(.+)$", line)
            if m:
                keys.append(config.scalar(m.group(1)))
                continue
            listing = False
        m = re.match(r"^style:\s*(.*)$", line)
        if not m:
            continue
        val = m.group(1).strip()
        if val.startswith("[") and val.endswith("]"):
            keys += [config.scalar(k) for k in val[1:-1].split(",") if k.strip()]
        elif val:
            keys.append(config.scalar(val))
        else:
            listing = True
    return keys


def skill_keys(path):
    """{key: [skill, ...]} of the kernel skills and of the skills registered in the project of path."""
    base = Path(__file__).resolve().parents[2] / "skills" / "aibos"
    files = sorted(base.glob("*/SKILL.md")) if base.is_dir() else []
    project = project_of(path)
    if project is not None:
        files += sorted((project / ".claude" / "skills").glob("*/SKILL.md"))
    out = {}
    for f in files:
        for k in style_keys(f):
            out.setdefault(k, [])
            if f.parent.name not in out[k]:
                out[k].append(f.parent.name)
    return out


NEW_FILE = ("---\nsettings:\n  {key}: {value}\n---\n\n"
            "Dialog style of this vault (spec 02, Dialog-Stil). Only settings: above is read; this text explains it.\n")


def with_setting(text, key, value):
    """text of a style.md with key: value in settings: (line based, comments and other keys stay);
    a missing frontmatter or settings: is added. Raises Unreadable like parse_settings."""
    parse_settings(text)                            # unreadable: refuse before writing
    if not text.strip():
        return NEW_FILE.format(key=key, value=value)
    lines = text.splitlines()
    if lines[0].strip() != "---":
        return f"---\nsettings:\n  {key}: {value}\n---\n\n" + text
    end = next(i for i, line in enumerate(lines[1:], 1) if line.strip() == "---")
    start = next((i for i in range(1, end) if re.match(r"^settings:\s*(#.*)?$", lines[i])), None)
    if start is None:
        lines[end:end] = ["settings:", f"  {key}: {value}"]
        return "\n".join(lines) + "\n"
    stop = next((i for i in range(start + 1, end) if lines[i].strip() and not lines[i][0].isspace()), end)
    parent, child = key.split(".", 1) if "." in key else (None, key)
    for i in range(start + 1, stop):
        m = LINE.match(config.strip_comment(lines[i]))
        if m and m.group(2) == key:                 # trust.sync: ask
            lines[i] = f"{m.group(1)}{key}: {value}"
            return "\n".join(lines) + "\n"
        if m and parent and m.group(2) == parent and not m.group(3):   # trust: / sync: ask
            for j in range(i + 1, stop):
                n = LINE.match(config.strip_comment(lines[j]))
                if n and len(n.group(1)) <= len(m.group(1)):
                    break
                if n and n.group(2) == child:
                    lines[j] = f"{n.group(1)}{child}: {value}"
                    return "\n".join(lines) + "\n"
    lines[stop:stop] = [f"  {key}: {value}"]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# resolving
# ---------------------------------------------------------------------------

class Style:
    """Effective style settings of a directory: settings [(key, value, source)], warnings, notes."""

    def __init__(self, path):
        self.path = Path(os.path.realpath(path))
        self.settings = []
        self.warnings = []
        self.notes = []

    def value(self, key):
        for k, v, _ in self.settings:
            if k == key:
                return v
        return None

    def as_dict(self):
        return {"path": str(self.path),
                "settings": [{"key": k, "value": v, "source": s} for k, v, s in self.settings],
                "warnings": list(self.warnings), "notes": list(self.notes)}


def old_switches(path):
    """{verbose|yes: (value, file)} of the nearest rule Geführter Dialog — Schalter in @/@Rule/ (FL183)."""
    out = {}
    for ms in masterspaces(path):
        f = ms / "@Rule" / SWITCH_RULE
        if not f.is_file():
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for line in text.splitlines():
            m = SWITCH.match(line)
            if m and m.group(1) not in out:
                out[m.group(1)] = (m.group(2), f)
    return out


def resolve(path, cfg=None):
    """Style of path (spec 02, Dialog-Stil): deepest wins, defaults, trust.<name> from trust.general,
    warnings (FL181, FL182, FL191), old keys until v0.10 (FL176, FL183)."""
    st = Style(path)
    cfg = cfg or config.load(st.path)
    found = {}                                      # key -> (value, file), deepest first
    for ms in masterspaces(st.path):
        f = ms / STYLE_DIR / STYLE_FILE
        if not f.is_file():
            continue
        try:
            data = parse_settings(f.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, Unreadable) as e:
            st.warnings.append(f"{f}: frontmatter not readable ({e}), file ignored")
            continue
        for k, v in data.items():
            found.setdefault(k, (v, f))
    readers = skill_keys(st.path)
    trust_names = []                                # trust.<name> that apply, in order
    for k in sorted(found):
        v, f = found[k]
        m = TRUST_KEY.match(k)
        if k not in VALUES and not m:
            st.warnings.append(f"unknown key {k} in {f}, ignored")
        elif m and k != "trust.general" and k not in readers:
            st.warnings.append(f"{k} is read by no skill ({f})")
    for k in readers:
        if TRUST_KEY.match(k) and k != "trust.general" and k not in trust_names:
            trust_names.append(k)
    old = old_switches(st.path)
    root_sync = cfg.values.get("sync") if cfg.vault else None
    sync_file = cfg.source.get("sync")

    def pick(key, allowed):
        if key in found:
            v, f = found[key]
            if v in allowed:
                return v, str(f)
            st.warnings.append(f"{key}: {v} in {f} is not one of {', '.join(allowed)}; the default applies")
        return None

    got = pick("output", VALUES["output"])
    if got is None and "verbose" in old:
        v, f = old["verbose"]
        got = ("standard" if v == "an" else "brief", f"verbose: {v} in {f}")
    st.settings.append(("output", *(got or (DEFAULTS["output"], "default"))))
    got = pick("trust.general", VALUES["trust.general"])
    if got is None and "yes" in old:
        v, f = old["yes"]
        got = ("standard", f"yes: {v} in {f}")
    st.settings.append(("trust.general", *(got or (DEFAULTS["trust.general"], "default"))))
    general = st.value("trust.general")
    for k in trust_names:
        got = pick(k, TRUST_VALUES)
        if got is None and k == "trust.sync" and root_sync == "auto-push":
            got = ("auto", f"sync: auto-push in {sync_file}")
        st.settings.append((k, *(got or ("auto" if general == "high" else "ask", "from trust.general"))))
    for key in ("verbose", "yes"):
        if key in old:
            v, f = old[key]
            st.notes.append(f"{key}: {v} in {f} is still read until v0.10; move it to @/{STYLE_DIR}/{STYLE_FILE}.")
    if root_sync == "auto-push":
        st.notes.append(f"sync: auto-push in {sync_file} is still read until v0.10; "
                        f"move it to trust.sync in @/{STYLE_DIR}/{STYLE_FILE}.")
    return st


BLOCK_HEAD = "Dialog style of this project (settings: in @/@Style/style.md along the chain; the deepest wins)."
MEANING = (
    "output brief: report local steps briefly; standard: show plans and details; detailed: also commands and "
    "intermediate results. Always show questions, findings, errors and what comes before a step to the outside "
    "or a deletion.",
    "trust.general low: ask before every writing step and before checks and probes; standard: ask before every "
    "writing step; high: no question, also before push, publish and delete, like --yes; after a push name the "
    "commits of other sessions that went out.",
    "trust.<name>: applies only to the skill that names it in style: of its SKILL.md; auto runs without a "
    "question, ask shows the plan and asks.",
)


def block_lines(st):
    """Lines inside <aibos-style> (spec 02, Dialog-Stil, Block; FL180, FL192); they go into the id (FL188)."""
    out = [BLOCK_HEAD]
    out += [f"- {k}: {v} ({s})" for k, v, s in st.settings]
    out += list(MEANING)
    out += [f"Warning: {w}" for w in st.warnings]
    out += [f"Note: {n}" for n in st.notes]
    return out


def block(st):
    """Block <aibos-style> of the master context, after <aibos-kernel-skills>."""
    return "<aibos-style>\n" + "".join(f"{line}\n" for line in block_lines(st)) + "</aibos-style>\n"


# ---------------------------------------------------------------------------
# aibos --style [<path>] [--json]
# ---------------------------------------------------------------------------

def lines(st):
    """Lines of aibos --style: path, one line per key with value and source, warnings, notes."""
    out = [f"path           {st.path}"]
    out += [f"{k:<14} {v} ({s})" for k, v, s in st.settings]
    out += [f"warning        {w}" for w in st.warnings]
    out += [f"note           {n}" for n in st.notes]
    return out


def command(args):
    """aibos --style [<path>] [--json]: effective style settings, read only (spec 04; FL179, FL190)."""
    as_json = "--json" in args
    rest = [a for a in args if a != "--json"]
    if len(rest) > 1 or any(a.startswith("-") for a in rest):
        raise ui.Abort("usage: aibos --style [<path>] [--json]")
    path = rest[0] if rest else paths.cwd()
    if not os.path.isdir(path):
        raise ui.Abort(f"no such directory: {path}")
    cfg = config.load(path)
    if cfg.kind != "aibos":
        print(f"Kein AIBOS-Workspace: {path}", file=sys.stderr)
        return 1
    st = resolve(path, cfg)
    if as_json:
        print(json.dumps(st.as_dict(), ensure_ascii=False, indent=2))
    else:
        print("\n".join(lines(st)))
    return 0
