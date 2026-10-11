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
  x            Scheibenpunkt nicht sichtbar: überspringen, es kommt ein Ersatzpunkt
  n            Bild ohne Dart speichern
  s            Bild überspringen
  b            zurück zum vorherigen Bild
  z oder +     hineinzoomen (an der Mausposition), - herauszoomen, 0 ganzes Bild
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
from .geometry import (REFERENCE_ANGLES_DEG, REFERENCE_POINTS, STANDARD_RINGS, BoardRings, fields_for_score, score_field,
                       apply_homography, estimate_homography)
from .images import read_image, write_image
from .overlay import board_to_top, draw_grid
from .ui import KEY_ENTER, KEY_ESC, MAX_HEIGHT, MAX_WIDTH, text_box, wait_key, window_closed

WINDOW = "Dartvision annotieren"
ANNOTATION_FILE = "annotationen.json"
CLICK_POINTS = ("cal_1", "cal_2", "cal_3", "cal_4")
# Ersatzpunkte, falls einer der ersten vier nicht sichtbar ist (Taste x)
FALLBACK_POINTS = ("cal_5", "cal_6", "cal_7", "cal_8", "bull")
CLICK_HINTS = {
    "cal_1": "Grenze 5/20 (oben), Aussenkante des Doppelrings",
    "cal_2": "Grenze 17/3 (unten), Aussenkante des Doppelrings",
    "cal_3": "Grenze 8/11 (links), Aussenkante des Doppelrings",
    "cal_4": "Grenze 13/6 (rechts), Aussenkante des Doppelrings",
    "cal_5": "Grenze 18/4 (rechts oben), Aussenkante des Doppelrings",
    "cal_6": "Grenze 15/2 (rechts unten), Aussenkante des Doppelrings",
    "cal_7": "Grenze 7/16 (links unten), Aussenkante des Doppelrings",
    "cal_8": "Grenze 9/12 (links oben), Aussenkante des Doppelrings",
    "bull": "Mitte des Bulls (roter Punkt in der Mitte)",
}


class RefClicker:
    """Reihenfolge beim Anklicken der Scheibenpunkte.

    Normal sind es cal_1 bis cal_4. Ist ein Punkt nicht sichtbar, wird er mit
    der Taste x übersprungen und es kommt ein Ersatzpunkt dazu. Es braucht
    immer 4 angeklickte Punkte.
    """

    NEEDED = 4
    ORDER = CLICK_POINTS + FALLBACK_POINTS

    def __init__(self):
        self.index = 0
        self.clicks: dict[str, tuple[float, float]] = {}
        self._history: list[str | None] = []

    @property
    def target(self) -> str | None:
        return self.ORDER[self.index] if self.index < len(self.ORDER) else None

    @property
    def done(self) -> bool:
        return len(self.clicks) >= self.NEEDED

    @property
    def exhausted(self) -> bool:
        return self.target is None and not self.done

    def click(self, point: tuple[float, float]) -> None:
        if self.target is not None:
            self.clicks[self.target] = point
            self._history.append(self.target)
            self.index += 1

    def skip(self) -> None:
        if self.target is not None:
            self._history.append(None)
            self.index += 1

    def undo(self) -> None:
        if self._history:
            last = self._history.pop()
            self.index -= 1
            if last is not None:
                del self.clicks[last]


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
    refs = {n: (float(x), float(y)) for n, (x, y) in zip(names, pts)}
    # Unmögliche Geometrie (z. B. falsche Vorschläge des Modells) verwerfen
    if not np.all(np.isfinite(pts)) or estimate_homography(refs, ransac_threshold=1.0) is None:
        return None
    return refs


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
    if highlight in REFERENCE_ANGLES_DEG:
        a = math.radians(REFERENCE_ANGLES_DEG[highlight])
        point = (math.cos(a), math.sin(a))
    else:
        point = (0.0, 0.0)  # Bull
    u, v = apply_homography(h, [point])[0]
    cv.circle(img, (int(u), int(v)), 7, (0, 0, 255), 2, cv.LINE_AA)
    return img


class ZoomView:
    """Bildausschnitt im Fenster mit Zoom. Rechnet zwischen Fenster- und Bildpixeln um."""

    MAX_ZOOM = 16.0

    def __init__(self, width: int, height: int, max_w: int = MAX_WIDTH, max_h: int = MAX_HEIGHT):
        self.w, self.h = width, height
        self.base = min(1.0, max_w / width, max_h / height)
        self.size = (round(width * self.base), round(height * self.base))
        self.reset()
        self._cache = None

    def reset(self) -> None:
        self.zoom = 1.0
        self.cx, self.cy = self.w / 2, self.h / 2

    @property
    def scale(self) -> float:
        return self.base * self.zoom

    @property
    def matrix(self) -> np.ndarray:
        """Bildpixel -> Fensterpixel (3×3)."""
        s = self.scale
        return np.array([[s, 0, self.size[0] / 2 - s * self.cx],
                         [0, s, self.size[1] / 2 - s * self.cy], [0, 0, 1.0]])

    def to_image(self, x: float, y: float) -> tuple[float, float]:
        m = self.matrix
        return (x - m[0, 2]) / m[0, 0], (y - m[1, 2]) / m[1, 1]

    def _clamp(self) -> None:
        half_w, half_h = self.size[0] / (2 * self.scale), self.size[1] / (2 * self.scale)
        # Passt das Bild in dieser Richtung ganz ins Fenster, bleibt es zentriert.
        self.cx = self.w / 2 if 2 * half_w >= self.w else min(max(self.cx, half_w), self.w - half_w)
        self.cy = self.h / 2 if 2 * half_h >= self.h else min(max(self.cy, half_h), self.h - half_h)

    def zoom_at(self, x: float, y: float, factor: float) -> None:
        """Zoomt so, dass der Bildpunkt unter dem Mauszeiger (x, y) dort bleibt."""
        px, py = self.to_image(x, y)
        self.zoom = min(self.MAX_ZOOM, max(1.0, self.zoom * factor))
        self.cx = px - (x - self.size[0] / 2) / self.scale
        self.cy = py - (y - self.size[1] / 2) / self.scale
        self._clamp()

    def render(self, image: np.ndarray) -> np.ndarray:
        key = (self.zoom, self.cx, self.cy, id(image))
        if self._cache is None or self._cache[0] != key:
            interp = cv.INTER_AREA if self.scale < 1 else cv.INTER_LINEAR
            view = cv.warpAffine(image, self.matrix[:2], self.size, flags=interp)
            self._cache = (key, view)
        return self._cache[1].copy()


class Annotator:
    def __init__(self, folder: Path, detector: Detector | None = None):
        self.folder = folder
        self.detector = detector
        self.images = list_images(folder)
        if not self.images:
            raise FileNotFoundError(f"Keine Bilder gefunden in {image_folder(folder)}")
        self.data = load_annotations(folder)
        self.positions = positions_for(folder, self.images)
        # beim Aufnehmen eingegebene Punktzahlen (nur als Hilfe beim Annotieren)
        self.typed = {row["bild"]: row.get("anzeige_board", "") or "" for row in read_meta(folder)}
        self.position_refs: dict[int, dict[str, tuple[float, float]]] = {}
        for p in self.images:  # bereits annotierte Positionen übernehmen
            entry = self.data["bilder"].get(p.name)
            if entry and entry.get("punkte"):
                self.position_refs[self.positions[p.name]] = {k: tuple(v) for k, v in entry["punkte"].items()}
        self.mouse = None
        self.click = None
        self.right_click = False
        self.wheel = 0

    def _on_mouse(self, event, x, y, flags, param):
        if event in (cv.EVENT_MOUSEWHEEL, cv.EVENT_MOUSEHWHEEL):
            # Unter Windows liefert OpenCV beim Mausrad Bildschirm- statt Fensterkoordinaten.
            # Deshalb gilt hier die letzte Position aus einer normalen Mausbewegung.
            self.wheel += 1 if cv.getMouseWheelDelta(flags) > 0 else -1
            return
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
        clicker = RefClicker()

        zv = ZoomView(image.shape[1], image.shape[0])
        self.click, self.right_click, self.wheel = None, False, 0
        while True:
            view = zv.render(image)
            to_view = zv.matrix

            def vp(p):
                u, v = apply_homography(to_view, [p])[0]
                return int(round(u)), int(round(v))

            if clicking:
                for name, p in clicker.clicks.items():
                    cv.circle(view, vp(p), 6, (80, 220, 80), 2, cv.LINE_AA)
                target = clicker.target
                hint = ("genau wo Rot/Gruen aufhoert und Schwarz beginnt, auf der Trennlinie (lieber zu weit innen)"
                        if target != "bull" else "genau in die Mitte des roten Punkts")
                lines = [f"Bild {index + 1}/{len(self.images)} ({path.name}), Kameraposition {pos}   "
                         f"Punkt {len(clicker.clicks) + 1} von {RefClicker.NEEDED}",
                         f"Klicke {target}: {CLICK_HINTS[target]}", hint,
                         "x: Punkt nicht sichtbar, ueberspringen   Rechtsklick: zuruecknehmen",
                         "z oder +: Zoom hinein   -: heraus   0: ganzes Bild   q: beenden"]
                if warning:
                    lines.append(warning)
                mini = _mini_board(target)
                view[view.shape[0] - mini.shape[0] - 10:view.shape[0] - 10, 10:10 + mini.shape[1]] = mini
            else:
                homography = estimate_homography(refs, ransac_threshold=1.0)
                if homography is None:  # aus diesen Punkten lässt sich keine Scheibe berechnen
                    refs, clicking, clicker = None, True, RefClicker()
                    continue
                draw_grid(view, to_view @ homography.board_to_image, STANDARD_RINGS, color=(0, 230, 255))
                if tip is not None:
                    cv.drawMarker(view, vp(tip), (255, 0, 255), cv.MARKER_CROSS, 24, 2, cv.LINE_AA)
                status = "Spitze: " + ("gesetzt" if tip else "fehlt (Klick setzen oder n fuer kein Dart)")
                lines = [f"Bild {index + 1}/{len(self.images)} ({path.name}), Kameraposition {pos}   {status}",
                         "Enter: speichern   Klick: Spitze setzen   n: kein Dart   r: Scheibe neu anklicken",
                         "z oder +: Zoom hinein   -: heraus   0: ganzes Bild   s: ueberspringen   b: zurueck   q: beenden"]
                lines += self._typed_hint(path.name, homography, tip, view, vp)
                if warning:
                    lines.append(warning)
            text_box(view, lines)
            self._draw_magnifier(view, image, zv)
            cv.imshow(WINDOW, view)

            key = wait_key(20)
            if key in (ord("q"), KEY_ESC) or window_closed(WINDOW):
                return None
            # Zoom: Mausrad oder Tasten + / z (hinein) und - (heraus), an der Mausposition
            if key in (ord("+"), ord("z")):
                self.wheel += 1
            elif key == ord("-"):
                self.wheel -= 1
            if self.wheel:
                mx, my = self.mouse if self.mouse is not None else (zv.size[0] / 2, zv.size[1] / 2)
                zv.zoom_at(mx, my, 2.0 if self.wheel > 0 else 0.5)
                self.wheel = 0
            if key == ord("0"):
                zv.reset()
            if self.right_click:
                self.right_click = False
                if clicking:
                    clicker.undo()
            if clicking and key == ord("x"):
                clicker.skip()
            if self.click is not None:
                x, y = zv.to_image(*self.click)
                self.click = None
                if clicking:
                    clicker.click((x, y))
                else:
                    tip = (x, y)
            if clicking and clicker.done:
                refs = all_reference_points(clicker.clicks)
                clicking = refs is None
                clicker = RefClicker()
                if refs is not None:
                    self.position_refs[pos] = refs
                    warning = ""
                else:
                    warning = "Diese Punkte ergeben keine Scheibe. Bitte neu anklicken."
            elif clicking and clicker.exhausted:
                clicker = RefClicker()
                warning = "Es braucht 4 sichtbare Punkte. Bitte neu anfangen."
            if clicking:
                continue
            if key == ord("r"):
                clicking, clicker = True, RefClicker()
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

    def _typed_hint(self, name: str, homography, tip, view: np.ndarray, vp) -> list[str]:
        """Hilfe beim Annotieren: die beim Aufnehmen eingegebene Punktzahl, die dazu
        passenden Felder und ob der Klick in einem dieser Felder liegt. Nur eine
        Hilfe für mich, die Messung der Kamera verwendet diese Zahlen nie."""
        typed = self.typed.get(name, "").strip()
        if not typed.isdigit():
            return []
        score = int(typed)
        lines = [f"Eingegebene Punkte: {score}  ->  moegliche Felder: {', '.join(fields_for_score(score)) or '-'}"]
        if tip is not None:
            x, y = apply_homography(homography.image_to_board, [tip])[0]
            hit = score_field(x, y, STANDARD_RINGS)
            match = hit.score == score
            lines.append(f"Dein Klick liegt in {hit.name} ({hit.score} Punkte)  ->  "
                         + ("passt zur Eingabe" if match else "passt NICHT zur Eingabe, Spitze pruefen"))
            cv.circle(view, vp(tip), 14, (80, 220, 80) if match else (60, 60, 255), 2, cv.LINE_AA)
        return lines

    def _draw_magnifier(self, view: np.ndarray, image: np.ndarray, zv: ZoomView,
                        radius: int = 40, zoom: int = 5) -> None:
        """Lupe: vergrösserter Ausschnitt um den Mauszeiger, oben rechts im Fenster."""
        if self.mouse is None:
            return
        cx, cy = zv.to_image(*self.mouse)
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
                  size: int = 800, extra_train: list[Path] | None = None,
                  extra_val: list[Path] | None = None, max_repeat: int = 10) -> dict[str, int]:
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
        # deshalb mehrfach aufgeführt, sodass sie etwa 30 % des Trainings ausmachen (höchstens max_repeat-fach).
        own = sorted(str(p.resolve()) for p in (target / "images" / "train").iterdir())
        n_extra = sum(1 for d in extra_train for _ in d.iterdir())
        repeat = int(min(max_repeat, max(1, round(0.3 * n_extra / (0.7 * max(1, len(own)))))))
        (target / "train_eigene.txt").write_text("\n".join(own * repeat) + "\n", encoding="utf-8")
        data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        data["train"] = [str((target / "train_eigene.txt").resolve())] + [str(p.resolve()) for p in extra_train]
        if extra_val:
            # Validierung zusätzlich mit fremden Bildern, z. B. wenn es nur wenige eigene gibt
            own_val = ["images/val"] if counts["val"] else []
            data["val"] = own_val + [str(p.resolve()) for p in extra_val]
        yaml_path.write_text("# Erzeugt von dartvision (Befehl datensatz --eigene)\n"
                             + yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
        counts["wiederholung"] = repeat
    return counts
