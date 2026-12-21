# Stand der Umsetzung AIBOS v0.10.0

v0.10.0 entsteht im Rapid Prototyping (Lauf `rp-2026-12-21-01` im Konzeptprojekt); die Themen stehen im Aufgreifen-Memo 36 in `AIBOS-AA-AIbex-AIBOS/@Memo/V0.9/`. Je Iteration ein Teilziel; jeder Kandidat `v0.10.0-rc<n>` führt diese Tabelle nach.

v0.9.1 ist abgeschlossen (Tag `v0.9.1`); frühere Stände stehen in `STATUS.md` der Tags `v0.9.1`, `v0.9.0`, `v0.7.1`, `v0.7.0`, `v0.6.6`, `v0.6.3`, `v0.6.2`, `v0.6.1` und `v0.6.0`.

| # | Teilziel | Ergebnis | Spec | Stand |
|---|---|---|---|---|
| T1 | **Pakettyp `plugin`** mit Bezug auf `knowledge-plugins` (Memo 36, Nr. 19) | `package.TYPES` mit `plugin`; kein Modul, keine Elemente; Prüfung beim Holen `package.plugin_problems` (Name `plugin-<name>`, `plugin/plugin.json` lesbar, `id` = Name ohne `plugin-`); Spec 06, Abschnitt *Plugins*, nennt `knowledge-plugins` als Quelle der Regel. Test `t30-plugin.sh` (12 Prüfungen) | 06 | ☑ freigegeben auf `0.10.0-rc1` (Konzept-Repo V0.10, Memo 55) |
| T2 | weitere Themen aus Memo 36 (Scope, Pakettyp `workflow`, Paket-Logo, Laufzeit von `--run`, Fortschritt, Live-Tests, Projekt umbenennen) | | | ☐ |
