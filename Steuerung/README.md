# Steuerung der Dartwurfmaschine

Dieser Teil stellt die Maschine nach jedem Wurf neu ein. Die Kamera misst, wie
weit der Dart neben dem Ziel gelandet ist, und die Steuerung rechnet daraus aus,
wie die Motoren der Maschine verstellt werden müssen. Die Motoren steuert ein
Arduino.

**Für eine KI oder einen neuen Chat:** Einstieg und Prompt in [docs/KI-Einstieg.md](docs/KI-Einstieg.md).

**Stand 13. Oktober 2026 abends:** Die Maschine zielt selbst (Referenzschuss
aufs Bull, Probeschüsse, Zielen mit Nachstellen), zeigt den erwarteten Treffer
im Kamerabild, zeigt in einer Diagnose die entzerrte Scheibe mit den
Sicherheiten der Kamera-KI, sagt das Feld an, merkt sich die Kalibrierung
(auch eine angefangene), wird nach jedem Schuss stromlos (Enter = weiter) und
kann ihre Streuung messen. Grafiken für die Arbeit: Auswertung jeder Sitzung,
Trichterexperiment, Zeitlupen-Auswertung. **Erste echte Würfe am 13.10.2026:**
Schuss 2 traf die 20. Seit 15.11.2026 sitzt die Pan-Plattform mit einem
Wellenflansch fest auf der Welle, und das Programm fragt die Aufstellung beim
Start ab. Offen: Pan-Mitte nachmessen, neu kalibrieren, Streuungstest
(Projektdokumentation, Abschnitt 11).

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
├── steuerung.cmd      Startdatei: .\steuerung.cmd maschine, auswertung, tests, ...
├── docs/
│   ├── Projektdokumentation.md  alles für die Maturaarbeit in einem Dokument (auch als Kontext für eine KI)
│   ├── KI-Einstieg.md         Prompt und Lesereihenfolge für eine KI, die das Projekt verstehen soll
│   ├── Korrekturrechnung.md   wie die Maschine aus ihren Würfen lernt (Varianten, Vor- und Nachteile, Trichterexperiment)
│   ├── Einrichtung.md         Befehle, Tasten, was gespeichert wird, Installationen
│   └── Quellen.md             Bibliotheken, Lizenzen, Links
├── ergebnisse/        Grafiken und Daten für die Arbeit, jeder Ordner mit INFO.md (Herkunft)
├── arduino/
│   └── Dartmaschine_Homing/   Programm für den Arduino (Motoren, Endschalter, Riegel)
└── pc/                Programm auf dem PC (Python-Paket dartcontrol)
    ├── steuerung.yaml         Einstellungen (COM-Port, Achsen, Kamera, Zielen, Wächter, Ton)
    ├── dartcontrol/           Verbindung, Simulator, Physik, Modell, Zielen, Fenster, Kamera-Anschluss
    └── tests/                 automatische Tests
```

Die wichtigsten Dateien in `pc/dartcontrol/`:

| Datei | Aufgabe |
|---|---|
| `link.py`, `protocol.py` | Verbindung zum Arduino, Meldungen des Sketches lesen |
| `machine.py` | Befehle an den Arduino im Hintergrund (Not-Stopp jederzeit) |
| `physics.py` | Startwerte aus der Wurfparabel |
| `model.py`, `aiming.py` | Modell (kleinste Quadrate), Referenz- und Probeschüsse, Nachstellen |
| `sequence.py`, `station.py`, `dashboard.py` | Schussablauf, Fenster, Zeichnen (Seitenleiste, Diagnose, Hinweiskarten) |
| `camera.py` | einziger Anschluss an den Kamerateil (und die simulierte Kamera) |
| `sound.py` | Pieptöne und Ansage |
| `simulator.py` | simulierter Arduino |
| `report.py`, `funnel.py`, `provenance.py` | Auswertung, Trichterexperiment, Herkunft der Ergebnisse |

## Ablauf

1. **Verbindung:** Das PC-Programm spricht über USB mit dem Arduino und liest
   aus seinen Meldungen, wo die Achsen stehen.
2. **Fenster:** Kamerabild mit Projektion (wo der Dart landen wird),
   Diagnose der Kamera (entzerrte Scheibe, Referenzpunkte, Spitze und
   Wahrscheinlichkeiten), Auslösen nur mit Leertaste und Countdown,
   Not-Stopp jederzeit.
3. **Messen:** Nach dem Schuss misst die Kamera den Treffer, das Programm
   schreibt alles in ein Protokoll.
4. **Lernen:** Startwerte aus der Physik, Modell aus Probewürfen, Nachstellen
   nach jedem Wurf ([Korrekturrechnung](docs/Korrekturrechnung.md)).
5. **An der Maschine:** Trockentest, Streuungstest, Kalibrierung, Zielen auf
   verschiedene Felder.

## Was die Kamera liefert (Schnittstelle)

Der Kamerateil (Python-Paket `dartvision` im Ordner `Kamera/`) misst pro Wurf:

- **Treffer** in Scheibenkoordinaten: Ursprung in der Bullmitte, x nach rechts,
  y nach oben, in mm (Radius der Doppelring-Aussenkante 170 mm), dazu das Feld
  (z. B. `T20`) und wie sicher das Feld ist (z. B. 62 %).
- **Warnungen**, z. B. «Feld unsicher» oder «Kamera verrutscht?».
- **Status:** Manchmal findet die Kamera keinen Dart. Dann gibt es keine
  Messung, und die Steuerung korrigiert nicht (roter Hinweis, Retry).

Genauigkeit mit Modell v8 (Testrunde 3, fünf Kamerapositionen von links):
77 % der Felder richtig, Median 1.5 mm, an guten Positionen (nah, ca. 30°
von links, leicht von unten) 91 %. Auf leeren Scheiben nie ein falscher
Treffer. Weisse Spitzen werden besser erkannt, deshalb nehme ich für die
Maschine weisse. Details: `Kamera/docs/Modelle.md`.

## Starten

Siehe [docs/Einrichtung.md](docs/Einrichtung.md). Kurz, in PowerShell im
Ordner `Steuerung`:

```powershell
.\steuerung.cmd maschine
```
