# Arduino-Programm (Sketch)

`Dartmaschine_Homing/Dartmaschine_Homing.ino` ist das Programm auf dem Arduino
UNO R4 Minima. Es fährt die beiden Schrittmotoren (Pan und Tilt), macht die
Referenzfahrt an den Endschaltern und bewegt den Servo-Riegel. Befehle bekommt
es als Textzeilen über USB (115200 Baud), entweder von mir im seriellen
Monitor oder vom Programm auf dem PC (`Steuerung/pc`).

- **Herkunft:** Der Sketch stammt aus meiner Arbeit an der Elektronik (Stand
  8.10.2026). Am 11.10.2026 habe ich ihn unverändert ins Repository
  übernommen. Das ist jetzt die massgebende Fassung. Die alte
  Kopie in meinem Download-Ordner bleibt liegen, wird aber nicht mehr
  verwendet.
- **Hochladen (einfach, seit 13.10.2026):** Netzteil aus, Feder entspannt, dann im
  Ordner `Steuerung` `.\steuerung.cmd hochladen`. Das kompiliert diese Datei mit dem
  arduino-cli der Arduino-IDE und lädt sie hoch; die IDE muss dafür nicht offen sein
  (den seriellen Monitor schliessen). `--nur-pruefen` kompiliert nur.
- **Hochladen von Hand:** Arduino IDE 2.3.10 öffnen, `Datei → Öffnen …` und diese
  `.ino`-Datei wählen. Board «Arduino UNO R4 Minima» und den richtigen Port
  wählen, dann auf den Pfeil (Hochladen) klicken. Bibliotheken: AccelStepper
  1.64.0 und Servo.
- **Wichtig bei Änderungen:** Das PC-Programm liest die Meldungen des Sketches
  maschinell aus (z. B. `Pan: steht bei 5.40 Grad (24 Schritte) ...`). Werden
  Texte, Befehle, Mikroschritte, Grenzen oder die Startposition geändert, muss
  auch die PC-Seite angepasst werden (`Steuerung/pc/steuerung.yaml`,
  `dartcontrol/protocol.py`). Ein automatischer Test (`tests/test_sketch.py`)
  merkt, wenn die beiden nicht mehr zusammenpassen.
- **Änderungen:**
  - 11.10.2026: unverändert übernommen.
  - 11.10.2026 (für den Schrittverlust-Wächter): War eine Achse vor der
    Referenzfahrt schon referenziert, meldet der Sketch beim Klick des
    Endschalters, wie weit sein Zähler danebenlag, z. B.
    `Pan: Abweichung beim Klick: 3 Schritte (0.68 Grad)`. 0 heisst: keine
    Schritte verloren. Sonst ist nichts geändert. **Muss neu hochgeladen
    werden.**
  - 13.10.2026 (Steuerung): Pan langsamer und sanfter (`PAN_MAX_SPEED`
    400 → 200, `PAN_BESCHL` 500 → 200), weil Pan mit 100 g Gewicht vorne beim
    Anfahren Schritte verloren hat. **Muss neu hochgeladen werden.**
  - 13.10.2026 (Steuerung): Tilt-Referenzfahrt etwas schneller
    (`TILT_REF_SCHNELL` 1500 → 1800, ca. 2° pro Sekunde), weil die Maschine
    jetzt nach jedem Schuss stromlos wird und vor dem nächsten Schuss neu
    referenziert. **Muss neu hochgeladen werden.**
  - 13.10.2026 (Elektronik): Servowinkel neu gemessen mit dem Servohebel mit
    25 Zähnen: `SERVO_HALTEN` 90 → **125**, `SERVO_AUSLOESEN` 63 → **150**.
    Der Servo zieht zum Auslösen nach oben; unter ca. 90° drückt der Hebel
    gegen die Wand. Befehle, Baudrate, Meldungstexte und `delay(400)` sind
    unverändert. Der Simulator der Steuerung liest die beiden Winkel direkt
    aus dem Sketch. **Muss neu hochgeladen werden.**
  - 30.11.2026 (Nutzer): Servo nach dem Neudruck des Riegelhalters neu
    montiert, Winkel neu gemessen: `SERVO_HALTEN` 125 → **35**,
    `SERVO_AUSLOESEN` 150 → **65**. Zum Auslösen weiterhin nach oben.
    **Muss neu hochgeladen werden.**
- **Sicherheit:** Beim Hochladen oder Neustart ist der Servo kurz ohne Signal.
  Dann darf die Feder nicht gespannt sein. Der Minus-Pol des UBEC (Servo-
  Strom) muss mit GND des Arduino verbunden sein.
