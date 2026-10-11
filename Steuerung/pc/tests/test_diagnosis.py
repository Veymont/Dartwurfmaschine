"""Diagnose-Ansicht: entzerrte Scheibe aus einer Messung des Kamerateils."""

import numpy as np
import pytest

pytest.importorskip("dartvision")

from dartvision.config import load_config                     # noqa: E402
from dartvision.detector import Detection, Keypoint           # noqa: E402
from dartvision.geometry import REFERENCE_POINTS, estimate_homography  # noqa: E402
from dartvision.measure import Measurement                    # noqa: E402

from dartcontrol import dashboard as db                       # noqa: E402
from dartcontrol.camera import _diagnosis_from                # noqa: E402


def to_image(x: float, y: float) -> tuple[float, float]:
    """Einfache Kamera: Scheibe von vorne, 300 Pixel pro Radius, Mitte bei (500, 500)."""
    return 500 + 300 * x, 500 - 300 * y


def measurement() -> Measurement:
    keypoints = [Keypoint(name, *to_image(x, y), 0.94) for name, (x, y) in REFERENCE_POINTS.items()]
    keypoints[0] = Keypoint(keypoints[0].name, keypoints[0].x + 90, keypoints[0].y, 0.41)   # Fehlerkennung
    keypoints += [Keypoint("tip", *to_image(0.1, 0.5), 0.92), Keypoint("tip", *to_image(-0.6, 0.0), 0.12)]
    detection = Detection(keypoints)
    homography = estimate_homography(detection.reference_points())
    return Measurement(True, "Treffer S20", detection, homography,
                       field_probabilities=[("S20", 0.87), ("S1", 0.13)])


def test_diagnosis_shows_points_with_confidence_and_status():
    config = load_config()
    diag = _diagnosis_from(np.full((1000, 1000, 3), 90, np.uint8), measurement(), config, 0.4)
    assert diag.top_image is not None and diag.top_image.shape == (480, 480, 3)
    status = {name: s for name, _, _, _, s in diag.refs}
    assert len(status) == len(REFERENCE_POINTS)
    assert status[next(iter(REFERENCE_POINTS))] == "verworfen"            # die Fehlerkennung
    assert sum(s == "verwendet" for s in status.values()) == len(REFERENCE_POINTS) - 1
    (x, y, conf, chosen), second = diag.tips[0], diag.tips[1]
    assert (round(x, 3), round(y, 3), conf, chosen) == (0.1, 0.5, 0.92, True)
    assert second[3] is False                                              # nur die sicherste gilt
    assert diag.field_probabilities[0] == ("S20", 0.87)
    assert diag.rms_mm < 1.0 and diag.camera_shift_mm == 0.4
    canvas = np.zeros((600, 600, 3), np.uint8)                            # zeichnen klappt
    text = db.Text()
    assert db.draw_diagnosis(canvas, text, 10, 10, 400, diag, 1.0) == 400
    text.flush(canvas)
    assert canvas.any()


def test_broken_measurement_only_disables_the_view():
    diag = _diagnosis_from(np.zeros((10, 10, 3), np.uint8), object(), load_config())
    assert diag.top_image is None and "Diagnose nicht möglich" in diag.message


def test_without_board_says_why():
    m = Measurement(False, "zu wenige Referenzpunkte", Detection([]))
    diag = _diagnosis_from(np.zeros((10, 10, 3), np.uint8), m, load_config())
    assert diag.top_image is None and "Scheibe nicht erkannt" in diag.message
