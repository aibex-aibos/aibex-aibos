# Stand der Umsetzung AIBOS v0.9.1

v0.9.1 ist ein Patch: B89 (doppelte Sicherung bei `aibos --install` einer Distribution mit `kernel:` an der Vault-Root), die Meldung beim Abbruch nach dem Rechnerteil und B90 (Holen ohne Bereich bricht an einem alten Manifest ab) (Spec 01, 06). Kurzer Umsetzungsplan: Memo 42 in `AIBOS-AA-AIbex-AIBOS/@Memo/V0.9/` (Absicht Memo 40, Skizze Memo 41, Freigabe von Spec und Plan mit F535 in Memo 42). Jeder Schritt wird im selben Commit `v0.9.1 Schritt N: …` abgehakt, der ihn abschließt.

v0.9.0 ist abgeschlossen (Tag `v0.9.0`); frühere Stände stehen in `STATUS.md` der Tags `v0.9.0`, `v0.7.1`, `v0.7.0`, `v0.6.6`, `v0.6.3`, `v0.6.2`, `v0.6.1` und `v0.6.0`.

| # | Schritt | Ergebnis | Spec | Stand |
|---|---|---|---|---|
| 0 | **Ausgangsprüfung** auf `v0.9.0` | `tests/run` 2075 grün (Python der Installation 0.9.0 vorn im `PATH`) | — | ☑ abgeschlossen |
| 1 | **Spec** 01 und 06 nach Memo 41 mit FL218, FL219 | Spec 06: *Standardbereich* (Suche von oben, `note: … skipped`), *Resolver* Schritt 2, *Distributionen* (Paketwechsel der Root im Plan der Distribution, Meldung nach dem Rechnerteil); Spec 01: Unterabschnitt *v0.9.1*, Abnahmetest von v0.9.1 | 01, 06 | ☑ abgeschlossen |
| 2 | **B90:** Suche von oben, unlesbare Manifeste überspringen | `Resolver.manifest()`/`runs()` mit Hinweis `note: <paket> <version>: <meldung>; skipped`, `choose()` von oben; `fetch.fetch()` ohne Bereich bricht bei der ersten passenden Version ab; Hinweise im Plan und unter einem Konflikt (damit die Meldung eines kaputten Manifests sichtbar bleibt, `t17`). Test: `t16` (+5) | 06 | ☑ abgeschlossen |
| 3 | **B89 und Meldung** | `distribution.install_distribution()` übernimmt den Paketwechsel der Root (`migrate.Change04`) vor dem Auflösen und ruft `activate.plan_activation(…, skip_root=True)`, das den Paketschritt der Root in `migrate.plan04(…, skip=root)` weglässt (nicht bei Umbenennungen aus v0.4); `Fetch.run()` meldet nach einem Rechnerteil `the vault is restored, what is installed on the machine stays`. Test: `t21` (+10) | 06 | ☑ abgeschlossen |
| 4 | **Kandidat** `0.9.1-rc1` | `VERSION` und `manifest.yaml` `0.9.1-rc1`, lokaler Tag `v0.9.1-rc1` (annotiert, V0.9, Memo 42). `tests/run` 2090 grün | 01 | ☑ abgeschlossen |
