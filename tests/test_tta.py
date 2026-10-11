"""Tests für die Mehrfachauswertung (ohne KI-Modell)."""

import pytest

from dartvision.config import load_config
from dartvision.detect_dl import BoardCrop, merge_runs, variant_crop
from dartvision.detector import Keypoint


def test_variant_crop_scales_and_shifts_around_center():
    crop = BoardCrop(500, 400, 200, 800)
    v = variant_crop(crop, 1.1, 0.03, -0.03)
    assert v.side == pytest.approx(220)
    assert v.ox + v.side / 2 == pytest.approx(506)
    assert v.oy + v.side / 2 == pytest.approx(394)
    same = variant_crop(crop, 1.0, 0.0, 0.0)
    assert (same.ox, same.oy, same.side) == pytest.approx((crop.ox, crop.oy, crop.side))


def test_merge_runs_reference_median_and_majority():
    runs = [
        [Keypoint("cal_1", 100, 50, 0.9), Keypoint("cal_1", 300, 300, 0.3), Keypoint("bull", 10, 10, 0.8)],
        [Keypoint("cal_1", 102, 52, 0.8)],
        [Keypoint("cal_1", 101, 51, 0.7)],
    ]
    merged = {k.name: k for k in merge_runs(runs, side=1000)}
    # cal_1: sicherster Kandidat pro Auswertung, Median der Positionen
    assert (merged["cal_1"].x, merged["cal_1"].y) == (101, 51)
    assert merged["cal_1"].confidence == pytest.approx(0.8)
    # bull nur in 1 von 3 Auswertungen gefunden: weg
    assert "bull" not in merged


def test_merge_runs_tips_cluster_and_average():
    runs = [
        [Keypoint("tip", 500, 500, 0.6)],
        [Keypoint("tip", 504, 500, 0.2), Keypoint("tip", 800, 100, 0.3)],
        [],
        [Keypoint("tip", 502, 503, 0.2)],
    ]
    tips = sorted((k for k in merge_runs(runs, side=1000) if k.name == "tip"), key=lambda k: -k.confidence)
    assert len(tips) == 2
    main, other = tips
    # gewichtetes Mittel: (500*0.6 + 504*0.2 + 502*0.2) / 1.0
    assert main.x == pytest.approx(501.2) and main.y == pytest.approx(500.6)
    # Sicherheit: Summe / Anzahl Auswertungen, mindestens die der ersten Auswertung
    assert main.confidence == pytest.approx(0.6)
    assert other.confidence == pytest.approx(0.3 / 4)


def test_merge_runs_keeps_rare_tip_from_first_run():
    runs = [[Keypoint("tip", 500, 500, 0.06)], [], [], [], []]
    (tip,) = merge_runs(runs, side=1000)
    assert tip.confidence == pytest.approx(0.06)   # nicht 0.012: ginge sonst unter die Schwelle


def test_config_tta_standard_and_cpu():
    from dartvision.config import PROJECT_ROOT
    assert load_config().model.tta == 5
    cpu = load_config(PROJECT_ROOT / "config" / "prozessor.yaml")
    assert (cpu.model.backend, cpu.model.tta) == ("opencv", 1)
    assert load_config(overrides={"model": {"tta": 3}}).model.tta == 3
