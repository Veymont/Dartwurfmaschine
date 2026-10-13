"""Meldungen des Arduino-Sketches lesen (und für den Simulator erzeugen).

Der Sketch Steuerung/arduino/Dartmaschine_Homing schreibt Textzeilen, die für
Menschen gedacht sind, z. B.

    Tilt: steht bei 12.00 Grad (10917 Schritte)  |  noch moeglich: minus ...

Hier steht an einer Stelle, wie diese Zeilen aussehen, damit das Programm sie
auswerten kann. Wird ein Text im Sketch geändert, muss er auch hier geändert
werden. Der Test test_sketch.py merkt, wenn die beiden nicht mehr
zusammenpassen.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .config import AxisSpec

# Meldung nach jeder Fahrt (meldePosition im Sketch)
POSITION_RE = re.compile(
    r"^(Pan|Tilt): steht bei (-?\d+\.\d+) Grad \((-?\d+) Schritte\)\s*\|\s*(.*)$")
# Zwei Zeilen auf den Befehl s (status im Sketch)
SWITCHES_RE = re.compile(r"^Pan-Schalter: (GEDRUECKT|frei)\s*\|\s*Tilt-Schalter: (GEDRUECKT|frei)$")
AXES_RE = re.compile(r"^Pan: (-?\d+\.\d+) Grad \((NICHT )?referenziert\)\s*\|\s*"
                     r"Tilt: (-?\d+\.\d+) Grad \((NICHT )?referenziert\)$")

# Kontrolle bei der Referenzfahrt einer schon referenzierten Achse (seit 11.10.2026 im Sketch)
DEVIATION_RE = re.compile(r"^(Pan|Tilt): Abweichung beim Klick: (-?\d+) Schritte")

BANNER = "=== Dartmaschine"                  # erste Zeile nach einem Neustart
LATCH_RELEASE = "Riegel AUSLOESEN"
LATCH_HOLD_AGAIN = "Riegel wieder HALTEN"
MOTORS_ON = "Motoren bestromt"
MOTORS_OFF = "Motoren stromlos"             # danach: Referenz verloren
EMERGENCY_STOP = "NOT-STOPP"
REFERENCED_TEXT = "noch moeglich"            # steht in der Positionsmeldung nur, wenn referenziert


@dataclass(frozen=True)
class AxisReport:
    """Positionsmeldung einer Achse nach einer Fahrt."""
    axis: str            # "Pan" oder "Tilt"
    degrees: float       # wie gemeldet (2 Nachkommastellen)
    steps: int           # genauer Zählerstand im Arduino
    referenced: bool


@dataclass(frozen=True)
class Status:
    """Antwort auf den Befehl s."""
    pan_switch_pressed: bool
    tilt_switch_pressed: bool
    pan_degrees: float
    pan_referenced: bool
    tilt_degrees: float
    tilt_referenced: bool


def parse_position(line: str) -> AxisReport | None:
    m = POSITION_RE.match(line)
    if not m:
        return None
    return AxisReport(m.group(1), float(m.group(2)), int(m.group(3)), REFERENCED_TEXT in m.group(4))


def parse_deviation(line: str) -> tuple[str, int] | None:
    """Achse und Schritte, um die der Zähler beim Klick des Endschalters danebenlag."""
    m = DEVIATION_RE.match(line)
    return (m.group(1), int(m.group(2))) if m else None


def format_deviation(spec: AxisSpec, steps: int) -> str:
    return (f"{spec.name}: Abweichung beim Klick: {steps} Schritte "
            f"({arduino_float(spec.to_degrees(steps))} Grad)")


def parse_status(lines: list[str]) -> Status | None:
    """Sucht die beiden Statuszeilen. None, solange nicht beide da sind."""
    switches = axes = None
    for line in lines:
        switches = SWITCHES_RE.match(line) or switches
        axes = AXES_RE.match(line) or axes
    if switches is None or axes is None:
        return None
    return Status(
        pan_switch_pressed=switches.group(1) == "GEDRUECKT",
        tilt_switch_pressed=switches.group(2) == "GEDRUECKT",
        pan_degrees=float(axes.group(1)), pan_referenced=axes.group(2) is None,
        tilt_degrees=float(axes.group(3)), tilt_referenced=axes.group(4) is None,
    )


def is_error(line: str) -> bool:
    """Referenzfahrt fehlgeschlagen oder abgebrochen, Not-Stopp."""
    return "FEHLER" in line or "abgebrochen" in line or line == EMERGENCY_STOP


def is_refusal(line: str) -> bool:
    """Der Arduino hat einen Befehl nicht ausgeführt."""
    return "ist nicht referenziert" in line or line.startswith("Unbekannt:")


def is_warning(line: str) -> bool:
    """Ausgeführt, aber anders als verlangt (Grenze, Endschalter, keine Grenzen)."""
    return "GRENZE" in line or "Endschalter erreicht" in line or "ACHTUNG" in line


def check_report(report: AxisReport, spec: AxisSpec) -> str | None:
    """Prüft, ob Schritte und Grad zu den Schritten pro Grad der Konfiguration passen."""
    expected = spec.to_degrees(report.steps)
    if abs(expected - report.degrees) > 0.006:
        return (f"{report.axis}: Arduino meldet {report.degrees:.2f} Grad bei {report.steps} Schritten, "
                f"nach der Konfiguration wären es {expected:.2f} Grad. Passen die Schritte pro Grad "
                f"in steuerung.yaml noch zum Sketch?")
    return None


# --- Zeilen so erzeugen, wie der Sketch sie schreibt (für den Simulator) ---

def arduino_float(value: float, digits: int = 2) -> str:
    """Zahl so ausgeben wie Serial.print(wert, 2) auf dem Arduino."""
    sign = "-" if value < 0 else ""
    scaled = int((abs(value) + 0.5 / 10 ** digits) * 10 ** digits)
    whole, frac = divmod(scaled, 10 ** digits)
    return f"{sign}{whole}.{frac:0{digits}d}"


def format_position(spec: AxisSpec, steps: int, referenced: bool) -> str:
    text = (f"{spec.name}: steht bei {arduino_float(spec.to_degrees(steps))} Grad "
            f"({steps} Schritte)")
    if not referenced:
        return text + "  |  nicht referenziert -> Grenzen unbekannt"
    down = steps - spec.min_steps
    up = spec.max_steps - steps
    return (text + f"  |  noch moeglich: minus {arduino_float(spec.to_degrees(down))} Grad "
            f"({down} Schritte), plus {arduino_float(spec.to_degrees(up))} Grad ({up} Schritte)")


def format_status(pan: AxisSpec, tilt: AxisSpec, pan_steps: int, tilt_steps: int,
                  pan_referenced: bool, tilt_referenced: bool,
                  pan_pressed: bool, tilt_pressed: bool) -> list[str]:
    def switch(pressed: bool) -> str:
        return "GEDRUECKT" if pressed else "frei"

    def ref(referenced: bool) -> str:
        return " Grad (referenziert)" if referenced else " Grad (NICHT referenziert)"

    return [
        f"Pan-Schalter: {switch(pan_pressed)}  |  Tilt-Schalter: {switch(tilt_pressed)}",
        f"Pan: {arduino_float(pan.to_degrees(pan_steps))}{ref(pan_referenced)}  |  "
        f"Tilt: {arduino_float(tilt.to_degrees(tilt_steps))}{ref(tilt_referenced)}",
    ]
