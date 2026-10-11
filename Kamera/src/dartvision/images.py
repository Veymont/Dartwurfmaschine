"""Bilddateien lesen und schreiben.

cv.imread und cv.imwrite scheitern unter Windows an Pfaden mit Umlauten.
Deshalb wird hier über einen Speicherpuffer gelesen und geschrieben.
"""

from __future__ import annotations

from pathlib import Path

import cv2 as cv
import numpy as np


def read_image(path: str | Path) -> np.ndarray:
    data = np.fromfile(str(path), dtype=np.uint8)
    image = cv.imdecode(data, cv.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Bild konnte nicht gelesen werden: {path}")
    return image


def write_image(path: str | Path, image: np.ndarray, jpeg_quality: int = 92) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    params = [cv.IMWRITE_JPEG_QUALITY, jpeg_quality] if path.suffix.lower() in (".jpg", ".jpeg") else []
    ok, buffer = cv.imencode(path.suffix, image, params)
    if not ok:
        raise ValueError(f"Bild konnte nicht gespeichert werden: {path}")
    buffer.tofile(str(path))
