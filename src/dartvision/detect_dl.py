"""KI-Erkennung mit dem trainierten YOLO26-Modell (ONNX-Datei).

Das Modell bekommt ein quadratisches Bild mit 800×800 Pixeln und liefert bis
zu 300 Kandidaten, jeweils «x1 y1 x2 y2 Sicherheit Klasse». Jeder erkannte
Punkt ist ein kleines Quadrat, sein Mittelpunkt ist die gesuchte Position
(«Keypoints als Objekte», nach DeepDarts).

Ablauf mit zwei Durchgängen (two_pass):
1. Das ganze Kamerabild wird auf 800×800 verkleinert (mit grauem Rand, damit
   nichts verzerrt wird). Das Modell findet die Scheibe grob.
2. Aus den gefundenen Referenzpunkten wird ein quadratischer Ausschnitt um die
   Scheibe berechnet, gleich gross wie bei den Trainingsbildern von DeepDarts
   (1.33-facher Radius der Doppelring-Aussenkante). Dieser Ausschnitt wird auf
   800×800 gebracht und noch einmal ausgewertet. So sieht das Modell die
   Scheibe in derselben Grösse wie beim Training und in voller Auflösung.

Ausgeführt wird das Modell mit OpenCV-DNN oder mit ONNX Runtime. Beide
brauchen weder PyTorch noch eine Grafikkarte.
"""

from __future__ import annotations

import math
from pathlib import Path

import cv2 as cv
import numpy as np

from .camera import Frame
from .detector import Detection, Detector, Keypoint
from .geometry import CLASS_NAMES, apply_homography, estimate_homography

CROP_RADIUS = 1.33   # halbe Ausschnittbreite in normierten Einheiten (wie DeepDarts)
PAD_VALUE = 114      # Grauwert für Ränder (wie beim Training mit Ultralytics)


class OnnxDetector(Detector):
    name = "ki"

    def __init__(self, model_path: str | Path, backend: str = "opencv", input_size: int = 800,
                 min_confidence: float = 0.05, two_pass: bool = True):
        self.model_path = Path(model_path)
        if not self.model_path.is_file():
            raise FileNotFoundError(f"KI-Modell nicht gefunden: {self.model_path}")
        self.backend = backend
        self.size = input_size
        self.min_confidence = min_confidence
        self.two_pass = two_pass
        if backend == "opencv":
            self._net = cv.dnn.readNetFromONNX(str(self.model_path))
        elif backend == "onnxruntime":
            import onnxruntime as ort
            self._session = ort.InferenceSession(str(self.model_path), providers=["CPUExecutionProvider"])
            self._input_name = self._session.get_inputs()[0].name
        else:
            raise ValueError(f"Unbekanntes Backend «{backend}».")

    @classmethod
    def from_config(cls, config, two_pass: bool | None = None) -> OnnxDetector:
        m = config.model
        return cls(m.path, m.backend, m.input_size, two_pass=m.two_pass if two_pass is None else two_pass)

    # ------------------------------------------------------------------
    def infer(self, square: np.ndarray) -> np.ndarray:
        """Wertet ein quadratisches Bild (input_size × input_size, BGR) aus.

        Gibt ein Feld mit den Zeilen (x, y, Sicherheit, Klasse) in Pixeln zurück.
        """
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

    def _keypoints(self, rows: np.ndarray, to_image) -> list[Keypoint]:
        """Wandelt Modellausgaben in Bildkoordinaten um und entfernt doppelte Spitzen."""
        kps = []
        for x, y, conf, cls in rows[np.argsort(-rows[:, 2])]:
            name = CLASS_NAMES[int(round(cls))]
            u, v = to_image(x, y)
            if name == "tip" and any(k.name == "tip" and math.dist((k.x, k.y), (u, v)) < 0.01 * self._scale_px
                                     for k in kps):
                continue  # dieselbe Spitze zweimal gefunden
            kps.append(Keypoint(name, float(u), float(v), float(conf)))
        return kps

    def detect(self, frame: Frame) -> Detection:
        img = frame.image
        h, w = img.shape[:2]

        # Durchgang 1: ganzes Bild, mit Rand auf ein Quadrat gebracht
        scale = self.size / max(h, w)
        dx, dy = (self.size - w * scale) / 2, (self.size - h * scale) / 2
        m1 = np.array([[scale, 0, dx], [0, scale, dy]])
        square = cv.warpAffine(img, m1, (self.size, self.size), flags=cv.INTER_AREA,
                               borderValue=(PAD_VALUE,) * 3)
        self._scale_px = max(h, w)
        kps = self._keypoints(self.infer(square), lambda x, y: ((x - dx) / scale, (y - dy) / scale))
        if not self.two_pass:
            return Detection(kps)

        # Durchgang 2: Ausschnitt um die Scheibe
        refs = Detection(kps).reference_points(0.25)
        homography = estimate_homography(refs, ransac_threshold=0.05)
        if homography is None:
            return Detection(kps)
        a = np.linspace(0, 2 * math.pi, 32, endpoint=False)
        outline = apply_homography(homography.board_to_image,
                                   np.column_stack([CROP_RADIUS * np.cos(a), CROP_RADIUS * np.sin(a)]))
        (x0, y0), (x1, y1) = outline.min(axis=0), outline.max(axis=0)
        side = max(x1 - x0, y1 - y0)
        if not (8 < side < 4 * max(h, w)):
            return Detection(kps)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        k = self.size / side
        ox, oy = cx - side / 2, cy - side / 2
        m2 = np.array([[k, 0, -k * ox], [0, k, -k * oy]])
        interp = cv.INTER_AREA if k < 1 else cv.INTER_LINEAR
        crop = cv.warpAffine(img, m2, (self.size, self.size), flags=interp, borderValue=(PAD_VALUE,) * 3)
        self._scale_px = side
        return Detection(self._keypoints(self.infer(crop), lambda x, y: (x / k + ox, y / k + oy)))
