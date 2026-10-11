"""Meldungen des Sketches lesen und erzeugen."""

import pytest

from dartcontrol import protocol
from dartcontrol.config import arduino_lround, load_config

CONFIG = load_config(use_local=False)


def test_parse_position_from_real_sketch_output():
    # Beispielzeile aus der Beschreibung des Nutzers (11.10.2026)
    line = ("Tilt: steht bei 12.00 Grad (10917 Schritte)  |  noch moeglich: minus 11.30 Grad "
            "(10280 Schritte), plus 15.00 Grad (13645 Schritte)")
    r = protocol.parse_position(line)
    assert r == protocol.AxisReport("Tilt", 12.0, 10917, True)
    assert protocol.check_report(r, CONFIG.tilt) is None


def test_parse_position_not_referenced_and_negative():
    r = protocol.parse_position("Pan: steht bei -2.25 Grad (-10 Schritte)  |  nicht referenziert -> Grenzen unbekannt")
    assert r == protocol.AxisReport("Pan", -2.25, -10, False)


def test_other_lines_are_no_position():
    assert protocol.parse_position("Pan: Referenzfahrt startet ...") is None
    assert protocol.parse_position("Pan: 5.40 Grad (referenziert)  |  Tilt: 2.20 Grad (referenziert)") is None


def test_parse_status():
    lines = ["Pan-Schalter: GEDRUECKT  |  Tilt-Schalter: frei",
             "Pan: 5.40 Grad (referenziert)  |  Tilt: 2.20 Grad (NICHT referenziert)"]
    s = protocol.parse_status(lines)
    assert s.pan_switch_pressed and not s.tilt_switch_pressed
    assert s.pan_degrees == 5.40 and s.pan_referenced
    assert s.tilt_degrees == 2.20 and not s.tilt_referenced
    assert protocol.parse_status(lines[:1]) is None


@pytest.mark.parametrize("line, error, refusal, warning", [
    ("Pan: FEHLER - Schalter nicht gefunden. Kabel, Stiftpaar und Richtung pruefen!", True, False, False),
    ("Tilt: Referenzfahrt mit x abgebrochen.", True, False, False),
    ("NOT-STOPP", True, False, False),
    ("Pan ist nicht referenziert -> zuerst hp oder home", False, True, False),
    ("Unbekannt: foo", False, True, False),
    ("Pan: GRENZE - faehrt nur bis zur oberen Grenze", False, False, True),
    ("Tilt-Endschalter erreicht -> gestoppt", False, False, True),
    ("Pan: ACHTUNG nicht referenziert -> keine Grenzen! (zuerst home)", False, False, True),
    ("Riegel AUSLOESEN", False, False, False),
])
def test_classify_lines(line, error, refusal, warning):
    assert protocol.is_error(line) == error
    assert protocol.is_refusal(line) == refusal
    assert protocol.is_warning(line) == warning


@pytest.mark.parametrize("value, text", [
    (5.5, "5.50"), (12, "12.00"), (0.0, "0.00"), (-0.001, "-0.00"), (-2.25, "-2.25"), (0.005, "0.01"),
])
def test_arduino_float(value, text):
    assert protocol.arduino_float(value) == text


def test_format_and_parse_round_trip():
    for spec in (CONFIG.pan, CONFIG.tilt):
        for steps in (spec.min_steps, spec.to_steps(spec.start_degrees), spec.max_steps):
            for referenced in (True, False):
                r = protocol.parse_position(protocol.format_position(spec, steps, referenced))
                assert (r.axis, r.steps, r.referenced) == (spec.name, steps, referenced)
                assert protocol.check_report(r, spec) is None


def test_check_report_detects_wrong_steps_per_degree():
    # z. B. Mikroschritte im Sketch auf 16 geändert, Konfiguration nicht
    r = protocol.AxisReport("Pan", 5.5, 49, True)
    assert "Schritte pro Grad" in protocol.check_report(r, CONFIG.pan)


def test_arduino_lround():
    assert [arduino_lround(v) for v in (2.5, -2.5, 2.4999, -0.4)] == [3, -3, 2, 0]


def test_parse_deviation():
    line = "Pan: Abweichung beim Klick: -3 Schritte (-0.68 Grad)"
    assert protocol.parse_deviation(line) == ("Pan", -3)
    assert protocol.parse_deviation(protocol.format_deviation(CONFIG.tilt, 12)) == ("Tilt", 12)
    assert protocol.parse_deviation("Pan: Klick gefunden = 0.00 Grad") is None
