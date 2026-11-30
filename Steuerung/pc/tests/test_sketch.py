"""Passen Sketch, Konfiguration und Auswertung der Meldungen zusammen?

Ändert jemand den Arduino-Sketch (z. B. Mikroschritte, Grenzen oder die Texte
der Meldungen), schlägt hier ein Test fehl. Dann muss steuerung.yaml oder
protocol.py nachgeführt werden.
"""

import re

import pytest

from dartcontrol.config import SKETCH, load_config

CONFIG = load_config(use_local=False)
SOURCE = SKETCH.read_text(encoding="utf-8")


def constant(name: str) -> float:
    m = re.search(rf"\b{name}\s*=\s*(-?[\d.]+)", SOURCE)
    assert m, f"{name} nicht im Sketch gefunden"
    return float(m.group(1))


def test_steps_per_degree_match():
    micro = constant("MIKROSCHRITTE")
    assert CONFIG.pan.steps_per_degree == pytest.approx(200 * micro / 360, abs=1e-4)
    m = re.search(r"TILT_SCHRITTE_PRO_GRAD\s*=\s*\(([\d.]+)\s*/\s*([\d.]+)\)\s*\*\s*([\d.]+)\s*\*\s*MIKROSCHRITTE",
                  SOURCE)
    assert m, "Formel für TILT_SCHRITTE_PRO_GRAD hat sich geändert"
    nut_mm_per_degree, pitch_mm, full_steps = map(float, m.groups())
    assert CONFIG.tilt.steps_per_degree == pytest.approx(nut_mm_per_degree / pitch_mm * full_steps * micro, abs=1e-4)


@pytest.mark.parametrize("axis, prefix", [("pan", "PAN"), ("tilt", "TILT")])
def test_limits_and_start_match(axis, prefix):
    spec = getattr(CONFIG, axis)
    assert spec.min_degrees == constant(f"{prefix}_MIN_GRAD")
    assert spec.max_degrees == constant(f"{prefix}_MAX_GRAD")
    assert spec.start_degrees == constant(f"{prefix}_START_GRAD")
    assert constant(f"{prefix}_SCHALTER_GRAD") == 0.0   # Nullpunkt = Klick


@pytest.mark.parametrize("prefix", ["PAN", "TILT"])
def test_homing_travel_limits(prefix):
    """Bleibt der Klick aus, fährt die Referenzfahrt nicht beliebig weit (29.11.2026).

    Lage unbekannt: höchstens bis knapp unter die obere Grenze + 2 Grad, damit sie von jeder erlaubten
    Stellung aus den Klick noch findet. Lage bekannt: nur wenig über die erwartete Klick-Stelle hinaus.
    """
    max_deg = constant(f"{prefix}_MAX_GRAD")
    assert max_deg < constant(f"{prefix}_REF_MAXWEG") <= max_deg + 2.0
    assert 0.5 <= constant(f"{prefix}_REF_UEBERLAUF") <= 3.0
    assert f"{prefix.lower()}LageBekannt = {prefix.lower()}Referenziert;" in SOURCE


def test_baudrate_matches():
    assert f"Serial.begin({CONFIG.baudrate})" in SOURCE


@pytest.mark.parametrize("text", [
    ": steht bei ", " Grad (", " Schritte)", "  |  noch moeglich: minus ", "  |  nicht referenziert -> Grenzen unbekannt",
    "Pan-Schalter: ", "  |  Tilt-Schalter: ", "GEDRUECKT", " Grad (referenziert)", " Grad (NICHT referenziert)",
    "=== Dartmaschine", "Riegel AUSLOESEN", "Riegel wieder HALTEN", "NOT-STOPP",
    ": FEHLER - Schalter nicht gefunden", ": Referenzfahrt mit x abgebrochen.", ": Abweichung beim Klick: ",
    "kein Klick an der erwarteten Stelle",
    " ist nicht referenziert -> zuerst ", ": GRENZE - faehrt nur bis zur ", "-Endschalter erreicht -> gestoppt",
    ": ACHTUNG nicht referenziert -> keine Grenzen!", "Unbekannt: ",
])
def test_message_texts_present(text):
    assert text in SOURCE


@pytest.mark.parametrize("command", ["home", "hp", "ht", "p", "t", "pa", "ta", "ps", "ts", "s", "h", "r", "w",
                                     "on", "off", "x"])
def test_commands_present(command):
    assert f'cmd == "{command}"' in SOURCE


def test_servo_angles_come_from_the_sketch():
    """Simulator liest die Servowinkel aus dem Sketch (30.11.2026: halten 35, auslösen 65; vorher 125 / 150)."""
    from dartcontrol.simulator import SERVO_HOLD, SERVO_RELEASE

    assert (SERVO_HOLD, SERVO_RELEASE) == (constant("SERVO_HALTEN"), constant("SERVO_AUSLOESEN"))
    # Unter ca. 90 Grad drückt der Servohebel gegen die Wand
    assert 0 < SERVO_HOLD < SERVO_RELEASE <= 180       # zum Auslösen nach oben (höherer Winkel)


def test_main_program_moves_the_latch_only_with_h_and_r():
    """Das Hauptprogramm stellt den Servo nie direkt mit «w <Winkel>» (nur die Handkonsole mit Rückfrage)."""
    from dartcontrol.config import PC_DIR

    for name in ("link.py", "machine.py", "station.py", "sequence.py", "autorun.py"):
        text = (PC_DIR / "dartcontrol" / name).read_text(encoding="utf-8")
        assert not re.search(r"""send\(\s*f?["']w\b""", text), name
