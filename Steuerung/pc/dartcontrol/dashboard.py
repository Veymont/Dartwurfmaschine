"""Zeichnen des Fensters: sachlich, ruhig, gut lesbar.

Aufteilung (passt sich an den Bildschirm an, z. B. 1920 × 1080):

    +--------------------------------------+---------------+
    | Kopfzeile: Phase, Ziel, Status, Ton  | Diagnose      |
    +--------------------------------------+ (entzerrte    |
    |                                      |  Scheibe)     |
    |   Kamerabild mit Projektion          | Letzter Wurf  |
    |                                      | Maschine      |
    |                                      | Statistik     |
    +--------------------------------------+---------------+
    | Tasten                                               |
    +------------------------------------------------------+

Formen zeichnet OpenCV, Text zeichnet Pillow mit der Windows-Schrift Segoe UI
(saubere Schrift, auch mit Umlauten). Fehlt Pillow, fällt der Text auf die
einfache OpenCV-Schrift zurück. Farben sind in BGR angegeben (Reihenfolge von
OpenCV); Pillow zeichnet direkt auf dasselbe Bild, deshalb gilt dieselbe
Reihenfolge.
"""

from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import cv2 as cv
import numpy as np

from .physics import G

# --- Farben (BGR) ---
BG = (36, 32, 30)            # Hintergrund
PANEL = (46, 42, 40)         # Seitenleiste, Karten
LINE = (74, 70, 67)          # Trennlinien
TEXT = (238, 238, 236)       # Haupttext
MUTED = (168, 163, 158)      # Beschriftungen
DIM = (120, 116, 112)        # Nebensächliches
ACCENT = (232, 162, 64)      # Akzent (Blau): Vorhersage, aktive Elemente
OK = (120, 196, 96)          # Grün: bereit, verwendet
WARN = (52, 178, 238)        # Bernstein: Warnung, letzter Treffer
DANGER = (78, 78, 230)       # Rot: Not-Stopp, Fehler, verworfen
WHITE = (250, 250, 250)

# Für ältere Aufrufe (Statusfarben in Textzeilen)
GRAY, YELLOW, RED, GREEN, CYAN, MAGENTA = MUTED, WARN, DANGER, OK, ACCENT, ACCENT

_ASCII = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue",
                        "«": '"', "»": '"', "–": "-", "→": "->", "×": "x", "σ": "s", "±": "+/-",
                        "°": " Grad", "Ø": "D", "·": "-"})


def ascii_text(text: str) -> str:
    return text.translate(_ASCII).encode("ascii", errors="replace").decode("ascii")


# --- Schrift ---

FONT_FILES = {"regular": "segoeui.ttf", "light": "segoeuil.ttf", "semilight": "segoeuisl.ttf",
              "semibold": "seguisb.ttf", "bold": "segoeuib.ttf"}
FONT_DIR = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"


@lru_cache(maxsize=64)
def font(size: int, weight: str = "regular"):
    """Schrift in Pixelgrösse; None, wenn Pillow fehlt (dann OpenCV-Schrift)."""
    try:
        from PIL import ImageFont
    except ImportError:
        return None
    try:
        return ImageFont.truetype(str(FONT_DIR / FONT_FILES.get(weight, FONT_FILES["regular"])), size)
    except OSError:
        return ImageFont.load_default(size)


def text_width(text: str, size: int, weight: str = "regular") -> int:
    f = font(size, weight)
    if f is None:
        return cv.getTextSize(ascii_text(text), cv.FONT_HERSHEY_SIMPLEX, size / 30, 1)[0][0]
    return int(f.getlength(text))


def fit(text: str, max_width: int, size: int, weight: str = "regular") -> str:
    """Text kürzen (mit …), bis er in max_width Pixel passt."""
    if text_width(text, size, weight) <= max_width:
        return text
    while text and text_width(text + "…", size, weight) > max_width:
        text = text[:-1]
    return text.rstrip() + "…"


def wrap(text: str, max_width: int, size: int, weight: str = "regular") -> list[str]:
    words, lines, line = text.split(), [], ""
    for word in words:
        trial = f"{line} {word}".strip()
        if text_width(trial, size, weight) > max_width and line:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(fit(line, max_width, size, weight))
    return lines


@dataclass
class _Item:
    text: str
    x: int
    y: int
    size: int
    color: tuple
    weight: str
    anchor: str


class Text:
    """Sammelt Texte und zeichnet sie am Schluss in einem Durchgang (Pillow ist so schneller)."""

    def __init__(self) -> None:
        self.items: list[_Item] = []

    def add(self, text: str, x: float, y: float, size: int, color=TEXT, weight: str = "regular",
            anchor: str = "la", max_width: int | None = None) -> int:
        """anchor wie bei Pillow: la = links oben, ra = rechts oben, mm = Mitte. Gibt die Breite zurück."""
        if not text:
            return 0
        if max_width is not None:
            text = fit(text, max_width, size, weight)
        self.items.append(_Item(text, int(x), int(y), int(size), color, weight, anchor))
        return text_width(text, size, weight)

    def flush(self, canvas: np.ndarray) -> None:
        if not self.items:
            return
        if font(12) is None:                       # ohne Pillow: einfache OpenCV-Schrift
            for it in self.items:
                s = ascii_text(it.text)
                w, h = cv.getTextSize(s, cv.FONT_HERSHEY_SIMPLEX, it.size / 30, 1)[0]
                x = it.x - (w if it.anchor[0] == "r" else w // 2 if it.anchor[0] == "m" else 0)
                y = it.y + (h if it.anchor[1] == "a" else h // 2 if it.anchor[1] == "m" else 0)
                cv.putText(canvas, s, (x, y), cv.FONT_HERSHEY_SIMPLEX, it.size / 30, it.color, 1, cv.LINE_AA)
            self.items.clear()
            return
        from PIL import Image, ImageDraw

        img = Image.fromarray(canvas)
        draw = ImageDraw.Draw(img)
        for it in self.items:
            draw.text((it.x, it.y), it.text, font=font(it.size, it.weight), fill=tuple(it.color), anchor=it.anchor)
        canvas[:] = np.asarray(img)
        self.items.clear()


# --- Bildschirm und Aufteilung ---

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
        return max(0.75, self.height / 1080)

    def px(self, value: float) -> int:
        return int(round(value * self.unit))

    @property
    def panel_width(self) -> int:
        return max(400, int(self.width * 0.28))

    @property
    def header_height(self) -> int:
        return self.px(64)

    @property
    def footer_height(self) -> int:
        return self.px(40)

    @property
    def camera_box(self) -> tuple[int, int, int, int]:
        """x, y, Breite, Höhe des Bereichs für das Kamerabild."""
        return 0, self.header_height, self.width - self.panel_width, \
            self.height - self.header_height - self.footer_height

    def fit_camera(self, image: np.ndarray) -> tuple[float, int, int]:
        """Massstab und Verschiebung, mit denen das Kamerabild in seinen Bereich passt."""
        bx, by, bw, bh = self.camera_box
        h, w = image.shape[:2]
        f = min(bw / w, bh / h)
        return f, bx + (bw - round(w * f)) // 2, by + (bh - round(h * f)) // 2


# --- Bausteine ---

def shade(canvas: np.ndarray, x0: int, y0: int, x1: int, y1: int, alpha: float = 0.72,
          color=BG) -> None:
    """Rechteck halbdurchsichtig abdunkeln (für Karten über dem Kamerabild)."""
    h, w = canvas.shape[:2]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
    if x1 <= x0 or y1 <= y0:
        return
    roi = canvas[y0:y1, x0:x1]
    roi[:] = (roi * (1 - alpha) + np.array(color) * alpha).astype(canvas.dtype)


def card(canvas: np.ndarray, text: Text, box: tuple[int, int, int, int], title: str, lines: list[str],
         accent=DANGER, unit: float = 1.0, keys: list[tuple[str, str]] | None = None) -> None:
    """Hinweiskarte mitten im Kamerabild: farbiger Balken links, Titel, Erklärung, Tasten."""
    bx, by, bw, bh = box
    s_title, s_line = int(26 * unit), int(16 * unit)
    width = max([text_width(title, s_title, "semibold")] + [text_width(l, s_line) for l in lines]
                + [_keys_width(keys or [], unit)]) + int(72 * unit)
    width = min(width, bw - int(40 * unit))
    height = int((58 + 26 * len(lines) + (44 if keys else 6)) * unit)
    x0, y0 = bx + (bw - width) // 2, by + (bh - height) // 2
    shade(canvas, x0, y0, x0 + width, y0 + height, 0.97, PANEL)
    cv.rectangle(canvas, (x0, y0), (x0 + int(5 * unit), y0 + height), accent, -1)
    tx = x0 + int(30 * unit)
    text.add(title, tx, y0 + int(18 * unit), s_title, TEXT, "semibold", max_width=width - int(50 * unit))
    for i, line in enumerate(lines):
        text.add(line, tx, y0 + int((58 + 26 * i) * unit), s_line, MUTED, max_width=width - int(50 * unit))
    if keys:
        draw_keys(canvas, text, keys, tx, y0 + height - int(40 * unit), unit)


def _keys_width(keys: list[tuple[str, str]], unit: float) -> int:
    s = int(14 * unit)
    return sum(text_width(k, s, "semibold") + text_width(label, s) + int(36 * unit) for k, label in keys)


def draw_keys(canvas: np.ndarray, text: Text, keys: list[tuple[str, str]], x: int, y: int,
              unit: float = 1.0, max_x: int | None = None) -> None:
    """Tasten wie Tastenkappen: [Leertaste] Auslösen  [X] Not-Stopp ..."""
    s = int(14 * unit)
    h = int(24 * unit)
    for key, label in keys:
        kw = text_width(key, s, "semibold") + int(16 * unit)
        lw = text_width(label, s)
        if max_x is not None and x + kw + lw > max_x:
            break
        cv.rectangle(canvas, (x, y), (x + kw, y + h), LINE, 1, cv.LINE_AA)
        text.add(key, x + kw // 2, y + h // 2, s, TEXT, "semibold", anchor="mm")
        text.add(label, x + kw + int(7 * unit), y + h // 2, s, MUTED, anchor="lm")
        x += kw + lw + int(22 * unit)


def status_dot(canvas: np.ndarray, text: Text, x: int, y: int, label: str, color, unit: float) -> int:
    """● Bereit – gibt die Breite zurück."""
    r = max(3, int(5 * unit))
    cv.circle(canvas, (x + r, y), r, color, -1, cv.LINE_AA)
    w = text.add(label, x + 3 * r, y, int(15 * unit), TEXT, anchor="lm")
    return 3 * r + w


def speaker_icon(img: np.ndarray, center: tuple[int, int], size: int, on: bool) -> tuple[int, int, int, int]:
    """Schlichtes Lautsprecher-Symbol: Wellen = Ton an, rot durchgestrichen = aus.

    Gibt das Rechteck (x, y, Breite, Höhe) zurück, in das man klicken kann.
    """
    cx, cy = center
    s = size / 40
    color = TEXT if on else DANGER
    t = max(1, int(round(2 * s)))
    body = np.array([[-12, -5], [-6, -5], [2, -12], [2, 12], [-6, 5], [-12, 5]]) * s + [cx - 3 * s, cy]
    cv.polylines(img, [np.round(body).astype(np.int32)], True, color, t, cv.LINE_AA)
    if on:
        for radius in (7, 13):
            cv.ellipse(img, (int(cx + 2 * s), cy), (int(radius * s), int(radius * s)), 0, -45, 45, color, t,
                       cv.LINE_AA)
    else:
        x0, x1, y0, y1 = int(cx + 6 * s), int(cx + 16 * s), int(cy - 5 * s), int(cy + 5 * s)
        cv.line(img, (x0, y0), (x1, y1), color, t, cv.LINE_AA)
        cv.line(img, (x0, y1), (x1, y0), color, t, cv.LINE_AA)
    return cx - size // 2, cy - size // 2, size, size


HALO = (18, 16, 15)          # dunkler Rand um Markierungen, damit sie auf hellen und dunklen Feldern lesbar sind


def dashed_polyline(img: np.ndarray, pts: np.ndarray, color, thickness: int = 1, dash: int = 2,
                    halo: bool = True) -> None:
    """Geschlossene Linie gestrichelt (jedes zweite Stück), mit dunklem Rand."""
    pts = np.round(pts).astype(np.int32)
    n = len(pts)
    segments = [np.array([pts[(i + k) % n] for k in range(dash + 1)]) for i in range(0, n, dash * 2)]
    if halo:
        cv.polylines(img, segments, False, HALO, thickness + 2, cv.LINE_AA)
    cv.polylines(img, segments, False, color, thickness, cv.LINE_AA)


def crosshair(img: np.ndarray, x: float, y: float, arm: int, gap: int, color, thickness: int = 1,
              halo: bool = True) -> None:
    x, y = int(round(x)), int(round(y))
    arms = [((x + dx * gap, y + dy * gap), (x + dx * arm, y + dy * arm)) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    for colour, t in ([(HALO, thickness + 2)] if halo else []) + [(color, thickness)]:
        for a, b in arms:
            cv.line(img, a, b, colour, t, cv.LINE_AA)


def marker(img: np.ndarray, x: float, y: float, radius: int, color, thickness: int = -1) -> None:
    """Punkt (thickness -1) oder Ring mit dunklem Rand."""
    p = (int(round(x)), int(round(y)))
    if thickness < 0:
        cv.circle(img, p, radius + 1, HALO, -1, cv.LINE_AA)
    else:
        cv.circle(img, p, radius, HALO, thickness + 2, cv.LINE_AA)
    cv.circle(img, p, radius, color, thickness, cv.LINE_AA)


def tag(canvas: np.ndarray, text: Text, label: str, x: int, y: int, size: int, color=TEXT,
        anchor: str = "lm", weight: str = "regular", alpha: float = 0.82) -> None:
    """Kurzer Text auf einem dunklen Kästchen (lesbar auf jedem Hintergrund). anchor: lm, rm oder lb."""
    w = text_width(label, size, weight)
    h = int(size * 1.3)
    pad = max(2, size // 4)
    x0 = x - pad if anchor[0] == "l" else x - w - pad
    y0 = y - h // 2 if anchor[1] == "m" else y - h
    shade(canvas, x0, y0, x0 + w + 2 * pad, y0 + h, alpha, HALO)
    text.add(label, x, y0 + h // 2, size, color, weight, anchor=anchor[0] + "m")


def countdown(canvas: np.ndarray, text: Text, box: tuple[int, int, int, int], remaining: int, fraction: float,
              warning: str | None, unit: float) -> None:
    """Countdown-Karte: Fortschrittsring mit grosser Zahl, darunter Hinweis und Warnung."""
    bx, by, bw, bh = box
    r = int(80 * unit)
    s_warn = int(16 * unit)
    width = max(2 * r + int(160 * unit), (text_width(warning, s_warn) + int(80 * unit)) if warning else 0)
    width = min(width, bw - int(40 * unit))
    height = 2 * r + int((120 + (52 if warning else 0)) * unit)
    x0, y0 = bx + (bw - width) // 2, by + (bh - height) // 2
    shade(canvas, x0, y0, x0 + width, y0 + height, 0.97, PANEL)
    cv.rectangle(canvas, (x0, y0), (x0 + int(5 * unit), y0 + height), ACCENT, -1)
    cx, cy = x0 + width // 2, y0 + int(48 * unit) + r
    text.add("AUSLÖSEN IN", cx, y0 + int(26 * unit), int(14 * unit), MUTED, "semibold", anchor="mm")
    cv.circle(canvas, (cx, cy), r, LINE, max(2, int(3 * unit)), cv.LINE_AA)
    cv.ellipse(canvas, (cx, cy), (r, r), -90, 0, 360 * fraction, ACCENT, max(3, int(5 * unit)), cv.LINE_AA)
    text.add(str(remaining), cx, cy, int(96 * unit), TEXT, "light", anchor="mm")
    text.add("Beliebige Taste bricht ab", cx, cy + r + int(30 * unit), int(15 * unit), MUTED, anchor="mm")
    if warning:
        y = cy + r + int(72 * unit)
        cv.line(canvas, (x0 + int(30 * unit), y - int(24 * unit)), (x0 + width - int(30 * unit), y - int(24 * unit)),
                LINE, 1)
        text.add(warning, cx, y, s_warn, WARN, anchor="mm", max_width=width - int(60 * unit))


# --- Diagnose: entzerrte Scheibe ---

def draw_diagnosis(canvas: np.ndarray, text: Text, x: int, y: int, size: int, diag, unit: float) -> int:
    """Entzerrte Scheibe mit Referenzpunkten, Spitze und Sicherheiten. Gibt die verbrauchte Höhe zurück.

    diag: camera.Diagnosis oder None.
    """
    cv.rectangle(canvas, (x, y), (x + size, y + size), LINE, 1)
    s_small = max(10, int(12 * unit))
    if diag is None or diag.top_image is None:
        message = diag.message if diag is not None else "Noch keine Messung"
        text.add(message, x + size // 2, y + size // 2, int(15 * unit), DIM, anchor="mm",
                 max_width=size - int(20 * unit))
        return size
    img = cv.resize(diag.top_image, (size, size), interpolation=cv.INTER_AREA)
    img = (img * 0.78).astype(np.uint8)                   # etwas dunkler, damit die Markierungen lesbar sind
    canvas[y:y + size, x:x + size] = img
    scale = (size - 1) / 2 / diag.extent
    c = (size - 1) / 2

    def px(bx_: float, by_: float) -> tuple[int, int]:
        return int(round(x + c + bx_ * scale)), int(round(y + c - by_ * scale))

    for radius in diag.rings:                            # berechnetes Raster
        cv.circle(canvas, px(0, 0), int(round(radius * scale)), (150, 150, 150), 1, cv.LINE_AA)
    for k in range(20):                                  # Segmentgrenzen vom Single-Bull bis zum Doppelring
        a = math.radians(99 - 18 * k)
        r0 = diag.segment_inner
        cv.line(canvas, px(r0 * math.cos(a), r0 * math.sin(a)), px(math.cos(a), math.sin(a)),
                (110, 110, 110), 1, cv.LINE_AA)
    colors = {"verwendet": OK, "verworfen": DANGER, "unsicher": DIM}
    t = max(1, int(2 * unit))
    for name, bx_, by_, conf, status in diag.refs:       # Referenzpunkte mit Sicherheit
        p = px(bx_, by_)
        color = colors.get(status, DIM)
        if status == "verworfen":
            crosshair(canvas, *p, int(6 * unit), 0, color, t)
        else:
            marker(canvas, *p, max(3, int(5 * unit)), color, t)
        if math.hypot(bx_, by_) < 0.2:                   # Mitte: Beschriftung schräg darüber, nicht auf die Spitze
            tag(canvas, text, f"{conf:.2f}", p[0] - int(10 * unit), p[1] - int(10 * unit), s_small, color, "rb")
            continue
        right = bx_ >= 0
        dx = int(10 * unit) if right else -int(10 * unit)
        tag(canvas, text, f"{conf:.2f}", p[0] + dx, p[1], s_small, color, "lm" if right else "rm")
    for bx_, by_, conf, chosen in diag.tips:             # Spitzen (alle Kandidaten)
        p = px(bx_, by_)
        color = WARN if chosen else MUTED
        crosshair(canvas, *p, int(10 * unit), int(3 * unit), color, t)
        tag(canvas, text, f"Spitze {conf:.2f}", p[0] + int(12 * unit), p[1] + int(18 * unit), s_small, color,
            "lb", "semibold" if chosen else "regular")
    return size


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

    def rows(self, sigma: float, sigma_source: str) -> list[tuple[str, str]]:
        rows = [("Würfe", f"{self.throws}  (gemessen {self.measured})")]
        if self.aimed:
            last = self.distances[-10:]
            rows += [("Im Zielfeld", f"{self.in_field} / {self.aimed}  ({self.in_field / self.aimed:.0%})"),
                     ("Ø Abstand (letzte 10)", f"{sum(last) / len(last):.0f} mm"),
                     ("Beste Serie", f"{self.best_streak}")]
        rows.append(("Streuung σ", f"{sigma:.1f} mm  ({sigma_source})"))
        return rows

    def lines(self, sigma: float, sigma_source: str) -> list[str]:
        return [f"{k}: {v}" for k, v in self.rows(sigma, sigma_source)]


# --- Physik für die Anzeige ---

def speed_for_hit(distance_m: float, angle_deg: float, height_m: float) -> float | None:
    """Abschussgeschwindigkeit, bei der der Dart unter angle_deg in distance_m Entfernung height_m steigt."""
    t = math.radians(angle_deg)
    rise = distance_m * math.tan(t) - height_m
    if rise <= 0:
        return None
    return math.sqrt(G * distance_m ** 2 / (2 * math.cos(t) ** 2 * rise))
