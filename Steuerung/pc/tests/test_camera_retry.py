"""Messung nach dem Schuss: bei unscharfem Bild warten und nochmals messen, alte Darts übergehen.

Ohne Webcam: Die Kamera wird ohne __init__ gebaut, die Messung des Kamerateils ersetzt.
"""

from types import SimpleNamespace

import pytest

pytest.importorskip("dartvision")

import dartvision.measure                                     # noqa: E402

from dartcontrol import camera as cam                         # noqa: E402


class Frames:
    def __init__(self, n):
        self.images = [SimpleNamespace(image=None, timestamp=float(i), number=i) for i in range(n)]

    def read(self):
        return self.images.pop(0) if self.images else None


def make_camera(results):
    """Camera ohne Webcam; results: Messungen in der Reihenfolge der Versuche."""
    c = cam.Camera.__new__(cam.Camera)
    c.session = None
    c.radius_mm = 170.0
    c.config = None
    c.source = Frames(20)
    c.last_frame = SimpleNamespace(image=None, timestamp=0.0, number=-1)
    c._shot_diagnosis = False
    c.diagnosis = None
    calls = []

    def fake_measure(frame, known_tips_mm=None):
        calls.append((frame.number, known_tips_mm))
        return results[len(calls) - 1]

    c._measure = fake_measure
    return c, calls


def m(ok, sharpness, x=0.1):
    return SimpleNamespace(ok=ok, sharpness=sharpness, warnings=[], message="Treffer S20" if ok else "nichts",
                           tip_board=(x, 0.5), field=SimpleNamespace(name="S20"), field_probabilities=[("S20", 1.0)],
                           field_confidence=1.0, homography=None)


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    monkeypatch.setattr(cam.time, "sleep", lambda s: None)
    monkeypatch.setattr(cam, "_diagnosis_from", lambda *a, **k: None)


def test_blurry_image_is_measured_again_and_sharp_one_wins():
    c, calls = make_camera([m(True, 80, x=0.30), m(True, 900, x=0.10)])
    result = c.measure_shot()
    assert len(calls) == 2
    assert result.ok and result.x_mm == pytest.approx(17.0)          # das scharfe Bild gilt
    assert any("2 Bildern" in w for w in result.warnings)


def test_blurry_but_measured_is_kept_if_nothing_better_comes():
    c, calls = make_camera([m(True, 80, x=0.30), m(False, 60), m(False, 70)])
    result = c.measure_shot()
    assert len(calls) == 3 and result.ok and result.x_mm == pytest.approx(51.0)


def test_sharp_first_image_needs_no_second_measurement():
    c, calls = make_camera([m(True, 900)])
    c.measure_shot(known_tips_mm=[(17.0, 85.0)])
    assert calls == [(-1, [(17.0, 85.0)])]


def test_known_tips_are_passed_normalized(monkeypatch):
    c = cam.Camera.__new__(cam.Camera)
    c.radius_mm = 170.0
    c.config = None
    c._detector = object()
    c._shot_diagnosis = True
    import threading
    c._lock = threading.Lock()
    seen = {}

    def fake(frame, detector, config, known_tips=None):
        seen["known"] = known_tips
        return SimpleNamespace(homography=None)

    monkeypatch.setattr(dartvision.measure, "measure", fake)
    c._measure(SimpleNamespace(image=None), [(17.0, -85.0)])
    assert seen["known"] == [(0.1, -0.5)]
    c._measure(SimpleNamespace(image=None))
    assert seen["known"] is None
