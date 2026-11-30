# Trichterexperiment: Korrekturregeln im Vergleich

> **SIMULATION, keine echten Würfe.** Die Zahlen stammen aus einer
> Computersimulation (Monte-Carlo) mit angenommenen Werten, nicht von der
> Maschine. Sie zeigen, wie sich die Regeln fürs Nachstellen grundsätzlich
> verhalten. Erklärung: `Steuerung/docs/Korrekturrechnung.md`, Abschnitt 6.

- **Erzeugt:** 2026-11-30T23:18
- **Programmversion:** Commit `0c64275` (Branch `main`), Datei
  `Steuerung/pc/dartcontrol/funnel.py`
- **Befehl:** `python -m dartcontrol trichter --streuung 45 --wandern 1.5 --ausgabe ../ergebnisse/2026-12-01_trichter_streuung_45mm`
- **Annahmen:** Streuung σ = 45 mm pro Richtung (Normalverteilung), erster Wurf
  60 mm neben dem Ziel (zufällige Richtung), 30 Würfe pro Sitzung,
  4000 simulierte Sitzungen pro Regel, Zufallszahl (Seed) 1. Rechte Grafik: Die Maschine
  wandert zusätzlich 1.5 mm pro Wurf in eine zufällige, feste Richtung.
- **Gemessen:** mittlerer Abstand zum Ziel, gemittelt über alle Sitzungen

## Ergebnis (Würfe 11 bis 30)

| Regel | Maschine bleibt gleich | Maschine wandert |
|---|---|---|
| nie korrigieren (g = 0) | 79.1 mm | 83.2 mm |
| voll korrigieren (g = 1) | 79.6 mm | 79.6 mm |
| halb korrigieren (g = 0.5) | 65.0 mm | 65.0 mm |
| fest g = 0.2 | 59.4 mm | 59.8 mm |
| Mittelwert ohne Untergrenze (g = 1/n) | 57.9 mm | 59.7 mm |
| Mittelwert, mindestens 0.2 (unsere Regel) | 59.4 mm | 59.8 mm |

Grenze bei reiner Streuung: σ · √(π/2) = 56.4 mm.

## Dateien

| Datei | Inhalt |
|---|---|
| `trichterexperiment.png` | Grafik: mittlerer Abstand pro Wurf für jede Regel |
| `werte.csv` | die Zahlen der Tabelle |
