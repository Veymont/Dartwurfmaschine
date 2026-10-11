"""Feinanpassung des Rasters mit den Farben der Scheibe.

Die KI liefert das Raster aus wenigen Punkten (Startwert). Danach wird es so
verschoben, gedreht und verzerrt, dass die ganze Scheibe möglichst genau zu
einem Farbmodell passt: schwarze und cremefarbene Segmente, rote und grüne
Ringe. Dafür werden alle Bildpunkte der Scheibe verwendet, nicht nur 9.

Verfahren: Die Scheibe wird mit dem Startraster entzerrt. Daneben entsteht
eine Vorlage, wie die Scheibe bei perfektem Raster aussehen müsste. Die
Helligkeit jeder Farbe wird dabei aus dem Bild selbst geschätzt, damit Licht
und Kamera keine Rolle spielen. Das ECC-Verfahren von OpenCV (Enhanced
Correlation Coefficient) sucht die Verzerrung, bei der Bild und Vorlage am
besten übereinstimmen.

Sicherung: Verschiebt sich das Raster dabei unplausibel stark oder findet
das Verfahren keine Lösung, bleibt das Startraster. Schatten der Stege oder
der Dart können das Ergebnis leicht beeinflussen, deshalb wird die Wirkung
immer am Testsatz gemessen.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import cv2 as cv
import numpy as np

from .geometry import BoardRings, apply_homography

SIZE = 600       # Grösse der entzerrten Draufsicht in Pixeln
EXTENT = 1.06    # Draufsicht von -1.06 bis 1.06 (normiert)
MAX_SHIFT = 0.03  # grösste erlaubte Änderung (normiert, ca. 5 mm)


@dataclass
class RefineResult:
    image_to_board: np.ndarray   # verbessertes Raster (oder das Startraster)
    accepted: bool               # wurde die Feinanpassung übernommen?
    shift: float                 # grösste Verschiebung gegenüber dem Start (normiert)
    correlation: float           # Übereinstimmung Bild/Vorlage nach der Anpassung (-1 bis 1)
    reason: str = ""


def _top_transform(size: int = SIZE, extent: float = EXTENT) -> np.ndarray:
    c, s = (size - 1) / 2, (size - 1) / 2 / extent
    return np.array([[s, 0, c], [0, -s, c], [0, 0, 1]], dtype=np.float64)


def class_map(rings: BoardRings, size: int = SIZE, extent: float = EXTENT) -> np.ndarray:
    """Farbklasse jedes Pixels der Draufsicht: 0 schwarz, 1 creme, 2 rot, 3 grün, -1 ausserhalb."""
    c, s = (size - 1) / 2, (size - 1) / 2 / extent
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    x, y = (xx - c) / s, (c - yy) / s
    r = np.hypot(x, y)
    angle = np.degrees(np.arctan2(y, x))
    like_20 = ((((99.0 - angle) % 360.0) // 18.0).astype(np.int32) % 2) == 0
    cls = np.full((size, size), -1, np.int8)
    inside = r <= rings.double_outer
    cls[inside & like_20] = 0
    cls[inside & ~like_20] = 1
    ring = (((r > rings.triple_inner) & (r <= rings.triple_outer))
            | ((r > rings.double_inner) & (r <= rings.double_outer)))
    cls[ring & like_20] = 2
    cls[ring & ~like_20] = 3
    cls[r <= rings.bull_outer] = 3
    cls[r <= rings.bull_inner] = 2
    return cls


def _normalized_top(image: np.ndarray, image_to_board: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Entzerrte Draufsicht in Graustufen, Helligkeit und Kontrast auf der Scheibe normiert."""
    top = cv.warpPerspective(image, _top_transform() @ image_to_board, (SIZE, SIZE), flags=cv.INTER_LINEAR)
    gray = cv.GaussianBlur(cv.cvtColor(top, cv.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.5)
    values = gray[mask > 0]
    return (gray - values.mean()) / max(values.std(), 1e-3)


def board_mask(rings: BoardRings, radius: float = 1.0) -> np.ndarray:
    """Maske der Scheibe bis zum angegebenen Radius in der Draufsicht."""
    c, s = (SIZE - 1) / 2, (SIZE - 1) / 2 / EXTENT
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    return (np.hypot((xx - c) / s, (yy - c) / s) <= radius).astype(np.uint8)


def build_template(samples, rings: BoardRings) -> np.ndarray:
    """Durchschnittsscheibe aus vielen Bildern mit bekanntem Raster (Bild, image_to_board).

    Das echte Aussehen des Boards (Stege, Lochraster, genaue Proportionen) ist
    darin enthalten. Zufällige Ungenauigkeiten der einzelnen Annotationen
    mitteln sich heraus. Ein Dart in einzelnen Bildern fällt kaum ins Gewicht.
    """
    mask = board_mask(rings)
    tops = [_normalized_top(img, h, mask) for img, h in samples]
    return np.median(np.stack(tops), axis=0).astype(np.float32)


def refine_homography(image: np.ndarray, image_to_board: np.ndarray, rings: BoardRings,
                      template: np.ndarray | None = None, iterations: int = 60) -> RefineResult:
    """Verbessert das Raster mit dem ECC-Verfahren (siehe Modulbeschreibung).

    template: Durchschnittsscheibe aus build_template. Ohne Vorlage wird ein
    ideales Farbmodell verwendet, das aber die Stege des Toledo-301 nicht kennt.
    """
    top_t = _top_transform()
    mask = board_mask(rings)
    if template is not None:
        gray = _normalized_top(image, image_to_board, mask)
    else:
        top = cv.warpPerspective(image, top_t @ image_to_board, (SIZE, SIZE), flags=cv.INTER_LINEAR)
        gray = cv.GaussianBlur(cv.cvtColor(top, cv.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.5)
        cls = class_map(rings)
        template = np.zeros_like(gray)
        for k in range(4):
            sel = cls == k
            if sel.sum() < 50:
                return RefineResult(image_to_board, False, 0.0, 0.0, "zu wenig Fläche")
            template[sel] = float(np.median(gray[sel]))  # Helligkeit dieser Farbe im Bild selbst
        template[cls < 0] = float(np.median(gray[cls == 0]))
        template = cv.GaussianBlur(template, (0, 0), 1.5)

    warp = np.eye(3, dtype=np.float32)
    criteria = (cv.TERM_CRITERIA_EPS | cv.TERM_CRITERIA_COUNT, iterations, 1e-6)
    try:
        cc, warp = cv.findTransformECC(template, gray, warp, cv.MOTION_HOMOGRAPHY, criteria, mask, 5)
    except cv.error:
        return RefineResult(image_to_board, False, 0.0, 0.0, "keine Lösung gefunden")

    # input(W x) ≈ template(x): Bildpunkt -> Draufsicht (Start) -> W^-1 -> wahre Draufsicht -> Scheibe
    refined = np.linalg.inv(top_t) @ np.linalg.inv(warp.astype(np.float64)) @ top_t @ image_to_board
    refined /= refined[2, 2]

    a = np.linspace(0, 2 * math.pi, 16, endpoint=False)
    probe = np.vstack([[0.0, 0.0], np.column_stack([np.cos(a), np.sin(a)])])
    img_pts = apply_homography(np.linalg.inv(image_to_board), probe)
    shift = float(np.max(np.linalg.norm(apply_homography(refined, img_pts) - probe, axis=1)))
    if shift > MAX_SHIFT:
        return RefineResult(image_to_board, False, shift, float(cc), "Verschiebung unplausibel gross")
    return RefineResult(refined, True, shift, float(cc))
