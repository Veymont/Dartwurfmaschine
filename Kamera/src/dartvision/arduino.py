"""Serielle Verbindung zum Arduino. NOCH NICHT UMGESETZT.

Geplant: Übertragung der Pan/Tilt-Schrittänderung über USB (serielle
Schnittstelle) mit der Bibliothek pyserial (Lizenz BSD-3). Das Protokoll
(z. B. eine Textzeile «PAN 120 TILT -40») wird zusammen mit dem Arduino-Code
festgelegt.
"""

from __future__ import annotations


class ArduinoLink:
    def __init__(self, port: str, baudrate: int = 115200):
        raise NotImplementedError("Kommt in einer späteren Etappe.")

    def send_steps(self, pan: int, tilt: int) -> None:
        raise NotImplementedError("Kommt in einer späteren Etappe.")
