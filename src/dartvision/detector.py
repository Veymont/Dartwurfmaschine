"""Schnittstelle der Erkennung.

Ein Detector bekommt ein Bild und liefert die erkannten Punkte: Referenzpunkte
der Scheibe (cal_1 bis cal_8, bull) und Dartspitzen (tip), jeweils mit
Bildposition in Pixeln und einer Sicherheit zwischen 0 und 1.

Das KI-Modell ist eine mögliche Umsetzung. Eine andere Methode lässt sich
ergänzen, indem man eine weitere Klasse mit derselben Methode detect() schreibt.
Der Rest des Programms bleibt dabei unverändert.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from .camera import Frame
from .geometry import REFERENCE_POINTS


@dataclass(frozen=True)
class Keypoint:
    name: str           # Klasse, z. B. "cal_1", "bull" oder "tip"
    x: float            # Bildposition in Pixeln
    y: float
    confidence: float   # Sicherheit des Modells, 0 bis 1


@dataclass
class Detection:
    keypoints: list[Keypoint] = field(default_factory=list)

    def reference_points(self, min_confidence: float = 0.0) -> dict[str, tuple[float, float]]:
        """Pro Referenzpunkt die sicherste Erkennung."""
        best: dict[str, Keypoint] = {}
        for kp in self.keypoints:
            if kp.name in REFERENCE_POINTS and kp.confidence >= min_confidence:
                if kp.name not in best or kp.confidence > best[kp.name].confidence:
                    best[kp.name] = kp
        return {name: (kp.x, kp.y) for name, kp in best.items()}

    def tips(self, min_confidence: float = 0.0) -> list[Keypoint]:
        """Alle erkannten Dartspitzen, die sicherste zuerst."""
        found = [kp for kp in self.keypoints if kp.name == "tip" and kp.confidence >= min_confidence]
        return sorted(found, key=lambda kp: kp.confidence, reverse=True)


class Detector(ABC):
    """Gemeinsame Schnittstelle aller Erkennungsmethoden."""

    name: str = "unbenannt"

    @abstractmethod
    def detect(self, frame: Frame) -> Detection:
        """Erkennt Referenzpunkte und Dartspitzen in einem Bild."""
