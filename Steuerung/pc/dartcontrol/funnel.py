"""Trichterexperiment: Korrekturregeln in einer Simulation vergleichen (Grafik für die Arbeit).

Jede simulierte Sitzung: Die Maschine zielt am Anfang um einen festen Betrag
daneben (systematischer Fehler, z. B. 60 mm), jeder Wurf streut zufällig
(Normalverteilung mit σ pro Richtung). Nach jedem Wurf verschiebt sie ihr
Ziel um den Anteil g der gemessenen Abweichung:

    Zielfehler_neu = Zielfehler − g · (Treffer − Ziel)

Das ist genau das Nachstellen der Steuerung (b ← b + g · Fehler) und
entspricht den Regeln des Trichterexperiments von Nelson und Deming. Optional
wandert die Maschine langsam weg (z. B. weil die Feder ermüdet).

Ergebnis: mittlerer Abstand zum Ziel für jeden Wurf, gemittelt über viele
Sitzungen. Der Befehl `trichter` zeichnet daraus eine Grafik.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class Rule:
    name: str
    fixed: float | None = None       # fester Anteil g
    floor: float | None = None       # Mittelwert-Regel: g = max(1/n, floor)

    def gain(self, n: int) -> float:
        """Anteil g für den n-ten Wurf (n = 1, 2, ...)."""
        if self.fixed is not None:
            return self.fixed
        return max(1.0 / n, self.floor or 0.0)


RULES = [
    Rule("nie korrigieren (g = 0)", fixed=0.0),
    Rule("voll korrigieren (g = 1)", fixed=1.0),
    Rule("halb korrigieren (g = 0.5)", fixed=0.5),
    Rule("fest g = 0.2", fixed=0.2),
    Rule("Mittelwert ohne Untergrenze (g = 1/n)", floor=0.0),
    Rule("Mittelwert, mindestens 0.2 (unsere Regel)", floor=0.2),
]


def simulate(rule: Rule, throws: int = 30, sessions: int = 4000, sigma_mm: float = 12.0,
             start_offset_mm: float = 60.0, drift_mm_per_throw: float = 0.0,
             seed: int = 1) -> np.ndarray:
    """Mittlerer Abstand zum Ziel (mm) für jeden Wurf 1 … throws."""
    rng = np.random.default_rng(seed)
    angle = rng.uniform(0, 2 * np.pi, sessions)
    aim_error = start_offset_mm * np.column_stack([np.cos(angle), np.sin(angle)])
    drift_dir = rng.uniform(0, 2 * np.pi, sessions)
    drift = drift_mm_per_throw * np.column_stack([np.cos(drift_dir), np.sin(drift_dir)])
    distances = np.empty(throws)
    for n in range(1, throws + 1):
        hit = aim_error + rng.normal(0.0, sigma_mm, (sessions, 2))
        distances[n - 1] = np.linalg.norm(hit, axis=1).mean()
        aim_error = aim_error - rule.gain(n) * hit + drift
    return distances


def write_info(out: Path, summary: dict[str, tuple[float, float]], throws: int, sigma_mm: float,
               start_offset_mm: float, drift_mm_per_throw: float) -> None:
    """Werte als CSV und INFO.md mit Herkunft (Simulation, Parameter, Programmversion)."""
    import csv
    import sys
    from datetime import datetime

    from .provenance import git_version

    out.mkdir(parents=True, exist_ok=True)
    with open(out / "werte.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["regel", "mittlerer_abstand_ab_wurf_11_mm_maschine_gleich",
                    f"mittlerer_abstand_ab_wurf_11_mm_wandert_{drift_mm_per_throw:g}_mm_pro_wurf"])
        for name, (still, moving) in summary.items():
            w.writerow([name, f"{still:.1f}", f"{moving:.1f}"])
    prog = git_version()
    rows = "\n".join(f"| {name} | {still:.1f} mm | {moving:.1f} mm |" for name, (still, moving) in summary.items())
    text = f"""# Trichterexperiment: Korrekturregeln im Vergleich

> **SIMULATION, keine echten Würfe.** Die Zahlen stammen aus einer
> Computersimulation (Monte-Carlo) mit angenommenen Werten, nicht von der
> Maschine. Sie zeigen, wie sich die Regeln fürs Nachstellen grundsätzlich
> verhalten. Erklärung: `Steuerung/docs/Korrekturrechnung.md`, Abschnitt 6.

- **Erzeugt:** {datetime.now().isoformat(timespec="minutes")}
- **Programmversion:** Commit `{prog.get('commit')}` (Branch `{prog.get('branch')}`), Datei
  `Steuerung/pc/dartcontrol/funnel.py`
- **Befehl:** `python -m dartcontrol {' '.join(sys.argv[1:])}`
- **Annahmen:** Streuung σ = {sigma_mm:g} mm pro Richtung (Normalverteilung), erster Wurf
  {start_offset_mm:g} mm neben dem Ziel (zufällige Richtung), {throws} Würfe pro Sitzung,
  4000 simulierte Sitzungen pro Regel, Zufallszahl (Seed) 1. Rechte Grafik: Die Maschine
  wandert zusätzlich {drift_mm_per_throw:g} mm pro Wurf in eine zufällige, feste Richtung.
- **Gemessen:** mittlerer Abstand zum Ziel, gemittelt über alle Sitzungen

## Ergebnis (Würfe 11 bis {throws})

| Regel | Maschine bleibt gleich | Maschine wandert |
|---|---|---|
{rows}

Grenze bei reiner Streuung: σ · √(π/2) = {sigma_mm * np.sqrt(np.pi / 2):.1f} mm.

## Dateien

| Datei | Inhalt |
|---|---|
| `trichterexperiment.png` | Grafik: mittlerer Abstand pro Wurf für jede Regel |
| `werte.csv` | die Zahlen der Tabelle |
"""
    (out / "INFO.md").write_text(text, encoding="utf-8")


def plot(path: Path, throws: int = 30, sigma_mm: float = 12.0, start_offset_mm: float = 60.0,
         drift_mm_per_throw: float = 1.0) -> dict[str, tuple[float, float]]:
    """Zeichnet die Grafik (ohne und mit Wandern) und gibt Kennzahlen zurück.

    Rückgabe pro Regel: mittlerer Abstand der Würfe 11 bis Ende ohne / mit Wandern.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True)
    x = np.arange(1, throws + 1)
    summary = {}
    for rule in RULES:
        still = simulate(rule, throws, sigma_mm=sigma_mm, start_offset_mm=start_offset_mm)
        moving = simulate(rule, throws, sigma_mm=sigma_mm, start_offset_mm=start_offset_mm,
                          drift_mm_per_throw=drift_mm_per_throw)
        ours = rule.floor is not None
        style = {"linewidth": 3 if ours else 1.6, "zorder": 3 if ours else 2}
        axes[0].plot(x, still, label=rule.name, **style)
        axes[1].plot(x, moving, label=rule.name, **style)
        summary[rule.name] = (float(still[10:].mean()), float(moving[10:].mean()))
    best = sigma_mm * np.sqrt(np.pi / 2)              # mittlerer Abstand bei reiner Streuung
    for ax, title in ((axes[0], "Maschine bleibt gleich"),
                      (axes[1], f"Maschine wandert {drift_mm_per_throw:g} mm pro Wurf")):
        ax.axhline(best, color="gray", linestyle="--", linewidth=1)
        ax.text(throws * 0.55, best - 1.5, "Grenze: nur die Streuung der Maschine", va="top", ha="center",
                color="gray", fontsize=9)
        ax.set_title(title)
        ax.set_xlabel("Wurf")
        ax.grid(alpha=0.3)
        ax.set_ylim(0, start_offset_mm * 1.25)
    axes[0].set_ylabel("mittlerer Abstand zum Ziel (mm)")
    axes[0].legend(loc="center right", fontsize=9)
    fig.suptitle(f"Trichterexperiment: Korrekturregeln im Vergleich (Simulation, Streuung σ = {sigma_mm:g} mm "
                 f"pro Richtung, erster Wurf {start_offset_mm:g} mm daneben)", fontsize=11)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return summary
