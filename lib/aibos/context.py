"""aibos --context - master context (spec 02): vault, chain, classes, output, id, part files.

Standard library only. Without activation (legacy mode) the calls go to ai-brain.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

from . import core
from . import config, elements, paths, style, version

LOAD, AVAILABLE, HIDDEN = 0, 1, 2                   # K2: order Laden < Verfuegbar < Verborgen
CLASS_NAMES = {LOAD: "load", AVAILABLE: "available", HIDDEN: "hidden"}
PART_LIMIT = 40000                                  # characters per part file (spec 02)
CACHE_DAYS = 7
HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")

LATER = {}


# ---------------------------------------------------------------------------
# classes and the master context
# ---------------------------------------------------------------------------

def own_class(name):
    """Class from the prefix of a name, None without prefix; @@ and @! before @."""
    if name.startswith("@!"):
        return HIDDEN
    if name.startswith("@@"):
        return AVAILABLE
    if name.startswith("@"):
        return LOAD
    return None


def chain(cwd):
    """Masterspaces D/@ from the vault root down to cwd (spec 02, Kette)."""
    return [d / "@" for d in reversed(config.chain_dirs(cwd)) if (d / "@").is_dir()]


def title(file):
    """First heading of a markdown file, the file name without heading."""
    try:
        with open(file, encoding="utf-8", errors="replace") as f:
            in_front = False
            for no, line in enumerate(f):
                line = line.rstrip("\n")
                if no == 0 and line.strip() == "---":
                    in_front = True
                    continue
                if in_front:
                    in_front = line.strip() != "---"
                    continue
                m = HEADING.match(line)
                if m:
                    return m.group(1)
    except OSError:
        pass
    return Path(file).stem


def classify(masterspace, skip=()):
    """{LOAD: [...], AVAILABLE: [...], HIDDEN: [...]} of the .md files below masterspace.

    K1 inherit, K2 strictest class on the path, K3 files directly in @/ load,
    K4 only .md; entries starting with '.' are skipped; skip names directories directly below
    masterspace that belong to no class (K7: @Style, v0.9, FL175).
    """
    found = {LOAD: [], AVAILABLE: [], HIDDEN: []}

    def walk(d, cls):
        try:
            entries = sorted(os.scandir(d), key=lambda e: e.name)
        except OSError:
            return
        for e in entries:
            if e.name.startswith("."):
                continue
            if e.is_dir(follow_symlinks=False):
                if d == masterspace and e.name in skip:
                    continue
                own = own_class(e.name)
                walk(e.path, cls if own is None else max(cls, own))
            elif e.is_file() and e.name.endswith(".md"):
                found[cls].append(Path(e.path))

    walk(masterspace, LOAD)
    return found


class Context:
    """Master context of one working directory in an activated vault."""

    def __init__(self, cwd):
        self.cwd = Path(os.path.realpath(cwd))      # physical: one id however cwd was reached
        self.cfg = config.load(self.cwd)
        self.vault = self.cfg.vault
        self.masterspaces = chain(self.cwd) if self.vault else []
        self.loaded, self.available, self.hidden = [], [], []
        pkgs = [list(elements.packages(ms)) for ms in self.masterspaces]
        nearest = {}                                # K6, F472: a package counts only in the nearest masterspace
        for i, ps in enumerate(pkgs):
            for p in ps:
                nearest[p.dir.name] = i
        for i, ms in enumerate(self.masterspaces):
            found = classify(ms, skip=(style.STYLE_DIR,))
            for p in pkgs[i]:                       # K6: knowledge of deployed packages, after @/
                if nearest.get(p.dir.name) != i:
                    continue
                if (p.dir / "knowledge").is_dir() and p.deployed("knowledge"):
                    k = classify(p.dir / "knowledge")
                    for cls in (LOAD, AVAILABLE, HIDDEN):
                        found[cls] = [f for f in found[cls] if p.dir / "knowledge" not in f.parents] + k[cls]
            self.loaded += found[LOAD]
            self.available += found[AVAILABLE]
            self.hidden += found[HIDDEN]
        self.texts = [p.read_text(encoding="utf-8", errors="replace") for p in self.loaded]
        self.titles = [title(p) for p in self.available]

    @property
    def style(self):
        """Effective dialog style of cwd (spec 02, Dialog-Stil), only in an A/W; computed once."""
        if self.mode != "aibos":
            return None
        if not hasattr(self, "_style"):
            self._style = style.resolve(self.cwd, self.cfg)
        return self._style

    @property
    def mode(self):
        """none, legacy, alt or aibos after the kind of the vault (spec 02, Arten von Vaults)."""
        return self.cfg.kind

    @property
    def project(self):
        """cwd if it has @/, else the nearest directory above with @/ (spec 02)."""
        return self.masterspaces[-1].parent if self.masterspaces else None

    @property
    def initialized(self):
        return (self.cwd / "@").is_dir()

    @property
    def id(self):
        """K5: cwd, paths and contents of the loaded files, paths of the available files and,
        in an A/W, the version of the kernel for the block of the kernel skills."""
        h = hashlib.sha256()
        h.update(f"cwd {self.cwd}\n".encode())
        for p, text in zip(self.loaded, self.texts):
            h.update(f"load {p}\n".encode())
            h.update(text.encode())
            h.update(b"\n")
        for p in self.available:
            h.update(f"available {p}\n".encode())
        if self.mode == "aibos":
            h.update(f"kernel-skills {version()}\n".encode())
            for prog, fwd in worker_lines(self.cwd):              # v0.7.3: FL119
                h.update(f"worker {prog} {fwd}\n".encode())
            for line in style.block_lines(self.style):            # v0.9: K5, FL188
                h.update(f"style {line}\n".encode())
            h.update(workspace_block(self).encode())
        return h.hexdigest()[:8]

    def render(self):
        ident = self.id
        out = [f'<aibos-context id="{ident}" files="{len(self.loaded)}" cwd="{self.cwd}" '
               f'version="{version()}">\n']
        for p, text in zip(self.loaded, self.texts):
            out.append(f'<aibos-file class="load" src="{p}">\n')
            out.append(text if text.endswith("\n") or not text else text + "\n")
            out.append("</aibos-file>\n")
        if self.available:
            out.append("<aibos-available>\n")
            out += [f"- {p} — {t}\n" for p, t in zip(self.available, self.titles)]
            out.append("</aibos-available>\n")
        if self.mode == "aibos":
            out.append(kernel_skills_block(self.cwd))
            out.append(style.block(self.style))      # v0.9: after the kernel skills (FL180)
            out.append(workspace_block(self))
        out.append(f'</aibos-context id="{ident}">\n')
        return "".join(out)


def kernel_skills():
    """Names of the kernel skills of the running kernel (skills/aibos/<name>/SKILL.md), sorted."""
    base = Path(__file__).resolve().parents[2] / "skills" / "aibos"
    return sorted(d.name for d in base.iterdir() if (d / "SKILL.md").is_file()) if base.is_dir() else []


def worker_lines(cwd):
    """Programs of workhorses the PreToolUse hook permits for cwd (spec 02, Freigabe, E2; v0.7.3, FL119);
    an error gives none, the master context must not fail on it."""
    from . import permit
    try:
        return permit.workers(cwd)
    except Exception:                               # noqa: BLE001
        return []


def kernel_skills_block(cwd=None):
    """Block <aibos-kernel-skills> of the master context: name and call per kernel skill; the
    descriptions come with the registered wrappers (spec 02, Block der Kernel-Skills; V0.6, memo 46);
    then the index of the documentation of the running kernel, if it has one (B23)."""
    fwd = core.forwarder_text()                     # / under Windows (W10)
    lines = ["<aibos-kernel-skills>\n",
             "Kernel skills of AIBOS (descriptions in the registered skills). A skill is triggered by\n",
             "/<name> or by a matching request of the user; load its instructions with the call, run\n",
             "alone as one Bash command (no cd, no ; && | around it: AIBOS permits only the call alone),\n",
             "and follow them.\n"]   # B17: a chained call is not permitted (spec 02, Freigabe, E3)
    lines += [f"- {n} — {fwd} --skill {n}\n" for n in kernel_skills()]
    workers = worker_lines(cwd) if cwd is not None else []
    if workers:                                     # v0.7.3: where the permitted workhorses are (R41, FL119)
        lines.append("Workers of this project (run alone as one Bash command: AIBOS permits the call alone):\n")
        lines += [f"- {prog} — {path}\n" for prog, path in workers]
    doc = Path(__file__).resolve().parents[2] / "doc" / "README.md"   # B23: where the docs are (V0.6, memo 143)
    if doc.is_file():
        lines.append(f"Documentation of this version (spec, tutorials; Read without a question): {doc}\n")
    lines.append("</aibos-kernel-skills>\n")
    return "".join(lines)


WORKSPACE_TEXT = {                                  # spec 02, Regel des Workspace (V0.6, memo 174)
    "auto-trust": ("This vault is an AIBOS workspace with sync: auto and trust.sync: auto. After a commit of your "
                   "own, start /aibos-sync for the vault root in a subagent without offering it, even if the user "
                   "did not ask for a sync, at most once per question package or phase; give the subagent the ids "
                   "of the commits you made in this session (from git log). It runs as a batch and reports \"sync "
                   "successful\" or a short error report that names conflict copies and commits of other sessions "
                   "that went out. Name commits that are not pushed when you finish."),   # v0.9, FL176, FL186; B82, B83
    "auto": ("This vault is an AIBOS workspace with sync: auto. After every commit, offer /aibos-sync for the "
             "project at once so that the remote holds a backup (push only after the user's yes). Name commits that are not "
             "pushed when you finish."),
    "manual": "This vault is an AIBOS workspace with sync: manual. /aibos-sync synchronizes it with its remotes on request.",
    "cloud": ("This vault is a Cloud-Drive: it lies in a cloud folder ({cloud}) that the cloud service "
              "replicates; the workspace sync of AIBOS is off. Plain git (commit, push, pull) stays allowed "
              "on the user's request."),                # F249, B39
}


def workspace_info(ctx):
    """(root, mode, cloud) of the vault of ctx as a workspace, or None (spec 06, Schlüssel sync:)."""
    from . import workspace
    if ctx.mode != "aibos" or ctx.vault is None:
        return None
    root = Path(ctx.vault)
    cloud = workspace.cloud_folder(root)
    if not cloud and not (root / workspace.FILE).is_file():
        return None
    mode, _ = workspace.sync_mode(root, ctx.cfg)
    return root, mode, cloud


def workspace_block(ctx):
    """Block <aibos-workspace> after the kernel skills; empty with off outside a cloud folder."""
    info = workspace_info(ctx)
    if info is None:
        return ""
    root, mode, cloud = info
    if cloud:
        text = WORKSPACE_TEXT["cloud"].format(cloud=cloud)
    elif mode in ("auto-push", "auto"):              # auto-push: read as auto until v0.10 (FL176)
        st = getattr(ctx, "style", None)
        text = WORKSPACE_TEXT["auto-trust" if st is not None and st.value("trust.sync") == "auto" else "auto"]
    elif mode == "manual":
        text = WORKSPACE_TEXT[mode]
    else:
        return ""
    return f"<aibos-workspace>\n{text}\n</aibos-workspace>\n"


def detached_message(ctx):
    """AIBOS-DETACHED when cwd lies in a subtree detached on this machine (F168), else None."""
    from . import workspace
    if ctx.vault is None:
        return None
    root = workspace.find_root(ctx.cwd) or Path(ctx.vault)
    try:
        rel = ctx.cwd.relative_to(root).as_posix()
    except ValueError:
        return None
    for e in workspace.local_entries(root) if (root / workspace.LOCAL).is_file() else []:
        if rel != "." and workspace.is_detached(rel, [e["path"]]):
            return (f"AIBOS-DETACHED: {e['path']} is detached on this machine (since {e.get('since', '?')}); "
                    f"only the placeholder is here.\n Before your first answer, tell the user and offer "
                    f"/aibos-attach {e['path']} to get it back.")
    return None


def sync_message(ctx):
    """With sync: auto or auto-push, fetch and merge the project of the session, never save (F185,
    F189, F230)."""
    from . import workspace
    if core.PLATFORM == "win32":                      # no AIBOS drive under Windows yet (FL16)
        return None
    info = workspace_info(ctx)
    if info is None or info[1] not in ("auto", "auto-push") or info[2] or ctx.project is None:
        return None
    d = Path(ctx.project)
    try:
        rel = d.relative_to(info[0]).as_posix()
    except ValueError:
        rel = None
    if rel and rel != "." and workspace.is_detached(rel, workspace.removed(info[0])):   # F241, F246
        return (f"AIBOS-SYNC: {d.name} was removed from the workspace on another computer. Tell the user "
                f"before your first work and offer /aibos-sync, which removes it here after a check.")
    if not (d / ".git").exists() or not workspace.origin_of(d):
        return None
    name = d.name
    branch = workspace.git(d, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if workspace.git(d, "rev-parse", "--abbrev-ref", "@{upstream}").returncode:
        return f"AIBOS-SYNC: {name} not updated: no upstream. Mention it to the user before your first work."
    before = workspace.git(d, "rev-parse", "HEAD").stdout.strip()
    state, why = workspace.update(workspace.Item(name, workspace.origin_of(d), branch, "."), d, copies=False)
    if state == "moved":
        n = workspace.git(d, "rev-list", "--count", f"{before}..HEAD").stdout.strip()
        return f"AIBOS-SYNC: {name} updated from origin/{branch} ({n} commits)."
    if state == "ok":
        return f"AIBOS-SYNC: {name} is up to date with origin/{branch}."
    return f"AIBOS-SYNC: {name} not updated: {why}. Mention it to the user before your first work."


# ---------------------------------------------------------------------------
# part files
# ---------------------------------------------------------------------------

def split(text, limit=PART_LIMIT):
    """Parts of at most limit characters, cut at line ends (a longer line is a part of its own)."""
    parts, cur, n = [], [], 0
    for line in text.splitlines(keepends=True):
        if cur and n + len(line) > limit:
            parts.append("".join(cur))
            cur, n = [], 0
        cur.append(line)
        n += len(line)
    if cur:
        parts.append("".join(cur))
    return parts


def clean_cache(keep):
    cache = paths.cache_dir()
    if not cache.is_dir():
        return
    limit = time.time() - CACHE_DAYS * 86400
    for d in cache.iterdir():
        if d.is_dir() and d.name != keep and d.stat().st_mtime < limit:
            shutil.rmtree(d, ignore_errors=True)


def write_parts(key, text):
    """Write the part files of text once per key under ~/.aibos/cache/<key>/; return their paths."""
    d = paths.cache_dir() / key
    if not (d / ".complete").is_file():
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        for i, part in enumerate(split(text), 1):
            core.write_text((d / f"part-{i}.md"), part)
        (d / ".complete").touch()
    os.utime(d)                                     # in use: not cleaned for another 7 days
    clean_cache(key)
    return sorted(d.glob("part-*.md"), key=lambda p: int(p.stem.split("-")[1]))


def load(ctx):
    """Write the part files of the master context once per id; return their paths."""
    return write_parts(ctx.id, ctx.render())


def load_message(ctx, parts):
    ident = ctx.id
    lines = [f"AIBOS-CONTEXT-LOAD id={ident} files={len(ctx.loaded)} parts={len(parts)} cwd={ctx.cwd}",
             "Read each of the following part files completely (Read tool), in order:"]
    lines += [f"   {p}" for p in parts]
    lines.append(f'The master context is loaded once </aibos-context id="{ident}"> '
                 f"(end of the last part) has been read.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# hooks (spec 02, Hooks)
# ---------------------------------------------------------------------------

def hook_input():
    """(cwd from the hook JSON on stdin or None, raw stdin)."""
    if sys.stdin is None or sys.stdin.isatty():
        return None, ""
    raw = sys.stdin.read()
    try:
        d = json.loads(raw or "{}").get("cwd")
    except (ValueError, AttributeError):
        d = None
    return (d if d and os.path.isdir(d) else None), raw


def hook_session_id(raw):
    """session_id of the hook JSON, or None."""
    try:
        sid = json.loads(raw or "{}").get("session_id")
    except (ValueError, AttributeError):
        return None
    return sid if isinstance(sid, str) and sid else None


def hook_source(raw):
    """source of the SessionStart JSON (startup, resume, clear, compact); startup without JSON."""
    try:
        return json.loads(raw or "{}").get("source") or "startup"
    except (ValueError, AttributeError):
        return "startup"


def uninitialized_message(ctx):
    choices = (f"(title, assistant, initialize or continue in the project {ctx.project})"
               if ctx.project else "(title, assistant, initialize)")
    return (f"PROJECT-UNINITIALIZED: {ctx.cwd} has no local masterspace (@/). Before your first\n"
            f"answer, call the skill /aibos-init (Skill tool) and follow it: it runs\n"
            f"`{core.forwarder_text()} --init \"{ctx.cwd}\" --plan`, shows the dialog \"Projekt initialisieren\"\n"
            f"{choices} and, after the user's choice,\n"
            f"runs {core.forwarder_text()} --init with --yes. Without that skill, do the same yourself: run the plan,\n"
            f"ask these questions, then run with --yes. Never answer a question of aibos yourself.\n"
            f"Give no other answer until the user decides.")


def incomplete_message(ctx, gaps):
    return (f"PROJECT-INCOMPLETE: {ctx.cwd} is an AIBOS project but lacks: "
            + ", ".join(g.text for g in gaps) + ".\n"
            f"Before your first answer, offer the user to complete it: call the skill /aibos-init\n"
            f"(Skill tool) for \"{ctx.cwd}\" and follow it (plan from --plan, after yes run with\n"
            f"--yes; never answer a question of aibos yourself).\n"
            f"If the user declines, continue normally and do not offer it again.")


def worktree_message(w):
    return (f"AIBOS-WORKTREE: this session runs in a git worktree on branch {w.branch}\n"
            f" ({w.root}), not in the chosen folder {w.chosen}.\n"
            f" Before your first work, tell the user in one sentence that results land on\n"
            f" branch {w.branch} and not in the chosen folder. After writing work (files\n"
            f" changed or committed), offer to merge the branch into {w.chosen}\n"
            f" instead of only reporting it as done.")


def mandatory_message(ctx, size, limit, with_assistant=False):
    ident = ctx.id
    if with_assistant:                              # v0.13.1: sentences after scope and assistant
        return (f"AIBOS-CONTEXT-MANDATORY: the master context of this project is too large\n"
                f" for direct injection ({size} > {limit} characters). Before your first\n"
                f" answer, read every part file listed below completely with the Read tool,\n"
                f" and load the assistant of this session (AIBOS-ASSISTANT below) as well.\n"
                f" Only after both, tell the user once, in the form the assistant prescribes\n"
                f" for it, \"Ermittle Scope\" and \"Scope ermittelt (id {ident}, {len(ctx.loaded)} Dateien)\".")
    return (f"AIBOS-CONTEXT-MANDATORY: the master context of this project is too large\n"
            f" for direct injection ({size} > {limit} characters). Before your first\n"
            f" answer, tell the user \"Ermittle Scope\", read every part file listed\n"
            f" below completely with the Read tool, then tell the user\n"
            f" \"Scope ermittelt (id {ident}, {len(ctx.loaded)} Dateien)\".")   # v0.11: Scope (FL229)


def check_message(ctx, sid=None):
    a = session_assistant(ctx, sid)
    msg = context_check_message(ctx, with_assistant=bool(a))
    return (msg + ("\n" + assistant_check_message(ctx, *a) if a else "") + workers_message(ctx)
            + style_low_message(ctx))


STYLE_LOW_TEXT = ("AIBOS-STYLE: trust.general is low. Before your first tool call for this prompt, even a "
                  "read-only one (ls, Read, Glob, Grep, git status), show the plan and ask, also when the "
                  "prompt itself asks for the check; only loading the master context and the assistant "
                  "comes before.")           # spec 02, Hooks (V0.9, memo 26: B84)


def style_low_message(ctx):
    """AIBOS-STYLE: the line of the UserPromptSubmit hook for trust.general: low (spec 02, Hooks)."""
    st = ctx.style
    return "\n" + STYLE_LOW_TEXT if st is not None and st.value("trust.general") == "low" else ""


def workers_message(ctx):
    """AIBOS-WORKERS: workhorses of lock.yaml in the chain missing on the machine (spec 07)."""
    from . import worker
    gone = worker.missing([ms.parent for ms in ctx.masterspaces])
    if not gone:
        return ""
    return ("\nAIBOS-WORKERS: missing " + ", ".join(f"{p} {v}" for p, v in gone)
            + f" — run {core.forwarder_text()} --fetch")


def context_check_message(ctx, with_assistant=False):
    ident = ctx.id
    if with_assistant:                              # v0.13.2: like the start message (v0.13.1)
        return (f"AIBOS-CONTEXT-CHECK: expected id={ident} (files={len(ctx.loaded)}, cwd={ctx.cwd}).\n"
                f" Before answering, verify that BOTH exact markers <aibos-context id=\"{ident}\"\n"
                f" and </aibos-context id=\"{ident}\"> are present in your context (memory or a\n"
                f" summary of earlier loading does not count). If not: run\n"
                f" `{core.forwarder_text()} --context --load \"{ctx.cwd}\"` via Bash and read every listed part file\n"
                f" completely with the Read tool, and load the assistant as well if its check\n"
                f" below says so. Only after both, tell the user once, in the form the assistant\n"
                f" prescribes for it, \"Ermittle Scope\" and \"Scope ermittelt (id {ident}, {len(ctx.loaded)} Dateien)\".\n"
                f" If both markers are present, do nothing.")
    return (f"AIBOS-CONTEXT-CHECK: expected id={ident} (files={len(ctx.loaded)}, cwd={ctx.cwd}).\n"
            f" Before answering, verify that BOTH exact markers <aibos-context id=\"{ident}\"\n"
            f" and </aibos-context id=\"{ident}\"> are present in your context (memory or a\n"
            f" summary of earlier loading does not count). If not: tell the user\n"
            f" \"Ermittle Scope\", run `{core.forwarder_text()} --context --load \"{ctx.cwd}\"` via Bash, read every\n"
            f" listed part file completely with the Read tool, then tell the user\n"
            f" \"Scope ermittelt (id {ident}, {len(ctx.loaded)} Dateien)\". If both markers are present, do nothing.")


# ---------------------------------------------------------------------------
# assistant of the session (spec 02, Assistent der Session)
# ---------------------------------------------------------------------------

def project_of(path):
    """Nearest directory with @/ at or above path, up to the vault root; None if there is none."""
    p = Path(os.path.realpath(path))
    root = config.vault_root(p)
    if root is None:
        return None
    for d in [p, *p.parents]:
        if (d / "@").is_dir():
            return d
        if d == root:
            break
    return None


def marker_applies(ctx, m):
    """The marker counts only in the project it was written in (spec 02; V0.6, memos 33, 45)."""
    return bool(m) and project_of(m.get("cwd") or "") == project_of(ctx.cwd)


def assistant_of_session(ctx, source, sid):
    """(name or none, origin) for the SessionStart hook; writes or updates the marker.
    startup, clear: assignment of the project; resume, compact: the marker if it belongs to the
    project of cwd (if missing: assignment, marker created; another project: assignment, marker
    unchanged). Not initialized folders get no assistant."""
    from . import session as marker
    if not ctx.initialized:
        return "none", None
    name, src = ctx.cfg.assignment
    origin = f"project {src}" if src else "project"
    if sid is None or not marker.ID.match(sid):
        return name, origin
    if source == "startup":
        marker.clean()
    if source in ("resume", "compact"):
        m = marker.read(sid)
        if m and not marker_applies(ctx, m):
            return name, origin
        if m:
            marker.write(sid, m.get("cwd") or ctx.cwd, m["assistant"])      # used
            return m["assistant"], "session"
    marker.write(sid, ctx.cwd, name)
    return name, origin


def session_assistant(ctx, sid):
    """(name, version) of the assistant of the session for the UserPromptSubmit hook, or None:
    the marker, else the assignment of the project; nothing is written."""
    from . import assistant, session as marker
    from .ui import Abort
    if not ctx.initialized:
        return None
    m = marker.read(sid) if sid and marker.ID.match(sid) else None
    name = m["assistant"] if marker_applies(ctx, m) else ctx.cfg.assignment[0]
    if name == "none":
        return None
    try:
        name, (_, meta) = assistant.resolve(ctx, name)
    except Abort:
        return None
    from .registry import version_of
    return name, version_of(meta)


def assistant_check_message(ctx, name, ver):
    return (f"AIBOS-ASSISTANT-CHECK: expected assistant={name} version={ver}.\n"
            f" Verify that BOTH markers <aibos-assistant name=\"{name}\" and\n"
            f" </aibos-assistant name=\"{name}\"> are present in your context. If not: run\n"
            f" `{core.forwarder_text()} --context --assistant {name} --load \"{ctx.cwd}\"` via Bash, read every\n"
            f" listed part file completely, and continue in this role.")


def assistant_lines(ctx, name, origin):
    """Lines of the SessionStart hook for the assistant name (not none): inline or part files."""
    from . import assistant
    from .ui import Abort
    try:
        name, (_, meta) = assistant.resolve(ctx, name)
    except Abort:
        return [f"AIBOS-WARNING: assistant {name} not found, continuing without assistant"]
    try:
        text = assistant.render(ctx, name)
    except Abort as e:
        return [f"AIBOS-WARNING: assistant {name}: {e}; continuing without assistant"]
    title_ = meta.get("title", name)
    limit = ctx.cfg.inline_limit
    if len(text) <= limit:
        return [f"AIBOS-ASSISTANT (assistant of this session, from {origin}):",
                " Take on this role for the whole session. In your first answer, confirm",
                f" briefly \"{title_} aktiv\" (and mention the model wish, if any).",
                text.rstrip("\n")]
    ver, parts = assistant.load_parts(ctx, name, text)
    return [f"AIBOS-ASSISTANT-MANDATORY: the assistant {name} of this session (from {origin}) is too",
            f" large for direct injection ({len(text)} > {limit} characters). Before your first",
            " answer, read every part file listed below completely with the Read tool, take on",
            f" this role for the whole session and confirm briefly \"{title_} aktiv\" (and",
            " mention the model wish, if any).",
            assistant.load_message(name, ver, parts)]


def session(ctx, source="startup", sid=None):
    """SessionStart: warnings, AIBOS-WORKTREE, PROJECT-UNINITIALIZED or (at startup, not in a
    worktree) PROJECT-INCOMPLETE, master context inline or part files, then the assistant."""
    from . import project, registry
    out = [f"AIBOS-WARNING: {w}" for w in ctx.cfg.warnings]
    if ctx.initialized:                             # registration for the next chat (spec 03)
        s = registry.Sync(ctx)
        out += [f"AIBOS-WARNING: {p}" for p in s.problems]
        if s:
            s.apply()
            out.append(f"AIBOS-SKILLS: {s.summary()} — effective from the next chat")
    wt = project.worktree(ctx.cwd)
    if wt:
        out.append(worktree_message(wt))
    gone = detached_message(ctx)                    # F168: a placeholder is no project to initialize
    if gone:
        out.append(gone)
    elif not ctx.initialized:
        out.append(uninitialized_message(ctx))
    elif source == "startup" and not wt:            # consistency check, first start only (spec 02)
        gaps = project.check(ctx.cwd)
        if gaps:
            out.append(incomplete_message(ctx, gaps))
    if source == "startup" and not wt and not gone and ctx.initialized:
        try:
            msg = sync_message(ctx)                 # F185: fast-forward only, nothing can be lost
        except Exception as e:                      # noqa: BLE001 - a hook never fails the session
            msg = f"AIBOS-SYNC: not updated: {type(e).__name__}: {e}"
        if msg:
            out.append(msg)
    name, origin = assistant_of_session(ctx, source, sid)
    a_lines = assistant_lines(ctx, name, origin) if name != "none" else []
    with_assistant = bool(a_lines) and a_lines[0].startswith("AIBOS-ASSISTANT")
    text = ctx.render()
    limit = ctx.cfg.inline_limit
    if len(text) <= limit:
        out.append("AIBOS-CONTEXT (loaded automatically by SessionStart hook):")
        out.append(text.rstrip("\n"))
    else:
        out.append(mandatory_message(ctx, len(text), limit, with_assistant))
        out.append(load_message(ctx, load(ctx)))
    if name != "none":
        out += a_lines
        out += start_lines(ctx, name, source)       # v0.13: step 8a, every source
    msg = ticket_message(ctx, name)                 # v0.7.1: every source, also compact (F386)
    if msg:
        out.append(msg)
    return "\n".join(out)


def start_lines(ctx, name, source):
    """Step 8a of the SessionStart hook (v0.13): the start command of the assistant of the session,
    if it has one (spec 02, Hooks; spec 03, Startbefehl). An error never fails the hook."""
    from . import assistant
    from .ui import Abort
    try:
        name, (_, meta) = assistant.resolve(ctx, name)
    except Abort:
        return []                                   # assistant_lines has warned already
    cmd = assistant.start_command(meta)
    if cmd is None:
        return []
    try:
        return assistant.run_start(ctx, name, cmd, source, ctx.cfg.start_timeout)
    except Exception as e:                          # noqa: BLE001 - a hook never fails the session
        paths.log("--session", ctx.cwd, f"start of assistant {name} failed: {type(e).__name__}: {e}")
        return [f"AIBOS-WARNING: start of assistant {name} not run: {type(e).__name__}: {e}"]


def ticket_message(ctx, name):
    """AIBOS-TICKET: open tickets in the mailbox for the packages of the session (spec 02, Ausgabe);
    an error only suppresses the line (it goes to the log)."""
    from . import assistant, ticket
    from .ui import Abort
    try:
        folder = None
        if name != "none":
            try:
                name, (folder, _) = assistant.resolve(ctx, name)
            except Abort:
                folder = None
        packages = ticket.session_packages(ctx.cwd, folder, name)
        return ticket.session_message(ctx.cfg.vault, packages, core.forwarder_text())
    except Exception as e:                          # noqa: BLE001 - a hook never fails the session
        paths.log("--session", ctx.cwd, f"aibos --context --session: AIBOS-TICKET failed: {e}")
        return ""


# ---------------------------------------------------------------------------
# legacy mode and command line
# ---------------------------------------------------------------------------

def legacy(cmd, cwd, stdin=""):
    """Without activation aibos --context behaves like ai-brain (spec 02, Legacy-Modus)."""
    brain = shutil.which("ai-brain")
    if cmd == "--id":
        out = core.run([brain, "--id"], capture_output=True, text=True, cwd=cwd).stdout.strip() \
            if brain else ""
        print(f"{out} mode=legacy" if out.startswith("id=") else f"id=- files=0 cwd={cwd} mode=legacy")
        return 0
    if not brain:
        return 0
    r = core.run([brain, cmd], input=stdin, text=True, capture_output=True, cwd=cwd)
    sys.stdout.write(r.stdout)
    return 0


USAGE = ("usage: aibos --context [<path>] | --session | --advise | --permit | --load [<path>] | --id [<path>]"
         " | --list [<path>] | --sync [--yes|--plan] | --assistant <name> [--load [<path>]] | --assistants"
         " | --assignment [<path>] [--session <id>]")


def main(argv):
    core.stdio_utf8()                               # hook JSON and output in UTF-8 (W12)
    if argv and argv[0] in LATER:
        print(f"aibos --context {argv[0]}: not implemented yet (step {LATER[argv[0]]})", file=sys.stderr)
        return 2
    cmd = argv[0] if argv else ""
    if cmd == "--sync" and argv[1:] in ([], ["--yes"], ["--plan"]):
        from . import registry, ui
        if argv[1:] == ["--plan"]:
            ui.MODE = "plan"
        return registry.register(paths.cwd(), yes=argv[1:] == ["--yes"])
    if cmd == "--assistants" and len(argv) == 1 or cmd == "--assistant" and (
            len(argv) == 2 or len(argv) in (3, 4) and argv[2] == "--load"):
        return assistant_cmd(argv)
    if cmd == "--assignment":
        return assignment_cmd(argv[1:])
    if cmd == "--permit" and len(argv) == 1:      # PreToolUse hook (spec 02, Freigabe)
        from . import permit
        return permit.main()
    if cmd in ("--session", "--advise") and len(argv) == 1:
        try:
            return hook(cmd)
        except Exception as e:                      # noqa: BLE001 - a hook never breaks the session
            return hook_failed(cmd, e)
    if cmd not in ("--context", "--load", "--id", "--list") or len(argv) > 2:
        print(USAGE, file=sys.stderr)
        return 1
    cwd = os.path.abspath(argv[1]) if len(argv) == 2 else paths.cwd()
    if not os.path.isdir(cwd):
        print(f"aibos --context: {cwd} is not a directory", file=sys.stderr)
        return 1
    ctx = Context(cwd)
    if cmd == "--list":
        from .skills import listing
        print("\n".join(listing(ctx)))
        return 0
    if ctx.mode in ("none", "alt"):
        if cmd == "--id":
            if ctx.mode == "alt" and ctx.cfg.alt:       # Altbindung: mode none, message on stderr (FL137)
                from . import legacy as old
                print(old.alt_message(ctx.cfg.source["alt"].parent.parent, ctx.cfg.alt), file=sys.stderr)
            print(f"id=- files=0 cwd={ctx.cwd} mode=none")
        else:
            print("aibos --context: not in an AIBOS workspace, no master context", file=sys.stderr)
        return 0
    if ctx.mode == "legacy":
        return legacy(cmd, cwd)
    for w in ctx.cfg.warnings:
        print(f"aibos --context: warning: {w}", file=sys.stderr)
    if cmd == "--id":
        print(f"id={ctx.id} files={len(ctx.loaded)} cwd={ctx.cwd} mode=aibos-{version()}")
    elif cmd == "--context":
        sys.stdout.write(ctx.render())
    else:
        print(load_message(ctx, load(ctx)))
    return 0


def assistant_cmd(argv):
    """--assistant <name>: context of an assistant; --assistants: assistants of the chain (spec 03);
    --assistant <name> --load [<path>]: part files, for <path> like the hook names it (V0.6, B6)."""
    from . import assistant
    from .ui import Abort
    cwd = os.path.abspath(argv[3]) if len(argv) == 4 else paths.cwd()
    if not os.path.isdir(cwd):
        print(f"aibos --context: {cwd} is not a directory", file=sys.stderr)
        return 1
    ctx = Context(cwd)
    if ctx.mode != "aibos":
        print("aibos --context: assistants need a vault activated with AIBOS (aibos --activate)", file=sys.stderr)
        return 1
    try:
        if argv[0] == "--assistants":
            print("\n".join(assistant.available_lines(*assistant.assistants(ctx), cwd=ctx.cwd)))
        elif argv[2:3] == ["--load"]:
            name, _ = assistant.resolve(ctx, argv[1])
            ver, parts = assistant.load_parts(ctx, name)
            print(assistant.load_message(name, ver, parts))
        else:
            sys.stdout.write(assistant.render(ctx, argv[1], strict=True))
    except Abort as e:
        print(f"*** aibos --context {argv[0]}: {e}", file=sys.stderr)
        return 1
    return 0


def assignment_cmd(args):
    """--assignment [<path>] [--session <id>]: assistant=<name|none> from=<config.yaml|session|->
    (spec 02); with --session the assistant of the session from its marker, if there is one."""
    from . import session
    sid, rest = None, list(args)
    if "--session" in rest:
        i = rest.index("--session")
        if i + 1 >= len(rest):
            print(USAGE, file=sys.stderr)
            return 1
        sid = rest[i + 1]
        del rest[i:i + 2]
    if len(rest) > 1 or any(r.startswith("--") for r in rest):
        print(USAGE, file=sys.stderr)
        return 1
    cwd = os.path.abspath(rest[0]) if rest else paths.cwd()
    if not os.path.isdir(cwd):
        print(f"aibos --context: {cwd} is not a directory", file=sys.stderr)
        return 1
    if sid is not None:
        try:
            marker = session.read(sid)
        except session.BadId as e:
            print(f"*** aibos --context --assignment: {e}", file=sys.stderr)
            return 1
        if marker and project_of(marker.get("cwd") or "") == project_of(cwd):
            print(f"assistant={marker['assistant']} from=session")
            return 0
    cfg = config.load(cwd)
    name, source = cfg.assignment if cfg.kind == "aibos" else ("none", None)
    print(f"assistant={name} from={source or '-'}")
    return 0


HOOK_CWD = None                                     # cwd of the running hook, for hook_failed


def hook_failed(cmd, e):
    """A failing hook: a line in the log; AIBOS-WARNING only in an A/W (spec 02, Hooks; V0.6, memo 45)."""
    cwd = HOOK_CWD or paths.cwd()
    paths.log(cmd, cwd, f"aibos --context {cmd} failed: {e}")
    try:
        inside = config.load(cwd).kind == "aibos"
    except Exception:                               # noqa: BLE001
        inside = False
    if inside:
        print(f"AIBOS-WARNING: aibos --context {cmd} failed: {e}")
    return 0


def hook(cmd):
    global HOOK_CWD
    given, raw = hook_input()
    cwd = given or paths.cwd()
    HOOK_CWD = cwd
    ctx = Context(cwd)
    if ctx.mode in ("none", "alt"):                 # outside an A/W nothing (spec 02)
        return 0
    if ctx.mode == "legacy":
        return legacy(cmd, cwd, raw)
    sid = hook_session_id(raw)
    print(session(ctx, hook_source(raw), sid) if cmd == "--session" else check_message(ctx, sid))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
