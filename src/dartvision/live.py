"""Messen mit dem KI-Modell: aus einem Bildordner oder live von der Webcam.

Bildordner: Jedes Bild wird ausgewertet, das Kontrollbild erscheint im
Fenster. Eine beliebige Taste zeigt das nächste Bild, q beendet.

Webcam: Das Live-Bild erscheint im Fenster. Nach einem Wurf, wenn der Dart
ruhig steckt, die Leertaste drücken. Das aktuelle Bild wird ausgewertet. Mit
--anzeige fragt das Programm danach die Punktzahl der Board-Anzeige ab.

Beides schreibt eine Sitzung (CSV-Datei und Kontrollbilder) in den Ordner
sitzungen.
"""

from __future__ import annotations

import cv2 as cv

from .camera import FolderSource, Frame, FrameSource
from .config import Config
from .detector import Detector
from .images import write_image
from .measure import measure
from .overlay import control_image, draw_camera_view
from .session import Session, ThrowRecord
from .ui import KEY_ESC, fit, read_number, text_box, wait_key, window_closed

WINDOW = "Dartvision messen"


def _print_record(rec: ThrowRecord, config: Config) -> None:
    m = rec.measurement
    r = config.radius_mm
    if rec.ok:
        x, y = rec.position
        dx, dy = rec.to_target
        print(f"Wurf {rec.number:>3}: {m.field.name:<5} x = {x * r:+7.1f} mm, y = {y * r:+7.1f} mm, "
              f"Abweichung zum Ziel dx = {dx * r:+7.1f} mm, dy = {dy * r:+7.1f} mm")
    else:
        print(f"Wurf {rec.number:>3}: {m.message}")
    for w in m.warnings:
        print(f"          Hinweis: {w}")


def _evaluate(frame: Frame, detector: Detector, config: Config, session: Session,
              ask_display: bool, show: bool):
    m = measure(frame, detector, config)
    display = None
    if ask_display and show:
        preview, _ = fit(draw_camera_view(frame.image, m, config.rings))
        label = m.field.name if m.ok else "nicht erkannt"
        display = read_number(WINDOW, preview, f"Erkannt: {label}. Punktzahl der Board-Anzeige?")
    rec = session.add(m, frame.timestamp, board_display=display)
    history = [t.position for t in session.throws[:-1] if t.ok]
    reference = session.reference.position if session.reference else None
    image = control_image(frame.image, rec, config, reference, history)
    write_image(session.directory / rec.image, image)
    write_image(session.directory / "kamera" / f"wurf_{rec.number:03d}.jpg", frame.image)  # Originalbild
    _print_record(rec, config)
    if rec.display_matches is False:
        print(f"          Board-Anzeige {display} passt nicht zum erkannten Feld "
              f"(Abstand zur Feldgrenze {rec.measurement.boundary_distance * config.radius_mm:.1f} mm)")
    return image


def run_folder(source: FolderSource, detector: Detector, config: Config, session: Session,
               show: bool = True, ask_display: bool = False) -> None:
    for frame in source:
        image = _evaluate(frame, detector, config, session, ask_display, show)
        if show:
            view, _ = fit(image)
            cv.imshow(WINDOW, view)
            if wait_key(0) in (ord("q"), KEY_ESC) or window_closed(WINDOW):
                break
    if show:
        cv.destroyAllWindows()


def run_webcam(source: FrameSource, detector: Detector, config: Config, session: Session,
               ask_display: bool = False) -> None:
    help_lines = ["Leertaste: Wurf auswerten   q: beenden"]
    while True:
        frame = source.read()
        if frame is None:
            print("Kein Bild von der Webcam.")
            break
        view, _ = fit(frame.image)
        text_box(view, help_lines + [f"Wuerfe in dieser Sitzung: {len(session.throws)}"])
        cv.imshow(WINDOW, view)
        key = wait_key(1)
        if key in (ord("q"), KEY_ESC) or window_closed(WINDOW):
            break
        if key == ord(" "):
            image = _evaluate(frame, detector, config, session, ask_display, True)
            result, _ = fit(image)
            text_box(result, ["Beliebige Taste: weiter"], origin=(10, result.shape[0] - 45))
            cv.imshow(WINDOW, result)
            if wait_key(0) in (ord("q"), KEY_ESC):
                break
    cv.destroyAllWindows()
