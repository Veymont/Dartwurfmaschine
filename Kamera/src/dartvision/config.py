"""Laden und Prüfen der Konfigurationsdatei (YAML)."""

from __future__ import annotations

import copy
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .geometry import BoardRings, field_center

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "standard.yaml"
# Einstellungen, die nur auf diesem PC gelten (z. B. die gewählte Kamera). Nicht im Repository.
LOCAL_CONFIG = PROJECT_ROOT / "config" / "lokal.yaml"
_LOCAL_HEADER = (
    "# Einstellungen nur für diesen PC (nicht im Repository). Ergänzt config/standard.yaml.\n"
    "# Das Programm schreibt hier z. B. die im Fenster «Kamera wählen» gewählte Kamera hinein.\n"
    "# webcam_index 0 = Kamera 1 im Auswahlfenster, 1 = Kamera 2 usw.\n"
    "# Datei löschen = beim nächsten Start wieder automatisch suchen bzw. fragen.\n"
)

SOURCES = ("webcam", "video", "folder", "synthetic")
BACKENDS = ("auto", "opencv", "onnxruntime", "directml", "torch")


@dataclass(frozen=True)
class CameraConfig:
    source: str
    webcam_index: int | None   # None = automatisch suchen (mehrere Kameras: Auswahlfenster)
    width: int
    height: int
    path: Path | None
    autofocus: bool | None = None
    focus: int | None = None
    exposure: float | None = None


@dataclass(frozen=True)
class ModelConfig:
    path: Path
    backend: str
    input_size: int
    two_pass: bool
    template: Path | None = None
    tta: int = 1          # Anzahl Varianten der Mehrfachauswertung (1 = aus)
    device: int | None = None   # Grafikkarte für directml (0 = erste)


@dataclass(frozen=True)
class SyntheticConfig:
    width: int
    height: int
    max_view_angle_deg: float
    slip_deg: float
    slip_mm: float
    point_noise_px: float
    point_dropout: float
    outlier_probability: float
    machine_offset_mm: tuple[float, float]
    machine_scatter_mm: float


@dataclass(frozen=True)
class Config:
    rings: BoardRings
    radius_mm: float                 # Radius der Doppelring-Aussenkante in mm
    bull_outer_score: int
    target_name: str                 # Ziel als Text, z. B. "BULL" oder "x=10 mm, y=0 mm"
    target: tuple[float, float]      # Ziel in normierten Koordinaten
    min_confidence: float            # für die Referenzpunkte
    min_tip_confidence: float        # für die Dartspitze
    color_check: bool                # Farbprüfung als Zweitmeinung
    refine: bool                     # Feinanpassung des Rasters mit der Durchschnittsscheibe
    position_sigma_mm: float         # typischer Messfehler pro Richtung (für die Feldwahrscheinlichkeit)
    min_reference_points: int
    ransac_threshold_mm: float
    camera: CameraConfig
    model: ModelConfig
    output_dir: Path
    synthetic: SyntheticConfig

    @property
    def ransac_threshold(self) -> float:
        """RANSAC-Schwelle in normierten Einheiten."""
        return self.ransac_threshold_mm / self.radius_mm


def _deep_merge(base: dict, override: dict) -> dict:
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def _resolve(path: str | None) -> Path | None:
    if path in (None, ""):
        return None
    p = Path(path)
    return p if p.is_absolute() else PROJECT_ROOT / p


def _read_yaml(path: Path) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"Konfigurationsdatei nicht gefunden: {path}")
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Die Konfigurationsdatei {path} hat kein gültiges Format.")
    return data


def parse_target(value: Any, rings: BoardRings, radius_mm: float) -> tuple[str, tuple[float, float]]:
    """Wandelt die Zielangabe (Feldname oder [x, y] in mm) in normierte Koordinaten um."""
    if isinstance(value, str):
        return value.strip().upper(), field_center(value, rings)
    if isinstance(value, (list, tuple)) and len(value) == 2:
        x_mm, y_mm = float(value[0]), float(value[1])
        return f"x={x_mm:g} mm, y={y_mm:g} mm", (x_mm / radius_mm, y_mm / radius_mm)
    raise ValueError("Das Ziel muss ein Feldname (z. B. T20) oder eine Liste [x, y] in mm sein.")


def _webcam_index(value: Any) -> int | None:
    """webcam_index: eine Zahl (0 = erste Kamera) oder auto bzw. leer = automatisch."""
    if value is None or (isinstance(value, str) and value.strip().lower() in ("auto", "")):
        return None
    index = int(value)
    if index < 0:
        raise ValueError("camera.webcam_index muss 0 oder grösser sein (oder auto).")
    return index


def save_local(updates: dict) -> Path:
    """Trägt Werte in config/lokal.yaml ein (bestehende Einträge bleiben erhalten)."""
    data = _read_yaml(LOCAL_CONFIG) if LOCAL_CONFIG.is_file() else {}
    data = _deep_merge(data, updates)
    LOCAL_CONFIG.write_text(_LOCAL_HEADER + yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
                            encoding="utf-8")
    return LOCAL_CONFIG


def load_config(path: str | Path | None = None, overrides: dict | None = None,
                use_local: bool = True) -> Config:
    """Lädt die Standardkonfiguration, darüber config/lokal.yaml (falls vorhanden, nur auf
    diesem PC), dann optional eine eigene Datei und Einzelwerte."""
    data = _read_yaml(DEFAULT_CONFIG)
    if use_local and LOCAL_CONFIG.is_file():
        data = _deep_merge(data, _read_yaml(LOCAL_CONFIG))
    if path is not None:
        data = _deep_merge(data, _read_yaml(Path(path)))
    if overrides:
        data = _deep_merge(data, overrides)

    try:
        board = data["board"]
        diameters = {k: float(v) for k, v in board["ring_diameters_mm"].items()}
        rings = BoardRings.from_diameters_mm(diameters)
        radius_mm = diameters["double_outer"] / 2
        target_name, target = parse_target(data["target"], rings, radius_mm)

        det = data["detection"]
        cam = data["camera"]
        syn = data["synthetic"]
        config = Config(
            rings=rings,
            radius_mm=radius_mm,
            bull_outer_score=int(board["bull_outer_score"]),
            target_name=target_name,
            target=target,
            min_confidence=float(det["min_confidence"]),
            min_tip_confidence=float(det.get("min_tip_confidence", det["min_confidence"])),
            color_check=bool(det.get("color_check", True)),
            refine=bool(det.get("refine", True)),
            position_sigma_mm=float(det.get("position_sigma_mm", 1.3)),
            min_reference_points=int(det["min_reference_points"]),
            ransac_threshold_mm=float(det["ransac_threshold_mm"]),
            camera=CameraConfig(
                source=str(cam["source"]).lower(),
                webcam_index=_webcam_index(cam.get("webcam_index")),
                width=int(cam["width"]),
                height=int(cam["height"]),
                path=_resolve(cam.get("path")),
                autofocus=None if cam.get("autofocus") is None else bool(cam["autofocus"]),
                focus=None if cam.get("focus") is None else int(cam["focus"]),
                exposure=None if cam.get("exposure") is None else float(cam["exposure"]),
            ),
            model=ModelConfig(
                path=_resolve(data["model"]["path"]),
                backend=str(data["model"]["backend"]).lower(),
                input_size=int(data["model"]["input_size"]),
                two_pass=bool(data["model"]["two_pass"]),
                template=_resolve(data["model"].get("template")),
                tta=int(data["model"].get("tta", 1)),
                device=None if data["model"].get("device") is None else int(data["model"]["device"]),
            ),
            output_dir=_resolve(data["output"]["directory"]),
            synthetic=SyntheticConfig(
                width=int(syn["width"]),
                height=int(syn["height"]),
                max_view_angle_deg=float(syn["max_view_angle_deg"]),
                slip_deg=float(syn["slip_deg"]),
                slip_mm=float(syn["slip_mm"]),
                point_noise_px=float(syn["point_noise_px"]),
                point_dropout=float(syn["point_dropout"]),
                outlier_probability=float(syn["outlier_probability"]),
                machine_offset_mm=tuple(float(v) for v in syn["machine_offset_mm"]),
                machine_scatter_mm=float(syn["machine_scatter_mm"]),
            ),
        )
    except KeyError as e:
        raise ValueError(f"In der Konfiguration fehlt der Eintrag {e}.") from e

    if config.camera.source not in SOURCES:
        raise ValueError(
            f"Unbekannte Bildquelle «{config.camera.source}». Erlaubt: {', '.join(SOURCES)}."
        )
    if config.model.backend not in BACKENDS:
        raise ValueError(
            f"Unbekanntes Backend «{config.model.backend}». Erlaubt: {', '.join(BACKENDS)}."
        )
    if config.min_reference_points < 4:
        raise ValueError("min_reference_points muss mindestens 4 sein.")
    if not (0.0 <= config.min_confidence <= 1.0 and 0.0 <= config.min_tip_confidence <= 1.0):
        raise ValueError("min_confidence und min_tip_confidence müssen zwischen 0 und 1 liegen.")
    return config
