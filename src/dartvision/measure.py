"""Auswertung eines Bildes: erkannte Punkte -> Treffer in Scheibenkoordinaten.

Ablauf:
1. Der Detector findet Referenzpunkte und Dartspitze im Bild (Pixel).
2. Aus den Referenzpunkten wird die Homographie berechnet (Perspektive herausrechnen).
3. Die Dartspitze wird damit in normierte Scheibenkoordinaten umgerechnet.
4. Daraus folgen Feld, Radius, Winkel und Abstand zur nächsten Feldgrenze.
"""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field as dc_field

from .camera import Frame
from .config import Config
from .detector import Detection, Detector
from .geometry import (Field, HomographyResult, apply_homography, boundary_distance,
                       estimate_homography, score_field)


@dataclass
class Measurement:
    ok: bool
    message: str                                   # Beschreibung des Ergebnisses oder Fehlers
    detection: Detection
    homography: HomographyResult | None = None
    tip_image: tuple[float, float] | None = None   # Eintrittspunkt im Bild (Pixel)
    tip_board: tuple[float, float] | None = None   # Eintrittspunkt, normierte Scheibenkoordinaten
    field: Field | None = None
    boundary_distance: float | None = None         # normiert
    warnings: list[str] = dc_field(default_factory=list)


def measure_detection(detection: Detection, config: Config) -> Measurement:
    """Rechnet eine Erkennung in einen Treffer um (ohne Bild, gut testbar)."""
    refs = detection.reference_points(config.min_confidence)
    homography = estimate_homography(refs, config.ransac_threshold, config.min_reference_points)
    if homography is None:
        return Measurement(False, f"Scheibe nicht erkannt: nur {len(refs)} brauchbare "
                                  f"Referenzpunkte (mindestens {config.min_reference_points} nötig).",
                           detection)

    warnings = []
    if homography.outliers:
        warnings.append(f"Verworfene Referenzpunkte: {', '.join(homography.outliers)}")

    tips = detection.tips(config.min_tip_confidence)
    if not tips:
        return Measurement(False, "Scheibe erkannt, aber keine Dartspitze gefunden.", detection,
                           homography, warnings=warnings)
    if len(tips) > 1:
        warnings.append(f"{len(tips)} Dartspitzen erkannt, die sicherste wird verwendet.")

    tip = tips[0]
    x, y = apply_homography(homography.image_to_board, [(tip.x, tip.y)])[0]
    hit = score_field(x, y, config.rings, config.bull_outer_score)
    return Measurement(
        ok=True,
        message=f"Treffer {hit.name}",
        detection=detection,
        homography=homography,
        tip_image=(tip.x, tip.y),
        tip_board=(float(x), float(y)),
        field=hit,
        boundary_distance=boundary_distance(x, y, config.rings),
        warnings=warnings,
    )


def measure(frame: Frame, detector: Detector, config: Config) -> Measurement:
    """Erkennt und vermisst den Treffer in einem Bild."""
    return measure_detection(detector.detect(frame), config)
