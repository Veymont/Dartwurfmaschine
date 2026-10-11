"""Zwei Darts in der Scheibe: Dart B wird aus seinem Bild (Differenz zur leeren Scheibe) in das
Bild von Dart A kopiert. A ist der alte Dart, B der neue. Misst das Programm B?"""
import json
import math
from pathlib import Path

import cv2 as cv
import numpy as np

from dartvision.camera import Frame
from dartvision.config import load_config
from dartvision.detect_dl import OnnxDetector
from dartvision.geometry import REFERENCE_POINTS, apply_homography, estimate_homography
from dartvision.images import read_image, write_image
from dartvision.measure import measure

SRC = Path(r"C:\Users\mr_st\Dartwurfmaschine\Kamera\daten\eigene\test_final")
ann = json.loads((SRC / "annotationen.json").read_text(encoding="utf-8"))["bilder"]
config = load_config()
det = OnnxDetector.from_config(config)
R = config.radius_mm
empty = read_image(SRC / "bilder" / "0024.jpg").astype(np.int16)
darts = [n for n, e in ann.items() if e.get("spitze")]
refs = {k: tuple(v) for k, v in ann[darts[0]]["punkte"].items() if k in REFERENCE_POINTS}
H = estimate_homography(refs, ransac_threshold=1.0).image_to_board


def board(p):
    return tuple(apply_homography(H, [tuple(p)])[0])


rng = np.random.default_rng(1)
pairs = [(darts[i], darts[j]) for i, j in rng.choice(len(darts), (20, 2)) if i != j][:15]
stats = {"ohne": [0, 0, 0], "mit": [0, 0, 0]}   # neuer Dart gemessen, alter gemessen, keiner
out = Path(__file__).parent / "ausgabe" / "zwei_darts"
out.mkdir(parents=True, exist_ok=True)
for a, b in pairs:
    img_a = read_image(SRC / "bilder" / a)
    img_b = read_image(SRC / "bilder" / b)
    diff = np.abs(img_b.astype(np.int16) - empty).max(axis=2)
    mask = (diff > 40).astype(np.uint8)
    mask = cv.morphologyEx(mask, cv.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv.connectedComponentsWithStats(mask)
    keep = np.zeros_like(mask)
    for k in range(1, n):
        if st[k, cv.CC_STAT_AREA] > 150:
            keep[lab == k] = 1
    keep = cv.dilate(keep, np.ones((5, 5), np.uint8))
    comp = img_a.copy()
    comp[keep.astype(bool)] = img_b[keep.astype(bool)]
    write_image(out / f"{a[:4]}_{b[:4]}.jpg", comp)
    ta, tb = board(ann[a]["spitze"]), board(ann[b]["spitze"])
    for mode, known in (("ohne", None), ("mit", [ta])):
        m = measure(Frame(comp, 0.0, "x"), det, config, known_tips=known)
        if not m.ok:
            stats[mode][2] += 1
        elif math.dist(m.tip_board, tb) * R < 10:
            stats[mode][0] += 1
        elif math.dist(m.tip_board, ta) * R < 10:
            stats[mode][1] += 1
        else:
            stats[mode][2] += 1
for mode, (new, old, none) in stats.items():
    print(f"RESULT {mode} Angabe des alten Darts: neuer Dart gemessen {new}, alter Dart gemessen {old}, "
          f"keiner/anderes {none} (von {len(pairs)})")
