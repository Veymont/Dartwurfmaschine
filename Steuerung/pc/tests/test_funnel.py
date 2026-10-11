"""Trichterexperiment: Die Simulation muss die bekannten Ergebnisse liefern."""

import numpy as np
import pytest

from dartcontrol.funnel import Rule, simulate

SIGMA = 10.0
PURE = SIGMA * np.sqrt(np.pi / 2)        # mittlerer Abstand bei reiner Streuung (2D-Normalverteilung)


def steady(rule, **kw):
    return simulate(rule, throws=40, sessions=6000, sigma_mm=SIGMA, start_offset_mm=0.0, **kw)[10:].mean()


def test_full_correction_increases_scatter_by_sqrt2():
    # Deming: volle Korrektur macht die Streuung um den Faktor √2 grösser
    assert steady(Rule("voll", fixed=1.0)) / PURE == pytest.approx(np.sqrt(2), rel=0.03)


def test_partial_correction_formula():
    # σ_gesamt = σ · √(2 / (2 − g))
    for g in (0.2, 0.5):
        assert steady(Rule("g", fixed=g)) / PURE == pytest.approx(np.sqrt(2 / (2 - g)), rel=0.03)


def test_never_correcting_keeps_systematic_error():
    d = simulate(Rule("nie", fixed=0.0), throws=10, sessions=2000, sigma_mm=SIGMA, start_offset_mm=60.0)
    assert d[-1] > 55


def test_floor_helps_against_drift():
    mean_only = steady(Rule("1/n", floor=0.0), drift_mm_per_throw=1.5)
    ours = steady(Rule("unsere", floor=0.2), drift_mm_per_throw=1.5)
    assert ours < mean_only
