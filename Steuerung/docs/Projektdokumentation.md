# Kontext für die Maturaarbeit: Steuerung der Dartwurfmaschine

**Hinweis für eine KI, die dieses Dokument als Kontext erhält:** Dies ist die
vollständige, sachliche Dokumentation des Steuerungsteils meiner Maturaarbeit
«Dartwurfmaschine» (Stand 13. Oktober 2026 abends). Sie beschreibt Ziel, Hardware,
Methode, Vorgehen in zeitlicher Reihenfolge, alle wichtigen Entscheide mit
Begründung, Ergebnisse, Fehler und Irrwege, einen Prüfbericht, Grenzen und
Quellen. Sie soll mir beim Schreiben des Textes der Arbeit helfen. **Wichtig:
Die Abschnitte 6.1 bis 6.3 stammen aus Rechnungen und Simulationen. Echte
Würfe gibt es seit dem 13.10.2026 (Abschnitt 6.4): wenige, und Pan war dabei
wegen einer losen Plattform noch nicht zuverlässig.** Jede Sitzung liegt in
`Steuerung/ergebnisse/<Datum>_maschine/` mit einer `INFO.md`, die sagt,
woher die Zahlen stammen. Was noch offen ist, steht in Abschnitt 11. Die genauen
Dateien liegen im Repository `github.com/Veymont/Dartwurfmaschine` (Ordner
`Steuerung/`). Die Kamera (Erkennung des Treffers mit KI) ist ein eigener Teil
im Ordner `Kamera/` mit eigener Projektdokumentation
(`Kamera/docs/Projektdokumentation.md`).

**Arbeitsweise (wichtig für die Darstellung in der Arbeit):** Das Projekt ist
«vibe-coded». Den gesamten Code und die Dokumentation hat die KI Claude
(Anthropic, über Claude Code) geschrieben. Ich habe kaum
Programmiererfahrung. Mein Teil: die Maschine bauen, Ziele und Anforderungen
vorgeben (z. B. «die Maschine soll alles selbst machen», «nie ohne
Bestätigung auslösen»), die vorgeschlagenen Entscheide prüfen und freigeben
oder ablehnen, die Steuerung ausprobieren und Rückmeldungen geben. Wo «ich»
steht, ist das aus meiner Sicht als Projektverantwortlicher formuliert.

---

## 1. Ziel und Aufgabe

Die Dartwurfmaschine wirft Darts auf eine Dartscheibe. Die Steuerung soll sie
nach jedem Wurf **selbst neu einstellen**, so dass sie ein gewähltes Feld
trifft. Dazu:

1. Die Kamera misst nach dem Wurf, wo der Dart steckt (x, y in mm, Bullmitte
   = 0, x nach rechts, y nach oben).
2. Die Steuerung vergleicht mit dem Ziel, lernt daraus, wie die Maschine
   wirft, und rechnet neue Winkel für die beiden Motoren aus.
3. Ein Arduino fährt die Motoren auf diese Winkel und löst den nächsten Wurf
   aus, aber **nur, wenn ich ihn freigebe**.

Mein Wunsch an die Bedienung: Ich lade nur den Dart, spanne die Feder,
drücke die Leertaste und ziehe den Dart wieder aus der Scheibe. Alles andere
(Referenzfahrt, Zielen, Messen, Lernen, Nachstellen, Kontrollen) macht die
Maschine.

## 2. Hardware

| Teil | Beschreibung |
|---|---|
| Wurf | Federkatapult: Linearschlitten mit Druckfeder, fester Hub 142.6 mm, von Hand gespannt. Austrittsgeschwindigkeit ca. 10 m/s (gerechnet, nicht gemessen) |
| Auslösung | Servo DS3218 zieht einen Riegelbolzen zurück (gemessen 30.11.2026 nach dem Neumontieren: halten 35°, auslösen 65°; zum Auslösen dreht er nach oben. Vorher, 13.10.: 125° / 150°). Servohebel mit 25 Zähnen (3D-Druck), Riegelfeder aus einem Kugelschreiber, Versorgung über einen UBEC (6.17 V gemessen), Signal an A0 |
| Pan (links/rechts) | NEMA17-Schrittmotor, 1/8-Mikroschritt: 4.444 Schritte pro Grad, 0.225° pro Schritt. Plattform bis 13.10.2026 lose auf der Welle, seit 15.11.2026 mit einem **Wellenflansch fest** auf der Welle (die ganze Plattform mit Tilt, Führung und Dart sitzt dadurch 11.6 mm höher) |
| Tilt (Neigung) | NEMA17 → Kupplung → Gewindestange M4 (Steigung 0.7 mm) → Hebel: ca. 910 Schritte pro Grad, selbsthemmend |
| Treiber | 2 × TMC2209 (Standalone, 1/8-Mikroschritt) |
| Endschalter | je einer auf der Minus-Seite, für die Referenzfahrt («0° = Klick des Schalters») |
| Grenzen (Software) | Pan 1.0–18.0° ab Klick, Mitte bei 12.0° (Rohr parallel zur Basis, gemessen 13.10.2026; das CAD hatte 5.5° und die Obergrenze 12°), Tilt 0.7–27.0° ab Klick (waagrecht ca. 2.2°) |
| Steuerung | Arduino UNO R4 Minima mit CNC Shield V3, per USB am PC (115200 Baud, Textbefehle) |
| PC | Windows 11, RTX 4090 (die Kamera-KI rechnet über DirectML auf der Grafikkarte); soll auch auf einem Laptop laufen |
| Maschine (fest, gemessen 15.11.2026, ±5 mm) | Dartspitze **225 mm über der Unterseite der Basis** bei Tilt 11° ab Klick (Schlitten vorne, Dart aufgelegt): 215 mm gemessen über der Oberseite der Bodenplatte + 10 mm Bodenplatte (CAD). Die Spitze steigt mit Tilt um ca. 3.4 mm pro Grad (CAD: 206 mm vor und 68 mm über der Tilt-Achse) |
| Aufstellung (Standard seit 15.11.2026, beim Start abfragbar) | Boden bis Unterseite Basis **820 mm** (gemessen), Bullmitte **1730 mm** über Boden (gemessen), Dartspitze bis Scheibenfläche **2.37 m** (angenommen, nicht gemessen). Daraus: Dartspitze 1045 mm über Boden, **Bull 0.685 m über der Dartspitze** (bei Tilt 11°) |
| Aufstellung früher | 13.10.2026 morgens: Basis 1473 mm, Bull nur 0.04 m über dem Abschuss; 13.10. nachmittags: Basis 823 mm, Bull 0.641 m über dem Abschuss (gerechnet, nicht gemessen); Planung: Abschuss 1.50 m, Bull 0.23 m darüber |

Das Programm auf dem Arduino (Sketch `Steuerung/arduino/Dartmaschine_Homing/`)
stammt aus meiner Arbeit an der Elektronik. Es nimmt Befehle wie `home`
(Referenzfahrt), `pa 5.5` (Pan auf 5.5°), `ta 9.9` (Tilt auf 9.9°), `r`
(auslösen) und `x` (Not-Stopp) und meldet nach jeder Fahrt, wo die Achse steht,
z. B. `Pan: steht bei 5.40 Grad (24 Schritte) | noch moeglich: …`. Für den
Schrittverlust-Wächter (Abschnitt 4.7) wurde er an einer Stelle ergänzt.

## 3. Aufbau der Software

```
Webcam ──> Kamerateil (dartvision, KI) ──┐  Treffer in mm, Feld, Sicherheit, Warnungen
                                          v
               PC: Steuerung (Python-Paket dartcontrol, Steuerung/pc/)
               Physik, Modell, Zielen, Nachstellen, Ablauf, Fenster, Protokoll
                                          │  USB seriell, Textzeilen
                                          v
                        Arduino UNO R4 + Sketch
                          │                 │
                  Pan/Tilt-Motoren      Servo-Riegel
```

| Datei (`pc/dartcontrol/`) | Aufgabe |
|---|---|
| `link.py`, `protocol.py` | Verbindung zum Arduino, Meldungen lesen, Zeitlimits, Protokoll des ganzen Verkehrs (`seriell.log`) |
| `simulator.py` | simulierter Arduino, antwortet wie der echte Sketch (für Tests ohne Hardware) |
| `machine.py` | schickt alle Befehle in einem eigenen Thread, damit das Fenster nie einfriert; Not-Stopp jederzeit |
| `physics.py` | Startwerte aus der Wurfparabel |
| `model.py`, `aiming.py` | Modell (kleinste Quadrate), Referenz- und Probeschüsse, Nachstellen, Ausreisser, Streuungstest |
| `sequence.py`, `station.py`, `dashboard.py` | Schussablauf (Countdown, Auslösen, Messen), Fenster, Zeichnen |
| `camera.py` | einziger Anschluss an den Kamerateil, dazu eine simulierte Kamera |
| `sound.py` | Pieptöne und Ansage des Feldes |
| `report.py`, `funnel.py`, `provenance.py` | Auswertung für die Arbeit, Trichterexperiment, Herkunft jedes Ergebnisses |

Gestartet wird alles mit `Steuerung\steuerung.cmd <befehl>` (z. B.
`maschine`, `auswertung`, `simulation`, `tests`). Details in
[Einrichtung.md](Einrichtung.md).

## 4. Methode

### 4.1 Startwerte aus der Physik

- **Pan:** Eine Drehung um 1° verschiebt den Treffer auf 2.37 m um
  2370 mm · tan(1°) ≈ **41.4 mm**. Ein Mikroschritt (0.225°) sind etwa
  **9.3 mm**; feiner kann die Maschine seitlich nicht zielen.
- **Tilt:** Wurfparabel ohne Luftwiderstand,
  y = x · tan θ − g · x² / (2 · v² · cos² θ). Mit der Aufstellung seit
  15.11.2026 (Bull 0.685 m über der Dartspitze, x = 2.37 m, v = 10 m/s) und
  dem Ruck beim Abschuss (13.3°, Abschnitt 6.4) ergibt das **Tilt ≈ 11.9°
  ab Klick** fürs Bull. 1° mehr Neigung hebt den Treffer um etwa 41–44 mm.
  Der erste Schuss kann einige cm daneben liegen, weil die Geschwindigkeit
  nicht gemessen ist. (Frühere Aufstellungen: siehe Abschnitt 2. Die
  Simulationen in `ergebnisse/` vom 11.10.2026 rechnen noch mit Bull 0.23 m
  über dem Abschuss.)
- **Aufstellung und Maschine getrennt** (seit 15.11.2026): Die Maschine
  (Dartspitze über der Basis) steht fest in `steuerung.yaml`, die Aufstellung
  (Basis über Boden, Abstand, Bullhöhe) fragt das Programm beim Start ab.
  Daraus rechnet es die Bull-Höhe über der Dartspitze selbst.
- **Abschusshöhe hängt von Tilt ab:** Die Dartspitze liegt 206 mm vor und
  68 mm über der Tilt-Achse und steigt deshalb um ca. 3.4 mm pro Grad Tilt.
  Seit 15.11.2026 rechnet die Physik das ein: Die Spitzenhöhe ist bei Tilt 11°
  gemessen, bei anderem Tilt passt sie sie an (beim Bull-Winkel 11.9° ca.
  3 mm höher, der Startwinkel wird dadurch ca. 0.07° kleiner). Den Rest
  messen ohnehin die Probeschüsse (Abschnitt 4.2).
- **Geschwindigkeit:** 1 % schneller (0.1 m/s) → etwa 6 mm höher. Das ist
  vermutlich die Hauptursache der Streuung in der Höhe.

Diese Werte dienen nur als Start. Die wahre Geschwindigkeit und wie die
Maschine dasteht, lernt die Steuerung aus den Würfen.

### 4.2 Modell (Variante A2)

Treffer = A · (Winkel − Startwinkel) + c, mit einer 2×2-Matrix A (mm pro Grad,
inklusive Kopplungen zwischen Pan und Tilt) und einer Verschiebung c. Das
sind 6 Unbekannte. Jeder Wurf liefert zwei Gleichungen. Die Steuerung rechnet
A und c mit der **Methode der kleinsten Quadrate** aus.

Weil am Anfang zu wenige Würfe da sind, zieht eine **schwache Vorgabe** A zu
den Physikwerten hin (Ridge-Regression [3]): nach einem Wurf gilt praktisch
die Physik, nach etwa fünf Würfen bestimmen die Messungen. Die Stärke der
Vorgabe ist so gewählt, dass sie zur Streuung passt (λ = σ / 15 mm/°).

**Drehrichtung von Pan:** Die Physik weiss nicht, ob Pan den Treffer nach
links oder rechts schiebt. Das Programm liest es aus den Würfen ab und dreht
die Vorgabe um, wenn die Daten klar dagegen sprechen. Ohne diese Prüfung zog
die Vorgabe die Schätzung in einem Test auf die falsche Seite (−33 statt
−39 mm/°).

**Plausibilitätsprüfung:** Liegt die gelernte Steigung unter 50 % oder über
160 % der Physik oder ist eine Kopplung grösser als 30 %, warnt das Programm
(z. B. Messfehler oder Schrittverlust in der Kalibrierung).

### 4.3 Kalibrierung: Referenzschuss und Probeschüsse

1. **Referenzschuss** immer aufs Bull, mit den Physik-Startwerten.
2. **Vier Probeschüsse** auf Punkte rund ums Bull (80 mm rechts, 100 mm oben,
   80 mm links, 100 mm unten). Die Maschine zielt dabei schon mit dem jeweils
   besten Modell und rechnet nach jedem Schuss A und c neu. Weit auseinander
   liegende Probepunkte machen die Steigungen robust gegen die Streuung.
3. Danach zielt sie aufs Bull oder auf den Punkt, den ich ins Kamerabild
   klicke.

Die fertige Kalibrierung wird gespeichert (`pc/kalibrierung.json`). Beim
nächsten Start genügt ein Referenzschuss: A bleibt, nur c wird neu bestimmt.

### 4.4 Nachstellen nach jedem Wurf (Variante B3+)

Nach jedem Wurf: Fehler e = Treffer − Vorhersage, dann c ← c + g · e mit
**g = max(1/n, 0.2)**. Am Anfang glaubt die Maschine also jedem Wurf stark
(schnell), später nur noch zu 20 % (ruhig). Begründung:

- **Trichterexperiment** (Nelson, bekannt gemacht durch Deming [1]): Wer nach
  jedem Wurf voll korrigiert (g = 1), jagt dem Zufall hinterher. Die Streuung
  wird um den Faktor √2 grösser. Allgemein gilt σ_gesamt = σ · √(2 / (2 − g)).
- **Reiner Mittelwert (g = 1/n)** ist bei einer gleichbleibenden Maschine am
  besten, reagiert aber mit der Zeit kaum noch, wenn die Maschine langsam
  wandert (z. B. Feder ermüdet). Die Untergrenze 0.2 hält sie beweglich.
  B3+ ist eine vereinfachte Form eines Kalman-Filters [4].
- Die Vorhersage rechnet mit dem Winkel, den der Arduino **tatsächlich**
  angefahren hat (auf ganze Schritte gerundet). So landet die Rundung bei
  Pan nicht fälschlich als Maschinenfehler im Modell.

Alle verglichenen Varianten (A1–A4, B1–B6) mit Vor- und Nachteilen stehen in
[Korrekturrechnung.md](Korrekturrechnung.md).

### 4.5 Ausreisser

Liegt ein Treffer mehr als 4 σ und mindestens 40 mm neben der Vorhersage,
korrigiert die Maschine beim ersten Mal **nicht**, sie warnt nur. Kommt gleich
danach ein zweiter Ausreisser in dieselbe Richtung, hat sich wohl wirklich
etwas verändert, und der Fehler wird ganz übernommen. Nach einem Ausreisser
kontrolliert die Maschine ausserdem beide Achsen am Endschalter.

### 4.6 Streuung

- **Streuungstest** (`--streuungstest N`): N Würfe mit genau derselben
  Einstellung, ohne Korrektur. Standardabweichung pro Richtung = Streuung der
  Maschine. Das ist die wichtigste Kennzahl der Maschine.
- Beim Zielen schätzt das Programm die Streuung laufend aus den letzten 20
  Würfen. Weil das Nachstellen selbst etwas Streuung erzeugt, wird der Faktor
  √(2/(2−g)) herausgerechnet.
- **Projektion («Aimbot»):** Das Fenster zeichnet ins Kamerabild, wo der Dart
  im Mittel landen wird, und einen Kreis mit Radius 2 σ. Bei einer
  zweidimensionalen Normalverteilung liegen 1 − e⁻² ≈ **86 %** der Würfe darin.

### 4.7 Schrittverlust-Wächter

Schrittmotoren merken nicht, wenn sie Schritte verlieren. Deshalb fährt Pan
alle 10 Würfe kurz an den Endschalter. Der Sketch meldet, wie weit sein
Zähler beim Klick danebenlag (`Pan: Abweichung beim Klick: 0 Schritte`). Die
Ergebnisse stehen in `kontrollen.csv`. Startet der Arduino unerwartet neu
(Strom weg), merkt die Steuerung das und fährt selbst wieder die
Referenzfahrt.

### 4.8 Schussablauf und Sicherheit

Festgelegt mit mir am 11.10.2026:

1. **Nie ohne Bestätigung auslösen.** Leertaste startet einen Countdown von
   3 s mit Piepton; **jede Taste bricht ab**.
2. Vorher prüft die Kamera, ob noch ein Dart in der Scheibe steckt. Wenn ja,
   erscheint eine Warnung (ausgelöst wird trotzdem, ich kann ja abbrechen).
3. 1.5 s nach dem Auslösen misst die Kamera automatisch. Ist das Bild
   unscharf (die Kamera wackelt noch) oder wird kein Dart gefunden, wartet
   sie 0.3 s und misst bis zu zweimal neu.
4. Darts, die noch in der Scheibe stecken, übergeht die KI (ihre Positionen
   werden mitgegeben), damit nie ein alter Dart gemessen wird.
5. Danach werden die Motoren **stromlos** (mein Wunsch, 13.10.2026): Beim
   Laden bewege ich die Maschine, und Pan hält sich ohne Strom nicht selbst.
   Mit **Enter** gehen die Motoren an, beide Achsen fahren die
   Referenzfahrt, und die Maschine stellt sich auf die neue Position. So
   stimmen die Winkel bei jedem Schuss wieder genau; die Referenzfahrt ersetzt
   den Schrittverlust-Wächter. Dauer ca. 20 s, Tilt fährt dafür etwas
   schneller an den Endschalter. Die Taste R habe ich bewusst nicht genommen,
   weil `r` beim Arduino «auslösen» heisst.
6. **Not-Stopp** mit X oder Esc jederzeit. Danach schiesst die Leertaste
   nicht, sondern lässt die Maschine nur neu zielen (doppelt abgesichert).
7. Findet die Kamera keinen Dart: grosser Hinweis «Kein Dart erkannt»,
   laden und Enter = nochmals werfen mit der gleichen Einstellung, M = nochmals
   messen. Ohne Messung wird nichts korrigiert.

### 4.9 Fenster und Diagnose

Das Fenster füllt den Bildschirm: links das Kamerabild mit der Projektion,
rechts die **Diagnose** (das Kamerabild entzerrt, also die Scheibe genau von
vorne, mit dem berechneten Raster, den Referenzpunkten der KI mit ihrer
Sicherheit, der erkannten Spitze und den Wahrscheinlichkeiten der Felder),
darunter letzter Wurf, Statistik und Maschine. Wenn etwas falsch gemessen
wird, sieht man dort, woran es liegt. Abbildungen in Abschnitt 10.

### 4.10 Herkunft der Ergebnisse

Jede Sitzung speichert `sitzung.json` (Zeit, Modus echt/Simulation, Befehl,
Programmversion als Git-Commit, Einstellungen). Jeder Ergebnisordner in
`Steuerung/ergebnisse/` hat eine `INFO.md`; Simulationen sind dort oben als
«SIMULATION, keine echten Würfe» markiert. Nach einer echten Sitzung entsteht
die Auswertung automatisch.

## 5. Chronologie

Alles entstand in wenigen Tagen, weil die Mechanik erst spät fertig wurde.

**Woher der Anstoss kam** (Spalte «Anstoss», auch in Abschnitt 7):

- **Ich:** Idee oder Vorgabe von mir.
- **Mein Auftrag → Claude:** Ich habe Claude ausdrücklich beauftragt, etwas
  zu suchen (z. B. «denk dir 3 bis 10 Features aus», «geh alles durch und
  schau, ob es Fehler oder Verbesserungspotenzial gibt», «überprüfe nochmals
  den ganzen Code»). Claude hat dann Vorschläge gemacht oder Fehler gefunden,
  ich habe ausgewählt und freigegeben.
- **Claude von sich aus:** Claude hat es beim Bauen ohne eigenen Auftrag
  vorgeschlagen oder bemerkt (z. B. einen Fehler beim Prüfen der eigenen
  Bildschirmfotos). Grundsätzliche Entscheide habe ich trotzdem freigegeben.
- **Rückmeldung von mir:** Ich habe etwas ausprobiert und gesagt, was mir
  nicht gefällt; Claude hat die Lösung umgesetzt.
- **Kamera-Chat:** Anstoss aus dem Kamerateil (über mich weitergegeben).
- **Elektronik-Chat:** Anstoss aus meiner Arbeit an Elektronik und Mechanik
  (eigener Chat, über mich weitergegeben).

| Wann | Was | Anstoss |
|---|---|---|
| 11.10.2026 morgens | Claude stellt Fragen zur Hardware, ich beantworte sie; danach Plan in Schritten S1–S4 (ohne Maschine) und M1–M5 (mit Maschine) | mein Auftrag («stell mir zuerst Fragen, dann mach einen Plan»); Plan von Claude, von mir freigegeben |
| 11.10. | Korrekturrechnung genauer erklärt, mit Vor- und Nachteilen aller Varianten → `Korrekturrechnung.md` | ich (wollte es genauer verstehen) |
| 11.10. | S1 Verbindung zum Arduino und Simulator; ich teste `verbinden` mit dem echten Arduino | Plan; Simulator: Claude von sich aus |
| 11.10. | S2/S3 Fenster und Schussablauf. Claude hat mir die offenen Punkte als Fragen gestellt, ich habe entschieden: Leertaste + 3 s Countdown, nur warnen bei Dart in der Scheibe, automatisch messen, sofort nachstellen | Plan; Entscheide: ich |
| 11.10. | «Die Maschine soll alles selbst machen», Referenzschuss immer aufs Bull (keine Taste B), Projektion wie ein «Aimbot» | ich |
| 11.10. | S4 Modell, Zielen, Nachstellen; dabei Physik als schwache Vorgabe, Drehrichtung von Pan aus den Daten, Ausreisser-Regel | Plan; Details: Claude von sich aus |
| 11.10. nachmittags | 10 Zusatzfunktionen vorgeschlagen und der ganze Code durchgesehen: mehrere Fehler gefunden und behoben (Abschnitt 8) | mein Auftrag → Claude |
| 11.10. abends | Aus den Vorschlägen ausgewählt: Streuungstest, «Kein Dart erkannt» mit Retry (statt Dart anklicken), Auswertungsgrafiken, Trichterexperiment («unbedingt»), Kalibrierung merken, Schrittverlust-Wächter, Statistik. Spielmodus (501 mit echten Regeln) auf später verschoben | Vorschläge: mein Auftrag → Claude; Auswahl: ich |
| 11.10. abends | Ton und Ansage mit Taste V und Lautsprecher-Symbol (rot = aus); Fenster füllt den ganzen Bildschirm | Ausgestaltung: ich |
| 11.10. abends | Alle Grafiken und Ergebnisse mit Herkunft (echt oder Simulation, Einstellungen, Programmversion) im Repository | ich |
| 11.10. abends | Abgleich mit dem Kamerateil (neuer Ordner `Kamera/`, Modell v8, DirectML) | Kamera-Chat |
| 11.10. abends | Nochmals den ganzen Code geprüft: zwei Fehler behoben (Leertaste nach Not-Stopp, `--sim-arduino` hätte die echte Kalibrierung überschrieben) | mein Auftrag → Claude («überprüfe nochmals deinen ganzen Code») |
| 11.10. abends | Grafik «zu kindlich», Titel lief aus dem Bild, `auswertung` schien nicht zu starten → Fenster neu gestaltet, Ordner öffnet sich nach der Auswertung | Rückmeldung von mir |
| 11.10. abends | Diagnose (entzerrte Scheibe mit Wahrscheinlichkeiten) statt Flugbahn | ich |
| 11.10. abends | Fehler «Sollwert nicht erreicht» (Rundung beim Senden) gefunden und behoben | Claude von sich aus (beim Prüfen der Bildschirmfotos) |
| 11.10. spät | Modell v9, nochmals messen bei unscharfem Bild, alte Darts übergehen, Projektdokumentation | Kamera-Chat |
| 12.10. | Erste Schüsse mit der echten Maschine geplant | – |
| 13.10. | Maschine zuhause dauerhaft aufgestellt: Basis-Unterseite 1473 mm über Boden, Bull nur 0.04 m über dem Abschuss → Startwinkel neu (Tilt 9.9° statt 14.55° ab Klick) | Elektronik-Chat (Messung von mir) |
| 13.10. nachmittags | Basis auf 82.3 cm, 100 g Gewicht vorne (statt Gummizug, der Pan beeinflusst hätte); «Ruck beim Abschuss» 13.3° als Einstellung → Schuss 2 traf S20, 77 mm über dem Bull | ich (Aufstellung), Claude (Rechnung) |
| 13.10. nachmittags | Nach jedem Schuss Motoren stromlos, Enter = Referenzfahrt und einstellen | ich (Idee), Claude riet zu Enter statt R und zu schnellerer Tilt-Referenzfahrt |
| 12./13.10. | Riegel montiert und getestet: neuer Servohebel mit 25 Zähnen, schwächere Riegelfeder, Servowinkel neu gemessen (halten 125°, auslösen 150°) → Sketch, Simulator und Tests angepasst | Elektronik-Chat (über mich weitergegeben) |
| 15.11. | Pan-Plattform mit Wellenflansch fest auf der Welle (+11.6 mm), Maschine und Aufstellung neu gemessen; Aufstellung und Maschine in der Steuerung getrennt, Abfrage der Aufstellung beim Start, alte Kalibrierungen werden nicht mehr verwendet | ich (Umbau, Messung, Anforderung), Claude (Umsetzung) |
| 30.11. | Riegelhalter neu gedruckt, Servo neu montiert, Servowinkel neu gemessen (halten 35°, auslösen 65° statt 125° / 150°) → Sketch, Konsole und Tests angepasst | ich (Messung), Claude (Umsetzung) |

## 6. Ergebnisse (Simulation, Rechnung und erste echte Würfe)

### 6.1 Trichterexperiment: Regeln fürs Nachstellen im Vergleich

Monte-Carlo-Simulation (`trichter`): 4000 Sitzungen zu je 30 Würfen pro
Regel, erster Wurf 60 mm daneben, Streuung σ = 12 mm pro Richtung
(angenommen), rechts wandert die Maschine zusätzlich 1.5 mm pro Wurf.
Herkunft: [ergebnisse/trichterexperiment/INFO.md](../ergebnisse/trichterexperiment/INFO.md).

![Trichterexperiment](../ergebnisse/trichterexperiment/trichterexperiment.png)

Mittlerer Abstand zum Ziel ab Wurf 11:

| Regel | Maschine bleibt gleich | Maschine wandert |
|---|---|---|
| nie korrigieren (g = 0) | 61.2 mm | 65.0 mm |
| voll korrigieren (g = 1) | 21.2 mm | 21.3 mm |
| halb korrigieren (g = 0.5) | 17.3 mm | 17.5 mm |
| fest g = 0.2 | 16.0 mm | 17.3 mm |
| Mittelwert (g = 1/n) | **15.4 mm** | 21.2 mm |
| **Mittelwert, mindestens 0.2 (gewählt)** | 15.8 mm | **17.1 mm** |
| Grenze: nur die Streuung, σ · √(π/2) | 15.0 mm | 15.0 mm |

Aussage: Volle Korrektur ist genau √2-mal schlechter als die reine Streuung
(21.2 statt 15.0 mm), wie das Trichterexperiment vorhersagt. Die gewählte
Regel ist in beiden Fällen unter den besten. Die automatischen Tests prüfen
die Formel σ · √(2/(2−g)) für g = 1, 0.5 und 0.2 auf 3 % genau.

### 6.2 Ganze Sitzung simuliert

Befehl `simulation` (Seed 7): simulierter Arduino und simulierte Würfe auf
einer gezeichneten Scheibe. Die simulierte Maschine ist absichtlich anders
als die Physik-Schätzung (Pan dreht andersherum, erster Schuss 25 / 55 mm
daneben, Streuung 10 mm, leichte Krümmung bei Tilt, 8 % der Würfe «nicht
erkannt»). Herkunft:
[ergebnisse/2026-10-11_19-09-09_simulation/INFO.md](../ergebnisse/2026-10-11_19-09-09_simulation/INFO.md).

| Kennzahl | Wert |
|---|---|
| Würfe / gemessen / nicht erkannt | 30 / 28 / 2 |
| Streuungstest (8 Würfe, gleiche Einstellung) | σx = 7.2 mm, σy = 8.0 mm |
| Pan seitlich: Physik / gelernt / wahr | −41.4 / −43.5 / −39.3 mm pro Grad |
| Tilt Höhe: Physik / gelernt / wahr | +41.1 / +42.6 / +44.4 mm pro Grad |
| Kopplungen gelernt | −0.1 und −1.2 mm pro Grad |
| Beim Zielen aufs Bull (16 Würfe) | mittlerer Abstand 10.3 mm, bester 0.7 mm, 13 von 16 im Bull (SB oder DB) |
| Schrittverlust-Wächter | 1 Kontrolle, 0 Schritte Abweichung |

![Lernkurve](../ergebnisse/2026-10-11_19-09-09_simulation/lernkurve.png)
![Trefferbild](../ergebnisse/2026-10-11_19-09-09_simulation/trefferbild.png)
![Modell](../ergebnisse/2026-10-11_19-09-09_simulation/modell.png)

Aussage: Die Rechnung funktioniert. Die Maschine findet die falsche
Drehrichtung von Pan selbst, lernt A auf wenige Prozent genau und trifft
danach im Rahmen ihrer Streuung. **Wie genau die echte Maschine ist, zeigt
das nicht**; das hängt von ihrer Streuung ab.

### 6.3 Was erreichbar ist (Rechnung)

Übrig bleiben nach dem Nachstellen: die Streuung der Maschine (noch
unbekannt), die Rundung bei Pan (bis ±4.7 mm), der Messfehler der Kamera
(Median 1.2 mm mit v9) und die zusätzliche Streuung durch das Nachstellen
(bei g = 0.2 etwa +5 %).

### 6.4 Ergebnisse an der echten Maschine (13.10.2026)

Alle Sitzungen liegen mit `INFO.md` in `Steuerung/ergebnisse/`. Zusammengefasst:

| Wann | Aufstellung | Was passierte | Ordner |
|---|---|---|---|
| 13:14 | Basis 1473 mm, Tilt 9.9° ab Klick | **Schuss 1:** ca. 60 cm über dem Bull an die Wand (keine Kameramessung) | `2026-10-13_13-14-00_maschine` |
| 13:18 | gleich | **Zeitlupe 1** (von der Seite, 120 Bilder/s): das Rohr kippt beim Abschuss um ca. +6° (im Bild) nach oben, solange der Dart drin ist, und schwingt danach ca. 8-mal pro Sekunde | `2026-10-13_abschuss_zeitlupe` |
| 16:27 | Basis 823 mm, 100 g vorne, «Ruck» 13.3° eingerechnet, Tilt 11.0° | **Schuss 2:** Einfach 20, x +6 mm, y +77 mm. Die Rechnung aus Schuss 1 stimmte damit auf ca. 8 cm | `2026-10-13_16-27-03_maschine` |
| 16:30 | gleich | **Zeitlupe 2** (von hinten, 240 Bilder/s): Ruck nach oben, danach langsamere Schwingung (ca. 5/s, mehr Masse vorne) | `2026-10-13_abschuss_zeitlupe` |
| 17:48 | gleich, neu: nach jedem Schuss stromlos | 5 Würfe, Kalibrierung verfälscht: ich habe Pan von Hand nachgestellt, und Pan traf viel weniger weit rechts als gemeldet | `2026-10-13_17-48-03_maschine` |
| 18:33 | Pan-Mitte auf 12° gesetzt | 6 Würfe: Pan von 6.3° bis 12.8° verstellt (das wären ca. 27 cm), Treffer aber nur zwischen x +32 und +84 mm. **Ursache gefunden: Die Pan-Plattform sitzt lose auf der Motorwelle** | `2026-10-13_18-33-19_maschine` |

**Was die echten Würfe schon zeigen (10 gemessene Treffer):**

- **Höhe (Tilt):** Im Mittel hebt 1° Tilt den Treffer um **52 mm**
  (Ausgleichsgerade über alle 10 Würfe; Physik: 41–44 mm). Das Bull liegt
  bei etwa **Tilt 9.9° ab Klick**. Der Rest um die Gerade beträgt
  **ca. 45 mm** (Standardabweichung). Bei genau gleicher Einstellung
  (Tilt 10.99°) lagen zwei Würfe 77 und 146 mm über dem Bull. Ein Teil davon
  ist echte Streuung, ein Teil kommt vom Spiel im Tilt-Antrieb und von der
  verdrehten Maschine.
- **Seite (Pan):** Wegen der losen Plattform nicht auswertbar.
- **Kamera:** Alle Würfe auf der Scheibe wurden mit Sicherheit 1.00 erkannt;
  zweimal fand sie keine Spitze (Dart neben der Scheibe bzw. verdeckt).

**Noch nicht gemacht:** sauberer Streuungstest (10 Würfe gleiche Einstellung)
und Zielen auf verschiedene Felder. Beides braucht zuerst eine feste
Pan-Plattform (Abschnitt 11).

## 7. Wichtige Entscheide und Begründungen

Spalte «Anstoss» wie in Abschnitt 5. Die Spalte «Entscheid» sagt, wer
festgelegt hat, dass es so gemacht wird.

| Entscheid | Begründung | Anstoss | Entschieden |
|---|---|---|---|
| Lineares Modell aus Probeschüssen (A2) | gut erklärbar (Ausgleichsrechnung), wenige Würfe, erfasst Kopplungen, jedes Feld direkt anpeilbar | Claude (Plan, Varianten A1–A4 auf meinen Wunsch erklärt) | ich (freigegeben) |
| Nachstellen mit g = max(1/n, 0.2) (B3+) | schnell am Anfang, ruhig danach, folgt Wandern; durch das Trichterexperiment bestätigt | Claude (Varianten B1–B6 auf meinen Wunsch erklärt) | ich (freigegeben) |
| Physik als schwache Vorgabe (Ridge), Drehrichtung von Pan aus den Daten | Modell schon nach einem Wurf brauchbar, Probeschüsse bleiben auf der Scheibe | Claude von sich aus | Claude (technisch) |
| Ausreisser erst beim zweiten Mal übernehmen | ein einzelner Messfehler soll das Modell nicht verderben | Claude von sich aus | Claude (technisch) |
| Simulator für Arduino und Würfe | alles ohne Maschine testbar (die Mechanik war erst spät fertig) | Claude von sich aus | Claude (technisch) |
| Maschine macht alles selbst | ich will nur laden, spannen, freigeben, ziehen | ich | ich |
| Referenzschuss immer aufs Bull, keine Taste dafür | einfachste Bedienung | ich | ich |
| Projektion («Aimbot») im Kamerabild | ich sehe vor dem Schuss, wo der Dart landen soll | ich | ich |
| Leertaste + 3 s Countdown, jede Taste bricht ab | Sicherheit: nie ohne Bestätigung | Claude fragte, ich wählte | ich |
| Dart in der Scheibe: nur warnen | Prüfung der Kamera kann sich irren; ich kann abbrechen | Claude fragte, ich wählte | ich |
| Automatisch messen nach 1.5 s, sofort nachstellen | keine Handgriffe nötig | Claude fragte, ich wählte | ich |
| Streuungstest, Trichterexperiment, Kalibrierung merken, Schrittverlust-Wächter, Statistik | wichtigste Kennzahl messen, Regel begründen, Zeit sparen, Schrittverluste erkennen | mein Auftrag → Claude (Feature-Vorschläge) | ich (ausgewählt) |
| Statt Dart anklicken: «Kein Dart erkannt» + Retry | einfacher, keine falschen Klicks in die Messung | mein Auftrag → Claude (Feature-Vorschläge) | ich |
| Ton und Ansage mit Taste V und Lautsprecher-Symbol | Rückmeldung ohne auf den Bildschirm zu schauen | mein Auftrag → Claude (Vorschlag), Ausgestaltung ich | ich |
| Ergebnisse mit Herkunft im Repository | andere sollen nachprüfen können, ob echt oder simuliert | ich | ich |
| Diagnose statt Flugbahn im Fenster | die Flugbahn änderte sich kaum; die Diagnose zeigt, warum eine Messung falsch ist | ich | ich |
| Nochmals messen bei unscharfem Bild, alte Darts übergehen | Robustheitstest des Kamerateils: ab ca. 10 Pixel Bewegungsunschärfe keine Erkennung mehr | Kamera-Chat | ich |
| Das LCD des Dartboards wird nie verwendet | Messung nur über die Kamera | ich | ich |

## 8. Fehler, Irrwege und was ich daraus gelernt habe

Spalte «Gefunden»: wie der Fehler entdeckt wurde (Bezeichnungen wie in
Abschnitt 5).

| Problem | Ursache | Lösung | Gefunden |
|---|---|---|---|
| Endlosschleife bei Pan an der unteren Grenze | Python rundete 1.0° auf 4 Schritte, der Arduino auf 5 (aufgerundete Grenze) | dieselbe Rundung wie im Sketch nachgebaut (`reachable_steps`), Test | Claude von sich aus (Simulation) |
| Gelernte Steigung auf der falschen Seite | Physik-Vorgabe mit falscher Pan-Richtung zog die Schätzung | Drehrichtung aus den Daten ablesen | Claude von sich aus (Test) |
| Schuss ohne Messung | alte Fehlermeldung brach das Auslösen ab | Fehler beim Auslösen zurücksetzen, eigene Meldung | mein Auftrag → Claude (Code-Durchsicht) |
| Nach Not-Stopp schoss die Leertaste aus falscher Stellung | Leertaste hatte zwei Bedeutungen | nach Not-Stopp nur «weitermachen», zweite Sperre | mein Auftrag → Claude (Code-Durchsichten) |
| Neustart des Arduino unbemerkt | Referenz verloren, Steuerung zielte weiter | Neustart erkennen, selbst neu referenzieren | mein Auftrag → Claude (Code-Durchsicht) |
| `--sim-arduino` hätte die echte Kalibrierung überschrieben | gleiche Datei | eigene Datei für Simulationen | mein Auftrag → Claude («überprüfe nochmals den ganzen Code») |
| Kamera-Warnung «verrutscht» fehlte | Warnungen zu früh abgeholt | erst nach `Session.add` übernehmen | Claude beim Einbauen des Kamera-Updates |
| Test machte Ton («Not-Stopp» gesprochen) | Testfenster nicht stumm | Tests immer ohne Ton | beim Laufenlassen der Tests |
| Fälschlich «Sollwert nicht erreicht» | Winkel mit 4 Nachkommastellen gesendet, der Arduino rundete auf den Nachbarschritt | genau den Winkel des Zielschritts senden, Test | Claude von sich aus (Bildschirmfotos) |
| Fenster «zu kindlich», Titel lief aus dem Bild | einfache OpenCV-Schrift, feste Grössen | Neugestaltung mit Segoe UI, Text wird gekürzt oder umgebrochen | Rückmeldung von mir |
| `auswertung` schien nicht zu starten | Ergebnis wurde still gespeichert | Ordner öffnet sich danach | Rückmeldung von mir |
| Riegel-Winkel verschoben sich immer wieder | der erste gedruckte Servohebel hatte ein rundes Loch statt Zähnen und rutschte auf der Keilwelle des Servos durch | Hebel mit 25 Zähnen neu konstruiert und gedruckt (Bambu, 0.12 mm Fine); die Passung über die X-Y-Lochkompensation ausprobiert, 3 Varianten, +0.10 mm passt | beim Testen des Riegels (Elektronik-Chat, 12./13.10.2026) |
| Riegel liess sich schwer ziehen | Riegelfeder zu stark | durch eine Kugelschreiber-Feder ersetzt | beim Testen des Riegels (Elektronik-Chat) |
| Dart flog ca. 60 cm zu hoch (Schuss 1) | Das Rohr kippt beim Abschuss nach oben: Der Rückstoss der Feder greift über der Tilt-Achse an, dazu Spiel im Mutterblock und im Langloch (Zeitlupe) | Maschine tiefer (Basis 823 mm), Gewicht vorne, «Ruck» als Einstellung (13.3°) in die Startrechnung → Schuss 2 traf | Schuss 1 und Zeitlupe (ich) |
| Pan traf immer weiter links, Mitte schien sich zu verschieben | **Die Pan-Plattform sitzt lose auf der Motorwelle** (keine Madenschraube): Der Motor dreht, die Plattform rutscht mit. Mit Gewicht vorne noch stärker | Pan langsamer (200 Schritte/s), Ziele immer von unten anfahren; **eigentliche Lösung offen: Plattform fest mit der Welle verbinden** | Daten der Sitzungen (Claude) und meine Beobachtung |
| Ganze Maschine verdrehte sich auf der Leiter | Basis nicht festgemacht, ich bewege die Maschine beim Laden | Basis festgeklemmt | ich |
| Pan-Mitte im CAD falsch | CAD nahm 5.5° als Mitte an, gerade steht das Rohr bei ca. 12° (solange die Plattform so sitzt) | Mitte 12°, Bereich 1–18° | ich (gemessen) |
| Servo drehte in die falsche Richtung | Drehrichtung im CAD falsch angenommen: der Servo zieht den Bolzen bei **höheren** Winkeln zurück | Winkel neu gemessen (halten 125°, auslösen 150° statt 90° / 63°), Sketch und Simulator angepasst; der Simulator liest die Winkel jetzt direkt aus dem Sketch, ein Test prüft das | beim Montieren (Elektronik-Chat) |

Gelernt: Die meisten Fehler lagen an **Schnittstellen** (PC ↔ Arduino,
Steuerung ↔ Kamera, Mensch ↔ Fenster), nicht in der Mathematik. Deshalb
prüfen die Tests besonders diese Stellen, z. B. ob Sketch und PC-Programm
dieselben Texte und Zahlen verwenden. Und: Ausdrückliche Aufträge zur
Durchsicht haben die gefährlichsten Fehler gefunden (Schuss aus falscher
Stellung, Schuss ohne Messung), meine eigenen Tests am Fenster vor allem
Fehler in der Bedienung.

## 9. Prüfbericht (Tests)

170 automatische Tests, alle grün (`.\steuerung.cmd tests`, ca. 10 s). Sie
laufen auch auf GitHub (CI-Job «Steuerung»).

| Testdatei | Anzahl | Was geprüft wird |
|---|---|---|
| `test_aiming.py` | 21 | Modell, Kalibrierung, Nachstellen, Ausreisser, Streuungstest, Kalibrierung merken und fortsetzen, Startwerte mit Ruck |
| `test_link.py` | 15 | Verbindung, Zeitlimits, Fehlermeldungen, Neustart des Arduino, Motoren ein/aus |
| `test_station.py` | 15 | Tasten, Not-Stopp, Countdown-Abbruch, Retry, Wächter, stromlos nach dem Schuss und Enter |
| `test_machine.py` | 12 | Fahren im Hintergrund, Grenzen, Rundung, Auslösen, Pan von unten anfahren |
| `test_protocol.py` | 10 | Lesen der Meldungen des Sketches |
| `test_full_simulation.py` | 6 | ganze Sitzung: lernt und trifft, Fenster, Wächter, Darts in der Scheibe, Referenzfahrt nach jedem Schuss |
| `test_sequence.py` | 5 | Countdown, Abbruch, Auslösen, Messen |
| `test_sketch.py` | 7 | Sketch und PC-Programm passen zusammen (Konstanten, Texte, Servowinkel); Hauptprogramm stellt den Servo nie mit `w` |
| `test_funnel.py` | 4 | Trichterexperiment, Formel σ · √(2/(2−g)) |
| `test_camera_retry.py` | 4 | unscharfes Bild → nochmals messen, alte Darts übergehen |
| `test_diagnosis.py` | 3 | entzerrte Scheibe, verworfene Referenzpunkte |
| `test_cli.py` | 3 (+13 Fälle) | Befehle, Ordner öffnen, Konsole sperrt Servowinkel unter 100° |
| `test_upload.py` | 3 | Hochladen: richtiger Aufruf, ohne «ja» kein Hochladen |

Zusätzlich geprüft: die Diagnose mit echten Kamerabildern meiner Scheibe
(alle 9 Referenzpunkte mit Sicherheit 0.94, Spitze 0.92, Raster passt).

**Nicht geprüft (Grenzen):** Verhalten der echten Maschine (Streuung,
Linearität von Tilt, Verrutschen beim Schuss), mehrere Darts gleichzeitig in
der Scheibe mit echten Bildern, Laptop statt PC.

## 10. Abbildungen

| Datei | Inhalt | Herkunft |
|---|---|---|
| `ergebnisse/trichterexperiment/trichterexperiment.png` | Regeln fürs Nachstellen im Vergleich | Simulation |
| `ergebnisse/2026-10-11_19-09-09_simulation/fenster.png` | Fenster nach 30 simulierten Würfen | Simulation |
| `ergebnisse/2026-10-11_19-09-09_simulation/lernkurve.png`, `trefferbild.png`, `modell.png`, `streuung.png` | Auswertung der simulierten Sitzung | Simulation |
| `docs/bilder/diagnose_echtes_bild.png` | Diagnose mit einem echten Kamerabild (Sitzung 2026-10-11_18-40-55, Modell v8, Dart von Hand gesteckt) | echt |
| `docs/bilder/fenster_countdown_simulation.png` | Countdown mit Warnung «Dart in der Scheibe» | Simulation |
| `ergebnisse/2026-10-13_abschuss_zeitlupe/rohrwinkel.png`, `bilder.jpg` | Rohr kippt beim Abschuss nach oben und schwingt nach (Zeitlupe 1, von der Seite) | echt |
| `ergebnisse/2026-10-13_abschuss_zeitlupe/rohrwinkel_video2.png` | dasselbe mit 100 g vorne (Zeitlupe 2, von hinten) | echt |
| `ergebnisse/2026-10-13_*_maschine/trefferbild.png`, `lernkurve.png` | Treffer der ersten echten Sitzungen | echt |

![Diagnose mit echtem Kamerabild](bilder/diagnose_echtes_bild.png)

![Fenster in der Simulation](../ergebnisse/2026-10-11_19-09-09_simulation/fenster.png)

## 11. Stand am 13.10.2026 abends und was noch offen ist

**Funktioniert (an der echten Maschine geprüft):** Verbindung, Referenzfahrt,
Zielen mit Physik-Startwerten (inklusive Ruck), Auslösen mit Countdown,
Messen mit der Kamera (Diagnose), Lernen, stromlos nach dem Schuss mit Enter
zum Weitermachen, Hochladen des Sketches ohne Arduino-IDE, automatische
Auswertung mit Herkunft.

**Offen, in dieser Reihenfolge:**

1. ~~Pan-Plattform fest mit der Motorwelle verbinden~~ **Erledigt am
   15.11.2026** mit einem Wellenflansch (Plattform dadurch 11.6 mm höher;
   Maschine und Aufstellung neu gemessen, Abschnitt 2).
2. Danach die **Pan-Mitte neu bestimmen** (Konsole: `home`, dann `pa …`, bis
   das Rohr gerade steht) und in `steuerung.yaml` eintragen, Pan-Bereich
   symmetrisch darum legen.
3. Optional **feinere Pan-Schritte** mit den Mikroschritt-Jumpern (1/16:
   4.7 mm statt 9.3 mm); dann Sketch und `steuerung.yaml` anpassen.
4. **Neu kalibrieren** (startet von selbst, die alten Kalibrierungen sind
   aussortiert) und einen **Streuungstest** machen
   (`.\steuerung.cmd maschine --streuungstest 10`): Das ist die wichtigste
   Kennzahl der Maschine für die Arbeit.
5. Zielen auf verschiedene Felder, Auswertung für die Arbeit.

## 12. Wo die Details stehen

| Datei | Inhalt |
|---|---|
| [Korrekturrechnung.md](Korrekturrechnung.md) | Modell und Nachstellen ausführlich, alle Varianten mit Vor- und Nachteilen |
| [Einrichtung.md](Einrichtung.md) | Befehle, Tasten, was gespeichert wird, Protokoll der Installationen |
| [Quellen.md](Quellen.md) | verwendete Software mit Version und Lizenz |
| [../ergebnisse/README.md](../ergebnisse/README.md) | wie die Ergebnisordner aufgebaut sind |
| [../arduino/README.md](../arduino/README.md) | Sketch, Hochladen, Änderungen |
| [../UEBERGABE.md](../UEBERGABE.md) | Arbeitsstand und alle Entscheide in zeitlicher Reihenfolge |

## 13. Quellen (IEEE-Stil)

[1] W. E. Deming, *The New Economics for Industry, Government, Education*,
MIT Press, 1993 (Trichterexperiment nach L. S. Nelson).

[2] NumPy, `numpy.linalg.lstsq`, https://numpy.org, Lizenz BSD-3-Clause.

[3] A. E. Hoerl, R. W. Kennard, "Ridge Regression: Biased Estimation for
Nonorthogonal Problems," *Technometrics*, vol. 12, no. 1, pp. 55–67, 1970.

[4] R. E. Kalman, "A New Approach to Linear Filtering and Prediction
Problems," *Journal of Basic Engineering*, vol. 82, no. 1, pp. 35–45, 1960.

[5] pyserial, Version 3.5, https://github.com/pyserial/pyserial, Lizenz
BSD-3-Clause.

[6] J. D. Hunter, "Matplotlib: A 2D Graphics Environment," *Computing in
Science & Engineering*, vol. 9, no. 3, pp. 90–95, 2007 (Version 3.11.2).

[7] OpenCV, https://opencv.org, Lizenz Apache-2.0 (Fenster, Entzerrung).

[8] Pillow, Version 12.3.0, https://python-pillow.github.io, Lizenz MIT-CMU.

[9] M. McCauley, AccelStepper (Arduino-Bibliothek), Version 1.64.0,
https://www.airspayce.com/mikem/arduino/AccelStepper/, Lizenz GPL-3.0.

[10] Analog Devices (Trinamic), TMC2209 Datenblatt,
https://www.analog.com/en/products/tmc2209.html.

[11] R. Hartley, A. Zisserman, *Multiple View Geometry in Computer Vision*,
2. Aufl., Cambridge University Press, 2004 (Homographie für die entzerrte
Scheibe).

[12] Anthropic, Claude (Claude Code), verwendet für das Schreiben des
gesamten Codes und der Dokumentation («vibe coding»), Oktober 2026.

Lizenzen und Versionen aller Pakete: [Quellen.md](Quellen.md).
