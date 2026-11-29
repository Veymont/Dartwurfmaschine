"""Aufstellung beim Start: Gelten die Standardmasse, oder gebe ich eigene ein?

Die Maschine selbst ändert sich nur bei einem Umbau (Dartspitze über der
Basis steht fest in steuerung.yaml). Die Aufstellung dagegen kann sich jedes
Mal ändern: wie hoch die Basis über dem Boden steht, wie weit die Scheibe weg
ist und wie hoch das Bull hängt. Deshalb fragt «maschine» beim Start im
Terminal nach (Wunsch vom 15.11.2026). Die Eingabe gilt nur für diese Sitzung;
die Standardmasse in steuerung.yaml bleiben, wie sie sind.

Aus der Aufstellung und der Spitzenhöhe rechnet config.apply_setup die
Bull-Höhe über der Dartspitze für die Physik.

Seit 29.11.2026 prüft das Programm danach, ob die Maschine für ihren
Tilt-Bereich passend hoch steht (Tilt geht nur noch bis 11°). Braucht der
obere oder untere Probeschuss laut Rechnung mehr Tilt, als erlaubt ist, warnt
es, nennt eine passende Höhe der Basis und fragt, ob die Werte stimmen.
"""

from __future__ import annotations

import re
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from .config import CONTROL_ROOT, ControlConfig, Setup, apply_setup, bull_above_tip
from .physics import bull_guess

# (Feld, Bezeichnung, Zusatz in der Übersicht, wie man misst, kleinster und grösster plausibler Wert in m)
FIELDS = (
    ("base_height_m", "Boden bis Unterseite Basis", "",
     "senkrecht vom Boden bis zur Unterseite der Bodenplatte (PanTilt_Base2)", 0.30, 2.00),
    ("distance_m", "Dartspitze bis Scheibe", " (waagrecht, Schlitten vorne)",
     "waagrecht von der Dartspitze (Schlitten vorne, Dart aufgelegt) bis zur Scheibenfläche; "
     "am einfachsten beide Punkte mit einem Lot auf dem Boden markieren und dort messen", 1.00, 4.00),
    ("bull_height_m", "Bullmitte über Boden", "",
     "senkrecht vom Boden bis zur Mitte des Bulls", 1.00, 2.50),
)
STANDARD_ANSWERS = {"", "s", "standard", "standart", "std"}
OWN_ANSWERS = {"e", "eigene", "eigen", "n", "nein"}
TOLERANCE_M = 0.01           # ab so viel Unterschied zur Kalibrierung: Warnung
HEIGHT_MARGIN_DEGREES = 0.5  # Probeschüsse sollen so weit innerhalb der Tilt-Grenzen liegen
YES_ANSWERS = {"j", "ja", "y", "yes"}
NO_ANSWERS = {"n", "nein", "no", "e", "eigene"}

_LENGTH = re.compile(r"^([0-9]+(?:[.,][0-9]*)?)\s*(mm|cm|m)?$")
_UNIT = {"mm": 1000.0, "cm": 100.0, "m": 1.0}


def parse_length(text: str) -> float | None:
    """Länge in m aus einer Eingabe wie «82,5», «82.5 cm», «820 mm» oder «0.82 m» (ohne Einheit: cm)."""
    m = _LENGTH.match(text.strip().lower())
    if not m:
        return None
    return float(m.group(1).replace(",", ".")) / _UNIT[m.group(2) or "cm"]


def cm(meters: float) -> str:
    """0.825 → «82,5 cm» (Schweizer Schreibweise mit Komma)."""
    return f"{meters * 100:.1f}".replace(".", ",") + " cm"


def summary_lines(config: ControlConfig) -> list[str]:
    s, a = config.setup, config.aiming
    tip = s.base_height_m + config.tip_height_above_base_m
    return [f"Aufstellung ({s.source}):",
            *(f"  {label + ':':<28}{cm(getattr(s, key)):>10}{extra}" for key, label, extra, *_ in FIELDS),
            f"  {'Dartspitze über Boden:':<28}{cm(tip):>10} (bei Tilt {a.tip_reference_tilt_degrees:g}° ab Klick)",
            f"  {'Bull über der Dartspitze:':<28}{cm(a.bull_height_m):>10} (gerechnet)"]


def needed_tilt(config: ControlConfig, height_above_bull_m: float) -> float:
    """Tilt (ab Klick), den die Physik für einen Punkt so hoch über dem Bull braucht (unerreichbar: inf)."""
    a = config.aiming
    try:
        return bull_guess(a.distance_m, a.bull_height_m + height_above_bull_m, a.speed_m_s, a.pan_center_degrees,
                          a.tilt_level_degrees, a.tilt_kick_degrees, a.tip_rise_m_per_degree,
                          a.tip_reference_tilt_degrees).tilt_degrees
    except ValueError:
        return float("inf")


def _probe_heights(config: ControlConfig) -> tuple[float, float]:
    """Höchster und tiefster Zielpunkt der Kalibrierung über dem Bull (m); ohne Probeschüsse nur das Bull."""
    ys = [y / 1000 for _, y in config.aiming.probe_targets_mm] + [0.0]
    return max(ys), min(ys)


def height_problem(config: ControlConfig) -> str | None:
    """«zu tief» / «zu hoch», wenn die Probeschüsse laut Rechnung nicht in den Tilt-Bereich passen, sonst None."""
    top, bottom = _probe_heights(config)
    if needed_tilt(config, top) > config.tilt.max_degrees - HEIGHT_MARGIN_DEGREES:
        return "zu tief"
    if needed_tilt(config, bottom) < config.tilt.min_degrees + HEIGHT_MARGIN_DEGREES:
        return "zu hoch"
    return None


def good_base_heights(config: ControlConfig, step_m: float = 0.005) -> tuple[float, float] | None:
    """Bereich der Basishöhe (m), in dem alle Probeschüsse in den Tilt-Bereich passen (bei sonst gleicher Aufstellung)."""
    good = []
    low, high = FIELDS[0][4], FIELDS[0][5]
    for i in range(int(round((high - low) / step_m)) + 1):
        base = round(low + i * step_m, 3)
        if height_problem(apply_setup(config, replace(config.setup, base_height_m=base))) is None:
            good.append(base)
    return (min(good), max(good)) if good else None


def _deg(value: float) -> str:
    """14.04 → «14,0°» (Schweizer Schreibweise mit Komma)."""
    return f"{value:.1f}".replace(".", ",") + "°"


def height_warning(config: ControlConfig, problem: str) -> list[str]:
    top, bottom = _probe_heights(config)
    if problem == "zu tief":
        what = (f"Für den oberen Probeschuss ({top * 1000:.0f} mm über dem Bull) braucht sie laut Rechnung etwa "
                f"{_deg(needed_tilt(config, top))} Tilt, erlaubt sind höchstens {config.tilt.max_degrees:g}°.")
    else:
        what = (f"Für den unteren Probeschuss ({-bottom * 1000:.0f} mm unter dem Bull) braucht sie laut Rechnung "
                f"etwa {_deg(needed_tilt(config, bottom))} Tilt, erlaubt sind mindestens {config.tilt.min_degrees:g}°.")
    lines = ["", f"ACHTUNG: Die Maschine steht wahrscheinlich {problem}. {what}"]
    good = good_base_heights(config)
    if good:
        lines.append(f"Passend wäre eine Basis zwischen ca. {cm(good[0])} und {cm(good[1])} über dem Boden "
                     f"(jetzt {cm(config.setup.base_height_m)}). Die Rechnung ist eine Schätzung (Ruck beim "
                     "Abschuss aus einem Schuss geschätzt), am besten in der Mitte dieses Bereichs.")
    else:
        lines.append("Mit diesem Abstand und dieser Bull-Höhe passt keine Höhe der Basis. Abstand und Bull prüfen.")
    return lines


def ask_setup(default: Setup, ask=input, say=print) -> Setup:
    """Fragt im Terminal, ob die Standardmasse gelten; sonst jeden Wert einzeln."""
    say("")
    say("Aufstellung – gelten die Standardmasse?")
    for key, label, extra, *_ in FIELDS:
        say(f"  {label + ':':<28}{cm(getattr(default, key)):>10}{extra}")
    while True:
        answer = ask("[s] Standard   [e] eigene Werte eingeben: ").strip().lower()
        if answer in STANDARD_ANSWERS:
            return replace(default, source="Standard")
        if answer in OWN_ANSWERS:
            return _ask_values(default, ask, say)
        say("Bitte s (Standard, auch Enter) oder e (eigene Werte) eingeben.")


def _ask_values(default: Setup, ask, say) -> Setup:
    values = {}
    say("Eingabe in cm (z. B. 82,5), oder mit Einheit (820 mm, 0.82 m). Enter = Wert in Klammern.")
    for key, label, _, how, low, high in FIELDS:
        standard = getattr(default, key)
        say(f"  So messen: {how}.")
        while True:
            text = ask(f"  {label} [{cm(standard)}]: ").strip()
            if not text:
                values[key] = standard
                break
            value = parse_length(text)
            if value is None:
                say("  Nicht verstanden. Beispiele: 82,5  oder  820 mm  oder  0.82 m")
                continue
            if not low <= value <= high:
                say(f"  {cm(value)} ist unplausibel (erwartet {low * 100:.0f} bis {high * 100:.0f} cm). "
                    "Bitte nochmals messen.")
                continue
            values[key] = value
            break
    return Setup(**values, source="eingegeben")


def choose_setup(config: ControlConfig, interactive: bool, reason: str = "", ask=input, say=print) -> ControlConfig:
    """Aufstellung für diese Sitzung: abfragen (interactive) oder die Standardmasse nehmen.

    Danach Prüfung der Höhe (29.11.2026): Passt die Aufstellung nicht zum Tilt-Bereich, folgt eine Warnung
    und (interaktiv) die Frage, ob die Werte stimmen. «n» = Werte neu eingeben, «j» = trotzdem so weiter.
    """
    base = config
    if interactive:
        try:
            setup = ask_setup(config.setup, ask, say)
        except EOFError:                       # Eingabe geschlossen: lieber Standard als raten
            setup = replace(config.setup, source="Standard")
            say("Keine Eingabe möglich, nehme die Standardmasse.")
            interactive = False
    else:
        setup = replace(config.setup, source="Standard")
        say(f"Aufstellung: Standardmasse aus steuerung.yaml{f' ({reason})' if reason else ''}.")
    config = apply_setup(base, setup)
    while (problem := height_problem(config)) is not None:
        for line in height_warning(config, problem):
            say(line)
        if not interactive:
            break
        try:
            answer = _ask_sure(ask, say)
        except EOFError:
            break
        if answer:
            say("Gut, die Werte bleiben so. Die Probeschüsse zeigen, wo die Maschine wirklich trifft.")
            break
        try:
            setup = _ask_values(setup, ask, say)
        except EOFError:
            break
        config = apply_setup(base, setup)
    for line in summary_lines(config):
        say(line)
    return config


def _ask_sure(ask, say) -> bool:
    """True = Werte stimmen (trotzdem weiter), False = neu eingeben."""
    while True:
        answer = ask("Bist du sicher, dass die Werte stimmen? [j] ja, so weiter   [n] nein, neu eingeben: ")
        answer = answer.strip().lower()
        if answer in YES_ANSWERS:
            return True
        if answer in NO_ANSWERS:
            return False
        say("Bitte j (ja, so weiter) oder n (nein, Werte neu eingeben) eingeben.")


def setup_record(config: ControlConfig) -> dict:
    """Aufstellung für Sitzungsdaten und Kalibrierung (Längen in m)."""
    s, a = config.setup, config.aiming
    return {"boden_bis_basis_m": s.base_height_m, "dartspitze_bis_scheibe_m": s.distance_m,
            "bullmitte_ueber_boden_m": s.bull_height_m, "quelle": s.source,
            "dartspitze_ueber_basis_m": config.tip_height_above_base_m,
            "bull_ueber_dartspitze_m": round(bull_above_tip(s, config.tip_height_above_base_m), 4),
            "bei_tilt_grad": a.tip_reference_tilt_degrees}


def retire_old_calibration(path: Path, saved: dict, config: ControlConfig, aside: Path | None = None,
                           say=print) -> dict | None:
    """Kalibrierung von einer anderen Mechanik nicht verwenden (z. B. vor dem Wellenflansch am 15.11.2026).

    Nicht löschen, sondern nach Steuerung/aussortiert verschieben. Gibt die Kalibrierung zurück, wenn sie
    zur jetzigen Mechanik passt, sonst None (dann kalibriert die Maschine neu).
    """
    if saved.get("mechanik") == config.mechanics_since:
        return saved
    aside = aside or CONTROL_ROOT / "aussortiert"
    aside.mkdir(parents=True, exist_ok=True)
    target = aside / f"{path.stem}_alte_mechanik_{datetime.now():%Y-%m-%d_%H-%M-%S}.json"
    path.replace(target)
    say(f"Die gespeicherte Kalibrierung vom {saved.get('zeit', '?')} stammt von einer älteren Mechanik "
        f"(diese gilt seit {config.mechanics_since}) und wird nicht verwendet. Verschoben nach {target}. "
        "Die Maschine kalibriert neu.")
    return None


def setup_differences(saved: dict | None, config: ControlConfig) -> list[str]:
    """Was an der Aufstellung anders ist als bei der gespeicherten Kalibrierung (mehr als ca. 1 cm)."""
    if not saved:
        return []
    current = setup_record(config)
    out = []
    for key, label in (("boden_bis_basis_m", "Boden bis Basis"), ("dartspitze_bis_scheibe_m", "Dartspitze bis Scheibe"),
                       ("bullmitte_ueber_boden_m", "Bullmitte über Boden")):
        before = saved.get(key)
        if before is not None and abs(float(before) - current[key]) > TOLERANCE_M:
            out.append(f"{label}: bei der Kalibrierung {cm(float(before))}, jetzt {cm(current[key])}")
    return out
