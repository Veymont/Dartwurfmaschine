"""Ablauf eines Schusses: Countdown, Auslösen, Warten, Messen.

Festgelegt mit mir am 11.10.2026:

1. Leertaste startet einen Countdown (3 s). **Jede Taste bricht ab.**
2. Vorher prüft die Kamera, ob noch ein Dart in der Scheibe steckt. Wenn ja,
   erscheint eine Warnung während des Countdowns, ausgelöst wird trotzdem
   (ich kann ja mit jeder Taste abbrechen).
3. Am Ende des Countdowns löst die Maschine aus (Befehl r).
4. Nach einer Wartezeit (1.5 s), wenn der Dart ruhig steckt, misst die
   Kamera automatisch.
5. Danach fährt die Maschine sofort auf die neue Position (sobald die
   Korrekturrechnung eingebaut ist).

Diese Klasse kennt weder Fenster noch Arduino. Sie sagt nur, was als
Nächstes zu tun ist. Dadurch lässt sie sich ohne Hardware testen.
"""

from __future__ import annotations

import math
from enum import Enum


class Phase(Enum):
    IDLE = "bereit"
    COUNTDOWN = "Countdown"
    FIRING = "loest aus"
    SETTLING = "wartet auf ruhigen Dart"


class ShotSequence:
    FIRE_TIMEOUT = 5.0   # s, so lange darf das Auslösen höchstens dauern

    def __init__(self, countdown_seconds: float, settle_seconds: float):
        self.countdown_seconds = countdown_seconds
        self.settle_seconds = settle_seconds
        self.phase = Phase.IDLE
        self.warning: str | None = None   # z. B. «Kamera sieht noch einen Dart»
        self.message = ""
        self._t0 = 0.0
        self._fired_before = 0

    def start(self, now: float, warning: str | None = None) -> None:
        """Leertaste gedrückt (Voraussetzungen hat der Aufrufer geprüft)."""
        self.phase = Phase.COUNTDOWN
        self.warning = warning
        self._t0 = now
        self.message = "Countdown läuft. Jede Taste bricht ab."

    def abort(self, reason: str = "Abgebrochen, nicht ausgelöst.") -> None:
        if self.phase == Phase.COUNTDOWN:
            self.phase = Phase.IDLE
            self.warning = None
            self.message = reason

    def progress(self, now: float) -> float:
        """Anteil des abgelaufenen Countdowns (0 bis 1), für den Fortschrittsring."""
        return min(1.0, max(0.0, (now - self._t0) / self.countdown_seconds)) if self.countdown_seconds else 1.0

    def remaining(self, now: float) -> int:
        """Ganze Sekunden, die im Countdown noch angezeigt werden (3, 2, 1)."""
        return max(1, math.ceil(self.countdown_seconds - (now - self._t0)))

    def tick(self, now: float, fired_count: int, fire_error: str | None = None) -> str | None:
        """Nächster Schritt: "fire" = jetzt auslösen, "measure" = jetzt messen, sonst None.

        fired_count: wie oft die Maschine bisher ausgelöst hat (zählt hoch,
        sobald der Arduino «Riegel wieder HALTEN» gemeldet hat).
        """
        if self.phase == Phase.COUNTDOWN and now - self._t0 >= self.countdown_seconds:
            self.phase = Phase.FIRING
            self._fired_before = fired_count
            self._t0 = now
            self.message = "Löse aus …"
            return "fire"
        if self.phase == Phase.FIRING:
            if fired_count > self._fired_before:
                self.phase = Phase.SETTLING
                self._t0 = now
                self.message = "Ausgelöst. Warte, bis der Dart ruhig steckt …"
            elif fire_error or now - self._t0 > self.FIRE_TIMEOUT:
                self.phase = Phase.IDLE
                self.warning = None
                self.message = f"Auslösen fehlgeschlagen: {fire_error or 'keine Antwort'}"
            return None
        if self.phase == Phase.SETTLING and now - self._t0 >= self.settle_seconds:
            self.phase = Phase.IDLE
            self.warning = None
            self.message = "Messe …"
            return "measure"
        return None
