---
name: aibos-distribution
description: Stellt eine Distribution von AIbex AIBOS zusammen - aus dem erprobten Stand eines Projekts (Pakete aus lock.yaml, Kernel aus aibos:) mit Ergänzungen aus den Hubs, prüft sie mit dem Resolver und legt ein lokales Paket-Repo distribution-<name> an (Commit und lokaler Tag, nichts nach außen). Verwenden bei "/aibos-distribution", "Distribution zusammenstellen", "Distribution anlegen".
allowed-tools: Bash(aibos --library *), Bash(aibos --install * --plan), Bash(aibos --context *), Bash(git -C *), Bash(mkdir -p *), Write
---

# Distribution zusammenstellen

Ein AIBOS-Skill von AIbex AIBOS (Spec 03, *Distributionen*; Spec 06, *Distributionen*). Er legt ein Paket-Repo **lokal** an; veröffentlicht wird nicht (das macht der User oder die Assistentin Anja mit eigener Rückfrage je Schritt nach außen).

**Arbeitsverzeichnis:** Führe alle Befehle im Arbeitsverzeichnis der Session aus und wechsle nie mit `cd`; Repos nur mit absoluten Pfaden und `git -C <repo>`. Rufe `aibos …` immer als einzelnen Befehl auf, ohne `;`, `&&`, `|`, Umleitung oder vorangestelltes `cd`; nur so gibt AIBOS den Aufruf ohne Rückfrage frei.

## Ablauf

1. **Name und Zweck:** Frage nach dem Namen (`distribution-<name>`, englisch, Kleinbuchstaben und `-`) und nach einem Satz für `description`, falls sie fehlen. Version der neuen Distribution: `1.0.0`, sonst die nächste nach dem letzten Tag des Repos.
2. **Ausgangsprojekt:** Standard ist das Projekt der Session; ein anderes nur, wenn der User es nennt. Lies `<projekt>/.aibos/lock.yaml` und `<projekt>/.aibos/config.yaml` (Read-Werkzeug). In die Distribution kommen die Pakete aus `packages:` mit ihrer Version aus `lock.yaml`; Pakete mit `required_by` sind Abhängigkeiten und kommen **nicht** in `depends`, der Resolver holt sie. Der Kernel ist `aibos:` der Kette (`aibos --context --id` nennt die Version im Feld `mode=aibos-<version>`). Zeige die Liste mit Versionen und den Kernel.
3. **Ergänzen oder streichen:** Frage, ob Pakete dazukommen oder wegfallen sollen und ob die Distribution einen Kernel bringt (Standard ja; ohne `kernel:` ist sie eine reine Sammlung). Neue Pakete suchst du mit `aibos --library <wort>` und nimmst deren höchste Version, die zum Kernel passt.
3a. **Strenge** (ab AIBOS 0.14; Spec 06, *Distributionen*, *Strenge*): Stelle die Fragen einzeln, je Frage ein Dialog im Auswahlwerkzeug.
   1. **Default:** „Wie streng bindet die Distribution?“ mit *streng (Empfohlen)*: jede Version ist bindend, wie bisher; und *tolerant*: die Version ist die erprobte und zugleich das Minimum, höhere sind erlaubt.
   2. **Ausnahmen:** Suche das letzte Release der Distribution, die höchste Version `v<x.y.z>` ohne Vorabkennung. Zuerst im lokalen Paket-Repo (`git -C <repo> tag`, dann `git -C <repo> show v<x.y.z>:manifest.yaml`), sonst mit `aibos --library distribution-<name>`. Vergleiche je Paket die Version in `lock.yaml` des Ausgangsprojekts mit der in `depends` dieses Releases. Ist sie höher, schlage das Paket als Ausnahme mit der Gegenrichtung des Defaults vor, bei *streng* also als `tolerant`, und frag, welche Ausnahmen gelten (Mehrfachauswahl). Gibt es kein früheres Release, schlägst du keine Ausnahme vor und sagst das in einem Satz.
   3. Mit `pinning` oder einer Abbildung in `depends` gilt `requires.aibos: ">=0.14,<1.0"`; ältere Kernel holen eine solche Distribution nicht.
4. **Entwurf schreiben:** Lege den Entwurf in einem Ordner des Scratchpads an (`<scratchpad>/distribution-<name>/`): `manifest.yaml`, `README.md`, Lizenz (unten). Dann `git -C <entwurf> init -b main`, `add -A`, `commit -m "distribution-<name> <version>: Entwurf"` und `git -C <entwurf> tag v<version>`.
5. **Prüfen:** Leg einen leeren Probe-Vault im Scratchpad an (`mkdir -p "<scratchpad>/§Probe-<name>"`, nie im Vault des Users) und führe `aibos --install distribution-<name> "<scratchpad>/§Probe-<name>" --from "<entwurf>" --plan` aus. Der Plan zeigt Rechnerteil (Kernel, Arbeitspferde) und Vaultteil (Bindung, Pakete). Meldet er einen Fehler (`no versions fulfil all ranges`, `requires.aibos`, fehlender Tag des Kernels), nenne ihn, schlage eine Korrektur vor und beginne nach der Antwort wieder bei Schritt 4.
6. **Plan zeigen und fragen:** Zielordner nach den Vorgaben des Users (Regel *AIBOS-Pakete — Vorgaben*, `name: aibos-pakete-vorgaben`), sonst `<projekt>/@Package/distribution-<name>/` mit `/@Package/` in der `.gitignore` des Projekts. Zeige Zielordner, `manifest.yaml` vollständig (mit `pinning` und den Abbildungen aus Schritt 3a), die übrigen Dateien mit Kurzinhalt, Commit und lokalen Tag. Gibt es den Zielordner schon, brich ab und sag es. Frage einmal; der Wunsch „leg an" ist keine Bestätigung des Plans.
7. **Anlegen:** Nach Ja die Dateien in den Zielordner schreiben, `git -C <repo> init -b main`, `add -A`, `commit -m "distribution-<name> <version>: zusammengestellt aus <projekt>"`, `tag v<version>` (lokal, nicht gepusht). Beim Standardort zusätzlich die Zeile `/@Package/` in der `.gitignore` des Projekts.
8. **Melden:** Ort, Inhalt, Probe für den User: `aibos --install distribution-<name> <leerer-vault> --from <repo>` (in einem leeren Vault, nie im Arbeitsvault); nächster Schritt: veröffentlichen mit Anja (`anja-veroeffentlichen`) oder von Hand. Solange der Tag nicht gepusht ist, darf er bei einer Korrektur neu gesetzt werden.

## Vorlagen

`manifest.yaml` (alle Versionen exakt mit `==`; `kernel:` nur mit Kernel):

```yaml
name: distribution-<name>
version: <version>
type: distribution
description: "<ein Satz>"
license: Apache-2.0
requires:
  aibos: ">=<major>.<minor>,<<major>.<minor+1>"
kernel: "==<kernel>"
depends:
  <paket>: "==<version>"
```

Mit Strenge aus Schritt 3a (ab AIBOS 0.14): `pinning:` nur, wenn der Default *tolerant* ist oder Ausnahmen gelten; eine Ausnahme als Abbildung mit `range` und `pinning`:

```yaml
requires:
  aibos: ">=0.14,<1.0"
kernel: "==<kernel>"
pinning: strict
depends:
  <paket>: "==<version>"
  <paket-in-entwicklung>: {range: "==<version>", pinning: tolerant}
```

`README.md`: Überschrift `# distribution-<name>`, Zweck, Tabelle der Pakete mit Versionen und Kernel, Installieren mit `aibos --install distribution-<name>` (Rechnerteil, Vaultteil, ein Ja), Lizenz.

**Lizenz** nach den Vorgaben des Users; ohne Vorgaben frag. Bei Apache-2.0: `LICENSE` als unveränderte Kopie des Lizenztexts (z. B. aus einem geholten Paket mit Apache-2.0, `@/@!Package/<paket>/LICENSE`) und `NOTICE` mit Paketname und Copyright-Zeile.

Der Skill schreibt nur im Scratchpad und, nach Ja, im Zielordner; er holt nichts, installiert nichts und pusht nichts.
