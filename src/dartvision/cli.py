"""Befehle des Programms, aufgerufen mit `uv run python -m dartvision <befehl>`.

Bisher vorhanden:
  info   zeigt Versionen und die wichtigsten Einstellungen
  demo   Durchlauf mit der virtuellen Kamera, ganz ohne Hardware

Geplant: live, aufnehmen, annotieren, datensatz, trainieren, exportieren,
auswerten, benchmark.
"""

from __future__ import annotations

import argparse
import math
import platform
import sys

import numpy as np

from .config import DEFAULT_CONFIG, load_config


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

    overrides = {"target": args.ziel} if args.ziel else None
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
