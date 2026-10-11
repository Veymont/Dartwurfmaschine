"""Ganzer Ablauf ohne Hardware und ohne Fenster: Referenzfahrt, Referenzschuss,
Probeschüsse, Zielen mit Nachstellen. Arduino und Würfe sind simuliert.

Braucht dartvision (gezeichnete Scheibe, Felder); fehlt es, wird übersprungen.
"""

import time

import numpy as np
import pytest

pytest.importorskip("dartvision")

from dartcontrol.aiming import AimPhase                       # noqa: E402
from dartcontrol.camera import SimulatedCamera                # noqa: E402
from dartcontrol.config import load_config                    # noqa: E402
from dartcontrol.link import ArduinoLink                      # noqa: E402
from dartcontrol.machine import Machine                       # noqa: E402
from dartcontrol.sequence import Phase                        # noqa: E402
from dartcontrol.simulator import SimulatedArduino            # noqa: E402
from dartcontrol.station import KEY_SPACE, Station            # noqa: E402
from dartcontrol.throwlog import ThrowLog                     # noqa: E402

CONFIG = load_config(use_local=False)


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def run_shots(tmp_path, shots: int, seed: int = 3):
    sim = SimulatedArduino(CONFIG, time_factor=0)
    link = ArduinoLink(sim, CONFIG.axes)
    link.drain()
    camera = SimulatedCamera(sim, CONFIG.aiming, tmp_path, scatter_mm=6.0, miss_probability=0.0, seed=seed)
    machine = Machine(link, CONFIG)
    machine.start()
    clock = FakeClock()
    station = Station(machine, camera, CONFIG, ThrowLog(tmp_path / "wuerfe.csv"), tmp_path,
                      show=False, clock=clock)
    try:
        for _ in range(20000):
            if station.throw_number >= shots:
                break
            station.step(clock())
            ready = (station.sequence.phase == Phase.IDLE and machine.referenced and machine.idle
                     and not station.aim_needed)
            if ready:
                station._handle_key(KEY_SPACE, clock())
            clock.t += 0.5
            time.sleep(0.002)
    finally:
        machine.close()
    return station, camera, sim


def test_machine_learns_and_hits_bull(tmp_path):
    station, camera, sim = run_shots(tmp_path, shots=15)
    assert station.throw_number == 15
    assert station.aim.phase == AimPhase.AIM
    model = station.aim.model
    # Die Simulation dreht Pan andersherum als die Physik-Annahme: das muss gelernt sein
    assert np.sign(model.A[0, 0]) == np.sign(camera.true_a[0, 0])
    assert model.scatter is not None and 2.0 < model.scatter < 15.0
    # Die letzten 6 Würfe (Zielen aufs Bull) liegen im Mittel nahe am Bull
    last = np.array(station.hits[-6:])
    assert np.linalg.norm(last.mean(axis=0)) < 12.0
    assert sim.fired == 15
    assert (tmp_path / "modell.json").exists()
    lines = (tmp_path / "wuerfe.csv").read_text(encoding="utf-8-sig").splitlines()
    assert len(lines) == 16 and "Referenzschuss" in lines[1] and "Zielen" in lines[-1]
