"""Tests für die Feinanpassung des Rasters mit der Durchschnittsscheibe."""

import math

import numpy as np

from dartvision.config import load_config
from dartvision.geometry import apply_homography
from dartvision.refine import build_template, refine_homography
from dartvision.synthetic import SyntheticSource


def max_error_mm(h, truth, radius_mm):
    a = np.linspace(0, 2 * math.pi, 12, endpoint=False)
    probe = np.column_stack([np.cos(a), np.sin(a)])
    img = apply_homography(truth.board_to_image, probe)
    return float(np.abs(apply_homography(h, img) - probe).max() * radius_mm)


def test_refinement_corrects_shifted_grid():
    config = load_config(overrides={"synthetic": {"width": 1280, "height": 720}})
    source = SyntheticSource(config, seed=8)
    frames = [source.read() for _ in range(6)]
    # Vorlage aus 5 Bildern mit bekanntem Raster, geprüft am sechsten
    template = build_template([(f.image, np.linalg.inv(f.truth.board_to_image)) for f in frames[:5]],
                              config.rings)
    test = frames[5]
    true_h = np.linalg.inv(test.truth.board_to_image)
    shifted = np.array([[1.012, 0, 0.008], [0, 1.012, -0.006], [0, 0, 1]]) @ true_h
    before = max_error_mm(shifted, test.truth, config.radius_mm)
    result = refine_homography(test.image, shifted, config.rings, template=template)
    after = max_error_mm(result.image_to_board, test.truth, config.radius_mm)
    assert result.accepted
    assert before > 2.5 and after < 0.5 * before


def test_refinement_rejects_implausible_shift():
    config = load_config(overrides={"synthetic": {"width": 1280, "height": 720}})
    frame = SyntheticSource(config, seed=9).read()
    true_h = np.linalg.inv(frame.truth.board_to_image)
    # Vorlage absichtlich 10 % zu gross: würde das Raster unplausibel stark verschieben
    template = build_template([(frame.image, np.diag([1.1, 1.1, 1.0]) @ true_h)], config.rings)
    result = refine_homography(frame.image, true_h, config.rings, template=template)
    assert not result.accepted
    assert np.allclose(result.image_to_board, true_h)
