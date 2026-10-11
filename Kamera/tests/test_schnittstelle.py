"""Schnittstelle zur Steuerung (Steuerung/pc/dartcontrol/camera.py).

Die Steuerung benutzt genau diese Teile von dartvision. Schlägt dieser Test
fehl, wurde die Schnittstelle geändert: dann den Steuerungs-Chat informieren.
"""

import inspect

from dartvision import camera, config, detect_dl, geometry, images, measure, overlay, session, synthetic


def _params(func) -> list[str]:
    return list(inspect.signature(func).parameters)


def test_interface_used_by_steuerung(tmp_path):
    assert _params(config.load_config)[:2] == ["path", "overrides"]
    assert (config.PROJECT_ROOT / "config" / "standard.yaml").is_file()
    assert callable(camera.create_source)
    assert _params(session.Session)[:2] == ["config", "directory"]
    assert callable(session.Session.add)
    assert _params(measure.measure)[:3] == ["frame", "detector", "config"]
    assert callable(detect_dl.OnnxDetector.from_config)
    assert callable(overlay.control_image)
    assert callable(images.write_image)
    assert callable(geometry.apply_homography) and callable(geometry.score_field)
    assert callable(synthetic.render_board_texture)


def test_measurement_and_session_fields_used_by_steuerung(tmp_path):
    from dartvision.detector import Detection

    cfg = config.load_config(overrides={"detection": {"refine": False}})
    m = measure.Measurement(False, "keine Spitze", Detection([]))
    for name in ("ok", "message", "warnings", "tip_board", "field", "homography",
                 "field_probabilities", "field_confidence"):
        assert hasattr(m, name), name
    s = session.Session(cfg, tmp_path / "s")
    rec = s.add(m)
    for name in ("number", "image", "position", "camera_shift_mm"):
        assert hasattr(rec, name), name
    assert hasattr(s, "raster_watch") and callable(s.raster_watch.reset)
    assert hasattr(s, "throws") and hasattr(s, "reference") and hasattr(s, "directory")
    assert "label" in inspect.getsource(detect_dl.OnnxDetector.__init__)   # .label (Gerät) für die Anzeige
