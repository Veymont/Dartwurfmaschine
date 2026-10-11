# Steuerung der Dartwurfmaschine

Dieser Teil stellt die Maschine nach jedem Wurf neu ein. Die Kamera misst, wie
weit der Dart neben dem Ziel gelandet ist, und die Steuerung rechnet daraus aus,
wie die Motoren der Maschine verstellt werden müssen. Die Motoren steuert ein
Arduino.

**Stand 11. Oktober 2026:** Die Maschine zielt selbst (Referenzschuss aufs
Bull, Probeschüsse, Zielen mit Nachstellen), zeigt den erwarteten Treffer im
Kamerabild, sagt das Feld an, merkt sich die Kalibrierung, kontrolliert
Schrittverluste und kann ihre Streuung messen. Grafiken für die Arbeit:
Auswertung jeder Sitzung und Trichterexperiment. Alles läuft auch in der
Simulation. An der echten Maschine noch nicht getestet (12.10.2026).

## Die Maschine in Kürze

- Federkatapult (Linearschlitten mit Druckfeder, von Hand gespannt),
  Auslösung mit einem Servo-Riegel
- **Pan** (links/rechts) und **Tilt** (Neigung) mit je einem Schrittmotor
  NEMA17, Treiber TMC2209, Endschalter für die Referenzfahrt
- Arduino UNO R4 Minima mit CNC Shield V3, per USB am PC
- Abstand zur Scheibe 2.37 m. Eine Drehung um 1° verschiebt den Treffer um
  etwa 41 mm, bei Pan wie bei Tilt.

## Aufbau dieses Ordners

```
Steuerung/
├── README.md          diese Datei
├── UEBERGABE.md       Arbeitsstand und Entscheide (für neue Claude-Sitzungen)
├── docs/
│   ├── Korrekturrechnung.md   wie die Maschine aus ihren Würfen lernt (Varianten, Vor- und Nachteile)
│   ├── Einrichtung.md         Befehle, Installationen
│   └── Quellen.md             Bibliotheken, Lizenzen, Links
├── arduino/
│   └── Dartmaschine_Homing/   Programm für den Arduino (Motoren, Endschalter, Riegel)
└── pc/                Programm auf dem PC (Python-Paket dartcontrol)
    ├── steuerung.yaml         Einstellungen (COM-Port, Achsen, Kamera, Tasten)
    ├── dartcontrol/           Verbindung, Simulator, Maschinenfenster, Kamera-Anschluss
    └── tests/                 automatische Tests
```

## Ablauf (Plan)

1. **S1 Verbindung** (gebaut, getestet): Das PC-Programm spricht über USB mit dem
   Arduino und liest aus seinen Meldungen, wo die Achsen stehen.
2. **S2 Handbetrieb** (gebaut): Kamerabild, Achsen mit Tasten verstellen, Auslösen nur
   mit Bestätigung und Countdown.
3. **S3 Wurf messen** (gebaut): Nach dem Schuss misst die Kamera den Treffer, das
   Programm schreibt alles in ein Protokoll.
4. **S4 Rechnung** (gebaut): Startwerte aus der Physik, Modell aus Probewürfen, Nachstellen nach jedem Wurf, Projektion
   ([Korrekturrechnung](docs/Korrekturrechnung.md)).
5. An der Maschine: Trockentest, erster Schuss, Streuung messen, Probewürfe,
   Zielen auf verschiedene Felder.

## Was die Kamera liefert (Schnittstelle)

Der Kamerateil (Python-Paket `dartvision`, wird demnächst in den Ordner
`Kamera/` verschoben) misst pro Wurf:

- **Treffer** in Scheibenkoordinaten: Ursprung in der Bullmitte, x nach rechts,
  y nach oben, in mm (Radius der Doppelring-Aussenkante 170 mm), dazu das Feld
  (z. B. `T20`).
- **Abweichung zum Ziel** in mm (`ziel_dx_mm`, `ziel_dy_mm`).
- **Verschiebung zum ersten Wurf** der Sitzung in mm (`ref_dx_mm`, `ref_dy_mm`).
- **Status:** Manchmal findet die Kamera keinen Dart. Dann gibt es keine
  Messung, und die Steuerung korrigiert nicht.

Genauigkeit der Kamera mit Modell v8 an einer guten Position: Median ca.
1 mm, 91 % der Felder richtig. Details: `docs/Modelle.md` im Hauptordner.

## Starten

Siehe [docs/Einrichtung.md](docs/Einrichtung.md). Kurz, in PowerShell:

```powershell
cd Steuerung\pc
uv run --with pyserial==3.5 python -m dartcontrol verbinden
```
