"""Tests für die Wahl der Webcam (ohne echte Kamera)."""

import numpy as np
import pytest

import dartvision.config
from dartvision.camera_choice import FoundCamera, choose_webcam, find_webcams, preview_grid
from dartvision.config import load_config, save_local


class FakeCapture:
    """Verhält sich wie cv.VideoCapture: liefert eine feste Bildfolge."""

    def __init__(self, frames):
        self.frames = None if frames is None else list(frames)   # None = lässt sich nicht öffnen
        self.released = False

    def isOpened(self):
        return self.frames is not None

    def read(self):
        if not self.frames:
            return False, None
        return True, self.frames.pop(0)

    def release(self):
        self.released = True


def image(value, shape=(48, 64, 3)):
    return np.full(shape, value, np.uint8)


def opener_for(cameras):
    """cameras: {Index: Bildfolge}; fehlende Nummern lassen sich nicht öffnen."""
    opened = []

    def opener(index):
        cap = FakeCapture(cameras.get(index))
        opened.append(cap)
        return cap

    return opener, opened


def test_find_webcams_stops_after_missing_numbers_and_releases_all():
    opener, opened = opener_for({0: [image(100)], 1: [image(120)]})
    found = find_webcams(max_cameras=6, opener=opener)
    assert [c.index for c in found] == [0, 1]
    assert len(opened) == 4            # 0 und 1 gefunden, 2 und 3 fehlen -> aufhören
    assert all(c.released for c in opened)


def test_find_webcams_tolerates_a_gap():
    opener, _ = opener_for({0: [image(100)], 2: [image(100)]})
    assert [c.index for c in find_webcams(opener=opener)] == [0, 2]


def test_preview_skips_black_start_frames():
    opener, _ = opener_for({0: [image(0), image(0), image(90), image(200)]})
    (cam,) = find_webcams(opener=opener)
    assert cam.preview.mean() == pytest.approx(90)


def test_preview_none_when_camera_delivers_nothing():
    opener, _ = opener_for({0: []})
    (cam,) = find_webcams(opener=opener)
    assert cam.preview is None


def test_preview_grid_handles_sizes_and_missing_images():
    cams = [FoundCamera(0, image(80, (480, 640, 3))), FoundCamera(1, image(150, (1080, 1920, 3))),
            FoundCamera(2, None), FoundCamera(3, image(30, (100, 100)))]
    grid = preview_grid(cams, tile_width=320)
    assert grid.ndim == 3 and grid.shape[2] == 3
    assert grid.shape[1] >= 3 * 320     # drei pro Zeile
    assert grid.shape[0] > 2 * 180      # zwei Zeilen


class Recorder:
    def __init__(self, cameras, answer=None):
        self.cameras, self.answer = cameras, answer
        self.asked = self.saved = None

    def finder(self):
        return self.cameras

    def ask(self, cameras):
        self.asked = [c.index for c in cameras]
        return self.answer

    def save(self, index):
        self.saved = index

    def choose(self, configured, force=False):
        return choose_webcam(configured, force, finder=self.finder, ask=self.ask, save=self.save)


def test_fixed_number_is_used_without_searching():
    r = Recorder(cameras=None)
    assert r.choose(1) == 1 and r.asked is None and r.saved is None


def test_single_camera_is_taken_without_asking_and_not_saved():
    r = Recorder([FoundCamera(0, None)])
    assert r.choose(None) == 0
    assert r.asked is None and r.saved is None   # später eingesteckte Kamera soll wieder fragen


def test_several_cameras_ask_and_save():
    r = Recorder([FoundCamera(0, None), FoundCamera(1, None)], answer=1)
    assert r.choose(None) == 1
    assert r.asked == [0, 1] and r.saved == 1


def test_cancel_is_an_error_at_start_but_not_when_switching():
    r = Recorder([FoundCamera(0, None), FoundCamera(1, None)], answer=None)
    with pytest.raises(RuntimeError):
        r.choose(None)
    assert r.choose(0, force=True) is None and r.saved is None


def test_force_asks_even_with_one_camera():
    r = Recorder([FoundCamera(0, None)], answer=0)
    assert r.choose(0, force=True) == 0 and r.asked == [0] and r.saved == 0


def test_no_camera_found():
    with pytest.raises(RuntimeError, match="Keine Webcam"):
        Recorder([]).choose(None)


def test_webcam_index_auto_and_numbers():
    assert load_config().camera.webcam_index is None                       # Standard: auto
    assert load_config(overrides={"camera": {"webcam_index": 1}}).camera.webcam_index == 1
    assert load_config(overrides={"camera": {"webcam_index": "Auto"}}).camera.webcam_index is None
    with pytest.raises(ValueError):
        load_config(overrides={"camera": {"webcam_index": -1}})


def test_choice_is_saved_locally_and_loaded():
    path = save_local({"camera": {"webcam_index": 1}})
    assert path == dartvision.config.LOCAL_CONFIG
    assert load_config().camera.webcam_index == 1
    assert load_config(use_local=False).camera.webcam_index is None
    # weitere Einträge bleiben erhalten, die Wahl wird überschrieben
    save_local({"target": "T20"})
    save_local({"camera": {"webcam_index": 0}})
    config = load_config()
    assert config.camera.webcam_index == 0 and config.target_name == "T20"
    # eine eigene Datei (--config) geht der lokalen vor
    own = path.parent / "eigene.yaml"
    own.write_text("camera:\n  webcam_index: 2\n", encoding="utf-8")
    assert load_config(own).camera.webcam_index == 2
