---
title: "AIbex AIBOS v0.9 — Überblick"
date: 2026-12-22
author: iHux
status: Spec
tags: [spec, aibos, v0.9]
number: 01
related:
  - "Spec 02 Master-Kontext"
  - "Spec 03 Skills und Assistenten"
  - "Spec 04 Installation und Konfiguration"
  - "Spec 05 Projekte"
  - "Spec 06 Pakete und Workspaces"
  - "Spec 07 Arbeitspferde"
  - "Memo 12 Umfang von AIOS v0.1.0 — Entscheidungen vor der Spec (AA-AIbex-AIOS, @Memo/V0.1)"
  - "Memo 13 Umfang von v0.2, Memos 01–12 nach V0.3 (AA-AIbex-AIOS, @Memo/V0.2)"
  - "Memo 13 Herkunft der Memos und Begriffe von v0.2 (AA-AIbex-AIOS, @Memo/V0.3)"
  - "Memos 22–28 (AA-AIbex-AIOS, @Memo/V0.3)"
  - "Memos 01–29 (AA-AIbex-AIOS, @Memo/V0.4)"
  - "Memos 01–41 (AA-AIbex-AIOS, @Memo/V0.5), Soll-Bild Memo 36, Skizze Memo 37"
  - "Memos 01–36 (AA-AIbex-AIOS, @Memo/V0.6), Soll-Bild Memo 34, Skizze Memo 35"
  - "Memos 79–84 (AA-AIbex-AIOS, @Memo/V0.6), v0.6.1, Skizze Memo 84"
  - "Memos 01–15 (AA-AIbex-AIOS, @Memo/V0.7), v0.7: Soll-Bild Memo 13, Skizze Memo 14"
  - "Memos 68–79 (AA-AIbex-AIBOS, @Memo/V0.7), v0.7.1: Umfang Memos 72, 75, 77, 78, Spec-Entwurf Memos 76, 79"
  - "Memos 105, 106 (AA-AIbex-AIBOS, @Memo/V0.7), v0.7.2: aibos --ticket --paths"
  - "Memos 116–123 (AA-AIbex-AIBOS, @Memo/V0.7), v0.7.3: Arbeitspferde (Freigabe, models/, python:), Cache der Hubs, AIBOS_PRERELEASE"
  - "Memos 01–18 (AA-AIbex-AIBOS, @Memo/V0.8), v0.8: Bewertung Memo 08, Konsolidierung Memos 09–17, Proben Memos 11, 18"
  - "Memos 01, 03–07 (AA-AIbex-AIBOS, @Memo/V0.9), v0.9: Dialog-Stil, Skizze Memo 06"
  - "Memos 36–42 (AA-AIbex-AIBOS, @Memo/V0.9), v0.9.1: Patch B89, B90, Skizze Memo 41"
  - "Memos 01–03 (AA-AIbex-AIBOS, @Memo/V0.13), v0.13: Startbefehl des Assistenten, Abnahme @Spec/V0.13/02"
  - "Memos 01–06 (AA-AIbex-AIBOS, @Memo/V0.14), v0.14: strenge und tolerante Distributionen, Abnahme @Spec/V0.14/01"
---

# AIbex AIBOS v0.9 — Überblick

## Definition

**AIbex AIBOS ist ein Betriebssystem für den Kontext von KI-Assistenten.** Es verwaltet, welches Wissen ein Chat lädt, bei Bedarf liest oder nicht sieht, und stellt dafür Dateisystem-Konventionen, Assistenten und Skills bereit. Die Ausführung übernimmt ein Host (in v0.7: Claude Code).

**AIBOS** ist die Kurzform von AIbex AIBOS. Bis v0.6.6 hieß das Produkt AIbex AIOS, mit Befehl `aios`, Ordner `~/.aios`, Schlüssel `aios:`, Organisation `aibex-aios` auf GitHub; ab v0.7.0 tragen alle Namen „aibos" (V0.7, Memos 02–05, 13). Die alten Namen galten während 0.7.x als Übergang; mit v0.8 sind sie weggefallen (*Vorabversionen*; Spec 04, *Umstieg auf v0.8*; V0.8, Memo 13: F471).

AIBOS hat keinen Kernel im Sinne eines Betriebssystems, kein Scheduling und keine Prozessisolation. Sessions, Modellaufrufe und Werkzeuge stellt der Host bereit. AIBOS setzt darauf auf, mit Konventionen im Dateisystem, Hooks, Skills und einem Installer. *Kernel* heißt in AIBOS das Grundpaket `aibos` mit CLI, Hooks und Kernel-Skills (Spec 04, 06).

| Betriebssystem | AIBOS |
|---|---|
| Dateisystem | Vault mit `§`-Wurzel und Verzeichnisbaum |
| Speicherverwaltung | Klassen *Laden* (resident), *Verfügbar* (bei Bedarf eingelesen), *Verborgen* (nicht eingeblendet) |
| Adressraum eines Prozesses | Master-Space-Kette: der Kontext, den ein Chat sieht |
| Programm starten | Chat mit dem Assistenten des Projekts beginnen |
| Treiber | Registrierung der Skills beim Host |
| Paketverwaltung | Pakete aus Hubs laden und ausrollen, `/aibos-package` (Spec 06) |
| Systemprogramme | Arbeitspferde, je Version installiert, aktiviert über `lock.yaml` (Spec 07) |
| Distribution | Kernel und Pakete in einer geprüften Zusammenstellung, `aibos --install` (Spec 06) |
| Boot | SessionStart-Hook |
| Dateisystemprüfung (`fsck`) | Konsistenzprüfung beim Start, `/aibos-integrity` |

## Diese Spec

Die Spec v0.9 besteht aus sieben Dokumenten, die sich nicht wiederholen:

| Spec | Inhalt |
|---|---|
| **01 Überblick** (dieses Dokument) | Definition, Begriffe, Grundregeln, Umfang, Vorabversionen, Invarianten, Abnahmetest, offene Punkte |
| **02 Master-Kontext** | Vault, Projekt und Kette, Arten von Vaults, Klassen, Block der Kernel-Skills, `aibos --context`, Hooks (mit Assistent, Konsistenzprüfung und Freigabe), `/aibos-context`, Legacy-Modus |
| **03 Skills und Assistenten** | Arten von Skills, Versionen, Ausführungsmodell, Auslösen der Kernel-Skills, `/aibos-distribution`, `/aibos-register`, Assistenten und ihre Zuordnung, `/aibos-assistant`, Oberflächen (`/aibos-gui`, `/gui`), `/aibos-memo` |
| **04 Installation und Konfiguration** | Dateistrukturen, Formate, CLI `aibos`, Versionen und Aktivierung, Weiterleiter, Installieren von Distributionen, Umstieg |
| **05 Projekte** | Struktur und Name eines Projekts, `/aibos-init`, Konsistenzprüfung, `/aibos-integrity`, `/aibos-status` |
| **06 Pakete und Workspaces** | Paket-Manifest, Versionen und Bereiche, Hubs und Hub-Liste, Resolver, Paket laden (`aibos --fetch`), ausrollen (`aibos --deploy`), Distributionen, Lock, `@Data/`, Workspaces und Workspace-Liste, AIBOS-Drives (`sync`), Rückfluss, Demo-App Taschenrechner |
| **07 Arbeitspferde** | Definition, Pakete `worker-<name>`, Installation je Version, Aktivierung über `lock.yaml`, Weiterleiter, Abläufe, `aibos --worker`, Tests |

Die Begründungen stehen in den Memos der Konzeptprojekte unter `§AIBOS/A-AIOS/AA-AIbex-AIOS/`: `@Memo/V0.1/` für die Grundlage, `@Memo/V0.2/` (Memos 13–18) für die Änderungen in v0.2, `@Memo/V0.3/` (Memos 01–28) für die Änderungen in v0.3, `@Memo/V0.4/` (Memos 01–29) für die Änderungen in v0.4, `@Memo/V0.5/` (Memos 11–41, Soll-Bild Memo 36) für die Änderungen in v0.5, dort auch die Memos 70–86 für v0.5.1, `@Memo/V0.6/` (Memos 01–36, Soll-Bild Memo 34, Skizze Memo 35) für die Änderungen in v0.6, dort auch die Memos 79–84 (Bewertung Memo 79, Skizze Memo 84) für v0.6.1 die Memos 114–123 (Bewertung Memo 118, Soll-Bild und Skizze Memo 122) für v0.6.2 die Memos 152–154 (Bewertung und Skizze Memo 153) für v0.6.3, die Memos 163–174 (Bewertung Memo 164, Skizze Memo 171) für v0.6.4, die Memos 218–220 für v0.6.5 und die Memos 221–227 für v0.6.6; `@Memo/V0.7/` (Memos 01–15, Soll-Bild Memo 13, Skizze Memo 14) für die Umbenennung in v0.7; `@Memo/V0.8/` (Memos 01–18, Bewertung Memo 08) für v0.8; `@Memo/V0.9/` (Memos 01, 03–07, Skizze Memo 06) für v0.9. In den Memos 01–11 von V0.3 heißt der Assistent noch *Agent* (V0.3, Memo 13). Die Spec beschreibt nur den Soll-Stand. Sie wird im Repo `aibex-aibos` unter `spec/` gepflegt und mit jeder Version nach `doc/spec/` ausgeliefert.

## Begriffe

| Begriff | Bedeutung |
|---|---|
| **AIBOS** | AIbex AIBOS; bis v0.6.6 AIbex AIOS |
| **Vault** | ein Ordner, dessen Name mit `§` beginnt (z. B. `§Demo`), mit allem darunter; in der Regel ein Obsidian-Vault. Ein Vault hat eine Bindung an AIBOS oder nicht |
| **Vault-Root** | das `§`-Verzeichnis selbst; der einzige Ort einer Bindung (`aibos:`) oder Markierung (`legacy:`) |
| **Workspace (A/W)** | ein Vault, dessen `<vault>/.aibos/config.yaml` eine Bindung `aibos:` an eine Version ≥ 0.7.0 enthält; Kurzform A/W, früher *AIBOS-Workspace*. Ob es eine `workspace.yaml` gibt, spielt keine Rolle; sie kennzeichnet nur die Art AIBOS-Drive (V0.6, Memo 14; V0.8, Memos 07, 11: F459, F468) |
| **Workspace-Liste** | die Workspaces, die der User verwendet, in `~/.aibos/workspaces.yaml`; gepflegt von `aibos --activate`, `--deactivate`, `--workspace attach`, `detach` und von Hand mit `aibos --workspaces` (Spec 04; V0.8, Memo 10: F463–F466) |
| **Arbeitsverzeichnis** | das `cwd`, das der Host den Hooks bei jedem Prompt mitgibt (V0.6, Memos 13, 31) |
| **AIBOS-Verhalten** | AIBOS beeinflusst den Kontext der KI: Master-Kontext, Kernel-Skills, Assistent, Freigabe von Befehlen (Spec 02) |
| **Masterspace** | ein Verzeichnis namens `@`; Container von Unterverzeichnissen je einer Klasse |
| **Projekt** | jeder Ordner mit `@/`, auch die Vault-Root; die Vault-Root mit `@/` ist das **Root-Projekt** |
| **Schublade** | ein Ordner in einem Projekt, dessen Name mit `@` und einem Großbuchstaben beginnt, z. B. `@Memo`, `@Plan`, `@Spec`, `@Package`; Schubladen werden nie für sich committet, committet wird das Projekt mit den Dateien seiner Schubladen. `@/` und seine Klassen (`@!Ticket` usw.) sind keine Schubladen (V0.9, Memo 25) |
| **Unterprojekt** | ein Projekt unterhalb eines anderen Projekts, auch durch Container hindurch |
| **Container** | Ordner ohne `@/`; gliedert nur, trägt keinen Kontext bei und hat kein eigenes Repo; eine Vault-Root ohne `@/` ist ebenfalls ein Container. Ausnahme ist ein Fremd-Repo |
| **Root-Masterspace** | `@/` der Vault-Root |
| **lokaler Masterspace** | `@/` des Projekts, in dem ein Chat läuft |
| **Master-Space-Kette** | die Masterspaces aller Projekte vom Projekt des Chats aufwärts bis zum Root-Projekt |
| **Master-Kontext** | der geladene Teil der Master-Space-Kette: alles, was beim Chatbeginn in den Kontext des Hosts gelangt, einschließlich des Inhaltsverzeichnisses des verfügbaren Wissens und des Blocks der Kernel-Skills |
| **Scope** (Projekt-Scope) | ab v0.11 das Wort für den User: welche Regeln, Skills, Assistenten, Wissen und Pakete in einem Projekt sichtbar sind, je Ebene der Kette. *Master-Kontext* bleibt der technische Begriff für das, was AIBOS dafür lädt (`aibos --context`, `<aibos-context>`, Marken). Sätze an den User sagen „Ermittle Scope“ und „Scope ermittelt (id <id>, <n> Dateien)“, nicht „Lade Master-Kontext“ (Spec 02, *Ausgabe*; V0.9, Memo 36, Nr. 18; V0.11, Memo 01: FL229) |
| **verfügbares Wissen** | die Dateien der Klasse *Verfügbar* in der Kette; gehört nicht zum Master-Kontext, das Modell liest sie bei Bedarf |
| **Klasse** | *Laden* (`@…`), *Verfügbar* (`@@…`), *Verborgen* (`@!…`); steht im Namen eines Unterverzeichnisses eines Masterspace |
| **Blueprint** | Beschreibung eines Skills, Prompts oder Assistenten in einem verborgenen Verzeichnis (`@!Skill`, `@!Prompt`, `@!Assistant`) |
| **Build-Output** | aus Blueprints erzeugte Dateien für den Host (z. B. `.claude/skills/`); nie Quelle, jederzeit neu erzeugbar |
| **Kernel-Skill** | Skill, der zum Kernel selbst gehört (Präfix `aibos-`); im A/W an der Vault-Root und in jedem Projekt als dünne Hülle registriert und im Master-Kontext aufgeführt (Spec 03). Bis v0.6.6 hieß er `aios-<name>`, bis v0.5 *AIOS-Skill* und war global registriert |
| **Projekt-Skill** | Skill aus `@!Skill` der Kette, projektlokal registriert |
| **Assistent** | eine Rolle, die AIBOS dem KI-Assistenten des Hosts gibt: Bündel aus Rollentext, Prompt, Skills, Oberfläche, Wünschen an Modell und Werkzeuge und eigenem Wissen in `@!Assistant/<name>/`. Wie der Host ihn umsetzt, regelt die Abbildung je Host (Spec 03) |
| **Zuordnung** | der Assistent eines Projekts: `assistant:` in `.aibos/config.yaml` mit dem Wert `<name>`, `none` oder `inherit` (Spec 03) |
| **Assistent der Session** | der Assistent, mit dem eine Session begonnen hat oder auf den sie mit `/aibos-assistant` gewechselt hat; gilt bis zum Ende der Session, solange ihr Arbeitsverzeichnis dasselbe ist wie bei der Zuordnung (Spec 02) |
| **Oberfläche** | Startseite eines Assistenten (`/gui`) bzw. von AIBOS (`/aibos-gui`): Kacheln mit Text und Prompt, in der Desktop-App als HTML, in der CLI als Menü (Spec 03) |
| **Paket** | versionierte Einheit mit `manifest.yaml`, in einem eigenen Repo eines Hubs, Versionen als Tags `v<version>` (Spec 06) |
| **Element** | Teil eines Pakets, der in einem Projekt wirkt: Skill, Assistent, Wissen, Befehl |
| **Kernel** | das Grundpaket `aibos` mit CLI, Hooks und Kernel-Skills; wird installiert, nicht geholt (Spec 04) |
| **Modul** | Paket, nach dessen Holen AIBOS etwas Neues kann (Kernel, App, Assistent, Skill, Arbeitspferd) |
| **App** | Modul, das der Anwender direkt benutzt (Oberfläche, Befehle, Skills) |
| **Distribution** | Paket, das optional einen Kernel und Pakete in exakten Versionen zusammenstellt; wird installiert (Spec 06) |
| **Arbeitspferd** | Programm, das ausgeführt wird, auf dem Rechner wohnt und vor Ort gebaut wird (K1–K3); Paket vom Typ `worker` (Spec 07) |
| **Werkzeug**, **Dienst** | Arbeitspferd, das nur während eines Aufrufs läuft bzw. dauerhaft läuft; Dienste sind in v0.7 nicht umgesetzt (Spec 07) |
| **Paket laden** | für den User ein Vorgang mit einem Plan und einem Ja: holen, Arbeitspferde einrichten, registrieren (Spec 06) |
| **setup**, **remove** | eine Version eines Arbeitspferds einrichten bzw. abbauen (Spec 07) |
| **Hub** | Ort mit Paket-Repos: Name und Basis-URL; bei GitHub ist der Name der Owner (z. B. `aibex-aibos`). Ein Paket liegt dort als Repo `<basis>/<paket>`, voller Paketname `<hub>/<paket>` (Spec 06) |
| **Hub-Liste** | die Hubs, in denen AIBOS einen Paketnamen ohne Hub sucht, in Suchreihenfolge (`hubs:`, Spec 04, 06) |
| **holen** (fetch) | eine Version eines Pakets ganz vom Hub nach `@!Package/` eines Projekts bringen (`aibos --fetch`) |
| **ausrollen** (deploy) | festlegen, welche Elemente eines geholten Pakets im Projekt wirken (`aibos --deploy`) |
| **registrieren** | Kernel-Skills und ausgerollte Skills dem Host bekannt machen (`.claude/skills/`, Spec 03) |
| **Anwender-Site** | Vault mit Paketen als Kopie in `@!Package/` |
| **Entwickler-Site** | AIBOS-Drive mit Paketen als Git-Checkout |
| **Vault-Root eines AIBOS-Drives** | Vault-Root mit `.aibos/workspace.yaml`, das Repos mit Revision und Pfad nennt (Spec 06); bis v0.7.3 hieß sie *Workspace*. Datei und Befehle `aibos --workspace …` behalten ihre Namen (V0.8, Memo 11: F468) |
| **Lokal-Drive**, **Cloud-Drive**, **AIBOS-Drive**, **Netz-Drive** | die vier Arten, einen Workspace über Rechner zu führen: nur auf diesem Rechner; repliziert von einem Cloud-Dienst (Vault-Root in einem Cloud-Ordner); abgeglichen von AIBOS über Git-Remotes (`workspace.yaml`); eine einzige Kopie auf einem Netzlaufwerk. In der Workspace-Liste heißen sie `lokal`, `cloud`, `aibos`, `netz` (Spec 06, *Arten der Führung*; V0.6, Memo 224; V0.8, Memo 11: F467) |
| **Dialog-Stil** | wie ausführlich die KI berichtet und wie viel sie fragt; festgelegt mit den **Style-Settings** in `@/@Style/style.md` entlang der Kette, die tiefste Ebene gewinnt; der Kernel gibt die effektiven Werte als Block `<aibos-style>` (Spec 02, *Dialog-Stil*; V0.9, Memo 01) |
| **stehendes Ja** | Freigabe des Users, den Sync ohne Rückfrage laufen zu lassen: ab v0.9 `trust.sync: auto` im Dialog-Stil, bis v0.8 `sync: auto-push` (Spec 02, 06; V0.8, Memos 16, 17: F475; V0.9, Memo 06: FL176) |
| **Fremd-Repo** | Repo eines AIBOS-Drives ohne `@/`, z. B. ein Paket-Repo; kein Projekt und kein Container (Spec 06) |
| **Lock** | `.aibos/lock.yaml`: aufgelöste Pakete und eingefrorener Stand eines AIBOS-Drives |
| **Mod** | Erweiterung von Claude Code (Plugin mit Hooks und Modul) als Paket `type: mod`; wirkt nach `aibos --mod install` für alle Sessions des Rechners (ab v0.7.1, Spec 06) |
| **Ticket**, **Postfach** | Anliegen an ein Paket oder an AIBOS als Datei mit Typ, Paket und Status; das Postfach ist `@/@!Ticket/` der Vault-Root (ab v0.7.1, Spec 06) |
| **Demo-Assistent** | Assistent als Paket zum Ausprobieren und für Tutorials (`assistant-gaertner`, `assistant-astronom`) |
| **Paket-Skill** | ausgerollter Skill aus einem geholten Paket in `@!Package/` |
| **lokaler Skill** | Skill, der im Projekt selbst geschrieben wurde (`@!Skill/`) und aus keinem Paket stammt |
| **Struktur eines Projekts** | was ein Projekt nach `aibos --init` hat: `@/`, eigenes Repo, `.gitignore`, Ausschluss im Repo darüber (Spec 05) |
| **integer** | ein Projekt, dessen Struktur vollständig und dessen Repo vollständig committet ist (Spec 05) |
| **Host** | das Programm, das die Session ausführt; in v0.7 nur Claude Code |
| **Installation** | eine Version des Kernels (`~/.aibos/versions/v<version>/`, auf ausdrücklichen Wunsch `/opt/aibos/v<version>/`) oder eines Arbeitspferds (`~/.aibos/workers/<paket>/v<version>/` bzw. `/opt/aibos/workers/…`) auf dem Rechner; Versionen liegen nebeneinander. *Installieren* gilt für Kernel, Arbeitspferde und Distributionen (Spec 04) |
| **Aktivierung** | Bindung eines Vaults an eine installierte Version: Kernel über `aibos:` in `<vault>/.aibos/config.yaml`, nur an der Vault-Root; Arbeitspferd über `lock.yaml` |
| **Altbindung** | Bindung eines Vaults mit dem alten Schlüssel `aios:` in `<vault>/.aios/config.yaml` an eine Version 0.6.x. v0.8 liest sie nicht mehr: Ein solcher Vault ist kein Workspace, und AIBOS meldet, dass er zuerst mit v0.7.3 umgebunden werden muss (Spec 04, *Umstieg auf v0.8*; V0.8, Memo 13: F471) |
| **Legacy-Modus** | Verhalten eines Vaults mit der Markierung `legacy: ai-brain`: Den Kontext liefert `ai-brain` wie vor AIBOS; kein A/W (Spec 02) |
| **Weiterleiter** | Programm ohne eigene Logik, das die gültige Version bestimmt und deren Programm aufruft: `~/.aibos/bin/aibos` für den Kernel, `~/.aibos/bin/<programm>` für Arbeitspferde |
| **Plattform** | Betriebssystem, auf dem AIBOS läuft: macOS (und Linux) oder Windows 11 (Spec 04, *Plattformen und Core*) |
| **Schale**, **Kernel**, **Core** | die drei Schichten von AIBOS: die Schale ist alles, was KI, Apps und Pakete sehen (Befehle, Hooks, Master-Kontext, Kernel-Skills), auf allen Plattformen gleich; der Kernel die Fachlogik; der Core (`lib/aibos/core.py`) alles, was vom Betriebssystem abhängt, je Plattform eine Umsetzung (Spec 04; BW-Windows, Memo 06) |
| **Grundumfang** | die Befehle, die unter Windows freigegeben sind; die übrigen enden dort mit einem festen Satz (Spec 04, *Plattformen und Core*) |

## Grundregeln

1. **Der Pfad liefert den Projektkontext, der Assistent die Persönlichkeit und die Auswahl von Skills und Wissen.**
2. **Chat-Verzeichnis = Projektverzeichnis.** Innerhalb eines A/W läuft ein Chat immer in einem Projekt; ein Ordner ohne `@/` wird initialisiert oder verlassen (Spec 02).
3. **Der nächstgelegene Eintrag gewinnt**: bei Blueprints entlang der Kette und bei Schlüsseln der Konfiguration, auch bei der Zuordnung des Assistenten. Ausgenommen sind `aibos:` und `legacy:`, die nur an der Vault-Root gelten.
4. **Blueprint ist Quelle, Build-Output ist abgeleitet.**
5. **Installieren und Aktivieren sind getrennt**: Installieren bringt eine Version auf den Rechner, Aktivieren bindet einen Vault an sie. Eine Distribution tut beides in einem Plan.
6. **AIBOS ist pro Vault eingeschaltet**: AIBOS-Verhalten gibt es genau dann, wenn das Arbeitsverzeichnis in einem A/W liegt. Außerhalb bekommt die KI denselben Kontext, als wäre AIBOS nicht installiert; die Hooks laufen und enden ohne Ausgabe (V0.6, Memos 12, 13).
7. **Jedes Paket, jeder Skill und jeder Assistent hat eine Version** (Semver `MAJOR.MINOR.PATCH`, Spec 03, 06).
8. **Der Assistent ist eine Eigenschaft des Projekts**: Er gilt für alle User gleich; es gibt keine persönliche Zuordnung und keine Aktivierung nur für einen Chat (Spec 03).
9. **Jedes Projekt hat ein eigenes Git-Repo**, auch das Root-Projekt und jedes Unterprojekt; das Repo darüber schließt es aus (Spec 05).
10. **Das Arbeitsverzeichnis entscheidet allein**, welche Bausteine aktiv sind (Master-Kontext, Kernel-Skills, Assistent, Freigabe), von Prompt zu Prompt. Bei einem Wechsel des Arbeitsverzeichnisses wandert nichts mit; was die Session vorher geladen hat, bleibt in ihrem Verlauf (V0.6, Memo 33).
11. **AIBOS schreibt nur in drei Bereiche**: a) `~/.aibos`, b) das Innere von Vaults, c) die Hook-Einträge in der Einrichtung des Hosts (`~/.claude/settings.json`). Nach `/opt/aibos` nur auf ausdrücklichen Wunsch (V0.6, Memo 14, K3, K4).

## Umfang von v0.9

v0.9.0 baut auf v0.8.0 auf (V0.9, Memos 01, 03–07). Alles aus v0.8.0, das hier nicht geändert wird, gilt weiter; der Umfang von v0.8.0 steht in dieser Spec im Tag `v0.8.0`. Der Hauptpunkt von iHux ist der **Dialog-Stil** mit möglichst kurzer Durchlaufzeit (V0.9, Memo 04: F504).

| in v0.9.0 | Memos (V0.9) |
|---|---|
| Dialog-Stil: `@/@Style/style.md` entlang der Kette mit `settings:` im Frontmatter (`output`, `trust.general`, `trust.<name>`), die tiefste Ebene gewinnt; Ordner `@/@Style/` ist kein Wissen (K7); Block `<aibos-style>` im Master-Kontext (Spec 02, *Dialog-Stil*) | 01, 06 (FL175, FL177, FL180, FL182, FL184) |
| `aibos --style [<pfad>] [--json]` (Spec 04) | 06 (FL179) |
| Skills nennen die gelesenen Schlüssel mit `style:` im Frontmatter; Warnung bei einem Schlüssel, den kein Skill liest (Spec 03) | 01, 06 (FL181) |
| `trust.sync` ersetzt `sync: auto-push`: `auto` als Batch im Subagenten mit kurzem Bericht, `ask` mit Plan und Frage; `sync:` behält `auto`, `manual`, `off`; `--auto-push on\|off` schreibt `trust.sync` in `style.md` (Spec 02, 03, 06) | 01, 06 (FL176, FL178, FL185) |
| Übergang: die Schalter `verbose`, `yes` der Regel *Geführter Dialog — Schalter* und `sync: auto-push` werden noch gelesen, mit Hinweis; mit v0.10 entfallen sie (Spec 02, *Dialog-Stil*) | 01, 06 (FL176, FL183) |

Begleitpaket ist eine neue Version von `knowledge-guided-dialog`, deren Regeln `<aibos-style>` statt der Schalter lesen; die Anzeige im Cockpit folgt mit `mod-aibos-cockpit` 0.3 nach v0.9 (V0.9, Memo 04: F505).

### v0.9.1 (Patch)

v0.9.1 behebt zwei Fehler aus 0.9.0 (V0.9, Memos 36–42); sonst gilt v0.9.0 unverändert.

| in v0.9.1 | Memos (V0.9) |
|---|---|
| B89: `aibos --install` einer Distribution mit `kernel:` an einer Vault-Root, die an einen anderen Kernel gebunden ist und Pakete hat, läuft durch: der Plan der Distribution übernimmt den Paketwechsel der Root, die Umstellung holt die Pakete der Root nicht ein zweites Mal, eine Sicherung je Projekt (Spec 06, *Distributionen*) | 38, 39, 42 (F528, FL218) |
| Meldung, wenn der Vaultteil nach dem Rechnerteil scheitert: `the plan failed (<fehler>); the vault is restored, what is installed on the machine stays` (Spec 06, *Distributionen*) | 39, 41 (F530, FL213) |
| B90: Holen ohne Bereich sucht von oben und hört bei der ersten passenden Version auf; unlesbare Manifeste gelten als „passt nicht“ mit `note: <paket> <version>: <meldung>; skipped`, auch im Resolver (Spec 06, *Standardbereich*, *Resolver*) | 38, 39, 42 (F529, FL214, FL219) |

Begleitpaket ist eine neue Version von `distribution-capricorn` mit `kernel: "==0.9.1"`, nach der Veröffentlichung (V0.9, Memo 39: F531).

### v0.10.0

v0.10.0 bringt den Pakettyp `plugin` mit der Prüfung beim Holen; die Regel für Plugins steht in `knowledge-plugins` (Spec 06, *Plugins*; Konzept-Repo V0.10, Memos 55–57).

### v0.11.0

v0.11.0 bringt die übrigen Themen aus dem Aufgreifen der Tickets an `aibos` (V0.9, Memo 36; V0.11, Memo 01); sonst gilt v0.10.0 unverändert. Der Abnahmetest steht im Konzept-Repo, `@Spec/V0.11/01 Abnahme 0.11.0.md`.

| in v0.11.0 | Memo 36 (V0.9) | Festlegung (V0.11, Memo 01) |
|---|---|---|
| Pakettyp `workflow`: bekannt, kein Modul, wirkt wie Wissen (Spec 06, *Workflows*) | Nr. 9 | FL226 |
| Paket-Logo `logo/logo.png`; eine Verletzung der Regeln warnt beim Holen (Spec 06, *Logo*) | Nr. 16 | FL227 |
| Laufzeit eines Befehls von `aibos --run` beschrieben (Spec 06, *Laufzeit eines Befehls*) | Nr. 12 | FL228 |
| Scope für den User: Sätze der Hooks und des Skills `/aibos-context` (*Begriffe*; Spec 02) | Nr. 18 | FL229 |
| Fortschritt von `aibos --activate` in Vaults mit mindestens 10 Projekten (Spec 04) | Nr. 5 | FL230 |
| Live-Tests `changeover.sh` und `rothirsch.sh` entfernt; Distributionen prüft `t21` im Sandkasten | Nr. 7 | FL231 |
| `aibos --workspace rename` (Spec 06, *rename*) | Nr. 17 | FL232–FL235 |

| später | |
|---|---|
| Resources entlang der Kette (V0.9, Memo 02) | eigene Version (V0.11, Memo 01: FL236) |
| Ende des Übergangs der Schalter `verbose`, `yes`, `sync: auto-push` (V0.11, Memo 01: H120) | offen |
| bevorzugter Hub der Hub-Liste (V0.8, Memo 02, Punkt 2) | offen |
| `@` am Namensanfang nur für Ordner (V0.7, Memo 27: H51–H53) | offen |
| Ordnername des Code-Repos `@Package/aibex-aios/` (V0.8, Memo 13: H97) | offen |
| Workflows, Wissen mit Rohwissen und Fassung | v0.10 oder später |
| Wünsche aus V0.99, Memo 19 (Auslagern, Drive für große Dateien, weitere Sync-Dienste) | offen |

### v0.12.0 — Windows

v0.12.0 bringt AIBOS auf Windows 11 (Konzept in `B-Basics/BW-Windows`, Memos 06–23; Absicht `@Plan/Intent.md`); auf macOS und Linux ändert sich das Verhalten nicht; sonst gilt v0.11.0 unverändert. Der Abnahmetest steht dort in `@Spec/01 Abnahme 0.12.0.md`. Die Nummer ist die nächste freie Minor-Version bei der Freigabe dieser Spec; „Resources“ folgt als v0.13.0 (BW-Windows, Memos 08: F3, 23: F21).

| in v0.12.0 | Memos (BW-Windows) |
|---|---|
| Schichten Schale, Kernel, Core; `lib/aibos/core.py` mit Umsetzungen für `darwin` und `win32` (Spec 04, *Plattformen und Core*) | 06, 08, 17, 18 (F1, F14) |
| Grundumfang unter Windows mit festem Satz für die übrigen Befehle (Spec 04) | 11, 17, 20 (F8, FL6, FL11) |
| Weiterleiter in Bash auf allen Plattformen, unter Windows über Git Bash; `aibos.cmd` für PowerShell; Python unter `Scripts/python.exe` (Spec 04) | 14, 15, 20 (F11, F16) |
| Pfade in Hooks, Hüllen und Texten in der Form von `core.forwarder_text()`; Freigabe erkennt alle Schreibweisen unter Windows (Spec 02, 03) | 17 (W10) |
| LF und UTF-8 für alles, was AIBOS schreibt und liest; `.gitattributes` im Repo (Spec 02, 04) | 17 (W12, W13, FL7) |
| Python-Suite mit `unittest` für Core und Grundumfang, auf macOS und Windows; Bash-Suite bleibt für macOS | 11 (F9) |
| Tutorial 06 *AIBOS unter Windows* | 17 |

| später | |
|---|---|
| Workspaces (`sync`, `attach`, `detach`, `restore`), Arbeitspferde, Mods, `--run` unter Windows | BW-Windows, Memo 11 (F8) |
| Desktop-App unter Windows | BW-Windows, Memo 07 |
| Ort der Managed Settings unter Windows aus einer Quelle | BW-Windows, Memo 17 (FL9) |

### v0.13.0 — Startbefehl des Assistenten

v0.13.0 (Beta) bringt den Startbefehl eines Assistenten (Absicht `@Plan/Intent.md` 5.0 im Konzept-Repo; V0.13, Memos 01–03; Spec `@Spec/V0.13/01`); sonst gilt v0.12.0 unverändert. Der Abnahmetest steht im Konzept-Repo, `@Spec/V0.13/02 Abnahme 0.13.0.md`. „Resources“ rückt auf v0.14.0 (V0.13, Memo 01: F558).

| in v0.13.0 | Memos (V0.13) |
|---|---|
| Feld `start` in `ASSISTANT.md`, Prüfung ST1–ST4, `start` in `<aibos-assistant-meta>` und `--assistants` (Spec 03, *Startbefehl*) | 01, 02 (F559–F561) |
| Ausführung im SessionStart-Hook (Schritt 8a), Block `AIBOS-ASSISTANT-START`, Warnungen, `start_timeout` (Spec 02, 04) | 02 (F562, F563) |
| Startbefehl beim Wechsel mit `/aibos-assistant` (Spec 03, *Wechsel*) | 02 (F563) |
| Zustimmung mit der Zuordnung, ohne Rückfrage (Spec 06, P3; I7) | 03 (F564) |

| später | |
|---|---|
| Eigenes Protokoll der Startbefehle | V0.13, Memo 03 (F565) |
| Resources | v0.14.0 (V0.9, Memo 02; V0.13, Memo 01: F558), seit V0.14, Memo 01 v0.15.0 |

### v0.14.0 — Strenge und tolerante Distributionen

v0.14.0 lässt eine Distribution festlegen, ob sie ihre Pakete streng oder tolerant bindet (Absicht `@Plan/Intent.md` 6.0 im Konzept-Repo; `@Memo/15`–`17`; V0.14, Memos 01–06; Spec `@Spec/V0.14/02`); sonst gilt v0.13.2 unverändert. Der Abnahmetest steht im Konzept-Repo, `@Spec/V0.14/01 Abnahme 0.14.0.md`. „Resources“ rückt auf v0.15.0 (V0.14, Memo 01).

| in v0.14.0 | Memos (V0.14) |
|---|---|
| `pinning` und Abbildung in `depends` einer Distribution, Prüfung beim Holen (Spec 06, *`manifest.yaml`*, *Prüfung beim Holen*) | 05 (FL261) |
| Bindung mit Bereich `>=v,<U` und Vorzug im Resolver, Notizen (Spec 06, *Resolver*, *Distributionen*, *Strenge*) | 05 (FL262–FL264) |
| `tested` in `lock.yaml`, Hinweis in `/aibos-context` und `/aibos-integrity`, Rückkehr mit `--upgrade` (Spec 06, *Konfiguration und Lock*, *Strenge*) | 02, 05 (FL265, FL266) |
| Fragen nach Strenge und Ausnahmen in `/aibos-distribution` (Spec 03) | `@Memo/16`, `17` |

| später | |
|---|---|
| Tolerante Bindung des Kernels (`kernel:`) | V0.14, Memo 03 |
| Resources | v0.15.0 (V0.14, Memo 01) |

## Vorabversionen

Alle Versionen unter 1.0 sind Alpha- und Beta-Versionen; an Kunden wird erst ab v1.0 ausgeliefert. Das gilt für AIBOS selbst und für die Pakete der Grundausstattung, die deshalb mit `0.1.0` beginnen (Ausnahme: `memo` behält seine Versionsfolge, 6.0.0).

Vor v1.0 wird keine Migration zwischen Versionen verlangt: Eine neue Version darf Begriffe, Ordnernamen und Formate ändern. Die Versionsbindung hält einen Vault auf seiner Version lauffähig. **Ausnahme v0.7:** Weil die Umbenennung jeden Ordner, Befehl und Schlüssel betrifft, bringt v0.7 einen Umstieg mit (Spec 04 im Tag `v0.7.3`, *Umstieg auf v0.7*): Ein Vault mit Altbindung an 0.6.x läuft nach der Installation von v0.7.0 über den Verweis `~/.aios` weiter und wird mit `aibos --activate v0.7.<n>` umgebunden. Die Namen des Übergangs (Verweis `~/.aios`, Alias `aios`, `AIOS_*` als Ausweich, Lesen von `.aios/`, `aios:`, `requires.aios`, `aibex-aios` als gleicher Hub) galten bis 0.8 (V0.7, Memos 02, 12: F263, F293); v0.8 entfernt sie alle auf einmal (Spec 04, *Umstieg auf v0.8*; V0.8, Memo 13: F471). Ein Vault mit Altbindung muss zuerst mit v0.7.3 umgebunden werden. Migrierbarkeit wird ab v1.0 angestrebt.

**Bereiche bis v1.0:** Pakete tragen ab v0.8 die Obergrenze `<1.0` (Spec 06, *Versionen und Bereiche*). Bricht eine Minor-Version vor 1.0 etwas für Pakete, nennt ihre Spec das hier, und betroffene Pakete setzen ihre Grenze selbst enger (V0.8, Memo 12: F469). v0.8 bricht für Pakete nur das Lesen von `requires.aios`.

## Invarianten

AIBOS hält diese Regeln in jedem Befehl ein (für Pakete zusätzlich P1–P8, Spec 06, für Arbeitspferde A1–A4, Spec 07):

| # | Regel |
|---|---|
| I1 | AIBOS ändert nie ein bestehendes Memo in `@Memo/`. `/aibos-memo` legt nur neue Memos an. |
| I2 | AIBOS schreibt in einen Masterspace `@/` nur mit `aibos --fetch`, und nur nach `@!Package/<name>/`. Ausnahmen: `aibos --activate` und `aibos --init` legen ein fehlendes `@/` mit `.gitkeep` an. |
| I3 | AIBOS registriert nie einen Skill global. Kernel-Skills und Projekt-Skills werden nur im Vault registriert, an der Vault-Root und in Projekten (Spec 03). Beim Umstieg entfernt AIBOS die globalen Hüllen früherer Versionen (Spec 04). |
| I4 | AIBOS fasst in Vaults ohne Bindung nichts an und liefert dort keinen Kontext. Ausnahmen sind `aibos --activate`, das die Bindung schreibt, `aibos --install distribution-<name>`, das den Vault an den Kernel der Distribution bindet, der Umstieg, der nach Rückfrage `legacy: ai-brain` einträgt (Spec 04), und `aibos --workspace attach <repo>`, das einen gebundenen Vault aus einem Repo holt (Spec 06); `aibos --fetch`, `aibos --deploy`, `aibos --workspace`, `aibos --init`, `aibos --assistant` und die Registrierung brechen ab bzw. tun nichts. In einem Legacy-Vault liefert `ai-brain` den Kontext. |
| I5 | AIBOS verändert nie eine installierte Version (`v<version>/` oder `workers/<paket>/v<version>/` unter `~/.aibos` bzw. `/opt/aibos`); es entfernt sie nur ganz. |
| I6 | AIBOS fasst in `.claude/skills/` nur Ordner an, die in `.aibos/registry` stehen oder die es beim Registrieren neu anlegt; Ordner, die schon da sind und nicht in der Registry stehen, nie. In `~/.claude/skills/` entfernt der Umstieg nur die Hüllen früherer Versionen (Spec 04). |
| I7 | Jeder schreibende Befehl zeigt vorher, was er tut, und wartet auf Bestätigung. Ausnahmen sind beim Session-Start die Registrierung, der Merker der Session (`~/.aibos/sessions/`), das Log (`~/.aibos/log/`), ab v0.13 der Startbefehl des zugeordneten Assistenten (Zustimmung mit der Zuordnung, Spec 03, *Startbefehl*; V0.13, Memo 03: F564) und im Workspace mit `sync: auto` das Holen und Zusammenführen neuer Stände für das Projekt der Session, nur ohne lokale Änderungen und ohne Konflikt, sodass nichts verloren gehen kann (Spec 02, *Hooks*; V0.6, Memo 174: F189; Memo 204: F230). Ab v0.9 bestimmt der Dialog-Stil (Spec 02, *Dialog-Stil*), wann gefragt wird: Bei `trust.sync: auto` sichert und pusht `/aibos-sync` ohne Rückfrage und nennt Konfliktkopien und Commits anderer Sessions im Bericht; bei `trust.general: high` laufen auch Schritte nach außen ohne Rückfrage, und die KI nennt danach die Commits anderer Sessions, die mit hinausgingen (V0.9, Memo 01, Punkte 3, 7; Memo 06: FL177, FL185). Der Befehl selbst wartet weiter auf `--yes`; den Dialog-Stil wertet die KI aus. Ein Skill holt den Plan mit `--plan`, fragt im Chat und ruft erst nach Ja mit `--yes` auf (Spec 04). Prüfungen (Konsistenzprüfung, `/aibos-integrity`) schreiben nie; sie bieten eine Ergänzung nur an. |
| I8 | Jeder Befehl ist idempotent: Ein zweiter Aufruf ohne Änderung ändert nichts. |
| I9 | AIBOS committet nur, was es selbst angelegt oder geändert hat: den ersten Commit eines Projekts (mit den Dateien, die es dabei aus dem Repo darüber übernimmt, Spec 05) den Ausschluss eines Unterprojekts im Repo darüber (Spec 05, Spec 06 *Workspaces*) mit `aibos --workspace sync` die nachgeführte `workspace.yaml` (Spec 06), mit `aibos --workspace remove` und `attach <pfad>` die geänderte `workspace.yaml` (Spec 06, *remove*), dazu mit `aibos --contribute` die genannten Dateien in einem eigenen Zweig eines Paket-Repos (Spec 06). Arbeitsstände des Users committet es nur mit `aibos --workspace sync` nach dem Drive-Modell, nach Plan und Ja bzw. mit `--yes`: das Sichern („AIBOS: gesichert von …", F225) und das Zusammenführen mit Merge-Commit und Konfliktkopien („AIBOS: zusammengeführt auf …", F226, F227); der Hook beim Start führt nur ohne lokale Änderungen zusammen (F230). Sonst committet AIBOS Arbeitsstände des Users nie, auch Hooks und Prüfungen nicht (V0.6, Memo 229). |
| I10 | Ein Weiterleiter oder Skill löst nie ein setup aus; fehlt ein Arbeitspferd, meldet er das und nennt höchstens `aibos --fetch` (Spec 07). |
| I11 | Ein Plan mit „alles oder nichts" (Paket laden, Distribution installieren) stellt bei einem Fehler den Stand vor dem Plan wieder her (Sicherung, Spec 06); registriert wird erst nach erfolgreichem setup. |
| I12 | Liegt das Arbeitsverzeichnis außerhalb eines A/W, geben die Hooks von AIBOS nichts aus und geben keinen Befehl frei; Fehler stehen nur im Log `~/.aibos/log/context.log` (Spec 02). |
| I13 | AIBOS schreibt außerhalb von `~/.aibos` und Vaults nur die eigenen Hook-Einträge in `~/.claude/settings.json` und entfernt beim Umstieg die Hüllen früherer Versionen in `~/.claude/skills/`; es ändert keine Startdateien der Shell und keine Regeln in `permissions`. Ab v0.7.1 meldet `aibos --mod install|uninstall` nach Plan und Ja eine Mod über die CLI `claude plugin` an bzw. ab; was Claude Code dabei unter `~/.claude/` schreibt, schreibt Claude Code (Spec 06, *Mods*). Beim Umstieg auf v0.8 entfernt es den Verweis `~/.aios` und den Alias `~/.aibos/bin/aios` und schreibt vorher Fundstellen von `~/.aios` in seinen eigenen Hook-Einträgen, `workers.yaml`, `installations.yaml` und `~/.aibos/repo` auf `~/.aibos` um (Spec 04, *Umstieg auf v0.8*; V0.8, Memos 13, 14: F471, FL129). Nach `/opt/aibos` schreibt es nur mit `aibos --install --system` (Spec 04). |
| I14 | Eine Bindung `aibos:` und eine Markierung `legacy:` gelten nur an der Vault-Root; in einem Projekt werden sie mit Warnung übergangen (Spec 04). |

## Abnahmetest

Der Abnahmetest von v0.9.1 läuft auf dem letzten Kandidaten `v0.9.1-rc<n>` (V0.9, Memos 41, 42). Die Schritte 2–4 laufen in einem Sandkasten-Rechner (eigenes `HOME`, `AIBOS_PREFIX`, `AIBOS_CLAUDE_DIR`) mit installiertem v0.9.0; Schritt 4 gegen den echten Hub `aibex-aibos`. Keine Schritte im Chat: Beide Fehler liegen im CLI (FL216). Jeder Schritt nach außen auf dem Arbeitsrechner hat eine eigene Rückfrage.

| # | Wer, wo | Schritt | erwartet |
|---|---|---|---|
| 1 | Terminal | `tests/run`; `tests/live/hooks.sh`, `permit.sh`, `workers.sh` | alle grün, darunter die Fälle für B89 und die Meldung in `t21-distribution.sh` und für B90 in `t16-fetch.sh` |
| 2 | Sandkasten, Vault `§Probe-Patch` an v0.9.0 mit einem Paket der Root, das den neuen Kernel nicht erfüllt | Test-Distribution mit `kernel: "==0.9.1-rc<n>"` im Test-Hub; `aibos --install "<distribution>==<version>" <vault> --plan`, dann `--yes` | der Plan nennt für die Root genau eine Sicherung `back up what the plan changes -> …/.aibos/backup` und den Paketwechsel; der Lauf geht durch; `aibos: 0.9.1-rc<n>`; keine `.aibos/backup` danach (B89, FL218) |
| 3 | Sandkasten | wie 2, aber der Vaultteil scheitert (`AIBOS_TEST_FAIL`) | Meldung wörtlich: `the plan failed (<fehler>); the vault is restored, what is installed on the machine stays`; Vault wie vorher, der Kernel liegt unter `versions/` (FL213) |
| 4 | Sandkasten, Projekt an `0.9.1-rc<n>`, echter Hub | `aibos --fetch assistant-anja --plan` | kein Abbruch; der Plan wählt die höchste passende Version von `assistant-anja`; kein Hinweis zu 0.4.0, weil darunter nicht gelesen wird (B90, FL219) |
| 5 | Arbeitsrechner | Bestandslauf mit `aibos --activate v0.9.1-rc<n> <vault> --plan` für jeden Vault der Workspace-Liste; dann installieren, `§AIBOS` umbinden | keine Konflikte außer bekannten (`§Hugo` auf 0.7.3); `§AIBOS` an den Kandidaten gebunden |
| 6 | — | Abnahme-Memo und Abnahmebericht `@Plan/Report.md` im Konzept-Repo | Schritte 1–5 bestanden |
| 7 | nach Freigabe | `VERSION` 0.9.1, Tag `v0.9.1`; veröffentlichen, jeder Schritt mit eigener Rückfrage; Ticket an `distribution-capricorn` bleibt bis zur Version mit `==0.9.1` offen | Bindung `aibos: 0.9.1` |

Die Abnahmetests von v0.9.0, v0.8.0, v0.7.3, v0.7.2, v0.7.1, v0.7.0, v0.6.6, v0.6.4 (mit zweitem Benutzer und Notebook), v0.6.3, v0.6.2, v0.6.1, v0.6.0 und v0.5 stehen in dieser Spec in den Tags `v0.9.0`, `v0.8.0`, `v0.7.3`, `v0.7.2`, `v0.7.1`, `v0.7.0`, `v0.6.6`, `v0.6.4`, `v0.6.3`, `v0.6.2`, `v0.6.1`, `v0.6.0` bzw. `v0.5.1`.

## Offen

| # | Punkt | vorläufige Festlegung für v0.7 |
|---|---|---|
| O1 | Wirkt `/reload-skills` in einer interaktiven Session auf Skills, die nach dem Start angelegt wurden? | Getestet (V0.1, Memo 16): Ein beim Session-Start angelegter Skill ist erst im nächsten Chat verfügbar; die Registrierung ist darauf ausgelegt (Spec 03). Offen ist nur `/reload-skills` |
| O2 | Detailregeln der Klassen | siehe Spec 02, *Vorläufige Regeln der Klassen* |
| O4 | Stehen HTML-Oberflächen im Chat in jeder Installation der Desktop-App bereit? (V0.3, Memo 10, 25, 31) | Geprüft: in der Desktop-App vorhanden, in Headless-Sessions und der CLI nicht. Ohne HTML-Oberfläche zeigen `/gui` und `/aibos-gui` das Menü der CLI |
| O5 | Löst der Host `~` in `allowed-tools` und im Rumpf einer Hülle auf? (V0.6, Memo 29) | Die Hülle trägt den absoluten Pfad des Weiterleiters, den AIBOS beim Registrieren einsetzt (Spec 03); der Abnahmetest (Schritt 9) prüft es |
| O6 | Wirkt ein Wechsel des Arbeitsverzeichnisses mit `/cd` wie der Wechsel über die Desktop-App, und wie stark wirkt der Verlauf nach dem Verlassen eines A/W nach? (V0.6, Memo 31) | AIBOS gibt nach dem Wechsel nach außen nichts mehr aus (I12); den Verlauf entfernt es nicht |
