"""Fenster der Steuerung: Kamerabild, Projektion, automatisches Zielen, Auslösen.

Die Maschine macht alles selbst (Wunsch vom 11.10.2026):

- Beim Start fährt sie die Referenzfahrt, falls nötig.
- Sie zielt selbst: Referenzschuss aufs Bull, Probeschüsse, danach aufs
  Ziel (Bull oder ein Punkt, den ich ins Kamerabild klicke).
- Nach jedem Wurf misst sie, lernt und fährt sofort auf die neue Position.
- Ab und zu kontrolliert sie am Endschalter, ob Pan Schritte verloren hat
  (Schrittverlust-Wächter).

Ich lade, spanne, drücke die Leertaste (Countdown, jede Taste bricht ab) und
ziehe den Dart wieder.

Findet die Kamera den Dart nicht, erscheint ein grosser roter Hinweis:
Leertaste = nochmals schiessen (gleiche Einstellung), M = nochmals messen.

Das Fenster füllt den Bildschirm: links das Kamerabild mit der Projektion
(wo der Dart im Mittel landen wird, Kreis = Bereich für ca. 86 % der Würfe),
rechts Status, Statistik und Flugbahn (dashboard.py).

Tasten:
  Leertaste             Auslösen: Countdown, jede Taste bricht ab
  Mausklick ins Bild    neues Ziel
  M                     nochmals messen (nach «Kein Dart erkannt»)
  X oder Esc            Not-Stopp
  V                     Ton und Ansage aus/ein (oder Klick auf das Lautsprecher-Symbol)
  C                     Kamera bewusst umgestellt (Raster-Wächter des Kamerateils neu starten)
  K                     neu kalibrieren (Referenzschuss + Probeschüsse)
  F                     Vollbild ein/aus
  Q                     beenden
  Notbehelf: Pfeile / A D W S Achsen von Hand, H Referenzfahrt
"""

from __future__ import annotations

import csv
import json
import math
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import cv2 as cv
import numpy as np

from . import dashboard as db
from .aiming import AimController, AimPhase
from .camera import ShotResult
from .config import ControlConfig
from .dashboard import ascii_text  # noqa: F401  (für Tests und andere Module)
from .machine import Machine
from .sequence import Phase, ShotSequence
from .sound import Sound, field_words
from .throwlog import ThrowLog, ThrowRow

WINDOW = "Dartwurfmaschine - Steuerung"
KEY_LEFT, KEY_UP, KEY_RIGHT, KEY_DOWN = 2424832, 2490368, 2555904, 2621440   # cv.waitKeyEx unter Windows
KEY_ESC, KEY_SPACE = 27, 32
HELP = ("Leertaste: Ausloesen  Klick: Ziel  M: nochmals messen  X/Esc: NOT-STOPP  V: Ton  "
        "C: Kamera umgestellt  K: neu kalibrieren  F: Vollbild  Q: Ende")
BOARD_REFRESH_SECONDS = 20.0     # Lage der Scheibe im Bild so oft neu bestimmen (im Hintergrund)
BULL_HEIGHT_M = 1.73             # Höhe der Bullmitte über dem Boden, nur für die Zeichnung der Flugbahn


@dataclass
class PendingShot:
    """Schuss, bei dem die Kamera den Dart nicht gefunden hat (wartet auf Retry oder neue Messung)."""
    pan: float
    tilt: float
    pan_steps: int
    tilt_steps: int
    result: ShotResult
    target_name: str
    target_mm: tuple[float, float]
    warning: str


class Station:
    def __init__(self, machine: Machine, camera, config: ControlConfig, log: ThrowLog,
                 session_dir: Path, aim: AimController | None = None, auto: bool = True,
                 show: bool = True, clock=time.monotonic, layout: db.Layout | None = None,
                 calibration_path: Path | None = None):
        self.machine = machine
        self.camera = camera
        self.config = config
        self.log = log
        self.session_dir = session_dir
        self.aim = aim or AimController(config)
        self.auto = auto                       # selbst referenzieren und zielen
        self.show = show                       # False: kein Fenster (automatische Tests)
        self.clock = clock
        self.layout = layout or db.Layout(1920, 1040)
        self.fullscreen = config.fullscreen
        self.sequence = ShotSequence(config.countdown_seconds, config.camera.settle_seconds)
        self.stats = db.ThrowStats()
        self.notice = ""
        self.last_shot: list[tuple[str, tuple[int, int, int]]] = []
        self.throw_number = 0
        self.hits: list[tuple[float, float]] = []
        self.aim_needed = True                 # nach Start, Referenzfahrt, Messung, neuem Ziel
        self.paused = False                    # nach Not-Stopp: nichts mehr selbst fahren, bis Leertaste
        self.pending: PendingShot | None = None
        self._home_requested = False
        self._seen_restarts = getattr(machine, "restarts", 0)
        self._seen_checks = getattr(machine, "checks_done", 0)
        self._aimed_since_check = 0
        self._shot_warning = ""
        self._image = np.full((1080, 1920, 3), 60, np.uint8)
        self._view = (1.0, 0, 0)               # Massstab und Verschiebung des Kamerabilds im Fenster
        self._last_board_refresh = -BOARD_REFRESH_SECONDS
        self.sound = Sound(enabled=config.sound and show)
        self.calibration_path = calibration_path   # hier wird die fertige Kalibrierung gespeichert
        self._last_count: int | None = None   # zuletzt angezeigte Countdown-Zahl (für den Piepton)
        self._speaker_box = (0, 0, 0, 0)      # wo das Lautsprecher-Symbol im Fenster liegt

    # --- Hauptschleife ---

    def _open_window(self) -> None:
        self.layout = db.Layout(*db.screen_size(self.fullscreen))
        cv.namedWindow(WINDOW, cv.WINDOW_NORMAL)
        cv.resizeWindow(WINDOW, self.layout.width, self.layout.height)
        cv.moveWindow(WINDOW, 0, 0)
        cv.setWindowProperty(WINDOW, cv.WND_PROP_FULLSCREEN,
                             cv.WINDOW_FULLSCREEN if self.fullscreen else cv.WINDOW_NORMAL)
        cv.setMouseCallback(WINDOW, self._on_mouse)

    def run(self) -> None:
        self._open_window()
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
            self.sound.close()
            try:
                cv.destroyWindow(WINDOW)
            except cv.error:    # schon mit dem X des Fensters geschlossen
                pass

    def step(self, now: float) -> None:
        """Alles, was ohne Taste passiert: Schussablauf, Referenzfahrt, Kontrolle, Zielen."""
        m = self.machine
        fire_error = (m.error or m.fire_problem) if self.sequence.phase == Phase.FIRING else None
        action = self.sequence.tick(now, m.fired, fire_error)
        if self.sequence.phase == Phase.COUNTDOWN:   # Piepton bei 3, 2, 1
            count = self.sequence.remaining(now)
            if count != self._last_count:
                self._last_count = count
                self.sound.beep(880, 120)
        else:
            self._last_count = None
        if action == "fire":
            m.fire()
            self.sound.beep(1400, 300)
        elif action == "measure":
            self._measure()
        if m.restarts != self._seen_restarts:  # Arduino neu gestartet: wieder selbst referenzieren
            self._seen_restarts = m.restarts
            self._home_requested = False
            self.aim_needed = True
        if m.checks_done != self._seen_checks:  # Kontrolle fertig: protokollieren, neu zielen
            self._seen_checks = m.checks_done
            self._log_check()
            self.aim_needed = True
        if not self.auto or self.paused or self.pending or self.sequence.phase != Phase.IDLE:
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
            bx, by, bw, bh = self._speaker_box
            if bx <= x <= bx + bw and by <= y <= by + bh:
                self.toggle_sound()
                return
            f, ox, oy = self._view
            self.click((x - ox) / f, (y - oy) / f)

    def toggle_sound(self) -> None:
        on = self.sound.toggle()
        self.notice = "Ton und Ansage an." if on else "Ton und Ansage aus."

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
        if ch == "v":
            self.toggle_sound()
            return None
        if ch == "f" and self.show:
            self.fullscreen = not self.fullscreen
            cv.destroyWindow(WINDOW)
            self._open_window()
            return None
        if ch == "q":
            if self.pending:
                self._finish_pending()
            return "quit"
        if self.paused and key == KEY_SPACE:         # nach Not-Stopp: zuerst nur weitermachen, nie schiessen
            if self.pending:
                self._finish_pending()
            self.paused = False
            self._home_requested = False
            self.aim_needed = True
            self.notice = "Weiter: Die Maschine zielt neu. Danach Leertaste zum Ausloesen."
            return None
        if self.pending:
            if ch == "m":
                self._remeasure()
            elif key == KEY_SPACE:                   # Retry: Fehlwurf festhalten, gleich nochmals schiessen
                self._finish_pending()
                self._start_shot()
            else:
                self.notice = "Kein Dart erkannt: Leertaste = nochmals schiessen, M = nochmals messen."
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
        elif ch == "c" and self.camera is not None:
            self.camera.camera_moved()
            self.notice = "Kamera umgestellt: Raster-Waechter neu gestartet, Scheibe wird neu gesucht."
        elif ch == "k":
            self.aim.recalibrate()
            self.aim_needed = True
            self.notice = "Neu kalibrieren: Referenzschuss aufs Bull, dann Probeschuesse."
        elif key == KEY_SPACE:
            self._start_shot()
        return None

    def _emergency_stop(self) -> None:
        self.machine.emergency_stop()
        self.sound.say("Not-Stopp")
        self.paused = True
        self.notice = "NOT-STOPP. Leertaste: weitermachen (die Maschine zielt dann neu)."

    def _start_shot(self) -> None:
        if self.paused:                              # zweite Sicherung: nach Not-Stopp nie direkt schiessen
            self.notice = "Pause nach Not-Stopp: zuerst Leertaste = weitermachen."
            return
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
        pan, tilt = self.machine.axes["Pan"], self.machine.axes["Tilt"]
        if self.camera is not None:
            self._show_wait("Messe den Treffer ...")
            result = self.camera.measure_shot()
        else:
            result = ShotResult(False, "Ohne Kamera, keine Messung.")
        target_name, target_mm = self.aim.target
        shot = PendingShot(pan.degrees, tilt.degrees, pan.steps, tilt.steps, result, target_name, target_mm,
                           self._shot_warning)
        self.sequence.message = ""
        if not result.ok and self.camera is not None:
            self.pending = shot                  # roter Hinweis: Retry oder nochmals messen
            self.last_shot = [(f"Kein Dart erkannt: {result.message}", db.RED)]
            print(f"Kein Dart erkannt: {result.message}")
            self.sound.say("Kein Dart erkannt")
            return
        self._finalize(shot)

    def _remeasure(self) -> None:
        self._show_wait("Messe nochmals ...")
        result = self.camera.measure_shot()
        if result.ok:
            shot, self.pending = self.pending, None
            shot.result = result
            self._finalize(shot)
        else:
            self.pending.result = result
            self.notice = "Wieder nichts erkannt. Leertaste = nochmals schiessen."

    def _finish_pending(self) -> None:
        shot, self.pending = self.pending, None
        self._finalize(shot)

    def _finalize(self, shot: PendingShot) -> None:
        """Wurf auswerten: lernen, protokollieren, Statistik, Wächter, neu zielen."""
        self.throw_number += 1
        result = shot.result
        aiming = self.aim.phase == AimPhase.AIM
        hit = (result.x_mm, result.y_mm) if result.ok else None
        correction = self.aim.record(shot.pan, shot.tilt, hit)
        if hit is not None:
            self.hits.append(hit)
        image = ""
        if result.control_image is not None:
            try:
                image = str(result.control_image.relative_to(self.session_dir))
            except ValueError:
                image = str(result.control_image)
        row = ThrowRow(self.throw_number, shot.pan, shot.pan_steps, shot.tilt, shot.tilt_steps, result.ok,
                       result.message, result.field, result.x_mm, result.y_mm, shot.target_name,
                       shot.target_mm, shot.warning, "; ".join(result.warnings), image, correction.phase,
                       correction.predicted, correction.gain, correction.outlier, correction.text,
                       result.field_confidence, result.camera_shift_mm)
        self.log.add(row)
        self._save_model()
        if correction.scatter_result is not None:
            (self.session_dir / "streuung.json").write_text(
                json.dumps(correction.scatter_result, indent=2, ensure_ascii=False), encoding="utf-8")
        snapshot = self.aim.snapshot()
        if snapshot is not None and self.calibration_path is not None:
            self.calibration_path.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False), encoding="utf-8")
        distance = math.hypot(*row.deviation_mm) if row.deviation_mm else None
        in_field = False
        if result.ok and self.camera is not None:
            target_field = self.camera.field_name(*shot.target_mm)
            bull = ("DB", "SB")                  # beim Bull zählen das innere und das äussere Bull
            in_field = result.field == target_field or (target_field in bull and result.field in bull)
        self.stats.add(result.ok, aiming and not correction.outlier, in_field, distance)
        if result.ok:
            dev = row.deviation_mm
            sure = "" if result.field_confidence is None else f"  ({result.field_confidence:.0%} sicher)"
            lines = [(f"Wurf {row.number}: {result.field}{sure}", db.GREEN),
                     (f"x {result.x_mm:+.0f} mm  y {result.y_mm:+.0f} mm", db.WHITE),
                     (f"Ziel {shot.target_name}: daneben {dev[0]:+.0f} / {dev[1]:+.0f} mm", db.WHITE)]
        else:
            lines = [(f"Wurf {row.number}: {result.message}", db.YELLOW)]
        lines.append((correction.text, db.YELLOW if correction.outlier else db.GRAY))
        lines += [(w, db.YELLOW) for w in result.warnings]
        self.last_shot = lines
        for text, _ in lines:
            print(text)
        if result.ok:
            self.sound.say(field_words(result.field))
        self._guard_after_shot(aiming, correction.outlier)
        self.aim_needed = True                 # sofort auf die neue Position (Entscheid 11.10.2026)

    def _guard_after_shot(self, aiming: bool, outlier: bool) -> None:
        """Schrittverlust-Wächter: nach N Würfen beim Zielen oder nach einem Ausreisser kontrollieren."""
        guard = self.config.guard
        if outlier and guard.after_outlier:
            self._aimed_since_check = 0
            self.machine.check_reference(("Pan", "Tilt"))
            self.notice = "Ausreisser: Die Maschine kontrolliert Pan und Tilt am Endschalter."
            return
        if not aiming or guard.every_throws <= 0 or not guard.axes:
            return
        self._aimed_since_check += 1
        if self._aimed_since_check >= guard.every_throws:
            self._aimed_since_check = 0
            self.machine.check_reference(guard.axes)
            self.notice = f"Kontrolle nach {guard.every_throws} Wuerfen: {', '.join(guard.axes)} am Endschalter."

    def _log_check(self) -> None:
        path = self.session_dir / "kontrollen.csv"
        new = not path.exists()
        with path.open("a", newline="", encoding="utf-8-sig" if new else "utf-8") as f:
            w = csv.writer(f, delimiter=";")
            if new:
                w.writerow(["zeit", "nach_wurf", "achse", "abweichung_schritte", "abweichung_grad"])
            for axis, steps in self.machine.last_check.items():
                deg = "" if steps is None else f"{self.config.axes[axis].to_degrees(steps):.3f}"
                w.writerow([datetime.now().isoformat(timespec="seconds"), self.throw_number, axis,
                            "" if steps is None else steps, deg])
        print(self.machine.message)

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

    def _draw_projection(self, canvas: np.ndarray) -> None:
        """Ziel, erwarteter Treffer mit Streukreis und bisherige Treffer ins Kamerabild zeichnen."""
        angles = self._planned_angles()
        if angles is None or not self.machine.referenced or self.camera is None:
            return
        predicted = self.aim.model.predict(*angles)
        radius = 2 * self.aim.model.prediction_uncertainty
        target = self.aim.target[1]
        a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        circle = predicted + radius * np.column_stack([np.cos(a), np.sin(a)])
        pts = self.camera.image_points(np.vstack([[target], [predicted], circle, self.hits or np.empty((0, 2))]))
        if pts is None:
            return
        f, ox, oy = self._view
        pts = pts * f + [ox, oy]
        u = self.layout.unit
        tx, ty = pts[0]
        arm = 16 * u
        cv.line(canvas, (round(tx - arm), round(ty)), (round(tx + arm), round(ty)), db.CYAN, 2, cv.LINE_AA)
        cv.line(canvas, (round(tx), round(ty - arm)), (round(tx), round(ty + arm)), db.CYAN, 2, cv.LINE_AA)
        cv.polylines(canvas, [np.round(pts[2:50]).astype(np.int32)], True, db.MAGENTA, 2, cv.LINE_AA)
        cv.circle(canvas, tuple(np.round(pts[1]).astype(int)), max(4, int(6 * u)), db.MAGENTA, -1, cv.LINE_AA)
        for i, (x, y) in enumerate(pts[50:]):
            last = i == len(self.hits) - 1
            cv.circle(canvas, (round(x), round(y)), int((6 if last else 4) * u), db.GREEN if last else db.GRAY,
                      -1, cv.LINE_AA)

    def _panel(self, canvas: np.ndarray) -> None:
        L = self.layout
        u = L.unit
        x0 = L.width - L.panel_width
        canvas[:, x0:] = db.PANEL_BG
        x, y = x0 + int(18 * u), int(42 * u)
        width = L.panel_width - int(36 * u)
        s_head, s_text = 0.62 * u, 0.52 * u
        line_h = int(26 * u)

        def head(text: str) -> None:
            nonlocal y
            y += int(14 * u)
            db.put(canvas, text, (x, y), s_head, db.CYAN, 1)
            y += line_h

        def text(t: str, color=db.WHITE) -> None:
            nonlocal y
            for part in db.wrap(t, width, s_text):
                db.put(canvas, part, (x, y), s_text, color)
                y += line_h

        db.put(canvas, self.aim.phase_text(), (x, y), 0.8 * u, db.CYAN, 2)
        y += int(36 * u)
        text(f"Ziel: {self.aim.target[0]}", db.WHITE)
        m = self.machine
        if self.paused:
            text("PAUSE nach Not-Stopp: Leertaste = weitermachen", db.RED)
        head("Maschine")
        for axis in ("Pan", "Tilt"):
            st = m.axes[axis]
            if st.degrees is None:
                text(f"{axis}: unbekannt", db.GRAY)
                continue
            extra = ""
            if st.target is not None and self.config.axes[axis].reachable_steps(st.target) != st.steps:
                extra = f"  -> {st.target:.2f}"
            text(f"{axis}: {st.degrees:6.2f} Grad ({st.steps} Schritte){extra}")
        text(("steht" if m.idle else "faehrt ...") + ("" if m.referenced else ", NICHT referenziert"),
             db.WHITE if m.referenced else db.YELLOW)
        if self.camera is not None and self.camera.device_text():
            text(f"KI rechnet auf: {self.camera.device_text()}", db.GRAY)
        angles = self._planned_angles()
        if angles is not None and m.referenced:
            p = self.aim.model.predict(*angles)
            text(f"Erwartet: x {p[0]:+.0f} mm, y {p[1]:+.0f} mm "
                 f"(Kreis {2 * self.aim.model.prediction_uncertainty:.0f} mm)", db.MAGENTA)
        if self.last_shot:
            head("Letzter Wurf")
            for t, c in self.last_shot:
                text(t, c)
        head("Statistik")
        for t in self.stats.lines(self.aim.model.sigma, self.aim.model.scatter_source):
            text(t, db.WHITE)
        if m.last_check:
            parts = [f"{a} {d:+d}" if d is not None else f"{a} ?" for a, d in m.last_check.items()]
            text("Letzte Kontrolle (Schritte daneben): " + ", ".join(parts), db.GRAY)
        head("Flugbahn (von der Seite)")
        box_h = int(170 * u)
        if angles is not None and y + box_h + 4 * line_h < L.height - L.footer_height:
            s = self.config.aiming
            p = self.aim.model.predict(*angles) if m.referenced else None
            lines = db.draw_trajectory(canvas, (x, y, width, box_h), s.distance_m,
                                       BULL_HEIGHT_M - s.bull_height_m, BULL_HEIGHT_M,
                                       angles[1] - s.tilt_level_degrees, None if p is None else float(p[1]),
                                       s.speed_m_s, u)
            y += box_h + int(24 * u)
            for t in lines:
                text(t, db.GRAY)
        messages = [(m.error or m.message, db.RED if m.error else db.GRAY), (self.notice, db.YELLOW),
                    (self.sequence.message, db.WHITE)]
        y = max(y + int(10 * u), L.height - L.footer_height - int(110 * u))
        for t, c in messages:
            if t and y < L.height - L.footer_height - 6:
                text(t, c)

    def _draw(self, now: float) -> np.ndarray:
        L = self.layout
        u = L.unit
        canvas = np.empty((L.height, L.width, 3), np.uint8)
        canvas[:] = db.BACKGROUND
        f, ox, oy = L.fit_camera(self._image)
        self._view = (f, ox, oy)
        h, w = self._image.shape[:2]
        canvas[oy:oy + round(h * f), ox:ox + round(w * f)] = cv.resize(
            self._image, (round(w * f), round(h * f)), interpolation=cv.INTER_AREA)
        self._draw_projection(canvas)
        self._panel(canvas)
        size = int(64 * u)
        cx = L.camera_box[2] - size // 2 - int(16 * u)
        self._speaker_box = db.speaker_icon(canvas, (cx, size // 2 + int(16 * u)), size, self.sound.enabled)
        db.put(canvas, HELP, (int(14 * u), L.height - int(15 * u)), 0.5 * u, db.GRAY)
        box = L.camera_box
        if self.sequence.phase == Phase.COUNTDOWN:
            n = str(self.sequence.remaining(now))
            size = cv.getTextSize(n, db.FONT, 9 * u, int(18 * u))[0]
            cx, cy = box[0] + box[2] // 2, box[1] + box[3] // 2
            cv.putText(canvas, n, (cx - size[0] // 2, cy + size[1] // 2), db.FONT, 9 * u, db.RED, int(18 * u),
                       cv.LINE_AA)
            sub = ["Jede Taste bricht ab"]
            if self.sequence.warning:
                sub.insert(0, self.sequence.warning)
            db.banner(canvas, (box[0], cy + size[1], box[2], int(150 * u)), "", sub, db.YELLOW, u)
        elif self.pending:
            db.banner(canvas, box, "KEIN DART ERKANNT",
                      ["Die Kamera hat den Dart nicht gefunden (auch nicht nach 3 Bildern).",
                       "Leertaste: nochmals schiessen (gleiche Einstellung)",
                       "M: nochmals messen        X: Not-Stopp"], db.RED, u)
        elif self.paused:
            db.banner(canvas, box, "NOT-STOPP", ["Leertaste: weitermachen (die Maschine zielt neu)"], db.RED, u)
        return canvas

    def _show_wait(self, text: str) -> None:
        if not self.show:
            return
        canvas = self._draw(self.clock())
        db.banner(canvas, self.layout.camera_box, text, [], db.YELLOW, self.layout.unit)
        cv.imshow(WINDOW, canvas)
        cv.waitKey(1)
