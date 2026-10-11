"""Virtuelle Kamera zum Prüfen ohne Hardware.

Das Modul zeichnet eine Softdart-Scheibe mit Lochraster und steckt einen
dreidimensionalen Dart hinein. Das Bild entsteht über ein Lochkameramodell aus
einer zufälligen Kameraposition. Dazu kommen Rauschen, Unschärfe,
Lichtänderungen und leichtes Verrutschen der Kamera zwischen zwei Würfen.

Weil die richtige Lösung bekannt ist (SyntheticTruth), lässt sich der Fehler
der Geometrie, der Homographie und der Koordinatenrechnung exakt messen.

Wichtig: Diese Bilder sind gezeichnet, nicht fotografiert. Ein KI-Modell lässt
sich damit nicht sinnvoll bewerten. Dafür braucht es echte Fotos.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Iterable

import cv2 as cv
import numpy as np

from .camera import Frame, FrameSource
from .detector import Detection, Detector, Keypoint
from .geometry import (REFERENCE_POINTS, SEGMENTS, BoardRings, apply_homography,
                       segment_center_angle)

if TYPE_CHECKING:
    from .config import Config

# Farben im BGR-Format (Reihenfolge Blau, Grün, Rot wie in OpenCV)
BLACK = (32, 32, 34)
CREAM = (178, 214, 232)
RED = (48, 40, 200)
GREEN = (60, 140, 30)
SURROUND = (26, 26, 26)
CASING = (45, 42, 40)
WEB = (18, 18, 18)
HOLE = (12, 12, 12)

SURROUND_RADIUS = 1.32  # schwarzer Zahlenring, normiert
CASING_RADIUS = 1.45    # Gehäuse des Boards, normiert


@dataclass
class SyntheticTruth:
    """Die richtige Lösung zu einem synthetischen Bild."""

    tip_board: tuple[float, float]                   # Eintrittspunkt, normierte Scheibenkoordinaten
    tip_image: tuple[float, float]                   # Eintrittspunkt im Bild (Pixel)
    reference_image: dict[str, tuple[float, float]]  # Referenzpunkte im Bild (Pixel)
    board_to_image: np.ndarray                       # Homographie normierte Scheibe -> Bild


# --------------------------------------------------------------------------
# Kameramodell
# --------------------------------------------------------------------------


def intrinsics(width: int, height: int, hfov_deg: float) -> np.ndarray:
    """Kameramatrix K einer idealen Lochkamera mit horizontalem Blickwinkel hfov_deg."""
    f = (width / 2) / math.tan(math.radians(hfov_deg) / 2)
    return np.array([[f, 0, (width - 1) / 2], [0, f, (height - 1) / 2], [0, 0, 1]], dtype=np.float64)


@dataclass
class CameraPose:
    """Lage der Kamera. Weltkoordinaten in mm: Scheibe in der Ebene Z = 0,
    X nach rechts, Y nach oben, Z aus der Scheibe heraus in den Raum."""

    K: np.ndarray   # Kameramatrix
    R: np.ndarray   # Drehung Welt -> Kamera
    t: np.ndarray   # Verschiebung Welt -> Kamera
    width: int
    height: int

    @property
    def center(self) -> np.ndarray:
        return -self.R.T @ self.t

    def to_camera(self, points: np.ndarray) -> np.ndarray:
        return np.asarray(points, dtype=np.float64) @ self.R.T + self.t

    def project(self, points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Projiziert 3D-Punkte (N×3, mm) ins Bild. Gibt Pixel (N×2) und Tiefe (N) zurück."""
        cam = self.to_camera(np.atleast_2d(points))
        uv = cam @ self.K.T
        return uv[:, :2] / uv[:, 2:3], cam[:, 2]

    def board_homography(self, radius_mm: float) -> np.ndarray:
        """Homographie normierte Scheibenkoordinaten -> Bildpixel."""
        m = np.column_stack([self.R[:, 0] * radius_mm, self.R[:, 1] * radius_mm, self.t])
        h = self.K @ m
        return h / h[2, 2]


def _look_at(center: np.ndarray, target: np.ndarray, roll_rad: float) -> np.ndarray:
    forward = target - center
    forward /= np.linalg.norm(forward)
    up = np.array([0.0, 1.0, 0.0])
    if abs(forward @ up) > 0.99:
        up = np.array([0.0, 0.0, 1.0])
    right = np.cross(forward, up)
    right /= np.linalg.norm(right)
    down = np.cross(forward, right)
    rot = np.stack([right, down, forward])
    c, s = math.cos(roll_rad), math.sin(roll_rad)
    roll = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    return roll @ rot


def _outline(radius: float, n: int = 48) -> np.ndarray:
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.column_stack([radius * np.cos(a), radius * np.sin(a)])


def board_visible(pose: CameraPose, radius_mm: float, margin: int = 8) -> bool:
    """Prüft, ob die ganze Scheibe samt Zahlenring im Bild liegt."""
    pts = _outline(SURROUND_RADIUS * radius_mm)
    _, depth = pose.project(np.column_stack([pts, np.zeros(len(pts))]))
    if np.any(depth <= 0):
        return False
    uv = apply_homography(pose.board_homography(radius_mm), pts / radius_mm)
    return bool(np.all((uv >= margin) & (uv <= [pose.width - 1 - margin, pose.height - 1 - margin])))


def random_pose(rng: np.random.Generator, width: int, height: int, radius_mm: float,
                max_view_angle_deg: float = 45.0) -> CameraPose:
    """Zufällige Kameraposition vor der Scheibe, Blickwinkel bis max_view_angle_deg."""
    for _ in range(200):
        K = intrinsics(width, height, rng.uniform(60, 78))
        theta = math.radians(rng.uniform(0, max_view_angle_deg))
        phi = rng.uniform(0, 2 * math.pi)
        direction = np.array([math.sin(theta) * math.cos(phi),
                              math.sin(theta) * math.sin(phi),
                              math.cos(theta)])
        target = np.array([*rng.normal(0, 0.08 * radius_mm, 2), 0.0])
        # Abstand so wählen, dass die Scheibe 55 bis 90 % der Bildhöhe füllt.
        fill = rng.uniform(0.55, 0.9)
        distance = K[1, 1] * 2 * SURROUND_RADIUS * radius_mm / (fill * height)
        center = target + distance * direction
        R = _look_at(center, target, math.radians(rng.normal(0, 3)))
        pose = CameraPose(K, R, -R @ center, width, height)
        if board_visible(pose, radius_mm):
            return pose
    raise RuntimeError("Keine passende Kameraposition gefunden.")


def slip(pose: CameraPose, rng: np.random.Generator, deg: float, mm: float) -> CameraPose:
    """Lässt die Kamera leicht verrutschen (kleine Drehung und Verschiebung)."""
    rvec = rng.normal(0, math.radians(deg), 3)
    d_rot, _ = cv.Rodrigues(rvec)
    R = d_rot @ pose.R
    center = pose.center + rng.normal(0, mm, 3)
    return CameraPose(pose.K, R, -R @ center, pose.width, pose.height)


# --------------------------------------------------------------------------
# Scheibe zeichnen
# --------------------------------------------------------------------------


def render_board_texture(rings: BoardRings, size: int = 1400,
                         extent: float = 1.5) -> tuple[np.ndarray, np.ndarray]:
    """Zeichnet die Scheibe von vorne im Stil des Toledo-301.

    Gibt das Bild und eine Maske (1 = Board, 0 = Wand) zurück. Das Bild deckt
    normierte Koordinaten von -extent bis +extent ab.
    """
    c = (size - 1) / 2
    s = c / extent  # Pixel pro normierte Einheit
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    x, y = (xx - c) / s, (c - yy) / s
    r = np.hypot(x, y)
    angle = np.degrees(np.arctan2(y, x))
    even = ((((99.0 - angle) % 360.0) // 18.0).astype(np.int32) % 2) == 0

    img = np.empty((size, size, 3), np.uint8)
    img[:] = CASING
    img[r <= SURROUND_RADIUS] = SURROUND
    single = r <= 1.0
    img[single & even] = BLACK
    img[single & ~even] = CREAM
    ring = (((r > rings.triple_inner) & (r <= rings.triple_outer))
            | ((r > rings.double_inner) & (r <= 1.0)))
    img[ring & even] = RED
    img[ring & ~even] = GREEN
    img[r <= rings.bull_outer] = GREEN
    img[r <= rings.bull_inner] = RED

    def px(rad: float, deg: float) -> tuple[int, int]:
        a = math.radians(deg)
        return (round((c + rad * math.cos(a) * s) * 16), round((c - rad * math.sin(a) * s) * 16))

    # Lochraster der Softdart-Segmente
    step = 0.026
    hole = max(1, round(0.006 * s))
    for rad in np.arange(rings.bull_outer + step, 1.0 - step / 2, step):
        if min(abs(rad - b) for b in rings.boundaries()) < 0.4 * step:
            continue
        n = max(1, int(rad * math.radians(18) / step))
        for k in range(20):
            left = 99.0 - 18.0 * k
            for i in range(n):
                cv.circle(img, px(rad, left - (i + 0.5) * 18.0 / n), hole * 16, HOLE, -1, cv.LINE_AA, 4)

    # Breite schwarze Stege zwischen den Segmenten und Ringen
    web = max(2, round(0.007 * s))
    for k in range(20):
        a = 99.0 - 18.0 * k
        cv.line(img, px(rings.bull_outer, a), px(1.0, a), WEB, web, cv.LINE_AA, 4)
    for b in rings.boundaries():
        cv.circle(img, (round(c * 16), round(c * 16)), round(b * s * 16), WEB, web, cv.LINE_AA, 4)

    # Zahlenring
    font = cv.FONT_HERSHEY_DUPLEX
    (_, h1), _ = cv.getTextSize("20", font, 1.0, 2)
    scale = 0.1 * s / h1
    thick = max(1, round(scale * 1.6))
    for seg in SEGMENTS:
        (w, h), _ = cv.getTextSize(str(seg), font, scale, thick)
        a = math.radians(segment_center_angle(seg))
        cx, cy = c + 1.16 * math.cos(a) * s, c - 1.16 * math.sin(a) * s
        cv.putText(img, str(seg), (round(cx - w / 2), round(cy + h / 2)), font, scale,
                   (225, 225, 225), thick, cv.LINE_AA)

    mask = (r <= CASING_RADIUS).astype(np.float32)
    return img, mask


# --------------------------------------------------------------------------
# Dart zeichnen
# --------------------------------------------------------------------------

DART_COLORS = [(40, 40, 220), (220, 120, 30), (30, 200, 230), (60, 180, 60), (200, 60, 160), (240, 240, 240)]


def _draw_cylinder(img, pose, p0, p1, r0, r1, color):
    (uv, depth) = pose.project(np.stack([p0, p1]))
    f = pose.K[0, 0]
    w0, w1 = f * r0 / depth[0], f * r1 / depth[1]
    d = uv[1] - uv[0]
    length = float(np.linalg.norm(d))
    if length < 0.5:
        cv.circle(img, tuple(np.round(uv[1] * 16).astype(int)), round(max(w0, w1) * 16), color, -1, cv.LINE_AA, 4)
        return
    n = np.array([-d[1], d[0]]) / length
    poly = np.array([uv[0] + n * w0, uv[1] + n * w1, uv[1] - n * w1, uv[0] - n * w0])
    cv.fillConvexPoly(img, np.round(poly * 16).astype(np.int32), color, cv.LINE_AA, 4)
    cv.circle(img, tuple(np.round(uv[1] * 16).astype(int)), round(w1 * 16), color, -1, cv.LINE_AA, 4)
    light = tuple(min(255, int(v * 1.5 + 40)) for v in color)
    a, b = uv[0] + 0.4 * n * w0, uv[1] + 0.4 * n * w1
    cv.line(img, tuple(np.round(a * 16).astype(int)), tuple(np.round(b * 16).astype(int)), light,
            max(1, round(0.25 * (w0 + w1))), cv.LINE_AA, 4)


def draw_dart(img: np.ndarray, pose: CameraPose, entry_mm: np.ndarray, rng: np.random.Generator) -> None:
    """Zeichnet einen Softtip-Dart, der am Punkt entry_mm (Z = 0) in der Scheibe steckt."""
    tilt = math.radians(min(abs(rng.normal(0, 10)), 25))
    az = rng.uniform(0, 2 * math.pi)
    axis = np.array([math.sin(tilt) * math.cos(az), math.sin(tilt) * math.sin(az), math.cos(tilt)])
    u1 = np.cross(axis, [0.0, 0.0, 1.0])
    u1 = u1 / np.linalg.norm(u1) if np.linalg.norm(u1) > 1e-6 else np.array([1.0, 0.0, 0.0])
    u2 = np.cross(axis, u1)
    roll = rng.uniform(0, math.pi / 2)
    v1, v2 = math.cos(roll) * u1 + math.sin(roll) * u2, -math.sin(roll) * u1 + math.cos(roll) * u2

    tip_color = DART_COLORS[rng.integers(len(DART_COLORS))]
    flight_color = DART_COLORS[rng.integers(len(DART_COLORS))]
    barrel_color = tuple(int(v) for v in rng.integers(110, 170, 3))
    at = lambda s: entry_mm + s * axis  # noqa: E731  Punkt im Abstand s (mm) entlang des Darts

    parts = []  # (Tiefe, Zeichenfunktion)
    for s0, s1, r0, r1, color in [(0, 9, 1.0, 1.4, tip_color),
                                  (9, 50, 3.0, 3.4, barrel_color),
                                  (50, 82, 1.8, 1.8, (40, 40, 40))]:
        p0, p1 = at(s0), at(s1)
        depth = pose.to_camera(np.stack([p0, p1]))[:, 2].mean()
        parts.append((depth, lambda p0=p0, p1=p1, r0=r0, r1=r1, c=color: _draw_cylinder(img, pose, p0, p1, r0, r1, c)))
    for v in (v1, -v1, v2, -v2):
        quad = np.stack([at(80), at(95) + 15 * v, at(122) + 15 * v, at(122)])
        depth = pose.to_camera(quad)[:, 2].mean()
        uv, _ = pose.project(quad)
        shade = tuple(int(c * rng.uniform(0.75, 1.0)) for c in flight_color)
        parts.append((depth, lambda uv=uv, c=shade: cv.fillPoly(img, [np.round(uv * 16).astype(np.int32)], c, cv.LINE_AA, 4)))
    for _, draw in sorted(parts, key=lambda p: -p[0]):  # von hinten nach vorne zeichnen
        draw()


# --------------------------------------------------------------------------
# Szene und Bildquelle
# --------------------------------------------------------------------------


class SyntheticScene:
    """Scheibe vor einer Wand. Erzeugt Bilder aus einer gegebenen Kameraposition."""

    def __init__(self, rings: BoardRings, radius_mm: float, width: int, height: int,
                 rng: np.random.Generator, texture_size: int = 1400):
        self.rings = rings
        self.radius_mm = radius_mm
        self.width, self.height = width, height
        self.texture, self.mask = render_board_texture(rings, texture_size)
        c = (texture_size - 1) / 2
        s = c / 1.5
        # Texturpixel -> normierte Scheibenkoordinaten
        self._tex_to_board = np.array([[1 / s, 0, -c / s], [0, -1 / s, c / s], [0, 0, 1]])
        self.background = self._make_background(rng)

    def _make_background(self, rng: np.random.Generator) -> np.ndarray:
        base = rng.uniform(120, 220) * rng.uniform(0.85, 1.0, 3)
        gy, gx = np.mgrid[0:self.height, 0:self.width].astype(np.float32)
        grad = 1 + rng.uniform(-0.2, 0.2) * (gx / self.width - 0.5) + rng.uniform(-0.2, 0.2) * (gy / self.height - 0.5)
        noise = cv.GaussianBlur(rng.normal(0, 6, (self.height, self.width)).astype(np.float32), (0, 0), 3)
        return np.clip(base[None, None, :] * grad[..., None] + noise[..., None], 0, 255).astype(np.float32)

    def render(self, pose: CameraPose, tip_board: tuple[float, float],
               rng: np.random.Generator) -> tuple[np.ndarray, SyntheticTruth]:
        size = (self.width, self.height)
        board_h = pose.board_homography(self.radius_mm)
        h = board_h @ self._tex_to_board
        warped = cv.warpPerspective(self.texture, h, size, flags=cv.INTER_LINEAR).astype(np.float32)
        mask = cv.warpPerspective(self.mask, h, size, flags=cv.INTER_LINEAR)[..., None]
        img = (self.background * (1 - mask) + warped * mask).astype(np.uint8)

        entry = np.array([tip_board[0] * self.radius_mm, tip_board[1] * self.radius_mm, 0.0])
        draw_dart(img, pose, entry, rng)

        # Licht, Unschärfe, Rauschen und JPEG-Kompression wie bei einer Webcam
        gy, gx = np.mgrid[0:self.height, 0:self.width].astype(np.float32)
        light = (rng.uniform(0.65, 1.25)
                 * (1 + rng.uniform(-0.25, 0.25) * (gx / self.width - 0.5)
                    + rng.uniform(-0.25, 0.25) * (gy / self.height - 0.5)))
        out = img.astype(np.float32) * light[..., None] * rng.uniform(0.9, 1.1, 3)
        sigma = rng.uniform(0, 1.0)
        if sigma > 0.2:
            out = cv.GaussianBlur(out, (0, 0), sigma)
        out += rng.normal(0, rng.uniform(1, 5), out.shape)
        out = np.clip(out, 0, 255).astype(np.uint8)
        _, buf = cv.imencode(".jpg", out, [cv.IMWRITE_JPEG_QUALITY, int(rng.integers(70, 96))])
        out = cv.imdecode(buf, cv.IMREAD_COLOR)

        ref_names = list(REFERENCE_POINTS)
        ref_uv = apply_homography(board_h, [REFERENCE_POINTS[n] for n in ref_names])
        tip_uv = apply_homography(board_h, [tip_board])[0]
        truth = SyntheticTruth(
            tip_board=(float(tip_board[0]), float(tip_board[1])),
            tip_image=(float(tip_uv[0]), float(tip_uv[1])),
            reference_image={n: (float(u), float(v)) for n, (u, v) in zip(ref_names, ref_uv)},
            board_to_image=board_h,
        )
        return out, truth


def random_board_point(rng: np.random.Generator, max_radius: float = 1.05) -> tuple[float, float]:
    """Zufälliger Punkt, gleichmässig über die Scheibe verteilt."""
    r = max_radius * math.sqrt(rng.uniform())
    a = rng.uniform(0, 2 * math.pi)
    return (r * math.cos(a), r * math.sin(a))


class SyntheticSource(FrameSource):
    """Bildquelle mit der virtuellen Kamera.

    tips: Trefferpunkte in normierten Koordinaten, einer pro Bild. Ohne Angabe
    werden zufällige Treffer erzeugt (endlos).
    """

    def __init__(self, config: Config, seed: int | None = None,
                 tips: Iterable[tuple[float, float]] | None = None):
        self.config = config
        self.rng = np.random.default_rng(seed)
        syn = config.synthetic
        self.scene = SyntheticScene(config.rings, config.radius_mm, syn.width, syn.height, self.rng)
        self.pose = random_pose(self.rng, syn.width, syn.height, config.radius_mm, syn.max_view_angle_deg)
        self._tips = iter(tips) if tips is not None else None
        self._count = 0

    def read(self) -> Frame | None:
        if self._tips is None:
            tip = random_board_point(self.rng)
        else:
            tip = next(self._tips, None)
            if tip is None:
                return None
        syn = self.config.synthetic
        if self._count > 0:
            moved = slip(self.pose, self.rng, syn.slip_deg, syn.slip_mm)
            if board_visible(moved, self.config.radius_mm):
                self.pose = moved
        self._count += 1
        image, truth = self.scene.render(self.pose, tip, self.rng)
        return Frame(image, time.time(), f"synthetisch#{self._count}", truth)


class GroundTruthDetector(Detector):
    """Simulierte Erkennung für synthetische Bilder («Musterlösung»).

    Liefert die richtigen Punkte aus SyntheticTruth, verfälscht mit Pixelrauschen,
    fehlenden Punkten (z. B. vom Dart verdeckt) und gelegentlichen
    Fehlerkennungen. Damit lässt sich der Rest des Programms prüfen, bevor ein
    trainiertes Modell existiert. Mit der KI hat dieser Detektor nichts zu tun.
    """

    name = "musterloesung"

    def __init__(self, noise_px: float = 0.8, dropout: float = 0.1,
                 outlier_probability: float = 0.05, seed: int | None = None):
        self.noise_px = noise_px
        self.dropout = dropout
        self.outlier_probability = outlier_probability
        self.rng = np.random.default_rng(seed)

    @classmethod
    def from_config(cls, config: Config, seed: int | None = None) -> GroundTruthDetector:
        syn = config.synthetic
        return cls(syn.point_noise_px, syn.point_dropout, syn.outlier_probability, seed)

    def detect(self, frame: Frame) -> Detection:
        if frame.truth is None:
            raise ValueError("Der Musterlösungs-Detektor funktioniert nur mit der virtuellen Kamera.")
        rng = self.rng
        keypoints = []
        for name, (u, v) in frame.truth.reference_image.items():
            if rng.uniform() < self.dropout:
                continue
            du, dv = rng.normal(0, self.noise_px, 2)
            if rng.uniform() < self.outlier_probability:
                # Fehlerkennung: Punkt liegt deutlich daneben
                angle, dist = rng.uniform(0, 2 * math.pi), rng.uniform(15, 60)
                du, dv = dist * math.cos(angle), dist * math.sin(angle)
            keypoints.append(Keypoint(name, u + du, v + dv, float(rng.uniform(0.6, 0.99))))
        u, v = frame.truth.tip_image
        du, dv = rng.normal(0, self.noise_px, 2)
        keypoints.append(Keypoint("tip", u + du, v + dv, float(rng.uniform(0.6, 0.99))))
        return Detection(keypoints)
