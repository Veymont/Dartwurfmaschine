"""Einstellungen der Steuerung laden (Datei Steuerung/pc/steuerung.yaml)."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from pathlib import Path

import yaml

PC_DIR = Path(__file__).resolve().parents[1]           # Steuerung/pc
CONTROL_ROOT = PC_DIR.parent                            # Steuerung
DEFAULT_CONFIG = PC_DIR / "steuerung.yaml"
LOCAL_CONFIG = PC_DIR / "lokal.yaml"                    # nur für einen bestimmten PC, nicht im Repository
CALIBRATION_FILE = PC_DIR / "kalibrierung.json"        # zuletzt gelernte Kalibrierung, nicht im Repository
SKETCH = CONTROL_ROOT / "arduino" / "Dartmaschine_Homing" / "Dartmaschine_Homing.ino"
SESSIONS_DIR = CONTROL_ROOT / "sitzungen"


# Ganze Grenzen wie 18 Grad x 4.4444444 = 79.99999992 sind auf dem Arduino (float) 80.000005:
# ceil/floor deshalb mit kleiner Toleranz, damit Python und Sketch dieselbe Schrittzahl erhalten.
ROUND_EPS = 1e-4


def sketch_constant(name: str, default: float) -> float:
    """Zahl aus dem Arduino-Sketch lesen (z. B. SERVO_HALTEN), damit PC und Sketch nicht auseinanderlaufen.

    Fehlt der Sketch oder die Konstante, gilt `default`.
    """
    import re

    try:
        m = re.search(rf"\b{name}\s*=\s*(-?[\d.]+)", SKETCH.read_text(encoding="utf-8"))
    except OSError:
        return default
    return float(m.group(1)) if m else default


def arduino_lround(value: float) -> int:
    """Rundet wie lround() auf dem Arduino: .5 immer von null weg."""
    return int(math.copysign(math.floor(abs(value) + 0.5), value))


@dataclass(frozen=True)
class AxisSpec:
    name: str                 # "Pan" oder "Tilt", so wie in den Meldungen des Arduino
    steps_per_degree: float
    min_degrees: float
    max_degrees: float
    start_degrees: float

    def to_steps(self, degrees: float) -> int:
        """Mikroschritte, auf die der Arduino einen Winkel rundet."""
        return arduino_lround(degrees * self.steps_per_degree)

    def to_degrees(self, steps: int) -> float:
        return steps / self.steps_per_degree

    def reachable_steps(self, degrees: float) -> int:
        """Schritte, auf denen der Arduino bei «pa/ta degrees» wirklich stehen bleibt.

        Wie im Sketch: auf Schritte runden, dann auf die Grenzen kürzen (die
        untere Grenze ist aufgerundet, z. B. Pan 1.0 Grad = 4.44 -> 5 Schritte).
        """
        return min(max(self.to_steps(degrees), self.min_steps), self.max_steps)

    @property
    def min_steps(self) -> int:
        """Untere Grenze in Schritten (im Sketch aufgerundet)."""
        return math.ceil(self.min_degrees * self.steps_per_degree - ROUND_EPS)

    @property
    def max_steps(self) -> int:
        """Obere Grenze in Schritten (im Sketch abgerundet)."""
        return math.floor(self.max_degrees * self.steps_per_degree + ROUND_EPS)


@dataclass(frozen=True)
class CameraSettings:
    config: str | None        # zusätzliche Konfiguration des Kamerateils (relativ zu dessen Projektordner)
    model_dir: Path | None    # Ordner mit den Modellen, None = Standard des Kamerateils
    settle_seconds: float     # Wartezeit nach dem Auslösen bis zur Messung
    check_empty_board: bool   # vor dem Auslösen prüfen, ob noch ein Dart steckt (nur Warnung)


@dataclass(frozen=True)
class JogSettings:
    pan_fine: float
    tilt_fine: float
    pan_coarse: float
    tilt_coarse: float


@dataclass(frozen=True)
class Setup:
    """Aufstellung: wie die Maschine vor der Scheibe steht (Abschnitt setup, beim Start abgefragt)."""
    base_height_m: float = 0.820          # Boden bis Unterseite Basis
    distance_m: float = 2.37              # Dartspitze bis Scheibenfläche, waagrecht, Schlitten vorne
    bull_height_m: float = 1.730          # Bullmitte über Boden
    source: str = "Standard"              # «Standard» (steuerung.yaml) oder «eingegeben» (beim Start)


@dataclass(frozen=True)
class AimSettings:
    """Zielen und Nachstellen (Abschnitte machine, setup und aiming in steuerung.yaml)."""
    distance_m: float = 2.37              # aus der Aufstellung
    bull_height_m: float = 0.685          # Bull über der Dartspitze bei tip_reference_tilt_degrees (gerechnet)
    tip_reference_tilt_degrees: float = 11.0   # Tilt (ab Klick), bei dem die Spitzenhöhe gemessen ist
    tip_rise_m_per_degree: float = 0.0034      # so viel steigt die Dartspitze pro Grad Tilt
    speed_m_s: float = 10.0
    pan_center_degrees: float = 5.5
    tilt_level_degrees: float = 2.2
    tilt_kick_degrees: float = 0.0        # so viel steiler fliegt der Dart als eingestellt (Ruck beim Abschuss)
    pan_sign: int = 1                     # +1: Pan + verschiebt den Treffer nach rechts (Annahme)
    probe_targets_mm: tuple = ((80.0, 0.0), (0.0, 100.0), (-80.0, 0.0), (0.0, -100.0))
    prior_sigma_a: float = 15.0
    scatter_guess_mm: float = 15.0
    start_uncertainty_mm: float = 60.0
    min_gain: float = 0.2
    outlier_sigma: float = 4.0
    outlier_min_mm: float = 40.0

    def bull_above_tip(self, tilt_degrees: float | None = None) -> float:
        """Bull über der Dartspitze (m); mit tilt_degrees: Spitze dem Tilt entsprechend höher oder tiefer."""
        if tilt_degrees is None:
            return self.bull_height_m
        return self.bull_height_m - self.tip_rise_m_per_degree * (tilt_degrees - self.tip_reference_tilt_degrees)


@dataclass(frozen=True)
class GuardSettings:
    """Schrittverlust-Wächter (Abschnitt guard)."""
    every_throws: int = 10
    axes: tuple = ("Pan",)
    after_outlier: bool = True


@dataclass(frozen=True)
class ControlConfig:
    port: str | None          # None = automatisch suchen
    baudrate: int
    pan: AxisSpec
    tilt: AxisSpec
    camera: CameraSettings = CameraSettings(None, None, 1.5, True)
    countdown_seconds: float = 3.0
    motors_off_after_shot: bool = False   # nach dem Schuss stromlos, Enter = einschalten und Referenzfahrt
    pan_approach_degrees: float = 0.0     # Pan immer von unten (minus) anfahren: so weit vorher unterfahren
    jog: JogSettings = JogSettings(0.225, 0.1, 1.0, 1.0)
    aiming: AimSettings = AimSettings()
    guard: GuardSettings = GuardSettings()
    fullscreen: bool = False
    sound: bool = True
    setup: Setup = Setup()                # Aufstellung (Standard aus steuerung.yaml oder beim Start eingegeben)
    tip_height_above_base_m: float = 0.225   # Dartspitze über Unterseite Basis bei tip_reference_tilt_degrees
    mechanics_since: str = ""             # Stand der Mechanik; ältere Kalibrierungen werden nicht verwendet

    @property
    def axes(self) -> dict[str, AxisSpec]:
        return {"Pan": self.pan, "Tilt": self.tilt}


def _merge(base: dict, extra: dict) -> dict:
    out = dict(base)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def _axis(name: str, raw: dict) -> AxisSpec:
    try:
        return AxisSpec(name, float(raw["steps_per_degree"]), float(raw["min_degrees"]),
                        float(raw["max_degrees"]), float(raw["start_degrees"]))
    except KeyError as e:
        raise ValueError(f"In der Konfiguration fehlt bei der Achse {name} der Wert {e}.") from e


def load_config(path: str | Path | None = None, use_local: bool = True) -> ControlConfig:
    """Lädt steuerung.yaml, dann lokal.yaml (falls vorhanden) und eine eigene Datei."""
    with open(DEFAULT_CONFIG, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    extra = [LOCAL_CONFIG] if use_local and LOCAL_CONFIG.exists() else []
    if path is not None:
        extra.append(Path(path))
    for p in extra:
        with open(p, encoding="utf-8") as f:
            raw = _merge(raw, yaml.safe_load(f) or {})
    port = str(raw["arduino"]["port"]).strip()
    cam = raw["camera"]
    jog = raw["jog"]
    config = ControlConfig(
        port=None if port.lower() == "auto" else port,
        baudrate=int(raw["arduino"]["baudrate"]),
        pan=_axis("Pan", raw["axes"]["pan"]),
        pan_approach_degrees=float(raw["axes"]["pan"].get("approach_from_below_degrees", 0.0)),
        tilt=_axis("Tilt", raw["axes"]["tilt"]),
        camera=CameraSettings(
            config=cam.get("config") or None,
            model_dir=Path(cam["model_dir"]) if cam.get("model_dir") else None,
            settle_seconds=float(cam["settle_seconds"]),
            check_empty_board=bool(cam["check_empty_board"]),
        ),
        countdown_seconds=float(raw["fire"]["countdown_seconds"]),
        motors_off_after_shot=bool(raw["fire"].get("motors_off_after_shot", False)),
        jog=JogSettings(float(jog["pan_fine"]), float(jog["tilt_fine"]),
                        float(jog["pan_coarse"]), float(jog["tilt_coarse"])),
        aiming=_aiming(raw["machine"], raw["aiming"]),
        guard=GuardSettings(
            every_throws=int(raw["guard"]["every_throws"]),
            axes=tuple(str(a).capitalize() for a in raw["guard"]["axes"] or []),
            after_outlier=bool(raw["guard"]["after_outlier"]),
        ),
        fullscreen=bool(raw["window"]["fullscreen"]),
        sound=bool(raw["window"].get("sound", True)),
    )
    machine = raw["machine"]
    setup = Setup(base_height_m=float(raw["setup"]["base_height_m"]), distance_m=float(raw["setup"]["distance_m"]),
                  bull_height_m=float(raw["setup"]["bull_height_m"]))
    config = replace(config, tip_height_above_base_m=float(machine["tip_height_above_base_m"]),
                     mechanics_since=str(machine.get("mechanics_since", "")))
    return apply_setup(config, setup)


def bull_above_tip(setup: Setup, tip_height_above_base_m: float) -> float:
    """Bull über der Dartspitze (m) = Bullmitte über Boden − (Basis über Boden + Spitze über Basis)."""
    return setup.bull_height_m - (setup.base_height_m + tip_height_above_base_m)


def apply_setup(config: ControlConfig, setup: Setup) -> ControlConfig:
    """Einstellungen mit einer Aufstellung: Abstand und Bull-Höhe für die Physik daraus rechnen.

    Die Standardmasse in steuerung.yaml ändern sich dadurch nicht.
    """
    aiming = replace(config.aiming, distance_m=setup.distance_m,
                     bull_height_m=bull_above_tip(setup, config.tip_height_above_base_m))
    return replace(config, setup=setup, aiming=aiming)


def _aiming(machine: dict, aiming: dict) -> AimSettings:
    return AimSettings(
        tip_reference_tilt_degrees=float(machine["tip_height_reference_tilt_degrees"]),
        tip_rise_m_per_degree=float(machine["tip_rise_m_per_degree"]),
        speed_m_s=float(machine["launch_speed_m_s"]),
        pan_center_degrees=float(machine["pan_center_degrees"]),
        tilt_level_degrees=float(machine["tilt_level_degrees"]),
        tilt_kick_degrees=float(machine.get("tilt_kick_degrees", 0.0)),
        pan_sign=1 if int(machine["pan_sign"]) >= 0 else -1,
        probe_targets_mm=tuple((float(x), float(y)) for x, y in aiming["probe_targets_mm"] or []),
        prior_sigma_a=float(aiming["prior_sigma_mm_per_degree"]),
        scatter_guess_mm=float(aiming["scatter_guess_mm"]),
        start_uncertainty_mm=float(aiming["start_uncertainty_mm"]),
        min_gain=float(aiming["min_gain"]),
        outlier_sigma=float(aiming["outlier_sigma"]),
        outlier_min_mm=float(aiming["outlier_min_mm"]),
    )
