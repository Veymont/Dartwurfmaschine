"""Hilfsfunktionen für die Fenster (Anzeige, Text, Tastatur)."""

from __future__ import annotations

import cv2 as cv
import numpy as np

from .overlay import ascii_text

MAX_WIDTH, MAX_HEIGHT = 1500, 860   # grösste Fenstergrösse, passt auf einen Full-HD-Bildschirm
FONT = cv.FONT_HERSHEY_SIMPLEX
KEY_ENTER = (13, 10)
KEY_ESC = 27
KEY_BACKSPACE = 8


def fit(image: np.ndarray, max_w: int = MAX_WIDTH, max_h: int = MAX_HEIGHT) -> tuple[np.ndarray, float]:
    """Verkleinert ein Bild auf Bildschirmgrösse. Gibt das Bild und den Massstab zurück."""
    h, w = image.shape[:2]
    scale = min(1.0, max_w / w, max_h / h)
    if scale < 1.0:
        image = cv.resize(image, (round(w * scale), round(h * scale)), interpolation=cv.INTER_AREA)
    return image, scale


def text_box(img: np.ndarray, lines: list[str], origin: tuple[int, int] = (10, 10),
             scale: float = 0.6, color=(255, 255, 255)) -> None:
    """Schreibt Textzeilen mit dunklem Hintergrund ins Bild (nur ASCII, Umlaute als ae, oe, ue)."""
    lines = [ascii_text(s) for s in lines]
    if not lines:
        return
    line_h = int(28 * scale / 0.6)
    width = max(cv.getTextSize(s, FONT, scale, 1)[0][0] for s in lines) + 16
    x, y = origin
    h, w = img.shape[:2]
    x1, y1 = min(w, x + width), min(h, y + line_h * len(lines) + 10)
    roi = img[y:y1, x:x1]
    roi[:] = (roi * 0.3).astype(np.uint8)
    for i, s in enumerate(lines):
        cv.putText(img, s, (x + 8, y + line_h * (i + 1) - 4), FONT, scale, color, 1, cv.LINE_AA)


def wait_key(delay: int = 0) -> int:
    """Wartet auf eine Taste und gibt ihren Code zurück (-1, wenn keine gedrückt wurde)."""
    key = cv.waitKey(delay)
    return -1 if key == -1 else key & 0xFF


def window_closed(name: str) -> bool:
    try:
        return cv.getWindowProperty(name, cv.WND_PROP_VISIBLE) < 1
    except cv.error:
        return True


def read_number(window: str, image: np.ndarray, prompt: str) -> int | None:
    """Lässt im Fenster eine Zahl eintippen (Enter bestätigt, Esc oder leer = keine Angabe)."""
    typed = ""
    while True:
        view = image.copy()
        text_box(view, [prompt, f"> {typed}_", "Enter: bestaetigen   Esc: ueberspringen"],
                 origin=(10, view.shape[0] - 110), scale=0.7)
        cv.imshow(window, view)
        key = wait_key(0)
        if key in KEY_ENTER:
            return int(typed) if typed else None
        if key == KEY_ESC or window_closed(window):
            return None
        if key == KEY_BACKSPACE:
            typed = typed[:-1]
        elif ord("0") <= key <= ord("9") and len(typed) < 3:
            typed += chr(key)
