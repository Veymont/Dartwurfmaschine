"""Umwandlung des DeepDarts-Datensatzes ins YOLO-Format.

DeepDarts (McNally et al. 2021, Lizenz CC BY 4.0) enthält 16'050 Fotos von
Steeldart-Scheiben, zugeschnitten auf 800×800 Pixel. Zu jedem Bild gibt es in
labels.pkl die Lage von 4 Referenzpunkten (unsere cal_1 bis cal_4) und von
bis zu 3 Dartspitzen, als Anteil der Bildbreite und -höhe (0 bis 1).

Die Umwandlung:
1. Aus den 4 Referenzpunkten wird die Homographie Scheibe -> Bild berechnet.
2. Damit werden die zusätzlichen Punkte cal_5 bis cal_8 und die Bullmitte
   ins Bild projiziert. Sie sind nur über Winkel und Radius definiert, deshalb
   lassen sie sich ohne zusätzliches Annotieren exakt berechnen.
3. Jeder Punkt wird als kleines Quadrat (2.5 % der Bildgrösse, wie bei
   DeepDarts) mit seiner Klasse ins YOLO-Format geschrieben:
   «klasse x_mitte y_mitte breite höhe», alles relativ zur Bildgrösse.

Die Aufteilung in Training, Validierung und Test übernimmt die Ordner von
DeepDarts (dataloader.py), damit die Testbilder nie zum Training verwendet
werden und die Ergebnisse mit dem Paper vergleichbar bleiben.
"""

from __future__ import annotations

import os
import shutil
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import cv2 as cv
import numpy as np

from .geometry import CLASS_NAMES, REFERENCE_POINTS, apply_homography

# Reihenfolge der Referenzpunkte in labels.pkl (geprüft in dataset/annotate.py,
# Funktion transform, und an der mittleren Lage der Punkte in allen Bildern).
DEEPDARTS_CAL = ("cal_1", "cal_2", "cal_3", "cal_4")

# Aufteilung nach Ordnern, übernommen aus dataloader.py von DeepDarts
VAL_FOLDERS = {"d1_02_06_2020", "d1_02_16_2020", "d1_02_22_2020",
               "d2_02_03_2021", "d2_02_05_2021"}
TEST_FOLDERS = {"d1_03_03_2020", "d1_03_19_2020", "d1_03_23_2020", "d1_03_27_2020",
                "d1_03_28_2020", "d1_03_30_2020", "d1_03_31_2020",
                "d2_03_03_2020", "d2_02_10_2021", "d2_02_03_2021_2"}

BOX_SIZE = 0.025  # Kantenlänge der Punkt-Quadrate relativ zur Bildgrösse (wie DeepDarts)
CLASS_ID = {name: i for i, name in enumerate(CLASS_NAMES)}


def split_of(folder: str) -> str:
    if folder in TEST_FOLDERS:
        return "test"
    if folder in VAL_FOLDERS:
        return "val"
    return "train"


def label_points(xy: np.ndarray) -> list[tuple[str, float, float]]:
    """Alle Punkte eines Bildes (relativ 0..1): 9 Referenzpunkte und die Dartspitzen."""
    xy = np.asarray(xy, dtype=np.float64)
    board = np.array([REFERENCE_POINTS[n] for n in DEEPDARTS_CAL])
    board_to_image = cv.getPerspectiveTransform(board.astype(np.float32), xy[:4].astype(np.float32))
    names = list(REFERENCE_POINTS)
    projected = apply_homography(board_to_image, [REFERENCE_POINTS[n] for n in names])
    points = [(n, float(x), float(y)) for n, (x, y) in zip(names, projected)]
    points += [("tip", float(x), float(y)) for x, y in xy[4:]]
    return points


def yolo_lines(points: list[tuple[str, float, float]], box: float = BOX_SIZE) -> list[str]:
    """YOLO-Zeilen. Punkte, deren Quadrat über den Bildrand ragt, werden weggelassen
    (wie in DeepDarts, get_bounding_boxes)."""
    lines = []
    for name, x, y in points:
        if box / 2 < x < 1 - box / 2 and box / 2 < y < 1 - box / 2:
            lines.append(f"{CLASS_ID[name]} {x:.6f} {y:.6f} {box:.6f} {box:.6f}")
    return lines


def find_file(root: Path, name: str) -> Path | None:
    """Sucht eine Datei oder einen Ordner unterhalb von root (z. B. nach dem Entpacken)."""
    if (root / name).exists():
        return root / name
    return next(iter(sorted(root.rglob(name))), None)


def _link_or_copy(src: Path, dst: Path) -> None:
    """Harter Link spart Speicherplatz (keine Kopie). Geht das nicht, wird kopiert."""
    if dst.exists():
        return
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


@dataclass
class ConversionStats:
    images: Counter
    missing: int
    points: Counter
    skipped_points: int


def convert(source: Path, target: Path) -> ConversionStats:
    """Wandelt DeepDarts (Ordner mit labels.pkl und cropped_images/800) ins YOLO-Format um."""
    import pandas as pd

    labels_path = find_file(source, "labels.pkl")
    if labels_path is None:
        raise FileNotFoundError(f"labels.pkl nicht gefunden unter {source}")
    images_root = find_file(source, "800")
    if images_root is None or not images_root.is_dir():
        raise FileNotFoundError(f"Bildordner cropped_images/800 nicht gefunden unter {source}")

    df = pd.read_pickle(labels_path)
    images, points, missing, skipped = Counter(), Counter(), 0, 0
    lists: dict[str, list[str]] = {}
    for split in ("train", "val", "test"):
        (target / "images" / split).mkdir(parents=True, exist_ok=True)
        (target / "labels" / split).mkdir(parents=True, exist_ok=True)

    for folder, name, xy in zip(df.img_folder, df.img_name, df.xy):
        src = images_root / folder / name
        if not src.is_file():
            missing += 1
            continue
        split = split_of(folder)
        stem = f"{folder}__{Path(name).stem}"
        dst = target / "images" / split / f"{stem}{Path(name).suffix.lower()}"
        _link_or_copy(src, dst)
        pts = label_points(np.array(xy))
        lines = yolo_lines(pts)
        skipped += len(pts) - len(lines)
        (target / "labels" / split / f"{stem}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        images[f"{split}_{folder[:2]}"] += 1
        points.update(CLASS_NAMES[int(line.split()[0])] for line in lines)
        lists.setdefault(f"{split}_{folder[:2]}", []).append(str(dst))

    # Bildlisten pro Teil und Datensatz, z. B. test_d2.txt für die Auswertung
    for key, paths in lists.items():
        (target / f"{key}.txt").write_text("\n".join(sorted(paths)) + "\n", encoding="utf-8")
    write_data_yaml(target)
    return ConversionStats(images, missing, points, skipped)


def write_data_yaml(target: Path) -> Path:
    """Beschreibung des Datensatzes für Ultralytics."""
    import yaml

    data = {
        "path": str(target.resolve()),
        "train": "images/train",
        "val": "images/val",
        "test": "images/test",
        "names": dict(enumerate(CLASS_NAMES)),
    }
    path = target / "data.yaml"
    path.write_text("# Erzeugt von dartvision (Befehl datensatz)\n" + yaml.safe_dump(data, sort_keys=False),
                    encoding="utf-8")
    return path


def read_yolo_labels(path: Path, width: int, height: int) -> list[tuple[str, float, float]]:
    """Liest eine YOLO-Labeldatei und gibt die Punkte in Pixeln zurück."""
    points = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").split("\n"):
            if line.strip():
                c, x, y, *_ = line.split()
                points.append((CLASS_NAMES[int(c)], float(x) * width, float(y) * height))
    return points
