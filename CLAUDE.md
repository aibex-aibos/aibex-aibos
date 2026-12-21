# AIbex AIBOS — Arbeiten am Repo

Regeln für Sessions, die an AIbex AIBOS arbeiten, ob sie im Repo laufen oder im Konzeptprojekt (dort mit absoluten Pfaden auf dieses Repo).

## Wo was liegt

| Was | Ort |
|---|---|
| Spec (Soll-Stand, verbindlich) | `spec/` |
| Memos (Begründungen, Verlauf) | Projekt `AA-AIbex-AIBOS` (bis 2026-11-18 `AA-AIbex-AIOS`), Versionsordner, siehe unten |
| Implementierungsplan | v0.9.1 (Patch B89, B90): verkürzte Form mit `STATUS.md`, Schritte 0–4 in Memo 42 in V0.9 (Absicht Memo 40, Skizze Memo 41); v0.9: verkürzte Form mit `STATUS.md`, Schritte 0–6 in Memo 10 in V0.9, freigegeben in Memo 11 (Spec freigegeben in Memo 09, Code `33af66d`); v0.7.3: verkürzte Form ohne `STATUS.md`, Schritte 0–4 in Memo 125 in V0.7 (Spec freigegeben in Memo 125, Code `666acb3`); v0.7.1: Memo 81 in V0.7, freigegeben in Memo 82 (Spec freigegeben in Memo 80, Code `d12d7a9`); v0.7: Memo 19 in V0.7, freigegeben in Memo 20 (Spec freigegeben in Memo 18); v0.6.4: verkürzte Form ohne eigenen Plan, Schritte 0–6 in Memo 176 in V0.6 (Skizze Memo 171; Spec freigegeben in Memo 176); v0.6.3: verkürzte Form ohne eigenen Plan, Schritte 0–3 in Memo 156 in V0.6 (Skizze Memo 153; Spec freigegeben in Memo 156); v0.6.2: Memo 126 in V0.6, freigegeben in Memo 127 (Spec freigegeben in Memo 125); v0.6.1: Memo 87 in V0.6, freigegeben in Memo 88 (Spec freigegeben in Memo 86); v0.6: Memo 40 in V0.6, freigegeben in Memo 41 (Spec freigegeben in Memo 39); v0.5.1: Memo 74 in V0.5, freigegeben in Memo 75; v0.5: Memo 44 in V0.5, freigegeben in Memo 45; spätere Memos gehen ihm vor (v0.4: Memo 18 in V0.4, v0.3: Memo 32 in V0.3, v0.2: Memo 20 in V0.2, v0.1: Memo 18 in V0.1) |
| Stand der Umsetzung | `STATUS.md`: alle Schritte des freigegebenen Implementierungsplans mit ☐/☑; liegt in jedem Paket-Repo mit Implementierungsplan, auch hier (V0.6, Memos 123, 126: F102) |
| Code | `bin/` (Bash: `aibos`; `aibos --context` für Hooks und lesende Skills), `templates/forwarder` (Weiterleiter `~/.aibos/bin/aibos`), `lib/aibos/` (Python) |
| Skills | `skills/aibos/<name>/SKILL.md` (AIBOS-Skills); Pakete (Skills, Assistenten, Wissen, Arbeitspferde, Distributionen) in eigenen Paket-Repos unter `~/git/AIbex/<paket>/` oder im Konzeptprojekt unter `@Package/<paket>/` |
| Ort dieses Repos | `~/Workspace/§AIBOS/A-AIBOS/AA-AIbex-AIBOS/@Package/aibex-aios/` im Konzeptprojekt (bis 2026-11-18 `A-AIOS/AA-AIbex-AIOS`, Konzept-Repo V0.7, Memos 62, 63); bis 2026-11-05 `~/git/AIbex/aibex-aios` (Konzept-Repo V0.6, Memo 178; der alte Klon dort liegt seit 2026-11-16 im Papierkorb, V0.7, Memo 11) |
| Paket-Manifest des Kernels | `manifest.yaml` (`name: aibos`, `type: kernel`), Version wie `VERSION` |
| Tests | `tests/run` |
| Entwickler-Doku | `dev/` (wird nicht installiert) |

Das Repo enthält keinen Vault. Vaults legt der User an und bindet sie mit `aibos --activate` an eine installierte Version; Tests legen ihre Vaults im Sandkasten an.

Memos und ToDos im Projekt `~/Workspace/§AIBOS/A-AIBOS/AA-AIbex-AIBOS/` (Regeln `@/@Rule/Weiter.md` und `@/@Rule/01 Implementierung im Repo aibex-aios (Rule).md`), je Version ein Unterordner. Bis 2026-10-19 waren das eigene Unterprojekte `AAA-AIbex-AIOS-V0.<n>`; die Zuordnung alt → neu steht in `@Memo/03` dieses Projekts. Das Projekt ist das Konzept-Repo `AA-AIbex-AIBOS` (`aibex-aibos/AIBOS-AA-AIbex-AIBOS`, bis 2026-11-18 `AIBOS-AA-AIbex-AIOS`):

| Ordner | Inhalt |
|---|---|
| `@Memo/V0.9/` | v0.9 (verkürzte Form; Dialog-Stil): Memos 01 (Wunsch Dialog-Stil), 02 (Wunsch Resources, nach 0.10), 03 (Einstieg), 04 (FG69), 05 (Absicht freigegeben), 06 (Skizze mit Abnahmetest, FL175–FL185), 07 (Zustimmung), 08 (Spec-Entwurf, FL186–FL192), 09 (Freigabe der Spec), 10, 11 (Umsetzungsplan und Freigabe), 12 (Schritt 0) |
| `@Memo/V0.7/` | v0.7 (volle Form; Umbenennung von AIbex AIOS in AIbex AIBOS): Memos 01 (Einstieg), 02–07 (Konzept, FG22–FG27), 08 (Bewertung), 09–12 (Konsolidierung FG28–FG31, Proben P18, P19), 13 (Soll-Bild), 14 (Skizze mit Abnahmetest), 15 (Zustimmung), 16, 17 (Spec-Entwurf, FL9–FL14), 18 (Freigabe der Spec), 19, 20 (Implementierungsplan und Freigabe); v0.7.0 abgeschlossen (Tag `v0.7.0`, Abnahme Memo 56, Veröffentlichung Memo 58). v0.7.1 (Patch, kurzer Plan): Memos 68, 69 (Wünsche aus MAA), 70–75 (FG34–FG37, Probe C5 in Memo 71, Postfach `@!Ticket` in Memo 74), 76, 79 (Spec-Entwurf), 77, 78 (Pakettyp `mod`, FG38, FG39), 80 (Freigabe der Spec), 81, 82 (Implementierungsplan und Freigabe); abgeschlossen (Tag `v0.7.1`, Abnahme Memo 102). v0.7.2 (Patch, `--paths`): Memos 105–113, abgeschlossen (Tag `v0.7.2`, Abnahme Memo 112); Rückblick auf 0.7.1 und 0.7.2 Memos 114, 115. v0.7.3 (Patch, verkürzte Form; Arbeitspferde, Cache der Hubs, `AIBOS_PRERELEASE`): Memos 116 (Einstieg), 117–122 (FG48–FG54), 123, 124 (Spec-Entwurf, FL119–FL123), 125 (Freigabe der Spec und kurzer Plan) |
| `@Memo/V0.6/` | v0.6.4–v0.6.6 (abgeschlossen, Tag `v0.6.6`, Abnahme Memo 240); v0.6.4 (verkürzte Form; Workspaces mit attach, sync, detach): Memos 163 (Einstieg), 164 (Bewertung), 165–170 (Konsolidierung, Probe P16 in Memo 167), 171 (Skizze mit Abnahmetest), 172 (Zustimmung), 173, 174, 177 (Namensschema, Paket-Repos, laufender Sync), 175, 176 (Spec und Freigabe, F190–F199), 178–184 (Umzug des Code-Repos, Vault `§AIBOS`, Ordner `~/Workspace`, Remotes `AIBOS-<Ordnername>`). v0.6.3 (abgeschlossen, Tag `v0.6.3`, Abnahme Memo 160, Veröffentlichung und Rückblick Memo 162): Memos 152 (Einstieg), 153 (Bewertung und Skizze mit Abnahmetest), 154 (Zustimmung, F149–F152), 155, 156 (Spec und Freigabe, F153). v0.6.2 (abgeschlossen, Tag `v0.6.2`, Abnahme Memo 145, Veröffentlichung Memos 148, 149, Rückblick Memos 150, 151): Memos 114–117 (Wünsche H5–H11), 118 (Bewertung), 119–121 (Konsolidierung FG11–FG13), 122 (Soll-Bild und Skizze mit Abnahmetest), 123 (Zustimmung, `STATUS.md` im Paket-Repo), 124, 125 (Spec und Freigabe), 126, 127 (Implementierungsplan und Freigabe). v0.6.1 (abgeschlossen, Tag `v0.6.1`, Abnahme Memo 107, Veröffentlichung Memo 112, Rückblick Memos 113, 114; Wünsche für v0.6.2 in Memo 114): Memos 79 (Bewertung), 80–83 (Konsolidierung), 84 (Skizze mit Abnahmetest), 85, 86 (Spec und Freigabe), 87, 88 (Implementierungsplan und Freigabe); der Installer kommt danach in einem eigenen Durchlauf mit eigenem Repo (Memos 01, 04–08, 13, 80). v0.6.0 (abgeschlossen, Tag `v0.6.0`, Abnahme Memo 74, Rückblick Memos 76, 77): Memos 01–17 (Konzept), 18 (Bewertung), 19–33 (Konsolidierung mit Proben P1–P5), 34 (Soll-Bild), 35 (Skizze mit Abnahmetest), 36–38 (Spezifikation, Festlegungen F26–F41), 39 (Freigabe der Spec), 40, 41 (Implementierungsplan und Freigabe) |
| `@Memo/V0.5/` | v0.5.1 (abgeschlossen, Tag `v0.5.1`, Abnahme Memo 94, Veröffentlichung Memo 95, Rückblick Memos 96, 97): Memos 70–72 (Neuinstallation, Befunde B6–B8, Umfang), 73–75 (Entscheidungen, Plan, Freigabe), 76–93 (Umsetzung, Abnahme mit B9–B11); v0.5.0 (abgeschlossen, Tag `v0.5.0`, Abnahme Memo 68): Memos 01–12 (Wünsche), 13–40 (Konzept), 41–43 (Spec), 44–45 (Plan), 46–67 (Umsetzung und Abnahme) |
| `@Memo/V0.4/`, `@ToDo/V0.4/` | v0.4 (abgeschlossen, Tag `v0.4.0`, Abnahme Memo 75) |
| `@Memo/V0.3/` | v0.3 (abgeschlossen, Tag `v0.3.1`); in Memos 01–11 heißt der Assistent noch *Agent* (Memo 13) |
| `@Memo/V0.2/` | v0.2 (abgeschlossen, Tag `v0.2.0`) |
| `@Memo/V0.1/`, `@Spec/V0.1/` | Grundlage aus v0.1 (abgeschlossen, Tag `v0.1.0`) |
| `@Memo/V0.10/`, `@Memo/V0.99/` | Wissen v0.10 (dazu Ideen zu Workflows, Memos 49–53) bzw. Ideen ohne Version; bis 2026-10-27 lagen Wissen und Workflows in `V0.7/` und `V0.6/` (`@Memo/07`), die Workflows bis 2026-11-16 in `V0.7/01–05` (`@Memo/08`), alles bis 2026-12-05 in `V0.8/` mit gleichen Nummern (`@Memo/09`); `@Memo/V0.8/` ist seitdem leer |

## Stand ermitteln

1. Die Memos der laufenden Version lesen (`@Memo/V0.7/`, die neuesten zuerst) und daraus die Phase des Workflows bestimmen (Konzept, Bewertung, Konsolidierung, Spec, Freigabe, Implementierung, Abnahme). Für den Hintergrund die Abnahme und den Rückblick der Vorversion (V0.5, Memos 94, 96).
2. Gibt es einen freigegebenen Implementierungsplan: ihn lesen, dann `STATUS.md`; der nächste Schritt ist der erste mit ☐. Zur Kontrolle `git log --oneline`: Jeder abgeschlossene Schritt hat einen Commit `Schritt N: …`. Ohne Plan wird am Code noch nicht gearbeitet.
3. Vor Arbeit am Code `tests/run` als Ausgangsprüfung, alle Tests müssen grün sein. Zu Beginn jeder Version laufen auch die Live-Tests (`tests/live/`) einmal; Abweichungen der Testumgebung (fehlende Repos, Python ohne PyYAML, fehlende Programme) werden behoben, bevor der erste Schritt beginnt (V0.6, Memos 242, 243: R40).
4. Dem User die Phase und den nächsten Schritt nennen und dann beginnen.

## Memos schreiben

Vorher den Skill `memo` vollständig lesen und befolgen (Nummerierung, Header-Block, bestehende Memos werden nie geändert):

```
~/Workspace/§AIBOS/@/@!Package/skill-memo/skills/memo/SKILL.md
```

Das Memo wird im Versionsordner der laufenden Version angelegt (`AA-AIbex-AIBOS/@Memo/V0.7/`, nächste Nummer dieses Ordners; der Skill kennt keine Unterordner, deshalb den Ordner ausdrücklich nennen) und im Konzept-Repo `AA-AIbex-AIBOS` committet, die Spec-Änderung in diesem Repo.

## Regeln

- **Die Spec ist verbindlich.** Weicht die Umsetzung von der Spec ab, wird zuerst die Spec korrigiert und die Entscheidung als Memo festgehalten.
- **Bash für Weiterleiter und Bootstrap, Python für die Logik** (V0.1, Memo 18, E1). Bash-Skripte folgen der Bash-Konvention (unten).
- **Keine fest verdrahteten Pfade:** immer `AIBOS_PREFIX`, `HOME`, `AIBOS_CLAUDE_DIR` (Spec 04, *Umlenkung für Tests*).
- **Tests im Sandkasten:** `tests/run` vor jedem Commit; Tests verändern nie den echten Rechner. Einzelne Testdateien nur mit `tests/run <präfix>` (z. B. `tests/run t22`), nie direkt mit `bash tests/tNN-….sh`: ohne Sandkasten liefen sie gegen das echte `HOME` (V0.6, Memo 66); jede Datei bricht dann ab.
- **Ein Schritt, ein Commit:** jeder Schritt des Plans endet mit grünen Tests und einem Commit `Schritt N: …` (bei einem Patch `v<x.y.z> Schritt N: …`), danach Push. Im selben Commit wird der Schritt in `STATUS.md` abgehakt (☐ → ☑, Ergebnis nachgetragen).
- **Das Arbeitsverzeichnis nicht wechseln:** `git -C <repo>` und absolute Pfade verwenden, damit der Masterspace der Session gültig bleibt.
- **Der Arbeitsrechner wird erst im Abnahmeschritt umgestellt**; bis dahin bleiben er und die Vaults auf der letzten veröffentlichten Version (derzeit v0.7.2). Entwicklungsstände nur im Sandkasten und über `AIBOS_HOME`.
- **Paket-Repos und Hubs:** Paket-Repos entstehen lokal unter `~/git/AIbex/<paket>/` und werden lokal getaggt; in die Hubs gepusht wird erst in der Abnahme (V0.5, Memos 30, 45). Tests holen Pakete nur aus Test-Hubs unter `file://` (`AIBOS_HUBS`, `tests/hub/`) und Wheels nur aus `AIBOS_PIP_FIND_LINKS`; kein Test erreicht das Netz außer `tests/live/`.
- **Zweige:** v0.7 entsteht auf `main`; Kandidaten werden nur lokal getaggt (V0.7, Memo 20: FL16). Einen Zweig `v0.8` gibt es nicht mehr; Spec 08 für Wissen entsteht nach v0.7 auf `main` (V0.7, Memo 08: L44).
- **Push:** nach jedem Schritt nur mit Rückfrage (V0.5, Memo 45, Q5), vorher die Commits zeigen, die hinausgehen (`git log origin/main..main`), und fremde nennen (V0.6, Memo 114, R9). Ein gepushter Tag wird nie bewegt; eine neue Version entsteht auf `main` über dem letzten Tag (V0.5, Memo 75, U2).
- **Fragepakete nach der Regel *Weiter*** (`AA-AIbex-AIBOS/@/@Rule/Weiter.md`): vor jedem Schritt des Plans ein kurzes Fragepaket, bei einem Patch nur, wenn eine Entscheidung offen ist (V0.5, Memo 74).
- **Kleinste Umgebung:** Eine Abnahme, die installiert oder Arbeitspferde einrichtet, enthält einen Lauf im Sandkasten mit frischem `HOME` und `AIBOS_PREFIX`, einem `python3` an der Untergrenze der Grundausstattung und ohne PyYAML, gegen den echten Hub und PyPI (V0.5, Memos 90, 96–97: V1).
- **Tag nach der Abnahme:** Den lokalen Versions-Tag erst nach bestandener Abnahme setzen; bis dahin trägt `VERSION` die Version ohne Tag (V0.5, Memos 96–97: V3).
- **Spec zitieren:** Beruft sich eine Entscheidung oder ein Memo auf die Spec, mit Dokument, Abschnitt und Wortlaut; vorher nachlesen (V0.5, Memos 96–97: V4).

## Bash-Konvention

@dev/Bash-Skript-Struktur.md
