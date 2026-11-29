"""Messen mit dem KI-Modell: aus einem Bildordner oder live von der Webcam.

Bildordner: Jedes Bild wird ausgewertet, das Kontrollbild erscheint im
Fenster. Eine beliebige Taste zeigt das nächste Bild, q beendet.

Webcam: Das Live-Bild erscheint im Fenster. Nach einem Wurf, wenn der Dart
ruhig steckt, die Leertaste drücken. Das aktuelle Bild wird ausgewertet. Mit
--anzeige fragt das Programm danach die selbst abgelesene Punktzahl ab (das LCD
wird nie verwendet).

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
        display = read_number(WINDOW, preview, f"Erkannt: {label}. Getroffene Punktzahl (selbst abgelesen)?")
    rec = session.add(m, frame.timestamp, board_display=display)
    history = [t.position for t in session.throws[:-1] if t.ok]
    reference = session.reference.position if session.reference else None
    image = control_image(frame.image, rec, config, reference, history)
    write_image(session.directory / rec.image, image)
    write_image(session.directory / "kamera" / f"wurf_{rec.number:03d}.jpg", frame.image)  # Originalbild
    _print_record(rec, config)
    if rec.display_matches is False:
        print(f"          Abgelesene Punktzahl {display} passt nicht zum erkannten Feld "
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


MIN_BOARD_FRACTION = 0.30  # Doppelring mindestens 30 % der Bildhöhe (siehe So-funktioniert-die-KI.md)


def board_fraction(board_to_image, image_height: int) -> float:
    """Grösster Durchmesser des Doppelrings im Bild relativ zur Bildhöhe."""
    import numpy as np

    from .geometry import apply_homography
    a = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    pts = apply_homography(board_to_image, np.column_stack([np.cos(a), np.sin(a)]))
    return float((pts.max(axis=0) - pts.min(axis=0)).max() / image_height)


def sharpness(image, board_to_image=None) -> float:
    """Schärfemass: Varianz des Laplace-Filters (Kantenstärke) im Bereich der Scheibe.

    Je schärfer das Bild, desto stärker die Kanten und desto grösser der Wert.
    Ohne erkannte Scheibe wird die Bildmitte verwendet. Der Wert ist nur zum
    Vergleichen bei gleicher Kameraposition geeignet, nicht als absolute Grösse.
    """
    import numpy as np

    from .geometry import apply_homography
    h, w = image.shape[:2]
    if board_to_image is not None:
        a = np.linspace(0, 2 * np.pi, 36, endpoint=False)
        pts = apply_homography(board_to_image, np.column_stack([np.cos(a), np.sin(a)]))
        x0, y0 = np.clip(pts.min(axis=0).astype(int), 0, [w - 1, h - 1])
        x1, y1 = np.clip(pts.max(axis=0).astype(int), 1, [w, h])
    else:
        x0, y0, x1, y1 = w // 4, h // 4, 3 * w // 4, 3 * h // 4
    roi = cv.cvtColor(image[y0:y1, x0:x1], cv.COLOR_BGR2GRAY)
    if roi.size == 0:
        return 0.0
    return float(cv.Laplacian(roi, cv.CV_64F).var())


def run_camera_check(source, detector: Detector, config: Config, interval_s: float = 0.4) -> str | None:
    """Live-Bild mit erkanntem Raster: Hilfe beim Aufstellen und Scharfstellen der Kamera.

    Tasten: + / - Fokus verstellen, e Einstellungsdialog der Kamera, w andere Kamera wählen,
    q beenden. Gibt "wechseln" zurück, wenn w gedrückt wurde, sonst None.
    """
    import time

    from .measure import measure_detection
    from .overlay import draw_grid

    focus = config.camera.focus
    if focus is None:  # aktuellen Wert der Kamera übernehmen
        current = source.settings().get("fokus", 0) if hasattr(source, "settings") else 0
        focus = int(current) if current and current > 0 else 0
    index = getattr(source, "index", None)
    camera_label = f"Kamera {index + 1}   " if index is not None else ""
    last, info, homography = 0.0, ["Suche Scheibe ..."], None
    sharp, best = None, {}  # geglättete Schärfe, beste Schärfe pro Fokuswert
    settle = 15             # Bilder warten, bis ein neuer Fokus wirkt
    while True:
        frame = source.read()
        if frame is None:
            print("Kein Bild von der Webcam.")
            break
        s = sharpness(frame.image, homography.board_to_image if homography is not None else None)
        sharp = s if sharp is None else 0.8 * sharp + 0.2 * s  # glätten, damit die Zahl ruhig bleibt
        if settle > 0:
            settle -= 1
        else:
            best[focus] = max(best.get(focus, 0.0), sharp)
        best_focus = max(best, key=best.get) if best else focus
        if time.time() - last > interval_s:
            last = time.time()
            m = measure_detection(detector.detect(frame), config)
            homography = m.homography
            if homography is None:
                info = ["Scheibe nicht erkannt"]
            else:
                frac = board_fraction(homography.board_to_image, frame.image.shape[0])
                verdict = "gut" if frac >= MIN_BOARD_FRACTION else "zu klein, Kamera naeher stellen"
                info = [f"Doppelring: {frac:.0%} der Bildhoehe ({verdict})",
                        f"Referenzpunkte: {len(homography.inliers)} von 9, "
                        f"Restfehler {homography.rms_error * config.radius_mm:.1f} mm",
                        f"Dart: {m.field.name if m.ok else 'keiner erkannt'}"]
        view = frame.image.copy()
        if homography is not None:
            draw_grid(view, homography.board_to_image, config.rings, thickness=2)
        view, _ = fit(view)
        best_text = f"{best[best_focus]:.0f}" if best else "-"
        text_box(view, info + [f"Schaerfe: {sharp:.0f}   (bisher am schaerfsten bei Fokus {best_focus}: "
                               f"{best_text})",
                               f"{camera_label}Fokus: {focus}   +/-: Fokus   e: Kameraeinstellungen   "
                               "w: andere Kamera   q: beenden"])
        cv.imshow(WINDOW, view)
        key = wait_key(1)
        if key in (ord("q"), KEY_ESC) or window_closed(WINDOW):
            break
        if key == ord("w"):
            cv.destroyAllWindows()
            return "wechseln"
        if key in (ord("+"), ord("-")) and hasattr(source, "set_focus"):
            focus = max(0, min(255, focus + (5 if key == ord("+") else -5)))
            settle, sharp = 15, None
            source.set_focus(focus)
        elif key == ord("e") and hasattr(source, "open_settings_dialog"):
            source.open_settings_dialog()
    cv.destroyAllWindows()
    if best:
        best_focus = max(best, key=best.get)
        print(f"Am schärfsten war das Bild bei Fokus {best_focus} (Schärfe {best[best_focus]:.0f}).")
        for f in sorted(best):
            print(f"  Fokus {f:>3}: Schärfe {best[f]:.0f}")
    if hasattr(source, "settings"):
        print("Aktuelle Kamerawerte (für config/standard.yaml, Abschnitt camera):")
        for name, value in source.settings().items():
            print(f"  {name}: {value:g}")
    return None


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
