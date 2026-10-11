"""Anschluss an den Kamerateil (Paket dartvision).

Das ist die einzige Datei der Steuerung, die dartvision benutzt. Zieht der
Kamerateil in einen anderen Ordner um, muss nur hier etwas angepasst werden.

Die Kamera-Messung läuft genau wie beim Befehl `messen` des Kamerateils:
KI-Erkennung, Homographie, Feinanpassung, Farbprüfung. Pro Wurf entstehen
im Sitzungsordner unter `kamera/` die CSV-Datei des Kamerateils, ein
Kontrollbild (Raster über dem Kamerabild und Draufsicht) und das
Originalbild.
"""

from __future__ import annotations

from dataclasses import dataclass, field as dc_field
from pathlib import Path

import numpy as np

from .config import CameraSettings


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


class Camera:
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
        self.target_name = config.target_name
        self.target_mm = (config.target[0] * config.radius_mm, config.target[1] * config.radius_mm)
        try:
            self.source = create_source(config)
        except RuntimeError as e:
            raise CameraError(f"{e} Ist die Webcam angeschlossen und nicht in einem anderen "
                              "Programm offen?") from e
        self.session = Session(config, directory=session_dir / "kamera") if session_dir else None
        self._detector = None
        self.last_frame = None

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

    def dart_in_board(self) -> bool | None:
        """Steckt im letzten Bild ein Dart? None, wenn die Scheibe nicht erkannt wird."""
        from dartvision.measure import measure

        if self.last_frame is None:
            return None
        self.load_model()
        m = measure(self.last_frame, self._detector, self.config)
        if m.ok:
            return True
        return None if m.homography is None else False

    def measure_shot(self) -> ShotResult:
        """Misst den Treffer im letzten Bild und speichert Kontroll- und Originalbild."""
        from dartvision.images import write_image
        from dartvision.measure import measure
        from dartvision.overlay import control_image

        frame = self.last_frame
        if frame is None:
            return ShotResult(False, "Kein Kamerabild.")
        self.load_model()
        m = measure(frame, self._detector, self.config)
        result = ShotResult(m.ok, m.message, warnings=list(m.warnings))
        if m.ok:
            result.x_mm = m.tip_board[0] * self.radius_mm
            result.y_mm = m.tip_board[1] * self.radius_mm
            result.field = m.field.name
        if self.session is not None:
            history = [t.position for t in self.session.throws if t.ok]
            rec = self.session.add(m, frame.timestamp)
            reference = self.session.reference.position if self.session.reference else None
            image = control_image(frame.image, rec, self.config, reference, history)
            result.control_image = self.session.directory / rec.image
            result.raw_image = self.session.directory / "roh" / f"wurf_{rec.number:03d}.jpg"
            write_image(result.control_image, image)
            write_image(result.raw_image, frame.image)
        return result

    def close(self) -> None:
        self.source.close()
