# Verbesserungsplan: sicherere Punkte, Felder und Spitzen

Stand 6. Oktober 2026, Modell v5. Ziel: Das Raster soll genauer auf der
Scheibe liegen, die Dartspitze genauer gefunden werden, und das Feld soll mit
einer ehrlichen Sicherheit angegeben werden.

## Ausgangslage (gemessen am Webcam-Testsatz, 20 Würfe)

| Grösse | Heute |
|---|---|
| Raster der KI gegen meine Annotation | im Mittel 1.0–1.1 mm, schlechtestes Bild 1.4 mm, Mitte ca. 0.6 mm |
| Dartspitze gefunden | 20 von 20 |
| Fehler der Spitze | Median 1.7 mm, zwei Ausreisser 6–7 mm |
| Feld richtig | 18 von 20 |
| Farbprüfung Raster | 99 % der Farbstichproben passen |

Zum Vergleich der Messgrenzen: Auf der Webcam entspricht 1 Pixel ca.
0.75 mm, meine Annotation schwankt vermutlich um 1–2 mm, die Löcher eines
Softdart-Boards haben einige Millimeter Abstand.

Jede Massnahme unten wird am festen Testsatz gemessen (vorher/nachher).
Bleibt der Gewinn unter der Messgenauigkeit, wird sie nicht übernommen.

## Ideen

### 1. Mehrbild-Messung und Testzeit-Augmentation

Nach dem Wurf steckt der Dart ruhig. Statt eines Bildes werden 5–10 Bilder
ausgewertet und für jeden Punkt der Median genommen. Zusätzlich wird jedes
Bild leicht verschoben und skaliert noch einmal ausgewertet
(«Testzeit-Augmentation»). Zufällige Fehler (Bildrauschen, Kompression,
Wackeln der Erkennung um ein Pixel) mitteln sich heraus.

- **Hilft:** Punkte und Spitze
- **Aufwand:** klein, kein neues Training. Die Augmentation lässt sich sofort
  an den vorhandenen Testbildern messen, die Mehrbild-Messung braucht neue
  Aufnahmen (Befehl `aufnehmen` speichert dann kurze Serien).

### 2. Leeres Referenzbild vor jedem Wurf

Die Maschine weiss, wann sie wirft. Unmittelbar vorher macht sie ein Bild der
leeren Scheibe.

- **Raster aus dem leeren Bild:** Ohne Dart ist kein Referenzpunkt
  verdeckt. Über viele leere Bilder gemittelt ergibt das ein sehr ruhiges
  Raster. Verrutscht die Kamera, merkt das ein Bildvergleich (ECC-Verfahren
  von OpenCV) auf Bruchteile eines Pixels genau und korrigiert es.
- **Differenzbild:** Neues Bild minus leeres Bild zeigt fast nur den Dart.
  Die Spitze muss am Ende dieses Bereichs liegen, das zur Scheibe zeigt.
  Damit lässt sich die Spitze der KI überprüfen und nachschärfen, und falsche
  Spitzen ausserhalb des Darts fallen weg.
- **Hilft:** Punkte, Spitze, keine falschen Spitzen
- **Aufwand:** mittel. Das Differenzbild ist die klassische Methode aus dem
  ursprünglichen Plan, hier aber nur als **Zusatz** zur KI, wie die
  Farbprüfung.

### 3. Mehr Referenzpunkte

Heute erkennt die KI 9 Punkte. Neu könnten es 41 sein: alle 20
Segmentgrenzen auf der Aussenkante des Doppelrings, alle 20 auf der
Aussenkante des Triple-Rings und die Bullmitte. Die Labels dafür entstehen
**automatisch** aus den vorhandenen Annotationen (die Homographie kennt ja
die ganze Scheibe), ich muss nichts neu anklicken.

- **Hilft:** Punkte. Die Homographie stützt sich auf viel mehr Punkte, ein
  verdeckter Punkt fällt kaum ins Gewicht, und die Triple-Punkte liegen näher
  an der Mitte, wo die meisten Treffer sind.
- **Aufwand:** mittel, neues Training (v6). Das Modell braucht neue Klassen.

### 4. Farbgestützte Feinanpassung des Rasters

Die KI liefert das Raster als Startwert. Danach wird es so lange minimal
verschoben, gedreht und verzerrt, bis die Kanten der roten und grünen Ringe
und die Segmentlinien im Bild möglichst genau auf dem Raster liegen. Das
nutzt die Farben nicht nur als Kontrolle, sondern zum Verbessern, und zwar
mit tausenden Bildpunkten statt 9 Punkten.

- **Hilft:** Punkte («Raster leicht verschoben»)
- **Aufwand:** mittel, kein neues Training. Schatten der Stege können
  stören, deshalb nur übernehmen, wenn die Farbübereinstimmung steigt und das
  Raster dabei nur wenig wandert.

### 5. Feldwahrscheinlichkeit statt hartem Feld

Aus dem Testsatz ist bekannt, wie gross der Messfehler typischerweise ist.
Daraus lässt sich für jeden Treffer berechnen, mit welcher
Wahrscheinlichkeit er in welchem Feld liegt, z. B. «T20 92 %, S20 8 %». Die
Farbprüfung kann diese Wahrscheinlichkeit zusätzlich anpassen.

- **Hilft:** Feldsicherheit. Grenzfälle werden sichtbar, statt still falsch
  zu sein.
- **Aufwand:** klein, sofort umsetzbar.

### 6. Die Scheibe misst selbst mit: LCD auslesen

Das Toledo-301 erkennt Treffer selbst und zeigt die Punktzahl auf dem LCD.
Das LCD ist im Kamerabild sichtbar, und seine Lage ist durch die
Homographie bekannt. Liest das Programm die Ziffern aus, hat es einen
zweiten, völlig unabhängigen Sensor. Zeigt das LCD «18», kommen nur S18, D9
und T6 in Frage, zusammen mit der Position bleibt praktisch nur ein Feld.

- **Hilft:** Feldsicherheit (am stärksten von allen Ideen), ausserdem
  automatische Kontrolle neuer Trainingsdaten
- **Aufwand:** mittel bis gross. Zuerst prüfen: Was zeigt das LCD nach einem
  Wurf genau, und ist es auf der Webcam lesbar?

### 7. Kamerakalibrierung

Die Homographie setzt voraus, dass gerade Linien gerade abgebildet werden.
Billige Webcams verzerren zum Rand hin. Mit einem ausgedruckten
Schachbrettmuster und 15–20 Bildern lässt sich die Verzerrung messen und
herausrechnen (`cv.calibrateCamera`).

- **Hilft:** Punkte, vor allem am Rand der Scheibe
- **Aufwand:** klein (ca. 15 min Aufnahmen, einmalig pro Kamera)

### 8. Schwierige Fälle gezielt sammeln

Das Programm markiert Bilder, bei denen es unsicher ist: geringe Sicherheit
der Spitze, Farbprüfung «unsicher» oder «passt nicht», Mehrbild-Messung
uneinig. Diese werden zuerst annotiert. So bringt jede Runde mehr.

- **Hilft:** alles, vor allem die Spitze
- **Aufwand:** klein

### 9. Wie genau annotiere ich selbst?

Die zwei Ausreisser von 6–7 mm zeigen, dass auch die Annotation schwankt.
Ich annotiere 20 Testbilder ein zweites Mal, ohne die erste Annotation zu
sehen. Der Unterschied zeigt, wie genau die «richtige Lösung» überhaupt ist.
Genauer als das lässt sich die KI nicht messen. Dazu eine klare Regel, wo
genau die Spitze angeklickt wird.

- **Hilft:** ehrliche Genauigkeitszahl für die Arbeit
- **Aufwand:** klein (ca. 10 min)

### 10. Labels nachschärfen

Beim Annotieren der Webcam-Bilder habe ich das vorgeschlagene Raster ab und
zu übernommen, obwohl es ganz leicht daneben lag. Das ist heikel: Das
Modell lernt dann seine eigene kleine Verschiebung wieder mit
(Selbstverstärkung). Der Testsatz ist nicht betroffen, den habe ich ohne
Vorschläge selbst geklickt.

Abhilfe: Die farbgestützte Feinanpassung (Idee 4) wird auch auf die
gespeicherten Annotationen angewendet. Bilder, deren Raster sich dabei um
mehr als ca. 1 mm verschiebt, werden mir zur Kontrolle gezeigt. Ausserdem
bekommt das Annotationsprogramm eine Kontrollansicht: Vor dem Speichern
lassen sich zwei Referenzpunkte stark vergrössert prüfen, und das Raster
lässt sich mit den Pfeiltasten um einzelne Pixel nachschieben.

- **Hilft:** Punkte, indirekt alles (sauberere Trainingsdaten)
- **Aufwand:** klein bis mittel, setzt Idee 4 voraus

## Reihenfolge

| Schritt | Ideen | Wer | Voraussetzung |
|---|---|---|---|
| A | fester Testsatz von links | ich | – |
| B | 5 Feldwahrscheinlichkeit, 1 Testzeit-Augmentation, 9 Annotationsgenauigkeit | Claude, ich (9) | A |
| C | 4 Feinanpassung mit Farben, 10 Labels nachschärfen, 7 Kamerakalibrierung | Claude, ich (7, 10) | A |
| D | 2 Referenzbild und Differenzbild, 1 Mehrbild-Messung | Claude, ich (Aufnahmen mit leerem Bild vor jedem Wurf) | A |
| E | 3 mehr Referenzpunkte (v6), dazu Runden mit neuen Trainingsbildern und 8 | Claude, ich | A, D |
| F | 6 LCD auslesen (zuerst Machbarkeit) | Claude | Frage zum LCD geklärt |

Nach jedem Schritt: Messung am Testsatz, Eintrag in `docs/Modelle.md`
bzw. hier. Was nichts bringt, fliegt wieder raus.
