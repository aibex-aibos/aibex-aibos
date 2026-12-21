"""aibos --activate, --deactivate, --config (spec 04)."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from . import aibosinit, config, install, legacy, migrate, paths, semver, workspaces
from .ui import Abort, Plan, confirm, extra, progress, say, warn


def target(path):
    p = Path(os.path.realpath(path or paths.cwd()))   # physical, like the vault root (spec 02)
    if not p.is_dir():
        raise Abort(f"{p} is not a directory")
    return p


def effective(p):
    cfg = config.load(p)
    if cfg.aibos:
        return f"{p} runs with AIBOS {cfg.aibos} ({cfg.source['aibos']})"
    if cfg.legacy:
        return f"{p} runs in legacy mode (legacy: ai-brain)"
    return f"{p} has no binding (no effect); for ai-brain write legacy: ai-brain into its .aibos/config.yaml"


def plan_activation(tag, p, plan, installed=True, skip_root=False):
    """Add binding p to tag (with the changeover from v0.3) to plan; False if nothing to do.
    installed=False: the version is installed by an earlier step of the same plan (Distribution).
    skip_root: the package switch of the vault root is done by the outer plan (v0.9.1, B89)."""
    m = config.VERSION.match(tag)
    root = config.vault_root(p)
    if root is None:
        raise Abort(f"{p} is not in a vault (no directory named §… above it)")
    known = install.installations()
    if installed and (tag not in known or not known[tag][0].is_dir()):
        raise Abort(f"AIBOS {tag} is not installed; run: aibos --install {tag}")
    later = Plan()
    target = semver.Version.parse(m.group(1)).release()
    changes = migrate.plan(p, later, m.group(1)) if target >= semver.Version(0, 4) else []   # from v0.3
    if target >= semver.Version(0, 5):              # from v0.4 (spec 06, Umstellung von v0.4)
        changes += migrate.plan04(p, later, m.group(1), skip=root if skip_root else None)
    steps = None
    if p != root:                                   # a binding only at the vault root (V0.6, F5)
        raise Abort(f"{p} is not a vault root; AIBOS binds only a vault root: aibos --activate {tag} {root}")
    steps = aibosinit.Steps(p, plan, root=True)      # the vault root becomes the root project (spec 04)
    steps.structure()
    file = p / ".aibos" / "config.yaml"
    if file.is_file():
        try:
            data = config.read(file)
        except config.ConfigError as e:
            raise Abort(f"{e}; fix the file first")
        if config.VERSION.match(str(data.get("aibos") or "")) and \
                config.VERSION.match(str(data["aibos"])).group(1) == m.group(1):
            if not (steps and steps.changes) and not changes:
                return False
            what = None
        else:
            what = f"aibos: {m.group(1)} in {file}" + (f" (was {data['aibos']})" if data.get("aibos") else "")
    else:
        what = f"create {file} with aibos: {m.group(1)}"
    if what:
        plan.add(what, lambda: config.set_aibos(file, m.group(1)))
        if installed:                               # not when a distribution brings the kernel
            for note in distribution_notes(p, m.group(1)):
                plan.add(note)
    for note in old_hub_notes(p):                   # spec 04, Umstieg auf v0.8 (F471)
        plan.add(note)
    if file.is_file() and "legacy" in config.read(file):
        plan.add(f"remove legacy: from {file} (aibos: applies)", lambda: config.drop_key(file, "legacy"))
    from .fetch import open_files                  # V0.6, memo 02: only named
    for line in open_files(p):
        plan.add(line.replace("aibos --fetch commits nothing", "aibos --activate does not commit them"))
    if steps and steps.changes:
        steps.commit(extra=[".aibos/config.yaml"])
    plan.steps += later.steps                       # changeover from v0.3 after the activation (spec 06)
    return True


DIST_KERNEL = re.compile(r"""^kernel:\s*["']?==\s*([0-9][^"'\s#]*)""", re.M)
DIST_VERSION = re.compile(r"""^version:\s*["']?([0-9][^"'\s#]*)""", re.M)


def distribution_notes(root, version):
    """Notes on distributions in the vault root whose kernel: is not version (spec 04, aibos
    --activate, Distribution; V0.6, memos 108, 120: H5, F99); the binding is written anyway."""
    notes = []
    for d in sorted((root / "@" / "@!Package").glob("distribution-*")):
        try:
            text = (d / "manifest.yaml").read_text(encoding="utf-8")
        except OSError:
            continue
        k, v = DIST_KERNEL.search(text), DIST_VERSION.search(text)
        if k and k.group(1) != version:
            notes.append(f"note: {d.name} {v.group(1) if v else '?'} wants kernel =={k.group(1)}; "
                         f"update it with aibos --install {d.name}")
    return notes


# a reference to the old hub: a whole value, an owner before / or after github.com/, never the
# last part of a path such as @Package/aibex-aios (V0.8, memo 29: B75, F484)
OLD_HUB = re.compile(r"(?:(?<![/\w.-])|(?<=github\.com/))aibex-aios(?![\w.-])")


def old_hub_notes(root):
    """Notes on files of the vault root that still name aibex-aios (spec 04, Umstieg auf v0.8);
    changed by hand. Only references to the hub count (OLD_HUB)."""
    notes = []
    for rel in (".aibos/config.yaml", ".aibos/lock.yaml", ".aibos/workspace.yaml"):
        try:
            text = (Path(root) / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        lines = [str(i) for i, line in enumerate(text.splitlines(), 1) if OLD_HUB.search(line)]
        if lines:
            notes.append(f"note: {Path(root) / rel} still names aibex-aios (line {', '.join(lines)}); "
                         "change it to aibex-aibos by hand")
    return notes


DIST_DEPEND = re.compile(r"""^\s+([a-z0-9][a-z0-9-]*):\s*["']?(==\s*[^"'\s#]+)""")


def pin_notes(root):
    """v0.7.1 (spec 04, aibos --activate, Distribution; W4, F387, FL67): per distribution in the vault
    root the packages it pins with ==, always shown in the plan, also with nothing to do. Standard
    library only, like the rest of the activation (no PyYAML before the venv)."""
    notes = []
    for d in sorted((Path(root) / "@" / "@!Package").glob("distribution-*")):
        try:
            text = (d / "manifest.yaml").read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        pins, inside = [], False
        for line in text.splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if not line[0].isspace():
                inside = line.split(":")[0].strip() == "depends"
                continue
            m = DIST_DEPEND.match(line) if inside else None
            if m:
                pins.append(f"{m.group(1)} {m.group(2).replace(' ', '')}")
        v = DIST_VERSION.search(text)
        if pins:
            notes.append(f"note: {d.name} {v.group(1) if v else '?'} pins " + ", ".join(sorted(pins)))
    return notes


def vault_projects(root):
    """The vault root and all projects below it (as /aibos-integrity finds them), without the
    vaults inside it: a §-folder below root is a vault root of its own (V0.6, memos 111, 120: H7).
    /aibos-integrity keeps all projects (F100)."""
    from . import integrity
    own = Path(os.path.realpath(root))
    return [p for p, _ in integrity.projects(root) if config.vault_root(p) == own]


def plan_registration(root, plan):
    """Wrappers of the kernel skills at the vault root and in all projects (spec 03; V0.6, F18);
    False if all are up to date."""
    from . import context, registry
    projects = vault_projects(root)
    if config.load(root).kind == "aibos" and not any(checked(projects)):
        return False
    plan.add(f"register the wrappers of the kernel skills in {len(projects)} projects of {root}",   # B20
             lambda: register_vault(root))
    return True


def plan_templates(root, plan):
    """Missing lines of the .gitignore template in the projects of the vault (not the root, which
    aibosinit.Steps completes), one commit of only .gitignore each (V0.6, memos 188, 189: H28)."""
    from . import project
    todo = [(p, project.missing_gitignore_lines(p)) for p in vault_projects(root)
            if Path(p) != Path(root) and (Path(p) / ".git").exists()]
    todo = [(p, lines) for p, lines in todo if lines]
    if not todo:
        return False
    added = sorted({line for _, lines in todo for line in lines})
    plan.add(f"complete the .gitignore of {len(todo)} projects of {root} after the template "
             f"({', '.join(added)}); one commit of only .gitignore each", lambda: complete_templates(todo))
    return True


def complete_templates(todo):
    from . import project
    for p, lines in todo:
        gi = Path(p) / ".gitignore"
        have = gi.read_text(encoding="utf-8") if gi.is_file() else ""
        gi.write_text(have + ("" if not have or have.endswith("\n") else "\n") + "\n".join(lines) + "\n",
                      encoding="utf-8")
        project.git(p, "add", "--", ".gitignore")
        r = project.git(p, "commit", "-q", "-m", "AIBOS: .gitignore nach der Vorlage ergänzt", "--", ".gitignore")
        if r.returncode:
            warn(f"commit in {p} failed ({(r.stderr or r.stdout).strip()}); commit .gitignore by hand")


def checked(projects):
    """Whether each project needs its wrappers written, lazily, with progress on stderr (FL230)."""
    from . import context, registry
    for i, p in enumerate(projects, 1):
        progress("checking", i, len(projects), p, err=True)
        yield bool(registry.Sync(context.Context(p), with_root=False))


def register_vault(root):
    from . import context, registry
    projects = vault_projects(root)
    for i, p in enumerate(projects, 1):
        progress("registering", i, len(projects), p)     # v0.11: progress in big vaults (FL230)
        ctx = context.Context(p)
        if ctx.mode == "aibos" and ctx.initialized:
            s = registry.Sync(ctx, with_root=False)
            if s:
                s.apply()


def old_wrappers_due(tag, root):
    """The wrappers of earlier versions that the binding of root makes superfluous (F19)."""
    old = install.old_wrappers()
    if not old or not config.is_aibos(tag[1:]):
        return []
    if any(v != root and config.load(v).kind == "alt" for v in install.known_vaults()):
        return []
    return old


def offer_old_wrappers(tag, root):
    """After binding the last known vault below 0.6: remove the wrappers of earlier versions in
    ~/.claude/skills/ with its own question (spec 04, Umstieg auf v0.6; V0.6, F19, memo 49)."""
    old = install.old_wrappers()
    if not old or not config.is_aibos(tag[1:]):
        return
    if any(v != root and config.load(v).kind == "alt" for v in install.known_vaults()):
        say("   the wrappers of earlier versions in ~/.claude/skills/ stay: a known vault is still "
            "bound below 0.6")
        return
    if extra([f"remove {len(old)} wrappers of earlier versions in {old[0].parent} "
              f"({', '.join(d.name for d in old)})"], "remove them?",
             f"the wrappers of earlier versions stay in {old[0].parent}; to remove them run "
             f"aibos --activate {tag} {root} in a terminal"):
        import shutil
        for d in old:
            shutil.rmtree(d)
        say(f"   removed {len(old)} wrappers of earlier versions")


def activate(version, path=None):
    tag = install.normalize(version)
    if not config.VERSION.match(tag):
        raise Abort(f"{version} is not a version (v<MAJOR.MINOR.PATCH>)")
    p = target(path)
    if config.vault_root(p) == p:
        alt = legacy.alt_binding(p)                 # Altbindung: rebind with v0.7.3 first (FL137)
        if alt:
            print(legacy.alt_message(p, alt), file=sys.stderr)   # wording of spec 04 (FL137)
            return 1
    plan = Plan()
    bound = plan_activation(tag, p, plan)
    registers = config.is_aibos(tag[1:]) and plan_registration(p, plan)
    templates = config.is_aibos(tag[1:]) and plan_templates(p, plan)
    pins = pin_notes(p) if config.vault_root(p) == p else []
    workers = install.plan_worker_forwarders(plan, Path(__file__).resolve().parents[2])   # v0.7.3: H92, F444
    listing = workspaces.plan_add(plan, p, " (workspace list)")   # v0.8: F465
    if not bound and not registers and not templates and not workers and not listing:
        say(f"=> {effective(p)}, nothing to do")
        for note in pins:
            say(f"   {note}")
        offer_old_wrappers(tag, p)
        return 0
    for note in pins:
        plan.add(note)
    due = old_wrappers_due(tag, p)
    if due:
        plan.add(f"then with its own question: remove {len(due)} wrappers of earlier versions in {due[0].parent}")
    say(f"=> activate AIBOS {tag} for {p}")
    if not confirm(plan, "activate?", "activation cancelled"):
        return 1
    say(f"=> {effective(p)}")
    offer_old_wrappers(tag, p)
    say("   the master context and the skill registration apply from the next chat")
    return 0


def deactivate(path=None):
    p = target(path)
    root = config.vault_root(p)
    if root is not None and p != root:
        raise Abort(f"{p} is not a vault root; a binding exists only at the vault root {root}")
    file = p / ".aibos" / "config.yaml"
    data = {}
    if file.is_file():
        try:
            data = config.read(file)
        except config.ConfigError as e:
            raise Abort(f"{e}; fix the file first")
    if "aibos" not in data:
        say(f"=> no aibos: in {file}, nothing to do; {effective(p)}")
        return 0
    plan = Plan()
    left = [k for k in data if k != "aibos"]
    plan.add(f"remove aibos: {data['aibos']} from {file}"
             + (f" ({', '.join(left)} stay)" if left else " (the file is then empty and removed)"),
             lambda: config.drop_aibos(file))
    workspaces.plan_drop(plan, p, " (workspace list)")   # v0.8: F465
    say(f"=> deactivate AIBOS for {p}")
    if not confirm(plan, "deactivate?", "deactivation cancelled"):
        return 1
    say(f"=> {effective(p)}")
    say("   applies from the next chat")
    return 0


def show(path=None):
    p = target(path)
    cfg = config.load(p)
    for line in config.describe(cfg):
        say(line)
    return 0
