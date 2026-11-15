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

Seit 13.10.2026 (mein Wunsch): Nach jedem Schuss werden die Motoren stromlos,
sobald gemessen ist. Ich darf die Maschine beim Laden bewegen. Mit Enter
schalte ich sie wieder ein: Sie fährt die Referenzfahrt (beide Achsen) und
stellt sich auf die neue Position, danach Leertaste. Abschaltbar mit
fire.motors_off_after_shot in steuerung.yaml.

Findet die Kamera den Dart nicht, erscheint ein grosser roter Hinweis:
Leertaste = nochmals schiessen (gleiche Einstellung), M = nochmals messen.

Das Fenster füllt den Bildschirm (dashboard.py): oben Phase, Ziel und
Zustand; links das Kamerabild mit der Projektion (wo der Dart im Mittel
landen wird, gestrichelter Kreis = Bereich für ca. 86 % der Würfe); rechts
die Diagnose (die entzerrte Scheibe von vorne mit Referenzpunkten, Spitze und
Sicherheiten der KI), der letzte Wurf, die Maschine und die Statistik.

Tasten:
  Leertaste             Auslösen: Countdown, jede Taste bricht ab
  Enter                 geladen: Motoren an, Referenzfahrt, einstellen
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
KEY_ESC, KEY_SPACE, KEY_ENTER = 27, 32, 13
KEYS = [("Enter", "Geladen: einstellen"), ("Leertaste", "Auslösen"), ("Klick", "Ziel wählen"), ("M", "Neu messen"), ("X", "Not-Stopp"),
        ("V", "Ton"), ("C", "Kamera umgestellt"), ("K", "Neu kalibrieren"), ("F", "Vollbild"), ("Q", "Beenden")]
BOARD_REFRESH_SECONDS = 20.0     # Lage der Scheibe im Bild so oft neu bestimmen (im Hintergrund)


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
        self.last_rows: list[tuple[str, str, tuple]] = []    # «Letzter Wurf»: Beschriftung, Wert, Farbe
        self.last_notes: list[tuple[str, tuple]] = []       # Hinweise darunter (Korrektur, Warnungen)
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
        self.unpowered = False                 # Motoren stromlos nach dem Schuss, wartet auf Enter
        # Treffer der Darts, die noch in der Scheibe stecken (seit die Kamera sie zuletzt leer sah).
        # Normalerweise ziehe ich nach jedem Wurf; vergesse ich es, misst die KI so nicht den alten Dart.
        self.darts_in_board: list[tuple[float, float]] = []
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
        if not self.auto or self.paused or self.pending or self.unpowered or self.sequence.phase != Phase.IDLE:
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
            self.notice = "Bitte warten, Schuss läuft."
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
            self.notice = "Bitte warten, Schuss läuft."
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
            self.notice = "Weiter: Die Maschine zielt neu. Danach Leertaste zum Auslösen."
            return None
        if self.pending:
            if ch == "m":
                self._remeasure()
            elif key == KEY_ENTER and self.unpowered:    # geladen: Fehlwurf festhalten, gleich einstellen
                self._finish_pending()
                self._power_on()
            elif key == KEY_SPACE and not self.unpowered:   # Retry: Fehlwurf festhalten, gleich nochmals
                self._finish_pending()
                self._start_shot()
            elif self.unpowered:
                self.notice = "Kein Dart erkannt: laden, dann Enter (gleiche Einstellung), M = nochmals messen."
            else:
                self.notice = "Kein Dart erkannt: Leertaste = nochmals schiessen, M = nochmals messen."
            return None
        if key == KEY_ENTER:
            if self.unpowered:
                self._power_on()
            else:
                self.notice = "Die Motoren sind schon an. Leertaste = auslösen."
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
            self.notice = "Kamera umgestellt: Raster-Wächter neu gestartet, Scheibe wird neu gesucht."
        elif ch == "k":
            self.aim.recalibrate()
            self.aim_needed = True
            self.notice = "Neu kalibrieren: Referenzschuss aufs Bull, dann Probeschüsse."
        elif key == KEY_SPACE:
            self._start_shot()
        return None

    def _emergency_stop(self) -> None:
        self.machine.emergency_stop()
        self.sound.say("Not-Stopp")
        self.paused = True
        self.notice = "Not-Stopp. Leertaste: weitermachen (die Maschine zielt dann neu)."

    def _power_off(self) -> None:
        """Nach dem Schuss: Motoren stromlos, damit ich die Maschine beim Laden bewegen darf."""
        self.machine.power_off()
        self.unpowered = True
        self.aim_needed = True
        self.notice = "Motoren stromlos: Dart ziehen, laden und spannen, dann Enter."

    def _power_on(self) -> None:
        """Enter nach dem Laden: Motoren an, Referenzfahrt beider Achsen, danach zielt die Maschine neu."""
        self.unpowered = False
        self.paused = False
        self._home_requested = True
        self.aim_needed = True
        self.machine.home()                    # schaltet die Motoren zuerst ein
        self.notice = "Motoren an: Referenzfahrt, dann stellt sich die Maschine ein. Hände weg."

    def _start_shot(self) -> None:
        if self.paused:                              # zweite Sicherung: nach Not-Stopp nie direkt schiessen
            self.notice = "Pause nach Not-Stopp: zuerst Leertaste = weitermachen."
            return
        if self.unpowered:
            self.notice = "Motoren stromlos: zuerst laden, dann Enter. Danach Leertaste."
            return
        problem = self.machine.ready_to_fire()
        if problem:
            self.notice = f"Nicht bereit: {problem}"
            return
        warning = None
        if self.camera is not None and self.config.camera.check_empty_board:
            self._show_wait("Prüfe, ob noch ein Dart in der Scheibe steckt …")
            has_dart = self.camera.dart_in_board()
            if has_dart is False:
                self.darts_in_board = []
            if has_dart:
                warning = "Achtung: Die Kamera sieht noch einen Dart in der Scheibe."
            elif has_dart is None:
                warning = "Hinweis: Scheibe nicht erkannt, Prüfung nicht möglich."
        self._shot_warning = warning or ""
        self.notice = ""
        self.sequence.start(self.clock(), warning)

    # --- Messen und Lernen nach dem Schuss ---

    def _measure(self) -> None:
        pan, tilt = self.machine.axes["Pan"], self.machine.axes["Tilt"]
        if self.camera is not None:
            self._show_wait("Messe den Treffer …")
            result = self.camera.measure_shot(known_tips_mm=self.darts_in_board)
        else:
            result = ShotResult(False, "Ohne Kamera, keine Messung.")
        target_name, target_mm = self.aim.target
        shot = PendingShot(pan.degrees, tilt.degrees, pan.steps, tilt.steps, result, target_name, target_mm,
                           self._shot_warning)
        self.sequence.message = ""
        if not result.ok and self.camera is not None:
            self.pending = shot                  # roter Hinweis: Retry oder nochmals messen
            self.last_rows = [("Wurf", f"Nr. {self.throw_number + 1}", db.TEXT),
                              ("Ergebnis", "Kein Dart erkannt", db.DANGER)]
            self.last_notes = [(result.message, db.MUTED)]
            print(f"Kein Dart erkannt: {result.message}")
            self.sound.say("Kein Dart erkannt")
            if self.config.motors_off_after_shot:
                self._power_off()
                self.notice = "Kein Dart erkannt. Motoren stromlos: laden, dann Enter (gleiche Einstellung)."
            return
        self._finalize(shot)

    def _remeasure(self) -> None:
        self._show_wait("Messe nochmals …")
        result = self.camera.measure_shot(known_tips_mm=self.darts_in_board)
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
        phase_title = self.aim.phase_title()     # vor record(), danach kann die Phase schon weiter sein
        hit = (result.x_mm, result.y_mm) if result.ok else None
        correction = self.aim.record(shot.pan, shot.tilt, hit)
        if hit is not None:
            self.hits.append(hit)
            self.darts_in_board.append(hit)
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
        rows = [("Wurf", f"Nr. {row.number}  ·  {phase_title}", db.TEXT)]
        if result.ok:
            dev = row.deviation_mm
            sure = "" if result.field_confidence is None else f"   Sicherheit {result.field_confidence:.2f}"
            rows += [("Feld", f"{result.field}{sure}", db.OK if in_field else db.TEXT),
                     ("Treffer", f"x {result.x_mm:+.0f}   y {result.y_mm:+.0f} mm", db.TEXT),
                     (f"Abweichung zu {shot.target_name}", f"{distance:.0f} mm   ({dev[0]:+.0f} / {dev[1]:+.0f})",
                      db.TEXT)]
        else:
            rows.append(("Ergebnis", result.message, db.WARN))
        notes = [(correction.text, db.WARN if correction.outlier else db.MUTED)]
        notes += [(w, db.WARN) for w in result.warnings]
        self.last_rows, self.last_notes = rows, notes
        for label, value, _ in rows:
            print(f"{label}: {value}")
        for text, _ in notes:
            print(text)
        if result.ok:
            self.sound.say(field_words(result.field))
        if self.config.motors_off_after_shot:
            self._power_off()                  # Referenzfahrt nach Enter ersetzt den Schrittverlust-Wächter
        else:
            self._guard_after_shot(aiming, correction.outlier)
        self.aim_needed = True                 # neue Position (sofort oder nach Enter)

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
            self.notice = f"Kontrolle nach {guard.every_throws} Würfen: {', '.join(guard.axes)} am Endschalter."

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

    def _status(self) -> tuple[str, tuple]:
        """Zustand der Maschine in einem Wort, mit Farbe."""
        m = self.machine
        if self.paused:
            return "Not-Stopp", db.DANGER
        if self.unpowered:
            return "Stromlos · laden, dann Enter", db.WARN
        if not m.referenced:
            return "Nicht referenziert", db.WARN
        if self.sequence.phase != Phase.IDLE:
            return "Schuss läuft", db.ACCENT
        if not m.idle:
            return "Fährt", db.WARN
        return "Bereit", db.OK

    def _draw_projection(self, canvas: np.ndarray, text: db.Text) -> None:
        """Ziel, erwarteter Treffer mit Streukreis und bisherige Treffer ins Kamerabild zeichnen."""
        angles = self._planned_angles()
        if angles is None or not self.machine.referenced or self.camera is None:
            return
        predicted = self.aim.model.predict(*angles)
        radius = 2 * self.aim.model.prediction_uncertainty
        target_name, target = self.aim.target
        a = np.linspace(0, 2 * np.pi, 72, endpoint=False)
        circle = predicted + radius * np.column_stack([np.cos(a), np.sin(a)])
        pts = self.camera.image_points(np.vstack([[target], [predicted], circle, self.hits or np.empty((0, 2))]))
        if pts is None:
            return
        f, ox, oy = self._view
        pts = pts * f + [ox, oy]
        L = self.layout
        line = max(2, L.px(2))
        for i, (x, y) in enumerate(pts[74:]):            # frühere Treffer klein, der letzte als Ring
            if i == len(self.hits) - 1:
                db.marker(canvas, x, y, L.px(8), db.WARN, line)
            else:
                db.marker(canvas, x, y, L.px(3), db.MUTED)
        db.dashed_polyline(canvas, pts[2:74], db.ACCENT, line)
        db.marker(canvas, *pts[1], L.px(4), db.ACCENT)
        tx, ty = pts[0]
        db.crosshair(canvas, tx, ty, L.px(20), L.px(6), db.WHITE, line)
        label = target_name if not target_name.startswith("Probe") else f"{target_name} (Kalibrierung)"
        db.tag(canvas, text, label, int(tx + L.px(16)), int(ty - L.px(16)), L.px(14), db.WHITE, "lb", "semibold")

    def _header(self, canvas: np.ndarray, text: db.Text) -> None:
        L = self.layout
        cam_w = L.camera_box[2]
        canvas[:L.header_height, :cam_w] = db.BG
        cv.line(canvas, (0, L.header_height - 1), (cam_w, L.header_height - 1), db.LINE, 1)
        icon = L.px(36)
        cx = cam_w - icon // 2 - L.px(20)
        self._speaker_box = db.speaker_icon(canvas, (cx, L.header_height // 2), icon, self.sound.enabled)
        label, color = self._status()
        status_w = db.text_width(label, L.px(15)) + L.px(20)
        sx = cx - icon // 2 - L.px(28) - status_w
        db.status_dot(canvas, text, sx, L.header_height // 2, label, color, L.unit)
        room = sx - L.px(48)
        text.add(self.aim.phase_title(), L.px(24), L.px(10), L.px(22), db.TEXT, "semibold", max_width=room)
        text.add(self.aim.phase_detail(), L.px(24), L.px(39), L.px(14), db.MUTED, max_width=room)

    def _panel(self, canvas: np.ndarray, text: db.Text) -> None:
        L = self.layout
        x0 = L.width - L.panel_width
        bottom = L.height - L.footer_height
        canvas[:bottom, x0:] = db.PANEL
        cv.line(canvas, (x0, 0), (x0, bottom), db.LINE, 1)
        pad = L.px(20)
        x, w = x0 + pad, L.panel_width - 2 * pad
        s_label, s_value, row_h = L.px(14), L.px(14), L.px(22)
        y = L.px(16)
        limit = bottom - L.px(80)                       # unten Platz für Meldungen

        def section(title: str) -> bool:
            nonlocal y
            if y + L.px(40) > limit:
                return False
            if y > L.px(20):
                y += L.px(8)
                cv.line(canvas, (x, y), (x + w, y), db.LINE, 1)
                y += L.px(10)
            text.add(title.upper(), x, y, L.px(12), db.MUTED, "semibold")
            y += L.px(22)
            return True

        def row(label: str, value: str, color=db.TEXT) -> None:
            nonlocal y
            if y + row_h > limit:
                return
            lw = text.add(label, x, y, s_label, db.MUTED, max_width=w // 2)
            text.add(value, x + w, y, s_value, color, anchor="ra", max_width=w - lw - L.px(12))
            y += row_h

        def note(value: str, color=db.MUTED) -> None:
            nonlocal y
            for part in db.wrap(value, w, L.px(13)):
                if y + row_h > limit:
                    return
                text.add(part, x, y, L.px(13), color)
                y += L.px(19)

        m = self.machine
        # Diagnose: entzerrte Scheibe mit Sicherheiten
        diag = getattr(self.camera, "diagnosis", None) if self.camera is not None else None
        if section("Diagnose · entzerrte Scheibe"):
            size = min(w, int(L.height * 0.36))
            y += db.draw_diagnosis(canvas, text, x + (w - size) // 2, y, size, diag, L.unit) + L.px(8)
            if diag is not None and diag.top_image is not None:
                probs = "  ·  ".join(f"{name} {p:.2f}" for name, p in diag.field_probabilities[:3]) or "–"
                row("Feld (Wahrscheinlichkeit)", probs)
                used = sum(1 for r in diag.refs if r[4] == "verwendet")
                rms = "" if diag.rms_mm is None else f"  ·  Restfehler {diag.rms_mm:.2f} mm"
                row("Referenzpunkte", f"{used} / {len(diag.refs)} verwendet{rms}",
                    db.TEXT if used >= 6 else db.WARN)
                if diag.camera_shift_mm is not None:
                    row("Kamera seit Wurf 1", f"{diag.camera_shift_mm:.1f} mm verschoben",
                        db.WARN if diag.camera_shift_mm > 2 else db.TEXT)
        # Letzter Wurf
        if self.last_rows and section("Letzter Wurf"):
            for label, value, color in self.last_rows:
                row(label, value, color)
            for value, color in self.last_notes:
                note(value, color)
        # Statistik
        if section("Statistik"):
            for label, value in self.stats.rows(self.aim.model.sigma, self.aim.model.scatter_source):
                row(label, value)
            if m.last_check:
                parts = "  ·  ".join(f"{a} {d:+d}" if d is not None else f"{a} ?" for a, d in m.last_check.items())
                row("Schrittverlust (letzte Kontrolle)", parts)
        # Maschine
        if section("Maschine"):
            for axis in ("Pan", "Tilt"):
                st = m.axes[axis]
                if st.degrees is None:
                    row(axis, "unbekannt", db.DIM)
                    continue
                value = f"{st.degrees:.2f}°  ·  {st.steps} Schritte"
                if st.target is not None and self.config.axes[axis].reachable_steps(st.target) != st.steps:
                    value = f"{st.degrees:.2f}° → {st.target:.2f}°"
                row(axis, value)
            angles = self._planned_angles()
            if angles is not None and m.referenced:
                p = self.aim.model.predict(*angles)
                row("Erwarteter Treffer", f"x {p[0]:+.0f}  y {p[1]:+.0f} mm  (± {2 * self.aim.model.prediction_uncertainty:.0f})",
                    db.ACCENT)
                s = self.config.aiming
                angle = angles[1] - s.tilt_level_degrees + s.tilt_kick_degrees   # wirklicher Abflugwinkel
                speed = db.speed_for_hit(s.distance_m, angle, s.bull_above_tip(angles[1]) + p[1] / 1000)
                if speed is not None:
                    row("Abschuss", f"{angle:.1f}° über waagrecht  ·  ca. {speed:.1f} m/s")
            if self.camera is not None and self.camera.device_text():
                row("KI rechnet auf", self.camera.device_text(), db.MUTED)
        # Meldungen unten
        y = limit + L.px(8)
        limit = bottom - L.px(6)
        for value, color in ((m.error, db.DANGER), (self.notice, db.WARN), (self.sequence.message, db.TEXT),
                             (m.message, db.DIM)):
            if value:
                note(value, color)

    def _draw(self, now: float) -> np.ndarray:
        L = self.layout
        u = L.unit
        text = db.Text()
        canvas = np.empty((L.height, L.width, 3), np.uint8)
        canvas[:] = db.BG
        f, ox, oy = L.fit_camera(self._image)
        self._view = (f, ox, oy)
        h, w = self._image.shape[:2]
        canvas[oy:oy + round(h * f), ox:ox + round(w * f)] = cv.resize(
            self._image, (round(w * f), round(h * f)), interpolation=cv.INTER_AREA)
        self._draw_projection(canvas, text)
        self._header(canvas, text)
        self._panel(canvas, text)
        cv.line(canvas, (0, L.height - L.footer_height), (L.width, L.height - L.footer_height), db.LINE, 1)
        db.draw_keys(canvas, text, KEYS, L.px(20), L.height - L.footer_height + L.px(8), u, L.width - L.px(20))
        text.flush(canvas)                     # Karten darüber sollen die Beschriftungen verdecken
        box = L.camera_box
        if self.sequence.phase == Phase.COUNTDOWN:
            db.countdown(canvas, text, box, self.sequence.remaining(now), self.sequence.progress(now),
                         self.sequence.warning, u)
        elif self.pending:
            retry = ("Enter", "Geladen: gleich einstellen") if self.unpowered else ("Leertaste", "Nochmals werfen")
            db.card(canvas, text, box, "Kein Dart erkannt",
                    ["Die Kamera hat den Dart auch nach drei Bildern nicht gefunden.",
                     self.pending.result.message],
                    db.DANGER, u, keys=[retry, ("M", "Neu messen"), ("X", "Not-Stopp")])
        elif self.paused:
            db.card(canvas, text, box, "Not-Stopp",
                    ["Die Maschine steht. Beim Weitermachen zielt sie neu, geschossen wird erst danach."],
                    db.DANGER, u, keys=[("Leertaste", "Weitermachen")])
        text.flush(canvas)
        return canvas

    def _show_wait(self, message: str) -> None:
        if not self.show:
            return
        canvas = self._draw(self.clock())
        text = db.Text()
        db.card(canvas, text, self.layout.camera_box, message, [], db.ACCENT, self.layout.unit)
        text.flush(canvas)
        cv.imshow(WINDOW, canvas)
        cv.waitKey(1)
