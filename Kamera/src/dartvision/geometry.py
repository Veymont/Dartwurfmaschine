"""Geometrie der Dartscheibe: Koordinaten, Referenzpunkte, Felder und Homographie.

Normierte Scheibenkoordinaten (das zentrale Koordinatensystem des Projekts):

- Ursprung (0, 0) = Bullmitte
- Radius 1 = Aussenkante des Doppelrings
- x nach rechts, y nach oben, die 20 liegt oben (Sicht von vorne auf die Scheibe)

Winkel werden mathematisch gemessen: 0° zeigt nach rechts (Richtung 6),
positive Winkel drehen gegen den Uhrzeigersinn. Die Segmentmitte der 20 liegt
also bei 90°.

Umrechnung in Millimeter: mm = normierter Wert × Radius der
Doppelring-Aussenkante in mm (Wert aus der Konfigurationsdatei).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Mapping

import cv2 as cv
import numpy as np

# Reihenfolge der Segmente im Uhrzeigersinn, beginnend oben bei der 20.
SEGMENTS: tuple[int, ...] = (20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5)
SEGMENT_WIDTH_DEG = 18.0

# Winkel der 8 Randpunkte. Alle liegen auf der Aussenkante des Doppelrings
# (Radius 1) genau auf einer Segmentgrenze. cal_1 bis cal_4 entsprechen in Lage und
# Reihenfolge den Punkten von DeepDarts (geprüft in dataset/annotate.py, Funktion
# transform), cal_5 bis cal_8 sind zusätzliche Punkte.
REFERENCE_ANGLES_DEG: dict[str, float] = {
    "cal_1": 99.0,    # Grenze 5/20 (oben)
    "cal_2": -81.0,   # Grenze 17/3 (unten)
    "cal_3": -171.0,  # Grenze 8/11 (links)
    "cal_4": 9.0,     # Grenze 13/6 (rechts)
    "cal_5": 45.0,    # Grenze 18/4
    "cal_6": -45.0,   # Grenze 15/2
    "cal_7": -135.0,  # Grenze 7/16
    "cal_8": 135.0,   # Grenze 9/12
}

# Lage aller 9 Referenzpunkte in normierten Scheibenkoordinaten.
REFERENCE_POINTS: dict[str, tuple[float, float]] = {
    name: (math.cos(math.radians(a)), math.sin(math.radians(a)))
    for name, a in REFERENCE_ANGLES_DEG.items()
}
REFERENCE_POINTS["bull"] = (0.0, 0.0)

# Klassen des Erkennungsmodells. Die Reihenfolge legt die Klassennummern im
# YOLO-Datensatz fest und darf deshalb nicht mehr geändert werden.
CLASS_NAMES: tuple[str, ...] = tuple(REFERENCE_POINTS) + ("tip",)


@dataclass(frozen=True)
class BoardRings:
    """Radien der Ringe in normierten Einheiten (Doppelring-Aussenkante = 1)."""

    bull_inner: float      # Bull (50 Punkte), Aussenkante
    bull_outer: float      # Single-Bull (25 Punkte), Aussenkante
    triple_inner: float
    triple_outer: float
    double_inner: float
    double_outer: float = 1.0

    @classmethod
    def from_diameters_mm(cls, diameters: Mapping[str, float]) -> BoardRings:
        """Erzeugt die Ringradien aus gemessenen Durchmessern in mm."""
        d_out = float(diameters["double_outer"])
        rings = cls(
            bull_inner=diameters["bull_inner"] / d_out,
            bull_outer=diameters["bull_outer"] / d_out,
            triple_inner=diameters["triple_inner"] / d_out,
            triple_outer=diameters["triple_outer"] / d_out,
            double_inner=diameters["double_inner"] / d_out,
        )
        rings.validate()
        return rings

    def boundaries(self) -> tuple[float, ...]:
        """Alle Ringradien von innen nach aussen."""
        return (self.bull_inner, self.bull_outer, self.triple_inner,
                self.triple_outer, self.double_inner, self.double_outer)

    def validate(self) -> None:
        b = self.boundaries()
        if not all(0 < lo < hi for lo, hi in zip(b, b[1:])) or b[-1] != 1.0:
            raise ValueError(
                "Die Ringdurchmesser müssen von innen nach aussen grösser werden: "
                "bull_inner < bull_outer < triple_inner < triple_outer < "
                "double_inner < double_outer."
            )


# Masse einer Standard-Steeldartscheibe (Durchmesser in mm). Sie dienen nur als
# Platzhalter, bis die Masse des Toledo-301 nachgemessen sind.
STANDARD_DIAMETERS_MM: dict[str, float] = {
    "bull_inner": 12.7,
    "bull_outer": 31.8,
    "triple_inner": 198.0,
    "triple_outer": 214.0,
    "double_inner": 324.0,
    "double_outer": 340.0,
}
STANDARD_RINGS = BoardRings.from_diameters_mm(STANDARD_DIAMETERS_MM)


@dataclass(frozen=True)
class Field:
    """Ein Feld der Dartscheibe, z. B. T20."""

    name: str              # "S20", "D20", "T20", "SB", "DB" oder "MISS"
    score: int             # Punktzahl, z. B. 60 für T20
    multiplier: int        # 1, 2, 3 (Bull: 1 bzw. 2, daneben: 0)
    segment: int | None    # Zahl des Segments, bei Bull und daneben None


def polar(x: float, y: float) -> tuple[float, float]:
    """Radius (normiert) und Winkel in Grad (-180 bis 180) eines Punktes."""
    return math.hypot(x, y), math.degrees(math.atan2(y, x))


def segment_index_at_angle(angle_deg: float) -> int:
    """Position des Segments in SEGMENTS (0 = 20, 1 = 1, ...) für einen Winkel."""
    return int(((90.0 + SEGMENT_WIDTH_DEG / 2 - angle_deg) % 360.0) // SEGMENT_WIDTH_DEG)


def segment_center_angle(segment: int) -> float:
    """Winkel der Segmentmitte in Grad."""
    return 90.0 - SEGMENT_WIDTH_DEG * SEGMENTS.index(segment)


def score_field(x: float, y: float, rings: BoardRings = STANDARD_RINGS,
                bull_outer_score: int = 25) -> Field:
    """Bestimmt das getroffene Feld für einen Punkt in normierten Koordinaten.

    bull_outer_score: Punktzahl des äusseren Bulls. Bei Steeldart 25, manche
    Softdart-Boards zählen auch hier 50.
    """
    r, angle = polar(x, y)
    if r <= rings.bull_inner:
        return Field("DB", 50, 2, None)
    if r <= rings.bull_outer:
        return Field("SB", bull_outer_score, 1, None)
    if r > rings.double_outer:
        return Field("MISS", 0, 0, None)
    segment = SEGMENTS[segment_index_at_angle(angle)]
    if rings.triple_inner < r <= rings.triple_outer:
        return Field(f"T{segment}", 3 * segment, 3, segment)
    if r > rings.double_inner:
        return Field(f"D{segment}", 2 * segment, 2, segment)
    return Field(f"S{segment}", segment, 1, segment)


def fields_for_score(score: int, bull_outer_score: int = 25) -> list[str]:
    """Alle Felder, die eine bestimmte Punktzahl ergeben, z. B. 18 -> S18, D9, T6."""
    fields = []
    if score == 0:
        return ["MISS"]
    if 1 <= score <= 20:
        fields.append(f"S{score}")
    if score % 2 == 0 and 1 <= score // 2 <= 20:
        fields.append(f"D{score // 2}")
    if score % 3 == 0 and 1 <= score // 3 <= 20:
        fields.append(f"T{score // 3}")
    if score == bull_outer_score:
        fields.append("SB")
    if score == 50:
        fields.append("DB")
    return fields


def boundary_distance(x: float, y: float, rings: BoardRings = STANDARD_RINGS) -> float:
    """Abstand (normiert) zur nächsten Feldgrenze, also zu einem Ring oder einer Segmentlinie.

    Nahe an einer Grenze kann schon ein kleiner Messfehler ein anderes Feld
    ergeben. Der Wert hilft, Abweichungen zur Anzeige des Boards einzuordnen.
    """
    r, angle = polar(x, y)
    radial = min(abs(r - b) for b in rings.boundaries())
    if r <= rings.bull_outer or r > rings.double_outer:
        return radial
    local = (90.0 + SEGMENT_WIDTH_DEG / 2 - angle) % SEGMENT_WIDTH_DEG
    delta = math.radians(min(local, SEGMENT_WIDTH_DEG - local))
    return min(radial, r * math.sin(delta))


_FIELD_PATTERN = re.compile(r"^([SDT])(\d{1,2})$")


def field_center(name: str, rings: BoardRings = STANDARD_RINGS) -> tuple[float, float]:
    """Mittelpunkt eines Feldes in normierten Koordinaten, z. B. für ein Ziel.

    Erlaubt sind "BULL" oder "DB" (Bullmitte), "SB" (Single-Bull, Richtung 20)
    sowie S, D oder T mit einer Segmentzahl, z. B. "T20". Bei "S20" wird das
    grosse äussere Single-Feld zwischen Triple- und Doppelring verwendet.
    """
    key = name.strip().upper()
    if key in ("BULL", "DB"):
        return (0.0, 0.0)
    if key == "SB":
        r = (rings.bull_inner + rings.bull_outer) / 2
        return (0.0, r)
    match = _FIELD_PATTERN.match(key)
    if not match or int(match.group(2)) not in SEGMENTS:
        raise ValueError(
            f"Unbekanntes Feld «{name}». Erlaubt sind z. B. BULL, SB, S20, D16, T20."
        )
    kind, segment = match.group(1), int(match.group(2))
    r = {
        "S": (rings.triple_outer + rings.double_inner) / 2,
        "D": (rings.double_inner + rings.double_outer) / 2,
        "T": (rings.triple_inner + rings.triple_outer) / 2,
    }[kind]
    a = math.radians(segment_center_angle(segment))
    return (r * math.cos(a), r * math.sin(a))


# --------------------------------------------------------------------------
# Homographie: Umrechnung Bildpixel -> Scheibenebene
# --------------------------------------------------------------------------


@dataclass
class HomographyResult:
    """Ergebnis der Scheibenerkennung als Homographie."""

    image_to_board: np.ndarray  # 3x3-Matrix: Bildpixel -> normierte Scheibenkoordinaten
    inliers: list[str]          # Referenzpunkte, die zur Lösung passen
    outliers: list[str]         # Referenzpunkte, die verworfen wurden
    rms_error: float            # mittlerer Restfehler der Inlier (normiert)

    @property
    def board_to_image(self) -> np.ndarray:
        return np.linalg.inv(self.image_to_board)


_SHIFT_POINTS = np.array([(r * math.cos(a), r * math.sin(a)) for r in (0.0, 0.5, 1.0)
                          for a in np.linspace(0, 2 * math.pi, 1 if r == 0 else 12, endpoint=False)])


def raster_shift(image_to_board_a: np.ndarray, image_to_board_b: np.ndarray) -> float:
    """Wie weit liegen zwei erkannte Raster auseinander? (normiert, Mittel über die Scheibe)

    Punkte der Scheibe werden mit Raster b ins Bild gerechnet und mit Raster a
    zurück. Bei gleicher Kameraposition und richtiger Erkennung kommen sie fast
    an derselben Stelle heraus. Der mittlere Abstand zeigt, ob sich Kamera oder
    Scheibe bewegt haben oder ein Raster falsch erkannt wurde.
    """
    image = apply_homography(np.linalg.inv(image_to_board_b), _SHIFT_POINTS)
    back = apply_homography(image_to_board_a, image)
    return float(np.linalg.norm(back - _SHIFT_POINTS, axis=1).mean())


def apply_homography(h: np.ndarray, points) -> np.ndarray:
    """Wendet eine Homographie auf Punkte an (Form N×2) und gibt N×2 zurück."""
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 1, 2)
    return cv.perspectiveTransform(pts, np.asarray(h, dtype=np.float64)).reshape(-1, 2)


def estimate_homography(image_points: Mapping[str, tuple[float, float]],
                        ransac_threshold: float = 0.02,
                        min_points: int = 4) -> HomographyResult | None:
    """Berechnet die Homographie aus erkannten Referenzpunkten.

    image_points: Name des Referenzpunkts (z. B. "cal_1") -> Bildposition in Pixeln.
    ransac_threshold: erlaubter Restfehler eines Punktes in normierten Einheiten.
        Punkte mit grösserem Fehler gelten als Fehlerkennung und werden verworfen
        (RANSAC). 0.02 entspricht bei 170 mm Radius etwa 3.4 mm.
    min_points: mindestens nötige Anzahl Punkte (mathematisch mindestens 4).

    Gibt None zurück, wenn zu wenige brauchbare Punkte vorhanden sind.
    """
    names = [n for n in image_points if n in REFERENCE_POINTS]
    if len(names) < max(4, min_points):
        return None
    src = np.array([image_points[n] for n in names], dtype=np.float64)
    dst = np.array([REFERENCE_POINTS[n] for n in names], dtype=np.float64)

    if len(names) == 4:
        # Genau 4 Punkte bestimmen die Homographie eindeutig, RANSAC ist hier sinnlos.
        h, _ = cv.findHomography(src, dst, 0)
        mask = np.ones(4, dtype=bool)
    else:
        h, mask = cv.findHomography(src, dst, cv.RANSAC, ransac_threshold)
        mask = None if mask is None else mask.ravel().astype(bool)
    if h is None or mask is None or mask.sum() < max(4, min_points):
        return None
    if not np.all(np.isfinite(h)) or abs(np.linalg.det(h)) < 1e-12:
        return None  # entartete Lösung, z. B. alle Punkte auf einer Linie

    residuals = np.linalg.norm(apply_homography(h, src) - dst, axis=1)
    rms = float(np.sqrt(np.mean(residuals[mask] ** 2)))
    return HomographyResult(
        image_to_board=h,
        inliers=[n for n, m in zip(names, mask) if m],
        outliers=[n for n, m in zip(names, mask) if not m],
        rms_error=rms,
    )
