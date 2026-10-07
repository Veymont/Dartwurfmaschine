"""Tests für Annotation und eigenen Datensatz (ohne Fenster)."""

import json
import math

import pytest

from dartvision.annotate import (ANNOTATION_FILE, all_reference_points, build_dataset, list_images,
                                 positions_for)
from dartvision.capture import META_COLUMNS, META_FILE
from dartvision.config import load_config
from dartvision.deepdarts import read_yolo_labels
from dartvision.detect_dl import board_crop
from dartvision.geometry import REFERENCE_POINTS
from dartvision.images import read_image, write_image
from dartvision.synthetic import SyntheticSource


@pytest.fixture()
def annotated_folder(tmp_path):
    """Ordner mit 4 synthetischen Bildern und richtigen Annotationen."""
    config = load_config(overrides={"synthetic": {"width": 960, "height": 540}})
    source = SyntheticSource(config, seed=4)
    folder = tmp_path / "sitzung1"
    (folder / "bilder").mkdir(parents=True)
    data = {"version": 1, "bilder": {}}
    truths = {}
    for i in range(4):
        frame = source.read()
        name = f"{i + 1:04d}.jpg"
        write_image(folder / "bilder" / name, frame.image)
        clicked = {n: frame.truth.reference_image[n] for n in ("cal_1", "cal_2", "cal_3", "cal_4")}
        data["bilder"][name] = {"status": "ok", "position": 1,
                                "punkte": {k: list(v) for k, v in all_reference_points(clicked).items()},
                                "spitze": list(frame.truth.tip_image)}
        truths[name] = frame.truth
    (folder / ANNOTATION_FILE).write_text(json.dumps(data), encoding="utf-8")
    return folder, truths


def test_all_reference_points_from_four_clicks(annotated_folder):
    folder, truths = annotated_folder
    truth = next(iter(truths.values()))
    clicked = {n: truth.reference_image[n] for n in ("cal_1", "cal_2", "cal_3", "cal_4")}
    refs = all_reference_points(clicked)
    assert set(refs) == set(REFERENCE_POINTS)
    for name, (x, y) in refs.items():
        assert math.dist((x, y), truth.reference_image[name]) < 1e-3


def test_ref_clicker_skip_and_undo():
    from dartvision.annotate import RefClicker
    c = RefClicker()
    assert c.target == "cal_1"
    c.click((1, 1))
    c.click((2, 2))
    c.skip()                      # cal_3 nicht sichtbar
    assert c.target == "cal_4"
    c.click((4, 4))
    assert c.target == "cal_5" and not c.done
    c.undo()                      # cal_4 zurücknehmen
    assert c.target == "cal_4" and "cal_4" not in c.clicks
    c.click((4, 4))
    c.click((5, 5))               # Ersatzpunkt cal_5
    assert c.done and set(c.clicks) == {"cal_1", "cal_2", "cal_4", "cal_5"}


def test_ref_clicker_with_replacement_gives_board(annotated_folder):
    from dartvision.annotate import RefClicker
    _, truths = annotated_folder
    truth = next(iter(truths.values()))
    c = RefClicker()
    for name in ("cal_1", "cal_2"):
        c.click(truth.reference_image[name])
    c.skip()                      # cal_3 verdeckt
    c.skip()                      # cal_4 verdeckt
    c.skip()                      # cal_5 verdeckt
    c.click(truth.reference_image["cal_6"])
    c.skip()                      # cal_7 verdeckt
    c.click(truth.reference_image["cal_8"])
    assert c.done
    refs = all_reference_points(c.clicks)
    for name, (x, y) in refs.items():
        assert math.dist((x, y), truth.reference_image[name]) < 1e-3


def test_ref_clicker_exhausted():
    from dartvision.annotate import RefClicker
    c = RefClicker()
    for _ in range(len(RefClicker.ORDER)):
        c.skip()
    assert c.exhausted and c.target is None


def test_all_reference_points_rejects_impossible_geometry():
    # 4 Punkte auf einer Linie ergeben keine Scheibe
    line = {"cal_1": (100, 100), "cal_2": (200, 200), "cal_3": (300, 300), "cal_4": (400, 400)}
    assert all_reference_points(line) is None


def test_positions(tmp_path, annotated_folder):
    folder, _ = annotated_folder
    images = list_images(folder)
    assert positions_for(folder, images) == {p.name: i for i, p in enumerate(images)}
    rows = [";".join(META_COLUMNS)] + [f"{p.name};{1 + i // 2};2026-10-04T12:00:00;ja;" for i, p in enumerate(images)]
    (folder / META_FILE).write_text("\n".join(rows) + "\n", encoding="utf-8-sig")
    assert list(positions_for(folder, images).values()) == [1, 1, 2, 2]


def test_zoom_view():
    from dartvision.annotate import ZoomView
    zv = ZoomView(4000, 3000, max_w=1500, max_h=860)
    assert zv.size == (1147, 860)
    # ohne Zoom: ganzes Bild, Ecke auf Ecke
    assert zv.to_image(0, 0) == pytest.approx((0, 0), abs=1.0)  # Fensterbreite gerundet
    # Zoom am Mauszeiger: der Bildpunkt unter der Maus bleibt dort
    before = zv.to_image(600, 400)
    zv.zoom_at(600, 400, 4.0)
    assert zv.zoom == 4.0
    assert zv.to_image(600, 400) == pytest.approx(before, abs=1e-6)
    # Hin- und Rückrechnung
    import numpy as np
    from dartvision.geometry import apply_homography
    u, v = apply_homography(zv.matrix, [(2100.0, 1400.0)])[0]
    assert zv.to_image(u, v) == pytest.approx((2100.0, 1400.0))
    # Nicht über den Bildrand hinaus und nicht kleiner als das ganze Bild
    zv.zoom_at(0, 0, 0.01)
    assert zv.zoom == 1.0 and zv.to_image(0, 0) == pytest.approx((0, 0), abs=1.0)
    img = np.zeros((3000, 4000, 3), np.uint8)
    assert zv.render(img).shape == (860, 1147, 3)


def test_load_truth_from_annotations(annotated_folder):
    from dartvision.evaluate import load_truth
    folder, truths = annotated_folder
    points = load_truth(folder / "bilder" / "0001.jpg", 960, 540)
    names = [n for n, _, _ in points]
    assert names.count("tip") == 1 and len(names) == 10
    tip = next((x, y) for n, x, y in points if n == "tip")
    assert math.dist(tip, truths["0001.jpg"].tip_image) < 1e-6
    assert load_truth(folder / "bilder" / "nicht_da.jpg", 960, 540) is None


def test_board_crop_roundtrip(annotated_folder):
    _, truths = annotated_folder
    truth = next(iter(truths.values()))
    crop = board_crop(truth.board_to_image, 800)
    u, v = truth.tip_image
    assert crop.to_image(*crop.to_crop(u, v)) == pytest.approx((u, v))
    bx, by = crop.to_crop(*truth.reference_image["bull"])
    assert 300 < bx < 500 and 300 < by < 500  # Bull etwa in der Mitte des Ausschnitts


def test_build_dataset(annotated_folder, tmp_path):
    folder, truths = annotated_folder
    target = tmp_path / "eigene"
    counts = build_dataset([folder], target, val_fraction=0.0)
    assert counts == {"train": 8, "val": 0}  # 4 Bilder × (Ausschnitt + ganzes Bild)
    assert (target / "data.yaml").is_file()
    img_path = target / "images" / "train" / "sitzung1__0001_ausschnitt.jpg"
    img = read_image(img_path)
    assert img.shape == (800, 800, 3)
    labels = read_yolo_labels(target / "labels" / "train" / "sitzung1__0001_ausschnitt.txt", 800, 800)
    names = [n for n, _, _ in labels]
    assert names.count("tip") == 1 and len(names) == 10
    # Die Spitze im Ausschnitt entspricht der richtigen Lösung
    truth = truths["0001.jpg"]
    crop = board_crop(truth.board_to_image, 800)
    tx, ty = crop.to_crop(*truth.tip_image)
    lx, ly = next((x, y) for n, x, y in labels if n == "tip")
    assert math.dist((tx, ty), (lx, ly)) < 1.0


def test_build_dataset_with_extra_training_images(annotated_folder, tmp_path):
    import yaml

    folder, _ = annotated_folder
    extra = tmp_path / "deepdarts_train"
    extra.mkdir()
    for i in range(100):
        (extra / f"{i}.jpg").write_bytes(b"")
    target = tmp_path / "eigene"
    counts = build_dataset([folder], target, val_fraction=0.0, extra_train=[extra])
    # 8 eigene Bilder gegen 100 fremde: round(0.3*100 / (0.7*8)) = 5-fach
    assert counts["wiederholung"] == 5
    listed = (target / "train_eigene.txt").read_text(encoding="utf-8").split()
    assert len(listed) == 8 * 5
    data = yaml.safe_load((target / "data.yaml").read_text(encoding="utf-8"))
    assert data["train"][1] == str(extra.resolve())


def test_typed_hint_shows_candidates_and_match(annotated_folder):
    import numpy as np

    from dartvision.annotate import Annotator
    from dartvision.geometry import apply_homography, field_center, estimate_homography
    folder, truths = annotated_folder
    a = Annotator(folder, detector=None)
    entry_refs = {k: tuple(v) for k, v in json.loads((folder / ANNOTATION_FILE).read_text())["bilder"]["0001.jpg"]["punkte"].items()}
    hom = estimate_homography(entry_refs, ransac_threshold=1.0)
    view = np.zeros((10, 10, 3), np.uint8)
    t20 = tuple(apply_homography(hom.board_to_image, [field_center("T20")])[0])
    a.typed["0001.jpg"] = "60"
    lines = a._typed_hint("0001.jpg", hom, t20, view, lambda p: (0, 0))
    assert "T20" in lines[0] and "passt zur Eingabe" in lines[1]
    a.typed["0001.jpg"] = "18"
    lines = a._typed_hint("0001.jpg", hom, t20, view, lambda p: (0, 0))
    assert "S18, D9, T6" in lines[0] and "NICHT" in lines[1]
