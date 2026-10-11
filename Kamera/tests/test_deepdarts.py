"""Tests für die Umwandlung DeepDarts -> YOLO (ohne die echten Bilder)."""

import numpy as np
import pytest

from dartvision.config import load_config
from dartvision.deepdarts import (BOX_SIZE, CLASS_ID, DEEPDARTS_CAL, label_points, split_of,
                                  yolo_lines)
from dartvision.evaluate import label_path_for
from dartvision.synthetic import SyntheticSource


def test_deepdarts_order_matches_mean_label_positions():
    # Mittlere Lage der 4 Punkte über alle 16'050 DeepDarts-Bilder (aus labels.pkl):
    # cal_1 oben, cal_2 unten, cal_3 links, cal_4 rechts (y nach unten im Bild).
    mean = {"cal_1": (0.441, 0.128), "cal_2": (0.559, 0.872),
            "cal_3": (0.128, 0.559), "cal_4": (0.872, 0.440)}
    from dartvision.geometry import REFERENCE_POINTS
    radius = 0.3766  # mittlerer Abstand der Punkte von der Bildmitte
    for name, (u, v) in mean.items():
        x, y = REFERENCE_POINTS[name]
        # frontale Kamera: Bild-u nach rechts wie x, Bild-v nach unten, also -y
        assert 0.5 + radius * x == pytest.approx(u, abs=0.01), name
        assert 0.5 - radius * y == pytest.approx(v, abs=0.01), name
    assert DEEPDARTS_CAL == ("cal_1", "cal_2", "cal_3", "cal_4")


def test_projected_points_match_truth():
    """Aus 4 Punkten berechnete cal_5..cal_8 und Bull stimmen mit der richtigen Lösung überein."""
    config = load_config(overrides={"synthetic": {"width": 800, "height": 800}})
    source = SyntheticSource(config, seed=21)
    for _ in range(5):
        truth = source.read().truth
        xy = [(truth.reference_image[n][0] / 800, truth.reference_image[n][1] / 800) for n in DEEPDARTS_CAL]
        xy.append((truth.tip_image[0] / 800, truth.tip_image[1] / 800))
        points = label_points(np.array(xy))
        assert len(points) == 10
        for name, x, y in points:
            if name == "tip":
                expected = truth.tip_image
            else:
                expected = truth.reference_image[name]
            assert x * 800 == pytest.approx(expected[0], abs=1e-3)
            assert y * 800 == pytest.approx(expected[1], abs=1e-3)


def test_yolo_lines_format_and_border():
    lines = yolo_lines([("cal_1", 0.5, 0.25), ("tip", 0.005, 0.5), ("bull", 0.5, 0.5)])
    assert len(lines) == 2  # Spitze am Rand weggelassen
    c, x, y, w, h = lines[0].split()
    assert int(c) == CLASS_ID["cal_1"] == 0
    assert float(w) == float(h) == BOX_SIZE
    assert lines[1].startswith(f"{CLASS_ID['bull']} ")


def test_splits_follow_deepdarts():
    assert split_of("d1_03_03_2020") == "test"
    assert split_of("d2_02_03_2021_2") == "test"
    assert split_of("d1_02_06_2020") == "val"
    assert split_of("d1_02_04_2020") == "train"


def test_place_in_frame():
    from dartvision.evaluate import place_in_frame
    config = load_config(overrides={"synthetic": {"width": 800, "height": 800}})
    frame = SyntheticSource(config, seed=2).read()
    points = [(n, u, v) for n, (u, v) in frame.truth.reference_image.items()]
    big, moved = place_in_frame(frame.image, points, 0.4)
    assert big.shape == (1080, 1920, 3)
    bull = dict((n, (x, y)) for n, x, y in moved)["bull"]
    cal = dict((n, (x, y)) for n, x, y in moved)
    diameter = 2 * np.mean([np.hypot(cal[f"cal_{i}"][0] - bull[0], cal[f"cal_{i}"][1] - bull[1])
                            for i in range(1, 9)])
    assert diameter == pytest.approx(0.4 * 1080, rel=0.01)
    # Farbe am verschobenen Bull entspricht der am ursprünglichen Bull (ungefähr)
    u, v = frame.truth.reference_image["bull"]
    assert np.abs(big[int(bull[1]), int(bull[0])].astype(int) - frame.image[int(v), int(u)].astype(int)).max() < 80


def test_label_path():
    from pathlib import Path
    p = Path("C:/x/datensaetze/deepdarts/images/test/d1_a__IMG_1.jpg")
    assert label_path_for(p) == Path("C:/x/datensaetze/deepdarts/labels/test/d1_a__IMG_1.txt")
