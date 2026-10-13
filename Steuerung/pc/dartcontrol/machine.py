"""Die Maschine im Hintergrund fahren, damit das Fenster nicht einfriert.

Eine Fahrt mit Tilt kann 10 s dauern, die Referenzfahrt noch länger. Würde
das Fenster so lange warten, könnte ich in dieser Zeit weder das Kamerabild
sehen noch den Not-Stopp drücken. Deshalb erledigt ein eigener Thread die
Befehle an den Arduino nacheinander. Das Fenster gibt nur Aufträge und liest
den Zustand.

Pan und Tilt haben einen **Sollwert** (Grad ab Klick). Die Tasten im
Handbetrieb verschieben nur den Sollwert, der Thread fährt dann dorthin.
Mehrere Tastendrücke während einer Fahrt werden so zu einer Fahrt
zusammengefasst.
"""

from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass

from .config import AxisSpec, ControlConfig
from .link import ArduinoError, ArduinoLink
from .protocol import AxisReport


@dataclass
class AxisState:
    degrees: float | None = None    # wo die Achse steht (letzte Meldung des Arduino)
    steps: int | None = None
    referenced: bool = False
    target: float | None = None     # Sollwert in Grad, None = keiner


class Machine:
    """Befehle an den Arduino in einem eigenen Thread, Zustand für das Fenster."""

    def __init__(self, link: ArduinoLink, config: ControlConfig):
        self.link = link
        self.config = config
        self.axes = {"Pan": AxisState(), "Tilt": AxisState()}
        self.busy = False               # gerade ein Befehl unterwegs
        self.message = ""               # letzte Meldung für das Fenster
        self.error: str | None = None   # letzter Fehler
        self.fired = 0                  # wie oft ausgelöst wurde
        self.last_fire_time: float | None = None
        self.fire_problem: str | None = None   # warum der letzte Auslöse-Auftrag nicht ausgeführt wurde
        self.restarts = 0               # wie oft der Arduino während der Sitzung neu gestartet hat
        self.powered = True             # Motoren bestromt (nach «off» False, bis zur nächsten Referenzfahrt)
        self.checks_done = 0            # wie viele Kontrollfahrten (Schrittverlust-Wächter) fertig sind
        self.last_check: dict[str, int | None] = {}   # Schritte daneben pro Achse (None = keine Angabe)
        self._seen_link_restarts = link.restart_count
        self._jobs: queue.Queue = queue.Queue()
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    # --- Aufträge vom Fenster ---

    def start(self) -> None:
        self._thread.start()
        self._jobs.put(("status",))

    def close(self) -> None:
        self._stop.set()
        self._thread.join(2.0)

    def home(self) -> None:
        """Referenzfahrt beider Achsen (schaltet die Motoren vorher ein)."""
        self._jobs.put(("home",))

    def power_off(self) -> None:
        """Motoren stromlos: die Maschine lässt sich von Hand bewegen, die Referenz ist danach verloren."""
        self._jobs.put(("power", False))

    def refresh(self) -> None:
        self._jobs.put(("status",))

    def check_reference(self, axes) -> None:
        """Schrittverlust-Wächter: Achsen kurz an den Endschalter fahren und die Abweichung lesen."""
        self._jobs.put(("check", tuple(axes)))

    def fire(self) -> None:
        """Auslösen. Nur aufrufen, nachdem der Mensch es bestätigt hat (Countdown im Fenster)."""
        with self._lock:                # alte Fehler dürfen den neuen Schuss nicht als gescheitert melden
            self.error = None
            self.fire_problem = None
        self._jobs.put(("fire",))

    def jog(self, axis: str, delta_degrees: float) -> None:
        """Sollwert einer Achse verschieben (Handbetrieb)."""
        with self._lock:
            state = self.axes[axis]
            if not state.referenced or state.degrees is None:
                self.message = f"{axis} ist nicht referenziert: zuerst H (Referenzfahrt)."
                return
            base = state.target if state.target is not None else state.degrees
            self._set_target(axis, base + delta_degrees)

    def move_to(self, pan: float | None = None, tilt: float | None = None) -> None:
        """Sollwerte setzen (z. B. nach einer Korrektur)."""
        with self._lock:
            for axis, value in (("Pan", pan), ("Tilt", tilt)):
                if value is not None:
                    self._set_target(axis, value)

    def emergency_stop(self) -> None:
        """Not-Stopp: sofort x schicken, alle Aufträge und Sollwerte verwerfen."""
        self.link.stop()
        with self._lock:
            while not self._jobs.empty():
                self._jobs.get_nowait()
            for state in self.axes.values():
                state.target = None
            self.message = "Not-Stopp geschickt."

    # --- Zustand für das Fenster ---

    @property
    def referenced(self) -> bool:
        return all(s.referenced for s in self.axes.values())

    @property
    def idle(self) -> bool:
        """Kein Befehl unterwegs, kein Auftrag wartet, alle Sollwerte erreicht."""
        with self._lock:
            return not self.busy and self._jobs.empty() and not self._pending_axes()

    def ready_to_fire(self) -> str | None:
        """None, wenn ausgelöst werden darf, sonst der Grund dagegen."""
        if not self.powered:
            return "Motoren stromlos: zuerst Enter (einschalten und Referenzfahrt)."
        if not self.referenced:
            return "Nicht referenziert: zuerst H (Referenzfahrt)."
        if not self.idle:
            return "Die Maschine faehrt noch."
        return None

    # --- intern ---

    def _spec(self, axis: str) -> AxisSpec:
        return self.config.axes[axis]

    def _set_target(self, axis: str, degrees: float) -> None:
        spec = self._spec(axis)
        clamped = min(max(degrees, spec.min_degrees), spec.max_degrees)
        if clamped != degrees:
            self.message = f"{axis}: Grenze {clamped:.2f} Grad erreicht."
        self.axes[axis].target = clamped

    def _pending_axes(self) -> dict[str, float]:
        """Achsen, deren Sollwert (in Schritten gerundet) noch nicht erreicht ist."""
        pending = {}
        for axis, state in self.axes.items():
            if state.target is None or state.steps is None:
                continue
            if self._spec(axis).reachable_steps(state.target) != state.steps:
                pending[axis] = state.target
        return pending

    def _update_positions(self, positions: dict[str, AxisReport]) -> None:
        with self._lock:
            for axis, report in positions.items():
                state = self.axes[axis]
                state.degrees = self._spec(axis).to_degrees(report.steps)
                state.steps = report.steps
                state.referenced = report.referenced

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                job = self._jobs.get(timeout=0.05)
            except queue.Empty:
                with self._lock:
                    pending = self._pending_axes()
                job = ("move", pending) if pending else None
            if job is None:
                self.link.drain()       # verspätete Meldungen lesen (z. B. nach Not-Stopp)
                self._update_positions(dict(self.link.last_positions))
                self._check_restart()
                continue
            self.busy = True
            try:
                self._execute(job)
                self.error = None
            except ArduinoError as e:
                self.error = str(e)
                self.message = str(e)
                with self._lock:        # nicht endlos wiederholen
                    for state in self.axes.values():
                        state.target = None
                self._update_positions(dict(self.link.last_positions))
            finally:
                self._check_restart()
                self.busy = False

    def _check_restart(self) -> None:
        """Hat sich der Arduino neu gemeldet (Strom weg, Reset)? Dann ist die Referenz verloren."""
        if self.link.restart_count == self._seen_link_restarts:
            return
        self._seen_link_restarts = self.link.restart_count
        with self._lock:
            for state in self.axes.values():
                state.referenced = False
                state.target = None
        self.restarts += 1
        self.message = "Der Arduino hat neu gestartet: Referenz verloren, neue Referenzfahrt nötig."

    def _execute(self, job: tuple) -> None:
        kind = job[0]
        if kind == "status":
            s = self.link.status()
            with self._lock:
                for axis, degrees, referenced in (("Pan", s.pan_degrees, s.pan_referenced),
                                                  ("Tilt", s.tilt_degrees, s.tilt_referenced)):
                    state = self.axes[axis]
                    state.steps = self._spec(axis).to_steps(degrees)
                    state.degrees = self._spec(axis).to_degrees(state.steps)
                    state.referenced = referenced
            self.message = "Status gelesen." if self.referenced else \
                "Nicht referenziert: H druecken (Referenzfahrt)."
        elif kind == "power":
            on = job[1]
            self.link.power(on)
            with self._lock:
                self.powered = on
                if not on:
                    for state in self.axes.values():
                        state.referenced = False
                        state.target = None
            self.message = "Motoren an." if on else "Motoren stromlos (von Hand bewegbar, Referenz verloren)."
        elif kind == "home":
            self.message = "Motoren an, Referenzfahrt läuft …"
            self.link.power(True)       # nach «off» sind die Treiber aus; «home» schaltet sie nicht selbst ein
            self.powered = True
            reply = self.link.home()
            self._update_positions(reply.positions)
            with self._lock:
                for state in self.axes.values():
                    state.target = None
            self.message = "Referenzfahrt fertig."
        elif kind == "check":
            results: dict[str, int | None] = {}
            for axis in job[1]:
                self.message = f"Kontrolle: Referenzfahrt {axis} …"
                reply = self.link.home_axis(axis)
                self._update_positions(reply.positions)
                results[axis] = reply.deviations.get(axis)
                with self._lock:
                    self.axes[axis].target = None
            self.last_check = results
            self.checks_done += 1
            parts = [f"{a} {d:+d} Schritte" if d is not None else f"{a} ohne Angabe (Sketch zu alt?)"
                     for a, d in results.items()]
            self.message = "Kontrolle fertig: " + ", ".join(parts)
        elif kind == "move":
            targets = job[1]
            # Genau den Winkel des Zielschritts schicken. Sonst rundet der Arduino den mit
            # 4 Nachkommastellen gesendeten Wert manchmal auf den Nachbarschritt (z. B. Tilt
            # 13.350858 Grad = 12145.46 Schritte, gesendet 13.3509 = 12145.54) und die
            # Maschine meldet fälschlich «Sollwert nicht erreicht».
            exact = {axis: self._spec(axis).to_degrees(self._spec(axis).reachable_steps(value))
                     for axis, value in targets.items()}
            self._approach_pan_from_below(exact.get("Pan"))
            reply = self.link.move_to(pan=exact.get("Pan"), tilt=exact.get("Tilt"))
            self._update_positions(reply.positions)
            warnings = list(reply.warnings)
            with self._lock:            # Sollwert nicht erreicht (z. B. Endschalter): nicht endlos wiederholen
                for axis, sent in targets.items():
                    state = self.axes[axis]
                    if state.target == sent and self._spec(axis).reachable_steps(sent) != state.steps:
                        state.target = None
                        warnings.append(f"{axis} hat den Sollwert {sent:.2f} Grad nicht erreicht.")
            self.message = "; ".join(warnings) if warnings else "Fahrt fertig."
        elif kind == "fire":
            problem = self._fire_blocker()
            if problem:
                self.fire_problem = problem
                self.message = f"Nicht ausgelöst: {problem}"
                return
            self.link.fire()
            self.fired += 1
            self.last_fire_time = time.monotonic()
            self.message = "Ausgelöst."

    def _approach_pan_from_below(self, target: float | None) -> None:
        """Spiel bei Pan: Ziele immer von unten (aus der Minus-Richtung) anfahren.

        Pan sitzt direkt auf der Motorwelle und hat keine Schwerkraft, die das
        Spiel auf eine Seite drückt (anders als Tilt). Liegt das Ziel links der
        jetzigen Stellung, fährt Pan zuerst etwas weiter nach links und dann von
        dort aufs Ziel. So endet jede Fahrt in derselben Richtung wie die
        Referenzfahrt, und das Spiel liegt immer auf derselben Seite.
        """
        extra = self.config.pan_approach_degrees
        state = self.axes["Pan"]
        if target is None or extra <= 0 or state.steps is None:
            return
        spec = self._spec("Pan")
        goal = spec.reachable_steps(target)
        before = spec.reachable_steps(target - extra)
        if goal < state.steps and before < goal:
            reply = self.link.move_to(pan=spec.to_degrees(before))
            self._update_positions(reply.positions)

    def _fire_blocker(self) -> str | None:
        """Prüfung direkt vor dem Auslösen im Thread (keine Fahrt offen)."""
        if not self.referenced:
            return "nicht referenziert"
        with self._lock:
            if self._pending_axes():
                return "Sollwert noch nicht erreicht"
        return None
