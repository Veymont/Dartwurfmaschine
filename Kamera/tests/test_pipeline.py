"""Tests mit der virtuellen Kamera: Bild -> Erkennung -> Treffer -> Sitzung."""

import csv
import math

import numpy as np
import pytest

from dartvision.cli import main
from dartvision.config import load_config
from dartvision.detector import Detection, Keypoint
from dartvision.measure import measure, measure_detection
from dartvision.overlay import control_image
from dartvision.session import CSV_COLUMNS, Session
from dartvision.synthetic import GroundTruthDetector, SyntheticSource, board_visible


@pytest.fixture(scope="module")
def config():
    # ohne Feinanpassung: die Durchschnittsscheibe stammt vom echten Board, nicht von der Zeichnung
    return load_config(overrides={"synthetic": {"width": 960, "height": 540}, "detection": {"refine": False}})


def test_synthetic_frames_are_consistent(config):
    source = SyntheticSource(config, seed=7)
    for _ in range(5):
        frame = source.read()
        assert frame.image.shape == (540, 960, 3)
        assert board_visible(source.pose, config.radius_mm)
        for u, v in frame.truth.reference_image.values():
            assert 0 <= u < 960 and 0 <= v < 540


def test_measurement_without_noise_is_exact(config):
    detector = GroundTruthDetector(noise_px=0, dropout=0, outlier_probability=0, seed=1)
    source = SyntheticSource(config, seed=11)
    for _ in range(10):
        frame = source.read()
        m = measure(frame, detector, config)
        assert m.ok
        assert math.dist(m.tip_board, frame.truth.tip_board) * config.radius_mm < 0.01


def test_measurement_with_noise_and_outliers(config):
    # Pixelrauschen, fehlende Punkte und Fehlerkennungen wie in der Konfiguration
    detector = GroundTruthDetector.from_config(config, seed=2)
    source = SyntheticSource(config, seed=12)
    errors = []
    for _ in range(40):
        frame = source.read()
        m = measure(frame, detector, config)
        if m.ok:
            errors.append(math.dist(m.tip_board, frame.truth.tip_board) * config.radius_mm)
    assert len(errors) >= 36
    assert np.mean(errors) < 2.0


def test_measurement_reports_missing_board_and_tip(config):
    m = measure_detection(Detection([Keypoint("cal_1", 10, 10, 0.9)]), config)
    assert not m.ok and "Scheibe nicht erkannt" in m.message

    frame = SyntheticSource(config, seed=3).read()
    kps = [Keypoint(n, u, v, 0.9) for n, (u, v) in frame.truth.reference_image.items()]
    m = measure_detection(Detection(kps), config)
    assert not m.ok and "keine Dartspitze" in m.message
    assert m.homography is not None

    low = Keypoint("tip", *frame.truth.tip_image, confidence=0.01)  # unter min_tip_confidence
    assert not measure_detection(Detection(kps + [low]), config).ok


def test_session_reference_and_deviation(config, tmp_path):
    session = Session(config, directory=tmp_path)
    frame = SyntheticSource(config, seed=5).read()
    refs = [Keypoint(n, u, v, 0.9) for n, (u, v) in frame.truth.reference_image.items()]
    board_to_image = frame.truth.board_to_image

    def throw(x, y, display=None):
        from dartvision.geometry import apply_homography
        u, v = apply_homography(board_to_image, [(x, y)])[0]
        m = measure_detection(Detection(refs + [Keypoint("tip", u, v, 0.9)]), config)
        return session.add(m, board_display=display)

    failed = session.add(measure_detection(Detection(), config))
    assert not failed.ok and session.reference is None

    first = throw(0.02, 0.3, display=20)      # S20
    second = throw(0.0, 0.61, display=18)     # T20 = 60, Anzeige passt nicht
    assert session.reference is first
    assert first.to_reference == pytest.approx((0.0, 0.0), abs=1e-6)
    assert second.to_reference == pytest.approx((-0.02, 0.31), abs=1e-6)
    assert second.to_target == pytest.approx((0.0, 0.61), abs=1e-6)  # Ziel BULL
    assert first.display_matches is True and second.display_matches is False

    with session.csv_path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f, delimiter=";"))
    assert rows[0] == CSV_COLUMNS
    assert len(rows) == 4
    row = dict(zip(CSV_COLUMNS, rows[3]))
    assert row["feld"] == "T20" and row["anzeige_passt"] == "nein"
    assert float(row["ziel_dy_mm"]) == pytest.approx(0.61 * config.radius_mm, abs=0.01)

    summary = session.summary()
    assert summary["gueltig"] == 2 and summary["wuerfe"] == 3


def test_control_image(config, tmp_path):
    session = Session(config, directory=tmp_path)
    source = SyntheticSource(config, seed=9)
    detector = GroundTruthDetector.from_config(config, seed=9)
    frame = source.read()
    rec = session.add(measure(frame, detector, config), truth=frame.truth.tip_board)
    img = control_image(frame.image, rec, config, session.reference.position, [])
    assert img.ndim == 3 and img.shape[0] > 720


def test_sharpness_drops_when_blurred(config):
    import cv2 as cv

    from dartvision.live import sharpness
    frame = SyntheticSource(config, seed=6).read()
    sharp = sharpness(frame.image, frame.truth.board_to_image)
    blurred = sharpness(cv.GaussianBlur(frame.image, (0, 0), 3), frame.truth.board_to_image)
    assert sharp > 2 * blurred > 0
    assert sharpness(frame.image) > 0  # ohne Scheibe: Bildmitte


def test_demo_command(tmp_path, capsys):
    own = tmp_path / "test.yaml"
    own.write_text(f"output:\n  directory: '{tmp_path.as_posix()}'\n", encoding="utf-8")
    exit_code = main(["demo", "--wuerfe", "3", "--seed", "1", "--config", str(own)])
    assert exit_code == 0
    out = capsys.readouterr().out
    assert "Messfehler" in out and "Protokoll" in out
    session_dirs = list(tmp_path.glob("demo_*"))
    assert len(session_dirs) == 1
    assert len(list((session_dirs[0] / "bilder").glob("*.jpg"))) == 3
