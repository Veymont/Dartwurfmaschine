"""Aufstellung beim Start (Wunsch 15.11.2026): Standardmasse oder eigene Werte, Rechnung der Bull-Höhe."""

import json
from dataclasses import replace

import pytest

from dartcontrol.aiming import AimController
from dartcontrol.config import Setup, apply_setup, load_config
from dartcontrol.setup_prompt import (ask_setup, choose_setup, cm, good_base_heights, height_problem,
                                      needed_tilt, parse_length, retire_old_calibration, setup_differences,
                                      setup_record)

CONFIG = load_config(use_local=False)


def answers(*texts):
    """Ersatz für input(): gibt die Antworten der Reihe nach zurück und merkt sich die Fragen."""
    queue, asked = list(texts), []

    def ask(prompt):
        asked.append(prompt)
        return queue.pop(0)
    ask.asked = asked
    return ask


def quiet(*_):
    pass


@pytest.mark.parametrize("text, meters", [
    ("82", 0.82), ("82,5", 0.825), ("82.5", 0.825), ("82,5 cm", 0.825), ("820 mm", 0.82), ("820mm", 0.82),
    ("0.82 m", 0.82), ("0,82m", 0.82), ("237", 2.37), (" 173 ", 1.73), ("82 CM", 0.82),
])
def test_lengths_in_cm_mm_or_m(text, meters):
    assert parse_length(text) == pytest.approx(meters)


@pytest.mark.parametrize("text", ["abc", "82 km", "-5", "8 2", "", "82,5,1"])
def test_unknown_input_is_not_guessed(text):
    assert parse_length(text) is None


def test_standard_values_and_bull_height():
    """Standard (29.11.2026, Vorschlag nach dem Höherstellen): 1.730 − (1.100 + 0.225) = 0.405 m über der Spitze."""
    assert CONFIG.setup == Setup(1.100, 2.37, 1.730, "Standard")
    assert CONFIG.tip_height_above_base_m == pytest.approx(0.225)
    assert CONFIG.aiming.bull_height_m == pytest.approx(0.405)
    assert CONFIG.aiming.distance_m == pytest.approx(2.37)
    assert cm(0.825) == "82,5 cm"


@pytest.mark.parametrize("answer", ["", "s", "S", "standard", "Standart", "STD"])
def test_enter_or_s_keeps_the_standard(answer):
    setup = ask_setup(CONFIG.setup, answers(answer), quiet)
    assert setup == replace(CONFIG.setup, source="Standard")


def test_own_values_with_enter_for_the_standard():
    ask = answers("e", "82,5", "", "1735 mm")
    setup = ask_setup(CONFIG.setup, ask, quiet)
    assert setup == Setup(0.825, 2.37, 1.735, "eingegeben")
    assert "[110,0 cm]" in ask.asked[1] and "[237,0 cm]" in ask.asked[2]         # Standard in Klammern


def test_invalid_and_implausible_answers_are_asked_again():
    said = []
    ask = answers("x", "eigene", "hoch", "500", "81", "50 m", "2.5 m", "180")
    setup = ask_setup(CONFIG.setup, ask, said.append)
    assert setup == Setup(0.81, 2.5, 1.80, "eingegeben")
    text = "\n".join(said)
    assert "Bitte s" in text and "Nicht verstanden" in text and "unplausibel" in text


def test_bull_height_follows_the_setup():
    config = apply_setup(CONFIG, Setup(1.00, 2.50, 1.73, "eingegeben"))
    assert config.aiming.bull_height_m == pytest.approx(1.73 - 1.00 - 0.225)
    assert config.aiming.distance_m == 2.50
    assert load_config(use_local=False).setup.base_height_m == 1.100                 # Standard bleibt, wie er ist


def test_without_terminal_the_standard_is_used():
    said = []
    config = choose_setup(CONFIG, interactive=False, reason="kein Terminal für eine Eingabe", say=said.append)
    assert config.setup.source == "Standard" and config.aiming.bull_height_m == pytest.approx(0.405)
    assert "Standardmasse" in said[0] and "kein Terminal" in said[0]
    assert any("Bull über der Dartspitze" in line and "40,5 cm" in line for line in said)
    assert not any("ACHTUNG" in line for line in said)                              # Standard passt zum Tilt


def test_closed_input_falls_back_to_the_standard():
    def closed(prompt):
        raise EOFError
    config = choose_setup(CONFIG, interactive=True, ask=closed, say=quiet)
    assert config.setup.source == "Standard"


def test_calibration_remembers_mechanics_and_setup_and_warns_on_changes():
    config = apply_setup(CONFIG, Setup(0.82, 2.37, 1.73, "eingegeben"))
    c = AimController(config)
    pan, tilt, _ = c.aim()
    c.record(pan, tilt, (5.0, 60.0))
    snap = c.snapshot()
    assert snap["mechanik"] == "2026-11-15" and snap["aufstellung"]["quelle"] == "eingegeben"
    assert json.loads(json.dumps(snap))                                                # speicherbar
    assert setup_differences(snap["aufstellung"], config) == []
    assert setup_differences(snap["aufstellung"], apply_setup(config, Setup(0.825, 2.37, 1.73))) == []   # 5 mm: ok
    moved = setup_differences(snap["aufstellung"], apply_setup(config, Setup(0.84, 2.20, 1.73)))
    assert len(moved) == 2 and "Boden bis Basis" in moved[0] and "Dartspitze bis Scheibe" in moved[1]
    assert setup_differences(None, config) == []


def test_session_record_contains_the_setup():
    record = setup_record(CONFIG)
    assert record["quelle"] == "Standard" and record["bull_ueber_dartspitze_m"] == pytest.approx(0.405)
    assert record["boden_bis_basis_m"] == 1.100 and record["bei_tilt_grad"] == 11.0


def test_calibration_from_the_old_mechanics_is_moved_aside(tmp_path):
    """Kalibrierungen von vor dem 15.11.2026 (ohne Mechanik-Stand) werden nicht verwendet, aber nicht gelöscht."""
    path = tmp_path / "kalibrierung.json"
    old = {"zeit": "2026-10-13T18:09", "modell": {}}
    path.write_text(json.dumps(old), encoding="utf-8")
    said = []
    assert retire_old_calibration(path, old, CONFIG, tmp_path / "aussortiert", said.append) is None
    moved = list((tmp_path / "aussortiert").glob("kalibrierung_alte_mechanik_*.json"))
    assert not path.exists() and len(moved) == 1 and json.loads(moved[0].read_text(encoding="utf-8")) == old
    assert "älteren Mechanik" in said[0]
    current = {"zeit": "2026-11-15T10:00", "mechanik": "2026-11-15", "modell": {}}
    path.write_text(json.dumps(current), encoding="utf-8")
    assert retire_old_calibration(path, current, CONFIG, tmp_path / "aussortiert", said.append) == current
    assert path.exists()


# --- Prüfung der Höhe (29.11.2026): Tilt geht nur noch bis 11° ---

def test_old_height_is_too_low_for_the_tilt_range():
    """Basis 82 cm: oberer Probeschuss (+100 mm) bräuchte ca. 14° Tilt, erlaubt sind 11°."""
    low = apply_setup(CONFIG, Setup(0.82, 2.37, 1.73, "eingegeben"))
    assert needed_tilt(low, 0.100) == pytest.approx(14.0, abs=0.1)
    assert height_problem(low) == "zu tief"
    assert height_problem(CONFIG) is None                                              # Standard 1.10 m passt
    assert height_problem(apply_setup(CONFIG, Setup(1.60, 2.37, 1.73, "eingegeben"))) == "zu hoch"


def test_good_base_heights_lie_around_one_metre():
    lo, hi = good_base_heights(CONFIG)
    assert 0.95 < lo < 1.10 < hi < 1.30
    for base in (lo, hi):
        assert height_problem(apply_setup(CONFIG, Setup(base, 2.37, 1.73, "eingegeben"))) is None


def test_too_low_asks_if_sure_and_yes_keeps_the_values():
    said = []
    ask = answers("e", "82", "", "", "x", "j")
    config = choose_setup(CONFIG, interactive=True, ask=ask, say=said.append)
    assert config.setup.base_height_m == pytest.approx(0.82)
    text = "\n".join(said)
    assert "zu tief" in text and "höchstens 11°" in text and "Passend wäre eine Basis" in text
    assert "Bitte j" in text and "Bist du sicher" in ask.asked[-1]


def test_too_low_and_no_asks_for_the_values_again():
    said = []
    ask = answers("e", "82", "", "", "n", "102", "", "")
    config = choose_setup(CONFIG, interactive=True, ask=ask, say=said.append)
    assert config.setup.base_height_m == pytest.approx(1.02) and config.setup.source == "eingegeben"
    assert "[82,0 cm]" in ask.asked[-3]                                               # neu eingeben: alter Wert in Klammern
    assert sum("ACHTUNG" in line for line in said) == 1


def test_without_terminal_only_a_warning():
    said = []
    low = replace(CONFIG, setup=Setup(0.82, 2.37, 1.73, "Standard"))
    config = choose_setup(low, interactive=False, reason="Simulation", say=said.append)
    assert config.setup.base_height_m == pytest.approx(0.82)
    assert any("zu tief" in line for line in said)
