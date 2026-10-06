"""Tests für das Laden der Konfiguration."""

import pytest

from dartvision.config import load_config
from dartvision.geometry import field_center


def test_standard_config_loads():
    config = load_config()
    assert config.radius_mm == pytest.approx(170.0)
    assert config.target == (0.0, 0.0)
    assert config.ransac_threshold == pytest.approx(3.5 / 170.0)


def test_override_file(tmp_path):
    own = tmp_path / "meine.yaml"
    own.write_text("board:\n  ring_diameters_mm:\n    double_outer: 400\n    double_inner: 380\n"
                   "target: T20\n", encoding="utf-8")
    config = load_config(own)
    assert config.radius_mm == pytest.approx(200.0)
    assert config.target == pytest.approx(field_center("T20", config.rings))
    assert config.min_confidence == pytest.approx(0.25)  # aus standard.yaml übernommen
    assert config.min_tip_confidence == pytest.approx(0.05)


def test_camera_settings():
    config = load_config()
    assert config.camera.autofocus is False and config.camera.focus == 0  # gemessen mit «kamera»
    config = load_config(overrides={"camera": {"focus": 35, "exposure": -6, "autofocus": None}})
    assert (config.camera.autofocus, config.camera.focus, config.camera.exposure) == (None, 35, -6.0)


def test_target_in_mm():
    config = load_config(overrides={"target": [17.0, -34.0]})
    assert config.target == pytest.approx((0.1, -0.2))


@pytest.mark.parametrize("overrides", [
    {"target": "T25"},
    {"camera": {"source": "telefon"}},
    {"detection": {"min_reference_points": 3}},
    {"board": {"ring_diameters_mm": {"bull_inner": 50}}},
])
def test_invalid_config(overrides):
    with pytest.raises(ValueError):
        load_config(overrides=overrides)
