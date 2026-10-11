"""Tests für die Feldwahrscheinlichkeit und die Überwachung der Kamera."""

import numpy as np
import pytest

from dartvision.config import load_config
from dartvision.detector import Detection
from dartvision.geometry import HomographyResult, field_center, raster_shift
from dartvision.measure import Measurement, add_field_probabilities
from dartvision.probability import field_probabilities, format_probabilities
from dartvision.session import RasterWatch, Session


def test_probability_center_of_field_is_certain():
    x, y = field_center("S20")
    probs = field_probabilities(x, y, sigma=1.3 / 170)
    assert probs[0][0] == "S20" and probs[0][1] > 0.99


def test_probability_on_boundary_is_split():
    # genau auf der Grenze zwischen Triple-Ring und äusserem Single-Feld bei der 20
    config = load_config()
    probs = dict(field_probabilities(0.0, config.rings.triple_outer, sigma=1.3 / 170, rings=config.rings))
    assert probs["T20"] == pytest.approx(0.5, abs=0.08)
    assert probs["S20"] == pytest.approx(0.5, abs=0.08)
    assert "T20" in format_probabilities(list(probs.items()))


def test_uncertain_field_gives_warning():
    config = load_config()
    m = Measurement(True, "Treffer T20", Detection([]), tip_board=(0.0, config.rings.triple_outer - 0.001))
    from dartvision.geometry import score_field
    m.field = score_field(*m.tip_board, config.rings)
    add_field_probabilities(m, config)
    assert m.field_confidence < 0.8
    assert any(w.startswith("Feld unsicher") for w in m.warnings)


def _hom(dx_px: float) -> HomographyResult:
    """Raster: Scheibe mit Radius 400 Pixel um (960 + dx, 540)."""
    board_to_image = np.array([[400.0, 0, 960 + dx_px], [0, -400.0, 540], [0, 0, 1]])
    return HomographyResult(np.linalg.inv(board_to_image), [], [], 0.0)


def test_raster_shift_and_watch():
    # 400 Pixel = 170 mm, also 10 Pixel Verschiebung = 4.25 mm
    assert raster_shift(_hom(0).image_to_board, _hom(10).image_to_board) * 170 == pytest.approx(4.25, rel=1e-6)
    watch = RasterWatch(170.0)
    assert watch.check(_hom(0)) == (0.0, None)
    shift, warning = watch.check(_hom(1))          # 0.4 mm: normales Schwanken
    assert shift == pytest.approx(0.425) and warning is None
    shift, warning = watch.check(_hom(10))
    assert warning and "verrutscht" in warning
    watch.reset()
    assert watch.check(_hom(10)) == (0.0, None)


def test_session_writes_new_columns(tmp_path):
    config = load_config(overrides={"detection": {"refine": False}})
    session = Session(config, tmp_path / "s")
    m = Measurement(False, "keine Spitze", Detection([]), homography=_hom(0))
    rec = session.add(m)
    assert rec.camera_shift_mm == 0.0
    header = session.csv_path.read_text(encoding="utf-8-sig").splitlines()[0]
    assert "feld_sicherheit_prozent" in header and "kamera_verschiebung_mm" in header
