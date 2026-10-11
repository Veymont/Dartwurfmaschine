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


def test_baudrate_matches():
    assert f"Serial.begin({CONFIG.baudrate})" in SOURCE


@pytest.mark.parametrize("text", [
    ": steht bei ", " Grad (", " Schritte)", "  |  noch moeglich: minus ", "  |  nicht referenziert -> Grenzen unbekannt",
    "Pan-Schalter: ", "  |  Tilt-Schalter: ", "GEDRUECKT", " Grad (referenziert)", " Grad (NICHT referenziert)",
    "=== Dartmaschine", "Riegel AUSLOESEN", "Riegel wieder HALTEN", "NOT-STOPP",
    ": FEHLER - Schalter nicht gefunden", ": Referenzfahrt mit x abgebrochen.", ": Abweichung beim Klick: ",
    " ist nicht referenziert -> zuerst ", ": GRENZE - faehrt nur bis zur ", "-Endschalter erreicht -> gestoppt",
    ": ACHTUNG nicht referenziert -> keine Grenzen!", "Unbekannt: ",
])
def test_message_texts_present(text):
    assert text in SOURCE


@pytest.mark.parametrize("command", ["home", "hp", "ht", "p", "t", "pa", "ta", "ps", "ts", "s", "h", "r", "w",
                                     "on", "off", "x"])
def test_commands_present(command):
    assert f'cmd == "{command}"' in SOURCE
