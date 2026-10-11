# Grenzen: was geprüft ist und was nicht

Stand 11. Oktober 2026, Modell v9 (Details und Zahlen in `docs/Modelle.md`).

**Schlusstest** (40 Würfe an der vorgesehenen Kameraposition, nie
trainiert): 40 von 40 Feldern richtig, Median 1.2 mm, höchstens 4.7 mm,
keine falschen Treffer auf 5 leeren Scheiben. Mit 95 % Sicherheit liegt der
Anteil richtiger Felder über 91 %. Die Angaben unten zu Runde 3 gelten für
das Vorgängermodell v8 an verschiedenen, teils ungünstigen Positionen.

## Was geprüft ist

**Programm ohne KI** (virtuelle Kamera und automatische Tests,
`uv run python -m pytest`, auch auf GitHub unter Windows):

- **Geometrie:** Segmentfolge, Lage der 9 Referenzpunkte, Felderzuordnung
  (S, D, T, Bull), Zielfelder, Abstand zur Feldgrenze.
- **Homographie:** exakte Rückrechnung bei fehlerfreien Punkten, Verwerfen
  von Fehlerkennungen (RANSAC), Verhalten bei zu wenigen Punkten.
- **Ganze Kette:** gezeichnetes Bild → Punkte → Homographie → Treffer. Ohne
  Erkennungsfehler weicht das Ergebnis weniger als 0.01 mm ab.
- **Sitzung:** Referenzwurf, Abweichung zum Ziel, CSV-Datei.

**Mit meinem Toledo-301 und der Webcam** (Bilder, die das jeweilige Modell nie
gesehen hat, annotiert ohne Modellvorschläge):

- **Scheibe:** in allen Testbildern erkannt.
- **Ringmasse:** Die Verhältnisse der Ringe passen zum Toledo-301. Bei 318
  von 319 Würfen stimmt das Feld aus meiner Annotation mit der Punktzahl
  überein, die ich beim Aufnehmen selbst abgelesen habe. Das zeigt auch, dass
  meine Annotationen zuverlässig sind.
- **Runde 3** (171 Würfe, 39 leere Scheiben, 5 Kamerapositionen von links):
  77 % der Felder richtig, Median 1.5 mm, keine falschen Treffer auf leeren
  Scheiben. An guten Positionen (nah, von links unten) 91 % der Felder
  richtig, Median 0.7–1.0 mm.
- **Test von vorne** (20 Würfe): 20 von 20 Feldern richtig.
- **Rechenzeit:** ca. 0.1 s pro Bild auf der Grafikkarte, ca. 0.8 s auf dem
  Prozessor.

## Bekannte Schwächen

- **Ausgelassene Würfe:** Ist die Scheibe klein im Bild (unter 30 % der
  Bildhöhe) oder zeigt der Dart fast auf die Kamera, verdeckt der Flight die
  Spitze. Dann meldet das Modell oft gar nichts (Runde 3, Position 1: nur 55 %
  der Felder richtig). Eine fehlende Messung ist für die Maschine besser als
  eine falsche, sie muss aber damit umgehen können.
- **Schwarze Spitzen** werden schlechter erkannt als weisse (70 % gegen 85 %
  richtige Felder in Runde 3).
- **Kameraposition:** Sehr steile Winkel oder grosse Abstände kosten deutlich
  Genauigkeit. Empfehlung: Doppelring 40–50 % der Bildhöhe, nur mässig schräg.
- **Neue Perspektiven:** Eine wirklich neue Kameraposition braucht eigene
  Trainingsbilder. Das zeigte vor allem Runde 2.

## Grenzen der Genauigkeit

- **mm-Werte:** Sie hängen vom Durchmesser der Doppelring-Aussenkante ab.
  Dieser ist noch nicht am Toledo-301 nachgemessen (Annahme 340 mm). Felder
  und normierte Werte betrifft das nicht.
- **Lochraster:** Softtip-Darts stecken in Löchern, der Trefferort ist auf das
  Lochraster «gerundet» (einige mm). Feiner zu messen hat physikalisch keinen
  Sinn.
- **Eintrittspunkt:** Gemessen wird der Eintrittspunkt des Darts in die
  Scheibe. Nur Punkte auf der Scheibenebene lassen sich mit der Homographie
  richtig umrechnen.
- **Messgrenze:** Meine Annotation schwankt selbst um ca. 1 mm, genauer lässt
  sich die KI nicht messen.
- **Linsenverzerrung:** Bisher nicht korrigiert. Bei den gemessenen Fehlern
  um 1 mm fällt sie offenbar nicht ins Gewicht.

## Noch nicht geprüft

- Vibrationen und Licht an der fertigen Maschine
- Timing an der Maschine (wann der Dart ruhig steckt)
- Langzeitbetrieb (verrutscht die Kamera?)
- Ein anderer PC als der Entwicklungs-PC

## Was die virtuelle Kamera nicht kann

- Die Bilder sind gezeichnet. Ein KI-Modell lässt sich damit **nicht**
  bewerten, dafür braucht es echte Fotos.
- Der «Musterlösungs-Detektor» kennt die richtige Antwort und verfälscht sie
  nur zufällig. Er ersetzt die KI nur zum Prüfen des übrigen Programms.

## Farbprüfung

Die Farbprüfung (Zweitmeinung) kann durch Schatten der Stege, den Dartschaft,
Licht und Spiegelungen getäuscht werden. Sie gibt nur Hinweise und ändert nie
das Ergebnis der KI. Ein «passt» ist kein Beweis, dass das Feld stimmt; ein
«passt nicht» ist ein ernst zu nehmender Hinweis.
