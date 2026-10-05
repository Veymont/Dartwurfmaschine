"""Annotieren eigener Bilder und Erstellen eines eigenen Trainingsdatensatzes.

Annotieren heisst: für jedes Bild festhalten, wo die Referenzpunkte und die
Dartspitze liegen. Damit es schnell geht:

- Die Scheibenpunkte gelten für alle Bilder derselben Kameraposition. Pro
  Position werden sie einmal festgelegt: Das KI-Modell schlägt sie vor, oder
  man klickt die 4 Punkte cal_1 bis cal_4 selbst an. Die übrigen 5 Punkte
  berechnet das Programm daraus.
- Die Dartspitze schlägt das Modell vor. Enter bestätigt, ein Klick setzt sie
  neu. Eine Lupe oben rechts hilft beim genauen Klicken.
- Der Fortschritt wird nach jedem Bild gespeichert (annotationen.json). Man
  kann jederzeit aufhören und später weitermachen.

Bedienung:
  Enter        Bild mit Dartspitze speichern, nächstes Bild
  Linksklick   Dartspitze setzen (bzw. Scheibenpunkt beim Anklicken der Scheibe)
  Rechtsklick  letzten Scheibenpunkt zurücknehmen
  r            Scheibenpunkte neu anklicken (z. B. wenn die Kamera verrutscht ist)
  n            Bild ohne Dart speichern
  s            Bild überspringen
  b            zurück zum vorherigen Bild
  q            beenden
"""

from __future__ import annotations

import json
import math
import zlib
from pathlib import Path

import cv2 as cv
import numpy as np

from .camera import IMAGE_SUFFIXES, Frame
from .capture import read_meta
from .deepdarts import BOX_SIZE, write_data_yaml, yolo_lines
from .detect_dl import board_crop
from .detector import Detector
from .geometry import (REFERENCE_ANGLES_DEG, REFERENCE_POINTS, STANDARD_RINGS, BoardRings,
                       apply_homography, estimate_homography)
from .images import read_image, write_image
from .overlay import board_to_top, draw_grid
from .ui import KEY_ENTER, KEY_ESC, fit, text_box, wait_key, window_closed

WINDOW = "Dartvision annotieren"
ANNOTATION_FILE = "annotationen.json"
CLICK_POINTS = ("cal_1", "cal_2", "cal_3", "cal_4")
CLICK_HINTS = {
    "cal_1": "Grenze 5/20 (oben)",
    "cal_2": "Grenze 17/3 (unten)",
    "cal_3": "Grenze 8/11 (links)",
    "cal_4": "Grenze 13/6 (rechts)",
}


def image_folder(folder: Path) -> Path:
    return folder / "bilder" if (folder / "bilder").is_dir() else folder


def list_images(folder: Path) -> list[Path]:
    return sorted(p for p in image_folder(folder).iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)


def load_annotations(folder: Path) -> dict:
    path = folder / ANNOTATION_FILE
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"version": 1, "bilder": {}}


def save_annotations(folder: Path, data: dict) -> None:
    path = folder / ANNOTATION_FILE
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def all_reference_points(clicked: dict[str, tuple[float, float]]) -> dict[str, tuple[float, float]] | None:
    """Berechnet aus mindestens 4 Referenzpunkten alle 9 (über die Homographie)."""
    homography = estimate_homography(clicked, ransac_threshold=0.05)
    if homography is None:
        return None
    names = list(REFERENCE_POINTS)
    pts = apply_homography(homography.board_to_image, [REFERENCE_POINTS[n] for n in names])
    return {n: (float(x), float(y)) for n, (x, y) in zip(names, pts)}


def positions_for(folder: Path, images: list[Path]) -> dict[str, int]:
    """Kameraposition pro Bild aus aufnahmen.csv. Ohne diese Datei hat jedes Bild eine eigene Position."""
    meta = {row["bild"]: int(row["position"]) for row in read_meta(folder)}
    if meta:
        return {p.name: meta.get(p.name, 0) for p in images}
    return {p.name: i for i, p in enumerate(images)}


def _mini_board(highlight: str, size: int = 180, rings: BoardRings = STANDARD_RINGS) -> np.ndarray:
    """Kleine Skizze der Scheibe, in der der gesuchte Punkt markiert ist."""
    img = np.full((size, size, 3), 40, np.uint8)
    h = board_to_top(size, 1.25)
    draw_grid(img, h, rings, color=(180, 180, 180), numbers=True)
    a = math.radians(REFERENCE_ANGLES_DEG[highlight])
    u, v = apply_homography(h, [(math.cos(a), math.sin(a))])[0]
    cv.circle(img, (int(u), int(v)), 7, (0, 0, 255), 2, cv.LINE_AA)
    return img


class Annotator:
    def __init__(self, folder: Path, detector: Detector | None = None):
        self.folder = folder
        self.detector = detector
        self.images = list_images(folder)
        if not self.images:
            raise FileNotFoundError(f"Keine Bilder gefunden in {image_folder(folder)}")
        self.data = load_annotations(folder)
        self.positions = positions_for(folder, self.images)
        self.position_refs: dict[int, dict[str, tuple[float, float]]] = {}
        for p in self.images:  # bereits annotierte Positionen übernehmen
            entry = self.data["bilder"].get(p.name)
            if entry and entry.get("punkte"):
                self.position_refs[self.positions[p.name]] = {k: tuple(v) for k, v in entry["punkte"].items()}
        self.mouse = None
        self.click = None
        self.right_click = False

    def _on_mouse(self, event, x, y, flags, param):
        self.mouse = (x, y)
        if event == cv.EVENT_LBUTTONDOWN:
            self.click = (x, y)
        elif event == cv.EVENT_RBUTTONDOWN:
            self.right_click = True

    def _propose(self, image: np.ndarray):
        """Vorschlag des Modells: alle Referenzpunkte und die sicherste Dartspitze."""
        if self.detector is None:
            return None, None
        det = self.detector.detect(Frame(image, 0.0, ""))
        refs = all_reference_points(det.reference_points(0.25))
        tips = det.tips(0.25)
        return refs, ((tips[0].x, tips[0].y) if tips else None)

    def run(self) -> int:
        """Startet die Annotation. Gibt die Anzahl annotierter Bilder zurück."""
        cv.namedWindow(WINDOW, cv.WINDOW_AUTOSIZE)
        cv.setMouseCallback(WINDOW, self._on_mouse)
        done = self.data["bilder"]
        index = next((i for i, p in enumerate(self.images) if p.name not in done), len(self.images) - 1)
        while 0 <= index < len(self.images):
            step = self._annotate_one(index)
            if step is None:
                break
            index += step
        cv.destroyAllWindows()
        return sum(1 for e in done.values() if e.get("status") in ("ok", "leer"))

    def _annotate_one(self, index: int) -> int | None:
        path = self.images[index]
        image = read_image(path)
        pos = self.positions[path.name]
        entry = self.data["bilder"].get(path.name, {})
        model_refs, model_tip = self._propose(image)

        refs = ({k: tuple(v) for k, v in entry["punkte"].items()} if entry.get("punkte")
                else self.position_refs.get(pos) or model_refs)
        tip = tuple(entry["spitze"]) if entry.get("spitze") else model_tip
        warning = ""
        if refs is not None and model_refs is not None and refs is not model_refs:
            shift = max(math.dist(refs[n], model_refs[n]) for n in refs)
            if shift > 6:
                warning = f"Achtung: Modell sieht die Scheibe {shift:.0f} Pixel verschoben. Kamera verrutscht? r druecken."
        clicking = refs is None
        clicks: dict[str, tuple[float, float]] = {}

        view_base, scale = fit(image)
        self.click, self.right_click = None, False
        while True:
            view = view_base.copy()
            to_view = np.diag([scale, scale, 1.0])
            if clicking:
                for name, (x, y) in clicks.items():
                    cv.circle(view, (int(x * scale), int(y * scale)), 6, (80, 220, 80), 2, cv.LINE_AA)
                target = CLICK_POINTS[len(clicks)]
                lines = [f"Bild {index + 1}/{len(self.images)} ({path.name}), Kameraposition {pos}",
                         f"Klicke {target}: {CLICK_HINTS[target]}, auf der Aussenkante des Doppelrings",
                         "Rechtsklick: letzten Punkt zuruecknehmen   q: beenden"]
                mini = _mini_board(target)
                view[view.shape[0] - mini.shape[0] - 10:view.shape[0] - 10, 10:10 + mini.shape[1]] = mini
            else:
                homography = estimate_homography(refs, ransac_threshold=1.0)
                draw_grid(view, to_view @ homography.board_to_image, STANDARD_RINGS, color=(0, 230, 255))
                if tip is not None:
                    cv.drawMarker(view, (int(tip[0] * scale), int(tip[1] * scale)), (255, 0, 255),
                                  cv.MARKER_CROSS, 24, 2, cv.LINE_AA)
                status = "Spitze: " + ("gesetzt" if tip else "fehlt (Klick setzen oder n fuer kein Dart)")
                lines = [f"Bild {index + 1}/{len(self.images)} ({path.name}), Kameraposition {pos}   {status}",
                         "Enter: speichern   Klick: Spitze setzen   n: kein Dart   r: Scheibe neu anklicken",
                         "s: ueberspringen   b: zurueck   q: beenden"]
                if warning:
                    lines.append(warning)
            text_box(view, lines)
            self._draw_magnifier(view, image, scale)
            cv.imshow(WINDOW, view)

            key = wait_key(20)
            if key in (ord("q"), KEY_ESC) or window_closed(WINDOW):
                return None
            if self.right_click:
                self.right_click = False
                if clicking and clicks:
                    clicks.pop(list(clicks)[-1])
            if self.click is not None:
                x, y = self.click[0] / scale, self.click[1] / scale
                self.click = None
                if clicking:
                    clicks[CLICK_POINTS[len(clicks)]] = (x, y)
                    if len(clicks) == len(CLICK_POINTS):
                        refs = all_reference_points(clicks)
                        clicking = refs is None
                        clicks = {}
                        if refs is not None:
                            self.position_refs[pos] = refs
                            warning = ""
                else:
                    tip = (x, y)
            if clicking:
                continue
            if key == ord("r"):
                clicking, clicks = True, {}
            elif key == ord("s"):
                return 1
            elif key == ord("b"):
                return -1 if index > 0 else 0
            elif key in KEY_ENTER and tip is not None or key == ord("n"):
                with_dart = key != ord("n")
                self.data["bilder"][path.name] = {
                    "status": "ok" if with_dart else "leer",
                    "position": pos,
                    "punkte": {k: [round(v[0], 2), round(v[1], 2)] for k, v in refs.items()},
                    "spitze": [round(tip[0], 2), round(tip[1], 2)] if with_dart else None,
                }
                self.position_refs[pos] = refs
                save_annotations(self.folder, self.data)
                return 1

    def _draw_magnifier(self, view: np.ndarray, image: np.ndarray, scale: float,
                        radius: int = 40, zoom: int = 5) -> None:
        """Lupe: vergrösserter Ausschnitt um den Mauszeiger, oben rechts im Fenster."""
        if self.mouse is None:
            return
        cx, cy = int(self.mouse[0] / scale), int(self.mouse[1] / scale)
        patch = cv.getRectSubPix(image, (2 * radius + 1, 2 * radius + 1), (float(cx), float(cy)))
        big = cv.resize(patch, None, fx=zoom, fy=zoom, interpolation=cv.INTER_NEAREST)
        c = big.shape[0] // 2
        cv.line(big, (c, 0), (c, big.shape[0]), (0, 255, 255), 1)
        cv.line(big, (0, c), (big.shape[1], c), (0, 255, 255), 1)
        h, w = big.shape[:2]
        if h + 20 < view.shape[0] and w + 20 < view.shape[1]:
            view[10:10 + h, view.shape[1] - w - 10:view.shape[1] - 10] = big


# --------------------------------------------------------------------------
# Eigener Trainingsdatensatz
# --------------------------------------------------------------------------


def _is_val(name: str, fraction: float) -> bool:
    """Feste, zufällig wirkende Zuteilung zum Validierungsteil (gleich bei jedem Aufruf)."""
    return (zlib.crc32(name.encode()) % 1000) < fraction * 1000


def build_dataset(folders: list[Path], target: Path, val_fraction: float = 0.15,
                  size: int = 800, extra_train: list[Path] | None = None) -> dict[str, int]:
    """Erstellt aus annotierten Ordnern einen YOLO-Datensatz.

    Pro Bild entstehen zwei Trainingsbilder:
    - ein Ausschnitt um die Scheibe wie bei DeepDarts (für Durchgang 2)
    - das ganze Bild, mit Rand auf ein Quadrat gebracht (für Durchgang 1)
    extra_train: weitere Bildordner fürs Training, z. B. DeepDarts, damit das
    Modell beim Nachtrainieren nicht vergisst, was es schon kann.
    """
    counts = {"train": 0, "val": 0}
    for split in counts:
        (target / "images" / split).mkdir(parents=True, exist_ok=True)
        (target / "labels" / split).mkdir(parents=True, exist_ok=True)
    for folder in folders:
        data = load_annotations(folder)
        for name, entry in data["bilder"].items():
            if entry.get("status") not in ("ok", "leer"):
                continue
            image = read_image(image_folder(folder) / name)
            refs = {k: tuple(v) for k, v in entry["punkte"].items()}
            points = list(refs.items()) + ([("tip", tuple(entry["spitze"]))] if entry.get("spitze") else [])
            split = "val" if _is_val(f"{folder.name}/{name}", val_fraction) else "train"
            stem = f"{folder.name}__{Path(name).stem}"

            homography = estimate_homography(refs, ransac_threshold=1.0)
            crop = board_crop(homography.board_to_image, size)
            crop_pts = [(n, *(np.array(crop.to_crop(*p)) / size)) for n, p in points]
            h, w = image.shape[:2]
            s = size / max(h, w)
            dx, dy = (size - w * s) / 2, (size - h * s) / 2
            full = cv.warpAffine(image, np.array([[s, 0, dx], [0, s, dy]]), (size, size),
                                 flags=cv.INTER_AREA, borderValue=(114, 114, 114))
            full_pts = [(n, (p[0] * s + dx) / size, (p[1] * s + dy) / size) for n, p in points]

            for suffix, img, pts in (("ausschnitt", crop.apply(image), crop_pts), ("ganz", full, full_pts)):
                write_image(target / "images" / split / f"{stem}_{suffix}.jpg", img, jpeg_quality=95)
                (target / "labels" / split / f"{stem}_{suffix}.txt").write_text(
                    "\n".join(yolo_lines(pts, BOX_SIZE)) + "\n", encoding="utf-8")
                counts[split] += 1
    yaml_path = write_data_yaml(target)
    if extra_train:
        import yaml

        # Die eigenen Bilder gingen neben den vielen DeepDarts-Bildern unter. Sie werden
        # deshalb mehrfach aufgeführt, sodass sie etwa 30 % des Trainings ausmachen (höchstens 10-fach).
        own = sorted(str(p.resolve()) for p in (target / "images" / "train").iterdir())
        n_extra = sum(1 for d in extra_train for _ in d.iterdir())
        repeat = int(min(10, max(1, round(0.3 * n_extra / (0.7 * max(1, len(own)))))))
        (target / "train_eigene.txt").write_text("\n".join(own * repeat) + "\n", encoding="utf-8")
        data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        data["train"] = [str((target / "train_eigene.txt").resolve())] + [str(p.resolve()) for p in extra_train]
        yaml_path.write_text("# Erzeugt von dartvision (Befehl datensatz --eigene)\n"
                             + yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
        counts["wiederholung"] = repeat
    return counts
