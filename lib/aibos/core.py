"""core: everything in AIBOS that depends on the operating system (spec 04, Plattformen und Core).

Only this module asks for the platform. PLATFORM is "darwin" for macOS and Linux and "win32" for
Windows. v0.12.0, T1: the darwin side behaves as before; the win32 side follows in T2-T4
(BW-Windows, memos 17, 24).
"""

import os
import re
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

PLATFORM = "win32" if sys.platform == "win32" else "darwin"
RETRIES = 5                                         # replace, rename_dir under Windows (FL13)
LOCKED = (5, 32)                                    # WinError: access denied, sharing violation


# ---------------------------------------------------------------------------
# writing: LF and UTF-8 on every platform (FL7; W13)
# ---------------------------------------------------------------------------

def write_text(path, text):
    """Write text with line ending LF and UTF-8, on every platform (also with Python < 3.10)."""
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def write_script(path, text):
    """Write a script with LF and UTF-8; executable where the platform knows the bit."""
    write_text(path, text)
    if PLATFORM != "win32":
        Path(path).chmod(0o755)


# ---------------------------------------------------------------------------
# input and output: UTF-8 (W12)
# ---------------------------------------------------------------------------

def stdio_utf8():
    """Read stdin and write stdout, stderr in UTF-8, whatever the locale says."""
    for s in (sys.stdin, sys.stdout, sys.stderr):
        try:
            if s is not None and (s.encoding or "").lower().replace("-", "") != "utf8":
                s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError, OSError):
            pass


def run(cmd, **kw):
    """subprocess.run; text mode is UTF-8 unless the caller names an encoding."""
    if (kw.get("text") or kw.get("universal_newlines")) and "encoding" not in kw:
        kw["encoding"] = "utf-8"
    return subprocess.run(cmd, **kw)


# ---------------------------------------------------------------------------
# permissions and removal (W14)
# ---------------------------------------------------------------------------

def make_readonly(root):
    """Remove write permission below root; symlinks are skipped (they point outside)."""
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        for name in filenames + dirnames:
            p = os.path.join(dirpath, name)
            st = os.lstat(p)
            if not stat.S_ISLNK(st.st_mode):
                os.chmod(p, stat.S_IMODE(st.st_mode) & ~0o222)
    os.chmod(root, stat.S_IMODE(os.lstat(root).st_mode) & ~0o222)


def make_writable(root):
    """Give write permission back below root (also read-only files in .git)."""
    if not os.path.lexists(root):
        return
    os.chmod(root, stat.S_IMODE(os.lstat(root).st_mode) | 0o200)
    for dirpath, dirnames, filenames in os.walk(root):
        for name in dirnames + filenames:
            p = os.path.join(dirpath, name)
            st = os.lstat(p)
            if not stat.S_ISLNK(st.st_mode):
                os.chmod(p, stat.S_IMODE(st.st_mode) | 0o200)


def rmtree(root, missing_ok=True):
    """Remove a tree, also with read-only files; a missing tree is fine unless missing_ok is False."""
    if not os.path.lexists(root):
        if missing_ok:
            return
        raise FileNotFoundError(root)
    if os.path.islink(root) or not os.path.isdir(root):
        os.remove(root)
        return
    make_writable(root)
    shutil.rmtree(root)


def _retry(fn, *args):
    for i in range(RETRIES):
        try:
            return fn(*args)
        except PermissionError as e:
            if PLATFORM != "win32" or getattr(e, "winerror", None) not in LOCKED or i == RETRIES - 1:
                raise
            time.sleep(0.2 * (i + 1))


# ---------------------------------------------------------------------------
# Python (W1, W7; FL13)
# ---------------------------------------------------------------------------

PROBE = "import sys, venv, ensurepip; print('%d %d' % sys.version_info[:2])"


def python_candidates(path=None):
    """Commands that may start a Python, in this order: python3 on macOS and Linux; python, then
    py -3 under Windows. The placeholder from the Microsoft Store (WindowsApps) does not count."""
    if PLATFORM != "win32":
        found = shutil.which("python3", path=path)
        return [[found]] if found else []
    out = []
    found = shutil.which("python", path=path)
    if found and "windowsapps" not in found.replace("/", "\\").lower():
        out.append([found])
    py = shutil.which("py", path=path)
    if py:
        out.append([py, "-3"])
    return out


def find_python(minimum=(3, 11), path=None):
    """The first Python of python_candidates with at least `minimum` and the modules venv and
    ensurepip, as a command list; None if there is none."""
    for cmd in python_candidates(path):
        try:
            r = run([*cmd, "-c", PROBE], capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if r.returncode == 0:
            try:
                if tuple(int(x) for x in r.stdout.split()[:2]) >= tuple(minimum):
                    return cmd
            except ValueError:
                pass
    return None


def venv_python(venv):
    """The Python of a venv: <venv>/bin/python, under Windows <venv>/Scripts/python.exe."""
    venv = Path(venv)
    return venv / "Scripts" / "python.exe" if PLATFORM == "win32" else venv / "bin" / "python"


def kit_key():
    """Key of the install hints for the basic kit: darwin, linux or win32."""
    if PLATFORM == "win32":
        return "win32"
    return "darwin" if sys.platform == "darwin" else "linux"


# ---------------------------------------------------------------------------
# forwarder for PowerShell and cmd (spec 04, Windows; F16)
# ---------------------------------------------------------------------------

CMD_MARK = "rem forwarder: ~/.aibos/bin/aibos.cmd"
CMD_FORWARDER = f"""@echo off
{CMD_MARK} (AIBOS, spec 04: Plattformen und Core)
rem Calls the bash forwarder next to this file with bash.exe of Git for Windows; same choice of version.
setlocal
set "AIBOS_BASH=%ProgramFiles%\\Git\\bin\\bash.exe"
if not exist "%AIBOS_BASH%" for %%B in (bash.exe) do set "AIBOS_BASH=%%~$PATH:B"
if "%AIBOS_BASH%"=="" (
   echo *** aibos: Git Bash not found; install Git for Windows 1>&2
   exit /b 1
)
"%AIBOS_BASH%" "%~dp0aibos" %*
"""


# ---------------------------------------------------------------------------
# the forwarder in texts, hooks and the release (W10, W15; spec 02, 03, 04)
# ---------------------------------------------------------------------------

DRIVE = re.compile(r"^([A-Za-z]):[\\/]")
MSYS = re.compile(r"^/([A-Za-z])(/|$)")


def to_native(path):
    """A path as the platform writes it; under Windows a Git Bash path /c/Users/x becomes C:/Users/x
    (forward slashes, which Python and Git Bash both read)."""
    s = str(path)
    if PLATFORM != "win32":
        return s
    m = MSYS.match(s)
    if m:
        s = m.group(1).upper() + ":/" + s[len(m.group(0)):]
    return s.replace("\\", "/")


def to_posix(path):
    """Under Windows C:\\Users\\x or C:/Users/x as Git Bash writes it, /c/Users/x; elsewhere unchanged."""
    s = str(path)
    if PLATFORM != "win32":
        return s
    s = s.replace("\\", "/")
    m = DRIVE.match(s)
    return "/" + m.group(1).lower() + "/" + s[3:] if m else s


def home():
    """The home folder; under Windows HOME from Git Bash (/c/Users/x) is converted, USERPROFILE is the fallback."""
    h = os.environ.get("HOME") or (os.environ.get("USERPROFILE") if PLATFORM == "win32" else None)
    return Path(to_native(h)) if h else Path.home()


def forwarder_text(path=None):
    """The forwarder as it stands in every text of AIBOS: absolute; under Windows with / and drive
    letter (C:/Users/x/.aibos/bin/aibos), because Git Bash drops backslashes (W10)."""
    if path is None:
        from . import paths
        path = paths.forwarder()
    return to_native(path)


def hook_command(args):
    """Command of an AIBOS hook in settings.json: forwarder_text() and the arguments (spec 02)."""
    return f"{forwarder_text()} {args}"


def _norm(s):
    """Comparable form of a path under Windows: /, no Git Bash prefix, lower case."""
    return to_native(s).lower()


def is_forwarder_call(command, forwarders):
    """E2: the command starts with one of the forwarders, bare or in quotes, then a blank or the end.
    Under Windows every spelling counts: C:/…, c:/…, /c/…, with \\ instead of /, any case (W10)."""
    c = command.strip()
    for f in forwarders:
        for p in (f, f'"{f}"', f"'{f}'"):
            if c == p or c.startswith(p + " "):
                return True
    if PLATFORM != "win32":
        return False
    for q in ('"', "'", ""):
        if q and not c.startswith(q):
            continue
        body = c[len(q):]
        end = body.find(q) if q else (body.find(" ") if " " in body else len(body))
        if end < 0:
            continue
        head, rest = body[:end], body[end + len(q):]
        if rest and not rest.startswith(" "):
            continue
        if any(_norm(head) == _norm(f) for f in forwarders):
            return True
    return False


def same_path(a, b):
    """Two paths are the same; under Windows without regard to case and separators (FL14)."""
    if PLATFORM != "win32":
        return str(a) == str(b)
    return _norm(a) == _norm(b)


def managed_settings_files():
    """Managed settings of Claude Code read by the release (E4); under Windows none until the place is
    known from a source; AIBOS_MANAGED_SETTINGS overrides everywhere (FL9)."""
    env = os.environ.get("AIBOS_MANAGED_SETTINGS")
    if env:
        return [Path(env)]
    if PLATFORM == "win32":
        return []
    return [Path("/Library/Application Support/ClaudeCode/managed-settings.json"),   # macOS
            Path("/etc/claude-code/managed-settings.json")]                          # Linux


# ---------------------------------------------------------------------------
# basic scope under Windows (spec 04, Windows; F8, FL6, FL11)
# ---------------------------------------------------------------------------

BASIC = {"--context", "--register", "--assistant", "--init", "--integrity", "--activate", "--deactivate",
         "--fetch", "--deploy", "--install", "--versions", "--config", "--style", "--ticket", "--skill",
         "--gui", "--library", "--hubs", "--workspaces", "--version", "-?", "--help"}


def version():
    """Version of the running kernel, from VERSION next to lib/."""
    try:
        return (Path(__file__).resolve().parents[2] / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return "?"


def not_on_windows():
    """The fixed sentence after "*** aibos <command>: " (spec 04, FL6)."""
    return f'not available on Windows in AIBOS {version()}; see the spec 04, "Plattformen und Core"'


def out_of_scope(cmd, args):
    """Under Windows: the command if it lies outside the basic scope, else None; never on macOS."""
    if PLATFORM != "win32":
        return None
    if cmd not in BASIC:
        return cmd
    if cmd == "--install" and "--system" in args:
        return "--install --system"
    if cmd == "--workspaces" and [a for a in args if a != "--json"]:
        return "--workspaces " + args[0]           # only reading the list is in the basic scope
    return None


def uid():
    """The uid of the current user; None under Windows, where files have no uid that counts (W17)."""
    return None if PLATFORM == "win32" else os.getuid()


def prefix():
    """The system place of installations (/opt/aibos); None under Windows: no --system (FL8)."""
    return None if PLATFORM == "win32" else Path("/opt/aibos")


def cloud_roots():
    """Folders below the home folder that a cloud service synchronises (spec 06, sync:; W16)."""
    if PLATFORM == "win32":
        return ("OneDrive", "Dropbox", "iCloudDrive", "Google Drive")
    return ("Library/CloudStorage", "Library/Mobile Documents", "Dropbox")


RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def valid_folder_name(name):
    """A name that can be a folder: not empty, no /; under Windows also none of \\ : * ? " < > |,
    no reserved name like CON or NUL and no dot or blank at the end."""
    if not name or not name.strip() or "/" in name:
        return False
    if PLATFORM != "win32":
        return True
    if any(c in name for c in '\\:*?"<>|') or name[-1] in ". ":
        return False
    return name.split(".")[0].upper() not in RESERVED


def link(src, dst):
    """A symlink dst -> src; under Windows without the right (WinError 1314) a copy (F12)."""
    try:
        os.symlink(src, dst, target_is_directory=os.path.isdir(os.path.join(os.path.dirname(str(dst)), str(src))))
    except OSError as e:
        if PLATFORM != "win32" or getattr(e, "winerror", None) != 1314:
            raise
        real = os.path.join(os.path.dirname(str(dst)), str(src))
        if os.path.isdir(real):
            shutil.copytree(real, dst)
        else:
            shutil.copy2(real, dst)


def git_identity_ok():
    """git can name the author of a commit (user.name, user.email or what git derives itself);
    under Windows git derives nothing, so commits of AIBOS fail without them (B2)."""
    try:
        return run(["git", "var", "GIT_COMMITTER_IDENT"], capture_output=True, text=True).returncode == 0
    except OSError:
        return True                                 # no git: the basic kit reports that


def cmd_forwarder():
    """Name and text of the forwarder for PowerShell and cmd; None on macOS and Linux."""
    return ("aibos.cmd", CMD_FORWARDER) if PLATFORM == "win32" else None


def replace(src, dst):
    """os.replace; under Windows retried while another program holds the file (FL13)."""
    return _retry(os.replace, src, dst)


def rename_dir(src, dst):
    """os.rename of a folder; under Windows retried while a file in it is held (FL13)."""
    return _retry(os.rename, src, dst)
