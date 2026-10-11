"""Fenster der Steuerung: Kamerabild, Projektion, automatisches Zielen, Auslösen.

Die Maschine macht alles selbst (Wunsch vom 11.10.2026):

- Beim Start fährt sie die Referenzfahrt, falls nötig.
- Sie zielt selbst: Referenzschuss aufs Bull, Probeschüsse, danach aufs
  Ziel (Bull oder ein Punkt, den ich ins Kamerabild klicke).
- Nach jedem Wurf misst sie, lernt und fährt sofort auf die neue Position.

Ich lade, spanne, drücke die Leertaste (Countdown, jede Taste bricht ab) und
ziehe den Dart wieder.

Im Bild zeigt die **Projektion**, wo der Dart im Mittel landen wird (Punkt)
und in welchem Bereich die meisten Würfe landen (Kreis, 2 σ).

Tasten:
  Leertaste             Auslösen: Countdown, jede Taste bricht ab
  Mausklick ins Bild    neues Ziel
  X oder Esc            Not-Stopp
  Q                     beenden
  Notbehelf: Pfeile / A D W S Achsen von Hand, H Referenzfahrt

OpenCV kann in Bilder nur ASCII-Text schreiben, deshalb steht im Fenster
«ae» statt «ä» usw.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import cv2 as cv
import numpy as np

from .aiming import AimController, AimPhase
from .camera import ShotResult
from .config import ControlConfig
from .machine import Machine
from .sequence import Phase, ShotSequence
from .throwlog import ThrowLog, ThrowRow

WINDOW = "Dartwurfmaschine - Steuerung"
VIEW_W, VIEW_H = 1280, 720
KEY_LEFT, KEY_UP, KEY_RIGHT, KEY_DOWN = 2424832, 2490368, 2555904, 2621440   # cv.waitKeyEx unter Windows
KEY_ESC, KEY_SPACE = 27, 32
HELP = ("Leertaste: Ausloesen   Klick ins Bild: Ziel   X/Esc: NOT-STOPP   Q: Ende   "
        "(Notbehelf: Pfeile, A/D/W/S, H)")
BOARD_REFRESH_SECONDS = 20.0     # Lage der Scheibe im Bild so oft neu bestimmen (im Hintergrund)
_ASCII = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue",
                        "«": '"', "»": '"', "–": "-", "→": "->", "×": "x", "σ": "s", "±": "+/-"})

WHITE, YELLOW, RED, GREEN = (255, 255, 255), (0, 220, 255), (60, 60, 255), (90, 220, 90)
CYAN, MAGENTA, GRAY = (255, 220, 0), (255, 0, 255), (190, 190, 190)


def ascii_text(text: str) -> str:
    return text.translate(_ASCII).encode("ascii", errors="replace").decode("ascii")


def fit_scale(image: np.ndarray) -> float:
    h, w = image.shape[:2]
    return min(VIEW_W / w, VIEW_H / h, 1.0)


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


class Station:
    def __init__(self, machine: Machine, camera, config: ControlConfig, log: ThrowLog,
                 session_dir: Path, aim: AimController | None = None, auto: bool = True,
                 show: bool = True, clock=time.monotonic):
        self.machine = machine
        self.camera = camera
        self.config = config
        self.log = log
        self.session_dir = session_dir
        self.aim = aim or AimController(config)
        self.auto = auto                       # selbst referenzieren und zielen
        self.show = show                       # False: kein Fenster (automatische Tests)
        self.clock = clock
        self.sequence = ShotSequence(config.countdown_seconds, config.camera.settle_seconds)
        self.notice = ""
        self.result_lines: list[tuple[str, tuple[int, int, int]]] = []
        self.throw_number = 0
        self.hits: list[tuple[float, float]] = []
        self.aim_needed = True                 # nach Start, Referenzfahrt, Messung, neuem Ziel
        self.paused = False                    # nach Not-Stopp: nichts mehr selbst fahren, bis Leertaste
        self._home_requested = False
        self._seen_restarts = machine.restarts if hasattr(machine, "restarts") else 0
        self._shot_warning = ""
        self._image = np.full((VIEW_H, VIEW_W, 3), 60, np.uint8)
        self._scale = 1.0
        self._last_board_refresh = 0.0

    # --- Hauptschleife ---

    def run(self) -> None:
        cv.namedWindow(WINDOW, cv.WINDOW_AUTOSIZE)
        cv.setMouseCallback(WINDOW, self._on_mouse)
        try:
            while True:
                self._read_frame()
                now = self.clock()
                self.step(now)
                cv.imshow(WINDOW, self._draw(now))
                key = cv.waitKeyEx(15)
                if key != -1 and self._handle_key(key, self.clock()) == "quit":
                    break
                if cv.getWindowProperty(WINDOW, cv.WND_PROP_VISIBLE) < 1:
                    break
        finally:
            try:
                cv.destroyWindow(WINDOW)
            except cv.error:    # schon mit dem X des Fensters geschlossen
                pass

    def step(self, now: float) -> None:
        """Alles, was ohne Taste passiert: Schussablauf, Referenzfahrt, Zielen."""
        m = self.machine
        fire_error = (m.error or m.fire_problem) if self.sequence.phase == Phase.FIRING else None
        action = self.sequence.tick(now, m.fired, fire_error)
        if action == "fire":
            m.fire()
        elif action == "measure":
            self._measure()
        if m.restarts != self._seen_restarts:  # Arduino neu gestartet: wieder selbst referenzieren
            self._seen_restarts = m.restarts
            self._home_requested = False
            self.aim_needed = True
        if not self.auto or self.paused or self.sequence.phase != Phase.IDLE:
            return
        known = all(s.degrees is not None for s in m.axes.values())
        if known and not m.referenced and not self._home_requested and m.idle:
            self._home_requested = True
            self.aim_needed = True
            self.notice = "Referenzfahrt startet automatisch ..."
            m.home()
        elif m.referenced and self.aim_needed and m.idle:
            self.aim_needed = False
            pan, tilt, note = self.aim.aim()
            m.move_to(pan, tilt)
            self.notice = note or f"Ziele auf {self.aim.target[0]}."
        if self.camera is not None and now - self._last_board_refresh > BOARD_REFRESH_SECONDS and m.idle:
            self._last_board_refresh = now
            self.camera.refresh_board_async()

    def _read_frame(self) -> None:
        if self.camera is None:
            return
        image = self.camera.read()
        if image is not None:
            self._image = image

    # --- Maus und Tasten ---

    def _on_mouse(self, event: int, x: int, y: int, flags: int, param) -> None:
        if event == cv.EVENT_LBUTTONDOWN:
            self.click(x / self._scale, y / self._scale)

    def click(self, x_px: float, y_px: float) -> None:
        """Mausklick ins Kamerabild (Pixel des Originalbilds): neues Ziel."""
        if self.sequence.phase == Phase.COUNTDOWN:   # wie jede Taste: abbrechen
            self.sequence.abort()
            return
        if self.sequence.phase != Phase.IDLE:
            self.notice = "Bitte warten, Schuss laeuft."
            return
        if self.camera is None:
            self.notice = "Ohne Kamera kann kein Ziel angeklickt werden."
            return
        point = self.camera.board_point(x_px, y_px)
        if point is None:
            self.notice = "Scheibe noch nicht erkannt, Ziel kann nicht gesetzt werden."
            return
        name = self.camera.field_name(*point)
        self.notice = self.aim.set_user_target(name, point)
        self.aim_needed = True

    def _handle_key(self, key: int, now: float) -> str | None:
        ch = chr(key).lower() if 0 <= key < 256 else ""
        stop = key == KEY_ESC or ch == "x"
        if self.sequence.phase == Phase.COUNTDOWN:   # jede Taste bricht ab
            self.sequence.abort()
            if stop:
                self._emergency_stop()
            return None
        if stop:
            self._emergency_stop()
            return None
        if self.sequence.phase != Phase.IDLE:        # auch Q wartet, sonst geht die Messung verloren
            self.notice = "Bitte warten, Schuss laeuft."
            return None
        if ch == "q":
            return "quit"
        if self.paused and key == KEY_SPACE:
            self.paused = False
            self._home_requested = False
            self.aim_needed = True
            self.notice = "Weiter: Die Maschine zielt neu. Danach Leertaste zum Ausloesen."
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
            self.paused = False
            self._home_requested = True
            self.aim_needed = True
        elif key == KEY_SPACE:
            self._start_shot()
        return None

    def _emergency_stop(self) -> None:
        self.machine.emergency_stop()
        self.paused = True
        self.notice = "NOT-STOPP. Leertaste: weitermachen (die Maschine zielt dann neu)."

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
        self.sequence.start(self.clock(), warning)

    # --- Messen und Lernen nach dem Schuss ---

    def _measure(self) -> None:
        self.throw_number += 1
        pan, tilt = self.machine.axes["Pan"], self.machine.axes["Tilt"]
        if self.camera is not None:
            self._show_wait("Messe den Treffer ...")
            result = self.camera.measure_shot()
        else:
            result = ShotResult(False, "Ohne Kamera, keine Messung.")
        target_name, target_mm = self.aim.target
        hit = (result.x_mm, result.y_mm) if result.ok else None
        correction = self.aim.record(pan.degrees, tilt.degrees, hit)
        if hit is not None:
            self.hits.append(hit)
        image = ""
        if result.control_image is not None:
            try:
                image = str(result.control_image.relative_to(self.session_dir))
            except ValueError:
                image = str(result.control_image)
        row = ThrowRow(self.throw_number, pan.degrees, pan.steps, tilt.degrees, tilt.steps, result.ok,
                       result.message, result.field, result.x_mm, result.y_mm, target_name, target_mm,
                       self._shot_warning, "; ".join(result.warnings), image, correction.phase,
                       correction.predicted, correction.gain, correction.outlier, correction.text)
        self.log.add(row)
        self._save_model()
        self.sequence.message = ""
        if result.ok:
            dev = row.deviation_mm
            lines = [(f"Wurf {row.number}: {result.field}  x = {result.x_mm:+.1f} mm  y = {result.y_mm:+.1f} mm"
                      f"   (Ziel {target_name}: dx {dev[0]:+.1f}  dy {dev[1]:+.1f})", GREEN)]
        else:
            lines = [(f"Wurf {row.number}: {result.message}", YELLOW)]
        lines.append((correction.text, YELLOW if correction.outlier else WHITE))
        lines += [(w, YELLOW) for w in result.warnings]
        self.result_lines = lines
        for text, _ in lines:
            print(text)
        self.aim_needed = True                 # sofort auf die neue Position (Entscheid 11.10.2026)

    def _save_model(self) -> None:
        data = self.aim.model.to_dict()
        data["phase"] = self.aim.phase_text()
        data["physik"] = {"startwinkel_pan_tilt_grad": [round(self.aim.guess.pan_degrees, 3),
                                                        round(self.aim.guess.tilt_degrees, 3)],
                          "abschusswinkel_ueber_waagrecht_grad": round(self.aim.guess.angle_above_level, 2),
                          "seitlich_mm_pro_grad": round(self.aim.guess.side_mm_per_degree, 2),
                          "hoehe_mm_pro_grad": round(self.aim.guess.height_mm_per_degree, 2)}
        (self.session_dir / "modell.json").write_text(json.dumps(data, indent=2, ensure_ascii=False),
                                                      encoding="utf-8")

    # --- Zeichnen ---

    def _planned_angles(self) -> tuple[float, float] | None:
        """Winkel, mit denen der nächste Wurf fliegt (Sollwert, sonst aktuelle Stellung)."""
        values = []
        for axis in ("Pan", "Tilt"):
            s = self.machine.axes[axis]
            value = s.target if s.target is not None else s.degrees
            if value is None:
                return None
            spec = self.config.axes[axis]
            values.append(spec.to_degrees(spec.reachable_steps(value)))
        return values[0], values[1]

    def _draw_projection(self, view: np.ndarray) -> list[tuple[str, tuple[int, int, int]]]:
        """Ziel, erwarteter Treffer mit Streukreis und bisherige Treffer ins Bild zeichnen."""
        lines = []
        angles = self._planned_angles()
        if angles is None or not self.machine.referenced:
            return lines
        predicted = self.aim.model.predict(*angles)
        radius = 2 * self.aim.model.prediction_uncertainty
        target_name, target = self.aim.target
        lines.append((f"Erwartet: x {predicted[0]:+.0f} mm  y {predicted[1]:+.0f} mm  "
                      f"(ca. 86 % landen im Kreis, Radius {radius:.0f} mm)", MAGENTA))
        if self.camera is None:
            return lines
        f = self._scale
        a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        circle = predicted + radius * np.column_stack([np.cos(a), np.sin(a)])
        pts = self.camera.image_points(np.vstack([[target], [predicted], circle, self.hits or np.empty((0, 2))]))
        if pts is None:
            lines.append(("Scheibe im Bild noch nicht erkannt (Projektion folgt)", YELLOW))
            return lines
        pts = pts * f
        tx, ty = pts[0]
        for dx, dy in ((1, 0), (0, 1)):
            cv.line(view, (round(tx - 14 * dx), round(ty - 14 * dy)), (round(tx + 14 * dx), round(ty + 14 * dy)),
                    CYAN, 2, cv.LINE_AA)
        cv.circle(view, (round(tx), round(ty)), 6, CYAN, 1, cv.LINE_AA)
        cv.polylines(view, [np.round(pts[2:50]).astype(np.int32)], True, MAGENTA, 2, cv.LINE_AA)
        cv.circle(view, tuple(np.round(pts[1]).astype(int)), 5, MAGENTA, -1, cv.LINE_AA)
        for i, (x, y) in enumerate(pts[50:]):
            last = i == len(self.hits) - 1
            cv.circle(view, (round(x), round(y)), 5 if last else 3, GREEN if last else GRAY, -1, cv.LINE_AA)
        return lines

    def _status_lines(self) -> list[tuple[str, tuple[int, int, int]]]:
        m = self.machine
        lines = [(self.aim.phase_text(), CYAN), (f"Ziel: {self.aim.target[0]}", CYAN)]
        for axis in ("Pan", "Tilt"):
            s = m.axes[axis]
            if s.degrees is None:
                lines.append((f"{axis}: unbekannt", WHITE))
                continue
            text = f"{axis}: {s.degrees:6.2f} Grad ({s.steps} Schritte)"
            if s.target is not None and self.config.axes[axis].reachable_steps(s.target) != s.steps:
                text += f"   faehrt auf {s.target:.2f}"
            lines.append((text, WHITE))
        if self.paused:
            lines.append(("PAUSE nach Not-Stopp: Leertaste = weitermachen", RED))
        if not m.referenced:
            lines.append(("NICHT referenziert", YELLOW))
        lines.append(("Maschine: steht" if m.idle else "Maschine: faehrt ...", WHITE))
        if self.camera is None:
            lines.append(("Ohne Kamera", YELLOW))
        lines.append((m.error or m.message, RED if m.error else WHITE))
        lines.append((self.notice, YELLOW))
        lines.append((self.sequence.message, WHITE))
        return lines

    def _draw(self, now: float) -> np.ndarray:
        self._scale = fit_scale(self._image)
        view = self._image if self._scale == 1.0 else cv.resize(
            self._image, None, fx=self._scale, fy=self._scale, interpolation=cv.INTER_AREA)
        view = view.copy()
        projection = self._draw_projection(view)
        text_lines(view, self._status_lines() + projection + self.result_lines)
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
        if not self.show:
            return
        view = self._draw(self.clock())
        h, w = view.shape[:2]
        text_lines(view, [(text, YELLOW)], origin=(w // 2 - 250, h // 2), scale=0.8)
        cv.imshow(WINDOW, view)
        cv.waitKey(1)
