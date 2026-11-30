"""Befehle der Steuerung. Am einfachsten über Steuerung\\steuerung.cmd <befehl>
(startet uv mit den richtigen Paketen, siehe docs/Einrichtung.md).

  ports       zeigt die seriellen Anschlüsse (COM-Ports) und markiert den Arduino
  verbinden   verbindet mit dem Arduino und fragt den Status ab (fährt nichts)
  konsole     Befehle von Hand schicken wie im seriellen Monitor, mit Protokoll
  maschine    Fenster mit Kamerabild: zielt selbst, Auslösen mit Countdown,
              misst nach dem Schuss, lernt und stellt nach (--simulation: alles simuliert).
              Nach einer echten Sitzung entsteht die Auswertung automatisch.
  trichter    Trichterexperiment: Korrekturregeln vergleichen (Grafik)
  auswertung  Grafiken und Kennzahlen einer Sitzung, öffnet danach den Ordner
  simulation  ganze Sitzung automatisch simulieren, mit Auswertung

Mit --simulation antwortet statt des Arduino ein Simulator (ohne Maschine).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

from .config import CALIBRATION_FILE, SESSIONS_DIR, load_config
from .link import ArduinoError, ArduinoLink, connect, describe_port, is_arduino, list_serial_ports

# Befehle, die den Riegel bewegen und damit einen Wurf auslösen können
FIRING_COMMANDS = ("r", "w")
# Servowinkel für «w» in der Konsole. Seit 30.11.2026 (Servo neu montiert): halten 35, auslösen 65.
# Die Wand ist nach dem Neumontieren nicht gemessen; untere Grenze 5 Grad unter «halten».
# (Vorher, 13.10.2026: halten 125, auslösen 150, Grenze 100, weil der Hebel unter ca. 90 an die Wand drückte.)
SERVO_MIN_SAFE, SERVO_MAX = 30, 180


def servo_command_problem(command: str) -> str | None:
    """Grund, warum ein «w <Winkel>» nicht geschickt wird, sonst None (auch für alle anderen Befehle)."""
    parts = command.split()
    if not parts or parts[0] != "w":
        return None
    try:
        angle = float(parts[1])
    except (IndexError, ValueError):
        return "w braucht einen Winkel, z. B. w 35."
    if not SERVO_MIN_SAFE <= angle <= SERVO_MAX:
        return (f"w {parts[1]} nicht geschickt: erlaubt sind {SERVO_MIN_SAFE} bis {SERVO_MAX} Grad "
                "(Abstand zur Wand). Halten 35, auslösen 65.")
    return None


def _session_dir(name: str) -> Path:
    return SESSIONS_DIR / f"{datetime.now():%Y-%m-%d_%H-%M-%S}_{name}"


def _open_folder(folder: Path, args: argparse.Namespace) -> None:
    """Ergebnisordner im Explorer öffnen, damit ich die Grafiken gleich sehe (ausser mit --nicht-oeffnen)."""
    if getattr(args, "nicht_oeffnen", False) or sys.platform != "win32":
        return
    try:
        os.startfile(folder)
    except OSError as e:
        print(f"Ordner konnte nicht geöffnet werden ({e}).")


def _report(session: Path, args: argparse.Namespace, with_images: bool = False) -> int:
    """Auswertung nach Steuerung/ergebnisse/<Sitzung> schreiben, ausgeben und den Ordner öffnen."""
    from .config import CONTROL_ROOT
    from .report import make_report

    out = CONTROL_ROOT / "ergebnisse" / session.name
    try:
        lines = make_report(session, out, with_images=with_images)
    except ImportError:
        print("Für die Grafiken fehlt matplotlib: bitte über steuerung.cmd starten.")
        return 1
    for line in lines:
        print(line)
    print(f"Ergebnisse (Grafiken, Daten, INFO.md): {out}")
    _open_folder(out, args)
    return 0


def _print_line(line: str) -> None:
    print(f"  Arduino: {line}")


def _add_common_args(parser: argparse.ArgumentParser,
                     simulation_help: str = "Simulator statt Arduino (ohne Maschine)") -> None:
    parser.add_argument("--config", metavar="DATEI",
                        help="eigene Konfigurationsdatei, ergänzt bzw. überschreibt steuerung.yaml")
    parser.add_argument("--port", metavar="COM",
                        help="COM-Port des Arduino, z. B. COM3 (sonst automatisch)")
    parser.add_argument("--simulation", action="store_true", help=simulation_help)


def _connect(args: argparse.Namespace, name: str, session_dir: Path | None = None) -> tuple[ArduinoLink, Path]:
    config = load_config(args.config)
    log_path = (session_dir or _session_dir(name)) / "seriell.log"
    print("Verbinde mit dem Simulator ..." if args.simulation else "Verbinde mit dem Arduino ...")
    link = connect(config, port=args.port, simulation=args.simulation, log_path=log_path,
                   on_line=_print_line)
    print(f"Verbunden: {link.port_name}")
    if link.restarted:
        print("Hinweis: Der Arduino ist beim Verbinden neu gestartet. "
              "Vor dem Fahren ist eine Referenzfahrt (home) nötig.")
    else:
        print("Der Arduino lief schon (kein Neustart beim Verbinden).")
    return link, log_path


def cmd_ports(args: argparse.Namespace) -> int:
    ports = list_serial_ports()
    if not ports:
        print("Keine seriellen Anschlüsse gefunden. Ist der Arduino per USB angeschlossen?")
        return 1
    print("Serielle Anschlüsse:")
    for p in ports:
        print(f"  {describe_port(p)}{'   <- Arduino' if is_arduino(p) else ''}")
    return 0


def cmd_verbinden(args: argparse.Namespace) -> int:
    try:
        link, log_path = _connect(args, "verbinden")
    except ArduinoError as e:
        print(f"FEHLER: {e}")
        return 1
    try:
        status = link.status()
    except ArduinoError as e:
        print(f"FEHLER: {e}")
        return 1
    finally:
        link.close()

    def switch(pressed: bool) -> str:
        return "gedrückt" if pressed else "frei"

    def ref(referenced: bool) -> str:
        return "referenziert" if referenced else "NICHT referenziert"

    print()
    print("Status der Maschine:")
    print(f"  Pan:  {status.pan_degrees:6.2f} Grad ab Klick, {ref(status.pan_referenced)}, "
          f"Endschalter {switch(status.pan_switch_pressed)}")
    print(f"  Tilt: {status.tilt_degrees:6.2f} Grad ab Klick, {ref(status.tilt_referenced)}, "
          f"Endschalter {switch(status.tilt_switch_pressed)}")
    print(f"Protokoll: {log_path}")
    return 0


def cmd_konsole(args: argparse.Namespace) -> int:
    try:
        link, log_path = _connect(args, "konsole")
    except ArduinoError as e:
        print(f"FEHLER: {e}")
        return 1
    print("Konsole: Befehle wie im seriellen Monitor, z. B. s, home, pa 5.5, ta 9.9.")
    print("r und w fragen vorher nach (sie bewegen den Riegel). q beendet, Strg+C schickt x (Not-Stopp).")

    stop = threading.Event()

    def reader() -> None:
        while not stop.is_set():
            try:
                link.read_line(0.2)
            except Exception as e:  # z. B. USB-Kabel gezogen
                print(f"FEHLER beim Lesen: {e}")
                return

    thread = threading.Thread(target=reader, daemon=True)
    thread.start()
    try:
        while True:
            try:
                command = input("> ").strip()
            except EOFError:
                break
            if command.lower() in ("q", "ende", "exit"):
                break
            if not command:
                continue
            problem = servo_command_problem(command)
            if problem:
                print(problem)
                continue
            if command.split()[0] in FIRING_COMMANDS:
                answer = input("Dieser Befehl bewegt den Riegel und kann einen Wurf auslösen. "
                               "Wirklich? Dann «ja» tippen: ").strip().lower()
                if answer != "ja":
                    print("Nicht geschickt.")
                    continue
            link.send(command)
    except KeyboardInterrupt:
        link.send("x")
        print("\nNot-Stopp geschickt (x).")
    finally:
        stop.set()
        thread.join(1.0)
        link.close()
    print(f"Protokoll: {log_path}")
    return 0


def cmd_maschine(args: argparse.Namespace) -> int:
    from .camera import Camera, CameraError
    from .machine import Machine
    from .station import Station
    from .throwlog import ThrowLog

    from .setup_prompt import choose_setup, retire_old_calibration, setup_differences

    config = load_config(args.config)
    # Aufstellung (Wunsch 15.11.2026): an der echten Maschine im Terminal fragen, ob die Standardmasse gelten
    real_machine = not args.simulation and not args.sim_arduino
    reason = ("Simulation" if not real_machine else "--standardmasse" if args.standardmasse
              else "kein Terminal für eine Eingabe" if not sys.stdin.isatty() else "")
    config = choose_setup(config, interactive=real_machine and not reason, reason=reason)
    session_dir = _session_dir("maschine_simulation" if args.simulation else "maschine")
    full_simulation = args.simulation          # Arduino und Würfe simuliert
    args.simulation = args.simulation or args.sim_arduino
    camera = None
    if not args.ohne_kamera and not full_simulation:
        try:
            print("Starte die Kamera ...")
            camera = Camera(config.camera, session_dir)
            print("Lade das KI-Modell (einige Sekunden) ...")
            camera.load_model()
        except (CameraError, ImportError, RuntimeError) as e:
            print(f"FEHLER Kamera: {e}")
            print("Ohne Kamera starten: --ohne-kamera anhängen.")
            if camera is not None:
                camera.close()
            return 1
    try:
        link, log_path = _connect(args, "maschine", session_dir)
    except ArduinoError as e:
        print(f"FEHLER: {e}")
        if camera is not None:
            camera.close()
        return 1
    if full_simulation:
        from .camera import SimulatedCamera

        camera = SimulatedCamera(link.simulator, config.aiming, session_dir, seed=args.seed)
        print("Simulation: Arduino und Würfe sind simuliert (gezeichnete Scheibe).")
    from .aiming import AimController

    # Mit simuliertem Arduino (auch --sim-arduino) passt das Gelernte nicht zur echten Maschine:
    # eigene Datei, damit die echte Kalibrierung nie überschrieben wird.
    calibration_path = CALIBRATION_FILE.with_name("kalibrierung_simulation.json") if args.simulation \
        else CALIBRATION_FILE
    saved = None
    setup_warning = []
    if calibration_path.exists() and not args.neu_kalibrieren:
        saved = json.loads(calibration_path.read_text(encoding="utf-8"))
    if saved is not None:
        saved = retire_old_calibration(calibration_path, saved, config)
    if saved is not None:
        setup_warning = setup_differences(saved.get("aufstellung"), config)
        if setup_warning:
            print("ACHTUNG: Die Aufstellung ist anders als bei der gespeicherten Kalibrierung:")
            for line in setup_warning:
                print(f"  {line}")
            print("  Empfehlung: neu kalibrieren (Taste K im Fenster oder --neu-kalibrieren).")
        if saved.get("unfertig"):
            print(f"Angefangene Kalibrierung vom {saved.get('zeit', '?')} geladen ({len(saved['schuesse'])} "
                  "Schüsse): weiter mit dem nächsten Probeschuss. (Von vorne: Taste K oder --neu-kalibrieren)")
        else:
            print(f"Gespeicherte Kalibrierung vom {saved.get('zeit', '?')} geladen: nur ein Referenzschuss, "
                  "keine Probeschüsse. (Neu kalibrieren: Taste K oder --neu-kalibrieren)")
    aim = AimController(config, saved=saved, scatter_test=args.streuungstest)
    if args.streuungstest:
        print(f"Streuungstest: zuerst {args.streuungstest} Würfe mit gleicher Einstellung, ohne Korrektur.")
    from .provenance import write_session_info

    mode = ("simulation" if full_simulation else "sim-arduino" if args.sim_arduino
            else "ohne-kamera" if args.ohne_kamera else "echt")
    write_session_info(session_dir, mode, config, camera,
                       {"gespeicherte_kalibrierung": saved.get("zeit") if saved else None,
                        "streuungstest": args.streuungstest})
    machine = Machine(link, config)
    machine.start()
    try:
        station = Station(machine, camera, config, ThrowLog(session_dir / "wuerfe.csv"), session_dir, aim=aim,
                          calibration_path=calibration_path)
        if setup_warning:
            station.notice = "Aufstellung anders als bei der Kalibrierung: K = neu kalibrieren."
        station.run()
    finally:
        machine.close()
        link.close()
        if camera is not None:
            camera.close()
    print(f"Sitzung gespeichert in {session_dir}")
    csv_path = session_dir / "wuerfe.csv"
    throws = len(csv_path.read_text(encoding="utf-8-sig").splitlines()) - 1 if csv_path.exists() else 0
    if mode == "echt" and throws > 0:
        print("Erstelle die Auswertung ...")       # echte Würfe: Grafiken gleich für die Arbeit ablegen
        return _report(session_dir, args)
    if (session_dir / "wuerfe.csv").exists():
        print("Auswertung bei Bedarf mit: steuerung.cmd auswertung")
    return 0


def cmd_hochladen(args: argparse.Namespace) -> int:
    """Sketch aus dem Repository kompilieren und auf den Arduino laden (mit Sicherheitsfrage)."""
    import subprocess

    from .config import SKETCH, sketch_constant
    from .link import find_arduino_port
    from .provenance import git_version
    from .upload import environment, find_arduino_cli, ide_settings, upload_command

    cli_path = find_arduino_cli()
    if cli_path is None:
        print("arduino-cli nicht gefunden. Es ist in der Arduino-IDE 2 enthalten: bitte die IDE installieren "
              "(https://www.arduino.cc/en/software).")
        return 1
    config_file, builtin = ide_settings()
    print(f"Sketch:   {SKETCH}")
    print(f"Servo:    halten {sketch_constant('SERVO_HALTEN', 0):g} Grad, "
          f"auslösen {sketch_constant('SERVO_AUSLOESEN', 0):g} Grad")
    print(f"Werkzeug: {cli_path}")
    if args.nur_pruefen:
        print("Kompiliere nur (lädt nichts hoch) ...")
        cmd = upload_command(cli_path, "", config_file, upload=False)
    else:
        try:
            port = args.port or find_arduino_port()
        except ArduinoError as e:
            print(f"FEHLER: {e}")
            return 1
        print(f"Arduino:  {port}")
        print()
        print("Beim Hochladen startet der Arduino neu, der Servo ist kurz ohne Signal und kann zucken.")
        answer = input("Ist das NETZTEIL AUS und die FEDER ENTSPANNT? Dann «ja» tippen: ").strip().lower()
        if answer != "ja":
            print("Nicht hochgeladen.")
            return 1
        print("Kompiliere und lade hoch (dauert etwa 30 Sekunden) ...")
        cmd = upload_command(cli_path, port, config_file)
    result = subprocess.run(cmd, env=environment(builtin), capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    output = (result.stdout + result.stderr).strip()
    print(output)
    log_dir = _session_dir("hochladen")
    log_dir.mkdir(parents=True, exist_ok=True)
    version = git_version()
    log_lines = [f"Sketch: {SKETCH}", f"Programmversion: {version}", f"Befehl: {' '.join(cmd)}",
                 f"Ergebnis: {result.returncode}", "", output, ""]
    (log_dir / "hochladen.log").write_text("\n".join(log_lines), encoding="utf-8")
    if result.returncode != 0:
        print(f"FEHLER: arduino-cli meldet Code {result.returncode}. Protokoll: {log_dir / 'hochladen.log'}")
        return 1
    if args.nur_pruefen:
        print("Kompilieren in Ordnung.")
        return 0
    print("Hochgeladen. Prüfe, ob der neue Sketch antwortet ...")
    time.sleep(2.0)                         # der Arduino meldet sich nach dem Hochladen neu am USB an
    try:
        link = connect(load_config(args.config), port=port, log_path=log_dir / "seriell.log")
        try:
            link.status()
        finally:
            link.close()
    except ArduinoError as e:
        print(f"Hochgeladen, aber keine Antwort: {e}")
        print("USB-Kabel kurz ab- und wieder einstecken, dann steuerung.cmd verbinden.")
        return 1
    print("Fertig: Der Arduino läuft mit dem Sketch aus dem Repository. Die Maschine ist noch nicht "
          "referenziert; das macht das Steuerungsfenster beim Start selbst.")
    return 0


def cmd_trichter(args: argparse.Namespace) -> int:
    from .config import CONTROL_ROOT
    from .funnel import plot, write_info

    out = Path(args.ausgabe) if args.ausgabe else CONTROL_ROOT / "ergebnisse" / "trichterexperiment"
    print(f"Simuliere {args.wuerfe} Würfe in je 4000 Sitzungen pro Regel ...")
    summary = plot(out / "trichterexperiment.png", args.wuerfe, args.streuung, args.start, args.wandern)
    write_info(out, summary, args.wuerfe, args.streuung, args.start, args.wandern)
    print(f"Mittlerer Abstand zum Ziel ab Wurf 11 (Streuung {args.streuung:g} mm, erster Wurf "
          f"{args.start:g} mm daneben):")
    print(f"  {'Regel':<45} {'bleibt gleich':>14} {'wandert':>10}")
    for name, (still, moving) in summary.items():
        print(f"  {name:<45} {still:>11.1f} mm {moving:>7.1f} mm")
    print(f"Ergebnisse (Grafik, Werte, INFO.md): {out}")
    _open_folder(out, args)
    return 0


def _find_session(arg: str | None) -> Path | None:
    from .config import CONTROL_ROOT
    from .report import latest_session

    if not arg:
        return latest_session(SESSIONS_DIR)
    for candidate in (Path(arg), CONTROL_ROOT / arg, SESSIONS_DIR / Path(arg).name):
        if (candidate / "wuerfe.csv").exists():
            return candidate
    return None


def cmd_auswertung(args: argparse.Namespace) -> int:
    session = _find_session(args.ordner)
    if session is None:
        print("Keine Sitzung gefunden. Ordner angeben, z. B. "
              "auswertung sitzungen\\2026-10-12_14-00-00_maschine")
        return 1
    print(f"Werte die Sitzung {session.name} aus ...")
    return _report(session, args, with_images=args.mit_bildern)


def cmd_simulation(args: argparse.Namespace) -> int:
    """Ganze Sitzung automatisch simulieren, mit Auswertung und Bildschirmfoto (für die Arbeit)."""
    from .aiming import AimController
    from .autorun import StepClock, run_automatic
    from .camera import SimulatedCamera
    from .link import ArduinoLink, SerialLog
    from .machine import Machine
    from .provenance import write_session_info
    from .simulator import SimulatedArduino
    from .station import Station
    from .throwlog import ThrowLog

    config = load_config(args.config)
    session_dir = _session_dir("simulation")
    sim = SimulatedArduino(config, time_factor=0)
    link = ArduinoLink(sim, config.axes, SerialLog(session_dir / "seriell.log"))
    link.drain()
    camera = SimulatedCamera(sim, config.aiming, session_dir, scatter_mm=args.streuung,
                             miss_probability=args.nicht_erkannt, seed=args.seed)
    write_session_info(session_dir, "simulation", config, camera,
                       {"streuungstest": args.streuungstest, "wuerfe": args.wuerfe, "automatisch": True})
    machine = Machine(link, config)
    machine.start()
    clock = StepClock()
    station = Station(machine, camera, config, ThrowLog(session_dir / "wuerfe.csv"), session_dir,
                      aim=AimController(config, scatter_test=args.streuungstest), show=False, clock=clock)
    print(f"Simuliere {args.wuerfe} Würfe ...")
    try:
        run_automatic(station, clock, args.wuerfe)
        from .camera import save_image

        for _ in range(200):                              # letzte Fahrt abwarten (Projektion aktuell)
            station.step(clock())
            if machine.idle and not station.aim_needed:
                break
            clock.t += 0.5
            time.sleep(0.005)
        station._image = camera.read()
        station.sound.enabled = config.sound              # Symbol wie im echten Fenster (stumm bleibt es trotzdem)
        save_image(session_dir / "fenster.png", station._draw(clock()))
    finally:
        machine.close()
    return _report(session_dir, args)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="dartcontrol", description="Steuerung der Dartwurfmaschine")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("ports", help="serielle Anschlüsse anzeigen").set_defaults(func=cmd_ports)

    p = sub.add_parser("verbinden", help="mit dem Arduino verbinden und Status abfragen (fährt nichts)")
    _add_common_args(p)
    p.set_defaults(func=cmd_verbinden)

    p = sub.add_parser("hochladen", help="Sketch aus dem Repository auf den Arduino laden (ohne Arduino-IDE)")
    p.add_argument("--config", metavar="DATEI", help="eigene Konfigurationsdatei")
    p.add_argument("--port", help="COM-Port des Arduino, z. B. COM3 (sonst automatisch)")
    p.add_argument("--nur-pruefen", action="store_true", help="nur kompilieren, nichts hochladen")
    p.set_defaults(func=cmd_hochladen)

    p = sub.add_parser("konsole", help="Befehle von Hand schicken, mit Protokoll")
    _add_common_args(p)
    p.set_defaults(func=cmd_konsole)

    p = sub.add_parser("maschine", help="Fenster: selbst zielen, auslösen, messen, nachstellen")
    _add_common_args(p, "alles simuliert: Arduino und Würfe auf einer gezeichneten Scheibe")
    p.add_argument("--sim-arduino", action="store_true",
                   help="nur den Arduino simulieren, echte Kamera")
    p.add_argument("--ohne-kamera", action="store_true", help="ohne Webcam und KI (nur Maschine)")
    p.add_argument("--seed", type=int, default=None, help="Zufallszahl der Simulation (wiederholbar)")
    p.add_argument("--neu-kalibrieren", action="store_true",
                   help="gespeicherte Kalibrierung nicht verwenden (Referenzschuss + Probeschüsse)")
    p.add_argument("--standardmasse", action="store_true",
                   help="Aufstellung nicht abfragen, die Standardmasse aus steuerung.yaml verwenden")
    p.add_argument("--streuungstest", type=int, default=0, metavar="N",
                   help="zuerst N Würfe mit gleicher Einstellung ohne Korrektur (misst die Streuung)")
    p.set_defaults(func=cmd_maschine)

    p = sub.add_parser("trichter", help="Trichterexperiment: Korrekturregeln vergleichen (Grafik)")
    p.add_argument("--streuung", type=float, default=12.0, help="Streuung der Maschine σ in mm (Standard 12)")
    p.add_argument("--start", type=float, default=60.0, help="so weit daneben ist der erste Wurf (mm)")
    p.add_argument("--wandern", type=float, default=1.0, help="Wandern pro Wurf in mm (rechte Grafik)")
    p.add_argument("--wuerfe", type=int, default=30, help="Würfe pro Sitzung")
    p.add_argument("--ausgabe", metavar="ORDNER", help="Ordner (Standard ergebnisse/trichterexperiment)")
    p.add_argument("--nicht-oeffnen", action="store_true", help="Ordner danach nicht im Explorer öffnen")
    p.set_defaults(func=cmd_trichter)

    p = sub.add_parser("auswertung", help="Grafiken und Kennzahlen einer Sitzung für die Arbeit")
    p.add_argument("ordner", nargs="?", help="Sitzungsordner (Standard: die neueste Sitzung)")
    p.add_argument("--mit-bildern", action="store_true", help="auch die Kontrollbilder der Kamera ablegen")
    p.add_argument("--nicht-oeffnen", action="store_true", help="Ordner danach nicht im Explorer öffnen")
    p.set_defaults(func=cmd_auswertung)

    p = sub.add_parser("simulation", help="ganze Sitzung automatisch simulieren, mit Auswertung")
    p.add_argument("--config", metavar="DATEI", help="eigene Konfigurationsdatei")
    p.add_argument("--wuerfe", type=int, default=30, help="Anzahl Würfe (Standard 30)")
    p.add_argument("--streuungstest", type=int, default=8, metavar="N", help="Streuungstest am Anfang (0 = keiner)")
    p.add_argument("--streuung", type=float, default=10.0, help="Streuung der simulierten Maschine in mm")
    p.add_argument("--nicht-erkannt", type=float, default=0.08, help="Anteil «Kein Dart erkannt» (0 bis 1)")
    p.add_argument("--seed", type=int, default=7, help="Zufallszahl (gleiche Zahl = gleiches Ergebnis)")
    p.add_argument("--nicht-oeffnen", action="store_true", help="Ordner danach nicht im Explorer öffnen")
    p.set_defaults(func=cmd_simulation)

    args = parser.parse_args(argv)
    return args.func(args)
