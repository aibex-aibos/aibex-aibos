---
title: "Arbeitspferde"
date: 2026-11-29
author: iHux
status: Spec
tags: [spec, aibos, v0.7, arbeitspferde]
number: 07
related:
  - "Spec 01 AIbex AIBOS v0.7 — Überblick"
  - "Spec 03 Skills und Assistenten"
  - "Spec 04 Installation und Konfiguration"
  - "Spec 06 Pakete und Workspaces"
  - "Memos 11–37 (AA-AIbex-AIOS, @Memo/V0.5)"
  - "Memos 79–84 (AA-AIbex-AIOS, @Memo/V0.6): v0.6.1"
  - "Memos 01–15 (AA-AIbex-AIOS, @Memo/V0.7): Umbenennung in AIBOS"
  - "Memos 116–123 (AA-AIbex-AIBOS, @Memo/V0.7): v0.7.3, Freigabe, models/, python:"
---

# Arbeitspferde

Diese Spec regelt Arbeitspferde: was ein Arbeitspferd ist, Pakete vom Typ `worker`, ihre Installation auf dem Rechner, die Aktivierung über `lock.yaml`, die Weiterleiter unter `~/.aibos/bin/`, die Abläufe beim Laden, Aktualisieren, Abgleichen und Entfernen, den Befehl `aibos --worker` und die Tests. Pakete allgemein, `manifest.yaml`, Resolver und `aibos --fetch` stehen in Spec 06, Dateien, Formate und CLI in Spec 04, das Ausführungsmodell der Skills in Spec 03. Das Soll-Bild steht in V0.5, Memo 36.

## Definition

Ein **Arbeitspferd** ist ein Programm, das auf dem Rechner des Users eingerichtet wird, damit Elemente eines Pakets etwas können, was das Modell allein nicht kann, z. B. `yt-dlp` oder `deno` (V0.5, Memos 14, 16).

Ein Programm ist genau dann ein Arbeitspferd, wenn es alle drei Kernkriterien erfüllt:

| # | Kriterium | Bedeutung |
|---|---|---|
| K1 | **ausgeführt, nicht gelesen** | ein Programm, das der Rechner ausführt; Skills, Assistenten und Wissen sind Anleitungen, die das Modell liest |
| K2 | **wohnt auf dem Rechner, nicht im Projekt** | es liegt außerhalb jedes Repos und lässt sich nicht über Git verteilen (plattformgebunden, absolute Pfade) |
| K3 | **wird vor Ort gebaut** | `aibos --fetch` kann es nicht spiegeln; AIBOS richtet es ein (setup) und baut es ab (remove) |

Typische Merkmale, die nicht entscheiden, ob etwas ein Arbeitspferd ist:

| # | Merkmal | Bedeutung |
|---|---|---|
| K4 | eigene Version | die Version des Programms ist unabhängig vom Paket (`yt-dlp` 2026.10.21 im Paket 0.1.0) |
| K5 | meist Fremdsoftware | aus fremden Quellen wie PyPI; daher Bestätigung mit Inhalt (Spec 06, P3) |
| K6 | für Elemente gebaut | Skills rufen es über den Weiterleiter auf; es hat keine Oberfläche im Chat; der User darf es auch direkt aufrufen |
| K7 | Programm und Daten getrennt | das Programm liegt auf dem Rechner, Daten unter `@Data/` des Pakets, das sie erzeugt (Spec 06, *Daten*) |

**Spielarten:** Ein **Werkzeug** läuft nur während eines Aufrufs (`yt-dlp`, `deno`). Ein **Dienst** läuft dauerhaft (Datenbank, Server); Dienste sind in v0.7 nicht umgesetzt (*Grenzen*).

**Abgrenzung:** Ein Befehl (`commands/`, Spec 06) liegt im Paket und braucht kein setup (verletzt K2, K3). Eine Voraussetzung von AIBOS (`python3`, `git`, Spec 04) gehört dem Kernel. Ein Skript eines Skills liegt im Paket und läuft sofort (Spec 03, *Ausführungsmodell*).

## Paket `worker-<name>`

Ein Arbeitspferd ist ein Paket vom Typ `worker` mit dem Namen `worker-<name>` (V0.5, Memos 15, 17). Andere Pakete nutzen es über `depends`. Pakete anderer Typen bringen keine Arbeitspferde mit; das Feld `workers:` aus v0.4 gibt es nicht mehr.

```yaml
name: worker-yt-dlp
version: 0.1.0
type: worker
description: yt-dlp zum Laden von Videos und Untertiteln
requires:
  aibos: ">=0.7,<0.8"
depends:
  worker-deno: "~=0.1.0"
worker:
  kind: python
  requirements: worker/requirements.lock
  programs: [yt-dlp]
  check: yt-dlp --version
```

| Feld unter `worker:` | Pflicht | Regel |
|---|---|---|
| `kind` | ja | `python` oder `script` |
| `programs` | ja | Namen der Programme, die das Arbeitspferd in `bin/` bereitstellt; für jedes entsteht ein Weiterleiter |
| `check` | nein | Befehl, der nach setup und bei `aibos --worker` läuft; Exit 0 heißt in Ordnung |
| `requirements` | bei `python` | Pfad einer Datei im Paket mit allen Python-Paketen, Versionen und Hashes |
| `setup`, `remove` | bei `script` | Pfade der Skripte im Paket |
| `python` | nein, nur bei `python` | ab v0.7.3: Name, unter dem der Python des venv bereitsteht; er gilt wie ein Name in `programs` (Weiterleiter, `workers.yaml`, Freigabe), darf dort aber nicht zugleich stehen (V0.7, Memos 119, 123: F434, FL113, FL114) |

Ein Paket vom Typ `worker` ist ein **Modul ohne Elemente**: Nach dem Holen kann AIBOS etwas Neues, aber `aibos --deploy`, `only` und das Registrieren wirken nicht (V0.5, Memo 30, L8). Die Programmversion steht im Paket fest; ein neues Programm ist eine neue Version des Pakets (V0.5, Memo 17).

### `kind: python`

`requirements` nennt eine Datei, in der jede Zeile die Form `<paket>==<version> --hash=sha256:<hash>` hat, auch für alle Abhängigkeiten (V0.5, Memos 21, 22). Eine Datei ohne Hashes oder mit einer Angabe ohne `==` besteht die Prüfung beim Holen nicht (Spec 06). Die Datei erzeugt der Maintainer auf seinem Rechner, z. B. mit `pip-compile --generate-hashes --strip-extras`; das Werkzeug ist nicht Teil von AIBOS (V0.5, Memo 30, F15). Sie enthält die Hashes aller Wheels einer Version und deckt damit alle Plattformen ab (V0.5, Memo 33).

Mit `python: <name>` (ab v0.7.3) erreicht eigener Python-Code im Paket den Python des venv unter einem festen Namen, etwa `python: mlx-whisper-python` und der Aufruf `~/.aibos/bin/mlx-whisper-python <paketordner>/worker/run.py …`. Der Kernel wählt den Python wie für jedes venv (*setup*); `kind: script` braucht es dafür nicht mehr. Bei `kind: script` lehnt die Prüfung beim Holen das Feld ab (Spec 06; FL114).

### `kind: script`

`setup` und `remove` sind Bash-Skripte im Paket. Sie laufen mit `bash`, Arbeitsverzeichnis ist der Paketordner, Umgebung `AIBOS_WORKER_DIR` (Installationsordner der Version) und `AIBOS_PACKAGE` (Paketordner). `setup` legt die Programme aus `programs` in `$AIBOS_WORKER_DIR/bin/` ab. `kind: script` ist der Ausweg für Sonderfälle; der Plan zeigt den vollen Inhalt der Skripte (V0.5, Memo 21).

## Installation

Jede Version eines Arbeitspferds wird **einmal je Rechner** installiert. Versionen liegen nebeneinander, wie die Installationen des Kernels (V0.5, Memo 20):

| Ort | Inhalt |
|---|---|
| `~/.aibos/workers/<paket>/v<version>/` | Installation einer Version (Standard); nach setup schreibgeschützt |
| `~/.aibos/workers.yaml` | Verzeichnis der Installationen (Format Spec 04) |
| `/opt/aibos/workers/<paket>/v<version>/`, `/opt/aibos/workers.yaml` | wenn `/opt/aibos/workers.yaml` schon besteht (aus früheren Versionen oder nach `aibos --install --system`, Spec 04, *Installationen*); gesucht wird dort zuerst |
| `~/.aibos/bin/<programm>` | Weiterleiter |
| `~/.aibos/models/<paket>/` | ab v0.7.3: große Daten, die ein Arbeitspferd zur Laufzeit lädt (Modelle), immer im `HOME`, auch wenn die Installation unter `/opt/aibos/` liegt (V0.7, Memos 118, 122: F433, F440, FL112) |

Ab v0.7.3 gibt der Hook `PreToolUse` einen einzelnen Aufruf eines Weiterleiters `~/.aibos/bin/<programm>` ohne Rückfrage frei, wenn der Weiterleiter für das `cwd` eine Version wählen würde, also ein Paket mit dem Programm in `lock.yaml` des nächsten passenden Projekts steht; der Master-Kontext nennt diese Programme (Spec 02, *Freigabe*, E2, und *Block der Kernel-Skills*; V0.7, Memos 117, 122: F432, F438). Andere Aufrufe fragt der Host wie gewohnt.

**Modelle** (ab v0.7.3): AIBOS lädt keine Modelle und verpflichtet kein Paket, `~/.aibos/models/` zu nutzen. Der Weiterleiter setzt für das Programm `AIBOS_MODELS_DIR=<HOME>/.aibos/models/<paket>` (nur unter diesem Namen); das Programm legt den Ordner selbst an, wenn es ihn braucht (FL111, FL120). `aibos --worker` zeigt die Größe je Ordner (*`aibos --worker`*). Entfernt AIBOS die letzte Version eines Pakets, bleibt sein Ordner unter `models/`; der Plan nennt ihn mit Größe (*remove*; F439).

Der Ordner heißt nach dem Paket, nicht nach dem Programm (V0.5, Memo 18, F1).

### setup

setup einer Version läuft immer in einem Plan mit Bestätigung (*Abläufe*). Es baut in einem temporären Ordner `v<version>.new/` und benennt ihn erst nach Erfolg um.

| # | `kind: python` | `kind: script` |
|---|---|---|
| 1 | Grundausstattung prüfen (Spec 04, *`aibos --install [v<version>]`*); fehlt sie, kein setup (V0.5, Memo 31, F29) | ebenso |
| 2 | `python3 -m venv v<version>.new` | `bash <setup>` mit `AIBOS_WORKER_DIR=…/v<version>.new` |
| 3 | `pip install --require-hashes --no-deps -r <requirements>`; ist `AIBOS_PIP_FIND_LINKS` gesetzt, zusätzlich `--no-index --find-links <ordner>` (Spec 04) | — |
| 4 | jedes Programm aus `programs` liegt ausführbar in `bin/`; mit `python: <name>` (ab v0.7.3) legt AIBOS `bin/<name>` als Verweis auf `bin/python` des venv an | jedes Programm aus `programs` liegt ausführbar in `bin/` |
| 5 | `python -m compileall -q lib/` (V0.5, Memo 33, P1) | — |
| 6 | `check`, mit `~/.aibos/bin` vorn im `PATH` | ebenso |
| 7 | Ordner umbenennen nach `v<version>/`, Schreibschutz (`chmod -R a-w`) | ebenso |
| 8 | Eintrag in `workers.yaml`, Weiterleiter für jedes Programm und für `python: <name>` anlegen, falls er fehlt | Eintrag in `workers.yaml`, Weiterleiter für jedes Programm anlegen, falls er fehlt |

Scheitert ein Schritt, entfernt AIBOS `v<version>.new/` (bei `kind: script` nach Aufruf von `remove`), meldet Schritt und Ausgabe, und das Arbeitspferd gilt als nicht installiert. Arbeitspferde, von denen ein Arbeitspferd abhängt (`depends`), werden zuerst eingerichtet.

Das venv wird mit dem `python3` gebaut, mit dem das venv der aktiven Kernel-Installation gebaut ist (Spec 04, `aibos --install`); so bestimmt nicht der `PATH` des Aufrufers die Python-Version (V0.5, Memo 21, F11).

### remove

`remove` einer Version hebt den Schreibschutz auf, ruft bei `kind: script` das Skript `remove` und löscht `v<version>/`. Danach wird der Eintrag aus `workers.yaml` entfernt; ist es die letzte Version des Pakets, auch die Weiterleiter seiner Programme. Ein Ordner `~/.aibos/models/<paket>/` bleibt; der Plan nennt ihn mit `note: ~/.aibos/models/<paket>/ (<größe>) stays; remove it yourself if no longer needed` (ab v0.7.3; F439). Eine Version wird nur entfernt, wenn kein Projekt sie mehr nutzt (*Abläufe*, *Nutzende Projekte*); der Plan nennt dazu `removed: no known project uses it` (V0.6, Memo 81).

## Aktivierung und Weiterleiter

**Aktiviert** ist die Version eines Arbeitspferds, die in `lock.yaml` eines Projekts steht. Es gibt keine eigene Aktivierung (V0.5, Memo 20).

Ein Skill ruft ein Programm über seinen Weiterleiter auf, z. B. `~/.aibos/bin/yt-dlp`, nicht über den `PATH` des Users (Spec 03, *Ausführungsmodell*). Der Weiterleiter ist ein Bash-Skript (V0.1, Memo 18, E1):

1. Pakete, die das Programm bereitstellen, aus `workers.yaml` lesen (Abschnitt `programs`).
2. Ab dem Ordner des Aufrufs (`cwd`) aufwärts das nächste Projekt suchen, dessen `.aibos/lock.yaml` eines dieser Pakete nennt.
3. Version daraus lesen; liegt `<workers>/<paket>/v<version>/bin/<programm>` ausführbar vor, es mit allen Argumenten aufrufen, mit `~/.aibos/bin` vorn im `PATH` (so finden Arbeitspferde einander, V0.5, Memo 31, F28) und ab v0.7.3 mit `AIBOS_MODELS_DIR` (*Installation*, *Modelle*).
4. Sonst mit Exit 127 enden:

| Fall | Meldung (stderr) |
|---|---|
| kein Projekt der Kette nennt ein passendes Paket | `*** <programm>: no project of the chain from <cwd> has <paket> in lock.yaml` |
| Version nicht installiert | `*** <programm>: <paket> <version> is not fully loaded; aibos --fetch` |

Der Weiterleiter löst **nie** ein setup aus (Spec 01, I10). Ab v0.7.3 hat er die Version 0.2.0 (mit `AIBOS_MODELS_DIR`); `aibos --install` und `aibos --activate` erneuern im selben Plan jeden Weiterleiter unter `~/.aibos/bin/` mit der Kopfzeile `# worker-forwarder: …`, dessen Version älter ist als die Vorlage der Version, die sie ausführt; andere Dateien fassen sie nicht an (V0.7, Memos 128, 129: H92, F444). Er liest `lock.yaml` und `workers.yaml` ohne PyYAML; dafür schreibt AIBOS beide in der Untermenge aus Spec 04 (V0.5, Memo 37, K-a).

Nennen zwei Pakete in derselben Kette dasselbe Programm, meldet der Plan beim Laden einen Konflikt und lädt nicht (V0.5, Memo 20, F9).

## Abläufe

| Vorgang | Wirkung |
|---|---|
| **Laden** (`aibos --fetch <paket>`, Spec 06) | ein Plan: Pakete holen, setup jedes Arbeitspferds, dessen Version auf dem Rechner fehlt, Projekte in `workers.yaml` eintragen, Skills registrieren; ein Ja; alles oder nichts (Spec 01, I11) |
| **Plan bei `python`** | Ziel, Python-Version, Anzahl der Pakete, je Zeile `paket==version` ohne Hashes, `check` (V0.5, Memo 29) |
| **Aktualisieren** (`--upgrade`) | ändert sich die Version eines `worker`-Pakets, läuft setup der neuen Version im selben Plan; die alte wird entfernt, wenn kein Projekt sie mehr nutzt |
| **Abgleich** (`aibos --fetch` ohne Argument) | nimmt Arbeitspferde aus `lock.yaml`, die auf dem Rechner fehlen, in den Plan (zweiter Rechner, V0.5, Memo 29) |
| **Entfernen** (`--fetch --remove`) | entfernt das Projekt aus `workers.yaml`; eine Version, die kein Projekt mehr nutzt, wird im selben Plan entfernt |
| **Hinweis beim Chat-Start** | `aibos --context --advise` meldet fehlende Arbeitspferde des Projekts mit dem Befehl `aibos --fetch` (Spec 02) |

**Nutzende Projekte:** `workers.yaml` führt je Version die Projekte, deren `lock.yaml` sie nennt. Ein Projekt, dessen Ordner nicht mehr existiert, zählt nicht und wird von `aibos --worker` als verwaist gemeldet (V0.5, Memo 21, F5).

Die Liste kann lückenhaft sein, etwa für Projekte, deren Pakete geholt wurden, bevor sie geführt wurde (V0.6, Memo 71, B12). Bevor AIBOS eine Version entfernt, liest es deshalb zusätzlich die `lock.yaml` der Projekte aller bekannten Vaults (Spec 04, *`aibos --install [v<version>]`*, Schritt 7). Nennt ein Projekt die Version, zählt es als Nutzer, die Version bleibt, und das Projekt wird in `workers.yaml` nachgetragen. Ein Vault, den AIBOS nicht kennt, ist so nicht geschützt (V0.6, Memo 81, F45).

## `aibos --worker`

| CLI | Wirkung |
|---|---|
| `aibos --worker` | je installiertem Arbeitspferd: Paket, Version, Ort, Programme, nutzende Projekte (verwaiste markiert), Ergebnis von `check`; ab v0.7.3 je Ordner unter `~/.aibos/models/` die Größe, auch für Pakete ohne installierte Version (F433) |
| `aibos --worker <paket> setup [--to <projekt>]` | **Reparatur:** die in `lock.yaml` des Ziels gesperrte Version entfernen und neu einrichten; Plan und Bestätigung |

Weitere Unterbefehle gibt es nicht; setup und remove laufen sonst nur beim Laden und Entfernen (V0.5, Memo 18).

## Voraussetzungen und Plattformen

- **Grundausstattung** (Spec 04, *`aibos --install [v<version>]`*): `python3` ≥ 3.11 mit den Modulen `venv` und `pip`, `git`.
- **Plattformen:** macOS und Linux (Spec 04). Für Wheels gelten die Grenzen ihrer Plattform, z. B. glibc ≥ 2.27 bei `deno` unter Linux (V0.5, Memo 33, P5).
- `deno` ist keine Voraussetzung des Kernels, sondern das Arbeitspferd `worker-deno` (V0.5, Memo 31).

## Tests

| Punkt | Regel |
|---|---|
| ohne Netz | `tests/run` setzt `AIBOS_PIP_FIND_LINKS`; der Kernel ruft `pip` dann nie ohne `--no-index` (V0.5, Memo 32, F31) |
| Test-Wheel | `tests/hub/build` erzeugt ein Wheel `aibos-test-tool` mit der Standardbibliothek (`zipfile`) und die Datei mit Hashes dazu |
| Testpakete | `worker-test` (`kind: python`, `programs: [aibos-test-tool]`, `check`), ab v0.7.3 `worker-test-py` (`kind: python` mit `python: aibos-test-python`) und `worker-test-py-kaputt` (Name zugleich in `programs`), `worker-test-script` (`kind: script`, auch mit scheiterndem setup), `skill-test-nutzer` (Skill mit `depends: worker-test`), `test-worker` aus v0.4 (wird abgelehnt) |
| live | `tests/live/workers.sh` holt `worker-deno` und `worker-yt-dlp` mit `--from` aus den lokalen Repos in einen Sandkasten, mit Netz, und prüft `check` und einen Aufruf; nicht Teil von `tests/run` |

## Grenzen

- **Dienste** (`start`, `stop`, Ports) sind nicht umgesetzt (V0.5, Memo 15).
- **`kind: binary`** (z. B. `ffmpeg`) ist nicht umgesetzt (V0.5, Memo 21).
- Die Installationen gehören einem Benutzer (Spec 04); mehrere User auf einem Rechner sind nicht geregelt.

## Invarianten der Arbeitspferde

Zusätzlich zu Spec 01 und Spec 06:

| # | Regel |
|---|---|
| A1 | setup und remove laufen nur in einem Plan mit Bestätigung, der bei `kind: python` die Pakete und bei `kind: script` den Inhalt der Skripte zeigt (P3). |
| A2 | Eine installierte Version wird nie verändert, nur ganz entfernt und neu eingerichtet. |
| A3 | Eine Version wird nur entfernt, wenn kein Projekt sie mehr nutzt. |
| A4 | Ein Weiterleiter ruft nur die Version, die `lock.yaml` des nächsten passenden Projekts nennt. |

## Entschiedene Festlegungen

V0.5, Memos 15–22, 28–33 und 37 (F1–F37, K-a, S1–S5).
