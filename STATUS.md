# Stand der Umsetzung AIBOS v0.14.0

v0.14.0 („Strenge und tolerante Distributionen“) entsteht als Rapid Prototyping (Lauf `rp-2027-01-01-05`) nach dem Plan `AA-AIbex-AIBOS/@Spec/V0.14/03 Plan 0.14.0.md` 1.0 (V0.14, Memo 06); Absicht `@Plan/Intent.md` 6.0, Spec `@Spec/V0.14/02 Strenge und tolerante Distributionen.md` 1.0, Abnahmetest `@Spec/V0.14/01 Abnahme 0.14.0.md` 1.0.

v0.13.2 ist abgeschlossen (Tag `v0.13.2`); die Stände von 0.13.0–0.13.2 stehen unten.

| # | Teilziel | Ergebnis | Stand |
|---|---|---|---|
| T0 | Ausgangslage | `main` auf `v0.13.2` (`886fc8a`); `tests/run` 2250 grün (mit dem Python der Installation 0.13.2 vorn im `PATH`); `VERSION` bleibt `0.13.2` bis zum Kandidaten (wie in 0.13.0) | ☑ |
| T1 | Spec im Code-Repo → rc1 | Spec 06 (Begriff, `pinning` und Abbildung in *`manifest.yaml`*, *Prüfung beim Holen* mit FL261, *Resolver* Schritt 2 mit Vorzug FL263 und Schritt 5 mit beiden Notizen FL264, *Distributionen* mit den Zeilen *Versionen*, *Strenge*, *Übersteuern* und neuem Abschnitt *Strenge* FL262, FL265, FL266, *Konfiguration und Lock* mit `tested`), Spec 03 (`/aibos-distribution`, Schritt 3a), Spec 01 (Abschnitt v0.14.0, `related`) nach `@Spec/V0.14/02`; Notizen wörtlich wie dort (`grep -c`); `tests/run` 2250 grün | ☑ |
| T2 | Manifest → rc2 | `package.py`: Feld `Manifest.pinning` (Name → `strict`/`tolerant`, nur bei `type: distribution`), `pinning:` und Abbildung `{range, pinning}` in `depends` mit den Meldungen aus Spec 06, FL261 über `allows_013` (FL269: `requires.aibos` lässt eine Version 0.13.x zu); `depends` bleibt `Name → ==v`, Resolver und Holen unverändert streng. Test-Hub: `skill-probe` 0.1.0, 0.2.0; `assistant-probe` 0.1.0–0.3.0; `distribution-streng`, `-tolerant`, `-gemischt`, `-alt`; `t15` nimmt `distribution-alt` als absichtlich kaputt aus. `tests/t34-pinning.sh` 33 Prüfungen (A7); `tests/run` 2283 grün (in vier Teilen `t0`–`t3`) | ☑ |
| T3 | Resolver → rc3 | `resolver.py`: `binding()` macht aus einer toleranten Bindung `>=v,<U` (FL262) mit Vorzug `v`; `choose(…, prefer)` nimmt nach der gebundenen Version den Vorzug (FL263); `Pick.tested`, `tested_by` bei Abweichung (FL270, geschrieben in T4); bei mehreren Distributionen der höchste Vorzug (FL271); `pin_notes` mit dem Wortlaut von FL264 und der Notiz `… tests <paket> <v>; a version below <v> is not allowed`; `only_tolerant()`: `distribution.py` lässt den Hinweis auf *Übersteuern* nur weg, wenn alle Bereiche der Distribution im Konflikt tolerant sind. `fetch.py`: `--upgrade <paket>` auch für eine Abhängigkeit in `lock.yaml` (FL272; Spec 06, CLI und *Strenge*). `t21` mit neuem Wortlaut; `t34` 53 Prüfungen (A1–A5, A7, A9); Resolver-Prüfungen in `t34` statt `tests/py` (dort nur der plattformneutrale Kern); `tests/run` 2303 grün (in vier Teilen) | ☑ |
| T4 | Lock und Anzeige → rc4 | `fetch.py`: `tested` im Lock zwischen `requested` und `required_by`, nur bei Abweichung; Plan-Zeile `note: <paket> <version> is above <v> tested by <distribution> <version>` (nur mit `--plan`, `--yes` zeigt keinen Plan); `from_lock` behält `tested` beim Abgleich ohne Netz. `integrity.tested_notes()` liest `lock.yaml` ohne PyYAML; `/aibos-integrity` nennt die Hinweise unter *Notes*, das Ergebnis bleibt gleich (FL265); `skills.listing` nennt sie je Projekt der Kette mit dem Projekt in Klammern (FL273; Spec 06, *Strenge*). `t34` 64 Prüfungen (A2, A3, A6 Scope und Integrität, A9); `tests/run` 2314 grün (in vier Teilen) | ☑ |
| T5 | Skill `/aibos-distribution` → rc5 | `skills/aibos/aibos-distribution/SKILL.md`: Schritt 3a mit der Frage „Wie streng bindet die Distribution?“ und den Ausnahmen aus dem Vergleich von `lock.yaml` mit `depends` des letzten Releases (lokales Paket-Repo mit `git -C`, sonst `aibos --library`; FL274), `requires.aibos >=0.14` bei `pinning`; Schritt 6 zeigt `pinning` und Abbildungen; Vorlage mit Abbildung. `allowed-tools` unverändert. `t08` 117 Prüfungen (3 neu); `tests/run` 2317 grün (in vier Teilen). Die Probe mit einer Session ist A8 (nach dem Release) | ☑ |
| T6 | Kandidat zur Abnahme → rc6 | Doku: Tutorial 05, Abschnitt *Streng oder tolerant (ab AIBOS 0.14)*; `doc/README.md` unverändert (nennt die Dateien, keine Inhalte). A6 Verbraucher: `mod-aibos-cockpit` `readPackages` mit `deno` über ein Lock mit `tested:` ohne Fehler; `app-aibex-studio` `parseLockPackages` übergeht unbekannte Schlüssel (gelesen, FL275). Prüfliste `anja-pruefen` für den Kernel ohne Befund. `tests/run` 2317 grün (in vier Teilen); alle ☑ | ☑ |

# Stand der Umsetzung AIBOS v0.13.2

v0.13.2 (Patch) entsteht als Rapid Prototyping (Lauf `rp-2027-01-01-02`) aus dem Wunsch von iHux, dass die Prüfzeile bei jeder Nachricht denselben Wortlaut bekommt wie die neue Startmeldung.

| # | Teilziel | Ergebnis | Stand |
|---|---|---|---|
| S1 | Prüfzeile wie Startmeldung → rc1 | `context.context_check_message(…, with_assistant)`: mit `AIBOS-ASSISTANT-CHECK` verlangt `AIBOS-CONTEXT-CHECK` die Scope-Sätze erst nach Scope und Assistent, einmal, in der Form des Assistenten; ohne Assistent wie bisher; Spec 02 *Texte der Hooks*; `t06` 101 Prüfungen; `tests/run` 2250 grün | ☑ |

# Stand der Umsetzung AIBOS v0.13.1

v0.13.1 (Patch) entsteht als Rapid Prototyping (Lauf `rp-2026-12-31-03`) aus dem Ticket `2026-12-31-2319 Scope-Meldung erst nach dem Laden des Assistenten` (AA-AIbex-AIBOS, `@/@!Ticket/§AIBOS-MAA-Anja-AIBOS-Expert/`).

| # | Teilziel | Ergebnis | Stand |
|---|---|---|---|
| S1 | Scope-Sätze nach Scope und Assistent → rc1 | `context.mandatory_message(…, with_assistant)`: mit Assistent der Session verlangt `AIBOS-CONTEXT-MANDATORY` „Ermittle Scope“ und „Scope ermittelt …“ erst nach Scope und Assistent, einmal, in der Form des Assistenten; ohne oder mit unbekanntem Assistenten wie bisher; Spec 02 *Texte der Hooks*; `t06` 99 Prüfungen; `tests/run` 2248 grün | ☑ |

# Stand der Umsetzung AIBOS v0.13.0

v0.13.0 („Startbefehl des Assistenten“, Beta) entsteht als Rapid Prototyping (Lauf `rp-2026-12-31-01`) nach dem Plan `AA-AIbex-AIBOS/@Spec/V0.13/03 Plan 0.13.0.md` 1.0 (V0.13, Memo 03); Absicht `@Plan/Intent.md` 5.0, Spec `@Spec/V0.13/01 Startbefehl des Assistenten.md` 1.0, Abnahmetest `@Spec/V0.13/02 Abnahme 0.13.0.md` 1.0.

v0.12.0 ist abgeschlossen (Tag `v0.12.0`); frühere Stände stehen in `STATUS.md` der Tags `v0.12.0`, `v0.11.0`, `v0.10.0`, `v0.9.1`, `v0.9.0`, `v0.7.1`, `v0.7.0`, `v0.6.6`, `v0.6.3`, `v0.6.2`, `v0.6.1` und `v0.6.0`.

| # | Teilziel | Ergebnis | Stand |
|---|---|---|---|
| T0 | Ausgangslage | `main` auf `v0.12.0` (`443bd30`); `tests/run` 2189 grün; `VERSION` bleibt `0.12.0` bis zum Kandidaten (wie in 0.12.0) | ☑ |
| T1 | Spec im Code-Repo → rc1 | Spec 01 (Abschnitt v0.13.0, I7), 02 (Hooks Schritt 8a, `AIBOS-ASSISTANT-START`, Warnungen), 03 (Feld `start`, *Startbefehl* mit ST1–ST4, Meta-Block, `--assistants`, *Wechsel*), 04 (`start_timeout`), 06 (P3) nach `@Spec/V0.13/01` und F564, F565; neue Zeilen ohne „Workflow“ (0 Treffer); `tests/run` grün | ☑ |
| T2 | Feld und Prüfung → rc2 | `assistant.py`: `start_command`, `start_problem` (ST2 = E3 über `permit.single`, Wörter mit `shlex`, ST1 = `aibos` oder Programm aus `permit.workers`), `start` im Meta-Block und in `--assistants` mit Grund, wenn er nicht laufen darf; `aibos --context --assistant <name>` meldet ST1/ST2 als Fehler (`render(strict=True)`), Hooks und `--load` behalten den Assistenten und markieren den Befehl; `tests/t33-start.sh` 16 Prüfungen; `tests/run` 2205 grün | ☑ |
| T3 | Ausführung im Hook → rc3 | `assistant.run_start`: ST1/ST2, Weiterleiter eingesetzt (`aibos` → `paths.forwarder()`, Arbeitspferd aus `permit.workers`), ST3 über `permit.rules`/`hits`, ohne Shell im Projekt der Session, `AIBOS_SESSION_SOURCE`, `AIBOS_ASSISTANT`, `start_timeout` (`config.py`, Standard 10), stdout bis 4000 Zeichen im Block `AIBOS-ASSISTANT-START`, Warnungen, stderr (20 Zeilen) ins Log; `context.start_lines` als Schritt 8a bei jedem `source`, fängt jeden Fehler; `t33` 42 Prüfungen (dazu Arbeitspferd, FL249); `tests/run` 2231 grün, `tests/py` 47 OK | ☑ |
| T4 | Wechsel → rc4 | `assign.py`: Plan von `aibos --assistant` mit Zeile `start: …` (mit Grund, wenn er nicht laufen darf); nach dem Schreiben `run_start` für den neuen wirksamen Assistenten der Session mit `AIBOS_SESSION_SOURCE=assistant`, nur bei geänderter Zuordnung und nicht bei `none`, Fehler nur als Warnung; `t33` 54 Prüfungen; `tests/run` 2243 grün, `tests/py` 47 OK | ☑ |
| T5 | Windows und Live-Test | Weiterleiter nach `core.hook_command`; Live `hooks` mit `start` | ☐ |
| T6 | Kandidat zur Abnahme | Doku, `VERSION`, `manifest.yaml`, Tag; alle ☑ | ☐ |
