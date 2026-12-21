# Stand der Umsetzung AIBOS v0.11.0

v0.11.0 entsteht in der verkürzten Form im Zug „--yes“; Umsetzungsplan mit den Schritten 0–8 in Memo 01 in `AIBOS-AA-AIbex-AIBOS/@Memo/V0.11/` (Festlegungen FL226–FL236), Absicht `@Plan/Intent.md` 4.0, Abnahmetest `@Spec/V0.11/01 Abnahme 0.11.0.md`.

v0.10.0 ist abgeschlossen (Tag `v0.10.0`); frühere Stände stehen in `STATUS.md` der Tags `v0.10.0`, `v0.9.1`, `v0.9.0`, `v0.7.1`, `v0.7.0`, `v0.6.6`, `v0.6.3`, `v0.6.2`, `v0.6.1` und `v0.6.0`.

| # | Schritt | Ergebnis | Stand |
|---|---|---|---|
| 0 | Ausgangsprüfung `tests/run` auf `v0.10.0` | 2102 grün | ☑ |
| 1 | Spec 01, 02, 04, 06 nachführen | Spec 01 *Begriffe* (Scope), Abschnitte v0.10.0 und v0.11.0; Spec 02 Sätze der Hooks und `/aibos-context`; Spec 04 *Fortschritt*; Spec 06 *Logo*, *Workflows*, *Laufzeit eines Befehls*, *rename* | ☑ |
| 2 | Pakettyp `workflow`, Logo-Prüfung; `t31-types.sh` | `package.TYPES` mit `workflow`; `package.logo_warnings`, Warnung in `fetch.check`; `t31` 22 Prüfungen | ☑ |
| 3 | Scope-Wortlaut in den Hooks, Skill `aibos-context`; `t06`, `t08` | „Ermittle Scope“, „Scope ermittelt (id, n Dateien)“ in `AIBOS-CONTEXT-MANDATORY` und `-CHECK`; Skill spricht von Scope; `t06` 94, `t08` 114 Prüfungen | ☑ |
| 4 | Fortschritt bei `--activate`; `t04` | `ui.progress`; `checking` auf stderr, `registering` auf stdout ab 10 Projekten; `t04` 92 Prüfungen | ☑ |
| 5 | `aibos --workspace rename`; `t32-rename.sh` | `workspace.rename` mit Ordner, `.gitignore` darüber, `workspace.yaml`, `workspace.local.yaml`, Registrierung, `workers.yaml`, Hinweisen; Hilfe in `bin/aibos`; `t32` 49 Prüfungen | ☑ |
| 6 | Live-Tests `changeover.sh`, `rothirsch.sh` entfernen | entfernt; Verweise in `README.md`, `tests/live/fresh.sh`, `dev/doc-outputs.sh` auf `tests/run t21` | ☑ |
| 7 | Kandidat `v0.11.0-rc1` | `VERSION`, `manifest.yaml` auf `0.11.0-rc1`; `tests/run` 2188 grün | ☑ |
| 8 | Abnahme im Sandkasten (A0–A6) | A0: `tests/run` 2188, Live-Tests `hooks` 9, `permit` 13, `workers` 14 grün; A1–A5 in `t31`, `t06`, `t04`, `t32`; A6 Lesen durch den Auftraggeber; A7 nach Rückfrage (Konzept-Repo V0.11, Memo 02) | ◐ |
