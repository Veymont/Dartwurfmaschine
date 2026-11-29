"""Physik, Modell (kleinste Quadrate) und Zielen/Nachstellen."""

import math

import numpy as np
import pytest

from dartcontrol.aiming import AimController, AimPhase
from dartcontrol.config import AimSettings, load_config
from dartcontrol.model import AimModel, Shot
from dartcontrol.physics import bull_guess, height_mm_per_degree, launch_angle, side_mm_per_degree

CONFIG = load_config(use_local=False)


# --- Physik ---

def test_launch_angle_for_bull():
    # Rechnung aus der Planung: ca. 12.3 Grad über waagrecht bei 10 m/s
    assert launch_angle(2.37, 0.23, 10.0) == pytest.approx(12.35, abs=0.05)
    assert launch_angle(2.37, 0.23, 9.0) == pytest.approx(14.0, abs=0.1)
    with pytest.raises(ValueError):
        launch_angle(2.37, 0.23, 3.0)


def test_mm_per_degree():
    assert side_mm_per_degree(2.37) == pytest.approx(41.37, abs=0.05)
    assert height_mm_per_degree(2.37, 10.0, 12.35) == pytest.approx(41.1, abs=0.2)
    assert height_mm_per_degree(2.37, 10.0, 8.0) < height_mm_per_degree(2.37, 10.0, 16.5)


def test_bull_guess_uses_level_and_center():
    g = bull_guess(2.37, 0.23, 10.0, 5.5, 2.2)
    assert g.pan_degrees == 5.5
    assert g.tilt_degrees == pytest.approx(2.2 + 12.35, abs=0.05)


# --- Modell ---

def make_model(prior=((41.0, 0.0), (0.0, 41.0))):
    return AimModel(np.array(prior), (5.5, 14.5), prior_sigma_a=15.0, scatter_guess_mm=15.0)


def test_one_shot_learns_only_offset():
    m = make_model()
    m.fit([Shot(5.5, 14.5, 20.0, -30.0)])
    np.testing.assert_allclose(m.A, [[41, 0], [0, 41]])
    np.testing.assert_allclose(m.c, [20, -30])
    assert m.scatter is None


def test_fit_recovers_true_machine_without_noise():
    true_a = np.array([[-39.0, 2.0], [1.5, 44.0]])     # Pan andersrum als die Physik annimmt
    true_c = np.array([25.0, 55.0])
    m = make_model()
    shots = []
    for dp, dt in [(0, 0), (2, 0), (0, 3), (-2, 0), (0, -3), (1, 1), (-1, -2), (2, 2)]:
        hit = true_a @ [dp, dt] + true_c
        shots.append(Shot(5.5 + dp, 14.5 + dt, *hit))
    m.fit(shots)
    np.testing.assert_allclose(m.A, true_a, atol=1.5)  # Physik zieht nur noch schwach
    np.testing.assert_allclose(m.c, true_c, atol=2.0)
    assert m.scatter is not None and m.scatter < 2.0


def test_angles_for_is_inverse_of_predict():
    m = make_model(((-39.0, 2.0), (1.5, 44.0)))
    m.c = np.array([10.0, -5.0])
    pan, tilt = m.angles_for((60.0, -80.0))
    np.testing.assert_allclose(m.predict(pan, tilt), [60.0, -80.0], atol=1e-9)


def test_prediction_uncertainty_shrinks():
    m = make_model()
    before = m.prediction_uncertainty
    m.fit([Shot(5.5, 14.5, 0, 0)])
    assert m.prediction_uncertainty < before


# --- Zielen und Nachstellen ---

def settings(**changes):
    return AimSettings(**{**CONFIG.aiming.__dict__, **changes})


def test_phases_reference_probes_aim():
    c = AimController(CONFIG)
    assert c.phase == AimPhase.REFERENCE and c.target[0] == "BULL"
    c.record(5.5, 14.5, (30.0, 50.0))
    assert c.phase == AimPhase.PROBE and c.target[1] == (80.0, 0.0)
    c.record(7.0, 14.5, None)                     # nicht gemessen: gleiche Probe nochmals
    assert c.probe_index == 0
    for _ in range(4):
        c.record(5.5, 14.5, (0.0, 0.0))
    assert c.phase == AimPhase.AIM and c.target[0] == "BULL"


def test_no_probes_goes_straight_to_aiming():
    c = AimController(CONFIG, settings(probe_targets_mm=()))
    c.record(5.5, 14.5, (10.0, 10.0))
    assert c.phase == AimPhase.AIM


def test_user_target_used_after_calibration():
    c = AimController(CONFIG, settings(probe_targets_mm=()))
    assert "gemerkt" in c.set_user_target("T20", (0.0, 103.0))
    assert c.target[0] == "BULL"                  # Referenzschuss immer aufs Bull
    c.record(5.5, 14.5, (0.0, 0.0))
    assert c.target == ("T20", (0.0, 103.0))


def test_gain_is_mean_then_floor():
    c = AimController(CONFIG, settings(probe_targets_mm=(), min_gain=0.2))
    c.record(5.5, 14.5, (0.0, 0.0))               # Referenz: n = 1
    gains = []
    for _ in range(6):
        pan, tilt, _ = c.aim()
        corr = c.record(pan, tilt, tuple(c.model.predict(pan, tilt) + [10.0, 0.0]))
        gains.append(corr.gain)
    assert gains == pytest.approx([1 / 2, 1 / 3, 1 / 4, 1 / 5, 0.2, 0.2])


def test_outlier_first_skipped_second_accepted():
    c = AimController(CONFIG, settings(probe_targets_mm=()))
    c.record(5.5, 14.5, (0.0, 0.0))
    pan, tilt, _ = c.aim()
    far = tuple(c.model.predict(pan, tilt) + [120.0, 0.0])
    first = c.record(pan, tilt, far)
    assert first.outlier and first.gain == 0.0
    c_before = c.model.c.copy()
    second = c.record(pan, tilt, far)
    assert not second.outlier and second.gain == 1.0
    assert c.model.c[0] == pytest.approx(c_before[0] + 120.0)


def test_unreachable_target_is_clamped():
    c = AimController(CONFIG, settings(probe_targets_mm=()))
    c.record(5.5, 14.5, (0.0, 0.0))
    c.set_user_target("weit weg", (2000.0, 0.0))
    pan, tilt, note = c.aim()
    assert pan in (CONFIG.pan.min_degrees, CONFIG.pan.max_degrees)
    assert "ausserhalb" in note


def test_outliers_in_different_directions_are_both_skipped():
    c = AimController(CONFIG, settings(probe_targets_mm=()))
    c.record(5.5, 14.5, (0.0, 0.0))
    pan, tilt, _ = c.aim()
    base = c.model.predict(pan, tilt)
    assert c.record(pan, tilt, tuple(base + [120.0, 0.0])).outlier
    assert c.record(pan, tilt, tuple(base + [-120.0, 0.0])).outlier    # andere Richtung: wieder verworfen
    assert not c.record(pan, tilt, tuple(base + [-125.0, 0.0])).outlier  # gleiche Richtung: übernommen


def test_implausible_calibration_falls_back_to_physics():
    c = AimController(CONFIG)
    # Kamera misst bei allen Probeschüssen fast denselben Punkt (z. B. falsche Spitze erkannt)
    for _ in range(5):
        pan, tilt, _ = c.aim()
        corr = c.record(pan, tilt, (5.0, 5.0))
    assert c.phase == AimPhase.AIM
    assert "unplausibel" in corr.text
    np.testing.assert_allclose(np.abs(c.model.A), np.abs(c.model.a_prior))


def test_saved_calibration_needs_only_reference_shot():
    c = AimController(CONFIG)
    for _ in range(5):                            # Referenz + 4 Probeschüsse (Physik-Werte als Wahrheit)
        pan, tilt, _ = c.aim()
        c.record(pan, tilt, tuple(c.model.predict(pan, tilt)))
    saved = c.snapshot()
    assert saved is not None and "modell" in saved
    again = AimController(CONFIG, saved=saved)
    assert again.phase == AimPhase.REFERENCE and "gespeicherte" in again.phase_text()
    np.testing.assert_allclose(again.model.A, c.model.A, atol=1e-3)   # gespeichert auf 3 Stellen
    pan, tilt, _ = again.aim()
    corr = again.record(pan, tilt, (20.0, -10.0))  # Maschine wurde verschoben: c ändert sich
    assert again.phase == AimPhase.AIM and "keine Probeschüsse" in corr.text
    np.testing.assert_allclose(again.model.predict(pan, tilt), [20.0, -10.0], atol=1e-6)
    again.recalibrate()
    assert again.phase == AimPhase.REFERENCE and not again.skip_probes


def test_no_snapshot_before_calibration_is_done():
    c = AimController(CONFIG)
    assert c.snapshot() is None


def test_scatter_test_keeps_setting_and_measures_sigma():
    c = AimController(CONFIG, scatter_test=6)
    assert c.phase == AimPhase.SCATTER and "Streuungstest 1 von 6" in c.phase_text()
    first = c.aim()[:2]
    hits = [(10, 50), (14, 46), (6, 54), (12, 52), (8, 48), (10, 50)]
    for i, hit in enumerate(hits):
        assert c.aim()[:2] == first                       # immer dieselbe Einstellung
        corr = c.record(*first, hit)
        assert corr.gain is None                          # keine Korrektur während des Tests
    result = corr.scatter_result
    assert result["wuerfe"] == 6 and result["mittelpunkt_mm"] == [10.0, 50.0]
    assert result["sigma_x_mm"] == pytest.approx(np.std([10, 14, 6, 12, 8, 10], ddof=1), abs=0.01)
    assert c.phase == AimPhase.PROBE                      # weiter mit den Probeschüssen
    np.testing.assert_allclose(c.model.predict(*first), [10.0, 50.0], atol=1e-6)
    sigma = c.model.sigma
    pan, tilt, _ = c.aim()
    c.record(pan, tilt, (90.0, 3.0))
    assert c.model.sigma == sigma                         # Wert aus dem Test bleibt


def test_start_values_for_the_setup_at_home():
    """Aufstellung: Basis 820 mm, Spitze 225 mm über der Basis bei Tilt 11°, Bull 1730 mm. Referenzdart mit 9.3 m/s
    (Zeitlupe 29.11.2026), Ruck 21.2° und Pan-Mitte 10.2° aus dem ersten Schuss mit dem Referenzdart.

    Bull 0.685 m über der Spitze (bei Tilt 11°) → Tilt ca. 5.7° ab Klick fürs Bull. Bei 5.7° steht die Spitze
    3.4 mm/° × 5.3° ≈ 18 mm tiefer, das Bull also ca. 0.703 m darüber.
    """
    s = CONFIG.aiming
    assert (s.bull_height_m, s.tilt_kick_degrees, s.speed_m_s) == (pytest.approx(0.685), pytest.approx(21.2),
                                                                   pytest.approx(9.3))
    g = bull_guess(s.distance_m, s.bull_height_m, s.speed_m_s, s.pan_center_degrees, s.tilt_level_degrees,
                   s.tilt_kick_degrees, s.tip_rise_m_per_degree, s.tip_reference_tilt_degrees)
    assert g.tilt_degrees == pytest.approx(5.68, abs=0.03) and g.pan_degrees == pytest.approx(10.2)
    assert s.bull_above_tip(g.tilt_degrees) == pytest.approx(0.703, abs=0.001)
    assert CONFIG.tilt.min_degrees < g.tilt_degrees < CONFIG.tilt.max_degrees


def test_start_values_reproduce_the_first_shot_with_the_reference_dart():
    """29.11.2026: Pan 12.0, Tilt 12.0 ab Klick, Basis 0.820 m → 310 mm über und 75 mm rechts vom Bull."""
    import math

    s = CONFIG.aiming
    tip = 0.820 + 0.225 + s.tip_rise_m_per_degree * (12.0 - s.tip_reference_tilt_degrees)
    theta = math.radians(12.0 - s.tilt_level_degrees + s.tilt_kick_degrees)
    x, v = s.distance_m, s.speed_m_s
    height = tip + x * math.tan(theta) - 9.81 * x ** 2 / (2 * v ** 2 * math.cos(theta) ** 2)
    assert height - 1.730 == pytest.approx(0.310, abs=0.01)
    side = (12.0 - s.pan_center_degrees) * s.pan_sign * 2370 * math.tan(math.radians(1.0))
    assert side == pytest.approx(75, abs=1)


def test_tip_height_follows_tilt():
    """Die Spitze steigt mit dem Tilt. Beim Bull (ca. 5.7° ab Klick seit 29.11.2026) steht sie tiefer als bei 11°,
    wo sie gemessen ist; ohne Anpassung läge der Startwert deshalb ca. 0.41° zu tief (vorher 0.07° zu hoch)."""
    s = CONFIG.aiming
    fixed = bull_guess(s.distance_m, s.bull_height_m, s.speed_m_s, 12.0, s.tilt_level_degrees, s.tilt_kick_degrees)
    moving = bull_guess(s.distance_m, s.bull_height_m, s.speed_m_s, 12.0, s.tilt_level_degrees, s.tilt_kick_degrees,
                        s.tip_rise_m_per_degree, s.tip_reference_tilt_degrees)
    assert fixed.tilt_degrees - moving.tilt_degrees == pytest.approx(-0.41, abs=0.02)


def test_kick_lowers_the_start_angle_by_the_same_amount():
    a = bull_guess(2.37, 0.5, 10.0, 5.5, 2.2)
    b = bull_guess(2.37, 0.5, 10.0, 5.5, 2.2, kick_degrees=4.0)
    assert b.tilt_degrees == pytest.approx(a.tilt_degrees - 4.0)
    assert b.height_mm_per_degree == a.height_mm_per_degree        # Steigung gilt für den wirklichen Abflugwinkel


def test_unfinished_calibration_is_saved_and_resumed():
    """Wunsch 13.10.2026: Nach einem Neustart nicht wieder beim Referenzschuss anfangen."""
    c = AimController(CONFIG)
    assert c.snapshot() is None                                   # vor dem Referenzschuss: nichts zu speichern
    pan, tilt, _ = c.aim()
    c.record(pan, tilt, (5.8, 77.2))                              # Referenzschuss (wie am 13.10.2026)
    snap = c.snapshot()
    assert snap["unfertig"] and len(snap["schuesse"]) == 1
    again = AimController(CONFIG, saved=snap)
    assert again.phase == AimPhase.PROBE and again.probe_index == 0 and again.resumed
    assert again.target[0] == "Probe 1"
    assert np.allclose(again.model.predict(pan, tilt), c.model.predict(pan, tilt))
    p, t, _ = c.aim()                                             # zwei Probeschüsse mehr, dann wieder fortsetzen
    c.record(p, t, (85.0, 70.0))
    p, t, _ = c.aim()
    c.record(p, t, (3.0, 180.0))
    resumed = AimController(CONFIG, saved=c.snapshot())
    assert resumed.probe_index == 2 and resumed.target[0] == "Probe 3"
