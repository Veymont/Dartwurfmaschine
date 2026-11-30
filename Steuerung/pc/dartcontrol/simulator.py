"""Simulierter Arduino: verhält sich am seriellen Port wie der Sketch.

Damit lässt sich die Steuerung ohne Maschine prüfen (automatische Tests und
`--simulation` bei den Befehlen). Die Meldungen sind genau die des Sketches
Steuerung/arduino/Dartmaschine_Homing (erzeugt mit protocol.py). Die Zeiten
sind angenähert: Fahrten dauern ungefähr so lange wie an der echten Maschine.
Mit time_factor=0 geschieht alles sofort (für Tests).

Der Simulator kennt zusätzlich die «wahre» Lage jeder Achse (physical). Der
Arduino selbst kennt nur seinen Zählerstand (counter). Nach der Referenzfahrt
stimmen beide überein, solange keine Schritte verloren gehen.
"""

from __future__ import annotations

import heapq
import math
import re
import threading
import time
from dataclasses import dataclass

from .config import AxisSpec, ControlConfig, arduino_lround, load_config, sketch_constant
from .protocol import arduino_float, format_deviation, format_position, format_status

# Werte aus dem Sketch, nur für die Zeiten und die Referenzfahrt der Simulation
MAX_SPEED = {"Pan": sketch_constant("PAN_MAX_SPEED", 200.0),        # Mikroschritte pro Sekunde (aus dem Sketch)
             "Tilt": sketch_constant("TILT_MAX_SPEED", 1400.0)}
ACCELERATION = {"Pan": sketch_constant("PAN_BESCHL", 200.0),        # Mikroschritte pro Sekunde²
                "Tilt": sketch_constant("TILT_BESCHL", 1400.0)}
REF_FAST = {"Pan": sketch_constant("PAN_REF_SCHNELL", 20.0),      # Referenzfahrt schnell (aus dem Sketch)
            "Tilt": sketch_constant("TILT_REF_SCHNELL", 1800.0)}
REF_SLOW = {"Pan": sketch_constant("PAN_REF_LANGSAM", 5.0),       # Referenzfahrt langsam
            "Tilt": sketch_constant("TILT_REF_LANGSAM", 300.0)}
REF_MAX_DEGREES = {"Pan": sketch_constant("PAN_REF_MAXWEG", 20.0),   # Lage unbekannt: danach Schalter nicht gefunden
                   "Tilt": sketch_constant("TILT_REF_MAXWEG", 29.0)}
REF_OVERRUN_DEGREES = {"Pan": sketch_constant("PAN_REF_UEBERLAUF", 2.0),   # Lage bekannt: so weit über den
                       "Tilt": sketch_constant("TILT_REF_UEBERLAUF", 1.0)}  # erwarteten Klick hinaus
REF_BACK_DEGREES = {"Pan": 1.0, "Tilt": 0.5}        # zurück vor dem langsamen Anfahren
HARD_STOP_DEGREES = 1.3                             # harter Anschlag unter dem Klick
SERVO_HOLD = int(sketch_constant("SERVO_HALTEN", 35))          # aus dem Sketch gelesen (30.11.2026: 35, vorher 125)
SERVO_RELEASE = int(sketch_constant("SERVO_AUSLOESEN", 65))    # (30.11.2026: 65, vorher 150)
LATCH_DELAY = 0.4                                   # s, delay(400) beim Auslösen
HELP = ("Befehle: home | hp | ht | p <Grad> | t <Grad> | pa <Grad> | ta <Grad> | ps <Schritte> | "
        "ts <Schritte> | s | h | r | w <Winkel> | on | off | x")

_NUMBER = re.compile(r"^\s*[-+]?(\d+\.?\d*|\.\d+)")


def _to_float(text: str) -> float:
    """Wie String.toFloat() auf dem Arduino: Zahl am Anfang lesen, sonst 0."""
    m = _NUMBER.match(text)
    return float(m.group(0)) if m else 0.0


def _travel_time(steps: int, max_speed: float, acceleration: float) -> float:
    """Fahrzeit mit Beschleunigen und Bremsen (wie AccelStepper, angenähert)."""
    steps = abs(steps)
    if steps == 0:
        return 0.0
    if steps < max_speed ** 2 / acceleration:
        return 2 * math.sqrt(steps / acceleration)
    return steps / max_speed + max_speed / acceleration


@dataclass
class _Axis:
    spec: AxisSpec
    physical: int                # wahre Lage in Mikroschritten ab Klick
    counter: int = 0             # Zählerstand im Arduino (currentPosition)
    referenced: bool = False
    position_known: bool = False # nach einer erfolgreichen Referenzfahrt, bleibt auch nach «off»
    report_token: int = 0        # nur die Meldung der neuesten Fahrt zählt
    moving_until: float = 0.0

    @property
    def name(self) -> str:
        return self.spec.name

    @property
    def pressed(self) -> bool:
        return self.physical <= 0

    def move_by(self, steps: int) -> None:
        self.counter += steps
        hard_stop = -round(HARD_STOP_DEGREES * self.spec.steps_per_degree)
        self.physical = max(self.physical + steps, hard_stop)


class SimulatedArduino:
    """Tut am seriellen Port so, als wäre der Arduino mit dem Sketch angeschlossen."""

    def __init__(self, config: ControlConfig | None = None, time_factor: float = 1.0,
                 pan_physical_degrees: float = 6.0, tilt_physical_degrees: float = 4.0,
                 broken_switch: str | None = None):
        self.config = config or load_config()
        self.time_factor = time_factor
        self.broken_switch = broken_switch     # "Pan" oder "Tilt": Schalter klickt nie
        self.axes = {
            "Pan": _Axis(self.config.pan, round(pan_physical_degrees * self.config.pan.steps_per_degree)),
            "Tilt": _Axis(self.config.tilt, round(tilt_physical_degrees * self.config.tilt.steps_per_degree)),
        }
        self.motors_on = True
        self.servo_angle = SERVO_HOLD
        self.fired = 0                         # wie oft ausgelöst wurde
        self.commands: list[str] = []          # alle empfangenen Befehle
        self._start = time.monotonic()
        self._events: list[tuple[float, int, str, str | None, int]] = []
        self._seq = 0
        self._busy_until = 0.0                 # Arduino blockiert (home, r)
        self._inbox = b""
        self._lock = threading.Lock()          # Lesen und Schreiben aus zwei Threads (Konsole)
        self._setup()

    # --- serieller Port ---

    def write(self, data: bytes) -> int:
        with self._lock:
            self._inbox += data
            while b"\n" in self._inbox:
                raw, self._inbox = self._inbox.split(b"\n", 1)
                self._command(raw.decode("ascii", errors="replace"))
        return len(data)

    def readline(self) -> bytes:
        with self._lock:
            now = self._now()
            while self._events and self._events[0][0] <= now:
                _, _, line, axis, token = heapq.heappop(self._events)
                if axis is not None and self.axes[axis].report_token != token:
                    continue                   # durch eine neuere Fahrt ersetzt
                return (line + "\r\n").encode("ascii")
        time.sleep(0.001 if self.time_factor == 0 else 0.02)
        return b""

    def close(self) -> None:
        pass

    # --- Hilfen ---

    def _now(self) -> float:
        return time.monotonic() - self._start

    def _scaled(self, seconds: float) -> float:
        return seconds * self.time_factor

    def _emit(self, at: float, line: str, axis: str | None = None, token: int = 0) -> None:
        heapq.heappush(self._events, (at, self._seq, line, axis, token))
        self._seq += 1

    def _report(self, axis: _Axis, at: float) -> None:
        axis.report_token += 1
        self._emit(at, format_position(axis.spec, axis.counter, axis.referenced),
                   axis.name, axis.report_token)

    def _status_lines(self) -> list[str]:
        pan, tilt = self.axes["Pan"], self.axes["Tilt"]
        return format_status(pan.spec, tilt.spec, pan.counter, tilt.counter, pan.referenced,
                             tilt.referenced, pan.pressed, tilt.pressed)

    def _setup(self) -> None:
        t = self._scaled(1.5)
        for line in ["=== Dartmaschine Test mit Referenzfahrt ===", "Motoren bestromt", HELP,
                     *self._status_lines()]:
            self._emit(t, line)

    # --- Fahrten ---

    def _move(self, axis: _Axis, target: int, t: float, report: bool = True) -> float:
        """Fährt im Hintergrund auf target (Schritte). Gibt die Endzeit zurück."""
        delta = target - axis.counter
        stop_line = None
        if delta < 0 and axis.physical + delta < 0:
            delta = -max(axis.physical, 0)     # Sicherung im Sketch: hält am Endschalter an
            stop_line = f"{axis.name}-Endschalter erreicht -> gestoppt"
        end = t + self._scaled(_travel_time(delta, MAX_SPEED[axis.name], ACCELERATION[axis.name]))
        axis.move_by(delta)
        axis.moving_until = end
        if stop_line:
            self._emit(end, stop_line)
        if report:
            self._report(axis, end)
        else:
            axis.report_token += 1             # ältere Meldungen ungültig
        return end

    def _move_limited(self, axis: _Axis, target: int, t: float) -> None:
        """fahreAufSchritte im Sketch: Grenzen nur, wenn referenziert."""
        if axis.referenced:
            if target < axis.spec.min_steps:
                target = axis.spec.min_steps
                self._emit(t, f"{axis.name}: GRENZE - faehrt nur bis zur unteren Grenze")
            if target > axis.spec.max_steps:
                target = axis.spec.max_steps
                self._emit(t, f"{axis.name}: GRENZE - faehrt nur bis zur oberen Grenze")
        else:
            self._emit(t, f"{axis.name}: ACHTUNG nicht referenziert -> keine Grenzen! (zuerst home)")
        self._move(axis, target, t)

    def _reference(self, axis: _Axis, t: float) -> tuple[float, bool]:
        """Referenzfahrt einer Achse ab Zeit t (blockiert den Arduino). Gibt Endzeit und Erfolg."""
        spd = axis.spec.steps_per_degree
        name = axis.name
        was_referenced = axis.referenced
        deviation = axis.counter - axis.physical    # so weit liegt der Zähler beim Klick daneben
        axis.referenced = False
        self._emit(t, f"{name}: Referenzfahrt startet ...")
        max_steps = arduino_lround(REF_MAX_DEGREES[name] * spd)
        back = max(2, arduino_lround(REF_BACK_DEGREES[name] * spd))
        if axis.pressed:                       # steht auf dem Schalter: zuerst wegfahren
            away = 1 - axis.physical + back
            t += self._scaled(away / REF_FAST[name])
            axis.move_by(away)
        position_known = axis.position_known
        if position_known:                     # nur bis knapp über die erwartete Klick-Stelle suchen
            overrun = arduino_lround(REF_OVERRUN_DEGREES[name] * spd)
            max_steps = min(max_steps, max(axis.counter + overrun, overrun))
        if name == self.broken_switch or axis.physical > max_steps:
            t += self._scaled((max_steps + 1) / REF_FAST[name])
            axis.move_by(-(max_steps + 1))
            axis.position_known = False
            if position_known:
                self._emit(t, f"{name}: FEHLER - Schalter nicht gefunden, kein Klick an der erwarteten Stelle. "
                              f"Von Hand verschoben oder Schalter defekt? Pruefen; das naechste home sucht mit "
                              f"vollem Weg.")
            else:
                self._emit(t, f"{name}: FEHLER - Schalter nicht gefunden. Kabel, Stiftpaar und "
                              f"Richtung pruefen!")
            return t, False
        t += self._scaled(axis.physical / REF_FAST[name] + 2 * (back + 1) / REF_SLOW[name] + 0.06)
        if was_referenced:
            self._emit(t, format_deviation(axis.spec, deviation))
        axis.physical = 0
        axis.counter = 0                       # NULLPUNKT = KLICK
        axis.referenced = True
        axis.position_known = True
        self._emit(t, f"{name}: Klick gefunden = {arduino_float(0.0)} Grad -> fahre auf "
                      f"Startposition {arduino_float(axis.spec.start_degrees)} Grad.")
        return t, True

    # --- Befehle ---

    def _command(self, text: str) -> None:
        c = text.strip()
        if not c:
            return
        self.commands.append(c)
        cmd, _, arg = c.partition(" ")
        value = _to_float(arg)
        t = max(self._now(), self._busy_until)
        pan, tilt = self.axes["Pan"], self.axes["Tilt"]

        if cmd == "home":
            t, ok = self._reference(pan, t)
            if ok:
                t = self._move(pan, pan.spec.to_steps(pan.spec.start_degrees), t, report=False)
                t, ok_tilt = self._reference(tilt, t)
                self._report(pan, t)
                if ok_tilt:
                    self._move(tilt, tilt.spec.to_steps(tilt.spec.start_degrees), t)
            else:
                self._report(pan, t)
            self._busy_until = t
        elif cmd in ("hp", "ht"):
            axis = pan if cmd == "hp" else tilt
            t, ok = self._reference(axis, t)
            if ok:
                self._move(axis, axis.spec.to_steps(axis.spec.start_degrees), t)
            else:
                self._report(axis, t)
            self._busy_until = t
        elif cmd in ("p", "t"):
            axis = pan if cmd == "p" else tilt
            now_degrees = axis.spec.to_degrees(axis.counter)
            self._move_limited(axis, axis.spec.to_steps(now_degrees + value), t)
        elif cmd in ("pa", "ta"):
            axis = pan if cmd == "pa" else tilt
            if axis.referenced:
                self._move_limited(axis, axis.spec.to_steps(value), t)
            else:
                hint = "hp" if axis is pan else "ht"
                self._emit(t, f"{axis.name} ist nicht referenziert -> zuerst {hint} oder home")
        elif cmd in ("ps", "ts"):
            axis = pan if cmd == "ps" else tilt
            self._move_limited(axis, axis.counter + arduino_lround(value), t)
        elif cmd == "s":
            for line in self._status_lines():
                self._emit(t, line)
        elif cmd == "h":
            self.servo_angle = SERVO_HOLD
            self._emit(t, "Riegel HALTEN")
        elif cmd == "r":
            self.servo_angle = SERVO_RELEASE
            self.fired += 1
            self._emit(t, "Riegel AUSLOESEN")
            t += self._scaled(LATCH_DELAY)
            self.servo_angle = SERVO_HOLD
            self._emit(t, "Riegel wieder HALTEN")
            self._busy_until = t
        elif cmd == "w":
            self.servo_angle = max(0, min(180, int(value)))
            self._emit(t, f"Servo auf {self.servo_angle}")
        elif cmd == "on":
            self.motors_on = True
            self._emit(t, "Motoren bestromt")
        elif cmd == "off":
            self.motors_on = False
            pan.referenced = tilt.referenced = False
            self._emit(t, "Motoren stromlos (von Hand drehbar) - Referenz verloren")
        elif cmd == "x":
            self._emit(t, "NOT-STOPP")
            for axis in (pan, tilt):
                if axis.moving_until > t:      # angehalten: Meldung sofort
                    axis.moving_until = t
                    self._report(axis, t)
        else:
            self._emit(t, f"Unbekannt: {c}")
            self._emit(t, HELP)

    # --- für Tests und spätere Simulationen ---

    def restart(self) -> None:
        """Arduino startet neu (z. B. Strom kurz weg): Zähler auf 0, Referenz verloren."""
        with self._lock:
            for axis in self.axes.values():
                axis.counter = 0
                axis.referenced = False
                axis.position_known = False
                axis.report_token += 1
            self._busy_until = self._now()
            self._start = time.monotonic() - self._now()
            self._setup_at(self._now())

    def _setup_at(self, t: float) -> None:
        for line in ["=== Dartmaschine Test mit Referenzfahrt ===", "Motoren bestromt", HELP,
                     *self._status_lines()]:
            self._emit(t + self._scaled(1.5), line)

    def lose_steps(self, axis: str, steps: int) -> None:
        """Achse verdreht sich, ohne dass der Arduino es merkt (z. B. durch den Rückstoss)."""
        a = self.axes[axis]
        a.physical += steps
