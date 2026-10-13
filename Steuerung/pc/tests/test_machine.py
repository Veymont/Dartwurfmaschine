"""Maschine im Hintergrund fahren, geprüft mit dem Simulator."""

import time

import pytest

from dartcontrol.config import load_config
from dartcontrol.link import ArduinoLink
from dartcontrol.machine import Machine
from dartcontrol.simulator import SimulatedArduino

CONFIG = load_config(use_local=False)


def wait_until(condition, timeout=5.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.01)
    return False


@pytest.fixture
def machine():
    sim = SimulatedArduino(CONFIG, time_factor=0)
    link = ArduinoLink(sim, CONFIG.axes)
    link.drain()
    m = Machine(link, CONFIG)
    m.sim = sim
    m.start()
    yield m
    m.close()


def test_status_at_start(machine):
    assert wait_until(lambda: machine.axes["Pan"].degrees is not None)
    assert not machine.referenced
    assert machine.ready_to_fire().startswith("Nicht referenziert")


def test_jog_needs_reference(machine):
    wait_until(lambda: machine.axes["Pan"].degrees is not None)
    machine.jog("Pan", -1.0)
    assert "nicht referenziert" in machine.message
    assert machine.sim.commands == ["s"]


def test_home_then_jog_and_fire(machine):
    machine.home()
    assert wait_until(lambda: machine.referenced and machine.idle)
    start = CONFIG.pan.start_degrees
    assert machine.axes["Pan"].steps == CONFIG.pan.to_steps(start)
    machine.jog("Pan", -1.0)
    machine.jog("Pan", -1.0)           # zwei Tastendrücke (nach links, rechts ist die Grenze näher)
    machine.jog("Tilt", -0.1)
    assert wait_until(lambda: machine.idle)
    assert machine.axes["Pan"].steps == CONFIG.pan.to_steps(CONFIG.pan.to_degrees(CONFIG.pan.to_steps(start)) - 2.0)
    assert machine.axes["Tilt"].steps == CONFIG.tilt.to_steps(2.1)
    assert machine.ready_to_fire() is None
    machine.fire()
    assert wait_until(lambda: machine.fired == 1)
    assert machine.sim.fired == 1


def test_jog_is_clamped_to_limits(machine):
    machine.home()
    assert wait_until(lambda: machine.referenced and machine.idle)
    machine.jog("Pan", 50.0)
    assert wait_until(lambda: machine.idle)
    assert machine.axes["Pan"].steps == CONFIG.pan.to_steps(CONFIG.pan.max_degrees)
    assert "Grenze" in machine.message or machine.message == "Fahrt fertig."


def test_fire_refused_before_home(machine):
    wait_until(lambda: machine.axes["Pan"].degrees is not None)
    machine.fire()
    assert wait_until(lambda: "Nicht ausgelöst" in machine.message)
    assert machine.sim.fired == 0


def test_emergency_stop_clears_targets(machine):
    machine.home()
    assert wait_until(lambda: machine.referenced and machine.idle)
    machine.emergency_stop()
    assert "x" in machine.sim.commands
    assert all(s.target is None for s in machine.axes.values())


def test_jog_to_lower_pan_limit_does_not_loop(machine):
    # Pan 1.0 Grad = 4.44 Schritte: Python rundet auf 4, der Arduino kürzt auf 5 (aufgerundete Grenze)
    machine.home()
    assert wait_until(lambda: machine.referenced and machine.idle)
    machine.jog("Pan", -50.0)
    assert wait_until(lambda: machine.idle)
    assert machine.axes["Pan"].steps == CONFIG.pan.min_steps == 5
    time.sleep(0.3)
    assert machine.sim.commands.count("pa 1.1250") == 1      # 5 Schritte genau, nicht endlos wiederholt


def test_stale_error_is_cleared_when_firing(machine):
    machine.home()
    assert wait_until(lambda: machine.referenced and machine.idle)
    machine.error = "alter Fehler"
    machine.fire()
    assert machine.error is None and machine.fire_problem is None
    assert wait_until(lambda: machine.fired == 1)


def test_fire_problem_is_reported(machine):
    wait_until(lambda: machine.axes["Pan"].degrees is not None)
    machine.fire()
    assert wait_until(lambda: machine.fire_problem is not None)
    assert "referenziert" in machine.fire_problem


def test_arduino_restart_loses_reference(machine):
    machine.home()
    assert wait_until(lambda: machine.referenced and machine.idle)
    machine.sim.restart()
    assert wait_until(lambda: machine.restarts == 1)
    assert not machine.referenced


def test_target_between_steps_is_reached(machine):
    """Ein Winkel knapp unter einer halben Stufe: gesendet (4 Stellen) und erwartet müssen gleich runden."""
    machine.home()
    assert wait_until(lambda: machine.referenced and machine.idle)
    machine.move_to(tilt=13.350858206442359)       # = 12145.46 Schritte, gesendet 13.3509 = 12145.54
    assert wait_until(lambda: machine.idle)
    assert machine.axes["Tilt"].steps == 12145
    assert "nicht erreicht" not in machine.message


def test_pan_targets_are_always_approached_from_below(machine):
    """Spiel bei Pan: nach links erst etwas weiter, dann von unten aufs Ziel; nach rechts direkt."""
    assert CONFIG.pan_approach_degrees > 0
    machine.home()
    assert wait_until(lambda: machine.referenced and machine.idle)
    start = len(machine.sim.commands)
    machine.move_to(pan=10.0)                                        # nach links (Start 12°)
    assert wait_until(lambda: machine.idle and machine.axes["Pan"].steps == CONFIG.pan.to_steps(10.0))
    pans = [c for c in machine.sim.commands[start:] if c.startswith("pa ")]
    assert len(pans) == 2 and float(pans[0][3:]) < float(pans[1][3:]) == pytest.approx(9.9, abs=1e-3)
    start = len(machine.sim.commands)
    machine.move_to(pan=14.0)                                        # nach rechts: eine Fahrt
    assert wait_until(lambda: machine.idle and machine.axes["Pan"].steps == CONFIG.pan.to_steps(14.0))
    assert len([c for c in machine.sim.commands[start:] if c.startswith("pa ")]) == 1
