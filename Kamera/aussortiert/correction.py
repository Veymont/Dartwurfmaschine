"""Umrechnung der Abweichung in eine Pan/Tilt-Korrektur. NOCH NICHT UMGESETZT.

Geplante Rechnung:

    Abweichung (mm) = A · Schrittänderung

A ist eine 2×2-Matrix: Wie stark verschiebt sich der Treffer in x und y, wenn
der Pan- bzw. Tilt-Motor um einen Schritt dreht? A wird aus Probewürfen
geschätzt: Wurf 1 als Referenz, dann z. B. 100 Schritte Pan, Wurf 2, und so
weiter. Aus allen Paaren (Schrittänderung, Verschiebung zum Referenzwurf)
ergibt die Methode der kleinsten Quadrate die beste Matrix A.

Die Korrektur für den nächsten Wurf ist dann

    Schrittänderung = A⁻¹ · (−Abweichung zum Ziel)
"""

from __future__ import annotations

import numpy as np


def estimate_step_matrix(step_changes: np.ndarray, shifts_mm: np.ndarray) -> np.ndarray:
    """Schätzt A aus Probewürfen (step_changes: N×2 Schritte, shifts_mm: N×2 mm)."""
    raise NotImplementedError("Kommt in einer späteren Etappe.")


def correction_steps(step_matrix: np.ndarray, deviation_mm: np.ndarray) -> np.ndarray:
    """Berechnet die Schrittänderung (Pan, Tilt), die die Abweichung aufhebt."""
    raise NotImplementedError("Kommt in einer späteren Etappe.")
