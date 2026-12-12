---
name: aibos-sync
description: Synchronisiert den Projektbaum eines AIbex-AIBOS-Workspace mit seinen Remotes wie ein Cloud-Laufwerk - fehlende Projekte klonen, lokale Änderungen sichern, neue Stände holen und zusammenführen (Konfliktkopien), neu Geklontes lauffähig machen, workspace.yaml nachführen, pushen (ohne Tags, Geheimnisse bleiben lokal); setzt auf Wunsch das stehende Ja (trust.sync: auto). Verwenden bei "/aibos-sync", "sync", "sync project", "synchronisiere das Projekt", "sync workspace", "sync vault", "synchronisiere den Workspace", "Workspace abgleichen", "sync nur die Root", "nur dieses Projekt ohne Unterprojekte", "stehendes Ja", "auto-push ein/aus", nach einem Commit bei sync auto, als Batch im Subagenten nach einem eigenen Commit bei trust.sync: auto.
allowed-tools: Bash(aibos --workspace *)
style: [trust.sync]
---

# Workspace synchronisieren

Ein AIBOS-Skill von AIbex AIBOS (Spec 06, *sync*; Spec 03, *Workspaces*).

**Arbeitsverzeichnis:** Führe alle Befehle dieses Skills im Arbeitsverzeichnis der Session aus und wechsle nie mit `cd`; AIBOS bestimmt den Workspace aus dem aktuellen Verzeichnis. Andere Orte nur als ausdrücklichen Pfad angeben. Rufe `aibos …` immer als einzelnen Befehl auf, ohne `;`, `&&`, `|`, Umleitung oder vorangestelltes `cd`; nur so gibt AIBOS den Aufruf ohne Rückfrage frei.

## Ablauf

1. **Umfang** (V0.6, Memo 203: B33), nach den Worten des Users:
   - **Projekt** („sync project", „synchronisiere das Projekt") **oder kein Wort** („/aibos-sync", „sync", das Angebot nach einem Commit): das Projekt der Session mit seinen Unterprojekten. Gib **keinen Pfad** an; AIBOS nimmt das Projekt des Arbeitsverzeichnisses, an der Vault-Root den ganzen Workspace.
   - **Workspace** („sync workspace", „sync vault", „synchronisiere den Workspace"): der ganze Workspace; gib die Vault-Root als Pfad an.
   - **Nur dieses Projekt** („sync nur die Root", „nur das Projekt", „ohne Unterprojekte"): mit `--only`, ohne Pfad für das Projekt der Session bzw. mit der Vault-Root als Pfad für die Root allein; Unterprojekte bleiben draußen (V0.6, Memo 227: H42).
   - **Ein Pfad** oder `--group <g>`: wie angegeben (`--group` nicht zusammen mit `--only`).
   Nenne den Umfang in einem Satz (welches Projekt, „nur dieses Projekt" bzw. „ganzer Workspace").
2. **Plan:** `aibos --workspace sync ["<pfad>"] [--only] --plan`, **immer zuerst**, ohne Ausnahme: auch für den ganzen Workspace an der Vault-Root und auch, wenn der User „sync" oder „push" schon gesagt hat. Ein `--yes` ohne gezeigten Plan gibt es nicht (V0.6, Memos 216, 217: R34). Endet der Befehl mit `*** aibos --workspace: …` (z. B. `sync is off`, kein Workspace), nenne die Meldung und beende.
3. **Zeigen:** Fasse den Plan **einmal** kurz zusammen, in Alltagssprache und ohne Git-Begriffe (nicht im Text und in der Frage wiederholen): was geklont, **gesichert** (neue, geänderte, gelöschte Dateien je Projekt), geholt und zusammengeführt, eingetragen und gepusht wird. Nenne Dateien, die als Geheimnis nicht gesichert werden. Nenne bei jedem Push die ausgehenden Commits aus dem Plan und, **mit einer eigenen Frage**, die Commits, die nicht aus dieser Session stammen (Regel *Weiter*). Nenne die Hinweise (`note: …`), etwa Repos ohne Remote mit dem vorgeschlagenen Befehl, Repos ohne Upstream (`no upstream`, B36) oder Projekte, die auf einem anderen Rechner aus dem Workspace entfernt wurden und hier wegen offener Dateien stehen bleiben, ohne sie auszuführen. Ein Schritt `remove <pfad> (removed on another computer)` heißt: Das Projekt ist aus dem Workspace entfernt und kommt hier in den Papierkorb; das Repo am Remote bleibt.
4. **Fragen:** einmal, ob du ausführen sollst. Steht im Plan `LARGE DELETION` für ein Projekt, frage dafür **zusätzlich**: „In <Projekt> sind <n> Dateien gelöscht, z. B. … Sollen sie wiederhergestellt werden (empfohlen) oder ist das Löschen gewollt und soll auch in der Sicherung gelten?" Ohne Ja nichts ausführen.
5. **Ausführen:** `aibos --workspace sync ["<pfad>"] [--only] --yes`, mit demselben Umfang wie der gezeigte Plan, bei gewolltem Löschen mit `--accept-deletion <projektpfad>` je Projekt. Melde das Ergebnis kurz: geklont, gesichert, zusammengeführt (mit jeder **Konfliktkopie**: „beide Fassungen sind erhalten, deine liegt als … daneben"), gepusht; Projekte, die unverändert blieben, mit dem Grund in Alltagssprache.

## Als Batch — `trust.sync: auto` (ab v0.9)

Dieser Skill liest den Schlüssel `trust.sync` des Dialog-Stils (Block `<aibos-style>` deines Master-Kontexts; Spec 02, *Dialog-Stil*). `ask`: Es gilt der *Ablauf* oben, auch bei `trust.general: high`. `auto`: Nennt der Block `<aibos-workspace>` `trust.sync: auto`, startest du diesen Skill nach einem eigenen Commit ohne Angebot, höchstens einmal je Fragepaket bzw. Phase, für die **Vault-Root** (Spec 03, *Workspaces*). Er läuft als **Subagent**, der Chat geht weiter:

1. **Übergabe:** Gib dem Subagenten den Pfad der Vault-Root, den absoluten Pfad des Weiterleiters `aibos` (aus dem Block `<aibos-kernel-skills>`) und die Kennungen der Commits, die du in dieser Session selbst gemacht hast (kopiert aus `git log`).
2. **Plan:** Der Subagent führt `aibos --workspace sync "<vault-root>" --plan` aus.
3. **Anhalten:** Nennt der Plan `LARGE DELETION` oder ein Geheimnis (`not saved (secret)`, `secret-like`), führt er nichts aus und meldet den Grund; du stellst die Frage dann wie im *Ablauf* oben.
4. **Ausführen:** Sonst führt er `aibos --workspace sync "<vault-root>" --yes` aus und meldet „sync erfolgreich“ oder einen kurzen Fehlerbericht. Der Bericht nennt die ausgehenden Commits, die nicht unter den übergebenen Kennungen sind (Commits anderer Sessions), jede Konfliktkopie und jeden angehaltenen oder gescheiterten Push, mit Pfad. Du sagst das dem User.

Ohne Subagenten im Host (oder headless) läuft derselbe Ablauf im Vordergrund. Nicht gepushte Commits nennst du am Ende. Bis v0.10 wirkt `sync: auto-push` in `config.yaml` wie `trust.sync: auto`, wenn keine `style.md` der Kette `trust.sync` setzt.

## Stehendes Ja setzen

Will der User das stehende Ja („stell auf auto-push“, „stehendes Ja ein“, „trust.sync auto“) oder zurücknehmen („auto-push aus“, „trust.sync ask“): `aibos --workspace sync --auto-push on|off --plan` zeigen, einmal fragen, nach Ja mit `--yes` ausführen. Der Befehl schreibt `trust.sync: auto|ask` in `@/@Style/style.md` der Vault-Root, setzt ein altes `sync: auto-push` in `.aibos/config.yaml` auf `auto` und committet nur diese Dateien. Ohne `workspace.yaml` oder in einem Cloud-Ordner lehnt er ab; nenne dann die Meldung. Du setzt den Wert **nie** von dir aus, nur auf Wunsch des Users (FL131, FL178).

## Grenzen

- sync sichert alle lokalen Änderungen selbst (Drive-Modell, Spec 06); du committest nichts zusätzlich. Was verloren scheint, holt `/aibos-restore` aus der Geschichte zurück.
- Repos am Remote anlegen ist ein eigener Schritt nach außen mit eigener Rückfrage, nie Teil dieses Skills.
- Hält sync einen Push wegen Geheimnissen an (`push stopped`), schlage vor, die Datei aus der Geschichte zu nehmen und nach `@Secret/` zu legen; ändere die Geschichte nie ohne ausdrückliches Ja.
