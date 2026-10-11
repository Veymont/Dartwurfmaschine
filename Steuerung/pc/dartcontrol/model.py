"""Modell der Maschine: welche Winkel ergeben welchen Treffer (Teil A der Korrekturrechnung).

    Treffer = A · (Winkel − Startwinkel) + c

- Winkel = (Pan, Tilt) in Grad ab Klick, so wie der Arduino sie meldet.
- Startwinkel = die Winkel, bei denen die Physik das Bull erwartet.
- A (2×2, mm pro Grad): wie stark sich der Treffer pro Grad verschiebt.
- c (mm): wo der Dart bei den Startwinkeln landet.

Geschätzt wird mit der Methode der kleinsten Quadrate. Solange es nur wenige
Würfe gibt, zieht ein schwacher «Vorschlag» A zu den Werten der Physik hin
(Ridge-Regression). Nach einem Wurf ist A also noch der Physikwert und nur c
gelernt. Nach mehreren Würfen an verschiedenen Stellen bestimmen die
Messungen A.

Die Rechnung läuft für x und y getrennt: je drei Unbekannte (a1, a2, c).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Shot:
    pan: float      # Grad ab Klick (tatsächlich angefahren)
    tilt: float
    x: float        # gemessener Treffer in mm
    y: float


class AimModel:
    def __init__(self, a_prior: np.ndarray, start_angles: tuple[float, float],
                 prior_sigma_a: float = 15.0, scatter_guess_mm: float = 15.0,
                 start_uncertainty_mm: float = 60.0):
        self.a_prior = np.asarray(a_prior, dtype=float)
        self.start = np.asarray(start_angles, dtype=float)
        self.prior_sigma_a = prior_sigma_a           # wie sicher die Physik bei A ist (mm pro Grad)
        self.scatter_guess = scatter_guess_mm        # Streuung, solange nicht gemessen
        self.start_uncertainty = start_uncertainty_mm
        self.A = self.a_prior.copy()
        self.c = np.zeros(2)                         # Physik: bei den Startwinkeln ins Bull
        self.n_offset = 0                            # wie viele Würfe in c stecken
        self.scatter: float | None = None            # gemessene Streuung (mm), sobald genug Würfe
        self.scatter_source = "geschätzt"            # woher die Streuung stammt (für die Anzeige)
        self.scatter_locked = False                  # True: aus dem Streuungstest, nicht mehr überschreiben
        self.pan_direction_flipped = False           # Pan dreht andersherum als in steuerung.yaml angenommen

    # --- Vorhersage und Zielen ---

    def predict(self, pan: float, tilt: float) -> np.ndarray:
        return self.A @ (np.array([pan, tilt]) - self.start) + self.c

    def angles_for(self, target_mm) -> tuple[float, float]:
        """Winkel, bei denen der Treffer im Mittel auf target_mm landet: A⁻¹ · (Ziel − c)."""
        delta = np.linalg.solve(self.A, np.asarray(target_mm, dtype=float) - self.c)
        pan, tilt = self.start + delta
        return float(pan), float(tilt)

    @property
    def sigma(self) -> float:
        """Streuung der Maschine: gemessen, sonst geschätzt."""
        return self.scatter if self.scatter is not None else self.scatter_guess

    @property
    def prediction_uncertainty(self) -> float:
        """Wie weit ein einzelner Wurf ungefähr von der Vorhersage abweicht (1 σ, mm).

        Streuung der Maschine plus Unsicherheit von c: vor dem ersten Wurf die
        Unsicherheit der Physik, danach Streuung / √n.
        """
        offset = self.start_uncertainty if self.n_offset == 0 else self.sigma / math.sqrt(self.n_offset)
        return math.hypot(self.sigma, offset)

    # --- Lernen ---

    def fit(self, shots: list[Shot]) -> None:
        """Kleinste Quadrate über alle Würfe, A schwach zur Physik gezogen."""
        if not shots:
            return
        u = np.array([[s.pan, s.tilt] for s in shots]) - self.start
        h = np.array([[s.x, s.y] for s in shots])
        self._check_pan_direction(u, h)
        lam = self.sigma / self.prior_sigma_a
        rows = np.column_stack([u, np.ones(len(shots))])
        prior_rows = np.array([[lam, 0, 0], [0, lam, 0]])
        design = np.vstack([rows, prior_rows])
        a_new = np.zeros((2, 2))
        c_new = np.zeros(2)
        for k in range(2):
            target = np.concatenate([h[:, k], lam * self.a_prior[k]])
            sol, *_ = np.linalg.lstsq(design, target, rcond=None)
            a_new[k], c_new[k] = sol[:2], sol[2]
        if np.linalg.cond(a_new) > 20:              # Würfe liegen auf einer Linie o. ä.
            a_new = self.a_prior.copy()
            c_new = (h - u @ a_new.T).mean(axis=0)
        self.A, self.c = a_new, c_new
        self.n_offset = len(shots)
        if len(shots) >= 4 and not self.scatter_locked:   # mehr Würfe als Unbekannte pro Richtung
            residual = h - (u @ self.A.T + self.c)
            self.scatter = float(math.sqrt((residual ** 2).sum() / (2 * (len(shots) - 3))))
            self.scatter_source = f"aus {len(shots)} Kalibrierwürfen"

    def _check_pan_direction(self, u: np.ndarray, h: np.ndarray) -> None:
        """Drehrichtung von Pan aus den Würfen ablesen und die Vorgabe der Physik anpassen.

        In welche Richtung Pan dreht, weiss die Physik nicht (nur wie stark).
        Wandert der Treffer bei mehr Pan klar in die andere Richtung als
        angenommen, wird das Vorzeichen der Vorgabe umgedreht. Sonst würde die
        Vorgabe die Schätzung auf die falsche Seite ziehen.
        """
        dp = u[:, 0] - u[:, 0].mean()
        spread = float((dp ** 2).sum())
        if spread < 0.5:                       # weniger als ca. 1 Grad Unterschied: noch nichts ablesbar
            return
        slope = float((dp * (h[:, 0] - h[:, 0].mean())).sum() / spread)
        prior = self.a_prior[0, 0]
        if abs(slope) > 0.3 * abs(prior) and np.sign(slope) != np.sign(prior):
            self.a_prior[0, 0] = -prior
            self.pan_direction_flipped = not self.pan_direction_flipped

    def plausibility_problem(self) -> str | None:
        """Passt das gelernte A grob zur Physik? Sonst stimmt vermutlich eine Messung nicht.

        Erlaubt: Hauptwirkungen 50 bis 160 % der Physik (Betrag), Kopplungen
        höchstens 30 % der Hauptwirkung.
        """
        for k, name in ((0, "Pan seitlich"), (1, "Tilt Höhe")):
            ratio = abs(self.A[k, k]) / abs(self.a_prior[k, k])
            if not 0.5 <= ratio <= 1.6:
                return f"{name}: {abs(self.A[k, k]):.0f} mm/Grad statt ca. {abs(self.a_prior[k, k]):.0f}"
        for i, j in ((0, 1), (1, 0)):
            if abs(self.A[i, j]) > 0.3 * abs(self.a_prior[i, i]):
                return f"Kopplung {self.A[i, j]:+.0f} mm/Grad zu gross"
        return None

    def use_prior_slopes(self, shots: list[Shot]) -> None:
        """A = Physik (mit gelernter Pan-Richtung), c als Mittelwert aus den Würfen."""
        self.A = self.a_prior.copy()
        u = np.array([[s.pan, s.tilt] for s in shots]) - self.start
        h = np.array([[s.x, s.y] for s in shots])
        self.c = (h - u @ self.A.T).mean(axis=0)
        self.n_offset = len(shots)

    def fit_offset(self, shots: list[Shot]) -> None:
        """Nur c neu bestimmen, A bleibt (gespeicherte Kalibrierung nach einem Referenzschuss)."""
        u = np.array([[s.pan, s.tilt] for s in shots]) - self.start
        h = np.array([[s.x, s.y] for s in shots])
        self.c = (h - u @ self.A.T).mean(axis=0)
        self.n_offset = len(shots)

    def load(self, data: dict) -> None:
        """Gespeicherte Kalibrierung übernehmen (Gegenstück zu to_dict)."""
        self.A = np.array(data["A_mm_pro_grad"], dtype=float)
        self.c = np.array(data["c_mm"], dtype=float)
        self.start = np.array(data["startwinkel_grad"], dtype=float)
        self.a_prior = np.array(data["A_physik"], dtype=float)
        if data.get("streuung_mm") is not None:
            self.scatter = float(data["streuung_mm"])
            self.scatter_source = "aus der gespeicherten Kalibrierung"
        self.pan_direction_flipped = bool(data.get("pan_richtung_umgedreht", False))
        self.n_offset = 0                       # c muss erst ein Referenzschuss bestätigen

    def update_offset(self, error_mm, gain: float) -> None:
        """Nachstellen nach einem Wurf (Teil B): c ← c + g · Fehler."""
        self.c = self.c + gain * np.asarray(error_mm, dtype=float)
        self.n_offset += 1

    def summary(self) -> str:
        a = self.A
        text = (f"A = [[{a[0, 0]:+.1f}, {a[0, 1]:+.1f}], [{a[1, 0]:+.1f}, {a[1, 1]:+.1f}]] mm/Grad, "
                f"c = ({self.c[0]:+.1f}, {self.c[1]:+.1f}) mm")
        if self.scatter is not None:
            text += f", Streuung {self.scatter:.1f} mm"
        return text

    def to_dict(self) -> dict:
        return {"A_mm_pro_grad": self.A.round(3).tolist(), "c_mm": self.c.round(2).tolist(),
                "startwinkel_grad": self.start.round(4).tolist(),
                "A_physik": self.a_prior.round(3).tolist(),
                "streuung_mm": None if self.scatter is None else round(self.scatter, 2),
                "pan_richtung_umgedreht": self.pan_direction_flipped,
                "wuerfe_in_c": self.n_offset}
