"""Webcam wählen, wenn mehrere angeschlossen sind (z. B. Laptop mit eingebauter Kamera).

Mit `camera.webcam_index: auto` (Standard) sucht das Programm beim Öffnen der
Webcam alle angeschlossenen Kameras:

- eine Kamera: Sie wird genommen, ohne zu fragen.
- mehrere Kameras: Das Fenster «Kamera wählen» zeigt von jeder ein Vorschaubild
  mit einer Nummer. Mit der Zahlentaste wählt man die Kamera, die auf die
  Scheibe schaut. Die Wahl steht danach in `config/lokal.yaml` (nur auf diesem
  PC, nicht im Repository) und gilt beim nächsten Start ohne Rückfrage.

Im Befehl «kamera» holt die Taste W das Auswahlfenster jederzeit wieder.
Nummern: Kamera 1 im Fenster = webcam_index 0, Kamera 2 = 1 usw.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

import cv2 as cv
import numpy as np

from .camera import open_capture
from .ui import FONT, KEY_ESC, text_box, wait_key, window_closed

WINDOW = "Kamera waehlen"
MAX_CAMERAS = 6         # so viele Nummern werden höchstens ausprobiert
MAX_MISSES = 2          # nach so vielen fehlenden Nummern hintereinander aufhören
PREVIEW_READS = 20      # Bilder lesen, bis eines nicht mehr schwarz ist (Kameras brauchen kurz)
MIN_BRIGHTNESS = 15     # mittlere Helligkeit, ab der ein Bild nicht mehr als schwarz gilt


@dataclass
class FoundCamera:
    index: int                    # Nummer für OpenCV (0 = erste Kamera)
    preview: np.ndarray | None    # ein Bild der Kamera, None wenn sie keines geliefert hat


def _preview(cap) -> np.ndarray | None:
    last = None
    for _ in range(PREVIEW_READS):
        ok, image = cap.read()
        if not ok or image is None:
            continue
        last = image
        if float(image.mean()) >= MIN_BRIGHTNESS:
            break
    return last


def find_webcams(max_cameras: int = MAX_CAMERAS,
                 opener: Callable[[int], object] = open_capture) -> list[FoundCamera]:
    """Probiert die Kameranummern 0, 1, 2 ... durch und holt von jeder ein Vorschaubild."""
    found, misses = [], 0
    for index in range(max_cameras):
        cap = opener(index)
        try:
            if not cap.isOpened():
                misses += 1
                if misses >= MAX_MISSES:
                    break
                continue
            misses = 0
            found.append(FoundCamera(index, _preview(cap)))
        finally:
            cap.release()
    return found


def _letterbox(image: np.ndarray | None, width: int, height: int) -> np.ndarray:
    """Bild ins Feld width x height einpassen, Rest dunkel."""
    tile = np.full((height, width, 3), 25, np.uint8)
    if image is None:
        cv.putText(tile, "kein Bild", (width // 2 - 70, height // 2), FONT, 0.9, (200, 200, 200), 2,
                   cv.LINE_AA)
        return tile
    if image.ndim == 2:
        image = cv.cvtColor(image, cv.COLOR_GRAY2BGR)
    h, w = image.shape[:2]
    scale = min(width / w, height / h)
    nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
    small = cv.resize(image, (nw, nh), interpolation=cv.INTER_AREA)
    x, y = (width - nw) // 2, (height - nh) // 2
    tile[y:y + nh, x:x + nw] = small
    return tile


def preview_grid(cameras: list[FoundCamera], tile_width: int = 480) -> np.ndarray:
    """Alle Vorschaubilder nebeneinander (höchstens 3 pro Zeile), jedes mit seiner Nummer."""
    tile_height = tile_width * 9 // 16
    gap, top = 12, 96
    cols = max(1, min(3, len(cameras)))
    rows = max(1, math.ceil(len(cameras) / cols))
    width = max(cols * tile_width + (cols + 1) * gap, 620)
    height = top + rows * (tile_height + gap) + gap
    canvas = np.full((height, width, 3), 45, np.uint8)
    for i, cam in enumerate(cameras):
        row, col = divmod(i, cols)
        x, y = gap + col * (tile_width + gap), top + row * (tile_height + gap)
        canvas[y:y + tile_height, x:x + tile_width] = _letterbox(cam.preview, tile_width, tile_height)
        center = (x + 38, y + 38)
        cv.circle(canvas, center, 28, (0, 0, 0), -1, cv.LINE_AA)
        cv.circle(canvas, center, 28, (0, 200, 255), 2, cv.LINE_AA)
        label = str(cam.index + 1)
        (tw, th), _ = cv.getTextSize(label, FONT, 1.4, 3)
        cv.putText(canvas, label, (center[0] - tw // 2, center[1] + th // 2), FONT, 1.4, (0, 200, 255),
                   3, cv.LINE_AA)
    last = max((c.index for c in cameras), default=0) + 1
    keys = "Taste 1" if last == 1 else f"Taste 1 bis {last}"
    text_box(canvas, ["Kamera wählen: Welche Kamera schaut auf die Dartscheibe?",
                      f"{keys}: diese Kamera nehmen   q: abbrechen"], origin=(gap, 10), scale=0.7)
    return canvas


def ask_choice(cameras: list[FoundCamera], window: str = WINDOW) -> int | None:
    """Zeigt das Auswahlfenster. Gibt den Index der gewählten Kamera zurück, None = abgebrochen."""
    keys = {ord(str(c.index + 1)): c.index for c in cameras if c.index < 9}
    cv.namedWindow(window)
    cv.imshow(window, preview_grid(cameras))
    try:  # nach vorne holen, damit das Fenster nicht hinter dem Terminal verschwindet
        cv.setWindowProperty(window, cv.WND_PROP_TOPMOST, 1)
    except cv.error:
        pass
    try:
        while True:
            key = wait_key(100)
            if key in keys:
                return keys[key]
            if key in (ord("q"), KEY_ESC) or window_closed(window):
                return None
    finally:
        try:
            cv.destroyWindow(window)
        except cv.error:
            pass


def save_choice(index: int) -> None:
    from .config import save_local

    path = save_local({"camera": {"webcam_index": index}})
    print(f"Kamera {index + 1} gewählt. Gespeichert in {path} (gilt nur auf diesem PC).", flush=True)


def choose_webcam(configured: int | None, force: bool = False, *,
                  finder: Callable[[], list[FoundCamera]] = find_webcams,
                  ask: Callable[[list[FoundCamera]], int | None] = ask_choice,
                  save: Callable[[int], None] = save_choice) -> int | None:
    """Index der Webcam, die benutzt werden soll.

    configured: Wert aus der Konfiguration, None = automatisch.
    force: Auswahlfenster immer zeigen (Taste W im Befehl «kamera»). Abbrechen gibt dann None
    zurück, sonst ist Abbrechen ein Fehler.
    """
    if configured is not None and not force:
        return configured
    print("Suche die angeschlossenen Kameras ...", flush=True)
    cameras = finder()
    if not cameras:
        raise RuntimeError("Keine Webcam gefunden.")
    if len(cameras) == 1 and not force:
        return cameras[0].index
    if len(cameras) > 1:
        print(f"{len(cameras)} Kameras gefunden. Im Fenster «Kamera wählen» die Kamera wählen, "
              "die auf die Scheibe schaut.", flush=True)
    index = ask(cameras)
    if index is None:
        if force:
            return None
        raise RuntimeError("Keine Kamera gewählt.")
    save(index)
    return index
