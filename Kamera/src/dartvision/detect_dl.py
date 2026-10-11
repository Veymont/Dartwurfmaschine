"""KI-Erkennung mit dem trainierten YOLO26-Modell (ONNX-Datei).

Das Modell bekommt ein quadratisches Bild mit 800×800 Pixeln und liefert bis
zu 300 Kandidaten, jeweils «x1 y1 x2 y2 Sicherheit Klasse». Jeder erkannte
Punkt ist ein kleines Quadrat, sein Mittelpunkt ist die gesuchte Position
(«Keypoints als Objekte», nach DeepDarts).

Ablauf mit zwei Durchgängen (two_pass):
1. Das ganze Kamerabild wird auf 800×800 verkleinert (mit grauem Rand, damit
   nichts verzerrt wird). Das Modell findet die Scheibe grob. Findet es keine
   Scheibe, wird in quadratischen Ausschnitten weitergesucht (Mitte, links,
   rechts bzw. oben, unten). Darin erscheint eine kleine Scheibe grösser.
2. Aus den gefundenen Referenzpunkten wird ein quadratischer Ausschnitt um die
   Scheibe berechnet, gleich gross wie bei den Trainingsbildern von DeepDarts
   (1.33-facher Radius der Doppelring-Aussenkante). Dieser Ausschnitt wird auf
   800×800 gebracht und noch einmal ausgewertet. So sieht das Modell die
   Scheibe in derselben Grösse wie beim Training und in voller Auflösung.

Mehrfachauswertung (tta, «Testzeit-Augmentation»): Der Ausschnitt aus
Durchgang 2 wird mehrmals leicht verschoben und vergrössert ausgewertet. Für
jeden Referenzpunkt zählt der Median der Positionen, gleiche Spitzen werden
zusammengefasst und gemittelt. Zufällige Fehler von einem Pixel mitteln sich so
heraus, und eine Spitze, die nur in einer Variante knapp erkannt wird, geht
nicht verloren.

Ausgeführt wird das Modell mit OpenCV-DNN oder mit ONNX Runtime. Beide
brauchen weder PyTorch noch eine Grafikkarte. Für grosse Modelle (YOLO26x)
gibt es zusätzlich das Backend «torch»: Es rechnet mit PyTorch auf der
Grafikkarte (NVIDIA, CUDA) und verwendet die .pt-Datei mit gleichem Namen
wie die ONNX-Datei.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

from .camera import Frame
from .detector import Detection, Detector, Keypoint
from .geometry import CLASS_NAMES, apply_homography, estimate_homography

CROP_RADIUS = 1.33   # halbe Ausschnittbreite in normierten Einheiten (wie DeepDarts)
PAD_VALUE = 114      # Grauwert für Ränder (wie beim Training mit Ultralytics)

# Varianten der Mehrfachauswertung: (Grösse des Ausschnitts, Verschiebung x, y),
# Verschiebung als Anteil der Ausschnittbreite. Die erste ist der normale Ausschnitt.
TTA_VARIANTS = [(1.0, 0.0, 0.0), (0.9, 0.0, 0.0), (1.1, 0.0, 0.0),
                (1.0, 0.03, 0.03), (1.0, -0.03, -0.03), (1.0, 0.03, -0.03), (1.0, -0.03, 0.03),
                (0.95, 0.015, -0.015), (1.05, -0.015, 0.015)]
TIP_MERGE_DISTANCE = 0.01   # gleiche Spitze, wenn näher als 1 % der Ausschnittbreite


class OnnxDetector(Detector):
    name = "ki"

    def __init__(self, model_path: str | Path, backend: str = "opencv", input_size: int = 800,
                 min_confidence: float = 0.05, two_pass: bool = True, tta: int = 1):
        self.model_path = Path(model_path)
        if not self.model_path.is_file():
            raise FileNotFoundError(f"KI-Modell nicht gefunden: {self.model_path}")
        if not 1 <= tta <= len(TTA_VARIANTS):
            raise ValueError(f"tta muss zwischen 1 und {len(TTA_VARIANTS)} liegen.")
        self.size = input_size
        self.min_confidence = min_confidence
        self.two_pass = two_pass
        self.tta = tta
        if backend == "torch":
            try:
                self._torch = _load_torch_model(self.model_path)
            except (RuntimeError, FileNotFoundError) as e:
                # Ohne Grafikkarte nicht abbrechen, sondern auf dem Prozessor weiterrechnen
                # (ohne Mehrfachauswertung, sonst dauert ein Bild mehrere Sekunden).
                print(f"Hinweis: {e} Das Modell läuft deshalb auf dem Prozessor (opencv, ohne "
                      f"Mehrfachauswertung).", file=sys.stderr)
                backend, self.tta = "opencv", 1
        self.backend = backend
        if backend == "opencv":
            self._net = cv.dnn.readNetFromONNX(str(self.model_path))
        elif backend == "onnxruntime":
            import onnxruntime as ort
            self._session = ort.InferenceSession(str(self.model_path), providers=["CPUExecutionProvider"])
            self._input_name = self._session.get_inputs()[0].name
        elif backend != "torch":
            raise ValueError(f"Unbekanntes Backend «{backend}».")

    @classmethod
    def from_config(cls, config, two_pass: bool | None = None) -> OnnxDetector:
        m = config.model
        return cls(m.path, m.backend, m.input_size, two_pass=m.two_pass if two_pass is None else two_pass,
                   tta=m.tta)

    # ------------------------------------------------------------------
    def infer(self, square: np.ndarray) -> np.ndarray:
        """Wertet ein quadratisches Bild (input_size × input_size, BGR) aus.

        Gibt ein Feld mit den Zeilen (x, y, Sicherheit, Klasse) in Pixeln zurück.
        """
        if self.backend == "torch":
            res = self._torch.predict(square, imgsz=self.size, conf=self.min_confidence, device=0, half=True,
                                      max_det=300, verbose=False)[0].boxes
            xyxy, conf, cls = (t.cpu().numpy() for t in (res.xyxy, res.conf, res.cls))
            return np.column_stack([(xyxy[:, 0:2] + xyxy[:, 2:4]) / 2, conf, cls]).reshape(-1, 4)
        blob = cv.dnn.blobFromImage(square, 1 / 255.0, (self.size, self.size), swapRB=True, crop=False)
        if self.backend == "opencv":
            self._net.setInput(blob)
            out = self._net.forward()
            if isinstance(out, (list, tuple)):  # OpenCV 5 liefert je nach Modell eine Liste
                out = out[0]
        else:
            out = self._session.run(None, {self._input_name: blob})[0]
        rows = np.asarray(out).reshape(-1, 6)
        rows = rows[rows[:, 4] >= self.min_confidence]
        centers = (rows[:, 0:2] + rows[:, 2:4]) / 2
        return np.column_stack([centers, rows[:, 4], rows[:, 5]])

    def _detect_in(self, img: np.ndarray, window: BoardCrop) -> list[Keypoint]:
        """Wertet einen Bildausschnitt aus. Gibt die Punkte in Koordinaten des ganzen
        Bildes zurück und entfernt doppelt gefundene Spitzen."""
        rows = self.infer(window.apply(img))
        kps = []
        for x, y, conf, cls in rows[np.argsort(-rows[:, 2])]:
            name = CLASS_NAMES[int(round(cls))]
            u, v = window.to_image(x, y)
            if name == "tip" and any(k.name == "tip" and math.dist((k.x, k.y), (u, v)) < 0.01 * window.side
                                     for k in kps):
                continue  # dieselbe Spitze zweimal gefunden
            kps.append(Keypoint(name, float(u), float(v), float(conf)))
        return kps

    def detect(self, frame: Frame) -> Detection:
        img = frame.image
        h, w = img.shape[:2]

        # Durchgang 1: ganzes Bild, mit Rand auf ein Quadrat gebracht; findet das Modell
        # dort keine Scheibe, wird in quadratischen Ausschnitten weitergesucht.
        homography, kps = None, []
        for window in search_windows(w, h, self.size):
            kps = self._detect_in(img, window)
            homography = estimate_homography(Detection(kps).reference_points(0.25), ransac_threshold=0.05)
            if homography is not None:
                break
        if not self.two_pass or homography is None:
            return Detection(kps)

        # Durchgang 2: Ausschnitt um die Scheibe
        crop_box = board_crop(homography.board_to_image, self.size)
        if not (8 < crop_box.side < 4 * max(h, w)):
            return Detection(kps)
        if self.tta == 1:
            return Detection(self._detect_in(img, crop_box))
        runs = [self._detect_in(img, variant_crop(crop_box, *v)) for v in TTA_VARIANTS[:self.tta]]
        return Detection(merge_runs(runs, crop_box.side))


def _load_torch_model(model_path: Path):
    """Lädt die .pt-Datei zum ONNX-Modell für die Grafikkarte (braucht die Trainingspakete)."""
    import os
    os.environ.setdefault("YOLO_AUTOINSTALL", "false")
    try:
        import torch
        from ultralytics import YOLO
    except ImportError as e:
        raise RuntimeError("Backend «torch» braucht die Trainingspakete: uv sync --all-groups") from e
    if not torch.cuda.is_available():
        raise RuntimeError("Backend «torch» braucht eine NVIDIA-Grafikkarte mit CUDA.")
    pt = model_path if model_path.suffix == ".pt" else model_path.with_suffix(".pt")
    if not pt.is_file():
        raise FileNotFoundError(f"Für das Backend «torch» fehlt {pt}")
    return YOLO(str(pt))


class BoardCrop:
    """Quadratischer Ausschnitt um die Scheibe, skaliert auf size × size Pixel."""

    def __init__(self, cx: float, cy: float, side: float, size: int):
        self.side, self.size = side, size
        self.k = size / side
        self.ox, self.oy = cx - side / 2, cy - side / 2

    @property
    def matrix(self) -> np.ndarray:
        """Affine Abbildung Bildpixel -> Ausschnittpixel."""
        return np.array([[self.k, 0, -self.k * self.ox], [0, self.k, -self.k * self.oy]])

    def apply(self, img: np.ndarray) -> np.ndarray:
        interp = cv.INTER_AREA if self.k < 1 else cv.INTER_LINEAR
        return cv.warpAffine(img, self.matrix, (self.size, self.size), flags=interp,
                             borderValue=(PAD_VALUE,) * 3)

    def to_image(self, x: float, y: float) -> tuple[float, float]:
        return x / self.k + self.ox, y / self.k + self.oy

    def to_crop(self, x: float, y: float) -> tuple[float, float]:
        return (x - self.ox) * self.k, (y - self.oy) * self.k


def search_windows(w: int, h: int, size: int = 800) -> list[BoardCrop]:
    """Suchfenster für Durchgang 1: zuerst das ganze Bild, dann quadratische
    Ausschnitte mit der kurzen Bildseite als Kantenlänge (Mitte, dann die Ränder)."""
    windows = [BoardCrop(w / 2, h / 2, max(w, h), size)]
    side = min(w, h)
    if max(w, h) > 1.2 * side:
        if w >= h:
            centers = [(w / 2, h / 2), (side / 2, h / 2), (w - side / 2, h / 2)]
        else:
            centers = [(w / 2, h / 2), (w / 2, side / 2), (w / 2, h - side / 2)]
        windows += [BoardCrop(cx, cy, side, size) for cx, cy in centers]
    return windows


def variant_crop(crop: BoardCrop, scale: float, dx: float, dy: float) -> BoardCrop:
    """Ausschnitt crop, um den Faktor scale grösser und um (dx, dy) Ausschnittbreiten verschoben."""
    cx, cy = crop.ox + crop.side / 2, crop.oy + crop.side / 2
    return BoardCrop(cx + dx * crop.side, cy + dy * crop.side, crop.side * scale, crop.size)


def merge_runs(runs: list[list[Keypoint]], side: float) -> list[Keypoint]:
    """Fasst die Punkte mehrerer Auswertungen desselben Bildes zusammen.

    Referenzpunkte: pro Auswertung der sicherste Kandidat jeder Klasse; behalten,
    wenn mindestens die Hälfte der Auswertungen ihn findet; Position = Median.
    Spitzen: nahe beieinander liegende Kandidaten aller Auswertungen bilden eine
    Spitze; Position = nach Sicherheit gewichtetes Mittel, Sicherheit = Summe
    geteilt durch die Anzahl Auswertungen (wer nur selten gefunden wird, zählt
    weniger), mindestens aber die Sicherheit in der ersten Auswertung (dem
    normalen Ausschnitt). So geht keine Spitze verloren, die auch ohne
    Mehrfachauswertung gefunden worden wäre.
    """
    n = len(runs)
    merged: list[Keypoint] = []
    for name in CLASS_NAMES:
        if name == "tip":
            continue
        best = [max((k for k in run if k.name == name), key=lambda k: k.confidence, default=None)
                for run in runs]
        found = [k for k in best if k is not None]
        if 2 * len(found) >= n:
            merged.append(Keypoint(name, float(np.median([k.x for k in found])),
                                   float(np.median([k.y for k in found])),
                                   float(np.median([k.confidence for k in found]))))

    tips = sorted(((i, k) for i, run in enumerate(runs) for k in run if k.name == "tip"),
                  key=lambda ik: -ik[1].confidence)
    clusters: list[list[tuple[int, Keypoint]]] = []
    for i, k in tips:
        for c in clusters:
            if math.dist((c[0][1].x, c[0][1].y), (k.x, k.y)) < TIP_MERGE_DISTANCE * side:
                c.append((i, k))
                break
        else:
            clusters.append([(i, k)])
    for c in clusters:
        w = np.array([k.confidence for _, k in c])
        first = max((k.confidence for i, k in c if i == 0), default=0.0)
        merged.append(Keypoint("tip", float(np.average([k.x for _, k in c], weights=w)),
                               float(np.average([k.y for _, k in c], weights=w)),
                               float(max(w.sum() / n, first))))
    return merged


def board_crop(board_to_image: np.ndarray, size: int = 800, radius: float = CROP_RADIUS) -> BoardCrop:
    """Ausschnitt, der den Kreis mit dem Radius radius (normiert) um die Bullmitte enthält."""
    a = np.linspace(0, 2 * math.pi, 32, endpoint=False)
    outline = apply_homography(board_to_image, np.column_stack([radius * np.cos(a), radius * np.sin(a)]))
    (x0, y0), (x1, y1) = outline.min(axis=0), outline.max(axis=0)
    return BoardCrop((x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0), size)
