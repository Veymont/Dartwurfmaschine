# So funktioniert die KI

Diese Erklärung ist für meine Maturaarbeit geschrieben. Sie beschreibt, was die
KI im Kamera-Teil macht, wie sie gelernt hat und wie aus ihrem Ergebnis die
Abweichung eines Wurfs wird.

## 1. Die Aufgabe

Die Kamera liefert nach jedem Wurf ein Foto. Die KI soll darin 10 Arten von
Punkten finden:

- 8 **Referenzpunkte** auf dem äusseren Rand des Doppelrings, jeweils genau
  auf einer Grenze zwischen zwei Segmenten (`cal_1` bis `cal_8`)
- die **Bullmitte** (`bull`)
- die **Dartspitze**, genauer die Stelle, wo der Dart in die Scheibe eintritt
  (`tip`)

Mehr muss die KI nicht können. Alles Weitere, also welches Feld getroffen
wurde und wie weit der Treffer vom Ziel entfernt ist, ist reine Geometrie und
wird klassisch berechnet (Abschnitt 6).

## 2. Was ein neuronales Netz ist

Ein Foto ist für den Computer eine Tabelle aus Zahlen: Jeder Bildpunkt hat
einen Rot-, Grün- und Blauwert. Ein neuronales Netz ist eine sehr lange
Rechenvorschrift, die aus diesen Zahlen eine Antwort berechnet, hier: «An
Position (412, 318) liegt mit 97 % Sicherheit die Bullmitte».

Das Netz besteht aus vielen **Schichten**. Jede Schicht schiebt kleine Filter
(z. B. 3×3 Bildpunkte) über das Bild und berechnet an jeder Stelle eine
gewichtete Summe. Die ersten Schichten reagieren auf einfache Muster wie
Kanten oder Farbübergänge. Spätere Schichten setzen diese zu komplexeren
Mustern zusammen, z. B. «schwarz-weisse Segmentgrenze trifft auf roten Ring».
Man nennt solche Netze **Faltungsnetze** (Convolutional Neural Networks).

Die Gewichte der Filter sind die **Parameter** des Netzes. YOLO26n, mit dem
ich angefangen habe, hat rund 2,6 Millionen davon, YOLO26x (ab Modell v8)
rund 59 Millionen. Am Anfang sind sie (fast) zufällig, die richtigen Werte
findet das Netz beim Training selbst.

## 3. Keypoints als Objekte

Für das Finden von Objekten in Bildern gibt es sehr ausgereifte Netze, die
Objekterkenner. Sie zeichnen um jedes gefundene Objekt ein Rechteck (eine
«Box») und sagen, was es ist, z. B. «Hund» oder «Auto».

Die Idee von DeepDarts (McNally et al., 2021) ist, jeden gesuchten Punkt als
**winziges Objekt** zu behandeln: ein kleines Quadrat (2,5 % der Bildbreite)
mit dem Punkt in der Mitte. Der Objekterkenner lernt dann zum Beispiel die
Klasse «cal_1» zu finden. Der Mittelpunkt der gefundenen Box ist die gesuchte
Position. So lässt sich ein bewährter Objekterkenner ohne Umbau für die
Dartscheibe verwenden.

## 4. YOLO26

YOLO heisst «You Only Look Once»: Das Netz betrachtet das ganze Bild in einem
einzigen Durchgang und sagt für viele Stellen gleichzeitig voraus, ob dort ein
Objekt ist, welche Klasse es hat und wo genau die Box liegt. Das ist schnell
genug für einen gewöhnlichen Prozessor.

Ich verwende **YOLO26** von Ultralytics. Bis Modell v7 war es die kleinste
Variante «n», ab Modell v8 die grösste Variante «x». Sie ist deutlich
genauer (siehe `docs/Modelle.md`), braucht aber für flüssiges Arbeiten eine
Grafikkarte: ca. 28 ms pro Bild auf der RTX 4090 statt ca. 0.8 s auf dem
Prozessor. Eine Besonderheit von YOLO26 ist, dass es «NMS-frei» arbeitet: Frühere
YOLO-Versionen fanden dasselbe Objekt oft mehrfach und brauchten danach einen
Aufräumschritt (Non-Maximum Suppression). YOLO26 lernt direkt, jedes Objekt
nur einmal zu melden. Die Ausgabe sind höchstens 300 Kandidaten mit je
Box, Sicherheit und Klasse.

## 5. Wie das Netz lernt

### Trainingsdaten

Zum Lernen braucht das Netz Beispiele mit der richtigen Antwort. Wir
verwenden den öffentlichen **DeepDarts-Datensatz**: 16'050 Fotos von
Dartscheiben, bei denen von Hand markiert wurde, wo 4 Referenzpunkte und
die Dartspitzen liegen. Die 5 zusätzlichen Referenzpunkte berechnet unser
Programm aus den 4 markierten Punkten (Abschnitt 6), ohne neues Markieren.

Die Bilder sind in drei Teile getrennt:

| Teil | Bilder | Wozu |
|---|---|---|
| Training | 12'830 | Daraus lernt das Netz. |
| Validierung | 1'070 | Nach jeder Runde wird geprüft, wie gut das Netz ist. Das beste Netz wird behalten. |
| Test | 2'150 | Erst ganz am Schluss, für die ehrliche Endnote. Das Netz hat diese Bilder nie gesehen. |

Die Fotos einer Aufnahmesitzung liegen immer im selben Teil. Sonst könnte das
Netz beim Test fast gleiche Bilder wiedererkennen und wäre scheinbar besser,
als es ist.

### Fehlermass und Lernschritt

Das Netz macht für ein Trainingsbild eine Vorhersage. Ein **Fehlermass**
(Loss) misst, wie falsch sie ist: Liegt die Box daneben, wird die falsche
Klasse vorhergesagt, fehlt ein Punkt? Dann wird mit dem
**Gradientenverfahren** berechnet, in welche Richtung jeder der 2,4 Millionen
Parameter ein kleines Stück verändert werden muss, damit der Fehler kleiner
wird. Dieser Schritt wird für Gruppen von 32 Bildern wiederholt. Ein Durchgang
durch alle Trainingsbilder heisst **Epoche**. Wir trainieren 60 Epochen, das
sind rund 24'000 Lernschritte.

### Transferlernen

Das Netz startet nicht bei null. Ultralytics hat es bereits auf dem
COCO-Datensatz (Alltagsfotos mit 80 Objektarten) trainiert. Es kennt also
schon Kanten, Formen und Farben. Wir trainieren es weiter auf Dartscheiben.
Das geht viel schneller und braucht weniger Bilder.

### Datenaugmentation

Damit das Netz nicht einzelne Fotos auswendig lernt, wird jedes Bild bei
jedem Durchgang leicht verändert: heller oder dunkler, andere Farbsättigung,
etwas grösser oder kleiner, verschoben, um bis zu 5° gedreht, leicht schräg.
Manchmal werden vier Bilder zu einem Mosaik zusammengesetzt.

**Nicht** gespiegelt wird: Eine gespiegelte Dartscheibe hat eine falsche
Zahlenfolge. Der Punkt «Grenze 5/20» läge dann bei «20/1», und das Netz würde
die Punkte verwechseln lernen.

### Überanpassung

Ein Netz kann die Trainingsbilder irgendwann auswendig können, wird aber auf
neuen Bildern nicht besser oder sogar schlechter. Das heisst
**Überanpassung** (Overfitting). Deshalb wird nach jeder Epoche auf den
Validierungsbildern gemessen und das Netz mit dem besten Validierungsergebnis
behalten (`best.pt`).

## 6. Von den Punkten zum Treffer

### Homographie

Die Kamera sieht die Scheibe schräg, ein Kreis erscheint als Ellipse. Für
Punkte auf einer Ebene, und die Scheibe ist eine Ebene, gibt es eine exakte
Umrechnung zwischen Bild und Scheibe, die **Homographie**:

$$
\begin{pmatrix} x' \\ y' \\ w \end{pmatrix} = H \begin{pmatrix} u \\ v \\ 1 \end{pmatrix},
\qquad x = \frac{x'}{w}, \quad y = \frac{y'}{w}
$$

Dabei sind (u, v) die Bildkoordinaten in Pixeln, (x, y) die
Scheibenkoordinaten und H eine 3×3-Matrix mit 8 unbekannten Zahlen. Jeder
Referenzpunkt liefert 2 Gleichungen, also reichen 4 Punkte, um H zu bestimmen.
Wir haben 9. Die überzähligen Punkte machen das Ergebnis genauer und erlauben
es, Fehlerkennungen zu erkennen.

### Normierte Scheibenkoordinaten

Die Lage der Referenzpunkte auf der Scheibe ist bekannt, ohne etwas zu messen:
Die 8 Randpunkte liegen per Definition auf Radius 1 (Aussenkante Doppelring),
und ihr Winkel folgt aus der Segmentfolge (alle 18° eine Grenze). Die
Bullmitte ist (0, 0). Darum kommt die ganze Rechnung ohne Millimeterangaben
aus. Erst für die Ausgabe in mm wird mit dem gemessenen Radius multipliziert.

### RANSAC

Wenn die KI einen Punkt falsch erkennt, z. B. weil der Dart ihn verdeckt,
würde das H verfälschen. Das Verfahren **RANSAC** (Random Sample Consensus)
wählt deshalb wiederholt zufällig 4 Punkte aus, berechnet daraus H und zählt,
wie viele der übrigen Punkte dazu passen. Die Lösung mit den meisten
passenden Punkten gewinnt. Punkte, die nicht passen, werden verworfen und im
Kontrollbild rot markiert.

### Feld und Abweichung

Mit H wird die Dartspitze in Scheibenkoordinaten umgerechnet. Aus Radius und
Winkel folgt das Feld, z. B. T20. Die Abweichung zum Ziel ist die Differenz
der Koordinaten. Weil die Scheibe in jedem Bild neu erkannt wird, darf die
Kamera zwischen den Würfen verrutschen.

## 7. Zwei Durchgänge

Die Trainingsbilder von DeepDarts sind Ausschnitte, auf denen die Scheibe
fast das ganze Bild füllt. Ein Webcam-Bild zeigt dagegen viel Umgebung. Darum
arbeitet das Programm in zwei Durchgängen:

1. Das ganze Kamerabild wird auf 800×800 Pixel verkleinert. Die KI findet die
   Scheibe grob.
2. Aus den gefundenen Punkten wird ein Ausschnitt um die Scheibe berechnet,
   gleich gross wie bei den Trainingsbildern. Dieser wird in voller Auflösung
   noch einmal ausgewertet.

## 7b. Zweitmeinung: die Farbprüfung

Zusätzlich zur KI gibt es eine einfache Prüfung ohne KI, die nur die Farben
der Scheibe auswertet. Die Farben folgen festen Regeln: Segmente wie die 20
haben schwarze Single-Felder und rote Doppel- und Triple-Felder, Segmente wie
die 1 cremefarbene Single-Felder und grüne Ringe. Unterschieden werden die
Farben im HSV-Farbraum (Farbton, Sättigung, Helligkeit), weil das robuster
gegen Lichtänderungen ist als die Rot-, Grün- und Blauwerte.

- **Rasterprüfung:** Die Scheibe wird mit der Homographie entzerrt. An 80
  Stellen (20 Segmente × 4 Ringe) wird verglichen, ob die Farbe zum Raster
  passt. Auf allen 179 annotierten Bildern passten im Mittel 99 %. Ein um ein
  Segment verdrehtes Raster ergab 0 %, ein 8 % zu grosses ca. 50 %. Ein falsch
  erkanntes Raster fällt also sofort auf.
- **Feldprüfung:** Auf einem kleinen Kreis um den Treffer wird die Farbe des
  getroffenen Feldes bestimmt und mit dem berechneten Feld verglichen.
  «Schwarz» direkt neben dem Treffer zählt dabei nicht als Beweis, weil auch
  der Dartschaft und die Schatten der Stege dunkel sind.

**Wie zuverlässig?** Bei 117 Würfen mit bekanntem Feld gab es keinen
einzigen Fehlalarm («passt nicht»), 13 Mal «unsicher». Bei absichtlich
falschem Feld erkennt die Prüfung einen falschen Ring fast immer, ein
falsches Nachbarsegment aber nur in etwa 40 % der Fälle und sagt in 12 %
fälschlich «passt». Deshalb gilt: Die Farbprüfung ist **nur eine
Zweitmeinung**. Sie ändert nie das Ergebnis der KI, sondern schreibt einen
Hinweis ins Protokoll und ins Kontrollbild. Je nach Blickwinkel werfen die
Stege Schatten auf das Nachbarfeld, und Licht oder Spiegelungen können die
Farben verfälschen.

## 7c. Feldwahrscheinlichkeit

Jede Messung hat einen kleinen Fehler. Liegt ein Treffer nahe an einer
Feldgrenze, kann er deshalb auch im Nachbarfeld liegen. Statt nur «T20» gibt
das Programm darum an, wie wahrscheinlich jedes Feld ist, z. B. «T20 62 %,
S20 38 %».

Gerechnet wird so: Der wahre Treffer liegt vermutlich in der Nähe des
gemessenen Punktes, verteilt wie eine Glockenkurve (Normalverteilung) mit
einer typischen Abweichung σ pro Richtung. Das Programm legt ein feines Raster
von 41 × 41 Punkten über ±3σ um den gemessenen Punkt, gewichtet jeden Punkt
mit der Glockenkurve und zählt, wie viel Gewicht in welches Feld fällt.

σ = 1.3 mm habe ich aus Runde 3 bestimmt (Modell v8, Bilder, die es nie
gesehen hat): Mit diesem Wert stimmen die Wahrscheinlichkeiten am besten mit
den echten Feldern überein. Die Probe: Bei 117 von 134 Würfen war das
Programm zu mindestens 95 % sicher, davon waren 99 % richtig. Liegt die
Wahrscheinlichkeit des gemessenen Feldes unter 80 %, gibt es den Hinweis
«Feld unsicher».

## 7d. Überwachung der Kamera

An der Maschine steht die Kamera fest. Das erkannte Raster sollte deshalb
von Wurf zu Wurf fast gleich bleiben: In Runde 3 schwankte es bei fester
Kamera um 0.1–0.3 mm, höchstens um 1.2 mm. Das Programm vergleicht jedes
Raster mit dem ersten der Sitzung. Weicht es um mehr als 2 mm ab, erscheint
die Warnung «Kamera verrutscht?». Dann ist entweder die Kamera verrutscht
(Halterung prüfen) oder die Scheibe in diesem Bild falsch erkannt worden
(Wurf prüfen). Die Messung selbst bleibt richtig, solange die Scheibe richtig
erkannt wird, weil das Raster in jedem Bild neu bestimmt wird.

## 8. Ausführen auf Prozessor und Grafikkarte

Trainiert wird mit PyTorch auf der Grafikkarte (RTX 4090). Für den Einsatz
wird das Netz ins Format **ONNX** exportiert, eine Datei mit allen Schichten
und Parametern. Diese Datei läuft auf verschiedenen Wegen:

- **OpenCV** oder **ONNX Runtime** auf jedem gewöhnlichen Prozessor.
- **DirectML** (über ONNX Runtime) auf jeder Grafikkarte unter Windows, auch
  auf der eingebauten Grafik eines Laptops.

Mit der Einstellung `backend: auto` misst das Programm beim Start kurz jedes
Gerät und nimmt das schnellste. Auf meinem PC sind das mit Modell v8 pro
Durchgang: RTX 4090 13 ms, Prozessor 308 ms, eingebaute Intel-Grafik 714 ms.
Die eingebaute Grafik ist hier also langsamer als der Prozessor, bei neueren
Laptops kann das anders sein. Würde ein Bild mit Mehrfachauswertung länger
als 1 s dauern, schaltet das Programm sie aus.

## 9. Ergebnisse

### Erstes Modell (4. Oktober 2026)

YOLO26n, trainiert auf den 12'830 DeepDarts-Trainingsbildern. Das Training
hörte nach 57 Epochen von selbst auf (55 Minuten auf der RTX 4090), weil sich
das Modell 20 Epochen lang nicht mehr verbessert hatte.

Gemessen auf den **Testbildern**, die das Modell nie gesehen hat, mit dem
exportierten ONNX-Modell und OpenCV auf dem Prozessor:

| | D1 (2000 Bilder, frontal, Handy) | D2 (150 Bilder, verschiedene Winkel, Spiegelreflexkamera) |
|---|---|---|
| Scheibe erkannt | 100 % | 100 % |
| Fehler der Referenzpunkte | 0.8 Pixel | 1.3 Pixel |
| Dartspitzen gefunden | 94.7 % | 89.6 % |
| Fehler gefundener Dartspitzen, Mittel / Median | 1.1 / 0.9 mm | 1.3 / 1.1 mm |
| Punktzahl im Bild richtig (PCS) | 89.0 % | 69.3 % |
| PCS im DeepDarts-Paper | 94.7 % | 84.0 % |
| Zeit pro Bild (Intel i9-13900K) | 28 ms | 26 ms |

**Einordnung:** Die Lage der Punkte wird sehr genau bestimmt (rund 1 mm).
Die Gesamtpunktzahl (PCS) ist schlechter als im Paper, weil das Modell
Dartspitzen übersieht, vor allem in Bildern mit 3 Darts, die sich gegenseitig
verdecken. Bei der Dartwurfmaschine steckt immer nur **ein** Dart. Für Bilder
mit genau einem Dart:

| | D1 (673 Bilder) | D2 (17 Bilder) |
|---|---|---|
| Dartspitze gefunden | 97.3 % | 100 % |
| Punktzahl richtig | 96.4 % | 100 % |

Mit einer tieferen Mindestsicherheit (0.1 statt 0.25) findet das Modell bei
D1 99.1 % der einzelnen Darts, meldet aber in etwa 1.6 % der Bilder
zusätzlich eine falsche Spitze.

### Experiment: Wie gross muss die Scheibe im Bild sein?

Die DeepDarts-Bilder sind Ausschnitte, auf denen die Scheibe fast das ganze
Bild füllt. Auf einem Webcam-Bild ist sie kleiner. Um das zu prüfen, wurden
die Testbilder verkleinert in ein Full-HD-Bild (1920×1080) gesetzt
(`auswerten --verkleinern`). Angegeben ist der Durchmesser des Doppelrings
relativ zur Bildhöhe. Ergebnis für 300 D1-Testbilder:

| Doppelring / Bildhöhe | 70 % | 50 % | 40 % | 30 % |
|---|---|---|---|---|
| Scheibe erkannt, nur ganzes Bild | 100 % | 1 % | 0 % | 0 % |
| Scheibe erkannt, mit Suchfenstern | 100 % | 99.7 % | 100 % | 97.3 % |
| Dartspitzen gefunden, mit Suchfenstern | 94.3 % | 92.5 % | 93.0 % | 63.6 % |

Das Modell hatte nie eine kleine Scheibe gesehen und fand sie deshalb nicht.
Zwei Gegenmassnahmen:

1. **Suchfenster:** Findet der erste Durchgang keine Scheibe, sucht das
   Programm in quadratischen Ausschnitten weiter. Darin erscheint die Scheibe
   grösser (siehe Tabelle).
2. **Stärkere Grössenänderung beim Training:** Statt ±30 % werden die Bilder
   beim Training auf 25 % bis 175 % skaliert. Damit habe ich ein zweites
   Modell trainiert (80 Epochen, 1 h 22 min).

### Zweites Modell: stärkere Grössenänderung beim Training

Gleicher Versuch, beide Modelle mit Suchfenstern und zwei Durchgängen:

| Doppelring / Bildhöhe | 50 % | 40 % | 30 % | 25 % |
|---|---|---|---|---|
| Modell 1: Dartspitzen gefunden | 92.5 % | 93.0 % | 63.6 % | 0 % (Scheibe nicht erkannt) |
| Modell 2: Dartspitzen gefunden | 93.0 % | 93.0 % | **92.0 %** | **91.2 %** |
| Modell 2: Fehler der Dartspitzen, Mittel | 1.1 mm | 1.2 mm | 1.2 mm | 1.5 mm |
| Zeit pro Bild, Modell 1 / Modell 2 | 83 / 56 ms | 85 / 56 ms | 87 / 56 ms | 112 / 57 ms |

Auf den normalen DeepDarts-Testbildern sind beide Modelle etwa gleich gut
(Modell 2: D1 PCS 88.8 %, Spitzen gefunden 94.3 %, Fehler 1.1 mm; D2 PCS
62.7 %, 87.4 %, 1.3 mm). Bei D2 ist Modell 2 etwas schwächer, bei nur 150
Testbildern liegt der Unterschied aber im Bereich des Zufalls.

**Folgerung:** Die Datenaugmentation entscheidet darüber, ob das Modell mit
Webcam-Bildern überhaupt funktioniert. Modell 2 ist das Standardmodell
(`modelle/dartvision.onnx`). Es ist ausserdem schneller, weil es die Scheibe
meist schon im ganzen Bild findet und keine Suchfenster braucht.

**Empfehlung: Die Kamera so aufstellen, dass der Doppelring mindestens 30 %,
besser 40 % der Bildhöhe einnimmt.** Je grösser die Scheibe im Bild, desto
mehr Pixel stehen für die Dartspitze zur Verfügung.

Weitere Beobachtung: Auch stark schräge Ansichten (bis 60°) erkennt das
Modell zuverlässig. Die gezeichnete Softdart-Scheibe der virtuellen Kamera
erkennt es dagegen nicht. Sie sieht zu unecht aus. Wie gut es das echte
Toledo-301 erkennt, zeigen erst echte Fotos.

## 10. Grenzen

Siehe [Grenzen.md](Grenzen.md). Die wichtigsten Punkte:

- DeepDarts zeigt Steeldart-Scheiben. Das Toledo-301 ist ein Softdart-Board
  mit Lochraster und anderen Darts. Darum braucht es eigene Bilder zum
  Nachtrainieren.
- Die KI lernt nur, was in den Trainingsbildern vorkommt. Sehr schräge
  Kamerawinkel, ungewöhnliches Licht oder verdeckte Punkte können Fehler
  verursachen.
- Gemessen wird der Eintrittspunkt des Darts. Verdeckt der Dart diese Stelle
  selbst, wird die Messung ungenauer.

## Quellen

- William McNally, "DeepDarts Dataset", IEEE Dataport, June 12, 2021,
  doi:10.21227/05e7-xs69 (Trainings- und Testbilder, Lizenz CC BY 4.0).
- W. McNally, P. Walters, K. Vats, A. Wong, J. McPhee: «DeepDarts: Modeling
  Keypoints as Objects for Automatic Scorekeeping in Darts using a Single
  Camera», CVSports 2021, arXiv 2105.09880.
- Ultralytics YOLO26, <https://docs.ultralytics.com>.
- R. Hartley, A. Zisserman: *Multiple View Geometry in Computer Vision*,
  Cambridge University Press 2004 (Homographie).
- M. A. Fischler, R. C. Bolles: «Random Sample Consensus», Communications of
  the ACM 24(6), 1981 (RANSAC).
