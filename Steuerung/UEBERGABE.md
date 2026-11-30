# Übergabe: Steuerung der Dartwurfmaschine

Stand: 11. Oktober 2026 (Sonntag). Dieses Dokument fasst Hardware, Plan,
Entscheide und Stand der Steuerung zusammen, damit eine neue Claude-Sitzung
ohne den Gesprächsverlauf weiterarbeiten kann. Wie die Übergabe des
Kamerateils spricht es vom «Nutzer». README und andere Dokumentation dagegen
in der Ich-Form des Nutzers.

> **Wichtigster Punkt zuerst:** Plan freigegeben, **S1–S4 gebaut**
> (Abschnitt 6) und alle Extras ausser dem Spielmodus (Abschnitte 6, 8, 9):
> Befehl `maschine` zielt selbst (Referenzschuss aufs Bull, 4 Probeschüsse,
> Zielen mit Nachstellen B3+), Projektion und Diagnose im Fenster,
> `--simulation` für alles ohne Hardware. 140 Tests grün. **An der echten
> Maschine noch nicht getestet** (Mechanik ab 11.10. 23 Uhr, erste Schüsse
> 12.10.). Der Nutzer will möglichst nichts selbst machen. Zeitplan sehr
> knapp (Abschnitt 1). Neuester Stand: Abschnitt 9.

---

## 1. Auftrag, Regeln, Zeitplan

- **Ziel:** Aus der Abweichung, die die Kamera nach jedem Wurf misst, die
  Maschine über den Arduino neu einstellen. Es sollen **verschiedene Felder**
  angepeilt werden können, nicht nur das Bull.
- **Arbeitsweise (Wunsch des Nutzers, 11.10.2026):** Schritt für Schritt
  gemeinsam herausfinden. Vorschläge des Nutzers (z. B. zum Ablauf beim
  Auslösen) sind **Ideen, keine Pflicht**. Claude schreibt den ganzen Code,
  entscheidet technisch und begründet kurz. Was der Nutzer selbst tun muss,
  Schritt für Schritt erklären. Bei Unklarheiten fragen statt raten.
- **Nur im Ordner `Steuerung/` arbeiten.** Alles ausserhalb nur lesen. Der
  Kamerateil (`src/dartvision`) wird von einem anderen Chat demnächst nach
  `Kamera/` verschoben.
- Regelmässig committen und auf den eigenen Branch pushen. Nach `main` nur
  nach kurzer Rückfrage und mit grünen Tests. Branches nie löschen.
- Deutsch, Schweizer Schreibweise (ss, nie ß). Bezeichner im Code englisch.
- Private E-Mail-Adresse nie in Commits oder Dateien. Git-Identität:
  `Veymont <337701506+Veymont@users.noreply.github.com>`.
- **Installationen (seit 11.10.2026):** Claude darf alles installieren, was
  das Projekt braucht, ohne vorher zu fragen. Nur bei «echt Speziellem»
  kurz um OK bitten. **Alles dokumentieren** für den späteren Text: was,
  warum, Version, Link, Lizenz (`Steuerung/docs/Einrichtung.md`,
  `Steuerung/docs/Quellen.md`).
- Ausdrücklicher Wunsch: Für die Maturaarbeit alles nachvollziehbar
  dokumentieren (wieso, weshalb, Links).
- Nichts endgültig löschen, stattdessen nach `aussortiert/` verschieben.
- **Das LCD des Dartboards wird nie verwendet.**
- Umgebung: siehe `UEBERGABE.md` im Hauptordner, Abschnitt 11 (uv-Variablen,
  Smart App Control ist inzwischen aus).
- **Zeitplan des Nutzers:** So 11.10. abends Mechanik fertig. **Mo 12.10.
  erste Schüsse, Steuerung soll Montagabend fertig sein.** Di 13.10. nur
  Puffer, danach Schluss (Ferien, dann Text schreiben).

## 2. Hardware (Angaben des Nutzers, 11.10.2026)

### Wurf
- **Federkatapult:** Linearschlitten mit Druckfeder, von Hand gespannt, fester
  Hub 142.6 mm. Federkraft **nicht** verstellbar. Schlitten schlägt mit
  ca. 4.4 J in einen TPU-Puffer.
- **Auslösung:** Servo DS3218 zieht einen Riegelbolzen (Befehl `r`). Servo
  über UBEC versorgt (6.17 V gemessen), Signal an A0. **Seit 13.10.2026
  (Elektronik-Chat): halten 125°, auslösen 150°** (gemessen mit dem neuen
  Servohebel mit 25 Zähnen; der Servo zieht zum Auslösen nach oben, unter
  ca. 90° drückt der Hebel gegen die Wand). Riegel komplett montiert.
  Vorher (CAD): 90° / 63°. **Seit 30.11.2026 (Servo neu montiert): halten
  35°, auslösen 65°** (Abschnitt 23).
- Laden und Dart aus der Scheibe ziehen: von Hand.
- **Aufstellung zuhause (seit 13.10.2026, bleibt so):** Unterseite der Basis
  1473 mm über Boden (gemessen). Dartspitze bei Tilt 0° 190.6 mm über der
  Basis-Unterseite (CAD), 206 mm vor und 68 mm über der Tilt-Achse, steigt
  mit Tilt um ca. 3.4 mm/°; beim Bull-Winkel ca. 1.69 m über Boden. Bull
  1.73 m → **Bull nur 0.04 m über dem Abschuss** (vorher 0.23 m bei
  Abschuss 1.50 m). Dartspitze bis Scheibenfläche 2.37 m (angenommen, wird
  nachgemessen). Austrittsgeschwindigkeit ca. 10 m/s (gerechnet, nicht
  gemessen). Streuung noch nicht gemessen.

### Achsen
- Genau zwei Achsen: **Pan** (links/rechts) und **Tilt** (hoch/runter). Höhe
  nur über Tilt.
- Motoren: 2× NEMA17 ACT 17HS4417P1-X4, 1.8° (200 Vollschritte/U),
  1.7 A/Phase.
- Treiber: 2× TMC2209 (MKS V2.0), Standalone, ohne Jumper = 1/8-Mikroschritt,
  1600 Schritte/U. Vref 1.24 V (X) / 1.29 V (Y), ca. 0.87 / 0.91 A.
- **Pan:** Plattform direkt auf der Motorwelle: 4.444 Mikroschritte pro Grad
  (0.225° pro Mikroschritt). Nicht selbsthemmend.
- **Tilt:** Motor → Kupplung → Gewindestange M4 (Steigung 0.7 mm) →
  Mutterblock → Hebel mit Langloch → Tilt-Welle. Im Mittel 0.398 mm
  Mutterweg pro Grad (CAD) → ca. 910 Mikroschritte pro Grad. Hebel nicht
  ganz linear. Gewindestange selbsthemmend. Tilt hat einmal Schritte
  verloren (vor einem Umbau, Ursache unklar). Tilt-Mechanik wird am
  11.10. neu aufgebaut.
- Endschalter je auf der Minus-Seite. Nach `home`: 0° = Klick des Schalters.
  - Pan: Software-Grenzen 1.0 … 12.0° ab Klick, Mitte ca. 5.5° (CAD).
  - Tilt: Software-Grenzen 0.7 … 27.0° ab Klick, waagrecht ca. 2.2° (CAD).
    Bis 29° mechanisch getestet, harter Anschlag ca. 1.3° unter dem Klick.
  - Bedarf (Rechnung des Nutzers bei 10 m/s): Pan ±4.0° um die Mitte, Tilt
    7.8 … 16.5° über waagrecht für den ganzen Doppelring.
- Ob die Maschine beim Schuss verrutscht, ist noch nicht getestet (sonst wird
  sie festgeschraubt).

### Elektronik
- **Arduino UNO R4 Minima** (Original, Board-Paket «Arduino UNO R4 Boards»
  1.6.0), natives USB, unter Windows als COM3, kein Extra-Treiber.
- **CNC Shield V3** (Joy-IT ARD-CNC-Kit1):
  - Pan = Achse X (STEP D2, DIR D5), Tilt = Achse Y (STEP D3, DIR D6)
  - Treiber-Enable D8 (LOW = an)
  - Endschalter Pan an X- (D9), Tilt an Y- (D10), INPUT_PULLUP, gedrückt = LOW
  - Servo-Signal an «Abort» = A0
- Netzteil Mean Well GST60A12, 12 V / 5 A. Servo separat über UBEC 6.0 V.
- Keine Taster, Potis oder Display an der Maschine.
- Zurzeit Arduino und Kamera am selben PC (RTX 4090). **Für die Vorführung
  auch auf einem Laptop:** COM-Port einstellbar oder automatisch, nichts fest
  auf COM3 oder auf die Grafikkarte auslegen.

### Arduino-Sketch
**Seit 11.10.2026 in `Steuerung/arduino/Dartmaschine_Homing/` und von
Claude übernommen** (der Nutzer: «du darfst sogar alles übernehmen»).
Unverändert kopiert aus
`C:\Users\mr_st\Downloads\Dartmaschine_Homing\Dartmaschine_Homing.ino`
(Stand 8.10.2026, AccelStepper 1.64.0, Servo; Arduino IDE 2.3.10). Die
Kopie in Downloads bleibt liegen, ist aber veraltet. Der Nutzer hat einen
separaten **Elektronik-Chat**. Der bekommt vom Nutzer einen kurzen Hinweis,
wo der Sketch jetzt liegt und dass Texte und Befehle nur nach Absprache
geändert werden (Text in Abschnitt 7).

- Seriell 115200 Baud, Zeilenende `\n`. Wenn Python den Port benutzt, muss der
  serielle Monitor der Arduino IDE geschlossen sein.
- Befehle: `home` (Pan, dann Tilt; blockiert bis fertig), `hp`, `ht`,
  `p <Grad>` / `t <Grad>` relativ, `pa <Grad>` / `ta <Grad>` absolut (nur
  referenziert), `ps <Schritte>` / `ts <Schritte>` relativ, `s` Status,
  `h` Riegel halten, `r` auslösen (400 ms, danach wieder halten),
  `w <Servowinkel>`, `on` / `off` (off = Referenz verloren), `x` Not-Stopp.
- Nach jeder Fahrt eine Zeile, z. B.
  `Tilt: steht bei 12.00 Grad (10917 Schritte)  |  noch moeglich: minus ... Grad (...), plus ... Grad (...)`.
  Ziele ausserhalb der Grenzen werden gekürzt (`Pan: GRENZE - ...`).
- Weitere Meldungen: `FEHLER - Schalter nicht gefunden`, `Referenzfahrt mit x
  abgebrochen`, `NOT-STOPP`, `Pan-Endschalter erreicht -> gestoppt`,
  `ACHTUNG nicht referenziert`, `... ist nicht referenziert -> zuerst ...`.
- Fahrbefehle laufen im Hintergrund (loop), die Positionsmeldung kommt, wenn
  die Achse steht. Auch bei einem Ziel gleich der aktuellen Position kommt
  eine Meldung.
- Geschwindigkeiten: Pan max. 400 Schritte/s (90°/s), Tilt 1400 Schritte/s
  (ca. 1.5°/s).

## 3. Berechnete Kennzahlen (Claude, 11.10.2026, nicht gemessen)

- **Pan seitlich:** 2370 mm × tan(0.225°) ≈ **9.3 mm pro Mikroschritt**.
  Feiner kann die Maschine seitlich nicht zielen. Mit Jumpern für 1/16 oder
  1/32 wären es 4.7 bzw. 2.3 mm (Belegung der TMC2209-Jumper vorher im
  Datenblatt prüfen; nur falls die Streuung kleiner ist als 9 mm).
- **Pan:** ca. 41.4 mm pro Grad auf der Scheibe (2370 mm × π/180).
- **Tilt:** Wurfparabel bei 10 m/s, 2.37 m: ca. **41 mm pro Grad** (40.8 bei
  8°, 41.9 bei 16.5° über waagrecht, also fast linear im Winkel). Pro
  Mikroschritt ca. 0.05 mm.
- **Bull** (Aufstellung zuhause, 4 cm über Abschusshöhe): ca. 7.7° über
  waagrecht bei 10 m/s, also ca. **9.9° ab Klick** (physics.py: 7.70° /
  9.90°, 40.8 mm pro Grad Tilt). Bei 9 bzw. 11 m/s: 9.3° bzw. 6.5° über
  waagrecht. Erster Schuss kann deshalb einige cm daneben liegen. (Alte
  Aufstellung mit 23 cm: 12.35° über waagrecht, Tilt 14.55°.)
- **Geschwindigkeit:** 1 % schneller (0.1 m/s) → ca. 6 mm höher. Vermutlich
  die Hauptursache der Streuung in der Höhe.
- Grobe Matrix vor dem ersten Wurf: A ≈ [[±41, 0], [0, 41]] mm pro Grad
  (Vorzeichen von Pan noch unbekannt).

## 4. Plan (vom Nutzer am 11.10.2026 freigegeben)

Der Nutzer: «sonst finde ich den Plan gut». Nur die Korrekturrechnung wollte
er genauer erklärt haben, mit Vor- und Nachteilen. Das steht jetzt in
`docs/Korrekturrechnung.md`. Entschieden ist sie noch nicht.

### Aufbau

```
Kamera ──> dartvision.measure() ──┐
                                  v
                   PC: Steuerung (Python, Steuerung/pc/)
                   Modell, Korrektur, Ablauf, Protokoll
                                  │  USB seriell, 115200 Baud, Textzeilen
                                  v
                   Arduino UNO R4 + Sketch des Nutzers
                         │                 │
                 Pan/Tilt-Motoren     Servo-Riegel
```

### Schritte

Jeder Schritt einzeln: bauen, Nutzer testet, dann gemeinsam weiter.

Sonntag, ohne Maschine:
- **S1 Verbindung:** Python spricht mit dem bestehenden Sketch (unverändert).
  Port automatisch (USB-Kennung des Arduino) oder einstellbar. Wartet auf die
  Meldung «steht bei … Schritte», liest die Schritte zurück, erkennt
  Fehlermeldungen, Zeitlimits, protokolliert den ganzen Verkehr. Dazu ein
  Simulator, der antwortet wie der Sketch (Tests ohne Hardware). Test mit
  dem Nutzer: nur `s` (fährt nichts).
- **S2 Handbetrieb:** Fenster mit Kamerabild. Tasten verstellen Pan/Tilt,
  `home`, Auslösen nur mit Bestätigung und Countdown. Für die ersten Schüsse.
- **S3 Wurf messen:** nach dem Auslösen kurz warten, Bild nehmen, mit der
  Kamera-KI messen, eine Zeile ins Protokoll (Pan/Tilt in Schritten, Treffer,
  Abweichung). Kein Dart gefunden → nochmals messen oder Wurf auslassen.
- **S4 Rechnung + Simulation:** Modell, Kleinste-Quadrate-Schätzung,
  Korrekturregel. Simulierte Würfe mit Streuung, um Korrekturregeln zu
  vergleichen.

Montag, mit Maschine:
- **M1 Trockentest:** `home`, Achsen fahren, Servo ohne Federspannung.
  Pan-Richtung ansehen.
- **M2 Erster Schuss** mit den Startwerten aus Abschnitt 3 (Pan 5.5°, Tilt
  ca. 9.9° ab Klick, Aufstellung zuhause).
- **M3 Streuung:** ca. 5 Würfe mit gleicher Einstellung → Standardabweichung.
- **M4 Probewürfe:** Kreuz oder Raster um das Bull (z. B. Pan ±2°, Tilt
  ±3°), je 1–2 Würfe → A und b mit kleinsten Quadraten. Restfehler mit der
  Streuung vergleichen (zeigt, ob ein lineares Modell reicht).
- **M5 Zielen:** Ziel wählen (BULL, T20 …), Maschine stellt ein, Wurf,
  Korrektur. Auswertung über ca. 10 Würfe.

### Korrekturrechnung (Vorschlag)

- Modell: **Treffer = A · (Pan, Tilt) + b**, A 2×2 in mm pro Grad (mit
  Kopplung), b Verschiebung in mm. Eingabe sind die Winkel, die der Arduino
  tatsächlich meldet (nach Rundung auf Schritte).
- Zielen: (Pan, Tilt) = A⁻¹ · (Ziel − b), auf die Grenzen beschränkt.
- Nach jedem Wurf: e = Treffer − Vorhersage, **b ← b + g · e**.
- g = 1 (volle Korrektur) verfolgt den Zufall: Streuung wächst um √2
  (Deming-Trichterexperiment). Vorschlag: g = 1/n (Mittelwert der bisherigen
  Würfe), aber mindestens ca. 0.2, damit langsames Wandern verfolgt wird.
  Entscheid nach M3 und Simulation.
- b gilt für die ganze Scheibe: Ein Wurf auf T20 verbessert auch das Bull.

### Sicherheit beim Auslösen (Ideen, gemeinsam festlegen)

- `r` nur nach Taste + sichtbarem Countdown (z. B. 3 s), jede Taste bricht ab.
  Ohne Bestätigung nie.
- Nur auslösen, wenn beide Achsen referenziert sind und stillstehen.
  Optional: Kamera prüft vorher, dass kein Dart mehr in der Scheibe steckt.
- Hardware-Hinweise an den Nutzer: Minus des UBEC mit GND des Arduino
  verbinden (gemeinsame Masse für das Servosignal). Beim Hochladen oder
  Neustart des Arduino ist der Servo kurz ohne Signal: dann nie gespannt
  lassen.

### Technische Entscheide (umgesetzt in S1)

- Python mit **pyserial 3.5** (BSD-3), installiert per
  `uv run --with pyserial==3.5` (nur uv-Zwischenspeicher, nichts ausserhalb
  von `Steuerung/` geändert). Dokumentiert in `docs/Einrichtung.md`.
- Sketch unverändert verwendet, PC liest die Meldungen für Menschen per
  regulärem Ausdruck (`dartcontrol/protocol.py`). Mögliche spätere
  Erweiterungen des Sketches, nur falls nötig: maschinenlesbare
  Statuszeile, Meldung verlorener Schritte bei `home`, `r` nur bei
  Stillstand.
- Paket `dartcontrol` in `Steuerung/pc/`, Befehle deutsch, Start im Ordner
  `Steuerung\pc` mit `uv run --with pyserial==3.5 python -m dartcontrol
  <befehl>`. Tests mit `... python -m pytest -q` (eigene `pytest.ini`).
  Später importiert nur **eine** Datei `dartvision` (wegen Umzug nach
  `Kamera/`). Die Tests laufen ohne dartvision und ohne Hardware.
- Python-Umgebung: die des Kamerateils mitbenutzen. Im Worktree hat uv eine
  eigene `.venv` angelegt (ohne torch). Für den Betrieb mit Kamera klären,
  von wo gestartet wird (Modelle liegen nur im Hauptordner).
- Laptop: Port automatisch (USB-Kennung 0x2341 oder «Arduino» in der
  Beschreibung), `--port` oder `arduino.port` in `steuerung.yaml` als
  Ausweg. Kamera-Konfiguration später wählbar (`config/prozessor.yaml`).

### Risiken

- **Schrittverlust Pan:** direkt angetrieben, nicht selbsthemmend. Rückstoss
  oder Spannen von Hand kann Pan verdrehen, ohne dass die Maschine es merkt.
  Kamera würde einen Sprung sehen. Abhilfe falls nötig: Pan-Referenzfahrt
  vor jedem Wurf (wenige Sekunden).
- Pan-Auflösung 9.3 mm (siehe oben).
- Tilt-Hebel nicht linear: zeigt sich im Restfehler von M4, dann Modell
  erweitern.
- Modelldateien (`modelle/`) liegen nur im Hauptordner
  `C:\Users\mr_st\Dartwurfmaschine`, nicht im Worktree. Für den Betrieb an
  der Maschine klären, von wo gestartet wird.
- GitHub Actions testet nur `tests/` im Hauptordner (`testpaths`). Tests der
  Steuerung dort aufnehmen braucht eine Änderung ausserhalb von `Steuerung/`
  → nur nach Rückfrage.

## 5. Offene Fragen an den Nutzer

1. ~~OK zum Plan?~~ Ja (11.10.2026).
2. ~~pyserial installieren?~~ Ja, allgemeine Erlaubnis (11.10.2026).
3. ~~Sketch übernehmen?~~ Ja, ganz übernehmen (11.10.2026).
4. **Korrekturrechnung:** Variante wählen, nachdem die Streuung gemessen ist
   (Vorschlag A2 + B3+, siehe `docs/Korrekturrechnung.md`).
5. ~~S1-Test am echten Arduino~~ Erfolgreich (11.10.2026, Abschnitt 6).
6. ~~Ablauf beim Auslösen~~ Festgelegt 11.10.2026 (Abschnitt 6, S2).
7. **S2/S3-Test** durch den Nutzer: Fenster `maschine` mit Webcam und Arduino
   (Feder NICHT gespannt).

## 6. Stand und nächste Schritte

- 11.10.2026: Unterlagen gelesen, Hardware erfragt, Sketch gelesen,
  Plan gemacht und freigegeben.
- **S1 gebaut (11.10.2026):**
  - `dartcontrol/config.py` (lädt `steuerung.yaml`, Achsen mit Schritten pro
    Grad, Grenzen, Startposition; Rundung wie `lround`)
  - `dartcontrol/protocol.py` (Meldungen lesen und für den Simulator
    erzeugen)
  - `dartcontrol/link.py` (`ArduinoLink`: `status`, `home`, `move_to`,
    `fire`, `stop`, Protokolldatei `seriell.log`, automatische Portsuche)
  - `dartcontrol/simulator.py` (`SimulatedArduino`, gleiche Texte wie der
    Sketch, angenäherte Fahrzeiten, `time_factor=0` für Tests, Endschalter,
    harter Anschlag, defekter Schalter, `lose_steps`)
  - `dartcontrol/cli.py`: Befehle `ports`, `verbinden`, `konsole` (fragt bei
    `r` und `w` nach, Strg+C schickt `x`), alle mit `--simulation`
  - Tests: `test_protocol.py`, `test_link.py`, `test_sketch.py` (vergleicht
    Konstanten, Texte und Befehle des Sketches mit der PC-Seite). 77 grün.
  - Im Simulator mit echten Zeiten: `home` ca. 12 s, Fahrt Pan 5.4→9.45° und
    Tilt 2.2→16.5° ca. 10 s (Tilt ist langsam, ca. 1.5°/s).
  - **Test am echten Arduino (11.10.2026, Nutzer im Terminal der App):**
    `verbinden` fand **COM3 automatisch**, **kein Neustart beim Öffnen des
    Ports** (UNO R4 Minima mit nativem USB) → die Referenz bleibt über
    Programmstarts hinweg erhalten, `home` nur nach Einschalten oder `off`.
    Status richtig gelesen (beide frei, nicht referenziert). Aus Claudes
    Sitzung heraus sieht `ports` keinen Anschluss; Tests am echten Gerät
    deshalb immer im Terminal des Nutzers (Claude kann es mit
    read_terminal lesen).
- **Ablauf beim Auslösen, Entscheide des Nutzers (11.10.2026, per Auswahl):**
  1. Leertaste + **3 s Countdown**, **jede Taste bricht ab**.
  2. Kamera prüft vorher, ob noch ein Dart steckt: **nur warnen**, nicht
     blockieren (Warnung erscheint im Countdown).
  3. Messen **automatisch ca. 1.5 s** nach dem Auslösen.
  4. Nach der Messung **sofort** auf die korrigierte Position fahren (ab S4).
  Zusätzlich fest (Claude): Auslösen nur, wenn beide Achsen referenziert
  sind und stillstehen; der Arbeits-Thread prüft das direkt vor `r` noch
  einmal.
- **S2 + S3 gebaut (11.10.2026):** Befehl `maschine` (Fenster).
  - `machine.py`: Arbeits-Thread für alle Arduino-Befehle (Fenster friert
    nicht ein, Not-Stopp jederzeit). Sollwerte pro Achse, Tasten verschieben
    den Sollwert, mehrere Tastendrücke = eine Fahrt. Grenzen in Python
    geklemmt.
  - `sequence.py`: Schussablauf als Zustandsmaschine ohne Fenster (testbar).
  - `station.py`: Fenster (OpenCV, nur ASCII-Text). Tasten: Pfeile fein
    (Pan 0.225°, Tilt 0.1°), A/D/W/S grob (1°), H home, Leertaste
    auslösen, X/Esc Not-Stopp, Q Ende. Pan-Richtung der Pfeile noch nicht
    an der Maschine geprüft.
  - `camera.py`: **einzige Datei mit dartvision-Import.** Lädt die
    dartvision-Konfiguration plus `camera.config` (Standard
    `config/prozessor.yaml`: opencv, tta 1, weil die 4090 am 11.10. durch
    das Training v9x des Kamera-Chats voll belegt war) und `camera.model_dir`
    (in `Steuerung/pc/lokal.yaml`, gitignored über `Steuerung/.gitignore`,
    auf diesem PC `C:/Users/mr_st/Dartwurfmaschine/modelle`). Messung wie
    `messen` im Kamerateil, Kontrollbild + Originalbild + Kamera-CSV im
    Sitzungsordner unter `kamera/`. Geprüft mit Bildern aus
    `daten/eigene/test_v4_schwarz`: v8 auf dem Prozessor ca. 0.9 s pro
    Messung, Ergebnis und Kontrollbild korrekt.
  - `throwlog.py`: `wuerfe.csv` der Steuerung (Pan/Tilt in Grad und
    Schritten, Treffer, Ziel, Abweichung) = Grundlage für S4.
  - Ziel kommt vorerst aus der Kamera-Konfiguration (Standard BULL).
  - 96 Tests grün (neu: test_machine, test_sequence, test_station).
  - Am echten Gerät (Webcam + Arduino zusammen) noch nicht getestet.
- **Test S2/S3 durch den Nutzer (11.10.2026):** mit `--simulation` (damals:
  nur Arduino simuliert, echte Webcam) erfolgreich: home, Tasten, Countdown,
  Auslösen, Messung «S20». Mit echtem Arduino: Absturz beim Schliessen des
  Fensters mit X (`destroyWindow`), behoben.
- **Wünsche des Nutzers (11.10.2026):** «Ich will eigentlich nie selbst Pan
  und Tilt verstellen, das soll die Maschine machen» und «möglichst wenig
  selbst machen, die KI soll alles machen». Referenzschuss **immer aufs
  Bull**, keine Taste B. Projektion wie ein «Aimbot» gewünscht (Vor- und
  Nachteile erklärt: Scheingenauigkeit → Kreis, anfangs grob, Schrittverlust
  unsichtbar, Lage der Scheibe nicht live).
- **S4 gebaut (11.10.2026):**
  - `physics.py`: schiefer Wurf ohne Luftwiderstand → Startwinkel fürs Bull
    (damals 12.35° über waagrecht bei 10 m/s → Tilt 14.55° ab Klick; seit
    der Aufstellung zuhause 13.10.2026: 7.70° → Tilt 9.90°), 41.4 mm/°
    seitlich, 41.1 mm/° Höhe (jetzt 40.8 mm/°).
  - `model.py` (`AimModel`): Treffer = A·(Winkel − Startwinkel) + c,
    Ridge-Kleinste-Quadrate mit Physik als Vorgabe
    (λ = Streuung/prior_sigma), **Pan-Drehrichtung wird aus den Würfen
    gelernt** (Vorgabe umgedreht, wenn die Daten klar dagegen sprechen),
    Streuung ab 4 Würfen, Unsicherheit der Vorhersage.
  - `aiming.py` (`AimController`): Phasen Referenzschuss (Bull) → 4
    Probeschüsse (Ziele 80/100 mm um das Bull, gezielt mit aktuellem
    Modell) → Zielen (Bull oder Mausklick). Nachstellen B3+:
    g = max(1/(n+1), min_gain), n zählt die Kalibrierwürfe mit. Ausreisser
    (> 4σ und > 40 mm): erstes Mal nicht korrigiert, zweites Mal in Folge
    g = 1. Ziele ausserhalb der Grenzen werden geklemmt (Hinweis).
  - `station.py`: macht alles selbst: Referenzfahrt beim Start (falls
    nötig), zielt nach Start/Referenzfahrt/Messung/Klick, Projektion
    (Fadenkreuz Ziel, Punkt + Kreis 2σ, frühere Treffer), Mausklick =
    Ziel, Lage der Scheibe alle 20 s im Hintergrund neu, `modell.json` pro
    Sitzung. `show=False` und `clock` für Tests ohne Fenster.
  - `camera.py`: `_BoardView` (Bild ↔ Scheibe), Hintergrund-Erkennung mit
    Sperre ums Modell, `SimulatedCamera` (gezeichnete Scheibe 1280×720,
    «wahre» Maschine absichtlich anders: Pan andersrum, Kopplung,
    Tilt-Krümmung, erster Schuss +25/+55 mm, Streuung, 10 % nicht erkannt).
  - CLI `maschine`: `--simulation` = alles simuliert, `--sim-arduino` = nur
    Arduino, `--seed`. Einstellungen in `steuerung.yaml` (Abschnitte
    `machine`, `aiming`).
  - 110 Tests grün, darunter ein ganzer simulierter Durchlauf mit 15 Würfen
    (`test_full_simulation.py`).
- **Code-Durchsicht (11.10.2026, auf Wunsch des Nutzers), behobene Fehler:**
  1. Pan-Untergrenze 1.0° = 4.44 Schritte: Python rundete auf 4, der
     Sketch kürzt auf 5 (aufgerundete Grenze) → Sollwert nie erreicht,
     Fahrbefehl endlos wiederholt, nie bereit zum Auslösen. Neu
     `AxisSpec.reachable_steps` + Schutz: Sollwert nicht erreicht → verwerfen.
  2. Alter Fehler (`machine.error`) konnte die Phase «löst aus» abbrechen,
     der Schuss ging trotzdem los → Wurf ohne Messung. Neu: `fire()` löscht
     alte Fehler, Grund einer Ablehnung in `fire_problem`.
  3. Nach Not-Stopp hätte die nächste Leertaste aus der angehaltenen Stellung
     geschossen. Neu: Pause nach Not-Stopp, Leertaste = weitermachen (neu
     zielen), erst die nächste Leertaste löst aus.
  4. Neustart des Arduino während der Sitzung wurde nicht bemerkt. Neu:
     Startmeldung zählt (`link.restart_count`), Referenz gilt als verloren,
     automatische Referenzfahrt.
  5. Mausklick während des Countdowns brach nicht ab (jetzt wie jede Taste);
     Q während des Schusses beendete ohne Messung (jetzt «bitte warten»).
  6. Zwei Ausreisser in entgegengesetzte Richtungen wurden als «echte
     Veränderung» voll übernommen. Jetzt nur, wenn beide ähnlich liegen.
  7. Kalibrierung ohne Plausibilitätsprüfung: eine falsche Messung bei den
     Probeschüssen konnte A verderben. Neu: Hauptwirkung 50–160 % der Physik,
     Kopplung ≤ 30 %, sonst Physik-A mit gelernter Pan-Richtung.
  8. Kamera findet die Spitze nicht → bisher sofort aufgegeben. Neu: bis zu
     2 weitere Bilder messen.
  119 Tests grün (threadbasierte Tests 5× wiederholt, stabil).
- **Noch offen (Verbesserungspotenzial, nicht umgesetzt):** GitHub Actions
  testet die Steuerung nicht (Workflow liegt ausserhalb `Steuerung/`);
  die Steuerung nutzt den Kamerateil-Stand von `main` 304fc19 (neuere
  Verbesserungen erst nach Zusammenführen); Streuung nur aus den 5
  Kalibrierwürfen geschätzt; Sketch könnte maschinenlesbaren Status,
  Meldung verlorener Schritte und Schutz gegen `r` während Fahrt bekommen.
- **Feature-Liste (11.10.2026) und Antworten des Nutzers:**
  1 Streuungstest (Frage: nach Umstellen neu? → erklärt, offen),
  2 Dart anklicken → stattdessen **grosser roter Hinweis + Retry** (gebaut),
  3 Auswertungsgrafiken (nicht verstanden → erklärt, offen),
  4 Trichterexperiment-Grafik (offen), 5 **Spielmodus mit echten
  Dart-Regeln** (z. B. 501 mit Checkout-Logik, bei falschem Feld neu planen,
  Zufalls-Startpunktzahl) nur als «extra extra», 6 Kalibrierung merken
  («wie umsetzen?» → erklärt, offen), 7 **Schrittverlust-Wächter** (gebaut),
  8 Ton und Ansage («wie?» → erklärt, offen), 9 **Flugbahn** (gebaut),
  10 **Statistik live** (gebaut). Dazu Wunsch: **Fenster bildschirmfüllend**
  (gebaut).
- **Gebaut (11.10.2026 abends):**
  - `dashboard.py`: Bildschirmgrösse (DPI-bewusst, Arbeitsfläche ohne
    Taskleiste, Taste F = Vollbild), Aufteilung Kamerabild links /
    Seitenleiste rechts (Phase, Achsen, Vorhersage, letzter Wurf,
    Statistik, Flugbahn, Meldungen), Hinweis-Kasten (`banner`),
    `ThrowStats`, `draw_trajectory` (Geschwindigkeit aus der Vorhersage
    zurückgerechnet).
  - `station.py`: `PendingShot` (Kein Dart erkannt → roter Hinweis,
    Leertaste = Retry, M = nochmals messen), Wächter nach N Würfen
    (`guard.every_throws`, Achsen `guard.axes`) und nach Ausreissern (Pan +
    Tilt), `kontrollen.csv`. Bull: SB und DB zählen als Zielfeld.
  - **Sketch geändert** (`Abweichung beim Klick`, nur wenn vorher
    referenziert). `link.home_axis`, `Reply.deviations`, Simulator spielt es
    nach. **Der Nutzer muss den Sketch neu hochladen.**
  - Streuung wird beim Zielen laufend aus den letzten 20 Würfen geschätzt
    (Trichter-Faktor herausgerechnet).
  - 123 Tests grün.
- **Nutzer pusht eine neue Version des Kamerateils** (Chat 11.10.2026, «warte
  kurz»). Danach prüfen, ob `camera.py` (Import von dartvision, Pfade
  `config/prozessor.yaml`, Modelle) noch passt, und mit main abgleichen.
- **Entscheide des Nutzers (11.10.2026 abends):** 4 Trichter «unbedingt»,
  5 Spielmodus: zuerst normales Spiel als Extra 1, Zufalls-Startpunktzahl
  als «extra extra», 6 Kalibrierung merken ja, 8 Ton/Ansage ja mit Taste V
  und Lautsprecher-Symbol (rot = aus, Standard an). Zu 1–3 wollte er
  Claudes Empfehlung (Claude: alle ja, siehe Chat).
- **Gebaut (11.10.2026 abends):**
  - `sound.py`: Pieptöne (winsound) im Countdown und beim Auslösen, Ansage
    des Feldes mit «Microsoft Hedda» (de-DE, System.Speech über einen
    PowerShell-Hintergrundprozess, -EncodedCommand, UTF-8). V oder Klick
    aufs Symbol (oben rechts im Kamerabild) schaltet um. In Tests stumm
    (`show=False`).
  - Kalibrierung merken: `pc/kalibrierung.json` (Simulation:
    `kalibrierung_simulation.json`, beide gitignored). Laden → nur
    Referenzschuss (`fit_offset`, A bleibt). Taste K / `--neu-kalibrieren`.
  - `funnel.py` + Befehl `trichter`: Grafik `docs/bilder/trichterexperiment.png`,
    Ergebnisse in `docs/Korrekturrechnung.md` Abschnitt 6. Tests prüfen
    σ·√(2/(2−g)).
  - Streuungstest `--streuungstest N` (Phase SCATTER, feste Winkel, keine
    Korrektur, `streuung.json`, danach als Referenz verwendet, Streuung
    gesperrt).
  - `report.py` + Befehl `auswertung`: lernkurve/trefferbild/modell/streuung.png,
    zusammenfassung.txt.
  - matplotlib 3.11.2 (nur für `trichter` und `auswertung`, `--with`).
  - 133 Tests grün (mit matplotlib).
- **Nächste Schritte:** Montag 12.10.: Sketch hochladen, Trockentest, erste
  Schüsse, Streuungstest. Danach Extra: Spielmodus (501 mit echten Regeln).
  Danach: Streuung messen, min_gain überprüfen, Vergleich der
  Korrekturregeln als Grafik für die Arbeit (Simulation, noch nicht
  gebaut).

## 7. Hinweis für den Elektronik-Chat (Text, den der Nutzer weitergibt)

> Info vom Steuerungs-Chat (11.10.2026): Der Sketch «Dartmaschine_Homing.ino»
> liegt jetzt im Git-Repository Veymont/Dartwurfmaschine unter
> `Steuerung/arduino/Dartmaschine_Homing/Dartmaschine_Homing.ino` (Branch
> `claude/dartwurfmaschine-steuerung-ff77c6`, später `main`). Das ist ab jetzt
> die massgebende Fassung, die Kopie in Downloads ist veraltet. Ein
> Python-Programm steuert den Arduino jetzt über USB und liest seine
> Meldungen automatisch aus. Deshalb bitte nur nach Absprache ändern:
> Befehle, Baudrate, Zeilenende und die Texte der Meldungen. Mechanik-Werte
> darfst du anpassen, aber gib mir danach die ganze geänderte Datei.

## 8. Stand 11.10.2026 abends (Abbruch wegen Nutzungslimit)

- **Mit main abgeglichen** (Kamerateil jetzt in `Kamera/`, Modelle in
  `Kamera/modelle`, v8 Standard, Backend auto/DirectML, Feinanpassung aus).
  Host-Abgleich scheiterte («Committer identity unknown»), deshalb lokal
  `git merge origin/main`, ohne Konflikte.
- Start jetzt mit `Steuerung\steuerung.cmd <befehl>` (nutzt
  `uv run --project ..\Kamera --with pyserial==3.5 --with matplotlib==3.11.2`).
  `lokal.yaml` zeigt auf `C:/Users/mr_st/Dartwurfmaschine/Kamera/modelle`
  (Worktree hat keine Modelle). `camera.config: null` (Kamera-Standard).
- `camera.py`: Warnungen erst nach `session.add()` (Kamera verrutscht),
  `field_confidence`, `camera_shift_mm` (auch in `wuerfe.csv`), Taste C =
  Kamera umgestellt (`raster_watch.reset()`), Anzeige «KI rechnet auf».
- Ergebnisse für die Arbeit in `Steuerung/ergebnisse/` (im Repository) mit
  `INFO.md` (echt oder SIMULATION, Einstellungen, Commit, Befehl):
  `auswertung` und `trichter` schreiben dorthin, neuer Befehl `simulation`
  (ganze Sitzung automatisch, mit Bildschirmfoto). `provenance.py` schreibt
  `sitzung.json` pro Sitzung. `aussortiert/` ist gitignored.
- **Nach dem Nutzungslimit erledigt (11.10.2026, ca. 18:40):**
  - Letzte Code-Durchsicht. Zwei Fehler behoben: (1) Not-Stopp während «Kein
    Dart erkannt», danach Leertaste → startete direkt einen Schuss aus der
    Pause. Jetzt: Leertaste nach Not-Stopp = immer nur weitermachen, dazu
    zweite Sperre in `_start_shot`. (2) `--sim-arduino` (echte Kamera,
    simulierter Arduino) hätte unsinnig gelernt und `kalibrierung.json`
    überschrieben → schreibt jetzt in `kalibrierung_simulation.json`.
  - Doku auf `steuerung.cmd` umgestellt (`docs/Einrichtung.md` neu,
    `README.md` neu mit Dateiübersicht und Kamera-Kennzahlen v8),
    `ergebnisse/README.md`.
  - Ergebnisse neu erzeugt mit sauberem Commit `aba7c43`:
    `ergebnisse/trichterexperiment/` und `ergebnisse/2026-10-11_18-35-27_simulation/`
    (Seed 7, 30 Würfe, Streuungstest 8). Erste Version aussortiert.
    (Später ersetzt durch `2026-10-11_19-09-09_simulation`, siehe Abschnitt 9.)
  - 134 Tests grün (`.\steuerung.cmd tests`).
- **An den Kamera-Chat (über den Nutzer):** correction.py/arduino.py im
  Kamerateil werden nicht gebraucht; Bitte um CI-Job für `Steuerung/pc`;
  Liste der genutzten dartvision-Schnittstellen (siehe Chat 11.10.2026).
- **Nächste Schritte:** Montag 12.10.: Sketch hochladen, `verbinden`,
  Trockentest `maschine --ohne-kamera` (Feder entspannt), dann echte
  Sitzung mit `--streuungstest 10`, danach `auswertung`. Pan-Richtung
  (`machine.pan_sign`) nach dem ersten Probeschuss in `steuerung.yaml`
  eintragen (lernt das Programm aber auch selbst). Danach Extra:
  Spielmodus 501 mit echten Regeln, dann Zufallsstart.
- Merge nach `main`: noch nicht (Nutzer fragen, Tests grün).

## 9. Stand 11.10.2026 ca. 19:30: Fenster neu, Diagnose, Abgleich mit main

- **Rückmeldung des Nutzers:** Fenster «viel besser», aber Zeichnungen zu
  «kindlich», soll «sehr professionell und effektiv» sein; am Anfang lief der
  Titel aus dem Bildschirm; die Flugbahn ändert sich kaum → stattdessen ein
  zweites Bild: die **entzerrte Scheibe von vorne** mit Referenzpunkten, Dart
  und **Wahrscheinlichkeiten als Dezimalzahlen**, damit man sieht, woran es
  liegt, wenn etwas falsch ist. `auswertung` «nicht ganz geklappt zu starten»
  (lief, schrieb aber still in `ergebnisse/`).
- **Mit main abgeglichen** (Merge `e1a503e`, ohne Konflikte): CI-Job
  «Steuerung» (nur wenn `Steuerung/pc` existiert), `Kamera/aussortiert`
  (correction.py, arduino.py), Schnittstellen-Test
  `Kamera/tests/test_schnittstelle.py`.
- **Gebaut:**
  - `dashboard.py` neu: Farben als ruhige dunkle Palette (BG/PANEL/LINE/
    TEXT/MUTED/DIM, ACCENT blau, OK grün, WARN bernstein, DANGER rot), Schrift
    Segoe UI über **Pillow** (`Text` sammelt, `flush` zeichnet; ohne Pillow
    OpenCV-Schrift), `fit`/`wrap` kürzen bzw. umbrechen (nichts läuft über den
    Rand), `Layout` (Kopfzeile 64, Fusszeile 40, Seitenleiste 28 %, Massstab
    `unit` = Höhe/1080, mindestens 0.75), `card` (Hinweiskarte mit
    Farbbalken), `countdown` (Ring + Zahl + Warnung in einer Karte),
    `marker`/`crosshair`/`dashed_polyline` mit dunklem Rand (`HALO`), `tag`
    (Text auf dunklem Kästchen), `draw_diagnosis`, `ThrowStats.rows`.
    Entfernt: `draw_trajectory`, `banner`, `put`.
  - `camera.py`: `Diagnosis` + `_diagnosis_from` (warpPerspective mit
    `image_to_board`, je Referenzpunkt der sicherste Keypoint mit Status aus
    `homography.inliers/outliers`, bis 4 Spitzen, `rms_error` in mm,
    Feld-Wahrscheinlichkeiten). Fehler darin schalten nur die Ansicht ab.
    Vor dem ersten Wurf zeigt sie die letzte Scheibenerkennung, danach den
    letzten Wurf. Simulierte Kamera liefert eine passende Diagnose.
  - `station.py`: Zeichenteil neu (Kopfzeile mit `aim.phase_title()` /
    `phase_detail()`, Zustandspunkt, Lautsprecher; Seitenleiste: Diagnose,
    Letzter Wurf (`last_rows`/`last_notes`), Statistik, Maschine, Meldungen;
    Tasten unten als Tastenkappen `KEYS`). Meldungen mit echten Umlauten.
  - `machine.py`: schickt den Winkel des Zielschritts genau
    (`to_degrees(reachable_steps(...))`). Vorher rundete der Arduino den mit
    4 Stellen gesendeten Wert manchmal auf den Nachbarschritt → fälschlich
    «Sollwert nicht erreicht». Test `test_target_between_steps_is_reached`.
  - `cli.py`: `auswertung`, `simulation`, `trichter` öffnen den
    Ergebnisordner (`os.startfile`, `--nicht-oeffnen`). Nach einer **echten**
    `maschine`-Sitzung entsteht die Auswertung automatisch.
  - Pillow 12.3.0 in `steuerung.cmd` fest (kam schon mit matplotlib),
    dokumentiert in Einrichtung (Protokoll) und Quellen (MIT-CMU), dazu
    Segoe UI (Windows-Schrift, nur benutzt).
  - Getestet mit echten Kamerabildern (Sitzung 18-40-55, v8/DirectML): alle
    9 Referenzpunkte 0.94, Spitze 0.92, Raster passt.
  - Ergebnisse: neue Beispiel-Simulation
    `ergebnisse/2026-10-11_19-09-09_simulation/` (Commit `7fbd11d`, Seed 7);
    die alte (`18-35-27`, altes Fenster) und die Demo des Nutzers mit
    `--sim-arduino` (`18-40-55`) liegen in `Steuerung/aussortiert/`
    (gitignored, nichts gelöscht).
  - 140 Tests grün (`.\steuerung.cmd tests`).
- **An den Kamera-Chat (über den Nutzer):** Die Diagnose benutzt zusätzlich
  `Measurement.detection` (`.keypoints` mit `name/x/y/confidence`,
  `.tips(min_confidence)`), `geometry.REFERENCE_POINTS`,
  `HomographyResult.image_to_board/board_to_image/inliers/outliers/rms_error`,
  `config.rings` (`.boundaries()`, `.bull_outer`), `config.radius_mm`,
  `config.model.path/.template`. Bitte in die Schnittstellenliste und
  `test_schnittstelle.py` aufnehmen.
- **Nächste Schritte:** unverändert (Abschnitt 8): Montag Sketch hochladen,
  `verbinden`, Trockentest, Streuungstest, Zielen. Danach Extra Spielmodus.
  Merge nach `main` erst nach Rückfrage beim Nutzer.

## 10. Letzte Meldung des Kamera-Chats (11.10.2026 abends, Kamera-Chat abgeschlossen)

- **Mit main abgeglichen** (Merge `f71dd39`, ohne Konflikte). Neues
  Standardmodell **v9** (Schlusstest 40 von 40 Feldern richtig, Median
  1.2 mm, keine falschen Treffer auf leeren Scheiben), liegt in
  `Kamera/modelle/dartvision.onnx`, die Steuerung nutzt es automatisch.
- **Umgesetzt (Commit `371f063`):**
  - `Measurement.sharpness`: Ist das Bild unscharf (unter 150) oder kein
    Dart gefunden, wartet `measure_shot` 0.3 s und misst bis zu 2 Mal mit
    einem frischen Bild. Der beste Versuch gilt.
  - `known_tips`: Die Station merkt sich die Treffer seit der letzten leeren
    Scheibe (`darts_in_board`, geleert, wenn `dart_in_board()` False meldet)
    und gibt sie in mm an `measure_shot`; `camera.py` rechnet sie auf
    normiert (/170) um. Normalerweise zieht der Nutzer nach jedem Wurf, das
    ist die Absicherung, falls er es vergisst. Mit echten Bildern mit
    mehreren Darts noch nicht geprüft.
  - 145 Tests grün.
- **Erledigt (12.10.2026):** `Steuerung/docs/Projektdokumentation.md` angelegt,
  gleichwertig zu `Kamera/docs/Projektdokumentation.md` (Titel «Kontext für
  die Maturaarbeit: Steuerung der Dartwurfmaschine», KI-Hinweis oben,
  vibe-coding-Hinweis, Ziel, Hardware, Methode (Physik, Modell A2, B3+,
  Ridge-Vorgabe, Pan-Richtung, Ausreisser, Wächter), Chronologie, Entscheide
  mit Begründung, Fehler und Irrwege (siehe Abschnitte 6, 8, 9), Ergebnisse
  (Trichterexperiment, Simulation 19-09-09), Prüfbericht (Tests nach
  Datei: aiming 18, link 14, station 14, machine 11, protocol 10,
  full_simulation 5, sequence 5, sketch 5, funnel 4, camera_retry 4,
  diagnosis 3, cli 2), Abbildungen, Quellen im IEEE-Stil). Abbildungen schon
  abgelegt: `docs/bilder/diagnose_echtes_bild.png` (echtes Kamerabild der
  Sitzung 2026-10-11_18-40-55, Modell v8, entzerrt) und
  `docs/bilder/fenster_countdown_simulation.png` (Simulation).

## 11. Rückmeldung des Elektronik-Chats (13.10.2026)

- Riegel montiert, Servo am UBEC (6.17 V), Signal A0. Neuer Servohebel mit
  25 Zähnen (der erste mit rundem Loch rutschte auf der Welle durch),
  Riegelfeder durch Kugelschreiber-Feder ersetzt, Drehrichtung im CAD war
  falsch angenommen.
- **Sketch:** `SERVO_HALTEN` 125, `SERVO_AUSLOESEN` 150 (Notiz im Kopf).
  Auslösewinkel kann noch auf 155/160 steigen; dann nur diese Zeile ändern,
  der Simulator liest die Werte über `config.sketch_constant()` mit.
- `test_link.py` vergleicht mit `SERVO_HOLD`; neue Tests in
  `test_sketch.py`: Winkel aus dem Sketch, beide ≥ 90°, Hauptprogramm
  schickt nie `w`. 147 Tests grün.
- Durchsucht: keine weiteren festen Servowinkel. `w` nur in der
  Handkonsole (`konsole`, mit Rückfrage, `FIRING_COMMANDS`). Die Taste W im
  Fenster ist Tilt grob (Handbetrieb), nicht der Servo. Der Kopfkommentar
  des Sketches nennt als Beispiel noch `w 90` (Grenze zur Wand); nicht
  geändert, weil «sonst nichts ändern».
- **Offen, nur nach Rückfrage beim Nutzer:** `konsole` lehnt `w` unter 90
  ab (Vorschlag des Elektronik-Chats).

## 12. Aufstellung zuhause und Sperre für `w` (13.10.2026)

- **Aufstellung zuhause (dauerhaft):** Basis-Unterseite 1473 mm über Boden,
  Dartspitze beim Bull-Winkel ca. 1.69 m → Bull nur 0.04 m über dem
  Abschuss. `steuerung.yaml`: `bull_height_above_launch_m: 0.040` (Default
  in `config.py` ebenso), `distance_m` 2.37 «angenommen, nachmessen».
  physics.py bestätigt die Rechnung des Elektronik-Chats: **7.70° über
  waagrecht bei 10 m/s → Tilt 9.90° ab Klick**, 40.8 mm/° Tilt. Test
  `test_start_values_for_the_setup_at_home`. Doku nachgeführt (Abschnitte
  2, 3, 4 hier, Korrekturrechnung, Projektdokumentation). Simulationen in
  `ergebnisse/` vom 11.10. bleiben mit 0.23 m (Geschichte).
- **Abschusshöhe abhängig von Tilt (3.4 mm/°): nicht umgesetzt**, Claude
  stimmt dem Elektronik-Chat zu: linear im Tilt, misst das Modell mit den
  Probeschüssen ohnehin.
- **`w` in der Konsole:** Der Nutzer hat bestätigt (selbst ausprobiert),
  dass unter ca. 90° der Hebel gegen die Wand drückt, «bitte nicht w 90».
  `cli.servo_command_problem`: nur 100–180 erlaubt, sonst nicht geschickt.
  Beispiel im Sketch-Kopf `w 90` → `w 125` (nur Kommentar).
- **Wunsch des Nutzers:** Er will die Arduino-IDE nicht mehr selbst
  benutzen, sondern am Ende gezeigt und erklärt bekommen, wie er das ganze
  System bedient. Offen: Der Sketch mit 125/150 muss einmal hochgeladen
  werden (Vorschlag: Befehl `steuerung.cmd hochladen` mit arduino-cli,
  nur nach OK).
- 161 Tests grün.

## 13. Befehl `hochladen` und Reichweite (13.10.2026)

- `steuerung.cmd hochladen`: kompiliert den Sketch aus dem Repository mit dem
  arduino-cli 1.5.1 der Arduino-IDE (`dartcontrol/upload.py`, keine neue
  Installation; Board-Paket, AccelStepper und Servo der IDE; Servo liegt in
  `%LOCALAPPDATA%/Arduino15/libraries`, deshalb
  `ARDUINO_DIRECTORIES_BUILTIN_LIBRARIES`), fragt «Netzteil aus, Feder
  entspannt?» (nur «ja» lädt hoch), lädt auf den gefundenen Port, prüft
  danach mit `s`, Protokoll in `sitzungen/<Datum>_hochladen/`.
  `--nur-pruefen` kompiliert nur (getestet: 59 kB, 22 %). Der Nutzer will
  die Arduino-IDE nicht mehr selbst benutzen. 164 Tests grün.
- **Reichweite mit Aufstellung zuhause (physics.py, 9–11 m/s):** Tilt für
  die ganze Scheibe (−170 … +170 mm) 4.6° … 15.7° ab Klick, Grenzen
  0.7 … 27°: passt, unten mindestens ca. 4° Reserve. Pan für ±170 mm
  1.4° … 9.6°, Grenzen 1 … 12°: passt, **links nur 0.4° Reserve** (≈ 17 mm),
  falls die Mitte wirklich bei 5.5° liegt (CAD-Schätzung). Startwinkel ändert
  sich bei 1 cm Höhenfehler um ca. 0.25°, bei 5 cm Abstandsfehler um ca.
  0.13° (lernt die Maschine ohnehin).

## 14. Schuss 1, Zeitlupe, Basis auf 82.3 cm (13.10.2026)

- **Schuss 1** (Basis 1473 mm, Tilt 9.9° ab Klick): Dart ca. 60 cm über dem
  Bull an die Wand. **Zeitlupe** (`ergebnisse/2026-10-13_abschuss_zeitlupe/`):
  Rohr kippt beim Abschuss um ca. 6° (im Bild) nach oben, solange der Dart
  noch drin ist, dann gedämpfte Schwingung ca. 8/s. Ursache: Rückstoss der
  Feder greift über der Tilt-Achse an; Spiel/Elastizität im Mutterblock
  (gedrucktes Gewinde, kann nicht geändert werden, Block verklebt) und
  Langloch. Tisch/Ständer bewegen sich nicht.
- **Nutzer:** kein Gummizug (würde Pan links/rechts beeinflussen), dafür
  ca. 90 g Gewicht (Schokoladentafel) vorne. **Basis-Unterkante jetzt
  0.823 m.**
- **Neu `machine.tilt_kick_degrees`** (`physics.bull_guess(kick_degrees)`):
  Startwinkel = physikalischer Abflugwinkel − Ruck. Aus Schuss 1 bei 10 m/s:
  Ruck 13.3° (enthält auch Fehler in v und «waagrecht»). Bull jetzt 0.641 m
  über der Dartspitze (0.823 + 0.1906 + 3.4 mm/° × ca. 22°). Ergebnis:
  **Tilt ≈ 10.96° ab Klick fürs Bull**, ganze Scheibe 7.3–14.5°, und zwar
  fast unabhängig von der angenommenen Geschwindigkeit (9–17 m/s geben alle
  10.95–10.98°), weil Schuss 1 bei fast gleichem Winkel war.
  `start_uncertainty_mm` 60 → 150. Anzeige «Abschuss … über waagrecht»
  rechnet den Ruck mit. 165 Tests grün.
- Unsicher: «ca. 60 cm» ist geschätzt (±10 cm → ±2.5°), das Gewicht kann den
  Ruck verkleinern (dann landet Schuss 2 tiefer). Die Probeschüsse lernen es.

## 15. Schuss 2 und «stromlos nach dem Schuss» (13.10.2026)

- **Schuss 2** (Basis 0.823 m, Ruck 13.3°, Tilt ca. 11° ab Klick): Einfach
  20, 77 mm über dem Bull, 6 mm rechts. Rechnung stimmt auf ca. 8 cm, ab
  jetzt lernt das Modell. Zweites Video von hinten durch die Leiter, Winkel
  nicht messbar (für Vergleich von der Seite filmen).
- **Wunsch des Nutzers, umgesetzt:** nach der Messung (Ansage) Motoren
  stromlos (`Machine.power_off`, Job «power», `link.power`, Sketch `off`).
  Station `unpowered`: kein Zielen, Leertaste gesperrt, Status «Stromlos ·
  laden, dann Enter». **Enter** (`KEY_ENTER` 13) = `_power_on`: `home`-Job
  schickt zuerst `on`, dann `home` (beide Achsen), danach zielt die Station.
  «Kein Dart erkannt» ebenso (Enter = gleiche Einstellung, M = messen).
  Wächter wird dabei nicht gebraucht (Referenzfahrt jedes Mal).
  `fire.motors_off_after_shot: true` (false = altes Verhalten). Taste R
  abgelehnt (Verwechslung mit Arduino-Befehl r), Nutzer einverstanden. Nutzer
  wollte ausdrücklich **beide** Achsen neu referenzieren; Tilt-Referenzfahrt
  schnell 1500 → 1800 Schritte/s (Sketch, muss hochgeladen werden; Simulator
  liest REF-Werte aus dem Sketch). `link.last_positions` nach «Motoren
  stromlos» auf nicht referenziert. 168 Tests grün.

## 16. Pan verliert Schritte (13.10.2026 abends)

- Sitzung 2026-10-13_17-48-03: Nutzer meldet «schiesst immer etwas weiter
  links», nach der Referenzfahrt «steht Pan nicht in der Mitte». Protokoll:
  vor Wurf 1, 2, 5 hat der Nutzer Pan mit A/D/Pfeilen nachgestellt (bis
  11.92°). Wurf 5 bei Pan 11.92° traf nur +57 mm (erwartet ca. +250 mm),
  Wurf 4 bei 7.88° traf +6 mm (Wurf 1 bei 7.20°: +32 mm) → Pan dreht weniger
  als gemeldet: Schrittverlust beim Anfahren (seit 90 g vorne mehr Trägheit)
  oder Plattform rutscht auf der Welle. Kalibrierung dadurch verfälscht
  (A = [[35, 4.5], [−2.5, 46.5]], Streuung 49.5 mm).
- Sketch: `PAN_MAX_SPEED` 400 → 200, `PAN_BESCHL` 500 → 200 (Simulator liest
  Fahrwerte aus dem Sketch). Danach neu kalibrieren (K). Nutzer soll mit
  Zeiger/Marke prüfen, ob `pa 5.5` immer an dieselbe Stelle zurückkehrt, und
  die Madenschraube der Plattform prüfen.
- **Pan-Mitte:** Nutzer findet die Mitte jetzt bei ca. 11.9° (rechte Grenze!),
  um 16:30 traf 5.4° noch die Mitte → die ganze Maschine hat sich auf der
  Leiter um ca. 6.5° verdreht (beim Laden). `pan_center_degrees` 5.5 → 6.5
  (Mitte des Bereichs 1–12); der Nutzer stellt die Maschine so auf, dass sie
  bei Pan 6.5 aufs Bull zeigt, und klemmt die Basis fest. Auswertung nach
  `maschine` nur noch, wenn mindestens ein Wurf da ist.
- **Korrektur (Nutzer):** Die Basis ist fest. Die echte Pan-Mitte ist **12.0°**
  (Rohr parallel zur Basis und rechtwinklig zur Scheibe); das CAD (5.5°) war
  falsch, die alte Obergrenze 12° deshalb zu knapp. Neu: `PAN_MAX_GRAD` 18,
  `PAN_START_GRAD` 12, `PAN_REF_MAXWEG` 25 (Sketch, hochladen nötig),
  `steuerung.yaml` Pan max 18 / start 12 / `pan_center_degrees` 12. Scheibe
  braucht ca. 7.9–16.1°. Rundung der Grenzen mit Toleranz (`ROUND_EPS`), weil
  18 × 4.4444444 in Python 79.9999 und auf dem Arduino 80.000005 ergibt.
  169 Tests grün.
- **Pan-Spiel (Software, ohne Druck):** `axes.pan.approach_from_below_degrees: 0.7`:
  Liegt ein Pan-Ziel links der jetzigen Stellung, fährt `Machine` zuerst
  0.7° weiter nach links und dann von unten aufs Ziel (wie die
  Referenzfahrt). Test `test_pan_targets_are_always_approached_from_below`.
  Offen: feinere Pan-Schritte über die Mikroschritt-Jumper (TMC2209
  standalone: MS2/MS1 = 00 → 1/8, 11 → 1/16, 01 → 1/32; auf dem CNC Shield
  M0 = MS1, M1 = MS2, M2 nicht stecken). Nach dem Umstecken Sketch (eigene
  Pan-Mikroschritte, Pan-Geschwindigkeiten skalieren) und `steuerung.yaml`
  (steps_per_degree) anpassen. 170 Tests grün.

## 17. Stand 13.10.2026 abends (Nutzer macht Pause)

- **Hauptbefund:** Die Pan-Plattform sitzt **lose auf der Motorwelle** (es
  gibt keine Madenschraube). Sitzung 18:33: Pan 6.3–12.8° → Treffer nur
  x +32…+84 mm. Darum war Pan nie wiederholbar. Lösung (Nutzer, später):
  seitliche Schraube auf die flache Seite der Welle oder kleben. Danach Pan-
  Mitte neu messen (`pa …`), `pan_center_degrees`/Bereich anpassen, optional
  Jumper 1/16, neu kalibrieren, Streuungstest.
- Echte Daten bisher (10 Treffer): Höhe 52.5 mm pro Grad Tilt, Bull bei Tilt
  ≈ 9.9° ab Klick, Rest-Streuung ca. 45 mm. Kalibrierungen 17:48 und 18:33
  aussortiert (`aussortiert/kalibrierung_*`).
- Projektdokumentation erweitert (6.4 echte Ergebnisse, Fehler, Abschnitt 11
  offene Punkte), `docs/KI-Einstieg.md` mit Prompt für andere KIs, README.

## 18. Wellenflansch, Aufstellung getrennt, Abfrage beim Start (15.11.2026)

- **Mechanik:** Pan-Plattform mit Wellenflansch fest auf der Motorwelle
  (vorher lose), Plattform dadurch 11.6 mm höher. Alle Kalibrierungen und
  Ergebnisse von vorher gelten nicht für die neue Mechanik. Pan-Mitte bleibt
  vorerst 12.0° (Nutzer misst nach).
- **Neu gemessen (±5 mm):** Boden bis Unterseite Basis 820 mm; Oberseite
  Bodenplatte bis Dartspitze 215 mm bei Tilt 11° ab Klick (Schlitten vorne,
  Dart aufgelegt) + 10 mm Bodenplatte (CAD) = 225 mm; Bull 1730 mm; Abstand
  2.37 m weiterhin angenommen.
- **steuerung.yaml:** `machine.mechanics_since: "2026-11-15"`,
  `machine.tip_height_above_base_m: 0.225`,
  `machine.tip_height_reference_tilt_degrees: 11.0`,
  `machine.tip_rise_m_per_degree: 0.0034`; neuer Abschnitt `setup:`
  (`base_height_m` 0.820, `distance_m` 2.37, `bull_height_m` 1.730).
  `bull_height_above_launch_m` und `machine.distance_m` entfernt.
- **Code:** `config.Setup`, `config.apply_setup` (rechnet `aiming.bull_height_m`
  = Bull über der Spitze bei Tilt 11° = 0.685 m, und `aiming.distance_m`),
  `AimSettings.bull_above_tip(tilt)`. `physics.bull_guess(...,
  tip_rise_m_per_degree, reference_tilt_degrees)` passt die Spitzenhöhe dem
  Tilt an (Fixpunkt-Iteration): **Tilt fürs Bull jetzt ≈ 11.92° ab Klick**
  (ohne Anpassung 11.99°, vorher 10.99° mit 0.641 m).
- **Abfrage beim Start** (`setup_prompt.py`): nur `maschine` an der echten
  Maschine (nicht `--simulation`/`--sim-arduino`, nicht mit `--standardmasse`,
  nicht ohne Terminal → Standard mit Hinweis). s/standard/standart/std/Enter
  = Standard, e/eigene/n/nein = einzeln (cm, Komma/Punkt, mm/cm/m), Bereiche
  30–200 / 100–400 / 100–250 cm, sonst nochmals fragen. Zusammenfassung mit
  Bull über der Spitze. `sitzung.json` und `INFO.md` enthalten die
  Aufstellung (`aufstellung`, mit Quelle Standard/eingegeben).
- **Kalibrierung:** speichert `mechanik` und `aufstellung`. Beim Start:
  andere/fehlende Mechanik → Datei nach `Steuerung/aussortiert/
  <name>_alte_mechanik_<Zeit>.json`, neu kalibrieren
  (`setup_prompt.retire_old_calibration`). Aufstellung > 1 cm anders →
  Warnung im Terminal und im Fenster, Empfehlung K / `--neu-kalibrieren`.
- Sketch unverändert. 203 Tests grün.
- **Hinweis für später:** Die 10 echten Würfe vom 13.10. (alte Mechanik)
  ergaben das Bull bei Tilt ≈ 9.9° statt der damals gerechneten 11.0°. Falls
  der erste Schuss jetzt wieder deutlich zu hoch landet, den Ruck
  (`tilt_kick_degrees`) entsprechend erhöhen; die Probeschüsse lernen es aber
  ohnehin.

## 19. Tilt-Kupplung rutscht, Messungen unterbrochen (27.11.2026)

- **Mechanik seit 27.11.:** neue gedruckte Gleitbahn unter dem Tilt-Motor
  (Mechanik-Chat). Der Mechanik-Chat hat einen Plan gemacht: Pan-Mitte,
  Tilt waagrecht, Abstand und Geschwindigkeit messen, dann neu kalibrieren
  und die Experimente für die Arbeit.
- **Vor der ersten Messung abgebrochen:** Der Tilt-Motor drehte durch. Die
  Madenschraube der Kupplung hatte sich trotz Schraubenkleber gelöst, **zum
  3. Mal**. Der Nutzer hat den Motor mühsam ausgebaut. Eine neue Kupplung
  kommt nicht in Frage: Die Ursache ist die Befestigung, und dahinter ist
  alles mit allem verbunden. Ich habe einen Prompt an den Mechanik-Chat
  geschrieben: Er soll eine Lösung finden, die den Motor so stark wie möglich
  in der Kupplung sichert.
- **Lasten auf die Kupplung, aus Sicht der Steuerung:**
  - Höchstens das Motormoment: ca. 0.9 A statt 1.7 A Nennstrom.
  - Nach jedem Schuss eine Referenzfahrt ohne Anfahrrampe (`runSpeed`): 1800 bzw. 300 Mikroschritte/s, 3 Richtungswechsel.
  - Normale Fahrten mit Rampe: 1400/s und 1400/s².
  - Der Schussstoss geht vermutlich über Hebel, Langloch und Mutterblock axial in die Gewindestange und damit in die Kupplung.
  - Bis zum Ende der Arbeit noch ca. 100 Schüsse.
- **Prüfen nach der Reparatur:** In der Konsole `home`, dann einige
  `ta`-Fahrten, dann wieder `home`. Der Sketch meldet dabei «Tilt: Abweichung
  beim Klick: … Schritte». Nach `off` meldet er das nicht, weil die Referenz
  dann als verloren gilt, obwohl Tilt selbsthemmend ist.
- **Idee, nicht umgesetzt:** Bei Tilt den Schrittzähler über `off` hinaus
  behalten und die Abweichung nach jedem Schuss melden. Das wäre ein
  Rutsch-Wächter, der eine rutschende Kupplung sofort zeigt.
- **Was wartet:** Die Messungen aus dem Plan und die Kalibrierung warten auf
  die Reparatur. Die Kalibrierung vom 15.11. ist aussortiert (Führung
  gerissen). Wenn die Messwerte eingetragen werden, `mechanics_since` auf das
  Datum der Reparatur setzen.

## 20. Grenzen neu, Referenzfahrt begrenzt, Höhe prüfen, Dart (29.11.2026)

- **Grenzen** nach dem Neuzusammenbau vom Nutzer geprüft: Pan bleibt 1–18°.
  Tilt geht mechanisch nur noch bis ca. 12° → `TILT_MAX_GRAD` / `tilt.max_degrees`
  27 → **11.0** (1° Abstand, Wunsch des Nutzers: nicht ausreizen).
- **Referenzfahrt ohne Klick** (Wunsch des Nutzers): Lage bekannt (nach einer
  früheren Referenzfahrt, auch nach `off`) → Klick nur bis
  `PAN_REF_UEBERLAUF` 2° / `TILT_REF_UEBERLAUF` 1° über die erwartete Stelle
  hinaus suchen, sonst Fehler «kein Klick an der erwarteten Stelle», Lage
  gilt als unbekannt, nächstes `home` mit vollem Weg. Voller Weg = obere
  Grenze + 2°: `PAN_REF_MAXWEG` 25 → 20, `TILT_REF_MAXWEG` 25 → 13.
  Simulator bildet es nach. **Sketch muss hochgeladen werden** (am PC,
  `.\steuerung.cmd hochladen`; auf dem Schul-Laptop gibt es keine Arduino-IDE).
- **Höhe prüfen beim Start** (`setup_prompt.height_problem`,
  `good_base_heights`, Wunsch des Nutzers): Braucht der obere/untere
  Probeschuss laut Physik mehr als `max − 0.5°` bzw. weniger als
  `min + 0.5°` Tilt → «ACHTUNG: … zu tief/zu hoch», passender Bereich der
  Basis (jetzt ca. 99–121 cm) und Frage «Bist du sicher …? [j]/[n]» (n =
  Werte neu eingeben). Ohne Terminal nur die Warnung.
- **Standard-Aufstellung** `setup.base_height_m` 0.820 → **1.100** (Vorschlag in
  der Mitte des Bereichs, weil Tilt nur noch bis 11° geht; Bull dann 0.405 m
  über der Spitze, Tilt fürs Bull ca. 5.9°). Beim Start messen und eingeben.
  `distance_m` 2.37 gilt als gemessen (Nutzer).
- **Dart (Nutzer, 29.11.2026):** Konstruktion und Rechnungen gelten für den
  **21-g-Referenzdart**. Die Würfe vom 13.10.2026 (auch Schuss 1, aus dem der
  Ruck 13.3° stammt) und die eigenen Kamerabilder entstanden mit einem
  **11-g-Softdart**. Ab jetzt wird nur noch mit dem 21-g-Dart geschossen.
  `launch_speed_m_s` 10.0 und `tilt_kick_degrees` 13.3 bleiben (Probeschüsse
  lernen den Rest). Das Gewicht vorne war 90 g und ist entfernt.
- 199 Tests grün.

## 21. Erster Schuss mit dem Referenzdart (29.11.2026, abends)

- Nutzer: Basis 0.820 m, `pa 12`, `ta 12` (alter Sketch), Referenzdart (21 g):
  Treffer **31 cm zu hoch, 7.5 cm rechts**. Zeitlupe ausgewertet:
  `ergebnisse/2026-11-29_erster_schuss_referenzdart/` (Flugzeit 0.30 s bei
  angenommenen 240 Bildern/s → ca. 9.3 m/s, Abflug ca. 31°, Ruck ca. 21°,
  Führung kippt im Bild ca. 7°).
- `steuerung.yaml`: `launch_speed_m_s` 10.0 → **9.3**, `tilt_kick_degrees`
  13.3 → **21.2**, `pan_center_degrees` 12.0 → **10.2** (Pan + = rechts, aus den
  Würfen vom 13.10.); `setup.base_height_m` 1.100 → wieder **0.820** (passt
  jetzt: Bull bei Tilt ca. 5.7°, Scheibe ca. 2–9°, passender Bereich der Basis
  laut Höhenprüfung ca. 0.69–0.93 m). Die Physik gibt damit genau diesen Schuss
  wieder (Test `test_start_values_reproduce_the_first_shot_with_the_reference_dart`).
- 200 Tests grün. Sketch (Tilt-Grenze 11°) muss noch hochgeladen werden.

## 22. Sketch hochgeladen, Kalibrierung begonnen, Riegelhalter gebrochen (29.11.2026, spät)

- **PC:** Steuerung läuft im Worktree
  `C:\Users\mr_st\Dartwurfmaschine\.claude\worktrees\dartwurfmaschine-steuerung-ff77c6`
  (Branch `claude/dartwurfmaschine-steuerung-ff77c6`, jetzt gleich wie `main`,
  Commit 18b7c29). Startdateien im Repo-Ordner auf dem PC (nicht im
  Repository): `_START_hochladen_und_schussprogramm.cmd` (git pull, hochladen,
  Schussprogramm) und `_START_nur_schussprogramm.cmd`.
- **Hochladen:** erster Versuch «No DFU capable USB device» (UNO R4), zweiter
  Versuch ohne Änderung erfolgreich. Neuer Sketch läuft (Tilt-Grenze 11°,
  begrenzte Referenzfahrt).
- **Sitzung** `ergebnisse/2026-11-29_22-56-19_maschine/` (Details in INFO.md):
  Referenzschuss 4 cm vom Bull (+13 / +38 mm), also passen die Startwerte aus
  der Zeitlupe. Probeschuss 1 (Ziel +80 / 0) 11 cm daneben (+26 / −96 mm).
  Modell gelernt: seitlich 25.6, Höhe 59.9 mm/Grad.
- **Mechanik (Nutzer):** Riegelhalter beim Probeschuss 1 gebrochen, in der Mitte
  beim Servo zwischen den oberen und unteren Schrauben. Die Schrauben zwischen
  Wellenflansch und Pan-Plattform lösen sich immer wieder. Der Nutzer kann die
  Kalibrierung und die weiteren Versuche (Streuungstest, Felder) vor der Abgabe
  nicht mehr machen. Ergebnis für die Arbeit: Die Steuerung passte das Modell
  nach den zwei Würfen an; die Mechanik begrenzt.
- Kamera-KI erkannte beide Würfe mit dem 21-g-Referenzdart.

## 23. Servo neu montiert, neue Servowinkel (30.11.2026)

- **Mechanik (Nutzer):** Riegelhalter neu gedruckt, Servo neu montiert. Winkel
  in der Konsole mit `w` neu gesucht: **halten 35°, auslösen 65°** (vorher
  125° / 150°). Zum Auslösen weiterhin nach oben (höherer Winkel).
- **Sketch:** `SERVO_HALTEN` 125 → 35, `SERVO_AUSLOESEN` 150 → 65.
  **Muss neu hochgeladen werden.**
- **Konsole (`cli.py`):** `w` erlaubt jetzt **30–120°** (vorher 100–180°;
  Vorgabe Nutzer).
- Simulator liest die Winkel weiterhin aus dem Sketch; Tests angepasst
  (`test_cli.py`, `test_sketch.py`).

## 24. Mechanik ausgerissen (30.11.2026)

- **Mechanik (Nutzer):** Mit dem neuen Riegelhalter (Abschnitt 23) weiter
  geschossen. Bei einem Schuss riss die Halterung der Basis aus der
  Grundplatte; nach einer Notreparatur riss beim nächsten Schuss die
  Pan-Plattform heraus, unten blieben nur Flansch und Muttern. Der
  Querbalken der Pan-Plattform war zu dünn, über ihn lief die ganze Kraft.
- Keine neuen Messdaten. Software unverändert.
