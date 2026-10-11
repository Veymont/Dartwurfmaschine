"""Farbprüfung: eine Zweitmeinung zur KI, ganz ohne KI.

Die Farben einer Dartscheibe folgen festen Regeln:
- Segmente wie die 20 (jedes zweite, beginnend bei der 20) haben schwarze
  Single-Felder und rote Doppel- und Triple-Felder.
- Die anderen Segmente (wie die 1) haben cremefarbene Single-Felder und grüne
  Doppel- und Triple-Felder.
- Single-Bull ist grün, Bull rot.

Daraus ergeben sich zwei Prüfungen:

1. Rasterprüfung: Mit der Homographie wird die Scheibe entzerrt. An 80
   Stellen (20 Segmente × 4 Ringe) wird verglichen, ob die Farbe im Bild zur
   erwarteten Farbe passt. Ein falsch erkanntes Raster fällt sofort auf.
2. Feldprüfung: Am Treffer wird die Farbe des getroffenen Feldes bestimmt,
   und zwar etwas neben der Einstichstelle, weil der Dart sie verdeckt. Passt
   sie nicht zum berechneten Feld, gibt es einen Hinweis.

Die Farben werden im HSV-Farbraum unterschieden (Farbton, Sättigung,
Helligkeit). Das ist robuster gegen Lichtänderungen als RGB.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import cv2 as cv
import numpy as np

from .geometry import SEGMENTS, BoardRings, Field, segment_center_angle

TOP_SIZE = 500     # Grösse der entzerrten Draufsicht in Pixeln
TOP_EXTENT = 1.1   # die Draufsicht zeigt normierte Koordinaten von -1.1 bis 1.1

RED, GREEN, BLACK, CREAM, UNKNOWN = "rot", "gruen", "schwarz", "creme", "?"


def _to_top(size: int = TOP_SIZE, extent: float = TOP_EXTENT) -> np.ndarray:
    c, s = (size - 1) / 2, (size - 1) / 2 / extent
    return np.array([[s, 0, c], [0, -s, c], [0, 0, 1]], dtype=np.float64)


def rectify(image: np.ndarray, image_to_board: np.ndarray, size: int = TOP_SIZE) -> np.ndarray:
    """Entzerrte Draufsicht der Scheibe (20 oben)."""
    return cv.warpPerspective(image, _to_top(size) @ image_to_board, (size, size), flags=cv.INTER_LINEAR)


def classify(bgr_patch: np.ndarray) -> str:
    """Ordnet einen kleinen Bildausschnitt einer der vier Scheibenfarben zu."""
    hsv = cv.cvtColor(bgr_patch.reshape(-1, 1, 3).astype(np.uint8), cv.COLOR_BGR2HSV).reshape(-1, 3)
    h, s, v = hsv[:, 0].astype(int), hsv[:, 1].astype(int), hsv[:, 2].astype(int)
    # Zuerst Farbton und Sättigung, erst dann die Helligkeit: Auf der Webcam ist
    # das Grün sehr dunkel (Helligkeit 40-60), echtes Schwarz aber noch dunkler (ca. 10).
    red = (s > 80) & (v > 50) & ((h <= 10) | (h >= 165))
    green = (s > 60) & (v > 20) & (h >= 70) & (h <= 100)
    colored = red | green
    votes = {
        RED: int(np.sum(red)),
        GREEN: int(np.sum(green)),
        CREAM: int(np.sum(~colored & (v > 120) & (s < 120) & (h >= 5) & (h <= 35))),
        BLACK: int(np.sum(~colored & (v < 60))),
    }
    best = max(votes, key=votes.get)
    return best if votes[best] >= 0.35 * len(h) else UNKNOWN


def expected_color(segment: int, ring: str) -> str:
    """Erwartete Farbe für ein Segment und einen Ring ('single', 'double', 'triple')."""
    like_20 = SEGMENTS.index(segment) % 2 == 0
    if ring == "single":
        return BLACK if like_20 else CREAM
    return RED if like_20 else GREEN


def _patch(top: np.ndarray, x: float, y: float, half: int = 3) -> np.ndarray:
    m = _to_top(top.shape[0])
    u, v = m[0, 0] * x + m[0, 2], m[1, 1] * y + m[1, 2]
    u, v = int(round(u)), int(round(v))
    return top[max(0, v - half):v + half + 1, max(0, u - half):u + half + 1]


@dataclass
class GridCheck:
    matches: int
    total: int

    @property
    def fraction(self) -> float:
        return self.matches / max(1, self.total)


def check_grid(image: np.ndarray, image_to_board: np.ndarray, rings: BoardRings) -> GridCheck:
    """Rasterprüfung: Anteil der 80 Stichproben, deren Farbe zum Raster passt."""
    top = rectify(image, image_to_board)
    radii = {
        "double": (rings.double_inner + rings.double_outer) / 2,
        "triple": (rings.triple_inner + rings.triple_outer) / 2,
        "single_aussen": (rings.triple_outer + rings.double_inner) / 2,
        "single_innen": (rings.bull_outer + rings.triple_inner) / 2,
    }
    matches = total = 0
    for seg in SEGMENTS:
        a = math.radians(segment_center_angle(seg))
        for name, r in radii.items():
            ring = "single" if name.startswith("single") else name
            color = classify(_patch(top, r * math.cos(a), r * math.sin(a)))
            if color == UNKNOWN:
                continue  # z. B. vom Dart verdeckt
            total += 1
            matches += color == expected_color(seg, ring)
    return GridCheck(matches, total)


@dataclass
class FieldCheck:
    verdict: str          # "passt", "passt nicht" oder "unsicher"
    seen: str             # beobachtete Farbe neben dem Treffer
    expected: str         # erwartete Farbe für das berechnete Feld


def field_color(field: Field) -> tuple[str, str] | None:
    """Erwartete Farbe und Ringart des Feldes, None bei daneben."""
    if field.name == "DB":
        return RED, "bull"
    if field.name == "SB":
        return GREEN, "bull"
    if field.segment is None:
        return None
    ring = {1: "single", 2: "double", 3: "triple"}[field.multiplier]
    return expected_color(field.segment, ring), ring


def check_field(image: np.ndarray, image_to_board: np.ndarray, tip_board: tuple[float, float],
                field: Field, boundary_distance: float, min_distance: float = 0.012) -> FieldCheck:
    """Feldprüfung: Farbe neben der Einstichstelle mit dem berechneten Feld vergleichen.

    Gemessen wird auf einem kleinen Kreis um den Treffer, der ganz im selben Feld
    liegt. Der Dart verdeckt einen Teil davon, deshalb zählt die Mehrheit.
    Liegt der Treffer sehr nahe an einer Feldgrenze, ist das Ergebnis «unsicher».
    """
    exp = field_color(field)
    if exp is None:
        return FieldCheck("unsicher", UNKNOWN, UNKNOWN)
    expected, _ = exp
    if boundary_distance < min_distance:
        return FieldCheck("unsicher", UNKNOWN, expected)
    top = rectify(image, image_to_board)
    radius = min(0.8 * boundary_distance, 0.03)
    votes: dict[str, int] = {}
    x, y = tip_board
    n = 16
    for k in range(n):
        a = 2 * math.pi * k / n
        c = classify(_patch(top, x + radius * math.cos(a), y + radius * math.sin(a), half=1))
        if c != UNKNOWN:
            votes[c] = votes.get(c, 0) + 1
    # «Schwarz» direkt neben dem Treffer ist unzuverlässig: Es kann auch der
    # dunkle Dartschaft oder sein Schatten sein. Entscheidend sind die Farben.
    colors = {c: k for c, k in votes.items() if c != BLACK}
    best_color = max(colors, key=colors.get) if colors else UNKNOWN
    if expected != BLACK:
        if colors.get(expected, 0) >= 3 and colors[expected] >= max(colors.values()):
            return FieldCheck("passt", expected, expected)
        if best_color != UNKNOWN and colors[best_color] >= 3:
            return FieldCheck("passt nicht", best_color, expected)
        return FieldCheck("unsicher", best_color if colors else BLACK, expected)
    # Erwartet schwarz: Ein deutlicher Farbanteil spricht dagegen.
    if best_color != UNKNOWN and colors[best_color] >= 0.4 * n:
        return FieldCheck("passt nicht", best_color, expected)
    if votes.get(BLACK, 0) >= 0.4 * n:
        return FieldCheck("passt", BLACK, expected)
    return FieldCheck("unsicher", best_color, expected)
