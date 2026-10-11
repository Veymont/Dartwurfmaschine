"""Tests: alte Darts übergehen (known_tips) und Warnung bei unscharfen Bildern."""

import cv2 as cv

from dartvision.camera import Frame
from dartvision.config import load_config
from dartvision.detector import Detection, Detector, Keypoint
from dartvision.geometry import apply_homography
from dartvision.measure import measure
from dartvision.synthetic import SyntheticSource


class FixedDetector(Detector):
    name = "fest"

    def __init__(self, detection):
        self.detection = detection

    def detect(self, frame):
        return self.detection


def _scene():
    config = load_config(overrides={"synthetic": {"width": 960, "height": 540},
                                    "detection": {"refine": False, "color_check": False}})
    frame = SyntheticSource(config, seed=3).read()
    refs = [Keypoint(n, x, y, 0.9) for n, (x, y) in frame.truth.reference_image.items()]
    old = apply_homography(frame.truth.board_to_image, [(0.3, 0.3)])[0]
    new = apply_homography(frame.truth.board_to_image, [(-0.4, 0.1)])[0]
    det = Detection(refs + [Keypoint("tip", *old, 0.9), Keypoint("tip", *new, 0.6)])
    return config, frame, FixedDetector(det)


def test_known_old_dart_is_skipped():
    config, frame, detector = _scene()
    m = measure(frame, detector, config)
    assert abs(m.tip_board[0] - 0.3) < 1e-3          # ohne Angabe: der sicherere, alte Dart
    m = measure(frame, detector, config, known_tips=[(0.3, 0.3)])
    assert abs(m.tip_board[0] + 0.4) < 1e-3          # mit Angabe: der neue Dart


def test_blurred_image_gives_warning():
    config, frame, detector = _scene()
    sharp = measure(frame, detector, config)
    blurred = measure(Frame(cv.GaussianBlur(frame.image, (0, 0), 6), 0.0, "x"), detector, config)
    assert blurred.sharpness < sharp.sharpness
    assert any("unscharf" in w for w in blurred.warnings)
