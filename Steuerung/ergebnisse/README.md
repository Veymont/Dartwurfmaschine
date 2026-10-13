# Ergebnisse für die Arbeit

Hier lege ich alle Grafiken, Tabellen und Kennzahlen ab, die ich für die
Maturaarbeit brauche. Der Ordner liegt im Repository, damit auch andere die
Ergebnisse anschauen und nachprüfen können.

**Jeder Unterordner hat eine `INFO.md`.** Dort steht:

- ob die Zahlen aus **echten Würfen** stammen oder aus einer **Simulation**
  (Simulationen sind oben in der INFO.md deutlich als «SIMULATION, keine echten
  Würfe» markiert),
- wann und mit welchem Befehl sie entstanden sind,
- mit welcher Programmversion (Git-Commit),
- mit welchen Einstellungen (z. B. angenommene Streuung, Regel fürs
  Nachstellen) und bei einer Simulation: wie die simulierte Maschine
  eingestellt war (Streuung, Fehler des ersten Schusses, Zufallszahl).

## Was hier liegt

| Ordner | Art | Inhalt |
|---|---|---|
| `trichterexperiment/` | Simulation | Vergleich der Regeln fürs Nachstellen (Erklärung in `docs/Korrekturrechnung.md`, Abschnitt 6) |
| `<Datum>_simulation/` | Simulation | eine ganze Sitzung automatisch simuliert: Streuungstest, Kalibrierung, Zielen. Zeigt, dass die Rechnung funktioniert, nicht wie genau die echte Maschine ist |
| `2026-10-13_abschuss_zeitlupe/` | echte Messung | Zeitlupenvideo: das Rohr kippt beim Abschuss um ca. 6° nach oben und schwingt nach |
| `<Datum>_maschine/` | echte Würfe | Sitzungen mit der Maschine (entstehen automatisch, sobald ich das Fenster schliesse). Ob ein Teil simuliert war (z. B. `--sim-arduino`), steht in der INFO.md unter «Art» |

## Wie ein Ergebnisordner entsteht

Nach einer echten Sitzung entsteht er von selbst. Sonst:

```powershell
.\steuerung.cmd auswertung                  # neueste Sitzung
.\steuerung.cmd auswertung --mit-bildern    # dazu die Kontrollbilder der Kamera
.\steuerung.cmd simulation                  # ganze Sitzung simulieren (gleiches Ergebnis bei gleichem --seed)
.\steuerung.cmd trichter --wandern 1.5      # Trichterexperiment
```

Danach öffnet sich der Ordner im Explorer (ausser mit `--nicht-oeffnen`).

Die Rohdaten jeder Sitzung (alle Kamerabilder, Protokoll der seriellen
Verbindung) bleiben auf dem PC unter `Steuerung\sitzungen\`. Daraus lassen
sich die Ergebnisse jederzeit neu erzeugen.
