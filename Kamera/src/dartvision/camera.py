"""Bildquellen: Webcam, Videodatei, Bildordner oder virtuelle Kamera.

Alle Quellen liefern Frame-Objekte. Das übrige Programm merkt dadurch keinen
Unterschied, woher die Bilder kommen.
"""

from __future__ import annotations

import sys
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Iterator

import cv2 as cv
import numpy as np

from .images import read_image

if TYPE_CHECKING:
    from .config import Config
    from .synthetic import SyntheticTruth

IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".bmp")


@dataclass
class Frame:
    """Ein Kamerabild mit Zusatzinformationen."""

    image: np.ndarray                      # Bild im BGR-Format (OpenCV-Standard)
    timestamp: float                       # Aufnahmezeit (Sekunden seit 1970)
    source: str                            # Herkunft, z. B. Dateiname
    truth: SyntheticTruth | None = None    # richtige Lösung, nur bei der virtuellen Kamera


class FrameSource(ABC):
    """Gemeinsame Schnittstelle aller Bildquellen."""

    @abstractmethod
    def read(self) -> Frame | None:
        """Liefert das nächste Bild oder None, wenn keine Bilder mehr kommen."""

    def close(self) -> None:
        pass

    def __enter__(self) -> FrameSource:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def __iter__(self) -> Iterator[Frame]:
        while (frame := self.read()) is not None:
            yield frame


def open_capture(index: int) -> cv.VideoCapture:
    """Öffnet Webcam Nummer index (0 = erste)."""
    # Unter Windows öffnet DirectShow die meisten Webcams schneller und
    # übernimmt die gewünschte Auflösung zuverlässiger als die Standardschnittstelle.
    backend = cv.CAP_DSHOW if sys.platform == "win32" else cv.CAP_ANY
    return cv.VideoCapture(index, backend)


class WebcamSource(FrameSource):
    """USB-Webcam."""

    def __init__(self, index: int = 0, width: int = 1920, height: int = 1080,
                 autofocus: bool | None = None, focus: int | None = None, exposure: float | None = None):
        self.index = index
        self._cap = open_capture(index)
        if not self._cap.isOpened():
            raise RuntimeError(f"Webcam {index} konnte nicht geöffnet werden.")
        # MJPG: Viele Webcams liefern Full HD nur komprimiert mit voller Bildrate.
        self._cap.set(cv.CAP_PROP_FOURCC, cv.VideoWriter_fourcc(*"MJPG"))
        self._cap.set(cv.CAP_PROP_FRAME_WIDTH, width)
        self._cap.set(cv.CAP_PROP_FRAME_HEIGHT, height)
        # Fester Fokus und feste Belichtung, damit die Kamera nicht ständig nachstellt
        # (None = Einstellung der Kamera nicht ändern).
        if autofocus is not None:
            self._cap.set(cv.CAP_PROP_AUTOFOCUS, 1 if autofocus else 0)
        if focus is not None:
            self._cap.set(cv.CAP_PROP_FOCUS, focus)
        if exposure is not None:
            self._cap.set(cv.CAP_PROP_EXPOSURE, exposure)
        self._name = f"webcam:{index}"

    def settings(self) -> dict[str, float]:
        """Aktuelle Werte, wie sie die Kamera meldet."""
        props = {"breite": cv.CAP_PROP_FRAME_WIDTH, "hoehe": cv.CAP_PROP_FRAME_HEIGHT,
                 "autofokus": cv.CAP_PROP_AUTOFOCUS, "fokus": cv.CAP_PROP_FOCUS,
                 "belichtung": cv.CAP_PROP_EXPOSURE, "bilder_pro_s": cv.CAP_PROP_FPS}
        return {name: self._cap.get(p) for name, p in props.items()}

    def set_focus(self, focus: int) -> None:
        self._cap.set(cv.CAP_PROP_AUTOFOCUS, 0)
        self._cap.set(cv.CAP_PROP_FOCUS, focus)

    def open_settings_dialog(self) -> None:
        """Öffnet den Einstellungsdialog des Kameratreibers (nur unter Windows mit DirectShow)."""
        self._cap.set(cv.CAP_PROP_SETTINGS, 1)

    def read(self) -> Frame | None:
        ok, image = self._cap.read()
        return Frame(image, time.time(), self._name) if ok else None

    def close(self) -> None:
        self._cap.release()


class VideoSource(FrameSource):
    """Videodatei, Bild für Bild."""

    def __init__(self, path: str | Path):
        self._path = Path(path)
        self._cap = cv.VideoCapture(str(self._path))
        if not self._cap.isOpened():
            raise RuntimeError(f"Video konnte nicht geöffnet werden: {self._path}")
        self._index = 0

    def read(self) -> Frame | None:
        ok, image = self._cap.read()
        if not ok:
            return None
        self._index += 1
        return Frame(image, time.time(), f"{self._path.name}#{self._index}")

    def close(self) -> None:
        self._cap.release()


class FolderSource(FrameSource):
    """Alle Bilder eines Ordners, alphabetisch sortiert."""

    def __init__(self, path: str | Path):
        folder = Path(path)
        if not folder.is_dir():
            raise RuntimeError(f"Bildordner nicht gefunden: {folder}")
        self._files = sorted(p for p in folder.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)
        self._pos = 0

    def __len__(self) -> int:
        return len(self._files)

    def read(self) -> Frame | None:
        if self._pos >= len(self._files):
            return None
        path = self._files[self._pos]
        self._pos += 1
        return Frame(read_image(path), path.stat().st_mtime, path.name)


def create_source(config: Config, seed: int | None = None) -> FrameSource:
    """Erzeugt die Bildquelle gemäss Konfiguration."""
    cam = config.camera
    if cam.source == "webcam":
        from .camera_choice import choose_webcam

        def webcam(index: int) -> WebcamSource:
            return WebcamSource(index, cam.width, cam.height, cam.autofocus, cam.focus, cam.exposure)

        index = choose_webcam(cam.webcam_index)
        try:
            return webcam(index)
        except RuntimeError:
            if cam.webcam_index is None:
                raise
            # Die eingestellte Kamera fehlt (z. B. ausgesteckt oder andere Reihenfolge): neu suchen
            print(f"Kamera {index + 1} lässt sich nicht öffnen. Suche die angeschlossenen Kameras ...",
                  flush=True)
            return webcam(choose_webcam(None))
    if cam.source in ("video", "folder") and cam.path is None:
        raise ValueError(f"Für die Bildquelle «{cam.source}» muss camera.path gesetzt sein.")
    if cam.source == "video":
        return VideoSource(cam.path)
    if cam.source == "folder":
        return FolderSource(cam.path)
    from .synthetic import SyntheticSource
    return SyntheticSource(config, seed=seed)
