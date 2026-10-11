"""Protokoll der Würfe aus Sicht der Steuerung (CSV-Datei pro Sitzung).

Eine Zeile pro Wurf: wo die Achsen standen (Grad und Schritte), was die Kamera
gemessen hat und wie weit der Treffer vom Ziel weg war. Aus diesen Zeilen
wird später das Modell der Maschine berechnet (Probewürfe, Ausgleichsrechnung).

Format wie beim Kamerateil: Semikolon, Dezimalpunkt, UTF-8 mit BOM, damit
Excel mit Schweizer Einstellung die Datei direkt öffnet.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

COLUMNS = [
    "wurf", "zeit", "pan_grad", "pan_schritte", "tilt_grad", "tilt_schritte",
    "status", "feld", "x_mm", "y_mm", "ziel", "ziel_x_mm", "ziel_y_mm",
    "abweichung_x_mm", "abweichung_y_mm", "warnung_vor_wurf", "hinweise", "kontrollbild",
    "phase", "vorhersage_x_mm", "vorhersage_y_mm", "korrektur_anteil", "ausreisser", "korrektur",
    "feld_sicherheit_prozent", "kamera_verschiebung_mm",
]


@dataclass
class ThrowRow:
    number: int
    pan_degrees: float | None
    pan_steps: int | None
    tilt_degrees: float | None
    tilt_steps: int | None
    ok: bool
    message: str
    field: str | None = None
    x_mm: float | None = None
    y_mm: float | None = None
    target_name: str = ""
    target_mm: tuple[float, float] | None = None
    warning_before: str = ""
    notes: str = ""
    control_image: str = ""
    phase: str = ""
    predicted_mm: tuple[float, float] | None = None
    gain: float | None = None
    outlier: bool = False
    correction: str = ""
    field_confidence: float | None = None     # Wahrscheinlichkeit des Feldes laut Kamerateil (0 bis 1)
    camera_shift_mm: float | None = None      # Kamera verrutscht? (Raster seit dem ersten Wurf)

    @property
    def deviation_mm(self) -> tuple[float, float] | None:
        if not self.ok or self.target_mm is None or self.x_mm is None:
            return None
        return self.x_mm - self.target_mm[0], self.y_mm - self.target_mm[1]


def _fmt(value, digits: int) -> str:
    return "" if value is None else f"{value:.{digits}f}"


class ThrowLog:
    def __init__(self, path: Path):
        self.path = path
        self.rows: list[ThrowRow] = []
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f, delimiter=";").writerow(COLUMNS)

    def add(self, row: ThrowRow) -> None:
        self.rows.append(row)
        dev = row.deviation_mm
        target = row.target_mm or (None, None)
        values = [
            row.number, datetime.now().isoformat(timespec="seconds"),
            _fmt(row.pan_degrees, 3), row.pan_steps if row.pan_steps is not None else "",
            _fmt(row.tilt_degrees, 4), row.tilt_steps if row.tilt_steps is not None else "",
            "ok" if row.ok else row.message, row.field or "",
            _fmt(row.x_mm, 1), _fmt(row.y_mm, 1), row.target_name, _fmt(target[0], 1), _fmt(target[1], 1),
            _fmt(dev[0] if dev else None, 1), _fmt(dev[1] if dev else None, 1),
            row.warning_before, row.notes, row.control_image,
            row.phase, _fmt(row.predicted_mm[0] if row.predicted_mm else None, 1),
            _fmt(row.predicted_mm[1] if row.predicted_mm else None, 1), _fmt(row.gain, 3),
            "ja" if row.outlier else "", row.correction,
            _fmt(None if row.field_confidence is None else 100 * row.field_confidence, 0),
            _fmt(row.camera_shift_mm, 2),
        ]
        with self.path.open("a", newline="", encoding="utf-8") as f:   # BOM nur am Dateianfang
            csv.writer(f, delimiter=";").writerow(values)
