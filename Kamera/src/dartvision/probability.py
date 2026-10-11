"""Feldwahrscheinlichkeit: Wie sicher liegt ein Treffer in welchem Feld?

Jede Messung hat einen kleinen Fehler. Aus den Testrunden ist bekannt, wie gross
er typischerweise ist (position_sigma_mm in der Konfiguration). Nimmt man an,
dass der wahre Treffer normalverteilt um den gemessenen Punkt liegt, lässt sich
für jedes Feld ausrechnen, mit welcher Wahrscheinlichkeit er dort liegt, z. B.
«T20 92 %, S20 8 %». Liegt ein Treffer mitten im Feld, ist es fast 100 %; nahe
an einer Grenze teilen sich zwei Felder die Wahrscheinlichkeit.

Gerechnet wird auf einem Raster von 41 × 41 Punkten über ±3 Sigma, gewichtet
mit der Normalverteilung.
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np

from .geometry import STANDARD_RINGS, BoardRings, score_field

GRID = 41          # Stützstellen pro Richtung
MIN_PROBABILITY = 0.01

_t = np.linspace(-3.0, 3.0, GRID)
_DX, _DY = (a.ravel() for a in np.meshgrid(_t, _t))
_WEIGHTS = np.exp(-(_DX ** 2 + _DY ** 2) / 2)
_WEIGHTS /= _WEIGHTS.sum()


def field_probabilities(x: float, y: float, sigma: float, rings: BoardRings = STANDARD_RINGS,
                        bull_outer_score: int = 25) -> list[tuple[str, float]]:
    """Wahrscheinlichkeit pro Feld für einen Treffer bei (x, y), alles normiert.

    sigma: typischer Messfehler pro Richtung (normiert). Gibt die Felder mit
    mindestens 1 % zurück, das wahrscheinlichste zuerst.
    """
    probs: dict[str, float] = defaultdict(float)
    for dx, dy, w in zip(_DX, _DY, _WEIGHTS):
        probs[score_field(x + sigma * dx, y + sigma * dy, rings, bull_outer_score).name] += w
    return sorted(((n, float(p)) for n, p in probs.items() if p >= MIN_PROBABILITY), key=lambda t: -t[1])


def format_probabilities(probs: list[tuple[str, float]], limit: int = 3) -> str:
    """z. B. "T20 92 %, S20 8 %"."""
    return ", ".join(f"{name} {100 * p:.0f} %" for name, p in probs[:limit])
