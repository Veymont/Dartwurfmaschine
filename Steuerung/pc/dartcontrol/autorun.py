"""Eine Sitzung automatisch durchspielen (ohne Fenster): für die Simulation und die Tests.

Drückt immer dann die Leertaste, wenn die Maschine bereit ist, und nach
«Kein Dart erkannt» ebenfalls (= nochmals schiessen). Die Zeit läuft dabei
nicht wirklich, sondern wird von einer «Uhr» vorgegeben, die bei jedem
Schritt eine halbe Sekunde weiterspringt. So dauert eine simulierte Sitzung
mit 30 Würfen nur wenige Sekunden.
"""

from __future__ import annotations

import time

from .sequence import Phase
from .station import KEY_ENTER, KEY_SPACE, Station


class StepClock:
    """Uhr, die nur weiterläuft, wenn man sie weiterstellt."""

    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def run_automatic(station: Station, clock: StepClock, shots: int, max_steps: int = 40000) -> None:
    machine = station.machine
    for _ in range(max_steps):
        if station.throw_number >= shots:
            return
        station.step(clock())
        if station.throw_number >= shots:
            return                                        # nach dem letzten Wurf nicht nochmals auslösen
        if station.pending is not None:                   # Retry: gleich nochmals schiessen
            station._handle_key(KEY_ENTER if station.unpowered else KEY_SPACE, clock())
        elif station.unpowered:
            station._handle_key(KEY_ENTER, clock())       # «geladen»: Motoren an, Referenzfahrt
        elif (station.sequence.phase == Phase.IDLE and machine.referenced and machine.idle
              and not station.aim_needed):
            station._handle_key(KEY_SPACE, clock())
        clock.t += 0.5
        time.sleep(0.002)                                 # dem Arbeits-Thread der Maschine Zeit lassen
