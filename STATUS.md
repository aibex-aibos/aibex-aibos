# Stand der Umsetzung AIBOS v0.12.0

v0.12.0 („Windows“) entsteht als Rapid Prototyping nach dem Umsetzungsplan in Memo 24 im Konzeptprojekt `B-Basics/BW-Windows` (freigegeben in Memo 25); Spec freigegeben in Memo 23 (Code `6b8abb6`), Absicht `BW-Windows/@Plan/Intent.md` 1.2, Abnahmetest `BW-Windows/@Spec/01 Abnahme 0.12.0.md`.

v0.11.0 ist abgeschlossen (Tag `v0.11.0`); frühere Stände stehen in `STATUS.md` der Tags `v0.11.0`, `v0.10.0`, `v0.9.1`, `v0.9.0`, `v0.7.1`, `v0.7.0`, `v0.6.6`, `v0.6.3`, `v0.6.2`, `v0.6.1` und `v0.6.0`.

| # | Teilziel | Ergebnis | Stand |
|---|---|---|---|
| T0 | Ausgangslage | `main` auf `6b8abb6` vorgespult (Spec 0.12.0); `tests/run` 2188 grün; Live-Tests `hooks` 9, `permit` 13, `workers` 14 grün | ☑ |
| T1 | Core für macOS → rc1 | `lib/aibos/core.py` (darwin); 47 `write_text` über `core.write_text` (LF, UTF-8, auch Python < 3.10), 22 `subprocess.run` über `core.run` (UTF-8), Rechte und `rmtree` im Core, `replace`/`rename_dir` mit Wiederholung unter Windows; `stdio_utf8` in `cli`, `context`, `permit`; `PYTHONUTF8=1` in `bin/aibos`; `.gitattributes` mit LF; `tests/py/test_core.py` 12 Tests; `tests/run` 2188 grün | ☑ |
| T2 | Python finden, `aibos.cmd` → rc2 | `core.python_candidates`, `find_python` (`python3`; unter Windows `python`, `py -3`, ohne Platzhalter aus `WindowsApps`), `venv_python` (`Scripts/python.exe`), `kit_key`, `cmd_forwarder`; `install.basic_kit`, venv, pip, compileall über den Core; Hinweise für Windows; `aibos.cmd` über Git Bash; `bin/aibos` mit `Scripts/python.exe` und `python`; `tests/py` 24 Tests; `tests/run` 2188 grün; `prefix()` unter Windows nach T4 (FL23) | ☑ |
| T3 | Weiterleiter in Texten → rc3 | `core.to_native`, `to_posix`, `home`, `forwarder_text`, `hook_command`, `is_forwarder_call` (alle Schreibweisen unter Windows), `same_path`, `managed_settings_files`; eingebaut in `context` (Block der Kernel-Skills, Texte der Hooks), `registry` (Hüllen), `skills`, `install` (Hooks), `permit` (E2, E4, R2, R3), `paths.home`; `tests/py` 35 Tests; `tests/run` 2188 grün; rc3 bei Willy 14/16: B2 ist die fehlende Git-Identität im Sandkasten, A4 ein falsches `cwd` im nachgespielten JSON; rc4: `permit` setzt `cwd` aus Git Bash mit `core.to_native` um, `dev/probe.sh` (Windows-`cwd`, Git-Identität im Sandkasten); rc4 macOS 16/16, Willys Windows-Rechner 16/16 | ☑ |
| T4 | Windows-Core und Grundumfang → rc4 | | ☐ |
