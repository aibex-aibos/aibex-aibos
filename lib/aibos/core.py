"""core: everything in AIBOS that depends on the operating system (spec 04, Plattformen und Core).

Only this module asks for the platform. PLATFORM is "darwin" for macOS and Linux and "win32" for
Windows. v0.12.0, T1: the darwin side behaves as before; the win32 side follows in T2-T4
(BW-Windows, memos 17, 24).
"""

import os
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


def replace(src, dst):
    """os.replace; under Windows retried while another program holds the file (FL13)."""
    return _retry(os.replace, src, dst)


def rename_dir(src, dst):
    """os.rename of a folder; under Windows retried while a file in it is held (FL13)."""
    return _retry(os.rename, src, dst)
