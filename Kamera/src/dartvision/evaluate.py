"""Auswertung eines KI-Modells auf Bildern mit bekannter Lösung (z. B. DeepDarts-Testteil).

Gemessen wird pro Bild:
- ob die Scheibe erkannt wurde (mindestens 4 brauchbare Referenzpunkte)
- der Pixelfehler jedes Referenzpunkts
- für jede Dartspitze der Abstand zwischen gemessener und richtiger Position
  auf der Scheibe, in mm (mit dem Radius der Doppelring-Aussenkante)
- ob das Feld stimmt (z. B. T20) und ob die Summe aller Punkte im Bild stimmt.
  Letzteres heisst im DeepDarts-Paper PCS (Percent Correct Score):
  94.7 % beim Datensatz D1, 84.0 % bei D2.
"""

from __future__ import annotations

import csv
import math
import time
from dataclasses import dataclass, field
from pathlib import Path

import cv2 as cv
import numpy as np

from .camera import Frame
from .config import Config
from .detector import Detector
from .geometry import REFERENCE_POINTS, apply_homography, estimate_homography, score_field
from .images import read_image

MATCH_RADIUS = 0.1  # Spitzen, die weiter als 0.1 (17 mm) auseinanderliegen, gelten als verschieden


def label_path_for(image_path: Path) -> Path:
    """Ultralytics-Konvention: .../images/<teil>/x.jpg -> .../labels/<teil>/x.txt"""
    parts = list(image_path.parts)
    idx = len(parts) - 1 - parts[::-1].index("images")
    parts[idx] = "labels"
    return Path(*parts).with_suffix(".txt")


@dataclass
class EvalResult:
    images: int = 0
    board_found: int = 0
    ref_errors_px: dict[str, list[float]] = field(default_factory=dict)
    tips_true: int = 0
    tips_found: int = 0
    tips_extra: int = 0
    tip_errors_mm: list[float] = field(default_factory=list)
    fields_correct: int = 0
    scores_correct: int = 0
    seconds: float = 0.0
    # Wie an der Maschine: pro Bild nur die sicherste Spitze (siehe machine_summary)
    machine: list[dict] = field(default_factory=list)

    def machine_summary(self, rows: list[dict] | None = None) -> dict[str, float]:
        """Kennzahlen, wenn pro Bild nur die sicherste Spitze zählt (so misst die Maschine).

        Würfe: Bilder mit genau einem Dart. Leere Scheiben: Bilder ohne Dart; dort ist jede
        gemeldete Spitze ein falscher Treffer.
        """
        rows = self.machine if rows is None else rows
        darts = [r for r in rows if r["art"] == "wurf"]
        empty = [r for r in rows if r["art"] == "leer"]
        errors = np.array([r["fehler_mm"] for r in darts if r["fehler_mm"] is not None])
        return {
            "wuerfe": len(darts),
            "gemessen": int(sum(r["fehler_mm"] is not None for r in darts)),
            "unter_10mm": int((errors < 10).sum()),
            "fehler_median_mm": float(np.median(errors)) if errors.size else math.nan,
            "feld_richtig": int(sum(r["feld_richtig"] for r in darts)),
            "feld_richtig_prozent": 100 * sum(r["feld_richtig"] for r in darts) / max(1, len(darts)),
            "leer": len(empty),
            "leer_falsch": int(sum(r["gemessen"] for r in empty)),
        }

    def summary(self) -> dict[str, float]:
        e = np.array(self.tip_errors_mm) if self.tip_errors_mm else np.array([np.nan])
        refs = [v for vals in self.ref_errors_px.values() for v in vals]
        return {
            "bilder": self.images,
            "scheibe_erkannt_prozent": 100 * self.board_found / max(1, self.images),
            "referenzpunkt_fehler_px_mittel": float(np.mean(refs)) if refs else math.nan,
            "spitzen_gefunden_prozent": 100 * self.tips_found / max(1, self.tips_true),
            "spitzen_falsch_zusaetzlich": self.tips_extra,
            "spitzen_fehler_mm_mittel": float(np.nanmean(e)),
            "spitzen_fehler_mm_median": float(np.nanmedian(e)),
            "spitzen_fehler_mm_95prozent": float(np.nanpercentile(e, 95)),
            "feld_richtig_prozent": 100 * self.fields_correct / max(1, self.tips_true),
            "pcs_prozent": 100 * self.scores_correct / max(1, self.images),
            "ms_pro_bild": 1000 * self.seconds / max(1, self.images),
        }


def _match(pred: list[tuple[float, float]], true: list[tuple[float, float]]):
    """Ordnet gemessene und richtige Spitzen einander zu (nächste zuerst)."""
    pairs = sorted((math.dist(p, t), i, j) for i, p in enumerate(pred) for j, t in enumerate(true))
    used_p, used_t, matches = set(), set(), []
    for d, i, j in pairs:
        if d <= MATCH_RADIUS and i not in used_p and j not in used_t:
            used_p.add(i)
            used_t.add(j)
            matches.append((i, j))
    return matches


def place_in_frame(img: np.ndarray, points: list[tuple[str, float, float]], board_fraction: float,
                   size: tuple[int, int] = (1920, 1080)):
    """Setzt ein zugeschnittenes Scheibenbild verkleinert in ein grösseres Bild, wie es eine
    Webcam liefern würde. board_fraction: Durchmesser des Doppelrings relativ zur Bildhöhe.
    Der Hintergrund ist das stark vergrösserte und unscharfe Bild selbst."""
    w_out, h_out = size
    h, w = img.shape[:2]
    refs = {n: (x, y) for n, x, y in points if n in REFERENCE_POINTS}
    hom = estimate_homography(refs, ransac_threshold=1.0)
    diameter = 2 * np.mean([math.dist(refs["bull"], refs[f"cal_{i}"]) for i in range(1, 9)]) \
        if hom is not None and "bull" in refs else 0.754 * w
    s = board_fraction * h_out / diameter
    frame = cv.GaussianBlur(cv.resize(img, size), (0, 0), 25) // 2
    x0, y0 = (w_out - w * s) / 2, (h_out - h * s) / 2
    small = cv.resize(img, None, fx=s, fy=s, interpolation=cv.INTER_AREA) if s < 1 else img
    k = s / (small.shape[1] / w)  # restliche Skalierung nach dem Verkleinern
    cv.warpAffine(small, np.array([[k, 0, x0], [0, k, y0]]), size, dst=frame,
                  flags=cv.INTER_LINEAR, borderMode=cv.BORDER_TRANSPARENT)
    return frame, [(n, x * s + x0, y * s + y0) for n, x, y in points]


_META_CACHE: dict[Path, dict[str, dict]] = {}


def _meta_for(path: Path) -> dict[str, dict]:
    """Angaben aus aufnahmen.csv (Kameraposition, Spitzenfarbe) für den Ordner eines Bildes."""
    from .capture import read_meta

    folder = path.parent.parent if path.parent.name == "bilder" else path.parent
    if folder not in _META_CACHE:
        _META_CACHE[folder] = {r["bild"]: r for r in read_meta(folder)}
    return _META_CACHE[folder]


def load_truth(path: Path, width: int, height: int) -> list[tuple[str, float, float]] | None:
    """Richtige Lösung zu einem Bild: aus einer YOLO-Labeldatei (DeepDarts) oder aus
    annotationen.json eines eigenen Ordners. None, wenn das Bild nicht annotiert ist."""
    import json

    from .deepdarts import read_yolo_labels

    if "images" in path.parts and label_path_for(path).is_file():
        return read_yolo_labels(label_path_for(path), width, height)
    for folder in (path.parent, path.parent.parent):
        ann = folder / "annotationen.json"
        if ann.is_file():
            entry = json.loads(ann.read_text(encoding="utf-8"))["bilder"].get(path.name)
            if not entry or entry.get("status") not in ("ok", "leer"):
                return None
            points = [(n, float(x), float(y)) for n, (x, y) in entry["punkte"].items()]
            if entry.get("spitze"):
                points.append(("tip", float(entry["spitze"][0]), float(entry["spitze"][1])))
            return points
    return None


def evaluate(detector: Detector, images: list[Path], config: Config, radius_mm: float = 170.0,
             csv_path: Path | None = None, board_fraction: float | None = None,
             template=None) -> EvalResult:
    """template: Durchschnittsscheibe für die Feinanpassung (None = ohne Feinanpassung)."""
    from .refine import refine_homography

    result = EvalResult()
    rows = []
    for path in images:
        img = read_image(path)
        h, w = img.shape[:2]
        truth = load_truth(path, w, h)
        if truth is None:
            continue  # nicht annotiert
        if board_fraction is not None:
            img, truth = place_in_frame(img, truth, board_fraction)
        true_refs = {n: (x, y) for n, x, y in truth if n in REFERENCE_POINTS}
        true_h = estimate_homography(true_refs, ransac_threshold=1.0)
        if true_h is None:
            continue  # Bild ohne brauchbare Lösung
        true_tips = [tuple(p) for p in apply_homography(true_h.image_to_board,
                                                        [(x, y) for n, x, y in truth if n == "tip"])] \
            if any(n == "tip" for n, _, _ in truth) else []

        start = time.perf_counter()
        det = detector.detect(Frame(img, 0.0, path.name))
        result.seconds += time.perf_counter() - start
        result.images += 1
        result.tips_true += len(true_tips)

        pred_refs = det.reference_points(config.min_confidence)
        for name, (x, y) in pred_refs.items():
            if name in true_refs:
                result.ref_errors_px.setdefault(name, []).append(math.dist((x, y), true_refs[name]))
        pred_h = estimate_homography(pred_refs, config.ransac_threshold, config.min_reference_points)
        pred_tips = []
        if pred_h is not None and template is not None:
            r = refine_homography(img, pred_h.image_to_board, config.rings, template=template)
            if r.accepted:
                pred_h.image_to_board = r.image_to_board
        if pred_h is not None:
            result.board_found += 1
            tips = det.tips(config.min_tip_confidence)
            if tips:
                pred_tips = [tuple(p) for p in apply_homography(pred_h.image_to_board,
                                                                [(k.x, k.y) for k in tips])]

        matches = _match(pred_tips, true_tips)
        result.tips_found += len(matches)
        result.tips_extra += len(pred_tips) - len(matches)
        for i, j in matches:
            result.tip_errors_mm.append(math.dist(pred_tips[i], true_tips[j]) * radius_mm)
            if score_field(*pred_tips[i]).name == score_field(*true_tips[j]).name:
                result.fields_correct += 1
        true_sum = sum(score_field(*t).score for t in true_tips)
        pred_sum = sum(score_field(*p).score for p in pred_tips)
        result.scores_correct += int(true_sum == pred_sum)

        # Wie an der Maschine: nur die sicherste Spitze (pred_tips ist danach sortiert)
        meta = _meta_for(path).get(path.name, {})
        top = pred_tips[0] if pred_tips else None
        rec = {"bild": path.name, "position": meta.get("position", ""), "spitze": meta.get("spitze", ""),
               "art": "leer" if not true_tips else "wurf" if len(true_tips) == 1 else "mehrere",
               "gemessen": top is not None, "fehler_mm": None, "feld_richtig": False}
        if top is not None and len(true_tips) == 1:
            rec["fehler_mm"] = math.dist(top, true_tips[0]) * radius_mm
            rec["feld_richtig"] = score_field(*top).name == score_field(*true_tips[0]).name
        result.machine.append(rec)
        rows.append([path.name, pred_h is not None, len(true_tips), len(pred_tips), len(matches),
                     true_sum, pred_sum, rec["position"], rec["spitze"],
                     "" if rec["fehler_mm"] is None else f"{rec['fehler_mm']:.2f}",
                     "ja" if rec["feld_richtig"] else "nein"])

    if csv_path is not None:
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["bild", "scheibe_erkannt", "spitzen_wahr", "spitzen_gemessen",
                             "spitzen_zugeordnet", "punkte_wahr", "punkte_gemessen", "position", "spitze",
                             "fehler_sicherste_spitze_mm", "feld_richtig"])
            writer.writerows(rows)
    return result
