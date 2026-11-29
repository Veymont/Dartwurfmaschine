"""Befehle des Programms, aufgerufen mit `uv run python -m dartvision <befehl>`.

Bisher vorhanden:
  info         zeigt Versionen und die wichtigsten Einstellungen
  demo         Durchlauf mit der virtuellen Kamera, ganz ohne Hardware
  datensatz    wandelt DeepDarts ins YOLO-Format um
  trainieren   trainiert das KI-Modell (nur Entwicklungs-PC)
  exportieren  exportiert das trainierte Modell als ONNX-Datei
  auswerten    misst die Genauigkeit auf Bildern mit bekannter Lösung
  lernkurve    vergleicht alle Modellversionen und zeichnet ein Diagramm
  benchmark    misst, wie lange eine Auswertung dauert
  messen      wertet Würfe mit dem KI-Modell aus (Bildordner oder Webcam)
  aufnehmen    nimmt eigene Trainingsbilder mit der Webcam auf
  annotieren   markiert Referenzpunkte und Dartspitzen in eigenen Bildern
"""

from __future__ import annotations

import argparse
import math
import platform
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

from .config import DEFAULT_CONFIG, PROJECT_ROOT, load_config


def _add_config_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", metavar="DATEI",
                        help="eigene Konfigurationsdatei, ergänzt bzw. überschreibt config/standard.yaml")


def cmd_info(args: argparse.Namespace) -> int:
    import cv2 as cv

    config = load_config(args.config)
    print(f"Python      {platform.python_version()}")
    print(f"NumPy       {np.__version__}")
    print(f"OpenCV      {cv.__version__}")
    print(f"Konfiguration: {args.config or DEFAULT_CONFIG}")
    print(f"  Radius Doppelring-Aussenkante: {config.radius_mm:.1f} mm")
    print(f"  Ziel: {config.target_name}")
    print(f"  Bildquelle: {config.camera.source}")
    if config.camera.source == "webcam":
        index = config.camera.webcam_index
        text = "automatisch (auto)" if index is None else f"Kamera {index + 1} (webcam_index {index})"
        print(f"  Webcam: {text}")
    print(f"  Ausgabeordner: {config.output_dir}")
    return 0


def simulate_machine(config, count: int, rng: np.random.Generator) -> list[tuple[float, float]]:
    """Simulierte Wurfmaschine: zielt auf das Ziel, trifft aber mit systematischem
    Fehler und zufälliger Streuung daneben."""
    r = config.radius_mm
    ox, oy = config.synthetic.machine_offset_mm
    sigma = config.synthetic.machine_scatter_mm
    tx, ty = config.target
    return [(tx + (ox + rng.normal(0, sigma)) / r, ty + (oy + rng.normal(0, sigma)) / r)
            for _ in range(count)]


def cmd_demo(args: argparse.Namespace) -> int:
    import cv2 as cv

    from .images import write_image
    from .measure import measure
    from .overlay import control_image
    from .session import Session
    from .synthetic import GroundTruthDetector, SyntheticSource

    # Die virtuelle Kamera zeichnet eine Scheibe; die Durchschnittsscheibe des echten Boards passt nicht dazu.
    overrides = {"detection": {"refine": False}}
    if args.ziel:
        overrides["target"] = args.ziel
    config = load_config(args.config, overrides)
    seed = args.seed if args.seed is not None else int(np.random.default_rng().integers(1_000_000))
    rng = np.random.default_rng(seed)
    source = SyntheticSource(config, seed=seed, tips=simulate_machine(config, args.wuerfe, rng))
    detector = GroundTruthDetector.from_config(config, seed=seed + 1)
    session = Session(config, prefix="demo_")
    r = config.radius_mm

    print("Demo mit der virtuellen Kamera")
    print(f"  Zufallszahl (Seed): {seed}  (mit --seed {seed} lässt sich genau dieser Durchlauf wiederholen)")
    print(f"  Ziel: {config.target_name}, simulierte Maschine mit systematischem Fehler "
          f"{config.synthetic.machine_offset_mm} mm und Streuung {config.synthetic.machine_scatter_mm} mm")
    print(f"  Erkennung: Musterlösung mit Fehlern (nicht die KI), Ausgabe: {session.directory}")
    print()
    print(f"{'Wurf':>4}  {'Feld':<5} {'x mm':>7} {'y mm':>7}   {'Ziel dx':>7} {'Ziel dy':>7}   "
          f"{'Ref dx':>7} {'Ref dy':>7}   {'Messfehler':>10}")

    shown = False
    for frame in source:
        m = measure(frame, detector, config)
        rec = session.add(m, frame.timestamp, truth=frame.truth.tip_board)
        history = [t.position for t in session.throws[:-1] if t.ok]
        reference = session.reference.position if session.reference else None
        image = control_image(frame.image, rec, config, reference, history)
        write_image(session.directory / rec.image, image)

        if rec.ok:
            x, y = rec.position
            dx, dy = rec.to_target
            rx, ry = rec.to_reference
            print(f"{rec.number:>4}  {m.field.name:<5} {x * r:>7.1f} {y * r:>7.1f}   {dx * r:>+7.1f} {dy * r:>+7.1f}   "
                  f"{rx * r:>+7.1f} {ry * r:>+7.1f}   {rec.error * r:>7.2f} mm")
        else:
            print(f"{rec.number:>4}  -- {m.message}")
        for w in m.warnings:
            print(f"        Hinweis: {w}")

        if args.anzeigen:
            window = "Dartvision Demo (Taste: weiter, q: beenden)"
            if not shown:
                # Das Kontrollbild ist rund 2000 Pixel breit. Das Fenster wird
                # verkleinert, damit es auf einen normalen Bildschirm passt.
                cv.namedWindow(window, cv.WINDOW_NORMAL | cv.WINDOW_KEEPRATIO)
                scale = min(1.0, 1500 / image.shape[1])
                cv.resizeWindow(window, round(image.shape[1] * scale), round(image.shape[0] * scale))
            shown = True
            cv.imshow(window, image)
            if cv.waitKey(0) & 0xFF in (ord("q"), 27):
                break
    if shown:
        cv.destroyAllWindows()

    s = session.summary()
    print()
    print(f"Gültige Messungen: {s['gueltig']} von {s['wuerfe']}")
    if s["gueltig"]:
        print(f"Mittlere Abweichung zum Ziel: dx = {s['mittel_dx_mm']:+.1f} mm, dy = {s['mittel_dy_mm']:+.1f} mm "
              f"(das ist der systematische Fehler der simulierten Maschine)")
        print(f"Streuung um diesen Mittelwert: {s['streuung_mm']:.1f} mm")
    if "mittlerer_messfehler_mm" in s:
        print(f"Messfehler gegenüber der richtigen Lösung: im Mittel {s['mittlerer_messfehler_mm']:.2f} mm, "
              f"höchstens {s['groesster_messfehler_mm']:.2f} mm")
        print("  (prüft nur Geometrie und Homographie, nicht die KI)")
    print(f"Protokoll: {session.csv_path}")
    print(f"Kontrollbilder: {session.directory / 'bilder'}")
    return 0


def _path(value: str) -> Path:
    p = Path(value)
    return p if p.is_absolute() else PROJECT_ROOT / p


def _image_list(value: str, limit: int | None, seed: int = 0) -> list[Path]:
    """Bildliste aus einer Textdatei (ein Pfad pro Zeile) oder einem Ordner."""
    from .camera import IMAGE_SUFFIXES

    p = _path(value)
    if p.is_file():
        paths = [Path(line) for line in p.read_text(encoding="utf-8").split("\n") if line.strip()]
    elif p.is_dir():
        paths = sorted(f for f in p.iterdir() if f.suffix.lower() in IMAGE_SUFFIXES)
    else:
        raise FileNotFoundError(f"Weder Bildliste noch Ordner: {p}")
    if limit and limit < len(paths):
        idx = np.random.default_rng(seed).choice(len(paths), limit, replace=False)
        paths = [paths[i] for i in sorted(idx)]
    return paths


def cmd_datensatz(args: argparse.Namespace) -> int:
    from .deepdarts import convert

    if args.eigene:
        from .annotate import build_dataset

        target = _path(args.ziel if args.ziel != "datensaetze/deepdarts" else "datensaetze/eigene")
        extra = [_path("datensaetze/deepdarts/images/train")] if args.mit_deepdarts else None
        extra_val = [_path("datensaetze/deepdarts/images/val")] if args.mit_deepdarts else None
        counts = build_dataset([_path(f) for f in args.eigene], target, val_fraction=args.val_anteil,
                               extra_train=extra, extra_val=extra_val, max_repeat=args.wiederholung_max)
        print(f"Eigener Datensatz: {counts['train']} Trainings- und {counts['val']} Validierungsbilder "
              f"(je 2 pro annotiertem Bild)")
        if extra:
            print(f"  Zusätzlich im Training: alle DeepDarts-Trainingsbilder; eigene Bilder "
                  f"{counts['wiederholung']}-fach, damit sie nicht untergehen")
        print(f"Datensatzbeschreibung: {target / 'data.yaml'}")
        return 0

    source, target = _path(args.quelle), _path(args.ziel)
    print(f"Wandle DeepDarts um: {source} -> {target}")
    start = time.perf_counter()
    stats = convert(source, target)
    print(f"Fertig in {time.perf_counter() - start:.0f} s")
    for key in sorted(stats.images):
        print(f"  {key:<10} {stats.images[key]:>6} Bilder")
    print(f"  fehlende Bilder: {stats.missing}")
    print(f"  Punkte pro Klasse: {dict(sorted(stats.points.items()))}")
    print(f"  weggelassene Punkte am Bildrand: {stats.skipped_points}")
    print(f"Datensatzbeschreibung: {target / 'data.yaml'}")
    return 0


def cmd_trainieren(args: argparse.Namespace) -> int:
    from .training import train

    best = train(_path(args.daten), args.modell, args.epochen, args.batch, args.bildgroesse,
                 args.name, args.worker, patience=args.geduld, scale=args.skalierung)
    last = best.with_name("last.pt")
    # best.pt ist das beste Modell auf den Validierungsbildern (DeepDarts). Beim Weitertrainieren mit
    # eigenen Bildern sagt das wenig über mein Board aus; dann ist die letzte Epoche die bessere Wahl.
    chosen = last if args.geduld == 0 and last.is_file() else best
    print(f"Bestes Modell auf den Validierungsbildern: {best}")
    print(f"Letzte Epoche: {last}")
    print(f"Nächster Schritt: uv run python -m dartvision exportieren --gewichte {chosen}")
    return 0


def cmd_exportieren(args: argparse.Namespace) -> int:
    from .training import export_onnx

    target = export_onnx(_path(args.gewichte), _path(args.ziel) if args.ziel else None, args.bildgroesse)
    print(f"ONNX-Modell: {target}")
    return 0


def cmd_auswerten(args: argparse.Namespace) -> int:
    from .detect_dl import OnnxDetector
    from .evaluate import evaluate

    model = {}
    if args.backend:
        model["backend"] = args.backend
    if args.tta:
        model["tta"] = args.tta
    config = load_config(args.config, {"model": model} if model else None)
    detector = OnnxDetector.from_config(config, two_pass=not args.ein_durchgang)
    images = _image_list(args.bilder, args.anzahl)
    if args.spitze:
        from .capture import read_meta
        keep = set()
        for folder in {p.parent.parent for p in images} | {p.parent for p in images}:
            keep |= {folder / "bilder" / r["bild"] for r in read_meta(folder)
                     if r.get("spitze") == args.spitze or r.get("dart") == "nein"}
        images = [p for p in images if p in keep]
        print(f"Nur Spitzenfarbe {args.spitze} (und leere Scheiben): {len(images)} Bilder")
    out = config.output_dir / f"auswertung_{datetime.now():%Y-%m-%d_%H-%M-%S}.csv"
    print(f"Werte {len(images)} Bilder aus mit {config.model.path.name} ({config.model.backend}, "
          f"{'ein Durchgang' if args.ein_durchgang else 'zwei Durchgänge'}"
          f"{f', Mehrfachauswertung {config.model.tta}x' if config.model.tta > 1 else ''}) ...")
    if args.verkleinern:
        print(f"Jedes Bild wird in ein Full-HD-Bild gesetzt, Doppelring = {args.verkleinern:.0%} der Bildhöhe")
    from .measure import load_template
    template = load_template(config.model.template) if config.refine else None
    print(f"Feinanpassung: {'ja' if template is not None else 'nein'}")
    result = evaluate(detector, images, config, args.radius_mm, out, args.verkleinern, template)
    s = result.summary()
    print(f"Scheibe erkannt:            {s['scheibe_erkannt_prozent']:.1f} %")
    print(f"Fehler Referenzpunkte:      {s['referenzpunkt_fehler_px_mittel']:.2f} Pixel im Mittel")
    print(f"Dartspitzen gefunden:       {s['spitzen_gefunden_prozent']:.1f} % "
          f"({s['spitzen_falsch_zusaetzlich']} zusätzliche Fehlerkennungen)")
    print(f"Fehler Dartspitzen:         Mittel {s['spitzen_fehler_mm_mittel']:.1f} mm, "
          f"Median {s['spitzen_fehler_mm_median']:.1f} mm, "
          f"95 % unter {s['spitzen_fehler_mm_95prozent']:.1f} mm")
    print(f"Feld richtig:               {s['feld_richtig_prozent']:.1f} % der Dartspitzen")
    print(f"Punktzahl im Bild richtig:  {s['pcs_prozent']:.1f} %  "
          f"(PCS, DeepDarts-Paper: D1 94.7 %, D2 84.0 %)")
    print(f"Zeit pro Bild:              {s['ms_pro_bild']:.0f} ms")
    _print_machine_summary(result)
    print(f"Details pro Bild: {out}")
    return 0


def _print_machine_summary(result) -> None:
    """Kennzahlen wie an der Maschine (sicherste Spitze pro Bild), aufgeteilt nach Position und Farbe."""
    def line(label: str, rows) -> str:
        m = result.machine_summary(rows)
        text = (f"  {label:<14} Felder richtig {m['feld_richtig']:>3} von {m['wuerfe']:>3} "
                f"({m['feld_richtig_prozent']:3.0f} %), gemessen {m['gemessen']:>3}, "
                f"unter 10 mm {m['unter_10mm']:>3}, Median {m['fehler_median_mm']:4.1f} mm")
        if m["leer"]:
            text += f", leere Scheiben falsch {m['leer_falsch']} von {m['leer']}"
        return text

    if not result.machine:
        return
    print("Wie an der Maschine (pro Bild nur die sicherste Spitze):")
    print(line("alle", result.machine))
    for key, title in (("position", "Position"), ("spitze", "Spitze")):
        groups = sorted({r[key] for r in result.machine if r[key]})
        if len(groups) > 1:
            for g in groups:
                print(line(f"{title} {g}", [r for r in result.machine if r[key] == g]))


def cmd_lernkurve(args: argparse.Namespace) -> int:
    from .learning_curve import RESULTS_FILE, load_results, load_versions, measure_versions, plot, save_results

    if args.messen or not RESULTS_FILE.is_file():
        print("Messe alle Modellversionen mit denselben Testbildern (dauert einige Minuten) ...")
        rows = measure_versions(load_versions())
        save_results(rows)
        print(f"Ergebnisse: {RESULTS_FILE}")
    else:
        rows = load_results()
        print(f"Verwende die gespeicherten Ergebnisse ({RESULTS_FILE}); neu messen mit --messen")
    print(f"Diagramm: {plot(rows)}")
    return 0


def cmd_benchmark(args: argparse.Namespace) -> int:
    import cv2 as cv

    from .camera import Frame
    from .detect_dl import OnnxDetector
    from .images import read_image

    config = load_config(args.config)
    if args.bilder:
        frames = [Frame(read_image(p), 0.0, p.name) for p in _image_list(args.bilder, args.anzahl)]
    else:
        from .synthetic import SyntheticSource
        cfg = load_config(args.config, {"synthetic": {"width": config.camera.width,
                                                      "height": config.camera.height}})
        source = SyntheticSource(cfg, seed=0)
        frames = [source.read() for _ in range(args.anzahl)]
    h, w = frames[0].image.shape[:2]
    print(f"Prozessor: {platform.processor() or platform.machine()}, OpenCV-Threads: {cv.getNumThreads()}")
    print(f"{len(frames)} Bilder mit {w}x{h} Pixeln, Modell {config.model.path.name}")
    for backend in ("opencv", "onnxruntime", "directml"):
        for two_pass in (False, True):
            try:
                det = OnnxDetector(config.model.path, backend, config.model.input_size, two_pass=two_pass,
                                   device=config.model.device)
                det.detect(frames[0])  # Aufwärmen
            except Exception as e:  # noqa: BLE001  Backend auf diesem PC nicht nutzbar
                print(f"  {backend:<12} nicht nutzbar: {e}")
                break
            times = []
            for f in frames:
                start = time.perf_counter()
                det.detect(f)
                times.append(time.perf_counter() - start)
            t = np.array(times) * 1000
            print(f"  {backend:<12} {'zwei Durchgänge' if two_pass else 'ein Durchgang  '}: Mittel {t.mean():6.0f} ms, "
                  f"Median {np.median(t):6.0f} ms, langsamstes {t.max():6.0f} ms")
    print("Ziel: unter 500 ms pro Auswertung.")
    return 0


def _detector_or_none(config):
    """KI-Detektor, falls ein Modell vorhanden ist, sonst None."""
    from .detect_dl import OnnxDetector

    if not config.model.path.is_file():
        print(f"Hinweis: kein KI-Modell unter {config.model.path}, es gibt keine Vorschläge.")
        return None
    return OnnxDetector.from_config(config)


def cmd_messen(args: argparse.Namespace) -> int:
    from .camera import FolderSource, create_source
    from .detect_dl import OnnxDetector
    from .live import run_folder, run_webcam
    from .session import Session

    config = load_config(args.config, {"target": args.ziel} if args.ziel else None)
    detector = OnnxDetector.from_config(config)
    session = Session(config, prefix="messung_")
    print(f"Ziel: {config.target_name}. Ausgabe: {session.directory}")
    if args.bilder:
        run_folder(FolderSource(_path(args.bilder)), detector, config, session,
                   show=not args.ohne_fenster, ask_display=args.anzeige)
    else:
        with create_source(config) as source:
            run_webcam(source, detector, config, session, ask_display=args.anzeige)
    s = session.summary()
    print(f"Gültige Messungen: {s['gueltig']} von {s['wuerfe']}")
    if s["gueltig"]:
        print(f"Mittlere Abweichung zum Ziel: dx = {s['mittel_dx_mm']:+.1f} mm, dy = {s['mittel_dy_mm']:+.1f} mm, "
              f"Streuung {s['streuung_mm']:.1f} mm")
    print(f"Protokoll: {session.csv_path}")
    return 0


def cmd_vorlage(args: argparse.Namespace) -> int:
    import json

    from .annotate import image_folder
    from .geometry import estimate_homography
    from .images import read_image, write_image
    from .refine import build_template

    config = load_config(args.config)
    folders = [_path(f) for f in args.ordner] if args.ordner else sorted(
        p for p in _path("daten/eigene").iterdir()
        if p.is_dir() and not p.name.startswith("test") and (p / "annotationen.json").is_file())
    samples = []
    for folder in folders:
        ann = json.loads((folder / "annotationen.json").read_text(encoding="utf-8"))["bilder"]
        for name, e in sorted(ann.items()):
            if e.get("status") not in ("ok", "leer"):
                continue
            h = estimate_homography({k: tuple(v) for k, v in e["punkte"].items()}, ransac_threshold=1.0)
            samples.append((read_image(image_folder(folder) / name), h.image_to_board))
        print(f"  {folder.relative_to(PROJECT_ROOT)}: {len(ann)} Bilder")
    if not samples:
        raise ValueError("Keine annotierten Bilder gefunden.")
    import cv2 as cv
    import numpy as np
    template = build_template(samples, config.rings)
    target = config.model.template
    target.parent.mkdir(parents=True, exist_ok=True)
    np.save(target, template)
    write_image(target.with_suffix(".png"), cv.normalize(template, None, 0, 255, cv.NORM_MINMAX).astype(np.uint8))
    print(f"Durchschnittsscheibe aus {len(samples)} Bildern: {target}")
    print("Testsätze (Ordner test...) sind absichtlich nicht enthalten.")
    return 0


def cmd_kamera(args: argparse.Namespace) -> int:
    from .camera import create_source
    from .camera_choice import choose_webcam
    from .detect_dl import OnnxDetector
    from .live import run_camera_check

    config = load_config(args.config, {"camera": {"source": "webcam"}})
    print("Lade das KI-Modell und suche das schnellste Gerät (ca. 10 s) ...", flush=True)
    detector = OnnxDetector.from_config(config)
    while True:
        print("Öffne die Kamera. Das Fenster «Dartvision messen» erscheint gleich "
              "(evtl. hinter anderen Fenstern).", flush=True)
        with create_source(config) as source:
            current = getattr(source, "index", None)
            action = run_camera_check(source, detector, config)
        if action != "wechseln":
            return 0
        # Taste W: Auswahlfenster mit allen Kameras, danach mit der gewählten weiter
        index = choose_webcam(None, force=True)
        if index is None:
            index = current  # abgebrochen: bisherige Kamera behalten
        config = load_config(args.config, {"camera": {"source": "webcam", "webcam_index": index}})


def cmd_aufnehmen(args: argparse.Namespace) -> int:
    from .camera import create_source
    from .capture import run_capture

    config = load_config(args.config, {"camera": {"source": "webcam"}})
    folder = _path("daten/eigene") / args.sitzung
    print(f"Aufnahme nach {folder}")
    with create_source(config) as source:
        saved = run_capture(source, folder, ask_display=args.anzeige, color=args.farbe)
    print(f"{saved} Bilder gespeichert.")
    print(f"Nächster Schritt: uv run python -m dartvision annotieren {folder.relative_to(PROJECT_ROOT)}")
    return 0


def cmd_annotieren(args: argparse.Namespace) -> int:
    from .annotate import Annotator

    config = load_config(args.config)
    annotator = Annotator(_path(args.ordner), None if args.ohne_modell else _detector_or_none(config))
    count = annotator.run()
    print(f"{count} von {len(annotator.images)} Bildern annotiert (gespeichert in annotationen.json).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m dartvision", description="Kamera-Treffererkennung der Dartwurfmaschine")
    sub = parser.add_subparsers(dest="befehl", required=True, metavar="BEFEHL")

    p = sub.add_parser("info", help="Versionen und Einstellungen anzeigen")
    _add_config_arg(p)
    p.set_defaults(func=cmd_info)

    p = sub.add_parser("demo", help="Durchlauf mit der virtuellen Kamera (ohne Hardware)")
    _add_config_arg(p)
    p.add_argument("--wuerfe", type=int, default=10, help="Anzahl Würfe (Standard: 10)")
    p.add_argument("--seed", type=int, help="Zufallszahl, um einen Durchlauf genau zu wiederholen")
    p.add_argument("--ziel", help="Zielfeld, z. B. T20 (Standard: aus der Konfiguration)")
    p.add_argument("--anzeigen", action="store_true", help="jedes Kontrollbild in einem Fenster zeigen")
    p.set_defaults(func=cmd_demo)

    p = sub.add_parser("datensatz", help="DeepDarts ins YOLO-Format umwandeln")
    p.add_argument("--quelle", default="daten/deepdarts", help="Ordner mit labels.pkl und cropped_images")
    p.add_argument("--ziel", default="datensaetze/deepdarts", help="Zielordner")
    p.add_argument("--eigene", nargs="+", metavar="ORDNER",
                   help="statt DeepDarts: eigene annotierte Ordner, z. B. daten/eigene/sitzung1")
    p.add_argument("--mit-deepdarts", action="store_true",
                   help="beim eigenen Datensatz die DeepDarts-Trainings- und Validierungsbilder mitverwenden")
    p.add_argument("--val-anteil", type=float, default=0.15,
                   help="Anteil der eigenen Bilder für die Validierung (Standard 0.15, 0 = alle fürs Training)")
    p.add_argument("--wiederholung-max", type=int, default=10,
                   help="eigene Bilder höchstens so oft wiederholen (Standard 10)")
    p.set_defaults(func=cmd_datensatz)

    p = sub.add_parser("messen", help="Würfe mit dem KI-Modell auswerten (Bildordner oder Webcam)")
    _add_config_arg(p)
    p.add_argument("--bilder", metavar="ORDNER", help="Bildordner (ohne Angabe: Webcam)")
    p.add_argument("--ziel", help="Zielfeld, z. B. T20")
    p.add_argument("--anzeige", action="store_true", help="nach jedem Wurf die selbst abgelesene Punktzahl abfragen (zum Vergleich)")
    p.add_argument("--ohne-fenster", action="store_true", help="nur speichern, nichts anzeigen")
    p.set_defaults(func=cmd_messen)

    p = sub.add_parser("vorlage", help="Durchschnittsscheibe für die Feinanpassung des Rasters erzeugen")
    _add_config_arg(p)
    p.add_argument("ordner", nargs="*",
                   help="annotierte Ordner (Standard: alle unter daten/eigene ausser test...)")
    p.set_defaults(func=cmd_vorlage)

    p = sub.add_parser("kamera", help="Kamera aufstellen und scharfstellen (Live-Bild mit Raster)")
    _add_config_arg(p)
    p.set_defaults(func=cmd_kamera)

    p = sub.add_parser("aufnehmen", help="eigene Trainingsbilder mit der Webcam aufnehmen")
    _add_config_arg(p)
    p.add_argument("sitzung", help="Name der Sitzung, z. B. sitzung1 (Ordner unter daten/eigene)")
    p.add_argument("--anzeige", action="store_true", help="nach jedem Bild die selbst abgelesene Punktzahl abfragen (Hilfe beim Annotieren)")
    p.add_argument("--farbe", choices=["schwarz", "weiss"], default="schwarz",
                   help="Spitzenfarbe zu Beginn (umschalten mit der Taste f)")
    p.set_defaults(func=cmd_aufnehmen)

    p = sub.add_parser("annotieren", help="Referenzpunkte und Dartspitzen in eigenen Bildern markieren")
    _add_config_arg(p)
    p.add_argument("ordner", help="Ordner mit den Bildern, z. B. daten/eigene/sitzung1")
    p.add_argument("--ohne-modell", action="store_true", help="keine Vorschläge des KI-Modells")
    p.set_defaults(func=cmd_annotieren)

    p = sub.add_parser("trainieren", help="KI-Modell trainieren (braucht uv sync --all-groups)")
    p.add_argument("--daten", default="datensaetze/deepdarts/data.yaml", help="Datensatzbeschreibung")
    p.add_argument("--modell", default="yolo26n.pt",
                   help="Startmodell, z. B. yolo26n.pt, yolo26s.pt oder ein eigenes best.pt")
    p.add_argument("--epochen", type=int, default=60)
    p.add_argument("--batch", type=int, default=32, help="Bilder pro Rechenschritt")
    p.add_argument("--bildgroesse", type=int, default=800)
    p.add_argument("--worker", type=int, default=8, help="Prozesse zum Laden der Bilder")
    p.add_argument("--name", default="deepdarts", help="Name des Trainingslaufs")
    p.add_argument("--geduld", type=int, default=20,
                   help="Abbruch, wenn sich das Modell so viele Epochen nicht verbessert (0 = nie abbrechen; "
                        "beim Weitertrainieren mit eigenen Bildern 0 verwenden)")
    p.add_argument("--skalierung", type=float, default=0.75,
                   help="zufällige Grössenänderung beim Training (0.75 = 25 %% bis 175 %%)")
    p.set_defaults(func=cmd_trainieren)

    p = sub.add_parser("exportieren", help="trainiertes Modell als ONNX-Datei exportieren")
    p.add_argument("--gewichte", default="modelle/training/deepdarts/weights/best.pt")
    p.add_argument("--ziel", help="Ziel der ONNX-Datei (Standard: modelle/dartvision.onnx)")
    p.add_argument("--bildgroesse", type=int, default=800)
    p.set_defaults(func=cmd_exportieren)

    p = sub.add_parser("auswerten", help="Genauigkeit auf Bildern mit bekannter Lösung messen")
    _add_config_arg(p)
    p.add_argument("--bilder", default="datensaetze/deepdarts/test_d2.txt", help="Bildliste oder Ordner")
    p.add_argument("--anzahl", type=int, help="nur so viele zufällig gewählte Bilder")
    p.add_argument("--backend", choices=["auto", "opencv", "onnxruntime", "directml", "torch"],
                   help="auto = schnellstes Gerät; directml = Grafikkarte (jede unter Windows); "
                        "torch = NVIDIA-Grafikkarte mit der .pt-Datei")
    p.add_argument("--ein-durchgang", action="store_true",
                   help="nur ein Durchgang (für bereits zugeschnittene Bilder wie bei DeepDarts)")
    p.add_argument("--tta", type=int, help="Mehrfachauswertung mit so vielen Varianten (1 = aus, höchstens 9)")
    p.add_argument("--radius-mm", type=float, default=170.0,
                   help="Radius der Doppelring-Aussenkante der Testbilder (DeepDarts: 170)")
    p.add_argument("--spitze", choices=["schwarz", "weiss"],
                   help="nur Bilder mit dieser Spitzenfarbe (laut aufnahmen.csv) und leere Scheiben")
    p.add_argument("--verkleinern", type=float, metavar="ANTEIL",
                   help="Testbild verkleinert in ein Full-HD-Bild setzen, z. B. 0.4 = Doppelring 40 %% der Bildhöhe")
    p.set_defaults(func=cmd_auswerten)

    p = sub.add_parser("lernkurve", help="alle Modellversionen vergleichen und als Diagramm zeigen")
    p.add_argument("--messen", action="store_true",
                   help="alle Versionen neu messen (sonst die gespeicherten Ergebnisse zeichnen)")
    p.set_defaults(func=cmd_lernkurve)

    p = sub.add_parser("benchmark", help="Laufzeit der KI-Erkennung messen")
    _add_config_arg(p)
    p.add_argument("--bilder", help="Bildliste oder Ordner (Standard: Bilder der virtuellen Kamera)")
    p.add_argument("--anzahl", type=int, default=30)
    p.set_defaults(func=cmd_benchmark)
    return parser


def main(argv: list[str] | None = None) -> int:
    # Sonderzeichen, die die Konsole nicht darstellen kann, ersetzen statt abzustürzen.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError, RuntimeError) as e:
        print(f"Fehler: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
