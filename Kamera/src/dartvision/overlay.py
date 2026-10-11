"""Kontrollbilder: Sichtkontrolle, ob die Erkennung stimmt.

Links: Kamerabild mit dem berechneten Scheibenraster (Ringe und
Segmentlinien). Liegen die gelben Linien auf der echten Scheibe, stimmt die
Scheibenerkennung.

Rechts: entzerrte Draufsicht. Das Kamerabild wird mit der Homographie so
umgerechnet, als stünde die Kamera genau vor der Scheibe. Eingezeichnet sind
Ziel, Referenzwurf, frühere Treffer, der aktuelle Treffer und der
Abweichungspfeil vom Ziel zum Treffer.

Unten: die wichtigsten Zahlen des Wurfs.

OpenCV kann in Bilder nur ASCII-Text schreiben, deshalb stehen dort Umlaute
als ae, oe, ue.
"""

from __future__ import annotations

import math
from typing import Sequence

import cv2 as cv
import numpy as np

from .config import Config
from .geometry import SEGMENTS, BoardRings, apply_homography, polar, segment_center_angle
from .measure import Measurement
from .probability import format_probabilities
from .session import ThrowRecord

TOP_SIZE = 720       # Grösse der Draufsicht in Pixeln
TOP_EXTENT = 1.35    # die Draufsicht zeigt normierte Koordinaten von -1.35 bis 1.35

GRID = (0, 230, 255)       # gelb
INLIER = (80, 220, 80)     # grün
OUTLIER = (60, 60, 255)    # rot
TIP = (255, 0, 255)        # magenta
TARGET = (255, 170, 0)     # blau
REFERENCE = (255, 255, 255)
HISTORY = (170, 170, 170)
ARROW = (0, 140, 255)      # orange

FONT = cv.FONT_HERSHEY_SIMPLEX
_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue",
                          "«": '"', "»": '"', "°": " Grad", "–": "-", "→": "->"})


def ascii_text(text: str) -> str:
    return text.translate(_UMLAUTS).encode("ascii", "replace").decode("ascii")


def _p(pt) -> tuple[int, int]:
    """Punkt für die OpenCV-Zeichenfunktionen mit 4 Bit Nachkommastellen (shift=4)."""
    return (int(round(pt[0] * 16)), int(round(pt[1] * 16)))


def _circle_points(radius: float, n: int = 180) -> np.ndarray:
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.column_stack([radius * np.cos(a), radius * np.sin(a)])


def board_to_top(size: int = TOP_SIZE, extent: float = TOP_EXTENT) -> np.ndarray:
    """Homographie normierte Scheibenkoordinaten -> Pixel der Draufsicht."""
    c, s = (size - 1) / 2, (size - 1) / 2 / extent
    return np.array([[s, 0, c], [0, -s, c], [0, 0, 1]], dtype=np.float64)


def draw_grid(img: np.ndarray, board_to_image: np.ndarray, rings: BoardRings,
              color=GRID, thickness: int = 1, numbers: bool = True) -> None:
    """Zeichnet Ringe, Segmentlinien und Zahlen der Scheibe über eine Homographie ins Bild."""
    for b in rings.boundaries():
        pts = apply_homography(board_to_image, _circle_points(b))
        cv.polylines(img, [np.round(pts * 16).astype(np.int32)], True, color, thickness, cv.LINE_AA, 4)
    for k in range(20):
        a = math.radians(99.0 - 18.0 * k)
        ends = [(rings.bull_outer * math.cos(a), rings.bull_outer * math.sin(a)), (math.cos(a), math.sin(a))]
        p0, p1 = apply_homography(board_to_image, ends)
        cv.line(img, _p(p0), _p(p1), color, thickness, cv.LINE_AA, 4)
    if numbers:
        for seg in SEGMENTS:
            a = math.radians(segment_center_angle(seg))
            u, v = apply_homography(board_to_image, [(1.12 * math.cos(a), 1.12 * math.sin(a))])[0]
            (w, h), _ = cv.getTextSize(str(seg), FONT, 0.5, 1)
            cv.putText(img, str(seg), (int(u - w / 2), int(v + h / 2)), FONT, 0.5, color, 1, cv.LINE_AA)


def draw_camera_view(image: np.ndarray, m: Measurement, rings: BoardRings) -> np.ndarray:
    """Kamerabild mit berechnetem Raster und erkannten Punkten."""
    out = image.copy()
    h = m.homography
    if h is not None:
        draw_grid(out, h.board_to_image, rings)
    for kp in m.detection.keypoints:
        if kp.name == "tip":
            continue
        color = OUTLIER if (h is not None and kp.name in h.outliers) else INLIER
        cv.circle(out, _p((kp.x, kp.y)), 6 * 16, color, 2, cv.LINE_AA, 4)
        cv.putText(out, kp.name, (int(kp.x) + 8, int(kp.y) - 8), FONT, 0.45, color, 1, cv.LINE_AA)
    for kp in m.detection.tips():
        cv.drawMarker(out, (int(round(kp.x)), int(round(kp.y))), TIP, cv.MARKER_CROSS, 22, 2, cv.LINE_AA)
    return out


def draw_top_view(image: np.ndarray, m: Measurement, rings: BoardRings,
                  target: tuple[float, float], reference: tuple[float, float] | None = None,
                  history: Sequence[tuple[float, float]] = (), size: int = TOP_SIZE) -> np.ndarray:
    """Entzerrte Draufsicht mit Ziel, Referenz, früheren Treffern und Abweichungspfeil."""
    to_top = board_to_top(size)
    if m.homography is not None:
        warp = to_top @ m.homography.image_to_board
        out = cv.warpPerspective(image, warp, (size, size), flags=cv.INTER_LINEAR)
        out = (out * 0.75).astype(np.uint8)  # etwas abdunkeln, damit die Markierungen gut sichtbar sind
    else:
        out = np.zeros((size, size, 3), np.uint8)
        cv.putText(out, "Scheibe nicht erkannt", (20, size // 2), FONT, 0.9, OUTLIER, 2, cv.LINE_AA)
    draw_grid(out, to_top, rings, color=(200, 200, 200), numbers=True)

    def px(p):
        return apply_homography(to_top, [p])[0]

    for p in history:
        cv.circle(out, _p(px(p)), 4 * 16, HISTORY, -1, cv.LINE_AA, 4)
    t = px(target)
    cv.drawMarker(out, (int(t[0]), int(t[1])), TARGET, cv.MARKER_CROSS, 26, 2, cv.LINE_AA)
    cv.circle(out, _p(t), 10 * 16, TARGET, 2, cv.LINE_AA, 4)
    if reference is not None:
        cv.circle(out, _p(px(reference)), 8 * 16, REFERENCE, 2, cv.LINE_AA, 4)
    if m.ok:
        hit = px(m.tip_board)
        if math.dist(hit, t) > 12:
            cv.arrowedLine(out, (int(t[0]), int(t[1])), (int(hit[0]), int(hit[1])), ARROW, 2, cv.LINE_AA,
                           tipLength=min(0.3, 15 / math.dist(hit, t)))
        cv.circle(out, _p(hit), 6 * 16, TIP, -1, cv.LINE_AA, 4)

    legend = [("Ziel", TARGET), ("Referenzwurf", REFERENCE), ("Treffer", TIP),
              ("Abweichung", ARROW), ("fruehere Treffer", HISTORY)]
    box = out[4:14 + 20 * len(legend), 4:160]
    box[:] = (box * 0.35).astype(np.uint8)  # dunkler Hintergrund, damit die Legende lesbar ist
    for i, (label, color) in enumerate(legend):
        cv.putText(out, label, (10, 22 + 20 * i), FONT, 0.5, color, 1, cv.LINE_AA)
    return out


def _signed(v: float) -> str:
    return f"{v:+.1f}"


def info_lines(rec: ThrowRecord, config: Config) -> list[str]:
    """Textzeilen mit den wichtigsten Zahlen eines Wurfs."""
    m = rec.measurement
    r = config.radius_mm
    lines = [f"Wurf {rec.number}   {m.message}"]
    if m.ok:
        x, y = rec.position
        radius, angle = polar(x, y)
        dx, dy = rec.to_target
        lines.append(f"Treffer {m.field.name} ({m.field.score} Punkte):  x = {_signed(x * r)} mm,  "
                     f"y = {_signed(y * r)} mm   (normiert {x:+.3f} / {y:+.3f}, Winkel {angle:.1f} Grad)   "
                     f"Abstand zur Feldgrenze {m.boundary_distance * r:.1f} mm")
        if m.field_probabilities:
            lines.append(f"Feldwahrscheinlichkeit: {format_probabilities(m.field_probabilities)}")
        lines.append(f"Abweichung zum Ziel ({config.target_name}):  dx = {_signed(dx * r)} mm,  "
                     f"dy = {_signed(dy * r)} mm,  Abstand {math.hypot(dx, dy) * r:.1f} mm")
        rx, ry = rec.to_reference
        lines.append(f"Verschiebung zum Referenzwurf:  dx = {_signed(rx * r)} mm,  dy = {_signed(ry * r)} mm")
    if m.homography is not None:
        lines.append(f"Referenzpunkte: {len(m.homography.inliers)} verwendet, "
                     f"{len(m.homography.outliers)} verworfen, Restfehler {m.homography.rms_error * r:.2f} mm")
    if m.color_grid is not None:
        field_text = f", Feld: {m.color_field}" if m.color_field else ""
        lines.append(f"Farbpruefung (nur Zusatz): Raster {m.color_grid:.0%}{field_text}")
    if rec.error is not None:
        lines.append(f"Virtuelle Kamera: Messfehler gegenueber der richtigen Loesung {rec.error * r:.2f} mm")
    lines += [f"Hinweis: {w}" for w in m.warnings]
    return lines


def control_image(image: np.ndarray, rec: ThrowRecord, config: Config,
                  reference: tuple[float, float] | None = None,
                  history: Sequence[tuple[float, float]] = ()) -> np.ndarray:
    """Setzt Kamerabild, Draufsicht und Textfeld zu einem Kontrollbild zusammen."""
    m = rec.measurement
    cam = draw_camera_view(image, m, config.rings)
    scale = TOP_SIZE / cam.shape[0]
    cam = cv.resize(cam, (round(cam.shape[1] * scale), TOP_SIZE), interpolation=cv.INTER_AREA)
    top = draw_top_view(image, m, config.rings, config.target, reference, history)
    upper = np.hstack([cam, top])

    lines = [ascii_text(s) for s in info_lines(rec, config)]
    panel = np.full((24 + 26 * len(lines), upper.shape[1], 3), 30, np.uint8)
    for i, line in enumerate(lines):
        cv.putText(panel, line, (12, 30 + 26 * i), FONT, 0.6, (235, 235, 235), 1, cv.LINE_AA)
    return np.vstack([upper, panel])
