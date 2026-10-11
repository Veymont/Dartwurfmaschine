"""Fenster der Steuerung: Kamerabild, Stellung der Achsen, Handbetrieb, Auslösen.

Tasten:
  Pfeile links/rechts   Pan -/+ fein (1 Mikroschritt = 0.225 Grad)
  Pfeile hoch/runter    Tilt +/- fein (0.1 Grad)
  A / D                 Pan -/+ grob (1 Grad)
  W / S                 Tilt +/- grob (1 Grad)
  H                     Referenzfahrt (home)
  Leertaste             Auslösen: Countdown, jede Taste bricht ab
  X oder Esc            Not-Stopp
  Q                     beenden

OpenCV kann in Bilder nur ASCII-Text schreiben, deshalb steht im Fenster
«ae» statt «ä» usw.
"""

from __future__ import annotations

import time
from pathlib import Path

import cv2 as cv
import numpy as np

from .camera import Camera, ShotResult
from .config import ControlConfig
from .machine import Machine
from .sequence import Phase, ShotSequence
from .throwlog import ThrowLog, ThrowRow

WINDOW = "Dartwurfmaschine - Steuerung"
VIEW_W, VIEW_H = 1280, 720
KEY_LEFT, KEY_UP, KEY_RIGHT, KEY_DOWN = 2424832, 2490368, 2555904, 2621440   # cv.waitKeyEx unter Windows
KEY_ESC, KEY_SPACE = 27, 32
HELP = ("Pfeile: fein   A/D W/S: grob   H: Referenzfahrt   Leertaste: Ausloesen   "
        "X/Esc: NOT-STOPP   Q: Ende")
_ASCII = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue",
                        "«": '"', "»": '"', "–": "-", "→": "->", "×": "x"})


def ascii_text(text: str) -> str:
    return text.translate(_ASCII).encode("ascii", errors="replace").decode("ascii")


def fit(image: np.ndarray) -> np.ndarray:
    h, w = image.shape[:2]
    scale = min(VIEW_W / w, VIEW_H / h, 1.0)
    return image if scale == 1.0 else cv.resize(image, (round(w * scale), round(h * scale)),
                                                interpolation=cv.INTER_AREA)


def text_lines(img: np.ndarray, lines: list[tuple[str, tuple[int, int, int]]], origin=(10, 10),
               scale: float = 0.6) -> None:
    """Textzeilen mit halbdurchsichtigem dunklem Hintergrund."""
    lines = [(ascii_text(t), c) for t, c in lines if t]
    if not lines:
        return
    line_h = int(30 * scale / 0.6)
    width = max(cv.getTextSize(t, cv.FONT_HERSHEY_SIMPLEX, scale, 1)[0][0] for t, _ in lines) + 16
    x, y = max(0, origin[0]), max(0, origin[1])
    h = line_h * len(lines) + 8
    roi = img[y:y + h, x:x + width]
    roi[:] = (roi * 0.35).astype(img.dtype)
    for i, (t, color) in enumerate(lines):
        cv.putText(img, t, (x + 8, y + line_h * (i + 1) - 4), cv.FONT_HERSHEY_SIMPLEX, scale, color, 1,
                   cv.LINE_AA)


WHITE, YELLOW, RED, GREEN = (255, 255, 255), (0, 220, 255), (60, 60, 255), (90, 220, 90)


class Station:
    def __init__(self, machine: Machine, camera: Camera | None, config: ControlConfig, log: ThrowLog,
                 session_dir: Path):
        self.machine = machine
        self.camera = camera
        self.config = config
        self.log = log
        self.session_dir = session_dir
        self.sequence = ShotSequence(config.countdown_seconds, config.camera.settle_seconds)
        self.target_name = camera.target_name if camera else ""
        self.target_mm = camera.target_mm if camera else None
        self.notice = ""
        self.result_lines: list[tuple[str, tuple[int, int, int]]] = []
        self.throw_number = 0
        self._shot_warning = ""
        self._image = np.full((VIEW_H, VIEW_W, 3), 60, np.uint8)

    # --- Hauptschleife ---

    def run(self) -> None:
        cv.namedWindow(WINDOW, cv.WINDOW_AUTOSIZE)
        try:
            while True:
                self._read_frame()
                now = time.monotonic()
                fire_error = self.machine.error if self.sequence.phase == Phase.FIRING else None
                action = self.sequence.tick(now, self.machine.fired, fire_error)
                if action == "fire":
                    self.machine.fire()
                elif action == "measure":
                    self._measure()
                cv.imshow(WINDOW, self._draw(now))
                key = cv.waitKeyEx(15)
                if key != -1 and self._handle_key(key, time.monotonic()) == "quit":
                    break
                if cv.getWindowProperty(WINDOW, cv.WND_PROP_VISIBLE) < 1:
                    break
        finally:
            try:
                cv.destroyWindow(WINDOW)
            except cv.error:    # schon mit dem X des Fensters geschlossen
                pass

    def _read_frame(self) -> None:
        if self.camera is None:
            return
        image = self.camera.read()
        if image is not None:
            self._image = image

    # --- Tasten ---

    def _handle_key(self, key: int, now: float) -> str | None:
        ch = chr(key).lower() if 0 <= key < 256 else ""
        stop = key == KEY_ESC or ch == "x"
        if self.sequence.phase == Phase.COUNTDOWN:   # jede Taste bricht ab
            self.sequence.abort()
            if stop:
                self.machine.emergency_stop()
            return None
        if stop:
            self.machine.emergency_stop()
            return None
        if ch == "q":
            return "quit"
        if self.sequence.phase != Phase.IDLE:
            self.notice = "Bitte warten, Schuss laeuft."
            return None
        jog = self.config.jog
        moves = {KEY_LEFT: ("Pan", -jog.pan_fine), KEY_RIGHT: ("Pan", jog.pan_fine),
                 KEY_UP: ("Tilt", jog.tilt_fine), KEY_DOWN: ("Tilt", -jog.tilt_fine),
                 ord("a"): ("Pan", -jog.pan_coarse), ord("d"): ("Pan", jog.pan_coarse),
                 ord("w"): ("Tilt", jog.tilt_coarse), ord("s"): ("Tilt", -jog.tilt_coarse)}
        code = ord(ch) if ch else key
        if code in moves:
            self.machine.jog(*moves[code])
        elif ch == "h":
            self.machine.home()
        elif key == KEY_SPACE:
            self._start_shot()
        return None

    def _start_shot(self) -> None:
        problem = self.machine.ready_to_fire()
        if problem:
            self.notice = f"Nicht bereit: {problem}"
            return
        warning = None
        if self.camera is not None and self.config.camera.check_empty_board:
            self._show_wait("Pruefe, ob noch ein Dart in der Scheibe steckt ...")
            has_dart = self.camera.dart_in_board()
            if has_dart:
                warning = "ACHTUNG: Die Kamera sieht noch einen Dart in der Scheibe!"
            elif has_dart is None:
                warning = "Hinweis: Scheibe nicht erkannt, Pruefung nicht moeglich."
        self._shot_warning = warning or ""
        self.notice = ""
        self.sequence.start(time.monotonic(), warning)

    # --- Messen nach dem Schuss ---

    def _measure(self) -> None:
        self.throw_number += 1
        pan, tilt = self.machine.axes["Pan"], self.machine.axes["Tilt"]
        if self.camera is not None:
            self._show_wait("Messe den Treffer ...")
            result = self.camera.measure_shot()
        else:
            result = ShotResult(False, "Ohne Kamera, keine Messung.")
        image = ""
        if result.control_image is not None:
            image = str(result.control_image.relative_to(self.session_dir))
        row = ThrowRow(self.throw_number, pan.degrees, pan.steps, tilt.degrees, tilt.steps, result.ok,
                       result.message, result.field, result.x_mm, result.y_mm, self.target_name,
                       self.target_mm, self._shot_warning, "; ".join(result.warnings), image)
        self.log.add(row)
        self.sequence.message = ""
        if result.ok:
            text = f"Wurf {row.number}: {result.field}  x = {result.x_mm:+.1f} mm  y = {result.y_mm:+.1f} mm"
            dev = row.deviation_mm
            lines = [(text, GREEN)]
            if dev is not None:
                lines.append((f"Abweichung zum Ziel {self.target_name}: dx = {dev[0]:+.1f} mm  "
                              f"dy = {dev[1]:+.1f} mm", GREEN))
        else:
            text = f"Wurf {row.number}: {result.message}"
            lines = [(text, YELLOW)]
        lines += [(w, YELLOW) for w in result.warnings]
        self.result_lines = lines
        print(text)
        # Hier kommt mit Schritt S4 die Korrektur dazu: neue Winkel berechnen und
        # sofort hinfahren (Entscheid 11.10.2026).

    # --- Zeichnen ---

    def _status_lines(self) -> list[tuple[str, tuple[int, int, int]]]:
        m = self.machine
        lines = []
        for axis in ("Pan", "Tilt"):
            s = m.axes[axis]
            if s.degrees is None:
                lines.append((f"{axis}: unbekannt", WHITE))
                continue
            text = f"{axis}: {s.degrees:6.2f} Grad ({s.steps} Schritte)"
            if s.target is not None and self.config.axes[axis].to_steps(s.target) != s.steps:
                text += f"   faehrt auf {s.target:.2f}"
            lines.append((text, WHITE))
        lines.append(("Referenziert: ja" if m.referenced else "NICHT referenziert: H druecken",
                      GREEN if m.referenced else YELLOW))
        lines.append(("Maschine: steht" if m.idle else "Maschine: faehrt ...", WHITE))
        if self.target_name:
            lines.append((f"Ziel: {self.target_name}", WHITE))
        if self.camera is None:
            lines.append(("Ohne Kamera", YELLOW))
        lines.append((m.error or m.message, RED if m.error else WHITE))
        lines.append((self.notice, YELLOW))
        lines.append((self.sequence.message, WHITE))
        return lines + self.result_lines

    def _draw(self, now: float) -> np.ndarray:
        view = fit(self._image).copy()
        text_lines(view, self._status_lines())
        h, w = view.shape[:2]
        text_lines(view, [(HELP, WHITE)], origin=(10, h - 40), scale=0.5)
        if self.sequence.phase == Phase.COUNTDOWN:
            n = str(self.sequence.remaining(now))
            size = cv.getTextSize(n, cv.FONT_HERSHEY_SIMPLEX, 8, 16)[0]
            cv.putText(view, n, ((w - size[0]) // 2, (h + size[1]) // 2), cv.FONT_HERSHEY_SIMPLEX, 8,
                       RED, 16, cv.LINE_AA)
            extra = [("Jede Taste bricht ab", WHITE)]
            if self.sequence.warning:
                extra.insert(0, (self.sequence.warning, YELLOW))
            text_lines(view, extra, origin=(w // 2 - 260, h // 2 + size[1] // 2 + 30), scale=0.8)
        return view

    def _show_wait(self, text: str) -> None:
        view = self._draw(time.monotonic())
        h, w = view.shape[:2]
        text_lines(view, [(text, YELLOW)], origin=(w // 2 - 250, h // 2), scale=0.8)
        cv.imshow(WINDOW, view)
        cv.waitKey(1)
