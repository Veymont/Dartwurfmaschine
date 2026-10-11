# Einrichtung unter Windows

Diese Anleitung richtet das Projekt auf einem Windows-PC ein. Sie gilt für den
Entwicklungs-PC und später für den Maschinen-PC. Auf dem Entwicklungs-PC
wurde sie am 4. Oktober 2026 so durchgeführt.

Befehle werden in **PowerShell** eingegeben: Startmenü öffnen, «PowerShell»
tippen, Enter. Nach dem Installieren eines Programms ein **neues**
PowerShell-Fenster öffnen, damit Windows das Programm findet.

## Überblick

| Was | Wozu | Befehl bzw. Quelle |
|---|---|---|
| Git für Windows | Versionsverwaltung, Repository herunterladen | <https://git-scm.com/download/win> |
| uv | installiert Python und alle Pakete in festgehaltenen Versionen | `winget install --id=astral-sh.uv -e` |
| Python 3.12 | Programmiersprache | `uv python install 3.12` |
| Projektpakete | OpenCV, NumPy usw. | `uv sync` im Ordner `Kamera` |
| NVIDIA-Treiber | nur Entwicklungs-PC, für das Training auf der Grafikkarte | <https://www.nvidia.com/drivers> |
| VS Code (freiwillig) | Code und Bilder bequem anschauen | `winget install --id=Microsoft.VisualStudioCode -e` |
| GitHub CLI `gh` (nur Entwicklungs-PC) | damit liest Claude die Ergebnisse der Tests auf GitHub | `winget install --id=GitHub.cli -e`, danach `gh auth login --web` |

## Schritt für Schritt

### 1. Git

Auf dem Entwicklungs-PC bereits installiert. Sonst von
<https://git-scm.com/download/win> herunterladen und mit den
Standardeinstellungen installieren.

### 2. uv

```powershell
winget install --id=astral-sh.uv -e
```

`winget` ist das Installationsprogramm von Windows 11. Prüfen in einem neuen
PowerShell-Fenster:

```powershell
uv --version
```

### 3. Python

```powershell
uv python install 3.12
```

uv legt Python in den eigenen Benutzerordner. An Windows selbst wird nichts
geändert. (Dieser Schritt ist eigentlich freiwillig, denn `uv sync` würde
Python bei Bedarf selbst holen.)

### 4. Repository herunterladen

```powershell
cd $HOME
git clone https://github.com/Veymont/Dartwurfmaschine.git
cd Dartwurfmaschine\Kamera
```

Der Kamerateil liegt im Ordner `Kamera`, die Steuerung der Maschine im Ordner
`Steuerung`. Alle Befehle dieser Anleitung laufen im Ordner `Kamera`.

Solange das Repository privat ist, fragt Git beim ersten Mal nach der
Anmeldung bei GitHub.

### 5. Pakete installieren

Im Ordner `Kamera`:

```powershell
uv sync
```

uv liest `pyproject.toml` und `uv.lock` und installiert genau die dort
festgehaltenen Versionen in den Ordner `Kamera\.venv`. Wer `.venv`
löscht, entfernt alle Pakete wieder. Ein erneutes `uv sync` stellt sie wieder
her.

### 6. Prüfen

```powershell
uv run python -m pytest
uv run python -m dartvision info
uv run python -m dartvision demo --anzeigen
```

- `pytest` führt die automatischen Tests aus. Am Schluss sollte «passed»
  stehen und kein «failed».
- `info` zeigt die Versionen und die wichtigsten Einstellungen.
- `demo` spielt 10 Würfe mit der virtuellen Kamera durch. Mit `--anzeigen`
  erscheint jedes Kontrollbild in einem Fenster: eine beliebige Taste zeigt
  das nächste Bild, `q` beendet. Die CSV-Datei und die Bilder liegen danach im
  Ordner `sitzungen`.

### 7. Trainingspakete (nur Entwicklungs-PC)

```powershell
uv sync --all-groups
```

Installiert zusätzlich PyTorch mit CUDA, Ultralytics und weitere Pakete für
das Training (ca. 3 GB). **Wichtig:** Auf dem Entwicklungs-PC immer
`uv sync --all-groups` verwenden. Ein einfaches `uv sync` entfernt die
Trainingspakete wieder, weil es genau die Standardpakete herstellt.
(`uv run` entfernt nichts.)

Seit Modell v8 rechnet das Programm auf der Grafikkarte (`backend: torch`).
Dafür braucht auch der PC an der Maschine `uv sync --all-groups` und eine
NVIDIA-Grafikkarte. Fehlt beides, wechselt das Programm von selbst auf den
Prozessor (ca. 0.8 s pro Bild) und meldet das. Ganz ohne Trainingspakete
reicht `uv sync` zusammen mit `--config config/prozessor.yaml`.

### 8. NVIDIA-Treiber (nur Entwicklungs-PC)

Auf dem Entwicklungs-PC ist bereits ein aktueller Treiber installiert
(Version 616.56, RTX 4090). Prüfen:

```powershell
nvidia-smi
```

Das CUDA-Toolkit muss **nicht** separat installiert werden. PyTorch bringt die
nötigen CUDA-Bibliotheken selbst mit. Die Trainingspakete kommen erst mit dem
KI-Teil dazu.

## Besonderheiten auf dem Entwicklungs-PC

**uv wird im eigenen PowerShell-Fenster nicht gefunden.** Direkt nach der
Installation kann es sein, dass neue Fenster den geänderten Suchpfad (PATH)
noch nicht kennen. Abhilfe für das aktuelle Fenster:

```powershell
$env:Path = [Environment]::GetEnvironmentVariable("Path","User") + ";" + [Environment]::GetEnvironmentVariable("Path","Machine")
```

Nach einem Neustart des PCs ist das nicht mehr nötig. Hilft es nicht, uv im
eigenen Fenster noch einmal mit `winget install --id=astral-sh.uv -e`
installieren.

**Smart App Control.** Windows 11 blockiert auf diesem PC unbekannte,
nicht signierte Programme («Eine Anwendungssteuerungsrichtlinie hat diese
Datei blockiert»). Davon betroffen wäre eine Startdatei `dart.exe`, die uv
für jedes Projekt neu erzeugt. Darum wird das Programm immer über Python
gestartet: `uv run python -m dartvision <befehl>`. Das funktioniert auf jedem
PC und erfordert keine Änderung an den Sicherheitseinstellungen.

Am 10. Oktober 2026 blockierte Smart App Control auch das kleine
Startprogramm, das uv in `.venv\Scripts\python.exe` ablegt. Seither habe ich
Smart App Control auf meinem PC ausgeschaltet, uv läuft wieder ganz normal.
Wer Smart App Control eingeschaltet lassen will und auf dieselbe Meldung
stösst, kann das Startprogramm durch das offizielle von Python ersetzen
(Smart App Control erlaubt das eigentliche Python):

```powershell
Rename-Item .venv\Scripts\python.exe python.exe.uv-blockiert
Rename-Item .venv\Scripts\pythonw.exe pythonw.exe.uv-blockiert
Copy-Item C:\Users\mr_st\.uv\python\cpython-3.12-windows-x86_64-none\Lib\venv\scripts\nt\python.exe .venv\Scripts\
Copy-Item C:\Users\mr_st\.uv\python\cpython-3.12-windows-x86_64-none\Lib\venv\scripts\nt\pythonw.exe .venv\Scripts\
```

Die Befehle `uv run python -m dartvision ...` und `uv run python -m pytest`
funktionieren in beiden Fällen.

**Speicherort von Python bei Claude-Sitzungen.** Die Claude-App leitet
Schreibzugriffe auf `AppData` in einen eigenen, versteckten Ordner um. Damit
Python für die Claude-App und für mein normales Terminal am selben Ort
liegt, ist Python unter `C:\Users\mr_st\.uv\python` installiert. Die
Umgebung `.venv` des Projekts verweist dorthin. Für meine eigene Arbeit im
Terminal spielt das keine Rolle. Neue Claude-Sitzungen setzen vor jedem
uv-Befehl:

```powershell
$env:UV_PYTHON_INSTALL_DIR = "C:\Users\mr_st\.uv\python"
$env:UV_CACHE_DIR = "C:\Users\mr_st\.uv\cache"
```

## Protokoll der Installation auf dem Entwicklungs-PC

| Datum | Was | Version | Ort |
|---|---|---|---|
| vorher | Git für Windows | – | – |
| vorher | NVIDIA-Treiber | 616.56 | – |
| 4.10.2026 | uv (über winget) | 0.12.23 | `%LOCALAPPDATA%\Microsoft\WinGet\Packages\astral-sh.uv_…` |
| 4.10.2026 | Python (über uv) | 3.12.15 | `C:\Users\mr_st\.uv\python` |
| 4.10.2026 | Projektpakete (`uv sync`) | siehe `uv.lock` | `.venv` im Projekt |
| 4.10.2026 | Trainingspakete (`uv sync --all-groups`): PyTorch 2.14.1 mit CUDA 13.0, Ultralytics 8.4.173, onnx, pandas | siehe `uv.lock` | `.venv` im Projekt (zusammen ca. 3.5 GB) |
| 4.10.2026 | vortrainierte Gewichte YOLO26n (von Ultralytics beim ersten Training geladen) | – | `modelle\basis\yolo26n.pt` |
| 4.10.2026 | GitHub CLI (über winget), Anmeldung als Veymont | 2.102.0 | `C:\Program Files\GitHub CLI` |
| 10.10.2026 | vortrainierte Gewichte YOLO26x (113 MB, von Ultralytics auf GitHub) für Modell v8 | v8.4.0 | `modelle\basis\yolo26x.pt` |
