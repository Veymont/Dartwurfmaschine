"""Aufnahme eigener Trainingsbilder mit der Webcam.

Bedienung im Fenster:
  Leertaste  Bild speichern (nach jedem Wurf, wenn der Dart ruhig steckt)
  l          Bild der leeren Scheibe speichern (ohne Dart, auch nützlich fürs Training)
  k          neue Kameraposition (nach dem Umstellen der Kamera drücken)
  f          Spitzenfarbe umschalten (schwarz/weiss), wird zu jedem Bild gespeichert
  q          beenden

Innerhalb einer Sekunde wird nur ein Bild gespeichert, damit eine gedrückt
gehaltene Taste keine Doppel erzeugt.

Die Bilder landen in daten/eigene/<sitzung>/bilder, dazu eine Datei
aufnahmen.csv mit Kameraposition, Zeit und optional der selbst abgelesenen Punktzahl (nicht vom LCD).
Die Kameraposition ist wichtig für das Annotieren: Die Scheibenpunkte werden
nur einmal pro Position angeklickt.
"""

from __future__ import annotations

import csv
import re
import time
from datetime import datetime
from pathlib import Path

import cv2 as cv

from .camera import FrameSource
from .images import write_image
from .ui import KEY_ESC, fit, read_number, text_box, wait_key, window_closed

WINDOW = "Dartvision aufnehmen"
META_FILE = "aufnahmen.csv"
META_COLUMNS = ["bild", "position", "zeit", "dart", "anzeige_board", "spitze"]
COLORS = ("schwarz", "weiss")
MIN_INTERVAL_S = 1.0  # höchstens ein Bild pro Sekunde


def read_meta(folder: Path) -> list[dict[str, str]]:
    path = folder / META_FILE
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def _append_meta(folder: Path, row: dict) -> None:
    """Hängt eine Zeile an. Ältere Protokolle ohne neue Spalten bleiben lesbar."""
    path = folder / META_FILE
    if path.is_file():
        with path.open(encoding="utf-8-sig", newline="") as f:
            columns = next(csv.reader(f, delimiter=";"))
    else:
        columns = META_COLUMNS
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f, delimiter=";").writerow(columns)
    with path.open("a", encoding="utf-8", newline="") as f:
        csv.writer(f, delimiter=";").writerow([row.get(c, "") for c in columns])


def next_number(folder: Path) -> int:
    """Nächste freie Bildnummer (auch wenn Bilder aussortiert wurden)."""
    numbers = [int(m.group(1)) for p in folder.rglob("*.jpg") if (m := re.fullmatch(r"(\d{4})\.jpg", p.name))]
    numbers += [int(r["bild"][:4]) for r in read_meta(folder) if r.get("bild", "")[:4].isdigit()]
    return max(numbers, default=0) + 1


def run_capture(source: FrameSource, folder: Path, ask_display: bool = False,
                color: str = "schwarz") -> int:
    """Nimmt Bilder auf, bis q gedrückt wird. Gibt die Anzahl gespeicherter Bilder zurück."""
    images_dir = folder / "bilder"
    images_dir.mkdir(parents=True, exist_ok=True)
    meta = read_meta(folder)
    position = max((int(r["position"]) for r in meta), default=1)
    count = len(meta)
    saved = 0
    message = ""
    last_save = 0.0
    while True:
        frame = source.read()
        if frame is None:
            print("Kein Bild von der Webcam.")
            break
        view, _ = fit(frame.image)
        text_box(view, [f"Kameraposition {position}   Spitze: {color}   Bilder: {count}",
                        "Leertaste: speichern   l: leere Scheibe   k: neue Kameraposition   "
                        "f: Spitzenfarbe   q: beenden",
                        message])
        cv.imshow(WINDOW, view)
        key = wait_key(1)
        if key in (ord("q"), KEY_ESC) or window_closed(WINDOW):
            break
        if key == ord("k"):
            position += 1
            message = f"Neue Kameraposition {position}."
        elif key == ord("f"):
            color = COLORS[(COLORS.index(color) + 1) % len(COLORS)]
            message = f"Spitzenfarbe jetzt: {color}"
        elif key in (ord(" "), ord("l")) and time.time() - last_save >= MIN_INTERVAL_S:
            with_dart = key == ord(" ")
            display = None
            if ask_display and with_dart:
                display = read_number(WINDOW, view, "Getroffene Punktzahl (selbst abgelesen)?")
            name = f"{next_number(folder):04d}.jpg"
            write_image(images_dir / name, frame.image, jpeg_quality=95)
            _append_meta(folder, {"bild": name, "position": position,
                                  "zeit": datetime.now().isoformat(timespec="seconds"),
                                  "dart": "ja" if with_dart else "nein",
                                  "anzeige_board": "" if display is None else display,
                                  "spitze": color if with_dart else ""})
            saved += 1
            count += 1
            last_save = time.time()
            message = f"Gespeichert: {name}" + (f" ({color})" if with_dart else " (leere Scheibe)")
    cv.destroyAllWindows()
    return saved
