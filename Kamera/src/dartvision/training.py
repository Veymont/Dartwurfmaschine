"""Training und Export des YOLO26-Modells (nur auf dem Entwicklungs-PC).

Braucht die Trainingspakete: uv sync --all-groups

Ablauf:
1. Startpunkt ist ein YOLO26-Modell, das Ultralytics bereits auf dem
   COCO-Datensatz (Alltagsfotos) vortrainiert hat. Es kann also schon Kanten,
   Formen und Farben unterscheiden («Transferlernen»).
2. Das Modell lernt mit den DeepDarts-Bildern, die 10 Punktklassen zu finden.
   In jeder Epoche sieht es alle Trainingsbilder einmal, jeweils leicht
   verändert (Datenaugmentation: Helligkeit, Farbe, Grösse, Verschiebung,
   kleine Drehung, Mosaik aus vier Bildern). So lernt es das Wesentliche und
   nicht die einzelnen Fotos auswendig.
3. Nach jeder Epoche wird mit den Validierungsbildern gemessen, wie gut es ist.
   Das beste Modell wird gespeichert (best.pt).
4. Für den Einsatz wird es ins ONNX-Format exportiert.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from .config import PROJECT_ROOT

MODELS_DIR = PROJECT_ROOT / "modelle"
TRAINING_DIR = MODELS_DIR / "training"


def _prepare_ultralytics():
    """Ultralytics so einstellen, dass es nichts selbst nachinstalliert und
    keine Nutzungsstatistik verschickt."""
    os.environ.setdefault("YOLO_AUTOINSTALL", "false")
    os.environ.setdefault("YOLO_VERBOSE", "true")
    from ultralytics import settings
    settings.update({"sync": False, "weights_dir": str(MODELS_DIR / "basis")})
    from ultralytics import YOLO
    return YOLO


def train(data_yaml: Path, base_model: str = "yolo26n.pt", epochs: int = 60, batch: int = 32,
          imgsz: int = 800, name: str = "deepdarts", workers: int = 8, patience: int = 20,
          scale: float = 0.75) -> Path:
    """Trainiert das Modell und gibt den Pfad zu best.pt zurück."""
    YOLO = _prepare_ultralytics()
    MODELS_DIR.mkdir(exist_ok=True)
    base = Path(base_model)
    if not base.is_file():
        # Vortrainierte Gewichte von Ultralytics; werden beim ersten Mal heruntergeladen.
        base = MODELS_DIR / "basis" / base.name
        base.parent.mkdir(parents=True, exist_ok=True)
    model = YOLO(str(base))
    model.train(
        data=str(data_yaml),
        epochs=epochs,
        batch=batch,
        imgsz=imgsz,
        workers=workers,
        patience=patience,     # abbrechen, wenn so viele Epochen keine Verbesserung (0 = nie)
        project=str(TRAINING_DIR),
        name=name,
        exist_ok=True,
        seed=0,
        # Datenaugmentation
        fliplr=0.0,            # nicht spiegeln: eine gespiegelte Scheibe hat eine falsche Zahlenfolge
        flipud=0.0,            # nicht auf den Kopf stellen, aus demselben Grund
        degrees=5.0,           # kleine Drehungen (Kamera nicht ganz gerade)
        perspective=0.0002,    # leichte Schrägansicht
        scale=scale,           # Grösse zufällig ändern: 0.75 heisst 25 % bis 175 % (auch kleine Scheiben lernen)
        translate=0.1,         # Verschiebung ±10 %
        mosaic=1.0,            # Mosaik aus vier Bildern
        close_mosaic=10,       # letzte 10 Epochen ohne Mosaik (näher an echten Bildern)
        hsv_h=0.015, hsv_s=0.5, hsv_v=0.4,  # Farbton, Sättigung, Helligkeit
        plots=True,
    )
    best = TRAINING_DIR / name / "weights" / "best.pt"
    if not best.is_file():
        raise RuntimeError(f"Training beendet, aber {best} fehlt.")
    return best


def export_onnx(weights: Path, target: Path | None = None, imgsz: int = 800) -> Path:
    """Exportiert ein trainiertes Modell (best.pt) ins ONNX-Format."""
    YOLO = _prepare_ultralytics()
    model = YOLO(str(weights))
    # nms=False: NMS-freier YOLO26-Kopf, Ausgabe [1, 300, 6] = x1, y1, x2, y2, Sicherheit, Klasse
    exported = Path(model.export(format="onnx", imgsz=imgsz, dynamic=False, simplify=False, nms=False))
    target = target or MODELS_DIR / "dartvision.onnx"
    target.parent.mkdir(parents=True, exist_ok=True)
    if exported.resolve() != target.resolve():
        shutil.copy2(exported, target)
    return target
