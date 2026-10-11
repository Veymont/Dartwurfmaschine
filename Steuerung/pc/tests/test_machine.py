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
    machine.jog("Pan", 1.0)
    assert "nicht referenziert" in machine.message
    assert machine.sim.commands == ["s"]


def test_home_then_jog_and_fire(machine):
    machine.home()
    assert wait_until(lambda: machine.referenced and machine.idle)
    assert machine.axes["Pan"].steps == 24
    machine.jog("Pan", 1.0)
    machine.jog("Pan", 1.0)            # zwei Tastendrücke
    machine.jog("Tilt", -0.1)
    assert wait_until(lambda: machine.idle)
    assert machine.axes["Pan"].steps == CONFIG.pan.to_steps(5.5 + 2.0)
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
    assert wait_until(lambda: "Nicht ausgeloest" in machine.message)
    assert machine.sim.fired == 0


def test_emergency_stop_clears_targets(machine):
    machine.home()
    assert wait_until(lambda: machine.referenced and machine.idle)
    machine.emergency_stop()
    assert "x" in machine.sim.commands
    assert all(s.target is None for s in machine.axes.values())
