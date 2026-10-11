"""Tests für die Auswertung wie an der Maschine und den Wechsel auf den Prozessor."""

import math

import pytest

from dartvision.evaluate import EvalResult


def test_machine_summary_counts_top_tip_and_empty_boards():
    r = EvalResult(machine=[
        {"art": "wurf", "gemessen": True, "fehler_mm": 1.0, "feld_richtig": True, "position": "1", "spitze": "weiss"},
        {"art": "wurf", "gemessen": True, "fehler_mm": 12.0, "feld_richtig": False, "position": "1", "spitze": "weiss"},
        {"art": "wurf", "gemessen": False, "fehler_mm": None, "feld_richtig": False, "position": "2", "spitze": "schwarz"},
        {"art": "leer", "gemessen": False, "fehler_mm": None, "feld_richtig": False, "position": "2", "spitze": "schwarz"},
        {"art": "leer", "gemessen": True, "fehler_mm": None, "feld_richtig": False, "position": "2", "spitze": "schwarz"},
    ])
    m = r.machine_summary()
    assert (m["wuerfe"], m["gemessen"], m["unter_10mm"], m["feld_richtig"]) == (3, 2, 1, 1)
    assert m["fehler_median_mm"] == pytest.approx(6.5)
    assert (m["leer"], m["leer_falsch"]) == (2, 1)
    only_pos2 = r.machine_summary([x for x in r.machine if x["position"] == "2"])
    assert only_pos2["wuerfe"] == 1 and math.isnan(only_pos2["fehler_median_mm"])


def test_torch_backend_falls_back_to_cpu(tmp_path, monkeypatch):
    import dartvision.detect_dl as dd

    model = tmp_path / "modell.onnx"
    model.write_bytes(b"onnx")

    def no_gpu(path):
        raise RuntimeError("Keine Grafikkarte.")

    monkeypatch.setattr(dd, "_load_torch_model", no_gpu)
    monkeypatch.setattr(dd.cv.dnn, "readNetFromONNX", lambda path: object())
    det = dd.OnnxDetector(model, "torch", tta=5)
    assert (det.backend, det.tta) == ("opencv", 1)
