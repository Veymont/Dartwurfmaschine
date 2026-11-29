# Einrichtung der Steuerung

## Was es braucht

- Die Python-Umgebung des Kamerateils im Ordner `Kamera` (Einrichtung siehe
  [Kamera/docs/Einrichtung.md](../../Kamera/docs/Einrichtung.md)). Die
  Steuerung benutzt sie mit, weil sie die Kamera-KI aufruft.
- Dazu **pyserial 3.5** (Verbindung zum Arduino), **matplotlib 3.11.2**
  (Grafiken) und **Pillow 12.3.0** (saubere Schrift im Fenster). Das lädt uv
  beim ersten Start selbst und legt es in seinen Zwischenspeicher. Am
  Kamerateil ändert sich dadurch nichts.
- Arduino per USB am PC. **Der serielle Monitor der Arduino IDE muss
  geschlossen sein**, denn immer nur ein Programm kann den COM-Port benutzen.

## Starten

Alle Befehle starte ich in PowerShell im Ordner `Steuerung` mit der Datei
`steuerung.cmd`:

```powershell
cd C:\Users\mr_st\Dartwurfmaschine\.claude\worktrees\dartwurfmaschine-steuerung-ff77c6\Steuerung
.\steuerung.cmd maschine
```

Hinter `steuerung.cmd` steht dieser lange Befehl (falls ich ihn einmal von
Hand brauche, im Ordner `Steuerung\pc`):

```powershell
uv run --project ..\..\Kamera --with pyserial==3.5 --with matplotlib==3.11.2 --with pillow==12.3.0 python -m dartcontrol maschine
```

| Befehl | Was er macht |
|---|---|
| `.\steuerung.cmd maschine` | das Steuerungsfenster: zielt selbst, löst nach Countdown aus, misst, lernt |
| `.\steuerung.cmd maschine --streuungstest 10` | zuerst 10 Würfe mit gleicher Einstellung (misst die Streuung) |
| `.\steuerung.cmd maschine --ohne-kamera` | nur die Maschine, keine Messung (Trockentest) |
| `.\steuerung.cmd maschine --simulation` | alles simuliert, ohne Maschine und ohne Webcam |
| `.\steuerung.cmd hochladen` | den Sketch aus dem Repository auf den Arduino laden, ohne Arduino-IDE (fragt vorher: Netzteil aus, Feder entspannt) |
| `.\steuerung.cmd hochladen --nur-pruefen` | nur kompilieren, prüft den Sketch, lädt nichts hoch |
| `.\steuerung.cmd verbinden` | Status des Arduino abfragen, **fährt nichts** |
| `.\steuerung.cmd konsole` | Befehle von Hand schicken wie im seriellen Monitor |
| `.\steuerung.cmd ports` | alle COM-Ports anzeigen, der Arduino ist markiert |
| `.\steuerung.cmd auswertung` | Grafiken und Kennzahlen der neuesten Sitzung nach `ergebnisse\`, öffnet danach den Ordner |
| `.\steuerung.cmd simulation` | eine ganze Sitzung automatisch simulieren, mit Auswertung |
| `.\steuerung.cmd trichter --wandern 1.5` | Trichterexperiment (Korrekturregeln im Vergleich) |
| `.\steuerung.cmd tests` | alle automatischen Tests |

Weitere Optionen: `--port COM5` (COM-Port von Hand), `--neu-kalibrieren`
(gespeicherte Kalibrierung nicht verwenden), `--standardmasse` (Aufstellung
beim Start nicht abfragen, Standardmasse verwenden), `--sim-arduino` (Arduino
simuliert, Webcam echt), `--seed 1` (Simulation wiederholbar),
`--nicht-oeffnen` (bei `auswertung`, `simulation` und `trichter`: den
Ergebnisordner nicht im Explorer öffnen).

In der `konsole` tippe ich Befehle wie `s`, `home` oder `pa 5.5`. Bei `r` und
`w` fragt das Programm vorher nach, weil diese Befehle den Riegel bewegen.
`w` mit einem Winkel unter 100 oder über 180 schickt es gar nicht: Unter ca.
90° drückt der Servohebel gegen die Wand (halten 125°, auslösen 150°).
`q` beendet die Konsole, Strg+C schickt den Not-Stopp `x`.

## Aufstellung beim Start

Bevor das Fenster aufgeht, fragt `.\steuerung.cmd maschine` im Terminal, ob
die Standardmasse der Aufstellung gelten (seit 15.11.2026):

```text
Aufstellung – gelten die Standardmasse?
  Boden bis Unterseite Basis:    82,0 cm
  Dartspitze bis Scheibe:       237,0 cm (waagrecht, Schlitten vorne)
  Bullmitte über Boden:         173,0 cm
[s] Standard   [e] eigene Werte eingeben:
```

- **Enter** oder `s` (auch «standard», «std») = Standardmasse.
- `e` (auch «n», «nein», «eigene») = jeden Wert einzeln eingeben. In
  Klammern steht der Standard, Enter übernimmt ihn. Eingabe in cm mit Komma
  oder Punkt (`82,5`), oder mit Einheit (`820 mm`, `0.82 m`). Zu jedem Wert
  steht, wie man ihn misst. Unplausible oder unverständliche Eingaben fragt
  das Programm nochmals ab.
- Am Schluss zeigt es, wie hoch das Bull über der Dartspitze liegt. Daraus
  rechnet die Physik den Startwinkel.
- Die Werte gelten nur für diese Sitzung und stehen in `sitzung.json` und
  in der `INFO.md` der Auswertung. Die Standardmasse selbst stehen in
  `pc\steuerung.yaml` unter `setup:` und ändern sich durch die Eingabe nicht.
- Keine Abfrage bei `--simulation` und `--sim-arduino`, mit `--standardmasse`
  und wenn kein Terminal da ist; dann gelten die Standardmasse.
- Weicht die Aufstellung um mehr als ca. 1 cm von der Aufstellung der
  gespeicherten Kalibrierung ab, warnt das Programm und empfiehlt, neu zu
  kalibrieren (Taste K oder `--neu-kalibrieren`).

## Das Maschinenfenster

**Die Maschine macht alles selbst:**

1. Beim Start fährt sie die Referenzfahrt, falls sie noch nicht referenziert
   ist. **Achtung: Die Achsen bewegen sich gleich nach dem Start.**
2. Sie zielt selbst: zuerst der **Referenzschuss aufs Bull** (Startwerte aus
   der Physik), dann **vier Probeschüsse** rund ums Bull, danach aufs Ziel.
   Ziel ist das Bull oder der Punkt, den ich mit der Maus ins Kamerabild
   klicke. Mit einer gespeicherten Kalibrierung genügt der Referenzschuss.
3. Ich lade, spanne und drücke die **Leertaste**:
   - Die Kamera prüft, ob noch ein Dart in der Scheibe steckt. Wenn ja,
     erscheint eine Warnung, ausgelöst wird trotzdem.
   - Countdown 3 s mit Piepton, **jede Taste bricht ab**. Dann löst die
     Maschine aus.
   - Nach 1.5 s misst die Kamera den Treffer, die Stimme sagt das Feld an,
     und die Maschine lernt daraus.
4. **Danach werden die Motoren stromlos** (seit 13.10.2026). Ich ziehe den
   Dart, lade und spanne und darf die Maschine dabei bewegen.
5. **Enter:** Die Motoren gehen an, die Maschine fährt die Referenzfahrt
   (beide Achsen, ca. 20 s) und stellt sich auf die neue Position. Hände weg.
   Sobald «● Bereit» steht: Leertaste.

Abschaltbar in `steuerung.yaml` mit `fire.motors_off_after_shot: false`
(dann fährt die Maschine wie früher sofort auf die neue Position).

Das Fenster füllt den Bildschirm (die Grösse wird beim Start gemessen).

- **Kopfzeile:** die Phase (z. B. «Probeschuss 2 / 4» oder «Zielen») mit dem
  Ziel darunter, rechts der Zustand (● Bereit, Fährt, Schuss läuft,
  Not-Stopp) und das Lautsprecher-Symbol.
- **Kamerabild mit Projektion:** Fadenkreuz = Ziel, blauer Punkt = wo der
  Dart im Mittel landen wird, gestrichelter Kreis = Bereich, in dem etwa 86 %
  der Würfe landen. Graue Punkte sind frühere Treffer, der gelbe Ring der
  letzte.
- **Diagnose (rechts oben):** das Kamerabild entzerrt, also die Scheibe genau
  von vorne. Darüber in Grau das Raster, das die Kamera berechnet hat, die
  Referenzpunkte mit ihrer Sicherheit (grün = verwendet, rot = verworfen,
  grau = unsicher) und die erkannte Spitze, z. B. «Spitze 0.92». Darunter die
  Wahrscheinlichkeiten der Felder («T20 0.62 · S20 0.38»), wie viele
  Referenzpunkte verwendet wurden, der Restfehler des Rasters in mm und wie
  weit sich die Kamera seit dem ersten Wurf verschoben hat. **Wenn etwas
  falsch gemessen wird, sehe ich hier, woran es liegt:** Raster passt nicht
  auf die Scheibe → Referenzpunkte; Spitze sitzt falsch → Erkennung der
  Spitze; Wahrscheinlichkeiten knapp → Dart liegt auf einem Draht.
- **Letzter Wurf:** Feld mit Sicherheit, Treffer in mm, Abweichung vom Ziel
  und was die Maschine daraus gelernt hat; Warnungen der Kamera wie «Feld
  unsicher» oder «Kamera verrutscht?».
- **Statistik:** Würfe, Treffer im Zielfeld (beim Bull zählen inneres und
  äusseres Bull), mittlerer Abstand der letzten 10, beste Serie, Streuung.
- **Maschine:** Stellung der Achsen (Grad und Schritte), erwarteter Treffer,
  Abschusswinkel und die daraus zurückgerechnete Geschwindigkeit, worauf die
  KI rechnet.
- **Unten** die Tasten, rechts unten die letzten Meldungen.

**Kein Dart erkannt:** Findet die Kamera den Dart auch nach drei Bildern
nicht, erscheint ein grosser roter Hinweis. Leertaste = nochmals schiessen
mit der gleichen Einstellung, M = nochmals messen.

**Schrittverlust-Wächter:** Alle 10 Würfe fährt Pan kurz an den Endschalter
und misst, um wie viele Schritte der Zähler danebenlag. Nach einem Ausreisser
werden Pan und Tilt sofort so kontrolliert. Die Ergebnisse stehen in der
Seitenleiste und in `kontrollen.csv`. Das braucht den Sketch vom 11.10.2026
(siehe [arduino/README.md](../arduino/README.md)).

| Taste | Wirkung |
|---|---|
| Enter | geladen: Motoren an, Referenzfahrt, einstellen (nach jedem Schuss) |
| Leertaste | Auslösen: Countdown 3 s, jede Taste bricht ab |
| Mausklick ins Bild | neues Ziel (gilt nach den Probeschüssen) |
| M | nochmals messen (nach «Kein Dart erkannt») |
| X oder Esc | Not-Stopp (danach Leertaste = weitermachen, die Maschine zielt neu) |
| V oder Klick auf das Lautsprecher-Symbol | Ton und Ansage aus/ein (rot durchgestrichen = aus) |
| C | Kamera bewusst umgestellt (Kamera-Wächter neu starten) |
| K | neu kalibrieren (Referenzschuss + Probeschüsse) |
| F | Vollbild ein/aus |
| Q | beenden |
| Notbehelf: Pfeile, A/D/W/S | Achsen von Hand (Pfeile fein, Buchstaben 1°) |
| Notbehelf: H | Referenzfahrt von Hand |

## Was gespeichert wird

Pro Sitzung in `Steuerung\sitzungen\<Datum>_maschine\` (nur auf dem PC):

- `wuerfe.csv`: ein Wurf pro Zeile mit Pan/Tilt (Grad und Schritte),
  Treffer, Feldsicherheit, Ziel, Abweichung, Phase, Vorhersage, Korrektur
- `modell.json`: das gelernte Modell (A, c, Streuung) und die Physik-Werte
- `sitzung.json`: Herkunft (Zeit, Modus echt/Simulation, Programmversion,
  Einstellungen)
- `streuung.json`, `kontrollen.csv`: Streuungstest und Schrittverlust-Wächter
- `kamera\`: CSV-Datei des Kamerateils, Kontrollbilder (`bilder\`) und
  Originalbilder (`roh\`)
- `seriell.log`: alles, was zwischen PC und Arduino hin und her ging

**Für die Arbeit** entstehen daraus Grafiken: nach einer echten Sitzung
automatisch, sobald ich das Fenster schliesse, sonst mit
`.\steuerung.cmd auswertung`. Sie liegen mit den Daten und einer `INFO.md`
(woher die Zahlen stammen) in `Steuerung\ergebnisse\<Sitzung>\`, und der
Ordner geht danach im Explorer auf. Dieser Ordner kommt ins Repository. Mit
`--mit-bildern` kommen auch die Kontrollbilder der Kamera dazu. Siehe
[ergebnisse/README.md](../ergebnisse/README.md).

Eine Kalibrierung gilt nur für die Mechanik, mit der sie entstanden ist
(`machine.mechanics_since` in `steuerung.yaml`, seit 15.11.2026). Ältere
Kalibrierungen verschiebt das Programm beim Start nach `Steuerung\aussortiert\`
und kalibriert neu.

Die gelernte Kalibrierung steht in `Steuerung\pc\kalibrierung.json` (nur auf
diesem PC). Beim nächsten Start braucht es dann nur einen Referenzschuss.

## Kamera-KI

Die KI wählt selbst das schnellste Gerät (Grafikkarte über DirectML, sonst
Prozessor). Auf meinem PC mit der RTX 4090 dauert eine Messung etwa 0.13 s,
das Laden beim Start etwa 9 s. `config/prozessor.yaml` des Kamerateils
erzwingt den Prozessor (in `steuerung.yaml`: `camera.config`).

**Welche Webcam** (seit 29.11.2026): Sind mehrere Kameras angeschlossen (z. B.
Laptop mit eingebauter Kamera), erscheint beim Start das Fenster «Kamera
wählen» mit einem Vorschaubild jeder Kamera, Zahlentaste = diese Kamera. Die
Wahl steht danach in `Kamera\config\lokal.yaml` und gilt auch für die
Steuerung. Neu wählen: im Kamerateil `uv run python -m dartvision kamera`,
Taste `W`. Details: [Kamera/docs/Einrichtung.md](../../Kamera/docs/Einrichtung.md),
Abschnitt «Mehrere Kameras».

Wo die Modelle liegen: normalerweise in `Kamera\modelle`. Im Arbeitsordner
der Steuerung (Worktree) gibt es keine Modelle, deshalb steht in
`Steuerung\pc\lokal.yaml` (nur auf diesem PC):

```yaml
camera:
  model_dir: C:/Users/mr_st/Dartwurfmaschine/Kamera/modelle
```

## Protokoll der Installationen

| Datum | Was | Version | Warum | Lizenz | Wie |
|---|---|---|---|---|---|
| 11.10.2026 | pyserial | 3.5 (neueste Version) | Verbindung PC ↔ Arduino über USB, Standardbibliothek dafür in Python | BSD-3-Clause | `uv run --with pyserial==3.5`, ca. 90 kB, im uv-Zwischenspeicher |
| 11.10.2026 | Python-Umgebung `.venv` im Arbeitsordner | Python 3.12.15 | Tests und Programm der Steuerung laufen lassen | – | von uv beim ersten `uv run` angelegt, Pakete aus dem Zwischenspeicher. Seit dem Umzug des Kamerateils nicht mehr benutzt |
| 11.10.2026 | matplotlib (mit 11 Hilfspaketen) | 3.11.2 | Grafiken für die Arbeit (Trichterexperiment, Auswertung) | Matplotlib-Lizenz (PSF-basiert) | `uv run --with matplotlib==3.11.2`, aus dem uv-Zwischenspeicher |
| 13.10.2026 | keine neue Installation: arduino-cli aus der Arduino-IDE | 1.5.1 (in der IDE 2 enthalten) | Befehl `hochladen`: Sketch ohne IDE kompilieren und hochladen. Benutzt das Board-Paket «Arduino UNO R4 Boards» 1.6.0, AccelStepper 1.64 und Servo, die mit der IDE schon installiert sind | GPL-3.0 | `%LOCALAPPDATA%/Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe`, Einstellungen der IDE (`~/.arduinoIDE/arduino-cli.yaml`) |
| 11.10.2026 | Pillow | 12.3.0 (kam schon mit matplotlib, jetzt fest angegeben) | Text im Fenster mit der Windows-Schrift Segoe UI (Umlaute, sauber geglättet); OpenCV kann nur eine einfache Strichschrift ohne Umlaute | MIT-CMU (HPND) | `uv run --with pillow==12.3.0`, aus dem uv-Zwischenspeicher |
| 11.10.2026 | Umgebung `Kamera\.venv` im Arbeitsordner (Pakete des Kamerateils, u. a. onnxruntime-directml) | laut `Kamera/uv.lock` | Kamera-KI für die Steuerung | siehe Kamera/docs/Quellen.md | `uv run --project ..\..\Kamera`, Pakete aus dem Zwischenspeicher |
