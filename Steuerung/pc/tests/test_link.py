"""Verbindung zum Arduino, geprüft mit dem Simulator (ohne Hardware)."""

from types import SimpleNamespace

import pytest

from dartcontrol.config import load_config
from dartcontrol.link import ArduinoError, ArduinoLink, SerialLog, connect, find_arduino_port
from dartcontrol.simulator import SERVO_HOLD, SimulatedArduino

CONFIG = load_config(use_local=False)


def make_link(tmp_path=None, **sim_args) -> tuple[ArduinoLink, SimulatedArduino]:
    sim = SimulatedArduino(CONFIG, time_factor=0, **sim_args)
    log = SerialLog(tmp_path / "seriell.log" if tmp_path else None)
    link = ArduinoLink(sim, CONFIG.axes, log)
    link.drain()   # Startmeldungen
    return link, sim


def test_connect_simulation_sees_restart(tmp_path):
    link = connect(CONFIG, simulation=True, log_path=tmp_path / "s.log", startup_wait=2.0)
    assert link.restarted
    assert link.port_name == "Simulator"


def test_status_before_home():
    link, _ = make_link()
    s = link.status()
    assert not s.pan_referenced and not s.tilt_referenced
    assert not s.pan_switch_pressed and not s.tilt_switch_pressed


def test_move_refused_before_home():
    link, _ = make_link()
    with pytest.raises(ArduinoError, match="nicht referenziert"):
        link.move_to(pan=5.0)


def test_home_goes_to_start_positions():
    link, sim = make_link()
    reply = link.home()
    pan, tilt = reply.positions["Pan"], reply.positions["Tilt"]
    assert pan.referenced and tilt.referenced
    assert pan.steps == CONFIG.pan.to_steps(CONFIG.pan.start_degrees)   # Startposition nach der Referenzfahrt
    assert tilt.steps == CONFIG.tilt.to_steps(2.2)
    assert sim.axes["Pan"].physical == pan.steps              # Zähler stimmt mit Wirklichkeit überein
    assert reply.warnings == []
    s = link.status()
    assert s.pan_referenced and s.tilt_referenced


def test_home_when_already_on_switch():
    link, sim = make_link(pan_physical_degrees=0.0)
    assert link.status().pan_switch_pressed
    link.home()
    assert sim.axes["Pan"].counter == sim.axes["Pan"].physical


def test_move_both_axes_and_round_to_steps():
    link, _ = make_link()
    link.home()
    reply = link.move_to(pan=7.0, tilt=14.5)
    assert reply.positions["Pan"].steps == 31                 # 7.0 * 4.444 = 31.1 -> 31
    assert reply.positions["Tilt"].steps == CONFIG.tilt.to_steps(14.5)
    assert link.last_positions["Pan"].steps == 31


def test_move_outside_limits_is_clamped_with_warning():
    link, _ = make_link()
    link.home()
    reply = link.move_to(pan=20.0)
    assert reply.positions["Pan"].steps == CONFIG.pan.max_steps
    assert any("GRENZE" in w for w in reply.warnings)


def test_home_fails_with_broken_switch():
    link, _ = make_link(broken_switch="Pan")
    with pytest.raises(ArduinoError, match="FEHLER"):
        link.home()


def test_home_after_power_off_stops_near_the_expected_click_if_the_switch_fails():
    """Klick bleibt aus, Lage bekannt: die Achse fährt nur wenig über die erwartete Stelle hinaus (29.11.2026)."""
    from dartcontrol.simulator import REF_OVERRUN_DEGREES

    link, sim = make_link()
    link.home()
    link.power(False)                      # stromlos nach dem Schuss: Referenz weg, Lage bleibt bekannt
    sim.broken_switch = "Tilt"
    with pytest.raises(ArduinoError, match="erwarteten Stelle"):
        link.home()
    tilt = sim.axes["Tilt"]
    overrun = REF_OVERRUN_DEGREES["Tilt"] * CONFIG.tilt.steps_per_degree
    assert tilt.counter >= -overrun - 2    # nicht 29 Grad unter den Klick gefahren


def test_home_moved_by_hand_fails_once_then_searches_full_way():
    link, sim = make_link()
    link.home()
    link.power(False)
    sim.lose_steps("Pan", round(6 * CONFIG.pan.steps_per_degree))   # von Hand 6 Grad vom Schalter weggedreht
    with pytest.raises(ArduinoError, match="erwarteten Stelle"):
        link.home()
    reply = link.home()                    # danach: Lage unbekannt, voller Weg -> findet den Klick
    assert reply.positions["Pan"].referenced


def test_fire_releases_and_holds_again():
    link, sim = make_link()
    reply = link.fire()
    assert reply.lines[0] == "Riegel AUSLOESEN" and reply.lines[-1] == "Riegel wieder HALTEN"
    assert sim.fired == 1 and sim.servo_angle == SERVO_HOLD


def test_log_file_records_both_directions(tmp_path):
    link, _ = make_link(tmp_path)
    link.status()
    text = (tmp_path / "seriell.log").read_text(encoding="utf-8")
    assert "->  s" in text
    assert "<-  Pan-Schalter: frei" in text


def test_unknown_command_is_refused():
    link, _ = make_link()
    link.send("blabla")
    assert link.read_line(1.0) == "Unbekannt: blabla"


class ChunkedPort:
    """Liefert Zeilen in Stücken, wie pyserial nach einem Timeout."""

    def __init__(self, chunks):
        self.chunks = list(chunks)
        self.written = b""

    def write(self, data):
        self.written += data

    def readline(self):
        return self.chunks.pop(0) if self.chunks else b""

    def close(self):
        pass


def test_read_line_joins_partial_chunks():
    link = ArduinoLink(ChunkedPort([b"Pan: steht bei 5.4", b"0 Grad (24 Schritte)  |  nicht ref", b"",
                                    b"erenziert -> Grenzen unbekannt\r\n"]))
    assert link.read_line(1.0) == "Pan: steht bei 5.40 Grad (24 Schritte)  |  nicht referenziert -> Grenzen unbekannt"
    assert link.last_positions["Pan"].steps == 24


def test_timeout_without_answer():
    link = ArduinoLink(ChunkedPort([]))
    with pytest.raises(ArduinoError, match="Keine vollständige Antwort"):
        link.status(timeout=0.3)


def port(device, vid=None, pid=None, description="USB-Gerät"):
    return SimpleNamespace(device=device, vid=vid, pid=pid, description=description)


def test_find_arduino_port():
    ports = [port("COM1", description="Kommunikationsanschluss"), port("COM3", 0x2341, 0x0069)]
    assert find_arduino_port(ports) == "COM3"
    with pytest.raises(ArduinoError, match="Kein Arduino"):
        find_arduino_port(ports[:1])
    with pytest.raises(ArduinoError, match="Mehr als ein"):
        find_arduino_port(ports + [port("COM7", 0x2341, 0x0069)])


def test_power_off_marks_axes_unreferenced():
    link, sim = make_link()
    link.home()
    assert all(r.referenced for r in link.last_positions.values())
    link.power(False)
    assert not sim.motors_on and not any(r.referenced for r in link.last_positions.values())
    link.power(True)
    assert sim.motors_on
