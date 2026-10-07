"""Tests für Scheibenmodell, Felder und Homographie."""

import math

import numpy as np
import pytest

from dartvision.geometry import (CLASS_NAMES, REFERENCE_POINTS, SEGMENTS, STANDARD_RINGS,
                                 BoardRings, apply_homography, boundary_distance,
                                 estimate_homography, field_center, score_field)

RINGS = STANDARD_RINGS


def at(radius, angle_deg):
    a = math.radians(angle_deg)
    return radius * math.cos(a), radius * math.sin(a)


def test_reference_points_lie_on_segment_boundaries():
    # Die 8 Randpunkte liegen auf Radius 1, genau zwischen zwei Segmenten.
    expected = {"cal_1": (5, 20), "cal_2": (17, 3), "cal_3": (8, 11), "cal_4": (13, 6),
                "cal_5": (18, 4), "cal_6": (15, 2), "cal_7": (7, 16), "cal_8": (9, 12)}
    for name, (left, right) in expected.items():
        x, y = REFERENCE_POINTS[name]
        assert math.hypot(x, y) == pytest.approx(1.0)
        a = math.degrees(math.atan2(y, x))
        # knapp innerhalb und links bzw. rechts der Grenze
        found = {score_field(*at(0.95, a + 1)).segment, score_field(*at(0.95, a - 1)).segment}
        assert found == {left, right}, name
    assert REFERENCE_POINTS["bull"] == (0.0, 0.0)


def test_class_names_are_fixed():
    assert CLASS_NAMES == ("cal_1", "cal_2", "cal_3", "cal_4", "cal_5", "cal_6", "cal_7", "cal_8", "bull", "tip")


def test_twenty_is_on_top_and_order_clockwise():
    assert score_field(0, 0.8).segment == 20
    assert score_field(0.8, 0).segment == 6
    assert score_field(0, -0.8).segment == 3
    assert score_field(-0.8, 0).segment == 11
    for k, seg in enumerate(SEGMENTS):
        assert score_field(*at(0.8, 90 - 18 * k)).segment == seg


@pytest.mark.parametrize("point, name, score", [
    ((0, 0), "DB", 50),
    ((0, 0.06), "SB", 25),
    (at(0.61, 90), "T20", 60),
    (at(0.98, 90), "D20", 40),
    (at(0.4, 90), "S20", 20),
    (at(0.8, 90), "S20", 20),
    (at(0.61, 0), "T6", 18),
    (at(1.05, 0), "MISS", 0),
])
def test_score_field(point, name, score):
    field = score_field(*point, RINGS)
    assert (field.name, field.score) == (name, score)


def test_bull_outer_score_configurable():
    assert score_field(0, 0.06, RINGS, bull_outer_score=50).score == 50


@pytest.mark.parametrize("name", ["BULL", "SB"] + [f"{k}{s}" for k in "SDT" for s in SEGMENTS])
def test_field_center_lies_in_field(name):
    x, y = field_center(name, RINGS)
    expected = "DB" if name == "BULL" else name
    assert score_field(x, y, RINGS).name == expected


def test_field_center_rejects_unknown():
    with pytest.raises(ValueError):
        field_center("T21")
    with pytest.raises(ValueError):
        field_center("X5")


def test_boundary_distance():
    # Mitte des Triple-Rings: halbe Ringbreite bis zum nächsten Ring
    x, y = field_center("T20")
    half = (RINGS.triple_outer - RINGS.triple_inner) / 2
    assert boundary_distance(x, y) == pytest.approx(half, rel=1e-6)
    # direkt auf einer Segmentgrenze
    assert boundary_distance(*at(0.8, 99)) == pytest.approx(0.0, abs=1e-9)


def test_rings_from_diameters_validates_order():
    with pytest.raises(ValueError):
        BoardRings.from_diameters_mm({"bull_inner": 40, "bull_outer": 30, "triple_inner": 198,
                                      "triple_outer": 214, "double_inner": 324, "double_outer": 340})


def random_homography(rng):
    """Zufällige, realistische Homographie normierte Scheibe -> Bild."""
    angle = rng.uniform(-0.5, 0.5)
    scale = rng.uniform(150, 400)
    h = np.array([[scale * math.cos(angle), -scale * math.sin(angle), rng.uniform(500, 900)],
                  [scale * math.sin(angle), scale * math.cos(angle), rng.uniform(300, 700)],
                  [rng.uniform(-3e-1, 3e-1), rng.uniform(-3e-1, 3e-1), 1.0]])
    h[:, 1] *= -1  # y nach oben in der Scheibe, nach unten im Bild
    return h


def image_points(h, names=None):
    names = names or list(REFERENCE_POINTS)
    pts = apply_homography(h, [REFERENCE_POINTS[n] for n in names])
    return dict(zip(names, map(tuple, pts)))


def test_homography_exact_recovery():
    rng = np.random.default_rng(1)
    for _ in range(20):
        h = random_homography(rng)
        result = estimate_homography(image_points(h))
        assert result is not None and not result.outliers
        probe = np.array([[0.3, -0.2], [0.0, 0.9], [-0.7, 0.1]])
        back = apply_homography(result.image_to_board, apply_homography(h, probe))
        assert np.allclose(back, probe, atol=1e-6)


def test_homography_with_four_points():
    h = random_homography(np.random.default_rng(2))
    result = estimate_homography(image_points(h, ["cal_1", "cal_2", "cal_3", "cal_4"]))
    assert result is not None
    assert result.rms_error < 1e-5


def test_homography_too_few_points():
    h = random_homography(np.random.default_rng(3))
    assert estimate_homography(image_points(h, ["cal_1", "cal_2", "bull"])) is None


def test_homography_rejects_outlier():
    rng = np.random.default_rng(4)
    for _ in range(20):
        h = random_homography(rng)
        pts = image_points(h)
        u, v = pts["cal_6"]
        pts["cal_6"] = (u + 40, v - 25)  # Fehlerkennung
        result = estimate_homography(pts, ransac_threshold=0.02)
        assert result is not None
        assert result.outliers == ["cal_6"]
        assert result.rms_error < 1e-5  # 1e-5 normiert = 0.002 mm


def test_fields_for_score():
    from dartvision.geometry import fields_for_score
    assert fields_for_score(18) == ["S18", "D9", "T6"]
    assert fields_for_score(60) == ["T20"]
    assert fields_for_score(25) == ["SB"]
    assert fields_for_score(50) == ["DB"]
    assert fields_for_score(0) == ["MISS"]
    assert fields_for_score(57) == ["T19"]
    assert fields_for_score(23) == []  # mit einem Dart nicht möglich
