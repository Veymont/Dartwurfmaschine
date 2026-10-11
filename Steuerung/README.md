# Steuerung der Dartwurfmaschine

Dieser Teil soll die Maschine nach jedem Wurf neu einstellen: Die Kamera misst,
wie weit der Dart neben dem Ziel gelandet ist, und die Steuerung rechnet daraus
aus, wie die Motoren der Maschine verstellt werden müssen. Die Motoren steuert
ein Arduino.

**Stand 11. Oktober 2026:** noch nichts gebaut, die Planung beginnt. Der
Kamerateil ist weit fortgeschritten (siehe unten).

## Geplanter Aufbau dieses Ordners

```
Steuerung/
├── README.md      diese Datei
├── UEBERGABE.md   Arbeitsstand und Entscheide (wird angelegt)
├── pc/            Programm auf dem PC: liest die Messung der Kamera, rechnet die
│                  Korrektur und schickt sie an den Arduino
└── arduino/       Programm für den Arduino (Motoren)
```

## Was die Kamera liefert (Schnittstelle)

Der Kamerateil (Python-Paket `dartvision`, wird demnächst in den Ordner
`Kamera/` verschoben) misst pro Wurf:

- **Treffer** in Scheibenkoordinaten: Ursprung in der Bullmitte, x nach rechts,
  y nach oben, in mm (Radius der Doppelring-Aussenkante 170 mm), dazu das Feld
  (z. B. `T20`).
- **Abweichung zum Ziel** in mm (`ziel_dx_mm`, `ziel_dy_mm`). Das Ziel ist
  einstellbar, Standard ist die Bullmitte.
- **Verschiebung zum ersten Wurf** der Sitzung in mm (`ref_dx_mm`, `ref_dy_mm`).
  Damit lässt sich mit Probewürfen messen, wie viele mm ein Motorschritt
  ausmacht.
- **Status:** Manchmal findet die Kamera keinen Dart (z. B. wenn der Flight die
  Spitze verdeckt). Dann gibt es keine Messung. Die Steuerung muss damit
  umgehen können.

Die Werte stehen pro Sitzung in einer CSV-Datei (eine Zeile pro Wurf) und sind
in Python direkt verfügbar (`measure()` gibt ein `Measurement` zurück).

Genauigkeit der Kamera mit Modell v8 an einer guten Position (nah, von links):
Median ca. 1 mm, 91 % der Felder richtig, ca. 0.1 s pro Bild auf der
Grafikkarte. Details: `docs/Modelle.md`.

## Erste Ideen aus der Planung des Kamerateils

Diese Ideen sind noch nicht entschieden:

- Die Korrektur über eine 2×2-Matrix *A* rechnen, die angibt, wie viele mm
  sich der Treffer pro Motorschritt in jeder Richtung verschiebt. *A* wird mit
  ein paar Probewürfen geschätzt (Methode der kleinsten Quadrate). Danach:
  Schrittänderung = *A*⁻¹ · Abweichung.
- Die Maschine streut von Wurf zu Wurf. Deshalb nicht auf jeden einzelnen
  Wurf voll reagieren, sondern z. B. über mehrere Würfe mitteln oder nur einen
  Teil der Abweichung korrigieren.
- Verbindung PC ↔ Arduino über USB (serielle Schnittstelle, in Python mit
  pyserial).
