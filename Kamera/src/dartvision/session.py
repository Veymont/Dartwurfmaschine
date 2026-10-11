"""Sitzung: Würfe sammeln, Abweichungen berechnen, CSV-Protokoll schreiben.

Pro Wurf n werden berechnet:
1. Treffer p_n in Scheibenkoordinaten (normiert und in mm), Radius, Winkel, Feld
2. Abweichung zum Ziel d_n = p_n - Ziel. Daraus wird später die Korrektur
   berechnet («wohin»).
3. Verschiebung zum Referenzwurf p_n - p_1. Der erste gültige Wurf ist die
   Referenz. Mit Probewürfen ergibt sich daraus später, wie viele mm ein
   Motorschritt ausmacht («wie stark»).

Die CSV-Datei verwendet Semikolon als Trennzeichen und Punkt als
Dezimalzeichen. So öffnet sie Excel mit Schweizer Ländereinstellung direkt.
"""

from __future__ import annotations

import csv
import math
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .config import Config
from .geometry import polar
from .measure import Measurement
from .probability import format_probabilities

CSV_COLUMNS = [
    "wurf", "zeit", "status", "feld", "punkte",
    "x_norm", "y_norm", "x_mm", "y_mm", "radius_mm", "winkel_grad", "abstand_grenze_mm",
    "ziel_dx_norm", "ziel_dy_norm", "ziel_dx_mm", "ziel_dy_mm", "ziel_abstand_mm",
    "ref_dx_norm", "ref_dy_norm", "ref_dx_mm", "ref_dy_mm", "ref_abstand_mm",
    "anzeige_board", "anzeige_passt", "referenzpunkte", "restfehler_mm",
    "wahr_x_mm", "wahr_y_mm", "messfehler_mm", "bild", "hinweise",
    "farbe_raster_prozent", "farbe_feld", "feinanpassung_mm",
    "feld_sicherheit_prozent", "feld_wahrscheinlich", "kamera_verschiebung_mm",
]

# Bei fester Kamera schwankt das erkannte Raster um 0.1-0.3 mm, höchstens ca. 1.2 mm
# (Runde 3, Modell v8). Ab dieser Verschiebung gibt es eine Warnung.
RASTER_WARN_MM = 2.0


class RasterWatch:
    """Überwacht, ob sich Kamera oder Scheibe während einer Sitzung bewegen.

    Das erste erkannte Raster ist die Referenz. Bei jedem weiteren Bild wird
    gemessen, wie weit das neue Raster davon abweicht (in mm auf der Scheibe).
    Die Messung selbst bleibt richtig, solange die Scheibe richtig erkannt wird,
    weil das Raster in jedem Bild neu bestimmt wird. Eine grosse Verschiebung
    heisst aber: Die Kamera ist verrutscht (Halterung prüfen) oder die Scheibe
    wurde in diesem Bild falsch erkannt (Wurf prüfen).
    """

    def __init__(self, radius_mm: float, warn_mm: float = RASTER_WARN_MM):
        self.radius_mm = radius_mm
        self.warn_mm = warn_mm
        self.reference = None

    def check(self, homography) -> tuple[float | None, str | None]:
        """Gibt die Verschiebung zur Referenz in mm und eine Warnung (oder None) zurück."""
        from .geometry import raster_shift

        if homography is None:
            return None, None
        if self.reference is None:
            self.reference = homography.image_to_board
            return 0.0, None
        shift = raster_shift(self.reference, homography.image_to_board) * self.radius_mm
        if shift <= self.warn_mm:
            return shift, None
        return shift, (f"Kamera verrutscht? Das Raster liegt {shift:.1f} mm anders als beim ersten Wurf "
                       f"(normal unter 1 mm). Kamera prüfen oder Wurf kontrollieren.")

    def reset(self) -> None:
        """Nach dem bewussten Umstellen der Kamera: nächstes Raster wird neue Referenz."""
        self.reference = None


@dataclass
class ThrowRecord:
    number: int
    timestamp: float
    measurement: Measurement
    position: tuple[float, float] | None = None       # normiert
    to_target: tuple[float, float] | None = None      # normiert, Treffer - Ziel
    to_reference: tuple[float, float] | None = None   # normiert, Treffer - Referenzwurf
    board_display: int | None = None                  # selbst abgelesene Punktzahl (nicht vom LCD)
    truth: tuple[float, float] | None = None          # richtige Lösung (nur virtuelle Kamera)
    image: str = ""                                   # Kontrollbild, relativ zum Sitzungsordner
    camera_shift_mm: float | None = None              # Verschiebung des Rasters seit dem ersten Wurf

    @property
    def ok(self) -> bool:
        return self.measurement.ok

    @property
    def display_matches(self) -> bool | None:
        """Passt die selbst abgelesene Punktzahl zum erkannten Feld?"""
        if self.board_display is None or not self.ok:
            return None
        return self.measurement.field.score == self.board_display

    @property
    def error(self) -> float | None:
        """Messfehler gegenüber der richtigen Lösung (normiert), nur bei der virtuellen Kamera."""
        if self.truth is None or self.position is None:
            return None
        return math.dist(self.position, self.truth)


def _fmt(value, digits: int) -> str:
    return "" if value is None else f"{value:.{digits}f}"


class Session:
    def __init__(self, config: Config, directory: Path | None = None, prefix: str = ""):
        self.config = config
        if directory is None:
            directory = config.output_dir / f"{prefix}{datetime.now():%Y-%m-%d_%H-%M-%S}"
        self.directory = Path(directory)
        (self.directory / "bilder").mkdir(parents=True, exist_ok=True)
        self.csv_path = self.directory / "wuerfe.csv"
        self.throws: list[ThrowRecord] = []
        self.reference: ThrowRecord | None = None
        self.raster_watch = RasterWatch(config.radius_mm)
        # utf-8-sig: mit BOM, damit Excel die Umlaute richtig anzeigt
        with self.csv_path.open("w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f, delimiter=";").writerow(CSV_COLUMNS)

    def mm(self, value: float | None) -> float | None:
        return None if value is None else value * self.config.radius_mm

    def add(self, measurement: Measurement, timestamp: float | None = None,
            board_display: int | None = None, truth: tuple[float, float] | None = None) -> ThrowRecord:
        """Nimmt einen Wurf auf und schreibt ihn ins Protokoll."""
        number = len(self.throws) + 1
        record = ThrowRecord(number, timestamp or time.time(), measurement,
                             board_display=board_display, truth=truth,
                             image=f"bilder/wurf_{number:03d}.jpg")
        record.camera_shift_mm, warning = self.raster_watch.check(measurement.homography)
        if warning:
            measurement.warnings.append(warning)
        if measurement.ok:
            p = measurement.tip_board
            tx, ty = self.config.target
            record.position = p
            record.to_target = (p[0] - tx, p[1] - ty)
            if self.reference is None:
                self.reference = record
            rx, ry = self.reference.position
            record.to_reference = (p[0] - rx, p[1] - ry)
        self.throws.append(record)
        self._write_row(record)
        return record

    def _write_row(self, rec: ThrowRecord) -> None:
        m = rec.measurement
        mm = self.mm
        pos = rec.position or (None, None)
        tgt = rec.to_target or (None, None)
        ref = rec.to_reference or (None, None)
        truth = rec.truth or (None, None)
        radius, angle = polar(*rec.position) if rec.position else (None, None)
        h = m.homography
        row = [
            rec.number,
            datetime.fromtimestamp(rec.timestamp).isoformat(timespec="seconds"),
            "ok" if m.ok else m.message,
            m.field.name if m.field else "",
            m.field.score if m.field else "",
            _fmt(pos[0], 4), _fmt(pos[1], 4), _fmt(mm(pos[0]), 2), _fmt(mm(pos[1]), 2),
            _fmt(mm(radius), 2), _fmt(angle, 2), _fmt(mm(m.boundary_distance), 2),
            _fmt(tgt[0], 4), _fmt(tgt[1], 4), _fmt(mm(tgt[0]), 2), _fmt(mm(tgt[1]), 2),
            _fmt(mm(math.hypot(*tgt)) if rec.to_target else None, 2),
            _fmt(ref[0], 4), _fmt(ref[1], 4), _fmt(mm(ref[0]), 2), _fmt(mm(ref[1]), 2),
            _fmt(mm(math.hypot(*ref)) if rec.to_reference else None, 2),
            "" if rec.board_display is None else rec.board_display,
            {None: "", True: "ja", False: "nein"}[rec.display_matches],
            len(h.inliers) if h else 0,
            _fmt(mm(h.rms_error) if h else None, 2),
            _fmt(mm(truth[0]), 2), _fmt(mm(truth[1]), 2), _fmt(mm(rec.error), 2),
            rec.image,
            " | ".join(m.warnings),
            "" if m.color_grid is None else f"{100 * m.color_grid:.0f}",
            m.color_field or "",
            _fmt(mm(m.refine_shift), 2),
            "" if m.field_confidence is None else f"{100 * m.field_confidence:.0f}",
            format_probabilities(m.field_probabilities),
            _fmt(rec.camera_shift_mm, 2),
        ]
        with self.csv_path.open("a", newline="", encoding="utf-8-sig") as f:
            csv.writer(f, delimiter=";").writerow(row)

    def summary(self) -> dict[str, float | int | None]:
        """Mittlere Abweichung zum Ziel (systematischer Fehler) und Streuung in mm."""
        devs = [r.to_target for r in self.throws if r.ok]
        result: dict[str, float | int | None] = {"wuerfe": len(self.throws), "gueltig": len(devs)}
        if devs:
            mx = sum(d[0] for d in devs) / len(devs)
            my = sum(d[1] for d in devs) / len(devs)
            spread = math.sqrt(sum((d[0] - mx) ** 2 + (d[1] - my) ** 2 for d in devs) / len(devs))
            result.update(mittel_dx_mm=self.mm(mx), mittel_dy_mm=self.mm(my), streuung_mm=self.mm(spread))
        errors = [r.error for r in self.throws if r.error is not None]
        if errors:
            result["mittlerer_messfehler_mm"] = self.mm(sum(errors) / len(errors))
            result["groesster_messfehler_mm"] = self.mm(max(errors))
        return result
