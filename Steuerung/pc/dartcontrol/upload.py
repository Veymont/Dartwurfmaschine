"""Den Arduino-Sketch aus dem Repository auf den Arduino laden, ohne die Arduino-IDE zu öffnen.

Benutzt arduino-cli, das offizielle Kommandozeilen-Programm von Arduino. Es ist
in der Arduino-IDE 2 schon enthalten, zusammen mit dem Board-Paket für den
UNO R4 und den Bibliotheken (AccelStepper im Sketchbook, Servo bei den
mitgelieferten Bibliotheken). Deshalb muss nichts zusätzlich installiert werden.

Ablauf: arduino-cli suchen → Port suchen → Sicherheitsfrage (Netzteil aus,
Feder entspannt, weil der Servo beim Hochladen kurz ohne Signal ist) →
kompilieren und hochladen → kurz verbinden und prüfen, ob der Sketch läuft.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from .config import SKETCH

FQBN = "arduino:renesas_uno:minima"      # Arduino UNO R4 Minima


def _local_appdata() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")


def find_arduino_cli() -> Path | None:
    """arduino-cli: zuerst im PATH, sonst das der Arduino-IDE 2."""
    found = shutil.which("arduino-cli")
    if found:
        return Path(found)
    inside_ide = Path("resources") / "app" / "lib" / "backend" / "resources" / "arduino-cli.exe"
    for ide in (_local_appdata() / "Programs" / "Arduino IDE", Path("C:/Program Files/Arduino IDE")):
        if (ide / inside_ide).is_file():
            return ide / inside_ide
    return None


def ide_settings() -> tuple[Path | None, Path | None]:
    """Einstellungsdatei der IDE und Ordner der mitgelieferten Bibliotheken (z. B. Servo), falls vorhanden.

    So findet arduino-cli genau die Pakete und Bibliotheken, die auch die IDE benutzt.
    """
    config = Path.home() / ".arduinoIDE" / "arduino-cli.yaml"
    builtin = _local_appdata() / "Arduino15" / "libraries"
    return (config if config.is_file() else None), (builtin if builtin.is_dir() else None)


def upload_command(cli: Path, port: str, config: Path | None, sketch_dir: Path = SKETCH.parent,
                   upload: bool = True) -> list[str]:
    """Befehl für arduino-cli: kompilieren und (mit upload=True) auf `port` hochladen."""
    cmd = [str(cli)]
    if config is not None:
        cmd += ["--config-file", str(config)]
    cmd += ["compile", "--fqbn", FQBN]
    if upload:
        cmd += ["--upload", "--port", port]
    cmd.append(str(sketch_dir))
    return cmd


def environment(builtin_libraries: Path | None) -> dict[str, str]:
    env = dict(os.environ)
    if builtin_libraries is not None:
        env["ARDUINO_DIRECTORIES_BUILTIN_LIBRARIES"] = str(builtin_libraries)
    return env
