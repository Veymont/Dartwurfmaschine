# Trichterexperiment: Korrekturregeln im Vergleich

> **SIMULATION, keine echten Würfe.** Die Zahlen stammen aus einer
> Computersimulation (Monte-Carlo) mit angenommenen Werten, nicht von der
> Maschine. Sie zeigen, wie sich die Regeln fürs Nachstellen grundsätzlich
> verhalten. Erklärung: `Steuerung/docs/Korrekturrechnung.md`, Abschnitt 6.

- **Erzeugt:** 2026-10-11T18:35
- **Programmversion:** Commit `aba7c43` (Branch `claude/dartwurfmaschine-steuerung-ff77c6`), Datei
  `Steuerung/pc/dartcontrol/funnel.py`
- **Befehl:** `python -m dartcontrol trichter --wandern 1.5`
- **Annahmen:** Streuung σ = 12 mm pro Richtung (Normalverteilung), erster Wurf
  60 mm neben dem Ziel (zufällige Richtung), 30 Würfe pro Sitzung,
  4000 simulierte Sitzungen pro Regel, Zufallszahl (Seed) 1. Rechte Grafik: Die Maschine
  wandert zusätzlich 1.5 mm pro Wurf in eine zufällige, feste Richtung.
- **Gemessen:** mittlerer Abstand zum Ziel, gemittelt über alle Sitzungen

## Ergebnis (Würfe 11 bis 30)

| Regel | Maschine bleibt gleich | Maschine wandert |
|---|---|---|
| nie korrigieren (g = 0) | 61.2 mm | 65.0 mm |
| voll korrigieren (g = 1) | 21.2 mm | 21.3 mm |
| halb korrigieren (g = 0.5) | 17.3 mm | 17.5 mm |
| fest g = 0.2 | 16.0 mm | 17.3 mm |
| Mittelwert ohne Untergrenze (g = 1/n) | 15.4 mm | 21.2 mm |
| Mittelwert, mindestens 0.2 (unsere Regel) | 15.8 mm | 17.1 mm |

Grenze bei reiner Streuung: σ · √(π/2) = 15.0 mm.

## Dateien

| Datei | Inhalt |
|---|---|
| `trichterexperiment.png` | Grafik: mittlerer Abstand pro Wurf für jede Regel |
| `werte.csv` | die Zahlen der Tabelle |
