"""Zielen und Nachstellen: was die Maschine selbst entscheidet.

Ablauf (Wunsch: die Maschine macht alles selbst, ich lade nur und gebe frei):

1. **Referenzschuss** immer aufs Bull, mit den Startwerten aus der Physik.
2. **Probeschüsse:** Die Maschine zielt nacheinander auf Punkte rund um das
   Bull (rechts, oben, links, unten). Nach jedem Schuss rechnet sie das
   Modell neu (kleinste Quadrate). So lernt sie, wie viele mm ein Grad
   ausmacht und in welche Richtung Pan dreht.
3. **Zielen:** Ziel ist das Bull oder der Punkt, den ich ins Kamerabild
   klicke. Nach jedem Wurf wird nachgestellt (Variante B3+ aus
   docs/Korrekturrechnung.md): c ← c + g · Fehler mit g = max(1/n, g_min).

Ausreisser (Fehler viel grösser als die Streuung) werden nicht blind
übernommen: Beim ersten Mal wird nicht korrigiert und gewarnt. Kommt gleich
danach wieder ein Ausreisser, hat sich wohl wirklich etwas verändert, und
er wird übernommen.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum

import numpy as np

from .config import AimSettings, ControlConfig
from .model import AimModel, Shot
from .physics import PhysicsGuess, bull_guess


class AimPhase(Enum):
    REFERENCE = "Referenzschuss"
    PROBE = "Probeschuss"
    AIM = "Zielen"


@dataclass
class Correction:
    """Was nach einem Wurf gelernt wurde (für Anzeige und Protokoll)."""
    text: str
    phase: str
    predicted: tuple[float, float] | None = None
    error: tuple[float, float] | None = None
    gain: float | None = None
    outlier: bool = False


def build_model(settings: AimSettings) -> tuple[AimModel, PhysicsGuess]:
    guess = bull_guess(settings.distance_m, settings.bull_height_m, settings.speed_m_s,
                       settings.pan_center_degrees, settings.tilt_level_degrees)
    a_prior = np.array([[settings.pan_sign * guess.side_mm_per_degree, 0.0],
                        [0.0, guess.height_mm_per_degree]])
    model = AimModel(a_prior, (guess.pan_degrees, guess.tilt_degrees), settings.prior_sigma_a,
                     settings.scatter_guess_mm, settings.start_uncertainty_mm)
    return model, guess


class AimController:
    BULL = ("BULL", (0.0, 0.0))

    def __init__(self, config: ControlConfig, settings: AimSettings | None = None,
                 saved: dict | None = None):
        self.config = config
        self.settings = settings or config.aiming
        self.user_target = self.BULL
        self.all_shots: list[tuple[Shot, bool]] = []    # (Wurf, als Ausreisser verworfen)
        self.recalibrate()
        if saved:
            self.load(saved)

    def recalibrate(self) -> None:
        """Von vorne: Physik-Startwerte, Referenzschuss, Probeschüsse."""
        self.model, self.guess = build_model(self.settings)
        self.phase = AimPhase.REFERENCE
        self.probe_index = 0
        self.calibration_shots: list[Shot] = []
        self.skip_probes = False                # True mit gespeicherter Kalibrierung
        self.loaded_from: str | None = None     # Zeitpunkt der gespeicherten Kalibrierung
        self._last_outlier: tuple[float, float] | None = None   # Fehler des letzten Ausreissers
        self._aim_errors: list[tuple[float, float]] = []        # Fehler beim Zielen (für die Streuung)

    # --- Kalibrierung merken ---

    def load(self, saved: dict) -> None:
        """Gespeicherte Kalibrierung: A gilt weiter, nur ein Referenzschuss bestimmt c neu."""
        self.model.load(saved["modell"])
        self.skip_probes = True
        self.loaded_from = saved.get("zeit", "?")

    def snapshot(self) -> dict | None:
        """Kalibrierung zum Speichern (erst wenn sie fertig ist)."""
        if self.phase != AimPhase.AIM:
            return None
        from datetime import datetime

        return {"zeit": datetime.now().isoformat(timespec="minutes"), "modell": self.model.to_dict()}

    # --- Ziel ---

    @property
    def target(self) -> tuple[str, tuple[float, float]]:
        if self.phase == AimPhase.REFERENCE:
            return self.BULL
        if self.phase == AimPhase.PROBE:
            x, y = self.settings.probe_targets_mm[self.probe_index]
            return f"Probe {self.probe_index + 1}", (x, y)
        return self.user_target

    def phase_text(self) -> str:
        if self.phase == AimPhase.PROBE:
            return f"Probeschuss {self.probe_index + 1} von {len(self.settings.probe_targets_mm)}"
        if self.phase == AimPhase.REFERENCE:
            if self.loaded_from:
                return f"Referenzschuss aufs Bull (gespeicherte Kalibrierung vom {self.loaded_from})"
            return "Referenzschuss aufs Bull (Startwerte aus der Physik)"
        return "Zielen"

    def set_user_target(self, name: str, xy_mm: tuple[float, float]) -> str:
        self.user_target = (name, (float(xy_mm[0]), float(xy_mm[1])))
        if self.phase != AimPhase.AIM:
            return f"Ziel {name} gemerkt, gilt nach der Kalibrierung."
        return f"Neues Ziel: {name}"

    def aim(self) -> tuple[float, float, str | None]:
        """Winkel für das aktuelle Ziel, auf die Grenzen beschränkt (mit Hinweis)."""
        pan, tilt = self.model.angles_for(self.target[1])
        pan_spec, tilt_spec = self.config.pan, self.config.tilt
        clamped_pan = min(max(pan, pan_spec.min_degrees), pan_spec.max_degrees)
        clamped_tilt = min(max(tilt, tilt_spec.min_degrees), tilt_spec.max_degrees)
        note = None
        if (clamped_pan, clamped_tilt) != (pan, tilt):
            note = (f"Ziel {self.target[0]} liegt ausserhalb der Grenzen "
                    f"(Pan {pan:.2f}, Tilt {tilt:.2f} Grad), fahre bis zur Grenze.")
        return clamped_pan, clamped_tilt, note

    # --- nach einem Wurf ---

    def record(self, pan: float, tilt: float, hit_mm: tuple[float, float] | None) -> Correction:
        """Lernt aus einem Wurf. hit_mm None = keine Messung (keine Korrektur)."""
        phase = self.phase_text()
        predicted = tuple(float(v) for v in self.model.predict(pan, tilt))
        if hit_mm is None:
            return Correction("Keine Messung, deshalb keine Korrektur. Gleiches Ziel nochmals.", phase,
                              predicted)
        shot = Shot(pan, tilt, float(hit_mm[0]), float(hit_mm[1]))
        error = (shot.x - predicted[0], shot.y - predicted[1])
        if self.phase in (AimPhase.REFERENCE, AimPhase.PROBE):
            self.calibration_shots.append(shot)
            self.all_shots.append((shot, False))
            if self.skip_probes:
                self.model.fit_offset(self.calibration_shots)
            else:
                self.model.fit(self.calibration_shots)
            text = self._advance_calibration()
            return Correction(text, phase, predicted, error)

        # Zielen: nachstellen mit g = max(1/n, g_min)
        distance = math.hypot(*error)
        limit = max(self.settings.outlier_sigma * self.model.sigma, self.settings.outlier_min_mm)
        previous = self._last_outlier
        if distance > limit and (previous is None or math.dist(previous, error) > limit):
            # erster Ausreisser, oder einer in eine ganz andere Richtung als der letzte
            self._last_outlier = error
            self.all_shots.append((shot, True))
            return Correction(f"Ausreisser: {distance:.0f} mm neben der Vorhersage (Grenze {limit:.0f} mm). "
                              "Nicht korrigiert. Wenn das wieder passiert, hat sich die Maschine "
                              "wohl verstellt (Referenzfahrt mit H).", phase, predicted, error, 0.0, True)
        gain = max(1.0 / (self.model.n_offset + 1), self.settings.min_gain)
        if distance > limit:     # zweiter Ausreisser in die gleiche Richtung: echte Veränderung
            gain = 1.0
        self._last_outlier = None
        self.model.update_offset(error, gain)
        self.all_shots.append((shot, False))
        self._update_scatter(error)
        return Correction(f"Nachgestellt um {gain:.0%} des Fehlers ({error[0]:+.1f} / {error[1]:+.1f} mm).",
                          phase, predicted, error, gain)

    def _update_scatter(self, error: tuple[float, float]) -> None:
        """Streuung laufend aus den Würfen beim Zielen schätzen (genauer als aus 5 Kalibrierwürfen).

        Die Fehler gegenüber der Vorhersage sind etwas grösser als die reine
        Streuung, weil auch das Nachstellen selbst etwas streut (Trichter-
        experiment): Varianz = σ² · 2 / (2 − g). Das wird herausgerechnet.
        """
        self._aim_errors.append(error)
        recent = np.array(self._aim_errors[-20:])
        if len(recent) < 5:
            return
        rms = math.sqrt(float((recent ** 2).sum()) / (2 * len(recent)))
        g = self.settings.min_gain
        self.model.scatter = rms * math.sqrt((2 - g) / 2)
        self.model.scatter_source = f"aus den letzten {len(recent)} Würfen"

    def _advance_calibration(self) -> str:
        if self.phase == AimPhase.REFERENCE:
            if self.skip_probes:
                self.phase = AimPhase.AIM
                return "Referenzschuss gemessen. Gespeicherte Kalibrierung übernommen, keine Probeschüsse nötig."
            text = "Referenzschuss gemessen, Modell angepasst."
            if self.settings.probe_targets_mm:
                self.phase = AimPhase.PROBE
                self.probe_index = 0
            else:
                self.phase = AimPhase.AIM
            return text
        self.probe_index += 1
        if self.probe_index >= len(self.settings.probe_targets_mm):
            self.phase = AimPhase.AIM
            problem = self.model.plausibility_problem()
            if problem:
                self.model.use_prior_slopes(self.calibration_shots)
                return (f"Kalibrierung unplausibel ({problem}). Ich nehme die Physik-Werte für A "
                        f"(mit der gelernten Pan-Richtung): " + self.model.summary())
            return "Kalibrierung fertig: " + self.model.summary()
        return "Probeschuss gemessen, Modell neu gerechnet."
