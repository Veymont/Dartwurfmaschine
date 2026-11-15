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
from .setup_prompt import setup_record


class AimPhase(Enum):
    SCATTER = "Streuungstest"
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
    scatter_result: dict | None = None    # Ergebnis des Streuungstests, sobald fertig


def build_model(settings: AimSettings) -> tuple[AimModel, PhysicsGuess]:
    guess = bull_guess(settings.distance_m, settings.bull_height_m, settings.speed_m_s,
                       settings.pan_center_degrees, settings.tilt_level_degrees, settings.tilt_kick_degrees,
                       settings.tip_rise_m_per_degree, settings.tip_reference_tilt_degrees)
    a_prior = np.array([[settings.pan_sign * guess.side_mm_per_degree, 0.0],
                        [0.0, guess.height_mm_per_degree]])
    model = AimModel(a_prior, (guess.pan_degrees, guess.tilt_degrees), settings.prior_sigma_a,
                     settings.scatter_guess_mm, settings.start_uncertainty_mm)
    return model, guess


class AimController:
    BULL = ("BULL", (0.0, 0.0))

    def __init__(self, config: ControlConfig, settings: AimSettings | None = None,
                 saved: dict | None = None, scatter_test: int = 0):
        self.config = config
        self.settings = settings or config.aiming
        self.user_target = self.BULL
        self.all_shots: list[tuple[Shot, bool]] = []    # (Wurf, als Ausreisser verworfen)
        self.recalibrate()
        if saved:
            self.load(saved)
        self.scatter_test = scatter_test        # so viele Würfe mit gleicher Einstellung (0 = kein Test)
        self.scatter_shots: list[Shot] = []
        self._scatter_angles: tuple[float, float] | None = None
        if scatter_test >= 2:
            self.phase = AimPhase.SCATTER

    def recalibrate(self) -> None:
        """Von vorne: Physik-Startwerte, Referenzschuss, Probeschüsse."""
        self.model, self.guess = build_model(self.settings)
        self.phase = AimPhase.REFERENCE
        self.probe_index = 0
        self.calibration_shots: list[Shot] = []
        self.skip_probes = False                # True mit gespeicherter Kalibrierung
        self.loaded_from: str | None = None     # Zeitpunkt der gespeicherten Kalibrierung
        self.resumed = False                    # angefangene Kalibrierung fortgesetzt
        self._last_outlier: tuple[float, float] | None = None   # Fehler des letzten Ausreissers
        self._aim_errors: list[tuple[float, float]] = []        # Fehler beim Zielen (für die Streuung)

    # --- Kalibrierung merken ---

    def load(self, saved: dict) -> None:
        """Gespeicherte Kalibrierung laden.

        Fertige Kalibrierung: A gilt weiter, nur ein Referenzschuss bestimmt c neu.
        Angefangene Kalibrierung («unfertig»): die gemessenen Kalibrierschüsse
        übernehmen und mit dem nächsten Probeschuss weitermachen.
        """
        self.loaded_from = saved.get("zeit", "?")
        if saved.get("unfertig"):
            self.calibration_shots = [Shot(*map(float, v)) for v in saved["schuesse"]]
            self.all_shots += [(s, False) for s in self.calibration_shots]
            self.model.fit(self.calibration_shots)
            self.probe_index = len(self.calibration_shots) - 1        # der erste war der Referenzschuss
            self.phase = AimPhase.PROBE if self.probe_index < len(self.settings.probe_targets_mm) else AimPhase.AIM
            self.resumed = True
            return
        self.model.load(saved["modell"])
        self.skip_probes = True

    def snapshot(self) -> dict | None:
        """Kalibrierung zum Speichern: fertig, oder angefangen (nach dem Referenzschuss, während der Probeschüsse)."""
        from datetime import datetime

        now = datetime.now().isoformat(timespec="minutes")
        # Mechanik und Aufstellung mitspeichern: beim nächsten Start lässt sich prüfen, ob sie noch passen
        context = {"mechanik": self.config.mechanics_since, "aufstellung": setup_record(self.config)}
        if self.phase == AimPhase.AIM:
            return {"zeit": now, "modell": self.model.to_dict(), **context}
        if self.phase == AimPhase.PROBE and not self.skip_probes and self.calibration_shots:
            return {"zeit": now, "unfertig": True, "modell": self.model.to_dict(),
                    "schuesse": [[s.pan, s.tilt, s.x, s.y] for s in self.calibration_shots], **context}
        return None

    # --- Ziel ---

    @property
    def target(self) -> tuple[str, tuple[float, float]]:
        if self.phase in (AimPhase.REFERENCE, AimPhase.SCATTER):
            return self.BULL
        if self.phase == AimPhase.PROBE:
            x, y = self.settings.probe_targets_mm[self.probe_index]
            return f"Probe {self.probe_index + 1}", (x, y)
        return self.user_target

    def phase_text(self) -> str:
        if self.phase == AimPhase.SCATTER:
            return f"Streuungstest {len(self.scatter_shots) + 1} von {self.scatter_test} (gleiche Einstellung)"
        if self.phase == AimPhase.PROBE:
            return f"Probeschuss {self.probe_index + 1} von {len(self.settings.probe_targets_mm)}"
        if self.phase == AimPhase.REFERENCE:
            if self.loaded_from:
                return f"Referenzschuss aufs Bull (gespeicherte Kalibrierung vom {self.loaded_from})"
            return "Referenzschuss aufs Bull (Startwerte aus der Physik)"
        return "Zielen"

    def phase_title(self) -> str:
        """Kurzer Titel für die Kopfzeile des Fensters."""
        if self.phase == AimPhase.SCATTER:
            return "Streuungstest"
        if self.phase == AimPhase.PROBE:
            return f"Probeschuss {self.probe_index + 1} / {len(self.settings.probe_targets_mm)}"
        if self.phase == AimPhase.REFERENCE:
            return "Referenzschuss"
        return "Zielen"

    def phase_detail(self) -> str:
        """Eine Zeile Erklärung zur Phase (unter dem Titel)."""
        if self.phase == AimPhase.SCATTER:
            return (f"Wurf {len(self.scatter_shots) + 1} von {self.scatter_test} · gleiche Einstellung, "
                    "keine Korrektur")
        if self.phase == AimPhase.PROBE:
            x, y = self.settings.probe_targets_mm[self.probe_index]
            return f"Kalibrierung · Ziel {x:+.0f} / {y:+.0f} mm vom Bull"
        if self.phase == AimPhase.REFERENCE:
            if self.loaded_from:
                return f"Ziel Bull · gespeicherte Kalibrierung vom {self.loaded_from}"
            return "Ziel Bull · Startwerte aus der Physik"
        return f"Ziel {self.target[0]} · Nachstellen nach jedem Wurf"

    def set_user_target(self, name: str, xy_mm: tuple[float, float]) -> str:
        self.user_target = (name, (float(xy_mm[0]), float(xy_mm[1])))
        if self.phase != AimPhase.AIM:
            return f"Ziel {name} gemerkt, gilt nach der Kalibrierung."
        return f"Neues Ziel: {name}"

    def aim(self) -> tuple[float, float, str | None]:
        """Winkel für das aktuelle Ziel, auf die Grenzen beschränkt (mit Hinweis)."""
        if self.phase == AimPhase.SCATTER and self._scatter_angles is not None:
            return *self._scatter_angles, None   # Streuungstest: immer genau dieselbe Einstellung
        pan, tilt = self.model.angles_for(self.target[1])
        pan_spec, tilt_spec = self.config.pan, self.config.tilt
        clamped_pan = min(max(pan, pan_spec.min_degrees), pan_spec.max_degrees)
        clamped_tilt = min(max(tilt, tilt_spec.min_degrees), tilt_spec.max_degrees)
        note = None
        if (clamped_pan, clamped_tilt) != (pan, tilt):
            note = (f"Ziel {self.target[0]} liegt ausserhalb der Grenzen "
                    f"(Pan {pan:.2f}, Tilt {tilt:.2f} Grad), fahre bis zur Grenze.")
        if self.phase == AimPhase.SCATTER:
            self._scatter_angles = (clamped_pan, clamped_tilt)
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
        if self.phase == AimPhase.SCATTER:
            return self._record_scatter(shot, phase, predicted, error)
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

    def _record_scatter(self, shot: Shot, phase: str, predicted, error) -> Correction:
        """Streuungstest: nicht korrigieren, nur sammeln. Am Ende Streuung ausrechnen."""
        self.scatter_shots.append(shot)
        self.all_shots.append((shot, False))
        n = len(self.scatter_shots)
        if n < self.scatter_test:
            return Correction(f"Streuungstest: {n} von {self.scatter_test} Würfen, keine Korrektur.",
                              phase, predicted, error)
        hits = np.array([[s.x, s.y] for s in self.scatter_shots])
        mean = hits.mean(axis=0)
        sx, sy = hits.std(axis=0, ddof=1)        # Standardabweichung pro Richtung
        sigma = float(np.sqrt((sx ** 2 + sy ** 2) / 2))
        result = {"wuerfe": n, "pan_grad": shot.pan, "tilt_grad": shot.tilt,
                  "mittelpunkt_mm": [round(float(mean[0]), 1), round(float(mean[1]), 1)],
                  "sigma_x_mm": round(float(sx), 2), "sigma_y_mm": round(float(sy), 2),
                  "sigma_mm": round(sigma, 2),
                  "treffer_mm": hits.round(1).tolist()}
        # Die Würfe zählen als Referenzschuss: alle mit derselben Einstellung, also bestimmen sie c genau
        self.calibration_shots = list(self.scatter_shots)
        if self.skip_probes:
            self.model.fit_offset(self.calibration_shots)
        else:
            self.model.fit(self.calibration_shots)
        self.model.scatter = sigma
        self.model.scatter_source = f"Streuungstest mit {n} Würfen"
        self.model.scatter_locked = True
        self.phase = AimPhase.REFERENCE
        text = (f"Streuungstest fertig: σx = {sx:.1f} mm, σy = {sy:.1f} mm (zusammen {sigma:.1f} mm), "
                f"Mittelpunkt {mean[0]:+.0f} / {mean[1]:+.0f} mm. ")
        text += self._advance_calibration()
        return Correction(text, phase, predicted, error, scatter_result=result)

    def _update_scatter(self, error: tuple[float, float]) -> None:
        """Streuung laufend aus den Würfen beim Zielen schätzen (genauer als aus 5 Kalibrierwürfen).

        Die Fehler gegenüber der Vorhersage sind etwas grösser als die reine
        Streuung, weil auch das Nachstellen selbst etwas streut (Trichter-
        experiment): Varianz = σ² · 2 / (2 − g). Das wird herausgerechnet.
        """
        self._aim_errors.append(error)
        recent = np.array(self._aim_errors[-20:])
        if len(recent) < 5 or self.model.scatter_locked:   # Wert aus dem Streuungstest bleibt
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
