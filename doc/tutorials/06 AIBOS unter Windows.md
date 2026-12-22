# AIBOS unter Windows

Dieses Tutorial zeigt in etwa 20 Minuten, wie AIBOS auf einem Rechner mit Windows 11 installiert wird, wie ein Vault gebunden wird und wie Claude Code den Scope eines Projekts lädt. Es gilt ab AIBOS v0.12.0. Alles, was AIBOS tut, sieht unter Windows aus wie auf dem Mac; nur die Einrichtung ist anders.

Jeder Befehl steht für sich in einem Block. Kopiere ihn ganz und füge ihn in **PowerShell** ein. Die Befehle enthalten absichtlich keine Backticks und keine Zeilenumbrüche, weil solche Zeichen beim Weitergeben leicht verloren gehen.

## 1. Was unter Windows geht

AIBOS hat unter Windows zuerst den **Grundumfang** (Spec 04, *Plattformen und Core*): Kontext per Hook, Kernel-Skills, Assistenten, Projekte anlegen und prüfen, Pakete ohne Arbeitspferde holen und ausrollen, AIBOS installieren. Noch nicht unter Windows gehen Workspaces (`aibos --workspace …`), Arbeitspferde, Mods und `aibos --run`; diese Befehle enden mit dem Satz `not available on Windows in AIBOS <version>`.

## 2. Grundausstattung

Du brauchst drei Programme:

| Programm | Woher | Warum |
|---|---|---|
| **Git for Windows** | git-scm.com oder `winget install Git.Git` | Git und **Git Bash**; Claude Code führt Hooks und Befehle unter Windows in Git Bash aus. GitHub Desktop allein genügt nicht |
| **Python 3.11 oder neuer** | python.org oder `winget install Python.Python.3.13` | der Kern von AIBOS; beim Installieren „Add python.exe to PATH“ ankreuzen |
| **Claude Code** | `irm https://claude.ai/install.ps1 \| iex` | der Host |

Prüfe danach in einer **neuen** PowerShell:

```powershell
git --version; python --version; claude --version
```

Findet PowerShell `claude` nicht, trägt der Installer den Ordner nicht immer in den `PATH` ein. Dann einmal:

```powershell
[Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$HOME\.local\bin", "User")
```

und PowerShell neu öffnen.

**Git braucht deinen Namen**, sonst kann AIBOS nichts committen. Unter Windows leitet Git ihn nicht selbst ab:

```powershell
git config --global user.name "Dein Name"
```

```powershell
git config --global user.email "du@example.com"
```

## 3. AIBOS installieren

```powershell
git clone https://github.com/aibex-aibos/aibex-aibos "$HOME\aibex-aibos"
```

```powershell
& "C:\Program Files\Git\bin\bash.exe" "$HOME/aibex-aibos/bin/aibos" --install v0.12.0
```

AIBOS zeigt einen Plan und fragt einmal. Danach liegt der Kern in `~\.aibos\versions\v0.12.0`, der Weiterleiter in `~\.aibos\bin\aibos` (für Hooks und Skills) und daneben `aibos.cmd` (für dich in PowerShell). In `~\.claude\settings.json` stehen drei Hooks mit Pfaden in der Form `C:/Users/<name>/.aibos/bin/aibos`.

Ab jetzt rufst du AIBOS in PowerShell so auf:

```powershell
& "$HOME\.aibos\bin\aibos.cmd" --versions
```

## 4. Einen Vault binden und ein Projekt anlegen

Ein Vault ist ein Ordner, dessen Name mit `§` beginnt:

```powershell
New-Item -ItemType Directory "$HOME\§Demo"
```

```powershell
& "$HOME\.aibos\bin\aibos.cmd" --activate v0.12.0 "$HOME\§Demo"
```

```powershell
& "$HOME\.aibos\bin\aibos.cmd" --init "$HOME\§Demo\P-Probe"
```

```powershell
& "$HOME\.aibos\bin\aibos.cmd" --integrity "$HOME\§Demo\P-Probe"
```

Die letzte Zeile lautet `Result: 1 of 1 project integer`.

## 5. Eine Regel, die Claude befolgt

Lege an der Vault-Root eine Regel an:

```powershell
New-Item -ItemType Directory "$HOME\§Demo\@\@Rule" -Force; [IO.File]::WriteAllText("$HOME\§Demo\@\@Rule\Servus.md", "Jede Antwort beginnt mit 'Servus'.")
```

`[IO.File]::WriteAllText` schreibt UTF-8 ohne unsichtbare Zeichen am Anfang (BOM), so wie alle Dateien von AIBOS; `Set-Content -Encoding utf8` setzt in Windows PowerShell 5 ein BOM.

Dann starte Claude im Projekt und frag etwas:

```powershell
cd "$HOME\§Demo\P-Probe"; claude
```

Die Antwort beginnt mit „Servus“: Der Hook hat den Scope geladen. Mit `/aibos-integrity` prüfst du das Projekt aus dem Chat; Claude fragt dabei nicht nach einer Erlaubnis, weil die Freigabe von AIBOS den Weiterleiter erkennt.

## 6. Ein Paket holen

```powershell
& "$HOME\.aibos\bin\aibos.cmd" --fetch skill-memo --to "$HOME\§Demo\P-Probe"
```

Pakete mit Arbeitspferden (`worker-…`) holt AIBOS unter Windows noch nicht.

## 7. Wenn etwas hakt

| Meldung | Ursache und Abhilfe |
|---|---|
| `the basic kit is missing … python3` | Python fehlt oder ist nur der Platzhalter aus dem Microsoft Store; Python von python.org installieren |
| `Git Bash not found; install Git for Windows` | `aibos.cmd` findet `bash.exe` nicht; Git for Windows installieren |
| `commit failed (… Please tell me who you are …)` | Git kennt deinen Namen nicht; die beiden Befehle aus Abschnitt 2 |
| `not available on Windows in AIBOS …` | der Befehl liegt außerhalb des Grundumfangs (Abschnitt 1) |
