"""Startwerte aus der Physik, bevor der erste Dart geflogen ist.

Schiefer Wurf ohne Luftwiderstand: Der Dart verlässt die Maschine mit der
Geschwindigkeit v unter dem Winkel θ über der Waagrechten. Nach der
waagrechten Strecke x ist er um

    y = x · tan θ − g · x² / (2 · v² · cos² θ)

gestiegen. Daraus folgen:

- der Winkel, unter dem der Dart das Bull trifft (y = Höhe des Bulls über
  der Abschusshöhe), und
- wie viele mm der Treffer pro Grad Neigung nach oben wandert (Ableitung
  dy/dθ = x / cos² θ · (1 − g · x · tan θ / v²)).

Seitlich gilt einfach: 1 Grad Drehung verschiebt den Treffer um
x · tan(1°) ≈ x · π/180.

Das sind nur Startwerte. Die Probeschüsse messen die wahren Werte.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

G = 9.81  # m/s²


def launch_angle(distance_m: float, height_m: float, speed_m_s: float) -> float:
    """Flacher Abschusswinkel (Grad über waagrecht), der in distance_m Entfernung height_m höher trifft."""
    k = G * distance_m ** 2 / (2 * speed_m_s ** 2)
    # k·tan²θ − x·tanθ + (k + h) = 0, flachere der beiden Lösungen
    disc = distance_m ** 2 - 4 * k * (k + height_m)
    if disc < 0:
        raise ValueError("Mit dieser Geschwindigkeit erreicht der Dart die Scheibe nicht.")
    tan_theta = (distance_m - math.sqrt(disc)) / (2 * k)
    return math.degrees(math.atan(tan_theta))


def height_mm_per_degree(distance_m: float, speed_m_s: float, angle_deg: float) -> float:
    """Wie viele mm der Treffer höher landet, wenn die Neigung um 1 Grad zunimmt."""
    t = math.radians(angle_deg)
    dy_dtheta = distance_m / math.cos(t) ** 2 * (1 - G * distance_m * math.tan(t) / speed_m_s ** 2)
    return dy_dtheta * 1000 * math.pi / 180


def side_mm_per_degree(distance_m: float) -> float:
    """Wie viele mm der Treffer seitlich wandert, wenn die Maschine um 1 Grad dreht."""
    return distance_m * 1000 * math.tan(math.radians(1.0))


@dataclass(frozen=True)
class PhysicsGuess:
    pan_degrees: float          # Pan (ab Klick), bei dem der Dart aufs Bull fliegen sollte
    tilt_degrees: float         # Tilt (ab Klick), ebenso
    angle_above_level: float    # Abschusswinkel über waagrecht
    side_mm_per_degree: float
    height_mm_per_degree: float


def bull_guess(distance_m: float, bull_height_m: float, speed_m_s: float,
               pan_center_degrees: float, tilt_level_degrees: float, kick_degrees: float = 0.0,
               tip_rise_m_per_degree: float = 0.0, reference_tilt_degrees: float | None = None) -> PhysicsGuess:
    """Startwinkel fürs Bull.

    bull_height_m: Bull über der Dartspitze. Mit tip_rise_m_per_degree gilt der Wert bei
    reference_tilt_degrees (ab Klick); bei anderem Tilt steht die Spitze höher oder tiefer
    (seit 15.11.2026, Spitze ca. 3.4 mm pro Grad). Weil der Tilt fürs Bull davon abhängt, wird
    das in wenigen Schritten ausgerechnet (die Spitze bewegt sich nur wenige mm).
    kick_degrees: so viel steiler fliegt der Dart, als Tilt eingestellt ist (Ruck beim Abschuss,
    aus Schuss 1 am 13.10.2026 geschätzt). Die Maschine stellt entsprechend tiefer ein.
    """
    height = bull_height_m
    angle = launch_angle(distance_m, height, speed_m_s)
    tilt = tilt_level_degrees + angle - kick_degrees
    if tip_rise_m_per_degree and reference_tilt_degrees is not None:
        for _ in range(20):
            height = bull_height_m - tip_rise_m_per_degree * (tilt - reference_tilt_degrees)
            angle = launch_angle(distance_m, height, speed_m_s)
            tilt = tilt_level_degrees + angle - kick_degrees
    return PhysicsGuess(
        pan_degrees=pan_center_degrees,
        tilt_degrees=tilt,
        angle_above_level=angle,
        side_mm_per_degree=side_mm_per_degree(distance_m),
        height_mm_per_degree=height_mm_per_degree(distance_m, speed_m_s, angle),
    )
