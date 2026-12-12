# Stand der Umsetzung AIBOS v0.9.0

v0.9.0 bringt den Dialog-Stil: Style-Settings in `@/@Style/style.md` entlang der Kette, Block `<aibos-style>`, `aibos --style`, `trust.sync` statt `sync: auto-push` (Spec 01–04, 06). Kurzer Umsetzungsplan: Memo 10 in `AIBOS-AA-AIbex-AIBOS/@Memo/V0.9/`, freigegeben in Memo 11 (Spec freigegeben in Memo 09, Code `33af66d`). Jeder Schritt wird im selben Commit `Schritt N: …` abgehakt, der ihn abschließt.

v0.8.0 ist abgeschlossen (Tag `v0.8.0`); frühere Stände stehen in `STATUS.md` der Tags `v0.7.1`, `v0.7.0`, `v0.6.6`, `v0.6.3`, `v0.6.2`, `v0.6.1` und `v0.6.0`.

| # | Schritt | Ergebnis | Spec | Stand |
|---|---|---|---|---|
| 0 | **Repo auf 0.9:** `VERSION`, `manifest.yaml` `0.9.0-dev`; `STATUS.md` neu; `CLAUDE.md` mit den Memos von 0.9; Ausgangsprüfung | Ausgangsprüfung auf 0.8.0 (Python der Installation 0.8.0 vorn im `PATH`): `tests/run` 2004 grün; Live-Tests hooks 9, outside 6, permit 13, skills 9, assistants 13, workers 14, fresh 24 grün. `changeover` (8 grün, 18 rot) und `rothirsch` (1 grün, 24 rot) sind seit v0.8 veraltet: Umstieg 0.6 → 0.7 entfernt bzw. Test-Distribution `1.2.0-rc8` nicht auflösbar; Ticket an `aibos`, für 0.9 ausgenommen (V0.9, Memo 12: F512). `VERSION` und `manifest.yaml` `0.9.0-dev`; `CLAUDE.md` mit Plan und Memos von 0.9. Danach `tests/run` 2004 grün | 01 | ☑ abgeschlossen |
| 1 | **Style lesen:** `lib/aibos/style.py`, `aibos --style [<pfad>] [--json]`; Test `t29-style.sh` | | 02, 03, 04 | ☐ |
| 2 | **Master-Kontext:** K7, Block `<aibos-style>`, id, `<aibos-workspace>` nach `trust.sync` | | 02 | ☐ |
| 3 | **Stehendes Ja:** `--auto-push on\|off` schreibt `trust.sync` in `style.md` | | 06 | ☐ |
| 4 | **Kernel-Skill `/aibos-sync`:** `style: [trust.sync]`, Batch; README, `doc/README.md` | | 03 | ☐ |
| 5 | **Begleitpakete:** Tickets an `knowledge-guided-dialog` und `distribution-capricorn`; Suche nach Verbrauchern | | 01 | ☐ |
| 6 | **Kandidat** `0.9.0-rc1` | | 01 | ☐ |
