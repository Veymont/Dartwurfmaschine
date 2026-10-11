"""Einstellungen der Steuerung laden (Datei Steuerung/pc/steuerung.yaml)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import yaml

PC_DIR = Path(__file__).resolve().parents[1]           # Steuerung/pc
CONTROL_ROOT = PC_DIR.parent                            # Steuerung
DEFAULT_CONFIG = PC_DIR / "steuerung.yaml"
LOCAL_CONFIG = PC_DIR / "lokal.yaml"                    # nur für einen bestimmten PC, nicht im Repository
SKETCH = CONTROL_ROOT / "arduino" / "Dartmaschine_Homing" / "Dartmaschine_Homing.ino"
SESSIONS_DIR = CONTROL_ROOT / "sitzungen"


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

    @property
    def min_steps(self) -> int:
        """Untere Grenze in Schritten (im Sketch aufgerundet)."""
        return math.ceil(self.min_degrees * self.steps_per_degree)

    @property
    def max_steps(self) -> int:
        """Obere Grenze in Schritten (im Sketch abgerundet)."""
        return math.floor(self.max_degrees * self.steps_per_degree)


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
class ControlConfig:
    port: str | None          # None = automatisch suchen
    baudrate: int
    pan: AxisSpec
    tilt: AxisSpec
    camera: CameraSettings = CameraSettings(None, None, 1.5, True)
    countdown_seconds: float = 3.0
    jog: JogSettings = JogSettings(0.225, 0.1, 1.0, 1.0)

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
    return ControlConfig(
        port=None if port.lower() == "auto" else port,
        baudrate=int(raw["arduino"]["baudrate"]),
        pan=_axis("Pan", raw["axes"]["pan"]),
        tilt=_axis("Tilt", raw["axes"]["tilt"]),
        camera=CameraSettings(
            config=cam.get("config") or None,
            model_dir=Path(cam["model_dir"]) if cam.get("model_dir") else None,
            settle_seconds=float(cam["settle_seconds"]),
            check_empty_board=bool(cam["check_empty_board"]),
        ),
        countdown_seconds=float(raw["fire"]["countdown_seconds"]),
        jog=JogSettings(float(jog["pan_fine"]), float(jog["tilt_fine"]),
                        float(jog["pan_coarse"]), float(jog["tilt_coarse"])),
    )
