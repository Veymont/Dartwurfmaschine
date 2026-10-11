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
    # Farbprüfung (nur Zusatz, ändert nie das Ergebnis der KI)
    color_grid: float | None = None                # Anteil der Farbstichproben, die zum Raster passen
    color_field: str | None = None                 # "passt", "passt nicht" oder "unsicher"
    refine_shift: float | None = None              # Verschiebung durch die Feinanpassung (normiert)
    # Feldwahrscheinlichkeit, z. B. [("T20", 0.92), ("S20", 0.08)], das wahrscheinlichste zuerst
    field_probabilities: list[tuple[str, float]] = dc_field(default_factory=list)

    @property
    def field_confidence(self) -> float | None:
        """Wahrscheinlichkeit, dass das gemessene Feld stimmt (0 bis 1)."""
        if not self.ok:
            return None
        return dict(self.field_probabilities).get(self.field.name, 0.0)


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
    m = Measurement(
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
    add_field_probabilities(m, config)
    return m


UNCERTAIN_FIELD = 0.8   # unter dieser Wahrscheinlichkeit gibt es einen Hinweis


def add_field_probabilities(m: Measurement, config: Config) -> None:
    """Berechnet die Feldwahrscheinlichkeit (siehe probability.py) und gibt bei
    unsicheren Feldern einen Hinweis."""
    from .probability import field_probabilities, format_probabilities

    m.warnings = [w for w in m.warnings if not w.startswith("Feld unsicher")]
    if not m.ok:
        m.field_probabilities = []
        return
    m.field_probabilities = field_probabilities(*m.tip_board, config.position_sigma_mm / config.radius_mm,
                                                config.rings, config.bull_outer_score)
    if m.field_confidence < UNCERTAIN_FIELD:
        m.warnings.append(f"Feld unsicher: {format_probabilities(m.field_probabilities)}")


_TEMPLATES: dict = {}


def load_template(path):
    """Durchschnittsscheibe für die Feinanpassung laden (einmal pro Programmlauf)."""
    import numpy as np

    if path is None or not path.is_file():
        return None
    key = (str(path), path.stat().st_mtime)
    if key not in _TEMPLATES:
        _TEMPLATES[key] = np.load(path)
    return _TEMPLATES[key]


def apply_refinement(m: Measurement, image, config: Config, template) -> None:
    """Feinanpassung des Rasters mit der Durchschnittsscheibe (siehe refine.py).
    Treffer, Feld und Abstand zur Feldgrenze werden mit dem verbesserten Raster neu berechnet."""
    from .refine import refine_homography

    if m.homography is None or template is None:
        return
    r = refine_homography(image, m.homography.image_to_board, config.rings, template=template)
    if not r.accepted:
        m.warnings.append(f"Feinanpassung nicht übernommen ({r.reason}).")
        return
    m.refine_shift = r.shift
    m.homography = HomographyResult(r.image_to_board, m.homography.inliers, m.homography.outliers,
                                    m.homography.rms_error)
    if m.ok:
        x, y = apply_homography(r.image_to_board, [m.tip_image])[0]
        m.tip_board = (float(x), float(y))
        m.field = score_field(x, y, config.rings, config.bull_outer_score)
        m.boundary_distance = boundary_distance(x, y, config.rings)
        m.message = f"Treffer {m.field.name}"
        add_field_probabilities(m, config)


def add_color_check(m: Measurement, image, config: Config) -> None:
    """Ergänzt die Farbprüfung als Zweitmeinung. Sie schreibt nur Hinweise und
    ändert nie das Ergebnis der KI: Schatten der Stege, der Dartschaft oder das
    Licht können die Farben täuschen."""
    from .color_check import check_field, check_grid

    if m.homography is None:
        return
    grid = check_grid(image, m.homography.image_to_board, config.rings)
    if grid.total:
        m.color_grid = grid.fraction
        if grid.fraction < 0.8:
            m.warnings.append(f"Farbprüfung: Nur {grid.fraction:.0%} der Farben passen zum Raster. "
                              f"Ist die Scheibe richtig erkannt?")
    if m.ok:
        fc = check_field(image, m.homography.image_to_board, m.tip_board, m.field, m.boundary_distance)
        m.color_field = fc.verdict
        if fc.verdict == "passt nicht":
            m.warnings.append(f"Farbprüfung: Neben dem Treffer ist es {fc.seen}, erwartet wäre "
                              f"{fc.expected}. Feld {m.field.name} bitte prüfen.")


def measure(frame: Frame, detector: Detector, config: Config) -> Measurement:
    """Erkennt und vermisst den Treffer in einem Bild, mit Feinanpassung und Farbprüfung."""
    m = measure_detection(detector.detect(frame), config)
    if config.refine:
        apply_refinement(m, frame.image, config, load_template(config.model.template))
    if config.color_check:
        add_color_check(m, frame.image, config)
    return m
