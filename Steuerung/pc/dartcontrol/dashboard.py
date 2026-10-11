"""Zeichnen des Fensters: Bildschirmgrösse, Seitenleiste, Statistik, Flugbahn, Hinweise.

Aufteilung (passt sich an den Bildschirm an, z. B. 1920 × 1080):

    +----------------------------------+-------------+
    |                                  | Phase, Ziel |
    |   Kamerabild mit Projektion      | Achsen      |
    |                                  | Letzter Wurf|
    |                                  | Statistik   |
    |                                  | Flugbahn    |
    +----------------------------------+-------------+
    | Tasten                                         |
    +------------------------------------------------+

OpenCV kann in Bilder nur ASCII-Text schreiben, deshalb steht im Fenster
«ae» statt «ä» usw.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field

import cv2 as cv
import numpy as np

from .physics import G

WHITE, GRAY, DIM = (240, 240, 240), (170, 170, 170), (110, 110, 110)
YELLOW, RED, GREEN = (0, 215, 255), (60, 60, 235), (90, 210, 90)
CYAN, MAGENTA = (230, 200, 40), (230, 70, 230)
PANEL_BG, BACKGROUND = (34, 30, 28), (52, 48, 46)
FONT = cv.FONT_HERSHEY_SIMPLEX
_ASCII = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue",
                        "«": '"', "»": '"', "–": "-", "→": "->", "×": "x", "σ": "s", "±": "+/-",
                        "°": " Grad", "Ø": "D"})


def ascii_text(text: str) -> str:
    return text.translate(_ASCII).encode("ascii", errors="replace").decode("ascii")


def screen_size(fullscreen: bool = False) -> tuple[int, int]:
    """Nutzbare Fläche des Bildschirms in echten Pixeln (Fenster ohne Rahmen und Titelleiste).

    Unter Windows wird das Programm «DPI-bewusst» gemacht, sonst rechnet
    Windows bei 125 % oder 150 % Skalierung mit falschen Pixeln und das Bild
    wird unscharf.
    """
    if sys.platform != "win32":
        return 1920, 1080
    import ctypes
    from ctypes import wintypes

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:  # ältere Windows-Versionen
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
    user32 = ctypes.windll.user32
    if fullscreen:
        return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
    rect = wintypes.RECT()
    if not user32.SystemParametersInfoW(0x30, 0, ctypes.byref(rect), 0):   # Arbeitsfläche ohne Taskleiste
        return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
    try:
        scale = user32.GetDpiForSystem() / 96
    except Exception:
        scale = 1.0
    frame = round(8 * scale)
    caption = round(31 * scale)
    return rect.right - rect.left - 2 * frame, rect.bottom - rect.top - caption - 2 * frame


@dataclass
class Layout:
    width: int
    height: int

    @property
    def unit(self) -> float:
        """Massstab für Schrift und Abstände (1.0 bei 1080 Pixel Höhe)."""
        return max(0.55, self.height / 1080)

    @property
    def panel_width(self) -> int:
        return max(380, int(self.width * 0.26))

    @property
    def footer_height(self) -> int:
        return int(44 * self.unit)

    @property
    def camera_box(self) -> tuple[int, int, int, int]:
        """x, y, Breite, Höhe des Bereichs für das Kamerabild."""
        return 0, 0, self.width - self.panel_width, self.height - self.footer_height

    def fit_camera(self, image: np.ndarray) -> tuple[float, int, int]:
        """Massstab und Verschiebung, mit denen das Kamerabild in seinen Bereich passt."""
        bx, by, bw, bh = self.camera_box
        h, w = image.shape[:2]
        f = min(bw / w, bh / h)
        return f, bx + (bw - round(w * f)) // 2, by + (bh - round(h * f)) // 2


def put(img: np.ndarray, text: str, org: tuple[int, int], scale: float, color=WHITE,
        thickness: int = 1) -> int:
    """Text zeichnen, gibt die Breite in Pixeln zurück."""
    text = ascii_text(text)
    cv.putText(img, text, (int(org[0]), int(org[1])), FONT, scale, color, thickness, cv.LINE_AA)
    return cv.getTextSize(text, FONT, scale, thickness)[0][0]


def wrap(text: str, max_width: int, scale: float) -> list[str]:
    """Text in Zeilen umbrechen, die höchstens max_width Pixel breit sind."""
    words, lines, line = ascii_text(text).split(), [], ""
    for word in words:
        trial = f"{line} {word}".strip()
        if cv.getTextSize(trial, FONT, scale, 1)[0][0] > max_width and line:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    return lines


def banner(img: np.ndarray, box: tuple[int, int, int, int], title: str, subtitle: list[str],
           color=RED, unit: float = 1.0) -> None:
    """Grosser Hinweis mitten im Kamerabild (z. B. «KEIN DART ERKANNT»)."""
    bx, by, bw, bh = box
    scale_t, scale_s = 1.6 * unit, 0.75 * unit
    top = 80 if title else 20                         # Platz für den Titel
    w = max([cv.getTextSize(ascii_text(title), FONT, scale_t, 3)[0][0]]
            + [cv.getTextSize(ascii_text(s), FONT, scale_s, 1)[0][0] for s in subtitle]) + int(60 * unit)
    h = int((top + 38 * len(subtitle)) * unit)
    x0, y0 = bx + (bw - w) // 2, by + (bh - h) // 2
    roi = img[max(0, y0):y0 + h, max(0, x0):x0 + w]
    roi[:] = (roi * 0.25).astype(img.dtype)
    cv.rectangle(img, (x0, y0), (x0 + w, y0 + h), color, max(2, int(3 * unit)))
    if title:
        tw = cv.getTextSize(ascii_text(title), FONT, scale_t, 3)[0][0]
        put(img, title, (x0 + (w - tw) // 2, y0 + int(55 * unit)), scale_t, color, 3)
    for i, s in enumerate(subtitle):
        sw = cv.getTextSize(ascii_text(s), FONT, scale_s, 1)[0][0]
        put(img, s, (x0 + (w - sw) // 2, y0 + int((top + 15 + 38 * i) * unit)), scale_s, WHITE)


def speaker_icon(img: np.ndarray, center: tuple[int, int], size: int, on: bool) -> tuple[int, int, int, int]:
    """Lautsprecher-Symbol wie in Videospielen: weiss mit Schallwellen = Ton an, rot durchgestrichen = aus.

    Gibt das Rechteck (x, y, Breite, Höhe) zurück, in das man klicken kann.
    """
    cx, cy = center
    r = size // 2
    cv.circle(img, (cx, cy), r, (25, 25, 25), -1, cv.LINE_AA)
    cv.circle(img, (cx, cy), r, WHITE if on else RED, max(1, size // 24), cv.LINE_AA)
    color = WHITE if on else RED
    s = size / 64
    body = np.array([[-20, -8], [-10, -8], [4, -20], [4, 20], [-10, 8], [-20, 8]]) * s + [cx - 4 * s, cy]
    cv.fillPoly(img, [np.round(body).astype(np.int32)], color, cv.LINE_AA)
    thick = max(2, int(4 * s))
    if on:
        for radius in (10, 18):
            cv.ellipse(img, (int(cx + 4 * s), cy), (int(radius * s), int(radius * s)), 0, -50, 50, color, thick,
                       cv.LINE_AA)
    else:
        x0, x1, y0, y1 = int(cx + 8 * s), int(cx + 22 * s), int(cy - 9 * s), int(cy + 9 * s)
        cv.line(img, (x0, y0), (x1, y1), color, thick, cv.LINE_AA)
        cv.line(img, (x0, y1), (x1, y0), color, thick, cv.LINE_AA)
    return cx - r, cy - r, size, size


# --- Statistik ---

@dataclass
class ThrowStats:
    """Laufende Statistik der Würfe beim Zielen (ohne Referenz- und Probeschüsse)."""
    throws: int = 0                 # alle Würfe der Sitzung
    measured: int = 0
    aimed: int = 0                  # Würfe beim Zielen mit Messung
    in_field: int = 0               # davon im Zielfeld
    streak: int = 0
    best_streak: int = 0
    distances: list[float] = field(default_factory=list)

    def add(self, ok: bool, aiming: bool, in_field: bool, distance: float | None) -> None:
        self.throws += 1
        if not ok:
            return
        self.measured += 1
        if not aiming:
            return
        self.aimed += 1
        self.distances.append(distance)
        if in_field:
            self.in_field += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
        else:
            self.streak = 0

    def lines(self, sigma: float, sigma_source: str) -> list[str]:
        out = [f"Wuerfe: {self.throws}   gemessen: {self.measured}"]
        if self.aimed:
            last = self.distances[-10:]
            out += [f"Im Zielfeld: {self.in_field} von {self.aimed} ({self.in_field / self.aimed:.0%})",
                    f"Mittlerer Abstand (letzte {len(last)}): {sum(last) / len(last):.0f} mm",
                    f"Beste Serie im Zielfeld: {self.best_streak}"]
        out.append(f"Streuung: {sigma:.0f} mm ({sigma_source})")
        return out


# --- Flugbahn ---

def speed_for_hit(distance_m: float, angle_deg: float, height_m: float) -> float | None:
    """Abschussgeschwindigkeit, bei der der Dart unter angle_deg in distance_m Entfernung height_m steigt."""
    t = math.radians(angle_deg)
    rise = distance_m * math.tan(t) - height_m
    if rise <= 0:
        return None
    return math.sqrt(G * distance_m ** 2 / (2 * math.cos(t) ** 2 * rise))


def draw_trajectory(img: np.ndarray, box: tuple[int, int, int, int], distance_m: float,
                    launch_height_m: float, bull_height_m: float, angle_deg: float,
                    predicted_y_mm: float | None, speed_guess: float, unit: float) -> list[str]:
    """Seitenansicht: Maschine links, Scheibe rechts, Wurfparabel dazwischen. Gibt Textzeilen zurück."""
    bx, by, bw, bh = box
    cv.rectangle(img, (bx, by), (bx + bw, by + bh), (60, 56, 54), 1)
    x_max, y_min, y_max = distance_m * 1.04, launch_height_m - 0.25, bull_height_m + 0.3

    def px(x: float, y: float) -> tuple[int, int]:
        return (int(bx + 10 + (x / x_max) * (bw - 20)),
                int(by + bh - 10 - (y - y_min) / (y_max - y_min) * (bh - 20)))

    radius = 0.17                                     # Doppelring-Aussenkante
    cv.line(img, px(distance_m, bull_height_m - radius), px(distance_m, bull_height_m + radius), GRAY,
            max(2, int(4 * unit)))
    cv.circle(img, px(distance_m, bull_height_m), max(3, int(4 * unit)), RED, -1, cv.LINE_AA)
    mx, my = px(0, launch_height_m)
    cv.rectangle(img, (mx - int(8 * unit), my - int(5 * unit)), (mx + int(10 * unit), my + int(14 * unit)),
                 GRAY, -1)
    lines = [f"Abschusswinkel {angle_deg:.1f} Grad ueber waagrecht"]
    height = None if predicted_y_mm is None else bull_height_m - launch_height_m + predicted_y_mm / 1000
    speed = speed_for_hit(distance_m, angle_deg, height) if height is not None else None
    if speed is None:
        speed = speed_guess
        lines.append(f"Geschwindigkeit {speed:.1f} m/s (Annahme)")
    else:
        lines.append(f"Geschwindigkeit ca. {speed:.1f} m/s (aus dem Modell)")
    t = math.radians(angle_deg)
    xs = np.linspace(0, distance_m, 40)
    ys = launch_height_m + xs * math.tan(t) - G * xs ** 2 / (2 * speed ** 2 * math.cos(t) ** 2)
    pts = np.array([px(x, y) for x, y in zip(xs, ys)], np.int32)
    cv.polylines(img, [pts], False, MAGENTA, max(1, int(2 * unit)), cv.LINE_AA)
    flight = distance_m / (speed * math.cos(t))
    apex_x = speed ** 2 * math.sin(2 * t) / (2 * G)          # wo die Flugbahn am höchsten ist
    if apex_x < distance_m:
        apex = f"hoechster Punkt {(speed * math.sin(t)) ** 2 / (2 * G) * 100:.0f} cm ueber dem Abschuss"
    else:
        apex = "steigt bis zur Scheibe"
    lines.append(f"Flugzeit {flight:.2f} s, {apex}")
    return lines
