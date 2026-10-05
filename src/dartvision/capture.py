"""Aufnahme eigener Trainingsbilder mit der Webcam.

Bedienung im Fenster:
  Leertaste  Bild speichern (nach jedem Wurf, wenn der Dart ruhig steckt)
  l          Bild der leeren Scheibe speichern (ohne Dart, auch nützlich fürs Training)
  k          neue Kameraposition (nach dem Umstellen der Kamera drücken)
  q          beenden

Die Bilder landen in daten/eigene/<sitzung>/bilder, dazu eine Datei
aufnahmen.csv mit Kameraposition, Zeit und optional der Board-Anzeige.
Die Kameraposition ist wichtig für das Annotieren: Die Scheibenpunkte werden
nur einmal pro Position angeklickt.
"""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

import cv2 as cv

from .camera import FrameSource
from .images import write_image
from .ui import KEY_ESC, fit, read_number, text_box, wait_key, window_closed

WINDOW = "Dartvision aufnehmen"
META_FILE = "aufnahmen.csv"
META_COLUMNS = ["bild", "position", "zeit", "dart", "anzeige_board"]


def read_meta(folder: Path) -> list[dict[str, str]]:
    path = folder / META_FILE
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def _append_meta(folder: Path, row: list) -> None:
    path = folder / META_FILE
    new = not path.is_file()
    with path.open("a", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        if new:
            writer.writerow(META_COLUMNS)
        writer.writerow(row)


def run_capture(source: FrameSource, folder: Path, ask_display: bool = False) -> int:
    """Nimmt Bilder auf, bis q gedrückt wird. Gibt die Anzahl gespeicherter Bilder zurück."""
    images_dir = folder / "bilder"
    images_dir.mkdir(parents=True, exist_ok=True)
    meta = read_meta(folder)
    number = len(meta)
    position = max((int(r["position"]) for r in meta), default=1)
    saved = 0
    message = ""
    while True:
        frame = source.read()
        if frame is None:
            print("Kein Bild von der Webcam.")
            break
        view, _ = fit(frame.image)
        text_box(view, [f"Kameraposition {position}   Bilder: {number}",
                        "Leertaste: speichern   l: leere Scheibe   k: neue Kameraposition   q: beenden",
                        message])
        cv.imshow(WINDOW, view)
        key = wait_key(1)
        if key in (ord("q"), KEY_ESC) or window_closed(WINDOW):
            break
        if key == ord("k"):
            position += 1
            message = f"Neue Kameraposition {position}."
        elif key in (ord(" "), ord("l")):
            with_dart = key == ord(" ")
            display = None
            if ask_display and with_dart:
                display = read_number(WINDOW, view, "Punktzahl der Board-Anzeige?")
            number += 1
            name = f"{number:04d}.jpg"
            write_image(images_dir / name, frame.image, jpeg_quality=95)
            _append_meta(folder, [name, position, datetime.now().isoformat(timespec="seconds"),
                                  "ja" if with_dart else "nein", "" if display is None else display])
            saved += 1
            message = f"Gespeichert: {name}" + ("" if with_dart else " (leere Scheibe)")
    cv.destroyAllWindows()
    return saved
