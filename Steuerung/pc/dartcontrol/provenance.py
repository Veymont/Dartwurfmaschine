"""Herkunft festhalten: woher eine Sitzung, eine Grafik oder eine Zahl stammt.

Für die Arbeit muss bei jedem Ergebnis klar sein, ob es aus echten Würfen
oder aus einer Simulation stammt, mit welchen Einstellungen und mit welcher
Programmversion es entstanden ist. Jede Sitzung bekommt deshalb beim Start
eine Datei `sitzung.json`. Die Auswertung schreibt daraus eine `INFO.md`.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from .config import CONTROL_ROOT, ControlConfig

MODES = {
    "echt": "Echte Würfe mit der Dartwurfmaschine und der Kamera",
    "ohne-kamera": "Echte Maschine, aber ohne Kamera (keine Messung der Treffer)",
    "sim-arduino": "Simulierter Arduino (keine Bewegung), echte Kamera",
    "simulation": "SIMULATION: Arduino und Würfe vom Computer simuliert, keine echten Würfe",
}


def git_version() -> dict:
    """Commit und Branch des Programms (damit sich jedes Ergebnis einer Programmversion zuordnen lässt)."""
    def run(*args: str) -> str | None:
        try:
            out = subprocess.run(["git", *args], cwd=CONTROL_ROOT, capture_output=True, text=True, timeout=5)
            return out.stdout.strip() or None if out.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired):
            return None

    changed = run("status", "--porcelain", "--", str(CONTROL_ROOT / "pc" / "dartcontrol"))
    return {"commit": run("rev-parse", "--short", "HEAD"), "branch": run("branch", "--show-current"),
            "ungespeicherte_aenderungen": bool(changed)}


def write_session_info(session_dir: Path, mode: str, config: ControlConfig, camera=None,
                       extra: dict | None = None) -> dict:
    info = {
        "zeit": datetime.now().isoformat(timespec="seconds"),
        "modus": mode,
        "beschreibung": MODES.get(mode, mode),
        "befehl": "python -m dartcontrol " + " ".join(sys.argv[1:]),
        "programm": git_version(),
        "einstellungen": {
            "zielen": asdict(config.aiming),
            "waechter": asdict(config.guard),
            "countdown_s": config.countdown_seconds,
            "wartezeit_vor_messung_s": config.camera.settle_seconds,
        },
    }
    from .setup_prompt import setup_record

    info["aufstellung"] = setup_record(config)                     # Standard oder beim Start eingegeben
    if camera is not None and hasattr(camera, "true_a"):          # simulierte Kamera
        info["simulierte_maschine"] = {
            "A_mm_pro_grad": camera.true_a.round(2).tolist(),
            "c_mm": camera.true_c.round(1).tolist(),
            "tilt_kruemmung_mm_pro_grad2": camera.tilt_curvature,
            "streuung_mm": camera.scatter,
            "anteil_nicht_erkannt": camera.miss_probability,
            "seed": getattr(camera, "seed", None),
        }
    elif camera is not None and hasattr(camera, "config"):        # echte Kamera
        model = camera.config.model
        info["kamera"] = {"modell": model.path.name, "backend": model.backend,
                          "mehrfachauswertung": model.tta, "geraet": camera.device_text()}
    if extra:
        info.update(extra)
    session_dir.mkdir(parents=True, exist_ok=True)
    (session_dir / "sitzung.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    return info
