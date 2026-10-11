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

## Entscheide (6. Oktober 2026)

- **Idee 6 (LCD auslesen): gestrichen.** Das wäre Schummeln, die Kamera soll
  selbst messen.
- **Idee 2 (leeres Bild vor dem Wurf): vorerst gestrichen.** Beim Sammeln
  von Hand zu umständlich. An der Maschine liefe es automatisch, deshalb
  bleibt es als spätere Option notiert.
- **Nachtrag 10. Oktober 2026 zu Idee 2:** Das leere Bild könnte das
  Aufnahmeprogramm automatisch festhalten (letztes Bild der leeren Scheibe
  vor dem Wurf, ohne zusätzliche Taste). Das Differenzbild zeigt dann, wo
  das schmale Ende des Darts ist, also die Spitze. Das zielt genau auf den
  Fehler von Runde 2 (Spitze auf Schaft oder Flight). Vorgemerkt für
  später.
- **Neuer Schwerpunkt (10. Oktober 2026):** Der Engpass ist die Spitze
  (Median 1.5–3.6 mm, auf neuen Positionen oft auf Schaft oder Flight), nicht
  das Raster (ca. 0.8 mm). Deshalb zuerst: mehr Bilder aus schwierigen
  Ansichten, ein grösseres Modell (YOLO26s oder m statt n) und
  Testzeit-Augmentation (Idee 1). Ideen 3 und 10 kommen danach.
- **Schwerpunkte:** mehr Trainingsdaten für die Spitzen, mehr Referenzpunkte
  (Idee 3), Feinabstimmung des Rasters (Ideen 4 und 10). Die Farben spielen
  im Training über Idee 10 mit: Die Raster der Trainingsdaten werden vor dem
  Training an den Farbkanten nachgeschärft.

## Ergebnis Idee 4: Feinanpassung mit Durchschnittsscheibe

Erster Versuch mit einem idealen Farbmodell: unbrauchbar. Das Verfahren
wollte das Raster um 7–8 mm verkleinern, weil das Toledo-301 breite schwarze
Stege zwischen den Ringen hat, die das ideale Modell nicht kennt. Die
Sicherung hat das abgelehnt.

Zweiter Versuch mit einer **gelernten Durchschnittsscheibe**: Alle 66
annotierten Trainingsbilder der Webcam werden entzerrt und gemittelt (Befehl
`vorlage`). Gemessen am Webcam-Testsatz, der nicht in der Vorlage steckt:

| | Schwarz vorher | Schwarz nachher | Weiss vorher | Weiss nachher |
|---|---|---|---|---|
| Raster gegen Annotation | 1.15 mm | 0.83 mm | 1.01 mm | 0.75 mm |
| Schwanken des Rasters von Bild zu Bild | 0.49 px | 0.37 px | 0.37 px | 0.08 px |
| Spitze, Median | 1.84 mm | 1.84 mm | 1.65 mm | 1.35 mm |
| Spitze, Mittel | 2.67 mm | 2.60 mm | 2.12 mm | 2.06 mm |
| Feld richtig | 9 von 10 | 9 von 10 | 9 von 10 | 8 von 10 |

Das Raster liegt gut 25 % näher an der Annotation. Bei Weiss rutschte ein
Wurf nahe einer Feldgrenze auf die andere Seite; bei 10 Würfen ist das im
Bereich des Zufalls. Zusatzaufwand ca. 56 ms pro Bild. Die Feinanpassung ist
eingeschaltet (`detection.refine`), die Demo mit der virtuellen Kamera
verwendet sie nicht (gezeichnete Scheibe sieht anders aus).

Auch gelernt: Das Raster der KI schwankt von Bild zu Bild kaum (ca. 0.3 mm).
Die Abweichung zur Annotation ist also eine gleichbleibende Verschiebung,
kein Zittern. Mehrbild-Messung (Idee 1) bringt deshalb vermutlich wenig.

## Ergebnis Idee 5: Feldwahrscheinlichkeit (11. Oktober 2026)

Umgesetzt (`probability.py`). Jede Messung gibt zusätzlich an, wie
wahrscheinlich jedes Feld ist, z. B. «T20 62 %, S20 38 %». Grundlage ist der
typische Messfehler σ = 1.3 mm, bestimmt aus Runde 3 mit Modell v8. Probe:
Bei 117 von 134 Würfen war das Programm zu mindestens 95 % sicher, davon
waren 99 % richtig. Unter 80 % gibt es den Hinweis «Feld unsicher». Die Werte
stehen im Protokoll (`feld_sicherheit_prozent`, `feld_wahrscheinlich`) und im
Kontrollbild. Die Farbprüfung passt die Wahrscheinlichkeit nicht an, weil
sie nur eine Zweitmeinung ist.

## Neu: Warnung bei verrutschter Kamera (11. Oktober 2026)

Das erste erkannte Raster einer Sitzung ist die Referenz. Weicht ein späteres
um mehr als 2 mm ab (normal: 0.1–0.3 mm, höchstens 1.2 mm), erscheint
«Kamera verrutscht?» (Protokollspalte `kamera_verschiebung_mm`). Die
Steuerung kann die Warnung anzeigen.

## Nachtrag Idee 4 mit Modell v8 (11. Oktober 2026)

Mit dem grossen Modell v8 bringt die Feinanpassung nichts mehr, sie schadet
sogar leicht. Gemessen an Runde 3 (Durchschnittsscheibe ohne diese Bilder)
und am Test von vorne:

| | mit Feinanpassung | ohne |
|---|---|---|
| Runde 3, v8 mit Mehrfachauswertung: Feld richtig | 129 von 171 | **132 von 171** |
| Runde 3: Fehler Median | 1.6 mm | **1.5 mm** |
| Test von vorne, weiss: Feld richtig / Median | 9 von 10 / 0.9 mm | **10 von 10 / 0.7 mm** |

Das Raster von v8 liegt also schon so genau, dass die Feinanpassung es eher
verschiebt als verbessert. Sie ist deshalb seit v8 ausgeschaltet
(`detection.refine: false`). Der Code bleibt, falls ein späteres Modell oder
eine andere Kamera sie wieder braucht.

## Ergebnis Idee 1: Mehrfachauswertung (10. Oktober 2026)

Der Ausschnitt um die Scheibe wird mehrmals leicht verschoben und vergrössert
ausgewertet (Einstellung `model.tta`, Befehl `auswerten --tta 5`). Für die
Referenzpunkte zählt der Median, gleiche Spitzen werden gemittelt. Eine
Spitze, die schon die normale Auswertung findet, geht dabei nie verloren.
Gemessen mit Modell v6, Feinanpassung an:

| | ohne (1×) | mit 5 Varianten |
|---|---|---|
| Runde 2 (99 Würfe, v6 nie gesehen): Spitze gefunden | 55 von 99 | **61 von 99** |
| Runde 2: Fehler Median / Mittel | 3.7 / 4.5 mm | 3.6 / 4.5 mm |
| Runde 2: Feld richtig | 48.5 % | **52.5 %** |
| Runde 2: zusätzliche Kandidaten | 18 | 27 |
| Test von vorne, schwarz: gefunden / Median / Feld | 10 / 1.4 mm / 9 | 10 / 1.5 mm / 9 |
| Test von vorne, weiss: gefunden / Median / Feld | 9 / 1.3 mm / 8 | 9 / 1.3 mm / 8 |
| Zeit pro Bild (Modell n, Prozessor) | 59 ms | 164 ms |

Die Mehrfachauswertung findet bei schwierigen Ansichten mehr Spitzen und
schadet von vorne nicht. Genauer wird die einzelne Spitze dadurch kaum. Die
zusätzlichen Kandidaten sind zweite Vorschläge neben der richtigen Spitze.

**Runde 3 (11.10.2026):** Auf 39 leeren Scheiben entstand auch mit
Mehrfachauswertung kein einziger falscher Treffer. Mit v8 stieg der Anteil
richtiger Felder von 71 auf 75 %, mit v7 von 69 auf 73 %. Seither ist sie
eingeschaltet (`tta: 5`, auf der Grafikkarte 91 statt 28 ms pro Bild). Ohne
Grafikkarte bleibt sie aus (`config/prozessor.yaml`).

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
| (erledigt) | 4 Feinanpassung mit Durchschnittsscheibe | Claude | – |
| B | 5 Feldwahrscheinlichkeit, 1 Testzeit-Augmentation, 9 Annotationsgenauigkeit | Claude, ich (9) | A |
| C | 4 Feinanpassung mit Farben, 10 Labels nachschärfen, 7 Kamerakalibrierung | Claude, ich (7, 10) | A |
| D | 2 Referenzbild und Differenzbild, 1 Mehrbild-Messung | Claude, ich (Aufnahmen mit leerem Bild vor jedem Wurf) | A |
| E | 3 mehr Referenzpunkte (v6), dazu Runden mit neuen Trainingsbildern und 8 | Claude, ich | A, D |
| ~~F~~ | ~~6 LCD auslesen~~: gestrichen | – | – |

Nach jedem Schritt: Messung am Testsatz, Eintrag in `docs/Modelle.md`
bzw. hier. Was nichts bringt, fliegt wieder raus.
