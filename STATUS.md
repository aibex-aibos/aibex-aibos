# Stand der Umsetzung AIBOS v0.13.0

v0.13.0 („Startbefehl des Assistenten“, Beta) entsteht als Rapid Prototyping (Lauf `rp-2026-12-31-01`) nach dem Plan `AA-AIbex-AIBOS/@Spec/V0.13/03 Plan 0.13.0.md` 1.0 (V0.13, Memo 03); Absicht `@Plan/Intent.md` 5.0, Spec `@Spec/V0.13/01 Startbefehl des Assistenten.md` 1.0, Abnahmetest `@Spec/V0.13/02 Abnahme 0.13.0.md` 1.0.

v0.12.0 ist abgeschlossen (Tag `v0.12.0`); frühere Stände stehen in `STATUS.md` der Tags `v0.12.0`, `v0.11.0`, `v0.10.0`, `v0.9.1`, `v0.9.0`, `v0.7.1`, `v0.7.0`, `v0.6.6`, `v0.6.3`, `v0.6.2`, `v0.6.1` und `v0.6.0`.

| # | Teilziel | Ergebnis | Stand |
|---|---|---|---|
| T0 | Ausgangslage | `main` auf `v0.12.0` (`443bd30`); `tests/run` 2189 grün; `VERSION` bleibt `0.12.0` bis zum Kandidaten (wie in 0.12.0) | ☑ |
| T1 | Spec im Code-Repo → rc1 | Spec 01 (Abschnitt v0.13.0, I7), 02 (Hooks Schritt 8a, `AIBOS-ASSISTANT-START`, Warnungen), 03 (Feld `start`, *Startbefehl* mit ST1–ST4, Meta-Block, `--assistants`, *Wechsel*), 04 (`start_timeout`), 06 (P3) nach `@Spec/V0.13/01` und F564, F565; neue Zeilen ohne „Workflow“ (0 Treffer); `tests/run` grün | ☑ |
| T2 | Feld und Prüfung | `start` in `assistant.py`, ST1, ST2, Meta-Block, `--assistants` | ☐ |
| T3 | Ausführung im Hook | SessionStart: ST3, ohne Shell, Umgebung, Zeitgrenze, Ausgabe, Warnungen | ☐ |
| T4 | Wechsel | `aibos --assistant` mit `AIBOS_SESSION_SOURCE=assistant` | ☐ |
| T5 | Windows und Live-Test | Weiterleiter nach `core.hook_command`; Live `hooks` mit `start` | ☐ |
| T6 | Kandidat zur Abnahme | Doku, `VERSION`, `manifest.yaml`, Tag; alle ☑ | ☐ |
