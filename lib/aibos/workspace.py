"""aibos --workspace: the projects of a workspace as git checkouts (spec 06, Workspaces; V0.4, memos
10, 12, 18, 57; V0.6, memos 163-177).

A workspace is a vault root with .aibos/workspace.yaml listing repos with revision and path. They
are cloned nested below the root, parents before children, and excluded in the repo above, with a
commit of only that line (I9). attach binds a workspace to this machine, sync reconciles the tree
with the remotes: it moves a branch only by fast-forward and never drops changes (P4); a tag or a
commit is checked out as the local branch ws/<revision>, never as a detached HEAD.
"""

from __future__ import annotations

import contextlib
import datetime
import io
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from . import config, legacy, paths, project, ui
from .ui import Abort, Plan, say, warn

FILE = Path(".aibos") / "workspace.yaml"
LOCAL = Path(".aibos") / "workspace.local.yaml"
LOCAL_HEAD = "# written by AIBOS (workspace), do not edit\n"
PARALLEL = 4                                        # v0.8: fetch and push four repos at once (F477)
AUTO_PUSH_REFUSED = "trust.sync: auto needs an AIBOS-Drive (workspace.yaml) outside a cloud folder"   # v0.9, FL189
CLOUD = ("Library/CloudStorage", "Library/Mobile Documents", "Dropbox")   # spec 06, Schlüssel sync:
USAGE = ("usage: aibos --workspace attach <repo> [<vault-folder>] | attach <path> | sync [<path>] [--group <g> | --only]"
         " [--accept-deletion <path>] | sync [<path>] --auto-push on|off | history <path> [--deleted] | restore <path> [--at <time>]"
         " | detach [<path>] | remove <path> | rename <path> <new-name> [--accept-name] | status [<path>] | freeze [<path>]")


@dataclass
class Item:
    name: str
    url: str
    revision: str
    path: str
    groups: list = field(default_factory=list)

    @property
    def depth(self):
        return len(Path(self.path).parts)


def git(p, *args):
    return project.git(p, *args)


# ---------------------------------------------------------------------------
# workspace.yaml, workspace.local.yaml
# ---------------------------------------------------------------------------

def find_root(start):
    """The nearest directory at or above start with .aibos/workspace.yaml, or None."""
    p = Path(os.path.realpath(start))
    for d in [p, *p.parents]:
        if (d / FILE).is_file():
            return d
        if d.name.startswith("§"):
            break
    return None


def load(root):
    """[Item] of root/.aibos/workspace.yaml, checked (spec 06), parents before children (F155);
    import is reported and passed over."""
    import yaml
    f = Path(root) / FILE
    try:
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise Abort(f"{f}: {e}")
    if not isinstance(data, dict):
        raise Abort(f"{f}: expected a mapping with projects")
    remotes = data.get("remotes") or {}
    items, seen = [], set()
    for i, p in enumerate(data.get("projects") or [], 1):
        where = f"{f}: project {i}"
        if not isinstance(p, dict):
            raise Abort(f"{where} is not a mapping")
        name = p.get("name")
        if not name or name in seen:
            raise Abort(f"{where}: name missing or not unique")
        seen.add(name)
        if ("remote" in p) == ("repo" in p):
            raise Abort(f"{where} ({name}): exactly one of remote and repo")
        if "remote" in p:
            if p["remote"] not in remotes:
                raise Abort(f"{where} ({name}): unknown remote {p['remote']}")
            url = str(remotes[p["remote"]]).rstrip("/") + "/" + name
        else:
            url = str(p["repo"])
        rev, path = str(p.get("revision") or ""), str(p.get("path") or "")
        if not rev:
            raise Abort(f"{where} ({name}): revision missing")
        if not path or os.path.isabs(path) or ".." in Path(path).parts:
            raise Abort(f"{where} ({name}): path must be relative, below the root, without ..")
        if "import" in p:
            warn(f"{where} ({name}): import has no effect, passed over")
        groups = p.get("groups") or []
        items.append(Item(name, url, rev, path, list(groups) if isinstance(groups, list) else [groups]))
    return sorted(items, key=lambda i: i.depth)        # stable: same depth keeps the file order


def selected(items, groups):
    """Without groups all items; with groups the items of these groups and those without a group."""
    if not groups:
        return items
    return [i for i in items if not i.groups or set(i.groups) & set(groups)]


def detached(root):
    """Paths (relative, posix) detached on this machine (.aibos/workspace.local.yaml, F164)."""
    f = Path(root) / LOCAL
    if not f.is_file():
        return []
    import yaml
    try:
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        warn(f"{f}: {e}; read as empty")
        return []
    return [str(e.get("path")) for e in data.get("detached") or [] if isinstance(e, dict) and e.get("path")]


def is_detached(path, gone):
    p = Path(path)
    return any(p == Path(d) or Path(d) in p.parents for d in gone)


def under(item, rel):
    """True if the item lies at or below rel (relative to the root, '.' = everything)."""
    if rel in ("", "."):
        return True
    p, r = Path(item.path), Path(rel)
    return p == r or r in p.parents


def removed_entries(root):
    """Entries of removed: in workspace.yaml (spec 06, remove; F239, F244)."""
    import yaml
    f = Path(root) / FILE
    if not f.is_file():
        return []
    try:
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError:
        return []
    return [e for e in data.get("removed") or [] if isinstance(e, dict) and e.get("path")]


def removed(root):
    """Paths (relative, posix) removed from the workspace."""
    return [str(e["path"]) for e in removed_entries(root)]


def move_entries(root, rel, to_removed, message):
    """Move the entries at or below rel between projects: and removed: of workspace.yaml and commit
    only it (F239, F242, F244). The file is written anew; comments in it are not kept (F257)."""
    import yaml
    f = Path(root) / FILE
    old = f.read_text(encoding="utf-8")
    data = yaml.safe_load(old) or {}
    src, dst = ("projects", "removed") if to_removed else ("removed", "projects")
    moving = [e for e in data.get(src) or [] if under(Item("", "", "", str(e.get("path", ""))), rel)]
    if not moving:
        return []
    data[src] = [e for e in data.get(src) or [] if e not in moving]
    today = datetime.date.today().isoformat()
    for e in moving:
        e = dict(e)
        if to_removed:
            e["since"] = today
        else:
            e.pop("since", None)
        data.setdefault(dst, [])
        data[dst] = (data[dst] or []) + [e]
    if not data.get("removed"):
        data.pop("removed", None)
    body = yaml.safe_dump(data, sort_keys=False, allow_unicode=True, default_flow_style=False)
    f.write_text(body, encoding="utf-8")
    try:
        load(root)
    except Abort as e:
        f.write_text(old, encoding="utf-8")
        raise Abort(f"{FILE} not changed: the result could not be read ({e})")
    git(root, "add", "--", str(FILE))
    r = git(root, "commit", "-q", "-m", message, "--", str(FILE))
    if r.returncode:
        warn(f"commit in {root} failed ({(r.stderr or r.stdout).strip()}); commit workspace.yaml by hand")
    return moving


def removed_upstream(root):
    """Paths of removed: in workspace.yaml at the upstream of the vault root: a removal on another
    computer counts in the same sync that brings it (F241). Fetching is what sync does anyway."""
    if not origin_of(root) or git(root, "rev-parse", "--abbrev-ref", "@{upstream}").returncode:
        return []
    git(root, "fetch", "-q", "origin")
    r = git(root, "show", f"@{{upstream}}:{FILE.as_posix()}")
    if r.returncode:
        return []
    import yaml
    try:
        data = yaml.safe_load(r.stdout) or {}
    except yaml.YAMLError:
        return []
    return [str(e["path"]) for e in data.get("removed") or [] if isinstance(e, dict) and e.get("path")]


def dropped_paths(root):
    """Paths removed from the workspace for this sync: removed: here and at the upstream of the vault
    root (F258); a local, unpushed change of workspace.yaml wins for the paths it lists in projects:
    (B37: a project taken back with attach is not removed again before its commit is pushed)."""
    up = set(removed_upstream(root))
    if up and git(root, "log", "--format=%h", "@{upstream}..HEAD", "--", FILE.as_posix()).stdout.strip():
        up -= {i.path for i in load(root)}
    return set(removed(root)) | up


def late_clones(root, rel, groups, known, dropped, gone):
    """B38: after step 3 the merged workspace.yaml may name projects that were not in the plan
    (added or taken back on another computer): clone them now and make them runnable."""
    cloned, failed = [], []
    for item in selected(load(root), groups):
        if item.path in known or not under(item, rel) or is_detached(item.path, gone):
            continue
        if is_detached(item.path, removed(root)) or (root / item.path).exists():
            continue
        try_clone(item, root / item.path, cloned, failed)
    for d in cloned:
        runnable(d)


def removed_here(root, rel=".", gone=(), dropped=None):
    """Paths of removed: (here or at the upstream) whose folder is still on this machine, at or
    below rel, outermost only."""
    out = []
    if dropped is None:
        dropped = set(removed(root)) | set(removed_upstream(root))
    for p in sorted(dropped, key=lambda x: len(Path(x).parts)):
        if not (Path(root) / p).exists() or is_detached(p, gone):
            continue
        if not under(Item("", "", "", p), rel) or any(is_detached(p, [o]) for o in out):
            continue
        out.append(p)
    return out


def remove_steps(plan, root, rel, gone, dropped=None):
    """Step 1 of sync: a project removed on another computer goes here too, after the check of
    detach (F241, F245); with obstacles it stays and is named."""
    for p in removed_here(root, rel, gone, dropped):
        d = Path(root) / p
        found = check_all(d)
        if found:
            why = "; ".join(f"{Path(r).relative_to(root).as_posix()}: {', '.join(w)}" for r, w in found.items())
            plan.add(f"note: {p}: removed from the workspace on another computer, kept here: {why}")
            continue

        def run(d=d, p=p):
            target = to_trash(d)
            report(p, "removed (removed on another computer)", f"moved to {target}")
        plan.add(f"remove {p} (removed on another computer), checked: nothing is lost", run)


# ---------------------------------------------------------------------------
# key sync:, cloud folders
# ---------------------------------------------------------------------------

def cloud_folder(path):
    """The cloud service whose folder holds path, or None (spec 06; V0.6, memo 174: F188)."""
    p = Path(os.path.realpath(path))
    home = Path(os.path.realpath(paths.home()))
    for c in CLOUD:
        base = home / c
        if p == base or base in p.parents:
            return c.split("/")[-1]
    return None


def sync_mode(root, cfg=None):
    """(mode, reason) for the vault root: auto-push, auto, manual or off (F183, F188; v0.8: FL130)."""
    cloud = cloud_folder(root)
    if cloud:
        return "off", f"the vault lies in a cloud folder ({cloud})"
    cfg = cfg or config.load(root)
    value = cfg.values.get("sync")
    if value:
        return value, f"sync: {value} in {cfg.source.get('sync')}"
    if (Path(root) / FILE).is_file():
        return "auto", "default with workspace.yaml"
    return "off", "no workspace.yaml"


# ---------------------------------------------------------------------------
# one project: clone, exclusion, update
# ---------------------------------------------------------------------------

def kind(d, rev):
    """branch or commit (tag or SHA) of a revision in the clone d."""
    if git(d, "rev-parse", "--verify", "-q", f"refs/remotes/origin/{rev}").returncode == 0:
        return "branch"
    return "commit"


def exclude(d):
    """Exclude d in the repo above and commit only that line (spec 05 S4, I9)."""
    pr = project.parent_repo(d)
    if pr is None or pr.ignored:
        return
    gi = pr.root / ".gitignore"
    have = gi.read_text(encoding="utf-8") if gi.is_file() else ""
    gi.write_text(have + ("" if not have or have.endswith("\n") else "\n") + f"/{pr.rel}/\n", encoding="utf-8")
    git(pr.root, "add", "--", ".gitignore")
    r = git(pr.root, "commit", "-q", "-m", f"AIBOS: {pr.rel} als Projekt des Workspace ausgeschlossen",
            "--", ".gitignore")
    if r.returncode:
        warn(f"commit in {pr.root} failed ({(r.stderr or r.stdout).strip()}); commit the exclusion by hand")


def clone(item, d):
    d.parent.mkdir(parents=True, exist_ok=True)
    r = git(d.parent, "clone", "-q", item.url, d.name)
    if r.returncode:
        raise Abort(f"cannot clone {item.url}: {r.stderr.strip()}")
    if kind(d, item.revision) == "branch":
        cur = git(d, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        if cur != item.revision:
            git(d, "checkout", "-q", "-b", item.revision, f"origin/{item.revision}")
    else:
        sha = git(d, "rev-parse", "--verify", "-q", f"{item.revision}^{{commit}}").stdout.strip()
        if not sha:
            raise Abort(f"{item.name}: revision {item.revision} not found in {item.url}")
        git(d, "checkout", "-q", "-b", f"ws/{item.revision}", sha)
    exclude(d)


def origin_of(d):
    return git(d, "remote", "get-url", "origin").stdout.strip()


GITHUB_SSH = re.compile(r"^(?:ssh://)?git@github\.com[:/]")


def norm_url(u):
    """B40, F264: git@github.com:<o>/<r>(.git), ssh://git@github.com/<o>/<r> and
    https://github.com/<o>/<r>(.git) are the same repo (aibex-aios is no longer aibex-aibos since 0.8)."""
    u = u.strip().rstrip("/").removesuffix(".git").removeprefix("file://")
    u = GITHUB_SSH.sub("https://github.com/", u)
    return legacy.url(u)


def same_repo(a, b):
    return norm_url(a) == norm_url(b)


def conflict(item, d):
    """Why d cannot be updated as item, or None."""
    if not (d / ".git").exists():
        return "the folder exists and is not a git repo"
    if not same_repo(origin_of(d), item.url):
        return f"origin is {origin_of(d)}, not {item.url}"
    return None


def host():
    """<user>@<machine> for commit messages and conflict copies (F235, H38)."""
    import socket
    r = subprocess.run(["scutil", "--get", "LocalHostName"], capture_output=True, text=True) \
        if Path("/usr/sbin/scutil").exists() else None
    name = r.stdout.strip() if r is not None and r.returncode == 0 else ""
    import getpass
    return f"{getpass.getuser()}@{name or socket.gethostname().split('.')[0]}"


def git_bytes(d, *args):
    return subprocess.run(["git", "-C", str(d), *args], capture_output=True).stdout


def copy_name(path, day):
    """<Name> (Konflikt <Rechner> <JJJJ-MM-TT>).<Endung> (F227, F235)."""
    p = Path(path)
    stem, suffix = (p.stem, p.suffix) if p.suffix else (p.name, "")
    return (p.parent / f"{stem} (Konflikt {host()} {day}){suffix}").as_posix()


def resolve(d):
    """Resolve the conflicts of a stopped merge: the remote version wins, the local one stays as a
    conflict copy; deleted against changed keeps the changed one (F227, F233). [copies]"""
    day = datetime.date.today().isoformat()
    copies = []
    for path in git(d, "diff", "--name-only", "--diff-filter=U").stdout.splitlines():
        stages = {line.split()[2] for line in git(d, "ls-files", "-u", "--", path).stdout.splitlines()}
        if "2" in stages and "3" in stages:
            copy = copy_name(path, day)
            (d / copy).write_bytes(git_bytes(d, "show", f":2:{path}"))
            git(d, "checkout", "--theirs", "--", path)
            git(d, "add", "--", path, copy)
            copies.append(copy)
        elif "3" in stages:
            git(d, "checkout", "--theirs", "--", path)
            git(d, "add", "--", path)
        else:
            git(d, "checkout", "--ours", "--", path)
            git(d, "add", "--", path)
    return copies


def fetch(d):
    return git(d, "fetch", "-q", "--tags", "origin")


def prefetch(targets, root, fetched):
    """v0.8 (F477): git fetch for up to PARALLEL repos at once, before the merges, which run one
    after the other; only repos that update() would fetch (no conflict with workspace.yaml)."""
    dirs = []
    for item in targets:
        d = root if item.path == "." else root / item.path
        if (d / ".git").exists() and not conflict(item, d):
            dirs.append(d)
    with ThreadPoolExecutor(PARALLEL) as ex:
        for d, r in zip(dirs, ex.map(fetch, dirs)):
            fetched[d] = r


def update(item, d, copies=True, fetched=None):
    """Bring d to the revision of item (spec 06, sync, step 3): fast-forward, else merge; with
    copies a conflict becomes a conflict copy (F226, F227), without (hook, F230) the merge is
    given up. (state, reason) with state ok, moved or kept."""
    why = conflict(item, d)
    if why:
        return "kept", why
    if git(d, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        return "kept", "local changes that are not saved yet"
    r = fetched.pop(d) if fetched and d in fetched else fetch(d)
    if r.returncode:
        return "kept", f"fetch failed: {(r.stderr or r.stdout).strip()}"
    branch = kind(d, item.revision) == "branch"
    if branch:
        cur = git(d, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        if cur != item.revision:
            return "kept", f"branch {cur} is checked out, not {item.revision}"
        target = f"origin/{item.revision}"
    else:
        target = git(d, "rev-parse", "--verify", "-q", f"{item.revision}^{{commit}}").stdout.strip()
        if not target:
            return "kept", f"revision {item.revision} not found"
    head = git(d, "rev-parse", "HEAD").stdout.strip()
    tsha = git(d, "rev-parse", target).stdout.strip()
    if head == tsha or git(d, "merge-base", "--is-ancestor", tsha, "HEAD").returncode == 0:
        return "ok", "contains the revision"
    if git(d, "merge-base", "--is-ancestor", "HEAD", tsha).returncode == 0:
        r = git(d, "merge", "-q", "--ff-only", tsha)
        if r.returncode:
            return "kept", f"fast-forward failed: {r.stderr.strip()}"
        return "moved", f"fast-forward to {item.revision}"
    if not branch:
        return "kept", "own commits on a fixed revision"
    msg = f"AIBOS: zusammengeführt auf {host()}"
    r = git(d, "merge", "-q", "--no-edit", "-m", msg, tsha)
    if r.returncode == 0:
        return "moved", f"merged with {target}"
    if not git(d, "diff", "--name-only", "--diff-filter=U").stdout.strip():
        git(d, "merge", "--abort")
        return "kept", f"merge failed: {(r.stderr or r.stdout).strip()}"
    if not copies:
        git(d, "merge", "--abort")
        return "kept", "the same files changed here and on the remote; /aibos-sync makes conflict copies"
    made = resolve(d)
    r = git(d, "commit", "-q", "--no-edit", "-m", msg)
    if r.returncode:
        git(d, "merge", "--abort")
        return "kept", f"merge failed: {(r.stderr or r.stdout).strip()}"
    return "moved", f"merged with {target}; conflict copies: " + ", ".join(made) if made else f"merged with {target}"


# step 2: save local changes (spec 06, sync; V0.6, memos 204, 205: F225, F228, F232, F234, F236)

def changes(d):
    """(new, changed, deleted) paths of the working tree, untracked files one by one."""
    new, changed, deleted = [], [], []
    for line in git(d, "status", "--porcelain", "--untracked-files=all").stdout.splitlines():
        code, path = line[:2], line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        path = project.unquote(path)
        if code == "??":
            new.append(path)
        elif "D" in code:
            deleted.append(path)
        else:
            changed.append(path)
    return new, changed, deleted


def large_deletion(d, deleted):
    """F236: more than 10 tracked files, or all tracked files below @/ or .aibos/, are gone."""
    if len(deleted) > 10:
        return True
    gone = set(deleted)
    for top in ("@/", ".aibos/"):
        tracked = [f for f in git(d, "ls-files", "--", top).stdout.splitlines()]
        if tracked and all(f in gone for f in tracked):
            return True
    return False


def savable(item, d):
    """Why the local changes of d are not saved, or None (F234)."""
    if conflict(item, d):
        return conflict(item, d)
    if git(d, "rev-parse", "--abbrev-ref", "@{upstream}").returncode and not first_push_due(item, d):
        return "no upstream"
    if kind(d, item.revision) != "branch":
        return f"fixed revision {item.revision}"
    cur = git(d, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if cur != item.revision:
        return f"branch {cur} is checked out, not {item.revision}"
    return None


def save(item, d, accept=()):
    """Step 2 of sync: commit all local changes of d (F225); secrets stay out (F232); a large
    deletion is restored unless accepted (F228)."""
    new, changed, deleted = changes(d)
    if not (new or changed or deleted):
        return
    why = savable(item, d)
    if why:
        report(item.path, "not saved", f"{len(new) + len(changed) + len(deleted)} local changes; {why}")
        return
    if deleted and large_deletion(d, deleted):
        keep = False
        if item.path in accept:
            keep = True
        elif ui.MODE == "ask" and sys.stdin.isatty():
            sys.stdout.write(f"   {item.path}: {len(deleted)} files are deleted here (e.g. {', '.join(deleted[:3])}).\n")
            keep = ask_no("take over the deletion (also in the backup)? no: restore them")
        if not keep:
            git(d, "checkout", "--", *deleted)
            report(item.path, "restored", f"{len(deleted)} deleted files (large deletion, F228)")
            deleted = []
    git(d, "add", "-A")
    staged = git(d, "diff", "--cached", "--name-only").stdout.splitlines()
    held = [f for f in staged if SECRET.search(f)]
    if held:
        git(d, "reset", "-q", "--", *held)
        report(item.path, "not saved (secret)", ", ".join(held))
    if not git(d, "diff", "--cached", "--name-only").stdout.strip():
        return
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    r = git(d, "commit", "-q", "-m", f"AIBOS: gesichert von {host()} am {stamp}")
    if r.returncode:
        report(item.path, "not saved", (r.stderr or r.stdout).strip())
        return
    report(item.path, "saved", f"{len([f for f in new if f not in held])} new, {len(changed)} changed, "
                               f"{len(deleted)} deleted")


def ask_no(question):
    """A question whose default is no."""
    sys.stdout.write(f"   {question} [y/N] ")
    sys.stdout.flush()
    line = sys.stdin.readline()
    return line.strip().lower() in ("y", "yes", "j", "ja")


def save_text(item, d):
    """Line of the plan for step 2, or None."""
    new, changed, deleted = changes(d)
    if not (new or changed or deleted):
        return None
    why = savable(item, d)
    if why:
        return f"not saved: {item.path} ({len(new) + len(changed) + len(deleted)} local changes; {why})"
    held = [f for f in new + changed if SECRET.search(f)]
    new = [f for f in new if f not in held]                       # H41: secrets are not counted
    changed = [f for f in changed if f not in held]
    if not (new or changed or deleted):
        return f"not saved (secret): {', '.join(held)}"
    text = f"save {item.path}: {len(new)} new, {len(changed)} changed, {len(deleted)} deleted"
    if held:
        text += f"; not saved (secret): {', '.join(held)}"
    if deleted and large_deletion(d, deleted):
        text += (f"; LARGE DELETION ({len(deleted)} files): restored unless taken over "
                 f"(question, or --accept-deletion {item.path})")
    return text


def sync_steps(plan, root, targets, kept, accept=()):
    """Steps 2 and 3 of sync for the existing repos: save, then fetch and merge."""
    for item in targets:
        d = root if item.path == "." else root / item.path
        text = save_text(item, d)
        if text:
            plan.add(text, lambda item=item, d=d: save(item, d, accept))

    fetched = {}

    def upd(item, d):
        st, why = update(item, d, fetched=fetched)
        if st == "kept":
            kept[item.path] = why
        report(item.path, st, why)
    names = [i.path for i in targets]
    if names:                                       # H36: one line for all, names only for a few
        plan.add(f"fetch and merge {len(names)} project{'s' if len(names) != 1 else ''}"
                 + (f": {', '.join(names)}" if len(names) <= 5 else ""))
        plan.add(None, lambda: prefetch(targets, root, fetched))
    for item in targets:
        d = root if item.path == "." else root / item.path
        plan.add(None, lambda item=item, d=d: upd(item, d))


def root_item(root):
    """The vault root as an item: its origin and the checked out branch (spec 06, sync, step 2)."""
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    return Item(Path(root).name, origin_of(root), branch, ".")


# ---------------------------------------------------------------------------
# sync (steps 1-3; steps 4-5 follow in step 3 of the implementation)
# ---------------------------------------------------------------------------

UNCHANGED, CHANGED = [], set()


def report(path, state, why=""):
    if state == "ok":                               # H36: the result counts them in one line
        UNCHANGED.append(path)
        return
    CHANGED.add(path)
    say(f"   {path}: {state}" + (f" ({why})" if why else ""))


def unchanged_line():
    n = len([p for p in UNCHANGED if p not in CHANGED])   # H40: saved or pushed is not unchanged
    if n:
        say(f"   {n} project{'s' if n != 1 else ''} unchanged")
    UNCHANGED.clear()
    CHANGED.clear()


def aibos_clone(d):
    """A clone of an AIBOS project: @/, or else the .gitignore of the AIBOS template; git keeps no
    empty folder, so an @/ without a tracked file is missing in the clone (B32)."""
    if (d / "@").is_dir():
        return True
    gi = d / ".gitignore"
    if is_package(d) or not gi.is_file():
        return False
    return ".aibos/registry" in gi.read_text(encoding="utf-8", errors="replace").split()


def runnable(d):
    """Step 3: reconcile packages and workhorses with lock.yaml, then register (F158)."""
    from . import fetch, registry
    if not aibos_clone(d):
        return
    if not (d / "@").is_dir():
        (d / "@").mkdir()
        say(f"   {d.name}: @/ was missing in the clone (no tracked file in it), created")
    keep = ui.MODE
    ui.MODE = "yes"
    try:
        if (d / ".aibos" / "lock.yaml").is_file():
            buf = io.StringIO()                     # H33: one line per project, like H31
            try:
                with contextlib.redirect_stdout(buf):
                    fetch.sync(str(d))
            except (Abort, ui.Cancelled, ui.PlanOnly) as e:
                warn(f"{d}: packages not reconciled ({e}); run aibos --fetch there")
            else:
                n = len(fetch.read_lock(d).get("packages") or {})
                if "nothing to do" in buf.getvalue():
                    say(f"   {d.name}: packages match lock.yaml ({n} package(s))")
                else:
                    say(f"   {d.name}: packages reconciled with lock.yaml ({n} package(s))")
        try:
            registry.register(str(d), yes=True, brief=True)
        except (Abort, ui.Cancelled, ui.PlanOnly) as e:
            warn(f"{d}: skills not registered ({e})")
    finally:
        ui.MODE = keep


# step 4: the manifest follows the repos with a remote (spec 06, sync; Namensschema)

UMLAUT = {"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss"}
SKIP = (".git", ".claude", ".obsidian", ".aibos", "node_modules", "@Data")


def schema_name(root, d):
    """Name of the repo of d at the remote after the schema (F178-F180): <Workspace>-<folder>."""
    clean = lambda n: re.sub(r"[^A-Za-z0-9._-]", "-", "".join(UMLAUT.get(c, c) for c in n))
    ws = clean(Path(root).name.lstrip("§"))
    return ws if Path(d) == Path(root) else f"{ws}-{clean(Path(d).name)}"


def is_package(d):
    """A package repo: manifest.yaml at its root and no @/ (F201)."""
    return (d / "manifest.yaml").is_file() and not (d / "@").is_dir()


def repos(root, gone=()):
    """Paths (relative, posix) of all git repos below root, not the root, not in detached parts."""
    found = []
    for base, dirs, files in os.walk(root):
        b = Path(base)
        rel = b.relative_to(root).as_posix()
        if rel != "." and is_detached(rel, gone):
            dirs[:] = []
            continue
        if b != Path(root) and (b / ".git").exists():
            found.append(rel)
        dirs[:] = sorted(x for x in dirs if x not in SKIP and not x.startswith("."))
    return found


def owner_of(url):
    m = re.match(r"(?:https://github\.com/|git@github\.com:)([^/]+)/", url or "")
    return m.group(1) if m else None


def manifest_steps(plan, root, items, rel, gone, dropped=None):
    """Step 4 of sync: entries for repos with origin that are missing, hints for the rest."""
    import yaml
    data = yaml.safe_load((root / FILE).read_text(encoding="utf-8")) or {}
    remotes = data.get("remotes") or {}
    entries, hints = scan(root, remotes, {i.path for i in load(root)}, {i.name for i in load(root)}, rel, gone,
                          dropped)
    if entries:
        plan.add(f"workspace.yaml: add {', '.join(e['path'] for e in entries)}; commit only workspace.yaml",
                 lambda: add_entries(root, entries))
    for h in (root_hints(root) if rel in ("", ".") else []) + hints:
        plan.add(f"note: {h}")


def scan(root, remotes, listed, names, rel=".", gone=(), dropped=None):
    """(entries, hints): repos with origin missing in workspace.yaml, notes for the rest (step 4)."""
    names = set(names)
    folders = {}
    entries, hints = [], []
    dropped = removed(root) if dropped is None else list(dropped)   # H44: as in step 1
    for r in repos(root, gone):
        if not (rel in ("", ".") or under(Item("", "", "", r), rel)):
            continue
        if is_detached(r, dropped):                 # F241: never added again, no hints
            continue
        d = root / r
        folders.setdefault(Path(r).name, []).append(r)
        url = origin_of(d)
        pkg = is_package(d)
        if not url:
            if pkg or not (d / "@").is_dir():
                hints.append(f"{r}: no remote")
            else:
                name = schema_name(root, d)
                owner = owner_of(origin_of(root))
                cmd = (f"; gh repo create {owner}/{name} --private --source {r} --remote origin --push"
                       if owner else "")                # B36: --push sets the upstream
                hints.append(f"{r}: no remote; suggested name {name}{cmd}")
            continue
        name = Path(url.rstrip("/")).name.removesuffix(".git")
        h = upstream_hint(d, r)
        if h:
            hints.append(h)
        if (d / "@").is_dir() and not pkg and name != schema_name(root, d):
            hints.append(f"{r}: remote {name} differs from the schema ({schema_name(root, d)})")
        if r in listed:
            continue
        if name in names:
            hints.append(f"{r}: the name {name} is in workspace.yaml already, not added")
            continue
        names.add(name)
        base = next((k for k, v in remotes.items()
                     if same_repo(str(v).rstrip("/") + "/" + name, url)), None)
        branch = git(d, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() or "main"
        entries.append({"name": name, **({"remote": base} if base else {"repo": url}),
                        "revision": branch, "path": r})
    for folder, where in folders.items():
        if len(where) > 1:
            hints.append(f"the folder name {folder} occurs {len(where)} times ({', '.join(where)}); "
                         "the schema gives no unique name")
    return entries, hints


def upstream_hint(d, shown):
    """B36: a repo with origin whose branch has no upstream is never pushed (F217); say how."""
    if not origin_of(d) or not git(d, "rev-parse", "--abbrev-ref", "@{upstream}").returncode:
        return None
    branch = git(d, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() or "main"
    if branch == "HEAD" or branch.startswith("ws/"):     # a fixed revision has no upstream by design
        return None
    return f"{shown}: no upstream; git -C {shown} push -u origin {branch}"


def root_hints(root):
    """Hints for the vault root itself (B36)."""
    h = upstream_hint(root, str(root))
    return [h] if h else []


def new_workspace(plan, root):
    """B29: sync at a vault root without workspace.yaml creates it (spec 06, sync, Neuer Workspace)."""
    owner = owner_of(origin_of(root))
    remotes = {owner: f"https://github.com/{owner}"} if owner else {}
    entries, hints = scan(root, remotes, set(), set())
    items = [Item(e["name"], (remotes[e["remote"]] + "/" + e["name"]) if "remote" in e else e["repo"],
                  e["revision"], e["path"]) for e in entries]

    def create():
        import yaml
        f = root / FILE
        f.parent.mkdir(parents=True, exist_ok=True)
        body = yaml.safe_dump({"schema": 1, "remotes": remotes, "projects": entries},
                              sort_keys=False, allow_unicode=True, default_flow_style=False)
        f.write_text(body, encoding="utf-8")
        git(root, "add", "--", str(FILE))
        r = git(root, "commit", "-q", "-m", "AIBOS: workspace.yaml angelegt", "--", str(FILE))
        if r.returncode:
            warn(f"commit in {root} failed ({(r.stderr or r.stdout).strip()}); commit workspace.yaml by hand")
        report(".", "workspace.yaml created", f"{len(entries)} projects")
    plan.add(f"create {FILE} (new workspace) with {len(entries)} projects: "
             f"{', '.join(e['path'] for e in entries) or '-'}; commit only workspace.yaml", create)
    targets = ([root_item(root)] if origin_of(root) else []) + items
    kept = {}
    sync_steps(plan, root, targets, kept)
    push_steps(plan, root, targets, kept)
    for h in hints:
        plan.add(f"note: {h}")


def add_entries(root, entries):
    """Append entries to projects: of workspace.yaml (text, comments stay) and commit only it."""
    import yaml
    f = root / FILE
    old = f.read_text(encoding="utf-8")
    lines = old.splitlines()
    indent = "  "                                   # B35: the indentation of the entries there
    for n, line in enumerate(lines):
        if line.startswith("projects:"):
            m = next((re.match(r"^(\s*)- ", x) for x in lines[n + 1:] if re.match(r"^\s*- ", x)), None)
            indent = m.group(1) if m else "  "
            break
    block = []
    for e in entries:
        block.append(f"{indent}- name: {e['name']}")
        block += [f"{indent}  {k}: {e[k]}" for k in ("remote", "repo", "revision", "path") if k in e]
    at = None
    for n, line in enumerate(lines):
        if line.startswith("projects:"):
            at = n + 1
            while at < len(lines) and (not lines[at].strip() or lines[at][0] in " \t-#"):
                at += 1
            while at > n + 1 and not lines[at - 1].strip():
                at -= 1
            break
    if at is None:
        lines += ["projects:"] + block
    else:
        lines[at:at] = block
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:                                            # B35: never commit a manifest that cannot be read
        data = yaml.safe_load(f.read_text(encoding="utf-8"))
        assert len(data["projects"]) >= len(entries)
    except Exception as e:
        f.write_text(old, encoding="utf-8")
        warn(f"{FILE} not updated: the result could not be read ({e}); add the entries by hand")
        return
    git(root, "add", "--", str(FILE))
    r = git(root, "commit", "-q", "-m", "AIBOS: workspace.yaml nachgeführt", "--", str(FILE))
    if r.returncode:
        warn(f"commit in {root} failed ({(r.stderr or r.stdout).strip()}); commit workspace.yaml by hand")
    for e in entries:
        report(e["path"], "added to workspace.yaml", e["name"])


# step 5: push, never tags, never --force, never secrets (F159, F172)

SECRET = re.compile(r"(^|/)@Secret/|(^|/)\.env(\.[^/]*)?$|\.pem$|\.key$|(^|/)id_(rsa|ed25519)[^/]*$")


def outgoing(d):
    """[(sha, author, subject)] of the commits that are not on the upstream, or None (no upstream)."""
    if git(d, "rev-parse", "--abbrev-ref", "@{upstream}").returncode:
        return None
    out = git(d, "log", "--format=%h%x09%an%x09%s", "@{upstream}..HEAD").stdout
    return [tuple(line.split("\t", 2)) for line in out.splitlines() if line]


def secrets(d):
    """[(file, sha)] of secret-like files in the outgoing commits (F172)."""
    out = git(d, "log", "--format=%x00%h", "--name-only", "@{upstream}..HEAD").stdout
    hits, sha = [], ""
    for line in out.splitlines():
        if line.startswith("\x00"):
            sha = line[1:]
        elif line and SECRET.search(line):
            hits.append((line, sha))
    return hits


def first_push_due(item, d):
    """B41: the repo is in workspace.yaml, has an origin, no upstream, and its checked-out branch
    (that of workspace.yaml) is missing on the server."""
    if not origin_of(d) or not git(d, "rev-parse", "--abbrev-ref", "@{upstream}").returncode:
        return False
    branch = git(d, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if branch in ("", "HEAD") or branch != item.revision:
        return False
    r = git(d, "ls-remote", "--heads", "origin", branch)
    return r.returncode == 0 and not r.stdout.strip()


def first_push(path, d, kept):
    """B41: git push -u origin <branch>, never tags or --force, after the check for secrets over
    all commits of the branch. A job for run_pushes: ("report", state, why) or ("push", args, text)."""
    if path in kept:
        return "report", "not pushed", kept[path]
    out = git(d, "log", "--format=%x00%h", "--name-only", "HEAD").stdout
    hits, sha = [], ""
    for line in out.splitlines():
        if line.startswith("\x00"):
            sha = line[1:]
        elif line and SECRET.search(line):
            hits.append((line, sha))
    if hits:
        return "report", "push stopped", "secret-like files: " + ", ".join(f"{f} in {s}" for f, s in hits)
    branch = git(d, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    return "push", ("push", "-q", "-u", "origin", branch), f"first push of {branch}, upstream origin/{branch}"


def push(path, d, kept):
    """A job for run_pushes, or None when nothing goes out (F159, F172)."""
    if path in kept:
        return "report", "not pushed", kept[path]
    ahead = outgoing(d)
    if not ahead:
        return None
    hits = secrets(d)
    if hits:
        return "report", "push stopped", "secret-like files: " + ", ".join(f"{f} in {s}" for f, s in hits)
    branch = git(d, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    return "push", ("push", "-q", "origin", branch), \
        f"{len(ahead)} commit{'s' if len(ahead) != 1 else ''} to origin/{branch}"


def run_pushes(jobs):
    """v0.8 (F477): the pushes of step 6 for up to PARALLEL repos at once; the report keeps the
    order of the projects, a failed push does not stop the others."""
    todo = [(d, job[1]) for path, d, job in jobs if job and job[0] == "push"]
    with ThreadPoolExecutor(PARALLEL) as ex:
        done = dict(zip([d for d, _ in todo], ex.map(lambda t: git(t[0], *t[1]), todo)))
    for path, d, job in jobs:
        if not job:
            continue
        if job[0] == "report":
            report(path, job[1], job[2])
            continue
        r = done[d]
        if r.returncode:
            report(path, "push failed", (r.stderr or r.stdout).strip())
        else:
            report(path, "pushed", job[2])
    jobs.clear()


def push_steps(plan, root, targets, kept):
    """Step 6 of sync: one line per repo, the plan names the outgoing commits; the checks run one
    after the other, the pushes together at the end (run_pushes)."""
    jobs = []
    for item in targets:
        d = root if item.path == "." else root / item.path
        if first_push_due(item, d):                # B41
            branch = git(d, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
            plan.add(f"first push of {branch} in {item.path} (git push -u origin {branch})",
                     lambda item=item, d=d: jobs.append((item.path, d, first_push(item.path, d, kept))))
            continue
        ahead = outgoing(d)
        if ahead is None and item.path != ".":
            continue
        lines = [f"{s} {a}: {t}" for s, a, t in (ahead or [])]
        new, changed, deleted = changes(d)
        saves = (new or changed or deleted) and savable(item, d) is None
        if lines:
            text = f"push {item.path}: {len(lines)} commit(s)" + (" and the saved changes" if saves else "")
        else:                                       # H36: no line without commits; H39: but after
            text = f"push {item.path} after saving" if saves else None   # saving a push follows
        plan.add(text, lambda item=item, d=d: jobs.append((item.path, d, push(item.path, d, kept))))
        for line in lines:
            plan.add(line)
    plan.add(None, lambda: run_pushes(jobs))


def try_clone(item, d, cloned, failed):
    """Clone one project; a failure is reported and the others go on (B30). A project below a
    project that could not be cloned is passed over, so that the parent can be cloned later."""
    blocked = next((f for f in failed if Path(f) in Path(item.path).parents), None)
    if blocked:
        report(item.path, "not cloned", f"{blocked} is not cloned")
        failed.append(item.path)
        return
    try:
        clone(item, d)
    except Abort as e:
        report(item.path, "not cloned", str(e))
        failed.append(item.path)
        return
    cloned.append(d)
    report(item.path, "cloned", item.revision)


def plan_only(plan, root, rel, accept=()):
    """sync --only (H42): steps 2, 3 and 6 for the one repo at rel, step 5 only at the vault root;
    no clone, no runnable, no subprojects (spec 06, sync; V0.6, memo 227)."""
    kept = {}
    if rel in ("", "."):
        targets = [root_item(root)] if origin_of(root) else []
    else:
        item = next((i for i in load(root) if i.path == rel), None)
        if item is None or not (root / rel).exists():
            raise Abort(f"--only: {rel} is no project of {root / FILE} on this machine")
        if is_detached(rel, detached(root)):
            raise Abort(f"--only: {rel} is detached on this machine")
        targets = [item]
    sync_steps(plan, root, targets, kept, accept)
    if rel in ("", "."):
        manifest_steps(plan, root, load(root), ".", detached(root))
    push_steps(plan, root, targets, kept)
    return targets


def plan_sync(plan, root, rel=".", groups=(), accept=()):
    """Add the steps of sync for the projects of root at or below rel to plan (spec 06, sync)."""
    dropped = dropped_paths(root)
    items = [i for i in selected(load(root), groups) if under(i, rel) and not is_detached(i.path, dropped)]
    gone = detached(root)
    cloned, kept, failed = [], {}, []
    remove_steps(plan, root, rel, gone, dropped)        # step 1: removed on another computer
    for item in items:                                  # step 1: clone what is missing
        d = root / item.path
        if is_detached(item.path, gone):
            continue
        if not d.exists():
            plan.add(f"clone {item.url} ({item.revision}) -> {item.path}",
                     lambda item=item, d=d: try_clone(item, d, cloned, failed))
    with_root = rel in ("", ".") and bool(origin_of(root))
    targets = ([root_item(root)] if with_root else []) + \
        [i for i in items if (root / i.path).exists() and not is_detached(i.path, gone)]

    sync_steps(plan, root, targets, kept, accept)        # steps 2, 3: save, fetch and merge
    if any(not (root / i.path).exists() for i in items if not is_detached(i.path, gone)):
        plan.add("make the newly cloned projects runnable (aibos --fetch, registration)",
                 lambda: [runnable(d) for d in cloned])
    plan.add(None, lambda: late_clones(root, rel, groups, {i.path for i in items}, dropped, gone))   # B38
    manifest_steps(plan, root, items, rel, gone, dropped)   # step 5
    push_steps(plan, root, targets, kept)               # step 6
    for d in gone:
        if under(Item("", "", "", d), rel):
            plan.add(f"{d}: detached on this machine, passed over")
    return items


def refuse_off(root):
    mode, why = sync_mode(root)
    if mode == "off":
        raise Abort(f"the workspace sync is off for {root} ({why}); plain git stays allowed")
    return mode


def own_project(root, start):
    """H48: the project of the working directory (nearest folder with @/ and its own repo at or
    above start, below the vault root), or None."""
    d = start
    while d != root and root in d.parents:
        if (d / "@").is_dir() and (d / ".git").exists():
            return d
        d = d.parent
    return None


def project_of(root, start):
    """B33: without a path the project of the working directory counts: the nearest entry of
    workspace.yaml at or above start, else the vault root (the whole workspace)."""
    paths_ = {i.path for i in load(root)}
    d = start
    while d != root and root in d.parents:
        rel = d.relative_to(root).as_posix()
        if rel in paths_:
            return d
        d = d.parent
    return root


def do_sync(path=None, groups=(), accept=(), only=False):
    """aibos --workspace sync [<path>] [--group <g>… | --only] (spec 06, sync)."""
    if only and groups:
        raise Abort("--only and --group exclude each other (spec 06, sync)")
    start = Path(os.path.realpath(path or paths.cwd()))
    if find_root(start) is None and config.vault_root(start) == start:
        return sync_new(start)
    root = root_of(start)
    activated(root)
    refuse_off(root)
    note = None
    if path is None or only:
        own = own_project(root, start)
        start = project_of(root, start)                 # B33: the project, at the vault root all
        if own is not None and own != start and not origin_of(own):   # H48 (F278)
            entry = start.relative_to(root).as_posix() if start != root else "."
            note = (f"note: {own.relative_to(root).as_posix()} has no remote and is not in "
                    f"workspace.yaml; this plan is for {entry}")
    rel = start.relative_to(root).as_posix() if start != root else "."
    plan = Plan()
    if note:
        plan.add(note)
    accept = [Path(os.path.realpath(a)).relative_to(root).as_posix() if os.path.isabs(a) or os.path.exists(a)
              else a for a in accept]
    items = plan_only(plan, root, rel, accept) if only else plan_sync(plan, root, rel, groups, accept)
    if not items and rel != "." and not only:
        raise Abort(f"no project of {root / FILE} at or below {start}")
    if ui.MODE != "yes":
        say(f"=> sync the workspace {root}" + ("" if rel == "." else f" at {rel}")
            + (" (only this project, without subprojects)" if only else ""))
    ui.confirm(plan, "go on?", "cancelled")
    unchanged_line()
    report_notes(plan)
    say(f"=> workspace {root.name} synchronized")
    return 0


def auto_push(path, on):
    """aibos --workspace sync [<path>] --auto-push on|off: the standing yes (spec 06, Stehendes Ja setzen;
    V0.8, memo 16: FL131; v0.9: FL178, FL189). Writes trust.sync: auto or ask into @/@Style/style.md of
    the vault root, sets a sync: auto-push in config.yaml to auto and commits only these files; only at an
    AIBOS-Drive outside a cloud folder."""
    from . import style
    start = Path(os.path.realpath(path or paths.cwd()))
    root = find_root(start)
    if root is None or cloud_folder(root):
        print(f"*** aibos: {AUTO_PUSH_REFUSED}", file=sys.stderr)
        return 1
    activated(root)
    want = "auto" if on else "ask"
    sfile = root / "@" / style.STYLE_DIR / style.STYLE_FILE
    old = sfile.read_text(encoding="utf-8") if sfile.is_file() else ""
    try:
        cur = style.parse_settings(old).get("trust.sync")
        new = style.with_setting(old, "trust.sync", want)
    except style.Unreadable as e:
        raise Abort(f"{sfile}: frontmatter not readable ({e}); correct it first")
    cfile = root / ".aibos" / "config.yaml"
    legacy_push = (config.read(cfile).get("sync") if cfile.is_file() else None) == "auto-push"
    if cur == want and not legacy_push:
        say(f"=> trust.sync: {want} in {sfile}, nothing to do")
        return 0
    srel, crel = sfile.relative_to(root).as_posix(), cfile.relative_to(root).as_posix()
    rels = [srel] + ([crel] if legacy_push else [])
    msg = f"AIBOS: trust.sync auf {want} gesetzt"

    def write_style():
        sfile.parent.mkdir(parents=True, exist_ok=True)
        sfile.write_text(new, encoding="utf-8")

    def write_config():
        config.set_key(cfile, "sync", "auto")

    def commit():
        git(root, "add", "--", *rels)
        r = git(root, "commit", "-q", "-m", msg, "--", *rels)
        if r.returncode:
            raise Abort(f"commit of {', '.join(rels)} failed: {(r.stderr or r.stdout).strip()}")
    plan = Plan()
    plan.add(f"{sfile}: trust.sync: {want}" + (" (standing yes: own work is saved and pushed without a question)"
                                                 if on else "") + ("" if sfile.is_file() else " (new file)"), write_style)
    if legacy_push:
        plan.add(f"{cfile}: sync: auto-push -> auto (read until v0.10, FL176)", write_config)
    plan.add(f"commit {', '.join(rels)} in {root}: \"{msg}\"", commit)
    if ui.MODE != "yes":
        say(f"=> standing yes {'on' if on else 'off'} for the workspace {root}")
    ui.confirm(plan, "go on?", "cancelled")
    say(f"=> trust.sync: {want} in {root}")
    return 0


def report_notes(plan):
    """With --yes the plan is not shown: the report names its notes (spec 06, sync, step 5; B36)."""
    if ui.MODE == "yes":
        for text, action in plan.steps:
            if text and not action and text.startswith("note: "):
                say(f"   {text}")


def sync_new(root):
    """sync at a vault root without workspace.yaml: create it in the same plan (B29)."""
    activated(root)
    cloud = cloud_folder(root)
    if cloud:
        raise Abort(f"the vault lies in a cloud folder ({cloud}); the workspace sync is off there (spec 06)")
    cfg = config.load(root)
    if cfg.values.get("sync") == "off":
        raise Abort(f"sync: off in {cfg.source.get('sync')}; no workspace is created")
    plan = Plan()
    new_workspace(plan, root)
    if ui.MODE != "yes":
        say(f"=> make {root} a workspace and sync it")
    ui.confirm(plan, "go on?", "cancelled")
    unchanged_line()
    report_notes(plan)
    say(f"=> workspace {root.name} created and synchronized")
    return 0


# ---------------------------------------------------------------------------
# attach <repo> [<vault-folder>]
# ---------------------------------------------------------------------------

REPO_URL = re.compile(r"(://|^[^/\s]+@[^/\s]+:|\.git/?$)")


def is_repo(arg):
    """URL of a repo or path (F171)."""
    return bool(REPO_URL.search(arg))


def repo_name(url):
    return Path(url.rstrip("/")).name.removesuffix(".git")


def kernel_ok(version):
    """(True, None) if the bound version runs here, else (False, install step or None)."""
    from . import install
    from . import version as running
    if version in (running(), None):
        return True, None
    if f"v{version}" in install.installations():
        return True, None
    try:
        repo = install.find_repo()
    except Abort:
        return False, None
    return False, repo


def handover(target, bound):
    """H30: the sync after attach runs in the bound version, not in the calling one; True if handed
    over. A bound version without workspace commands (< 0.6.4) cannot take over: warn, go on here."""
    from . import version as running
    from .install import semver_key
    if bound in (None, running()):
        return False
    if semver_key(bound) < semver_key("0.6.4-rc1"):
        warn(f"the vault binds AIBOS {bound}, which has no workspace sync; the sync runs with {running()}")
        return False
    from .install import installations
    found = installations().get(f"v{bound}")
    if not found:
        warn(f"AIBOS {bound} is bound but not installed; the sync runs with {running()}")
        return False
    say(f"=> hand over to the bound version {bound}: aibos --workspace sync")
    env = {k: v for k, v in os.environ.items() if k != "AIBOS_HOME"}
    r = subprocess.run([str(Path(found[0]) / "bin" / "aibos"), "--workspace", "sync", "--yes"],
                       cwd=str(target), env=env)
    if r.returncode:
        raise Abort(f"the sync in {bound} failed; run aibos --workspace sync in {target}")
    return True


def attach(repo, folder=None):
    """aibos --workspace attach <repo> [<vault-folder>]: clone the vault root, then sync (F161)."""
    target = Path(folder) if folder else Path(paths.cwd()) / ("§" + repo_name(repo))
    target = Path(os.path.abspath(target))
    if not target.name.startswith("§"):
        raise Abort(f"{target}: the folder of a vault root starts with § (spec 02)")
    if target.exists():
        raise Abort(f"{target} exists already; inside it use: aibos --workspace sync")
    cloud = cloud_folder(target.parent)
    if cloud:
        raise Abort(f"{target} would lie in a cloud folder ({cloud}); the workspace sync is off there (spec 06)")
    plan = Plan()

    def run():
        target.parent.mkdir(parents=True, exist_ok=True)
        r = git(target.parent, "clone", "-q", repo, target.name)
        if r.returncode:
            raise Abort(f"cannot clone {repo}: {r.stderr.strip()}")
        report(".", "cloned", repo)
        from . import workspaces                   # v0.8: the workspace list (F465)
        workspaces.add_entry(Path(os.path.realpath(target)))
        if not (target / FILE).is_file():
            raise Abort(f"{repo} has no {FILE}; the vault root is cloned, nothing else")
        cfg = config.load(target)
        mode, why = sync_mode(target, cfg)
        if mode == "off":
            raise Abort(f"the vault root is cloned, the sync is off ({why})")
        ok, src = kernel_ok(cfg.aibos)
        if not ok:
            if src is None:
                raise Abort(f"the vault binds AIBOS {cfg.aibos}, which is not installed and no clone of "
                            f"aibex-aibos is known; install it, then run: aibos --workspace sync in {target}")
            from . import install
            keep = ui.MODE
            ui.MODE = "yes"
            try:
                install.install(f"v{cfg.aibos}")
            finally:
                ui.MODE = keep
        if handover(target, cfg.aibos):
            return
        inner = Plan()
        plan_sync(inner, target)
        keep = ui.MODE
        ui.MODE = "yes"
        try:
            inner.run()
        finally:
            ui.MODE = keep
        unchanged_line()

    plan.add(f"clone {repo} -> {target} (vault root)", run)
    plan.add(f"add {target} to {paths.user_dir() / 'workspaces.yaml'} (workspace list)")
    plan.add("install the bound kernel version if it is missing (aibos --install), hand over to it")
    plan.add("then sync: clone the projects of workspace.yaml, parents before children; reconcile "
             "packages and workhorses; register the skills")
    if ui.MODE != "yes":
        say(f"=> attach the workspace {repo} to this machine")
    ui.confirm(plan, "go on?", "cancelled")
    say(f"=> workspace {target} attached")
    return 0


# ---------------------------------------------------------------------------
# freeze, status
# ---------------------------------------------------------------------------

def root_of(path):
    root = find_root(path or paths.cwd())
    if root is None:
        raise Abort(f"no .aibos/workspace.yaml at or above {path or paths.cwd()}")
    return root


def activated(path):
    cfg = config.load(path)
    if cfg.vault is None:
        raise Abort(f"{path} is not in a vault")
    if not cfg.aibos:
        raise Abort(f"the vault {cfg.vault} is not activated; run: aibos --activate v<version> {cfg.vault}")


def freeze(path=None):
    from . import fetch
    root = root_of(path)
    activated(root)
    frozen = {}
    for item in load(root):
        d = root / item.path
        if (d / ".git").exists():
            frozen[item.name] = git(d, "rev-parse", "HEAD").stdout.strip()
    lock = fetch.read_lock(root)
    new = dict(lock) if lock else {"schema": 1}
    new.setdefault("schema", 1)
    new["workspace"] = frozen
    if new == lock:
        say(f"=> {root / '.aibos' / 'lock.yaml'} holds this state, nothing to do")
        return 0
    plan = Plan()
    plan.add(f"{root / '.aibos' / 'lock.yaml'}: workspace with {len(frozen)} commits",
             lambda: fetch.write_lock(root, new))
    if ui.MODE != "yes":
        say(f"=> freeze the workspace {root}")
    ui.confirm(plan, "go on?", "cancelled")
    say("=> frozen: " + ", ".join(f"{n} {s[:8]}" for n, s in frozen.items()))
    return 0


def state(item, d, gone=()):
    """(branch, revision, remote, changes) of a project for status and integrity."""
    if is_detached(item.path, gone):
        return "—", "detached", "—", "—"
    if not d.exists():
        return "—", "missing", "—", "—"
    why = conflict(item, d)
    if why:
        return "—", "conflict", "—", why
    branch = git(d, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    ref = f"origin/{item.revision}" if kind(d, item.revision) == "branch" else f"{item.revision}^{{commit}}"
    sha = git(d, "rev-parse", "--verify", "-q", ref).stdout.strip()
    rev = "ok" if sha and git(d, "merge-base", "--is-ancestor", sha, "HEAD").returncode == 0 else "behind"
    r = git(d, "rev-list", "--left-right", "--count", "@{upstream}...HEAD")
    if r.returncode == 0:
        behind, ahead = (int(x) for x in r.stdout.split())
        remote = "ok" if not (ahead or behind) else ", ".join(
            x for x in (f"{ahead} ahead" if ahead else "", f"{behind} behind" if behind else "") if x)
    else:
        remote = "—"
    n = len([x for x in git(d, "status", "--porcelain").stdout.splitlines() if x])
    return branch, rev, remote, "ok" if not n else f"{n} changed"


def status(path=None):
    root = root_of(path)
    gone = detached(root)
    rows = [("Project", "Path", "Branch", "Revision", "Remote", "Changes")]
    for item in load(root):
        rows.append((item.name, item.path, *state(item, root / item.path, gone)))
    for e in removed_entries(root):                   # F243: removed, the folder is still here
        if (root / str(e["path"])).exists() and not is_detached(str(e["path"]), gone):
            rows.append((str(e.get("name", "")), str(e["path"]), "—", "removed", "—", "—"))
    mode, why = sync_mode(root)
    print(f"Workspace {root.name} — {datetime.date.today().isoformat()} — sync: {mode}")
    print()
    widths = [max(len(r[i]) for r in rows) + 2 for i in range(5)]
    for r in rows:
        print("".join(f"{c:<{w}}" for c, w in zip(r[:5], widths)) + r[5])
    import yaml                                     # hints of sync, step 5 (spec 06, status; B36)
    data = yaml.safe_load((root / FILE).read_text(encoding="utf-8")) or {}
    items = load(root)
    _, hints = scan(root, data.get("remotes") or {}, {i.path for i in items}, {i.name for i in items}, ".", gone)
    hints = root_hints(root) + hints
    if hints:
        print()
        print("Notes")
        for h in hints:
            print(f"- {h}")
    return 0


def command(args):
    if not args:
        raise Abort(USAGE)
    sub, rest, groups, accept, opts, i = args[0], [], [], [], {}, 1
    while i < len(args):
        if args[i] == "--group" and i + 1 < len(args):
            groups.append(args[i + 1])
            i += 2
            continue
        if args[i] == "--accept-deletion" and i + 1 < len(args):
            accept.append(args[i + 1])
            i += 2
            continue
        if args[i] == "--at" and i + 1 < len(args):
            opts["at"] = args[i + 1]
            i += 2
            continue
        if args[i] == "--deleted":
            opts["deleted"] = True
            i += 1
            continue
        if args[i] == "--accept-name":                 # v0.11: rename (FL232)
            opts["accept_name"] = True
            i += 1
            continue
        if args[i] == "--only":
            opts["only"] = True
            i += 1
            continue
        if args[i] == "--auto-push" and i + 1 < len(args) and args[i + 1] in ("on", "off"):
            opts["auto_push"] = args[i + 1] == "on"
            i += 2
            continue
        if args[i] == "--auto-push":
            raise Abort(USAGE)
        rest.append(args[i])
        i += 1
    if sub == "attach" and 1 <= len(rest) <= 2 and not groups:
        if is_repo(rest[0]):
            return attach(rest[0], rest[1] if len(rest) == 2 else None)
        if len(rest) == 1:
            return attach_path(rest[0])
        raise Abort(USAGE)
    if sub == "detach" and len(rest) <= 1 and not groups:
        return detach(rest[0] if rest else None)
    if sub == "rename" and len(rest) == 2 and not groups and not accept:
        return rename(rest[0], rest[1], opts.get("accept_name", False))
    if opts.get("accept_name"):
        raise Abort(USAGE)
    if sub == "remove" and len(rest) == 1 and not groups:
        return remove(rest[0])
    if sub == "sync" and len(rest) <= 1 and "auto_push" in opts:
        if groups or accept or opts.get("only"):
            raise Abort(USAGE)
        return auto_push(rest[0] if rest else None, opts["auto_push"])
    if "auto_push" in opts:
        raise Abort(USAGE)
    if sub == "sync" and len(rest) <= 1:
        return do_sync(rest[0] if rest else None, groups, accept, opts.get("only", False))
    if sub == "history" and len(rest) == 1 and not groups:
        return history(rest[0], opts.get("deleted", False))
    if sub == "restore" and len(rest) == 1 and not groups:
        return restore(rest[0], opts.get("at"))
    if sub == "freeze" and len(rest) <= 1 and not groups:
        return freeze(rest[0] if rest else None)
    if sub == "status" and len(rest) <= 1 and not groups:
        return status(rest[0] if rest else None)
    if sub in ("init", "update"):
        raise Abort(f"--workspace {sub} is gone since v0.6.4: use "
                    + ("attach <repo> [<vault-folder>]" if sub == "init" else "sync [<path>]"))
    raise Abort(USAGE)


# ---------------------------------------------------------------------------
# history, restore (spec 06, Zurückholen; V0.6, memos 204, 205: F229, F237)
# ---------------------------------------------------------------------------

def repo_of(target):
    """(repo top, path relative to it) for a file or folder that may be gone."""
    d = target if target.is_dir() else target.parent
    while not d.exists():
        d = d.parent
    top = git(d, "rev-parse", "--show-toplevel").stdout.strip()
    if not top:
        raise Abort(f"{target} is not in a git repo of the workspace")
    top = Path(os.path.realpath(top))
    rel = Path(os.path.realpath(target.parent) if not target.exists() else os.path.realpath(target))
    rel = (rel / target.name if not target.exists() else rel).relative_to(top).as_posix()
    return top, ("." if rel == "" else rel)


def when(top, at):
    """Commit of a time (date, date and time) or a short SHA (F229)."""
    sha = git(top, "rev-parse", "--verify", "-q", f"{at}^{{commit}}").stdout.strip()
    if sha:
        return sha
    before = at + (" 23:59:59" if re.fullmatch(r"\d{4}-\d{2}-\d{2}", at) else "")
    sha = git(top, "rev-list", "-1", f"--before={before}", "HEAD").stdout.strip()
    if not sha:
        raise Abort(f"no saved version at or before {at}")
    return sha


def history(path, deleted=False):
    """aibos --workspace history <path> [--deleted]: versions of a file or project, newest first."""
    target = Path(os.path.abspath(path))
    top, rel = repo_of(target)
    fmt = "--format=%h%x09%ad%x09%an%x09%s"
    if deleted:
        out = git(top, "log", "--diff-filter=D", "--name-only", fmt, "--date=format:%Y-%m-%d %H:%M",
                  "--", rel).stdout
        say(f"=> deleted files in {target}")
        head = ""
        for line in out.splitlines():
            if "\t" in line:
                h, date, _, _ = line.split("\t", 3)
                head = f"{date} ({h})"
            elif line.strip() and not (top / line).exists():
                say(f"   {line}  deleted {head}")
        return 0
    out = git(top, "log", fmt, "--date=format:%Y-%m-%d %H:%M", "--", rel).stdout
    say(f"=> versions of {target} (newest first)")
    for line in out.splitlines():
        h, date, author, subject = line.split("\t", 3)
        say(f"   {h}  {date}  {author}: {subject}")
    if not out.strip():
        say("   (no saved version)")
    return 0


def restore(path, at=None):
    """aibos --workspace restore <path> [--at <time>]: only the working tree changes; what is not
    saved and would be overwritten or removed goes to the trash first (F237)."""
    target = Path(os.path.abspath(path))
    top, rel = repo_of(target)
    tracked_now = git(top, "ls-files", "--", rel).stdout.splitlines()
    is_dir = rel == "." or target.is_dir() or git(top, "cat-file", "-t", f"HEAD:{rel}").stdout.strip() == "tree"
    if is_dir and at is None:
        raise Abort(f"{target} is a folder; restore it with --at <time> (e.g. --at 2026-11-06)")
    if at:
        src = when(top, at)
    elif git(top, "cat-file", "-e", f"HEAD:{rel}").returncode == 0:
        src = "HEAD"
    else:
        gone = git(top, "rev-list", "-1", "HEAD", "--", rel).stdout.strip()
        if not gone:
            raise Abort(f"{rel} has no saved version")
        src = f"{gone}^"
    files = git(top, "ls-tree", "-r", "--name-only", src, "--", rel).stdout.splitlines()
    if not files:
        raise Abort(f"{rel} does not exist in the version {at or src}")
    touched = sorted(set(files) | set(tracked_now))
    unsaved = [f for f in touched if (top / f).is_file() and
               (git(top, "ls-files", "--error-unmatch", "--", f).returncode != 0
                or git(top, "diff", "--quiet", "HEAD", "--", f).returncode != 0)]
    short = git(top, "rev-parse", "--short", src).stdout.strip()
    plan = Plan()

    def run():
        if unsaved:
            import shutil
            stamp = datetime.datetime.now().strftime("%Y-%m-%d %H-%M")
            bin_ = paths.home() / ".Trash" / f"{top.name} {stamp}"
            for f in unsaved:
                (bin_ / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(top / f, bin_ / f)
            say(f"   unsaved files copied to the trash: {bin_}")
        r = git(top, "restore", f"--source={src}", "--worktree", "--", rel)
        if r.returncode:
            raise Abort(f"restore failed: {(r.stderr or r.stdout).strip()}")
        say(f"   {rel}: restored from {short}")
    if unsaved:
        plan.add(f"copy {len(unsaved)} unsaved file(s) to the trash first: {', '.join(unsaved[:5])}")
    plan.add(f"restore {rel} from the version {short} ({len(files)} file(s)); the next sync saves it", run)
    if ui.MODE != "yes":
        say(f"=> restore {target}")
    ui.confirm(plan, "go on?", "cancelled")
    say(f"=> {rel} restored")
    return 0


# ---------------------------------------------------------------------------
# detach [<path>], attach <path> (spec 06, detach; V0.6, memos 170, 172, 175: F162-F169, F173, F174)
# ---------------------------------------------------------------------------

REGENERABLE = (".claude/skills/", ".aibos/registry", ".aibos/workspace.local.yaml")   # F193, F219


def write_local(root, entries):
    import yaml
    f = Path(root) / LOCAL
    if not entries:
        if f.exists():
            f.unlink()
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    body = yaml.safe_dump({"schema": 1, "detached": entries}, sort_keys=False, allow_unicode=True)
    f.write_text(LOCAL_HEAD + body, encoding="utf-8")


def local_entries(root):
    import yaml
    f = Path(root) / LOCAL
    if not f.is_file():
        return []
    data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    return [e for e in data.get("detached") or [] if isinstance(e, dict) and e.get("path")]


def repos_in(d):
    """d and every git repo below it (nested projects too), deepest last."""
    found = [Path(d)] if (Path(d) / ".git").exists() else []
    for base, dirs, files in os.walk(d):
        b = Path(base)
        if b != Path(d) and (b / ".git").exists():
            found.append(b)
        dirs[:] = sorted(x for x in dirs if x != ".git")
    return found


def obstacles(d):
    """Why the repo d cannot be dropped safely (F165, F193); empty when nothing would be lost."""
    if not origin_of(d):
        return ["no remote"]
    if git(d, "fetch", "-q", "--tags", "origin").returncode:
        return ["fetch failed, the remote is not reachable"]
    why = []
    st = [x for x in git(d, "status", "--porcelain").stdout.splitlines() if x]
    if st:
        why.append(f"{len(st)} uncommitted or untracked: {', '.join(project.unquote(x[3:]) for x in st[:3])}"
                   + (" …" if len(st) > 3 else ""))
    if git(d, "stash", "list").stdout.strip():
        why.append("entries in git stash")
    if outgoing(d):
        why.append(f"{len(outgoing(d))} commit(s) not pushed")
    on_remote = git(d, "for-each-ref", "--contains", "HEAD", "refs/remotes").stdout.strip()
    if not on_remote:                                   # ws/<tag>: the commit of a tag at the remote
        head = git(d, "rev-parse", "HEAD").stdout.strip()
        on_remote = head and head in git(d, "ls-remote", "--tags", "origin").stdout
    if not on_remote:
        why.append("the checked out state is not on the remote")
    nested = {Path(r).relative_to(d).as_posix() + "/" for r in repos_in(d) if Path(r) != Path(d)}
    ignored = git(d, "ls-files", "--others", "--ignored", "--exclude-standard").stdout
    lost = [f for f in map(project.unquote, ignored.splitlines())
            if f and Path(f).name != ".DS_Store"
            and not any(f.startswith(n) for n in nested)
            and not any(f == r or f.startswith(r) for r in REGENERABLE)]
    if lost:
        why.append(f"ignored file that cannot be restored: {', '.join(lost[:3])}" + (" …" if len(lost) > 3 else ""))
    return why


def check_all(top):
    """{repo: [obstacle]} for top and every repo below it."""
    found = {}
    for r in repos_in(top):
        w = obstacles(r)
        if w:
            found[r] = w
    return found


def trash_target(d):
    """~/.Trash/<name> <date time> (F173, F194)."""
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H.%M.%S")
    return paths.home() / ".Trash" / f"{Path(d).name} {stamp}"


def to_trash(d):
    import shutil
    target = trash_target(d)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(d), str(target))
    return target


DETACHED_MD = """# {name} — ausgelagert

**Seit:** {since}
**Workspace:** {root}

Dieser Ordner ist auf diesem Rechner ausgelagert (`aibos --workspace detach`). Sein Inhalt liegt vollständig an den Remotes und kommt mit seiner Geschichte zurück:

| Repo | Remote |
|---|---|
{rows}

**Zurückholen:**

- im Chat: `/aibos-attach {path}`
- im Terminal: `~/.aibos/bin/aibos --workspace attach "{abs}"`
- im Finder (macOS): Doppelklick auf `DETACHED.command`

Andere Rechner sind davon nicht betroffen. Geschrieben von AIBOS; nicht ändern.
"""

DETACHED_COMMAND = """#!/bin/bash
# DETACHED.command: written by AIBOS (aibos --workspace detach); a double-click gets this subtree back
cd "$(dirname "$0")" || exit 1
"$HOME/.aibos/bin/aibos" --workspace attach "$(pwd)"
echo
read -n 1 -s -r -p "Press any key to close this window"
"""


def placeholder(root, d, rel, origins):
    d.mkdir(parents=True, exist_ok=True)
    since = datetime.date.today().isoformat()
    rows = "\n".join(f"| `{r}` | `{u}` |" for r, u in origins) or "| — | — |"
    (d / "DETACHED.md").write_text(DETACHED_MD.format(name=d.name, since=since, root=root, rows=rows,
                                                      path=rel, abs=d), encoding="utf-8")
    cmd = d / "DETACHED.command"
    cmd.write_text(DETACHED_COMMAND, encoding="utf-8")
    cmd.chmod(0o755)


def detach(path=None):
    """aibos --workspace detach [<path>]: detach the subtree of the project; at the vault root (or
    with its path) detach the workspace. Without a path the project of the working directory (B33)."""
    start = Path(os.path.realpath(path or paths.cwd()))
    root = root_of(start)
    activated(root)
    if path is None:
        start = project_of(root, start)
    if start == root:
        return detach_all(root)
    rel = start.relative_to(root).as_posix()
    items = {i.path: i for i in load(root)}
    if rel not in items:
        raise Abort(f"{rel} is not a project of {root / FILE}; detach takes a project of the workspace")
    if is_detached(rel, detached(root)):
        raise Abort(f"{rel} is detached already; get it back with: aibos --workspace attach {start}")
    found = check_all(start)
    if found:
        lines = [f"{Path(r).relative_to(root).as_posix() or '.'}: {'; '.join(w)}" for r, w in found.items()]
        raise Abort("nothing detached, something would be lost:\n      " + "\n      ".join(lines)
                    + "\n   (aibos --workspace sync saves open changes and pushes them; secrets stay)")
    origins = [(Path(r).relative_to(root).as_posix(), origin_of(r)) for r in repos_in(start)]
    plan = Plan()

    def run():
        target = to_trash(start)
        placeholder(root, start, rel, origins)
        write_local(root, local_entries(root) + [{"path": rel, "since": datetime.date.today().isoformat()}])
        report(rel, "detached", f"moved to {target}")
    plan.add(f"move {rel} with {len(origins)} repo(s) to the trash (~/.Trash), checked: nothing is lost", run)
    plan.add(f"placeholder {rel}/DETACHED.md and {rel}/DETACHED.command; entry in {LOCAL}")
    if ui.MODE != "yes":
        say(f"=> detach {rel} on this machine")
    ui.confirm(plan, "go on?", "cancelled")
    say(f"=> {rel} detached; get it back with: aibos --workspace attach {start}")
    return 0


def detach_all(root):
    found = check_all(root)
    if found:
        lines = [f"{Path(r).relative_to(root).as_posix() or '.'}: {'; '.join(w)}" for r, w in found.items()]
        raise Abort("nothing detached, something would be lost:\n      " + "\n      ".join(lines)
                    + "\n   (aibos --workspace sync saves open changes and pushes them; secrets stay)")
    plan = Plan()

    def run():
        target = to_trash(root)
        report(".", "detached", f"moved to {target}")
    plan.add(f"move the vault {root} to the trash (~/.Trash), checked: nothing is lost", run)
    from . import workspaces                       # v0.8: the workspace list (F465)
    workspaces.plan_drop(plan, Path(os.path.realpath(root)), " (workspace list)")
    plan.add("the installation, the hooks and other vaults stay")
    if ui.MODE != "yes":
        say(f"=> detach the workspace {root} from this machine")
    ui.confirm(plan, "go on?", "cancelled")
    say(f"=> workspace {root.name} detached; attach it again with: aibos --workspace attach <repo>")
    return 0


def remove(path):
    """aibos --workspace remove <path>: remove a project with its subprojects from the workspace, on
    every computer; the repo at the remote stays (spec 06, remove; F239-F243)."""
    start = Path(os.path.abspath(path))
    root = root_of(start.parent if not start.exists() else start)
    activated(root)
    if start == root:
        raise Abort("the vault root cannot be removed from its workspace; detach it from this machine "
                    "with: aibos --workspace detach")
    rel = start.relative_to(root).as_posix()
    if rel not in {i.path for i in load(root)}:
        if rel in removed(root):
            raise Abort(f"{rel} is removed from the workspace already; take it back with: "
                        f"aibos --workspace attach {start}")
        raise Abort(f"{rel} is not a project of {root / FILE}; remove takes a project of the workspace")
    names = [i.path for i in load(root) if under(i, rel)]
    out = detached(root)
    plan = Plan()
    if is_detached(rel, out):                           # F240: only the placeholder is here
        entries = local_entries(root)

        def drop_placeholder():
            if start.exists():
                target = to_trash(start)
                report(rel, "placeholder removed", f"moved to {target}")
            write_local(root, [e for e in entries if not is_detached(e["path"], [rel])])
        plan.add(f"move the placeholder of {rel} to the trash; its entry in {LOCAL} goes", drop_placeholder)
    elif start.exists():
        found = check_all(start)
        if found:
            lines = [f"{Path(r).relative_to(root).as_posix() or '.'}: {'; '.join(w)}" for r, w in found.items()]
            raise Abort("nothing removed, something would be lost:\n      " + "\n      ".join(lines)
                        + "\n   (aibos --workspace sync saves open changes and pushes them; secrets stay)")

        def drop():
            target = to_trash(start)
            report(rel, "removed", f"moved to {target}")
        plan.add(f"move {rel} with {len(repos_in(start))} repo(s) to the trash (~/.Trash), checked: "
                 f"nothing is lost", drop)

    def manifest():
        moved = move_entries(root, rel, True, f"AIBOS: {rel} aus dem Workspace entfernt")
        report(".", "workspace.yaml", f"{len(moved)} project(s) moved to removed:")
    plan.add(f"workspace.yaml: move {', '.join(names)} to removed:; commit only workspace.yaml "
             f"(the next sync pushes it)", manifest)
    plan.add(f"the repos at the remote stay; the line /{rel}/ in the .gitignore above stays")
    if ui.MODE != "yes":
        say(f"=> remove {rel} from the workspace {root.name}, on every computer")
    ui.confirm(plan, "go on?", "cancelled")
    say(f"=> {rel} removed from the workspace; other computers follow with their next sync; "
        f"take it back with: aibos --workspace attach {start}")
    return 0


# ---------------------------------------------------------------------------
# rename (v0.11, spec 06, rename; V0.11, memo 01: FL232-FL235)
# ---------------------------------------------------------------------------

def repo_above(start, root):
    """The nearest folder above start (up to the vault root) with its own git repo, or None."""
    for d in start.parents:
        if (d / ".git").exists():
            return d
        if d == root:
            break
    return None


def rename_path(p, old, new):
    """p (relative, posix) with the leading part old replaced by new; None if p is not at or below old."""
    if p == old:
        return new
    if p.startswith(old + "/"):
        return new + p[len(old):]
    return None


def rename_entries(root, old, new):
    """workspace.yaml: the paths at or below old in projects: and removed: become new, commit only it
    (FL233). The file is written anew; comments in it are not kept, as with remove (F257)."""
    import yaml
    f = Path(root) / FILE
    text = f.read_text(encoding="utf-8")
    data = yaml.safe_load(text) or {}
    n = 0
    for key in ("projects", "removed"):
        for e in data.get(key) or []:
            if isinstance(e, dict) and e.get("path"):
                to = rename_path(str(e["path"]), old, new)
                if to is not None:
                    e["path"], n = to, n + 1
    if not n:
        return 0
    f.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True, default_flow_style=False), encoding="utf-8")
    try:
        load(root)
    except Abort as e:
        f.write_text(text, encoding="utf-8")
        raise Abort(f"{FILE} not changed: the result could not be read ({e})")
    git(root, "add", "--", str(FILE))
    r = git(root, "commit", "-q", "-m", f"AIBOS: {old} in {new} umbenannt", "--", str(FILE))
    if r.returncode:
        warn(f"commit in {root} failed ({(r.stderr or r.stdout).strip()}); commit workspace.yaml by hand")
    return n


def rename_gitignore(above, old_rel, new_rel):
    """The line /<old>/ of the .gitignore of the repo above becomes /<new>/, commit only it (FL233)."""
    gi = above / ".gitignore"
    lines = gi.read_text(encoding="utf-8").splitlines(keepends=True)
    want = f"/{old_rel}/"
    out = [line.replace(want, f"/{new_rel}/", 1) if line.strip() == want else line for line in lines]
    gi.write_text("".join(out), encoding="utf-8")
    git(above, "add", "--", ".gitignore")
    r = git(above, "commit", "-q", "-m", f"AIBOS: {old_rel} in {new_rel} umbenannt (.gitignore)", "--", ".gitignore")
    if r.returncode:
        warn(f"commit in {above} failed ({(r.stderr or r.stdout).strip()}); commit .gitignore by hand")


def rename_workers(old, new):
    """~/.aibos/workers.yaml: project paths at or below old become new (FL233)."""
    from . import worker
    data = worker.read_state()
    n = 0
    for versions in data["workers"].values():
        for e in versions.values():
            ps = []
            for p in e.get("projects") or []:
                to = rename_path(str(p), str(old), str(new))
                n += to is not None
                ps.append(to if to is not None else p)
            e["projects"] = ps
    if n:
        worker.write_state(data)
    return n


def worker_paths(old):
    from . import worker
    try:
        data = worker.read_state()
    except Abort:
        return 0
    return sum(rename_path(str(p), str(old), "x") is not None
               for vs in data["workers"].values() for e in vs.values() for p in e.get("projects") or [])


def child_hints(start, new_name):
    """Direct subprojects whose prefix no longer fits the new prefix (FL234), as hints."""
    newprefix, _ = project.split(new_name)
    hints = []
    if newprefix is None:
        return hints
    for c in sorted(start.iterdir()):
        if not (c / "@").is_dir():
            continue
        prefix, _ = project.split(c.name)
        if prefix is not None and not project.fits(prefix, newprefix):
            hints.append(f"note: the subproject {c.name} no longer fits the prefix {newprefix}; "
                         f"rename it with aibos --workspace rename {start.parent / new_name / c.name} <name>")
    return hints


def lock_from_hints(start):
    """from: paths in lock.yaml of the vault that point into the old folder (FL234), as hints."""
    from . import integrity
    hints = []
    root = config.vault_root(start)
    for p, _ in integrity.projects(root):
        f = Path(p) / ".aibos" / "lock.yaml"
        try:
            text = f.read_text(encoding="utf-8")
        except OSError:
            continue
        for line in text.splitlines():
            m = re.match(r"^\s*from:\s*['\"]?([^'\"#]+?)['\"]?\s*$", line)
            if m and rename_path(os.path.realpath(m.group(1)), os.path.realpath(start), "x") is not None:
                hints.append(f"note: {f} names from: {m.group(1).strip()} in the old folder; change it by hand")
    return hints


def rename(path, new, accept_name=False):
    """aibos --workspace rename <path> <new-name> [--accept-name]: rename a project folder with its
    subprojects and keep every invariant of AIBOS (spec 06, rename; FL232-FL235)."""
    from . import integrity, registry, context
    start = Path(os.path.abspath(path))
    if not start.is_dir():
        raise Abort(f"{start} is not a directory")
    start = Path(os.path.realpath(start))
    activated(start)
    root = config.vault_root(start)
    if start == root:
        raise Abort("the vault root cannot be renamed with rename; it is the vault itself")
    if not (start / "@").is_dir() or not (start / ".git").exists():
        raise Abort(f"{start} is not a project with @/ and its own repo; rename takes a project")
    rel = start.relative_to(root).as_posix()
    ws = (root / FILE).is_file()
    if ws and is_detached(rel, detached(root)):
        raise Abort(f"{rel} is detached on this machine (placeholder); attach it first: aibos --workspace attach {start}")
    if not new or "/" in new or new in (".", "..") or new != new.strip():
        raise Abort(f"{new!r} is not a folder name")
    target = start.parent / new
    if os.path.lexists(target):
        raise Abort(f"{target} exists already")
    n = project.check_name(target)
    if not n.ok and not accept_name:
        raise Abort(f"the name {new} violates the name rule: " + "; ".join(n.problems)
                    + f"\n   proposal: {n.proposal} (keep the name with --accept-name)")
    new_rel = target.relative_to(root).as_posix()
    above = repo_above(start, root)
    plan = Plan()
    plan.add(f"rename the folder {rel} -> {new_rel} (with its subprojects)", lambda: os.rename(start, target))
    if above is not None:
        old_line = start.relative_to(above).as_posix()
        new_line = target.relative_to(above).as_posix()
        gi = above / ".gitignore"
        has = gi.is_file() and any(x.strip() == f"/{old_line}/" for x in gi.read_text(encoding="utf-8").splitlines())
        if has:
            plan.add(f"{gi}: /{old_line}/ -> /{new_line}/; commit only .gitignore",
                     lambda: rename_gitignore(above, old_line, new_line))
        else:
            plan.add(f"note: {gi} has no line /{old_line}/; it stays unchanged, /aibos-integrity shows the gap")
    if ws:
        known = [i.path for i in load(root) if rename_path(i.path, rel, new_rel) is not None] + \
                [p for p in removed(root) if rename_path(p, rel, new_rel) is not None]
        if known:
            plan.add(f"workspace.yaml: the paths of {len(known)} project(s) {rel} -> {new_rel}; commit only "
                     f"workspace.yaml (the next sync pushes it)", lambda: rename_entries(root, rel, new_rel))
        entries = local_entries(root)
        moved = [e for e in entries if rename_path(str(e["path"]), rel, new_rel) is not None]
        if moved:
            def local():
                for e in moved:
                    e["path"] = rename_path(str(e["path"]), rel, new_rel)
                write_local(root, entries)
            plan.add(f"{LOCAL}: {len(moved)} detached path(s) {rel} -> {new_rel}", local)
    trees = [p for p, _ in integrity.projects(start)]
    def register():
        for p in trees:
            ctx = context.Context(target / Path(p).relative_to(start))
            if ctx.mode == "aibos" and ctx.initialized:
                s = registry.Sync(ctx, with_root=False)
                if s:
                    s.apply()
    plan.add(f"write the registration of the skills anew in {len(trees)} project(s) of {new_rel}", register)
    if worker_paths(start):
        plan.add("~/.aibos/workers.yaml: project paths in the old folder -> the new one",
                 lambda: rename_workers(start, target))
    plan.add("the remote and name: in workspace.yaml stay (they act outside); sessions of Claude Code stay "
             "under the old path")
    for h in child_hints(start, new) + lock_from_hints(start):
        plan.add(h)
    if ui.MODE != "yes":
        say(f"=> rename {rel} to {new_rel} in {root.name}")
    ui.confirm(plan, "go on?", "cancelled")
    say(f"=> {rel} is now {new_rel}" + ("; the next sync pushes workspace.yaml and the .gitignore above" if ws else ""))
    return 0


def attach_removed(root, start, rel):
    """attach <path> for a path of removed: take the project back into the workspace (F242)."""
    plan = Plan()
    cloned, failed = [], []
    back = [e for e in removed_entries(root) if under(Item("", "", "", str(e["path"])), rel)]

    def manifest():
        move_entries(root, rel, False, f"AIBOS: {rel} wieder in den Workspace aufgenommen")
        report(".", "workspace.yaml", f"{len(back)} project(s) back in projects:")
    plan.add(f"workspace.yaml: move {', '.join(str(e['path']) for e in back)} back to projects:; "
             f"commit only workspace.yaml", manifest)
    missing = [e for e in back if not (root / str(e["path"])).exists()]
    for e in sorted(missing, key=lambda e: len(Path(str(e["path"])).parts)):
        plan.add(f"clone {e['path']} ({e.get('revision')})",
                 lambda e=e: try_clone(next(i for i in load(root) if i.path == str(e["path"])),
                                       root / str(e["path"]), cloned, failed))
    if missing:
        plan.add("make the cloned projects runnable (aibos --fetch, registration)",
                 lambda: [runnable(d) for d in cloned])
    if ui.MODE != "yes":
        say(f"=> take {rel} back into the workspace {root.name}")
    ui.confirm(plan, "go on?", "cancelled")
    say(f"=> {rel} is back in the workspace; the next sync pushes workspace.yaml")
    return 0


def attach_path(path):
    """aibos --workspace attach <path>: get a detached subtree back (F162, F167), or take a removed
    project back (F242)."""
    start = Path(os.path.abspath(path))
    root = root_of(start.parent if not start.exists() else start)
    activated(root)
    rel = start.relative_to(root).as_posix()
    if rel in removed(root):
        return attach_removed(root, start, rel)
    entries = local_entries(root)
    if not any(e["path"] == rel for e in entries):
        raise Abort(f"{rel} is not detached on this machine ({root / LOCAL})")
    extra = [x.name for x in start.iterdir() if x.name not in ("DETACHED.md", "DETACHED.command", ".DS_Store")] \
        if start.is_dir() else []
    if extra:
        raise Abort(f"{start} holds more than the placeholder ({', '.join(extra)}); nothing changed")
    items = [i for i in load(root) if under(i, rel)]
    plan = Plan()
    cloned = []

    def unplace():
        for n in ("DETACHED.md", "DETACHED.command", ".DS_Store"):
            if (start / n).exists():
                (start / n).unlink()
        if start.is_dir():
            start.rmdir()
        write_local(root, [e for e in entries if e["path"] != rel])
    plan.add(f"remove the placeholder of {rel} and its entry in {LOCAL}", unplace)
    failed = []
    for item in items:
        plan.add(f"clone {item.url} ({item.revision}) -> {item.path}",
                 lambda item=item, d=root / item.path: try_clone(item, d, cloned, failed))
    plan.add("make the cloned projects runnable (aibos --fetch, registration)",
             lambda: [runnable(d) for d in cloned])
    if ui.MODE != "yes":
        say(f"=> attach {rel} again")
    ui.confirm(plan, "go on?", "cancelled")
    say(f"=> {rel} attached")
    return 0


# ---------------------------------------------------------------------------
# aibos --integrity (spec 05, F2)
# ---------------------------------------------------------------------------

def integrity(start, results):
    """Rows and notes for the projects of the workspaces at or above start and of the workspaces
    below it (each checked project with .aibos/workspace.yaml, memo 73, B7) that lie below start."""
    roots = [find_root(start)] + [r.path for r in results if (r.path / FILE).is_file()]
    for root in dict.fromkeys(r for r in roots if r is not None):
        integrity_of(root, start, results)
    results.sort(key=lambda r: r.path.parts)          # report order of projects(): the tree


def integrity_of(root, start, results):
    from .integrity import Result
    try:
        items = load(root)
    except Abort as e:
        warn(str(e))
        return
    known = {r.path: r for r in results}
    gone = detached(root)
    for item in items:
        d = (root / item.path).resolve() if (root / item.path).exists() else root / item.path
        if start != d and start not in d.parents:
            continue
        depth = sum(1 for r in results if r.path != d and r.path in d.parents)   # projects above it
        if is_detached(item.path, gone):            # F169, F198: integer, the projects below not checked
            if any(Path(g) == Path(item.path) for g in gone):
                results[:] = [r for r in results if r.path != d]
                results.append(Result(d, depth, repo=True, init_note="detached"))
            continue
        if not d.exists():
            results.append(Result(d, depth, init_note="missing: clone"))
            continue
        why = conflict(item, d)
        r = known.get(d)
        if r is None:                               # a foreign repo without @/ (spec 06, L2)
            r = Result(d, depth, repo=True, init_note="foreign repo")
            from .integrity import commit_state, push_hints
            r.changed, r.new = commit_state(d)
            r.hints += push_hints(d)
            results.append(r)
        if why:
            r.hints.append(f"workspace: {why}")
            continue
        _, rev, _, _ = state(item, d)
        if rev != "ok":
            r.hints.append(f"workspace: revision {item.revision} is not in the checked out branch")
