"""Verbindung zum Arduino über USB (serielle Schnittstelle).

Auf dem Arduino läuft der Sketch Steuerung/arduino/Dartmaschine_Homing. Er
versteht Textbefehle wie «pa 5.5» (Pan auf 5.5 Grad fahren) und antwortet mit
Textzeilen. Dieses Modul schickt die Befehle, wartet auf die Antworten und
liest daraus ab, wo die Achsen stehen. Jede gesendete und empfangene Zeile
kommt mit Zeitstempel in eine Protokolldatei, damit sich später jede Fahrt
nachvollziehen lässt.

Für die echte Verbindung braucht es die Bibliothek pyserial (BSD-3-Lizenz).
Ohne Maschine nimmt man den Simulator (simulator.py) an ihrer Stelle.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable, Protocol

from . import protocol
from .config import AxisSpec, ControlConfig
from .protocol import AxisReport, Status

ARDUINO_USB_VENDOR_ID = 0x2341   # USB-Herstellerkennung von Arduino (UNO R4 Minima: 2341:0069)
STARTUP_WAIT = 2.5               # s; nach einem Neustart meldet sich der Sketch nach 1.5 s


class SerialPort(Protocol):
    """Was die Verbindung vom seriellen Port braucht (pyserial oder Simulator)."""

    def write(self, data: bytes) -> int | None: ...
    def readline(self) -> bytes: ...
    def close(self) -> None: ...


class ArduinoError(RuntimeError):
    """Der Arduino hat einen Fehler gemeldet oder nicht rechtzeitig geantwortet."""

    def __init__(self, message: str, lines: list[str] | None = None):
        super().__init__(message)
        self.lines = lines or []


@dataclass
class Reply:
    """Antwort des Arduino auf einen Befehl."""
    lines: list[str]
    positions: dict[str, AxisReport] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    deviations: dict[str, int] = field(default_factory=dict)   # Schrittverlust laut Referenzfahrt


class SerialLog:
    """Protokolldatei: jede Zeile mit Zeitstempel, -> gesendet, <- empfangen."""

    def __init__(self, path: Path | None):
        self.path = path
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            self._append("# Protokoll der seriellen Verbindung. -> PC an Arduino, <- Arduino an PC")

    def _append(self, text: str) -> None:
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(text + "\n")

    def write(self, direction: str, text: str) -> None:
        if self.path is not None:
            stamp = datetime.now().isoformat(sep=" ", timespec="milliseconds")
            self._append(f"{stamp}  {direction}  {text}")


class ArduinoLink:
    """Spricht mit dem Sketch: Befehle schicken, auf Meldungen warten, Positionen lesen."""

    def __init__(self, port: SerialPort, axes: dict[str, AxisSpec] | None = None,
                 log: SerialLog | None = None, on_line: Callable[[str], None] | None = None):
        self._port = port
        self._axes = axes or {}
        self._log = log or SerialLog(None)
        self._on_line = on_line
        self._buffer = b""
        self.port_name = ""
        self.restarted = False                       # hat sich der Arduino beim Verbinden neu gemeldet?
        self.restart_count = 0                       # wie oft die Startmeldung des Sketches kam
        self.last_positions: dict[str, AxisReport] = {}

    # --- Grundfunktionen ---

    def send(self, command: str) -> None:
        command = command.replace("﻿", "").strip()   # Markierung, die PowerShell manchmal mitschickt
        self._log.write("->", command)
        # Der Sketch versteht nur ASCII; Umlaute usw. werden zu «?» (Arduino meldet «Unbekannt»)
        self._port.write((command + "\n").encode("ascii", errors="replace"))

    def read_line(self, timeout: float = 0.0) -> str | None:
        """Nächste ganze Zeile vom Arduino, oder None, wenn bis timeout (s) keine kommt."""
        deadline = time.monotonic() + timeout
        while True:
            chunk = self._port.readline()
            if chunk:
                self._buffer += chunk
                if self._buffer.endswith(b"\n"):
                    line = self._buffer.decode("ascii", errors="replace").strip()
                    self._buffer = b""
                    if line:
                        self._received(line)
                        return line
                    continue
            if time.monotonic() >= deadline:
                return None

    def _received(self, line: str) -> None:
        self._log.write("<-", line)
        if line.startswith(protocol.BANNER):        # Neustart: alte Positionen gelten nicht mehr
            self.restart_count += 1
            self.last_positions.clear()
        if line.startswith(protocol.MOTORS_OFF):    # stromlos: die Achsen gelten als nicht referenziert
            self.last_positions = {a: replace(r, referenced=False) for a, r in self.last_positions.items()}
        report = protocol.parse_position(line)
        if report is not None:
            self.last_positions[report.axis] = report
        if self._on_line is not None:
            self._on_line(line)

    def drain(self, duration: float = 0.0) -> list[str]:
        """Liest alles, was ansteht, und wartet dabei höchstens duration Sekunden."""
        lines = []
        deadline = time.monotonic() + duration
        while (line := self.read_line(max(0.0, deadline - time.monotonic()))) is not None:
            lines.append(line)
        return lines

    def collect(self, done: Callable[[list[str]], bool], timeout: float, what: str) -> list[str]:
        """Liest Zeilen, bis done(zeilen) erfüllt ist. Nach timeout (s): ArduinoError."""
        lines: list[str] = []
        deadline = time.monotonic() + timeout
        while not done(lines):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ArduinoError(f"Keine vollständige Antwort vom Arduino ({what}) "
                                   f"innerhalb von {timeout:.0f} s.", lines)
            line = self.read_line(min(remaining, 0.2))
            if line is not None:
                lines.append(line)
        return lines

    def _reply(self, lines: list[str]) -> Reply:
        reply = Reply(lines)
        for line in lines:
            report = protocol.parse_position(line)
            deviation = protocol.parse_deviation(line)
            if report is not None:
                reply.positions[report.axis] = report
            elif deviation is not None:
                reply.deviations[deviation[0]] = deviation[1]
            elif protocol.is_warning(line):
                reply.warnings.append(line)
        for report in reply.positions.values():
            spec = self._axes.get(report.axis)
            problem = protocol.check_report(report, spec) if spec else None
            if problem:
                reply.warnings.append(problem)
        return reply

    # --- Befehle des Sketches ---

    def status(self, timeout: float = 3.0) -> Status:
        """Befehl s: Endschalter, Winkel, referenziert ja/nein. Fährt nichts."""
        self.drain()
        self.send("s")
        lines = self.collect(lambda ls: protocol.parse_status(ls) is not None, timeout, "Status")
        return protocol.parse_status(lines)

    def power(self, on: bool, timeout: float = 3.0) -> Reply:
        """Befehle on/off: Motoren bestromen oder stromlos schalten (stromlos = Referenz verloren)."""
        self.drain()
        self.send("on" if on else "off")
        expected = protocol.MOTORS_ON if on else protocol.MOTORS_OFF
        lines = self.collect(lambda ls: any(line.startswith(expected) for line in ls), timeout,
                             "Motoren ein" if on else "Motoren aus")
        return self._reply(lines)

    def home(self, timeout: float = 120.0) -> Reply:
        """Befehl home: Referenzfahrt Pan, dann Tilt, danach auf die Startposition."""
        self.drain()
        self.send("home")

        def done(lines: list[str]) -> bool:
            if any(protocol.is_error(line) for line in lines):
                return True
            axes = {r.axis for r in map(protocol.parse_position, lines) if r}
            return {"Pan", "Tilt"} <= axes

        lines = self.collect(done, timeout, "Referenzfahrt")
        errors = [line for line in lines if protocol.is_error(line)]
        if errors:
            lines += self.drain(0.5)
            raise ArduinoError(f"Referenzfahrt fehlgeschlagen: {errors[0]}", lines)
        reply = self._reply(lines)
        missing = [axis for axis, r in reply.positions.items() if not r.referenced]
        if missing:
            raise ArduinoError(f"Nach der Referenzfahrt nicht referenziert: {', '.join(missing)}", lines)
        return reply

    def home_axis(self, axis: str, timeout: float = 90.0) -> Reply:
        """Befehle hp/ht: Referenzfahrt nur einer Achse, danach auf ihre Startposition.

        War die Achse schon referenziert, meldet der Sketch dabei, wie viele
        Schritte sein Zähler danebenlag (reply.deviations). So lässt sich
        prüfen, ob die Achse Schritte verloren hat.
        """
        self.drain()
        self.send({"Pan": "hp", "Tilt": "ht"}[axis])

        def done(lines: list[str]) -> bool:
            if any(protocol.is_error(line) for line in lines):
                return True
            return axis in {r.axis for r in map(protocol.parse_position, lines) if r}

        lines = self.collect(done, timeout, f"Referenzfahrt {axis}")
        errors = [line for line in lines if protocol.is_error(line)]
        if errors:
            lines += self.drain(0.5)
            raise ArduinoError(f"Referenzfahrt {axis} fehlgeschlagen: {errors[0]}", lines)
        reply = self._reply(lines)
        if not reply.positions[axis].referenced:
            raise ArduinoError(f"{axis} nach der Referenzfahrt nicht referenziert.", lines)
        return reply

    def move_to(self, pan: float | None = None, tilt: float | None = None,
                timeout: float = 60.0) -> Reply:
        """Befehle pa/ta: Achsen auf Winkel (Grad ab Klick) fahren und warten, bis sie stehen.

        Beide Achsen fahren gleichzeitig. Ziele ausserhalb der Grenzen kürzt der
        Arduino auf die Grenze; das steht dann in reply.warnings.
        """
        commands = [(axis, cmd, value) for axis, cmd, value in
                    (("Pan", "pa", pan), ("Tilt", "ta", tilt)) if value is not None]
        if not commands:
            return Reply([])
        self.drain()
        for _, cmd, value in commands:
            self.send(f"{cmd} {value:.4f}")
        expected = {axis for axis, _, _ in commands}

        def done(lines: list[str]) -> bool:
            if any(protocol.is_refusal(line) or protocol.is_error(line) for line in lines):
                return True
            return expected <= {r.axis for r in map(protocol.parse_position, lines) if r}

        lines = self.collect(done, timeout, "Fahrt")
        bad = [line for line in lines if protocol.is_refusal(line) or protocol.is_error(line)]
        if bad:
            lines += self.drain(0.3)
            raise ArduinoError(f"Fahrt nicht ausgeführt: {bad[0]}", lines)
        return self._reply(lines)

    def fire(self, timeout: float = 3.0) -> Reply:
        """Befehl r: Riegel ziehen, der Dart fliegt.

        Nur über einen Ablauf aufrufen, in dem der Mensch das Auslösen
        ausdrücklich bestätigt hat. Diese Funktion selbst prüft nichts.
        """
        self.drain()
        self.send("r")
        lines = self.collect(lambda ls: protocol.LATCH_HOLD_AGAIN in ls, timeout, "Auslösen")
        return self._reply(lines)

    def stop(self) -> None:
        """Befehl x: Not-Stopp, beide Motoren halten sofort an."""
        self.send("x")

    def close(self) -> None:
        self._port.close()


# --- Verbindung herstellen ---

def is_arduino(port_info) -> bool:
    return (getattr(port_info, "vid", None) == ARDUINO_USB_VENDOR_ID
            or "arduino" in (getattr(port_info, "description", "") or "").lower())


def describe_port(port_info) -> str:
    text = f"{port_info.device}: {port_info.description}"
    if getattr(port_info, "vid", None) is not None:
        text += f" (USB {port_info.vid:04X}:{port_info.pid:04X})"
    return text


def list_serial_ports() -> list:
    from serial.tools import list_ports
    return sorted(list_ports.comports(), key=lambda p: p.device)


def find_arduino_port(ports: Iterable | None = None) -> str:
    """Sucht genau einen Arduino unter den seriellen Anschlüssen und gibt seinen Namen (z. B. COM3)."""
    ports = list_serial_ports() if ports is None else list(ports)
    candidates = [p for p in ports if is_arduino(p)]
    if len(candidates) == 1:
        return candidates[0].device
    listing = "\n".join("  " + describe_port(p) for p in ports) or "  (keine)"
    if not candidates:
        raise ArduinoError("Kein Arduino gefunden. Ist er per USB angeschlossen? "
                           f"Gefundene Anschlüsse:\n{listing}")
    raise ArduinoError("Mehr als ein Arduino gefunden. Bitte den richtigen mit --port angeben "
                       f"(oder in steuerung.yaml eintragen):\n{listing}")


def open_serial(port_name: str, baudrate: int) -> SerialPort:
    import serial

    try:
        return serial.Serial(port_name, baudrate, timeout=0.05)
    except serial.SerialException as e:
        raise ArduinoError(f"{port_name} lässt sich nicht öffnen: {e}\n"
                           "Ist der serielle Monitor der Arduino IDE noch offen? "
                           "Er muss geschlossen sein, weil immer nur ein Programm den Port "
                           "benutzen kann.") from e


def connect(config: ControlConfig, port: str | None = None, simulation: bool = False,
            log_path: Path | None = None, on_line: Callable[[str], None] | None = None,
            startup_wait: float = STARTUP_WAIT) -> ArduinoLink:
    """Öffnet die Verbindung (oder den Simulator) und liest, was der Arduino beim Start meldet."""
    if simulation:
        from .simulator import SimulatedArduino

        serial_port, name = SimulatedArduino(config), "Simulator"
    else:
        name = port or config.port or find_arduino_port()
        serial_port = open_serial(name, config.baudrate)
    link = ArduinoLink(serial_port, config.axes, SerialLog(log_path), on_line)
    link.port_name = name
    link.simulator = serial_port if simulation else None   # für simulierte Würfe
    startup = link.drain(startup_wait)
    link.restarted = any(line.startswith(protocol.BANNER) for line in startup)
    return link
