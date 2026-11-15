"""Anschluss an den Kamerateil (Paket dartvision).

Das ist die einzige Datei der Steuerung, die dartvision benutzt. Zieht der
Kamerateil in einen anderen Ordner um, muss nur hier etwas angepasst werden.

- `Camera`: echte Webcam. Die Messung läuft genau wie beim Befehl `messen`
  des Kamerateils: KI-Erkennung, Homographie, Feinanpassung, Farbprüfung. Pro
  Wurf entstehen im Sitzungsordner unter `kamera/` die CSV-Datei des
  Kamerateils, ein Kontrollbild und das Originalbild.
- `SimulatedCamera`: gezeichnete Scheibe und simulierte Würfe, für Tests und
  Vorführungen ohne Maschine.

Beide kennen die Lage der Scheibe im Bild (Homographie). Damit kann das
Fenster Punkte der Scheibe ins Kamerabild zeichnen (Projektion des erwarteten
Treffers) und einen Mausklick ins Bild in einen Punkt auf der Scheibe
umrechnen (Ziel wählen).
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field as dc_field
from pathlib import Path

import numpy as np

from .config import AimSettings, CameraSettings


class CameraError(RuntimeError):
    pass


@dataclass
class ShotResult:
    """Ergebnis der Messung nach einem Wurf."""
    ok: bool
    message: str
    x_mm: float | None = None        # Treffer, Bullmitte = 0, x nach rechts, y nach oben
    y_mm: float | None = None
    field: str | None = None         # z. B. "T20"
    warnings: list[str] = dc_field(default_factory=list)
    control_image: Path | None = None
    raw_image: Path | None = None
    field_confidence: float | None = None          # Wahrscheinlichkeit, dass das Feld stimmt (0 bis 1)
    field_probabilities: list = dc_field(default_factory=list)   # z. B. [("T20", 0.62), ("S20", 0.38)]
    camera_shift_mm: float | None = None           # Verschiebung des Rasters seit dem ersten Wurf


@dataclass
class Diagnosis:
    """Was die KI bei der letzten Messung gesehen hat, für die Diagnose-Ansicht im Fenster.

    Koordinaten normiert (Bullmitte 0, Doppelring-Aussenkante 1, y nach oben).
    """
    top_image: np.ndarray | None                 # entzerrte Scheibe von vorne (quadratisch)
    extent: float = 1.3                          # das Bild zeigt -extent … +extent
    rings: list[float] = dc_field(default_factory=list)          # Ringgrenzen (normiert)
    segment_inner: float = 0.092                 # Single-Bull: dort beginnen die Segmentlinien
    refs: list[tuple] = dc_field(default_factory=list)           # (Name, x, y, Sicherheit, Status)
    tips: list[tuple] = dc_field(default_factory=list)           # (x, y, Sicherheit, gewählt)
    field_probabilities: list = dc_field(default_factory=list)   # [("T20", 0.62), ...]
    rms_mm: float | None = None                  # Restfehler der Referenzpunkte
    camera_shift_mm: float | None = None
    message: str = ""


DIAG_SIZE, DIAG_EXTENT = 480, 1.3
BLUR_WAIT_SECONDS = 0.3        # so lange vor einer neuen Messung warten, wenn das Bild unscharf ist
SHARPNESS_MIN = 150            # wie im Kamerateil: darunter gilt das Bild als unscharf


def _blurry(m) -> bool:
    sharpness = getattr(m, "sharpness", None)
    return sharpness is not None and sharpness < SHARPNESS_MIN


def _quality(m) -> int:
    """Rangfolge der Messversuche: gemessen und scharf > gemessen > nichts."""
    return (2 if m.ok else 0) + (1 if m.ok and not _blurry(m) else 0)


def _diagnosis_from(image: np.ndarray, m, config, camera_shift_mm: float | None = None) -> Diagnosis:
    """Diagnose aus einer Messung des Kamerateils (Bild, Erkennung, Homographie).

    Die Diagnose ist nur Anzeige: Geht hier etwas schief (z. B. weil der
    Kamerateil etwas umbenannt hat), fehlt nur das Bild, die Messung läuft weiter.
    """
    try:
        return _build_diagnosis(image, m, config, camera_shift_mm)
    except Exception as e:  # noqa: BLE001
        return Diagnosis(None, message=f"Diagnose nicht möglich ({type(e).__name__}: {e})")


def _build_diagnosis(image: np.ndarray, m, config, camera_shift_mm: float | None) -> Diagnosis:
    import cv2 as cv
    from dartvision.geometry import REFERENCE_POINTS, apply_homography

    rings = list(config.rings.boundaries())
    probs = list(getattr(m, "field_probabilities", []))
    if m.homography is None:
        return Diagnosis(None, rings=rings, message=f"Scheibe nicht erkannt: {m.message}")
    c = (DIAG_SIZE - 1) / 2
    s = c / DIAG_EXTENT
    to_top = np.array([[s, 0, c], [0, -s, c], [0, 0, 1]], dtype=float)
    image_to_board = m.homography.image_to_board
    top = cv.warpPerspective(image, to_top @ image_to_board, (DIAG_SIZE, DIAG_SIZE))
    best = {}
    for kp in m.detection.keypoints:
        if kp.name in REFERENCE_POINTS and (kp.name not in best or kp.confidence > best[kp.name].confidence):
            best[kp.name] = kp
    refs = []
    for name, kp in best.items():
        bx, by = apply_homography(image_to_board, [(kp.x, kp.y)])[0]
        if name in m.homography.outliers:
            status = "verworfen"
        elif name in m.homography.inliers:
            status = "verwendet"
        else:
            status = "unsicher"
        refs.append((name, float(bx), float(by), float(kp.confidence), status))
    tips = []
    for i, kp in enumerate(m.detection.tips(0.0)[:4]):
        bx, by = apply_homography(image_to_board, [(kp.x, kp.y)])[0]
        tips.append((float(bx), float(by), float(kp.confidence), bool(m.ok and i == 0)))
    return Diagnosis(top, DIAG_EXTENT, rings, config.rings.bull_outer, refs, tips, probs,
                     m.homography.rms_error * config.radius_mm, camera_shift_mm, m.message)


def save_image(path: Path, image: np.ndarray) -> None:
    """Bild speichern (über den Kamerateil, der auch Umlaute im Pfad verträgt)."""
    from dartvision.images import write_image

    write_image(path, image)


class _BoardView:
    """Umrechnung zwischen Scheibe (mm) und Bild (Pixel) über die Homographie."""

    radius_mm: float
    board_to_image: np.ndarray | None = None
    _rings = None

    def image_points(self, points_mm) -> np.ndarray | None:
        """Punkte auf der Scheibe (mm) -> Pixel im Kamerabild. None, solange die Scheibe unbekannt ist."""
        from dartvision.geometry import apply_homography

        h = self.board_to_image
        if h is None:
            return None
        return apply_homography(h, np.asarray(points_mm, dtype=float).reshape(-1, 2) / self.radius_mm)

    def board_point(self, x_px: float, y_px: float) -> tuple[float, float] | None:
        """Pixel im Kamerabild -> Punkt auf der Scheibe (mm)."""
        from dartvision.geometry import apply_homography

        h = self.board_to_image
        if h is None:
            return None
        x, y = apply_homography(np.linalg.inv(h), [(x_px, y_px)])[0]
        return float(x * self.radius_mm), float(y * self.radius_mm)

    def field_name(self, x_mm: float, y_mm: float) -> str:
        from dartvision.geometry import score_field

        return score_field(x_mm / self.radius_mm, y_mm / self.radius_mm, self._rings).name


class Camera(_BoardView):
    """Webcam und KI-Messung des Kamerateils."""

    def __init__(self, settings: CameraSettings, session_dir: Path | None):
        from dartvision.camera import create_source
        from dartvision.config import PROJECT_ROOT, load_config
        from dartvision.session import Session

        extra = PROJECT_ROOT / settings.config if settings.config else None
        if extra is not None and not extra.exists():
            raise CameraError(f"Konfiguration des Kamerateils nicht gefunden: {extra}")
        config = load_config(extra)
        if settings.model_dir is not None:
            model = {"path": str(settings.model_dir / config.model.path.name)}
            if config.model.template is not None:
                model["template"] = str(settings.model_dir / config.model.template.name)
            config = load_config(extra, {"model": model})
        if not config.model.path.exists():
            raise CameraError(f"KI-Modell nicht gefunden: {config.model.path}\n"
                              "In Steuerung/pc/lokal.yaml camera.model_dir auf den Ordner mit den "
                              "Modellen setzen.")
        self.config = config
        self.radius_mm = config.radius_mm
        self._rings = config.rings
        try:
            self.source = create_source(config)
        except RuntimeError as e:
            raise CameraError(f"{e} Ist die Webcam angeschlossen und nicht in einem anderen "
                              "Programm offen?") from e
        self.session = Session(config, directory=session_dir / "kamera") if session_dir else None
        self._detector = None
        self._lock = threading.Lock()          # das KI-Modell immer nur von einem Thread benutzen
        self._refreshing = False
        self.last_frame = None
        self.diagnosis: Diagnosis | None = None   # für die Diagnose-Ansicht im Fenster
        self._shot_diagnosis = False               # ab dem ersten Wurf zeigt sie den letzten Wurf

    def load_model(self) -> None:
        """Lädt das KI-Modell (dauert beim ersten Mal einige Sekunden)."""
        if self._detector is None:
            from dartvision.detect_dl import OnnxDetector
            self._detector = OnnxDetector.from_config(self.config)

    def read(self) -> np.ndarray | None:
        """Nächstes Kamerabild (BGR), merkt es sich für die Messung."""
        frame = self.source.read()
        if frame is not None:
            self.last_frame = frame
        return None if frame is None else frame.image

    def _measure(self, frame, known_tips_mm=None):
        from dartvision.measure import measure

        self.load_model()
        known = [(x / self.radius_mm, y / self.radius_mm) for x, y in known_tips_mm or []]
        with self._lock:
            m = measure(frame, self._detector, self.config, known_tips=known or None)
        if m.homography is not None:
            self.board_to_image = m.homography.board_to_image
        if not self._shot_diagnosis:                 # vor dem ersten Wurf: zeigen, was die Kamera sieht
            self.diagnosis = _diagnosis_from(frame.image, m, self.config)
        return m

    def refresh_board_async(self) -> None:
        """Lage der Scheibe im Hintergrund neu bestimmen (dauert auf dem Prozessor ca. 1 s)."""
        if self._refreshing or self.last_frame is None:
            return
        self._refreshing = True
        frame = self.last_frame

        def work() -> None:
            try:
                self._measure(frame)
            finally:
                self._refreshing = False

        threading.Thread(target=work, daemon=True).start()

    def dart_in_board(self) -> bool | None:
        """Steckt im letzten Bild ein Dart? None, wenn die Scheibe nicht erkannt wird."""
        if self.last_frame is None:
            return None
        m = self._measure(self.last_frame)
        if m.ok:
            return True
        return None if m.homography is None else False

    def measure_shot(self, retries: int = 2, known_tips_mm=None) -> ShotResult:
        """Misst den Treffer und speichert Kontroll- und Originalbild.

        Findet die KI keine Spitze oder ist das Bild unscharf (die Kamera
        wackelt noch vom Schuss), wartet sie kurz und misst bis zu `retries`
        Mal mit einem frischen Bild nach. Von mehreren Versuchen gilt der
        beste (gemessen und scharf vor gemessen und unscharf).

        known_tips_mm: Treffer von Darts, die noch in der Scheibe stecken
        (mm). Deren Spitzen übergeht die KI, damit kein alter Dart gemessen wird.
        """
        from dartvision.images import write_image
        from dartvision.overlay import control_image

        frame = self.last_frame
        if frame is None:
            return ShotResult(False, "Kein Kamerabild.")
        m = self._measure(frame, known_tips_mm)
        best, attempts = (m, frame), 1
        while (not m.ok or _blurry(m)) and attempts <= retries:
            time.sleep(BLUR_WAIT_SECONDS)      # Vibration abklingen lassen
            fresh = None
            for _ in range(3):                 # alte Bilder aus dem Puffer der Webcam überspringen
                fresh = self.source.read() or fresh
            if fresh is None:
                break
            frame = self.last_frame = fresh
            m = self._measure(frame, known_tips_mm)
            attempts += 1
            if _quality(m) > _quality(best[0]):
                best = (m, frame)
        m, frame = best
        rec = None
        if self.session is not None:
            history = [t.position for t in self.session.throws if t.ok]
            # Session.add prüft auch, ob die Kamera verrutscht ist, und hängt die Warnung an m.warnings.
            # Deshalb die Warnungen erst danach übernehmen.
            rec = self.session.add(m, frame.timestamp)
        result = ShotResult(m.ok, m.message, warnings=list(m.warnings))
        if attempts > 1:
            result.warnings.append(f"Messung nach {attempts} Bildern" + ("" if m.ok else ", ohne Erfolg"))
        if m.ok:
            result.x_mm = m.tip_board[0] * self.radius_mm
            result.y_mm = m.tip_board[1] * self.radius_mm
            result.field = m.field.name
            result.field_confidence = getattr(m, "field_confidence", None)
            result.field_probabilities = list(getattr(m, "field_probabilities", []))
        if rec is not None:
            result.camera_shift_mm = getattr(rec, "camera_shift_mm", None)
        self.diagnosis = _diagnosis_from(frame.image, m, self.config, result.camera_shift_mm)
        self._shot_diagnosis = True
        if rec is not None:
            reference = self.session.reference.position if self.session.reference else None
            image = control_image(frame.image, rec, self.config, reference, history)
            result.control_image = self.session.directory / rec.image
            result.raw_image = self.session.directory / "roh" / f"wurf_{rec.number:03d}.jpg"
            write_image(result.control_image, image)
            write_image(result.raw_image, frame.image)
        return result

    def camera_moved(self) -> None:
        """Nach bewusstem Umstellen der Kamera: Raster-Wächter neu starten, Scheibe neu suchen."""
        if self.session is not None and hasattr(self.session, "raster_watch"):
            self.session.raster_watch.reset()
        self.refresh_board_async()

    def device_text(self) -> str:
        """Worauf die KI rechnet (vom Kamerateil gemeldet), für die Anzeige."""
        return getattr(self._detector, "label", "") or ""

    def close(self) -> None:
        self.source.close()


class SimulatedCamera(_BoardView):
    """Simulierte Würfe auf einer gezeichneten Scheibe, ohne Maschine und ohne Webcam.

    Die «wahre» Maschine der Simulation ist absichtlich anders als die
    Physik-Schätzung der Steuerung: Pan dreht andersherum als angenommen,
    1 Grad bewirkt etwas weniger bzw. mehr als gerechnet, die Achsen sind
    leicht gekoppelt, Tilt ist leicht gekrümmt, und der erste Schuss landet
    einige cm neben dem Bull. So sieht man, wie die Steuerung das lernt.
    Treffer kommen aus der wahren Lage der Achsen im Simulator (inklusive
    verlorener Schritte).
    """

    WIDTH, HEIGHT = 1280, 720          # Querformat wie die Webcam
    SIZE, EXTENT, LEFT = 720, 1.3, 280   # Scheibe in der Mitte

    def __init__(self, simulator, aiming: AimSettings, session_dir: Path | None = None,
                 scatter_mm: float = 12.0, miss_probability: float = 0.1, seed: int | None = None):
        from dartvision.config import load_config
        from dartvision.synthetic import render_board_texture

        from .physics import bull_guess

        config = load_config()
        self.radius_mm = config.radius_mm
        self._rings = config.rings
        board, _ = render_board_texture(config.rings, self.SIZE, self.EXTENT)
        self._texture = np.full((self.HEIGHT, self.WIDTH, 3), 70, np.uint8)
        self._texture[:, self.LEFT:self.LEFT + self.SIZE] = board
        c = (self.SIZE - 1) / 2
        s = c / self.EXTENT
        self.board_to_image = np.array([[s, 0, c + self.LEFT], [0, -s, c], [0, 0, 1]], dtype=float)
        self.sim = simulator
        guess = bull_guess(aiming.distance_m, aiming.bull_height_m, aiming.speed_m_s,
                           aiming.pan_center_degrees, aiming.tilt_level_degrees, aiming.tilt_kick_degrees,
                           aiming.tip_rise_m_per_degree, aiming.tip_reference_tilt_degrees)
        self.true_start = np.array([guess.pan_degrees, guess.tilt_degrees])
        self.true_a = np.array([[-aiming.pan_sign * 0.95 * guess.side_mm_per_degree, 1.5],
                                [2.0, 1.08 * guess.height_mm_per_degree]])
        self.true_c = np.array([25.0, 55.0])
        self.tilt_curvature = 0.6           # mm pro Grad², Hebel nicht ganz linear
        self.scatter = scatter_mm
        self.miss_probability = miss_probability
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        self.darts: list[tuple[float, float]] = []
        self.session_dir = session_dir
        self.last_frame = None
        self.diagnosis = self._make_diagnosis()

    def _make_diagnosis(self) -> Diagnosis:
        """Diagnose wie bei der echten Kamera, aus der gezeichneten Scheibe (alle Sicherheiten 1.00)."""
        import cv2 as cv
        from dartvision.geometry import REFERENCE_POINTS

        c = (DIAG_SIZE - 1) / 2
        s = c / DIAG_EXTENT
        to_top = np.array([[s, 0, c], [0, -s, c], [0, 0, 1]], dtype=float)
        top = cv.warpPerspective(self.read(), to_top @ np.linalg.inv(self.board_to_image), (DIAG_SIZE, DIAG_SIZE))
        refs = [(name, x, y, 1.0, "verwendet") for name, (x, y) in REFERENCE_POINTS.items()]
        tips, probs = [], []
        if self.darts:
            x, y = self.darts[-1]
            tips = [(x / self.radius_mm, y / self.radius_mm, 1.0, True)]
            probs = [(self.field_name(x, y), 1.0)]
        return Diagnosis(top, DIAG_EXTENT, list(self._rings.boundaries()), self._rings.bull_outer, refs, tips,
                         probs, 0.0, None, "Simulation")

    def true_mean_hit(self, pan: float, tilt: float) -> np.ndarray:
        d = np.array([pan, tilt]) - self.true_start
        return self.true_a @ d + self.true_c + np.array([0.0, self.tilt_curvature * d[1] ** 2])

    def _physical_angles(self) -> tuple[float, float]:
        pan, tilt = self.sim.axes["Pan"], self.sim.axes["Tilt"]
        return pan.spec.to_degrees(pan.physical), tilt.spec.to_degrees(tilt.physical)

    def read(self) -> np.ndarray:
        import cv2 as cv

        img = self._texture.copy()
        if self.darts:                       # wie in Wirklichkeit steckt immer nur der letzte Dart
            x, y = self.image_points(self.darts[-1:])[0]
            cv.circle(img, (round(x), round(y)), 6, (245, 245, 245), -1, cv.LINE_AA)
            cv.circle(img, (round(x), round(y)), 6, (40, 40, 40), 1, cv.LINE_AA)
        return img

    def load_model(self) -> None:
        pass

    def refresh_board_async(self) -> None:
        pass

    def dart_in_board(self) -> bool:
        return False                         # in der Simulation ist der Dart immer gezogen

    def camera_moved(self) -> None:
        pass

    def device_text(self) -> str:
        return "Simulation (keine KI)"

    def measure_shot(self, known_tips_mm=None) -> ShotResult:
        from dartvision.images import write_image

        if self.rng.random() < self.miss_probability:
            return ShotResult(False, "Scheibe erkannt, aber keine Dartspitze gefunden. (simuliert)")
        hit = self.true_mean_hit(*self._physical_angles()) + self.rng.normal(0, self.scatter, 2)
        x, y = float(hit[0]), float(hit[1])
        if np.hypot(x, y) > 1.25 * self.radius_mm:
            return ShotResult(False, "Dart nicht auf der Scheibe. (simuliert)")
        self.darts.append((x, y))
        self.diagnosis = self._make_diagnosis()
        result = ShotResult(True, f"Treffer {self.field_name(x, y)} (simuliert)", x, y, self.field_name(x, y),
                            field_confidence=1.0, field_probabilities=[(self.field_name(x, y), 1.0)])
        if self.session_dir is not None:
            result.control_image = self.session_dir / "kamera" / "bilder" / f"wurf_{len(self.darts):03d}.jpg"
            write_image(result.control_image, self.read())
        return result

    def close(self) -> None:
        pass
