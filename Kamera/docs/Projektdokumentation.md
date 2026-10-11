# Kontext für die Maturaarbeit: Kamerateil der Dartwurfmaschine

**Hinweis für eine KI, die dieses Dokument als Kontext erhält:** Dies ist die
vollständige, sachliche Dokumentation des Kamerateils meiner Maturaarbeit
«Dartwurfmaschine» (Stand 11. Oktober 2026). Sie beschreibt Ziel, Vorgehen in
zeitlicher Reihenfolge, alle wichtigen Entscheide mit Begründung, Daten,
Ergebnisse, Fehler und Irrwege, Grenzen und Quellen. Sie soll mir beim
Schreiben des Textes der Arbeit helfen. Alle Zahlen stammen aus eigenen
Messungen; die genauen Tabellen stehen in den genannten Dateien des
Repositories `github.com/Veymont/Dartwurfmaschine` (Ordner `Kamera/`). Die
Steuerung der Maschine (Arduino, Motoren, Korrekturrechnung) ist ein eigener
Teil im Ordner `Steuerung/` mit eigener Dokumentation.

**Arbeitsweise (wichtig für die Darstellung in der Arbeit):** Das Projekt ist
«vibe-coded». Den gesamten Code und die Dokumentation hat die KI Claude
(Anthropic, über Claude Code) geschrieben. Ich habe kaum
Programmiererfahrung. Mein Teil: Ziele und Anforderungen vorgeben, die
vorgeschlagenen Entscheide prüfen und freigeben (oder ablehnen), die Hardware
beschaffen, alle Fotos und Würfe aufnehmen, alle Bilder von Hand annotieren
und die Ergebnisse prüfen. Wo «ich» steht, ist das aus meiner Sicht als
Projektverantwortlicher formuliert.

---

## 1. Ziel und Aufgabe

Die Dartwurfmaschine wirft Darts auf eine Dartscheibe. Damit sie sich selbst
verbessern kann, muss sie wissen, wo jeder Dart gelandet ist. Die Aufgabe des
Kamerateils:

1. Die Dartscheibe im Kamerabild selbstständig erkennen.
2. Nach jedem Wurf bestimmen, wo der Dart in der Scheibe steckt.
3. Die Abweichung zum Zielpunkt relativ zur Scheibe ausgeben (in mm), dazu
   das getroffene Feld.

Die Steuerung rechnet aus dieser Abweichung aus, wie die Motoren der Maschine
verstellt werden müssen.

## 2. Ausgangslage und Hardware

| Was | Details |
|---|---|
| Dartscheibe | **Toledo-301**, elektronische Softdart-Scheibe mit Lochraster, breiten schwarzen Stegen, Zahlen auf runden Plättchen und LCD-Anzeige. Doppelring-Aussenkante nachgemessen: **340 mm** Durchmesser. |
| Darts | Softtip-Darts mit **weissen** und **schwarzen** Spitzen |
| Kamera | **Logitech StreamCam**: Full HD (1920×1080), bis 60 Bilder/s, Blickwinkel 78° diagonal, Autofokus (ausgeschaltet, Fokus fest auf 0, gemessen mit dem Befehl `kamera`) |
| Entwicklungs-PC | Intel i9-13900K, NVIDIA **RTX 4090** (24 GB), Windows 11 |
| Software | Python 3.12, OpenCV 5, Ultralytics YOLO26, PyTorch (Training), ONNX Runtime mit DirectML (Ausführung) |

## 3. Methode

### 3.1 Grundidee: Keypoints als Objekte (nach DeepDarts)

Statt die Scheibe mit klassischer Bildverarbeitung zu suchen (Kanten,
Farben), erkennt ein **neuronales Netz** (KI) im Bild 10 bestimmte Punkte:

- 8 Punkte auf der Aussenkante des Doppelrings, jeweils auf einer
  Segmentgrenze (z. B. «Grenze 5/20 oben»), dazu die Bullmitte. Das sind die
  **Referenzpunkte**.
- Den **Eintrittspunkt der Dartspitze**.

Jeder Punkt wird als winziges Objekt (Quadrat mit 2.5 % der Bildbreite) mit
eigener Klasse erkannt. Diese Idee stammt aus der wissenschaftlichen Arbeit
**DeepDarts** (McNally et al., 2021). Vorteil: Ein bewährter Objekterkenner
lässt sich ohne Umbau verwenden.

**Warum Deep Learning und nicht klassische Bildverarbeitung?** Entschieden am
4.10.2026: Klassische Verfahren (Farbschwellen, Kantensuche) sind empfindlich
auf Licht, Schatten und Perspektive. DeepDarts zeigte, dass die KI-Methode
mit einer einzigen Kamera funktioniert, und stellt einen grossen,
beschrifteten Datensatz frei zur Verfügung.

### 3.2 Das Netz: YOLO26

YOLO («You Only Look Once») von Ultralytics betrachtet das ganze Bild in
einem Durchgang. YOLO26 arbeitet «NMS-frei» (meldet jedes Objekt nur
einmal). Bis Modell v7 verwendete ich die kleinste Variante **YOLO26n**
(2.6 Millionen Parameter), ab v8 die grösste **YOLO26x** (59 Millionen).
Trainiert mit PyTorch auf der Grafikkarte, für den Einsatz ins Format ONNX
exportiert.

### 3.3 Von den Punkten zum Treffer: Homographie

Aus den erkannten Referenzpunkten berechnet OpenCV eine **Homographie**: eine
Abbildung, die die perspektivisch verzerrte Scheibe im Bild auf eine flache
Draufsicht zurückrechnet (Hartley & Zisserman). Falsch erkannte Punkte werden
mit **RANSAC** verworfen (Fischler & Bolles). Der Eintrittspunkt wird damit in
**normierte Scheibenkoordinaten** umgerechnet: (0, 0) = Bullmitte, Radius 1 =
Aussenkante des Doppelrings (170 mm), die 20 oben. Daraus folgen Feld,
Abweichung zum Ziel in mm und die Verschiebung zum ersten Wurf. Weil die
Scheibe in **jedem Bild neu** erkannt wird, darf die Kamera leicht
verrutschen.

### 3.4 Zwei Durchgänge

1. Das ganze Kamerabild (verkleinert auf 800×800) wird grob ausgewertet, um
   die Scheibe zu finden. Bei kleiner Scheibe wird zusätzlich in Ausschnitten
   gesucht.
2. Ein Ausschnitt um die Scheibe (gleiche Grösse wie in den Trainingsbildern)
   wird in voller Auflösung noch einmal ausgewertet. So sieht das Netz die
   Scheibe immer gleich gross.

### 3.5 Ergänzungen (eigene Entwicklungen im Projekt)

| Ergänzung | Was | Ergebnis / Status |
|---|---|---|
| **Mehrfachauswertung** (Testzeit-Augmentation) | Der Ausschnitt wird 5× leicht verschoben und vergrössert ausgewertet, Ergebnisse gemittelt | Runde 2 (v6): 55 → 61 von 99 Spitzen; Runde 3 (v8): 71 → 75 % Felder. Eingeschaltet. |
| **Farbprüfung** (Zweitmeinung) | Vergleicht die Farben der Scheibe (HSV) mit dem berechneten Raster und dem Feld | Raster: 99 % der Farbstichproben passen; ändert **nie** das Ergebnis der KI (Schatten und Dartschaft können täuschen), gibt nur Hinweise |
| **Feinanpassung des Rasters** | Raster wird mit einer gelernten «Durchschnittsscheibe» (Mittel aller Trainingsbilder, ECC-Verfahren) nachgeschoben | mit kleinem Modell: Raster 1.0–1.15 → 0.75–0.83 mm; mit v8 nicht mehr nützlich → **ausgeschaltet** |
| **Feldwahrscheinlichkeit** | z. B. «T20 62 %, S20 38 %», aus einer Normalverteilung mit σ = 1.3 mm (aus Runde 3 bestimmt) | bei ≥ 95 % Sicherheit waren 99 % der Felder richtig; Hinweis «Feld unsicher» unter 80 % |
| **Kameraüberwachung** | Warnung, wenn sich das Raster mehr als 2 mm gegenüber dem ersten Wurf verschiebt | normale Schwankung 0.1–0.3 mm |
| **Schärfewarnung** | Warnung bei unscharfen Bildern (Wackeln, Fokus) | aus dem Robustheitstest abgeleitet |
| **Automatische Gerätewahl** | misst beim Start Grafikkarte(n) und Prozessor und nimmt das Schnellste (DirectML läuft auf jeder Grafikkarte unter Windows) | RTX 4090: 13 ms pro Durchgang, Prozessor 308 ms, eingebaute Intel-Grafik 714 ms |

## 4. Daten

### 4.1 DeepDarts-Datensatz (fremd)

16'050 Fotos von Steeldart-Scheiben mit Beschriftung (McNally, IEEE
DataPort, CC BY 4.0): 12'830 Training, 1'070 Validierung, Rest Test (D1 und
D2). Sie liefern dem Netz das Grundwissen über Dartscheiben und Darts.

### 4.2 Eigene Bilder (alle von mir aufgenommen und von Hand annotiert)

| Ordner | Wann | Was | Bilder | Verwendung |
|---|---|---|---|---|
| `handy` | 5.10. | Handyfotos, schwarze Spitzen | 17 | Training ab v3 |
| `handy_weiss` | 5.10. | Handyfotos, weisse Spitzen, inkl. leere | 21 | Training ab v4 |
| `test_v4_schwarz`, `test_v4_weiss` | 6.10. | Webcam fast frontal, je 10 Würfe | 20 | **fester Test von vorne, nie trainiert** |
| `training_webcam1` | 6.10. | Webcam, links und vorne, 7 leer | 66 | Training ab v5 |
| `training_links1` (Runde 1) | 7.10. | 4 linke Positionen, 6 leer | 55 | zuerst Test für v5, dann Training ab v6 |
| `training_links2` (Runde 2) | 7.10. | 4 neue linke Positionen | 99 | zuerst Test für v6/v5, dann Training ab v7 |
| `training_links3` (Runde 3) | 11.10. | 5 neue linke Positionen, 39 leer | 210 | zuerst Test für v6/v7/v8, dann Training v9 |
| `test_final` (Schlusstest) | 11.10. | 1 Position wie an der Maschine, 20 weiss + 20 schwarz + 5 leer | 45 | **Schlusstest, nie trainiert** |

**Annotieren:** Pro Kameraposition 4 Referenzpunkte anklicken (die übrigen
berechnet das Programm), pro Bild den Eintrittspunkt der Spitze. Testbilder
immer **ohne** Vorschläge der KI annotiert, damit die «richtige Lösung»
unabhängig ist. Beim Aufnehmen tippte ich die selbst abgelesene Punktzahl ein
(nicht vom LCD). **Kontrolle der Annotationen:** Bei 358 von 359 Würfen passt
das aus der Annotation berechnete Feld zur abgelesenen Punktzahl.

**Training mit eigenen Bildern:** Pro annotiertem Bild entstehen zwei
Trainingsbilder (Ausschnitt um die Scheibe und ganzes Bild, für die beiden
Durchgänge). Die eigenen Bilder werden mehrfach wiederholt (6- bis 30-fach),
damit sie neben den 12'830 DeepDarts-Bildern ins Gewicht fallen (ca. 30 % der
Trainingsbilder pro Epoche). Die DeepDarts-Bilder bleiben dabei, damit das
Netz nichts vergisst.

### 4.3 Der «rollende Test»

Ab dem 7.10.2026 galt: Jede neue Aufnahmerunde wird **zuerst als Test** für
das aktuelle Modell verwendet (es hat diese Bilder nie gesehen), und **erst
danach** ins Training aufgenommen. So wird jedes Modell ehrlich an neuen
Bildern gemessen, und gleichzeitig wächst der Trainingsdatensatz.

## 5. Chronologie

| Datum | Schritt | Ergebnis / Erkenntnis |
|---|---|---|
| 4.10. | Plan freigegeben, Einrichtung (uv, Python), DeepDarts umgewandelt | |
| 4.10. | **v1** (YOLO26n, DeepDarts, 57 Epochen, 55 min) | sehr genau auf DeepDarts, findet aber kleine Scheiben nicht (bei 25 % Bildhöhe 0 %) |
| 4.10. | **v2** (stärkere Grössenänderung beim Training, 80 Epochen, 1 h 22) | kleine Scheiben: 91 % statt 0 % |
| 5.10. | Test mit 17 Handyfotos des Toledo-301 | v2 erkennt das Toledo-301 **gar nicht**: Es sieht anders aus als Steeldart-Scheiben |
| 5.10. | **v3** (+17 Handyfotos schwarz) | erkennt die Scheibe zuverlässig; weisse Spitzen kaum (5 von 16) |
| 5.10. | **v4** (+21 Handyfotos weiss) | beide Farben |
| 6.10. | Webcam eingerichtet, Fokus gemessen; erster Webcam-Test (20 Würfe von vorne) | v4 findet nur 3–4 von 10 Spitzen: Webcam-Bilder sehen anders aus als Handyfotos |
| 6.10. | **v5** (+66 Webcam-Bilder) | 20 von 20 Spitzen, Median 1.6–1.8 mm, 18 von 20 Feldern |
| 6.10. | Verbesserungsplan (10 Ideen), Farbprüfung, Feinanpassung | LCD auslesen gestrichen («Schummeln») |
| 7.10. | Runde 1 (49 Würfe, 4 linke Positionen) mit v5 | 44 von 49 Spitzen, 86 % Felder, keine falschen Treffer auf leeren Scheiben |
| 7.10. | **v6** (+55), Runde 2 (99 Würfe) | v6 55 von 99 (v5: 48); Einbruch bei einer Position mit «langen Darts» (Spitze auf Schaft oder Flight gesetzt) |
| 7.10. | **v7** (+99) | erster Versuch brach nach 21 Epochen ab (falsches Abbruchkriterium) → Option «kein frühes Abbrechen» |
| 10.10. | Analyse: Engpass ist die Spitze, nicht das Raster; Mehrfachauswertung; Grössen gemessen | Entscheid: grösstes Modell, das in 24 GB passt |
| 10./11.10. | **v8** (YOLO26x, alles in einem Lauf, 100 Epochen, 12.7 h) | von vorne 20 von 20 Feldern; DeepDarts D1 94.2 % (Paper: 94.7 %) |
| 11.10. | Runde 3 (171 Würfe, 5 Positionen, 39 leer) | v8 75–77 % Felder, v7 73 %, v6 61 %; gute Positionen 91 %; weiss 85 %, schwarz 70 % |
| 11.10. | **v9** (v8 + Runde 3, 30 Epochen, 3.8 h) | |
| 11.10. | Feinanpassung aus, Projekt aufgeteilt (Kamera/Steuerung), Gerätewahl, Feldwahrscheinlichkeit, Kameraüberwachung, Lernkurve | |
| 11.10. | **Schlusstest** (40 Würfe, 5 leer) | **v9: 40 von 40 Feldern, Median 1.2 mm**; v8: 36 von 40 |
| 11.10. | Robustheitstest und Prüfbericht | Unschärfe ist die grösste Schwachstelle → Schärfewarnung |

## 6. Modellversionen und Lernkurve

| Version | Grundlage | Netz | eigene Trainingsbilder | Training |
|---|---|---|---|---|
| v1 | COCO-Gewichte | YOLO26n | 0 | 57 Epochen, 55 min |
| v2 | COCO | n | 0 | 80 Epochen, 1 h 22 |
| v3 | v2 | n | 17 | 30 Epochen, 29 min |
| v4 | v3 | n | 38 | 30 Epochen, 31 min |
| v5 | v4 | n | 104 | 30 Epochen, 37 min |
| v6 | v5 | n | 159 | 30 Epochen, 39 min |
| v7 | v6 | n | 258 | 30 Epochen |
| v8 | COCO | **YOLO26x** | 258 | 100 Epochen, 12.7 h |
| **v9** | v8 | x | 468 | 30 Epochen, 3.8 h |

Alle Versionen mit denselben Einstellungen neu gemessen (Felder richtig,
sicherste Spitze pro Bild, ohne Mehrfachauswertung):

| Version | Schlusstest | Runde 3 | Test von vorne | DeepDarts D1 (Punktzahl im Bild) |
|---|---|---|---|---|
| v1 | 0 % | 0 % | 0 % | 89.4 % |
| v2 | 0 % | 0 % | 0 % | 89.2 % |
| v3 | 18 % | 12 % | 30 % | 89.4 % |
| v4 | 25 % | 16 % | 30 % | 87.4 % |
| v5 | 48 % | 37 % | 90 % | 86.2 % |
| v6 | 65 % | 57 % | 85 % | 87.8 % |
| v7 | 72 % | 70 % | 75 % | 89.0 % |
| v8 | 90 % | 72 % | 100 % | 94.2 % |
| v9 | **100 %** | (trainiert) | 100 % | 94.4 % |

![Lernkurve](bilder/lernkurve.png)

**Interpretation:**
- Ohne Bilder meines Boards (v1, v2) erkennt das Netz das Toledo-301 nicht,
  obwohl es DeepDarts sehr gut kann. **Eigene Daten sind entscheidend.**
- Bilder derselben Kamera wie im Einsatz (Webcam) bringen viel mehr als
  Handyfotos (Sprung bei v5).
- Jede neue Kameraperspektive braucht eigene Trainingsbilder (Runde 2).
- Das grössere Netz (v8 gegenüber v7, gleiche Daten) ist auf allen Tests
  besser.
- Mehr eigene Daten aus schwierigen Ansichten (v9) schliessen die letzten
  Lücken.

## 7. Schlussergebnis

**Schlusstest** (`test_final`): Kamera ca. 30° von links, 10–20 cm unter der
Bullmitte, Doppelring knapp die Hälfte der Bildhöhe; 20 weisse und 20
schwarze Würfe, 5 leere Scheiben; nie trainiert, ohne KI annotiert.

| | v8 | **v9 (Standard)** |
|---|---|---|
| Würfe gemessen | 37 von 40 | **40 von 40** |
| Feld richtig | 36 von 40 | **40 von 40** |
| Fehler der Spitze, Median / Maximum | 1.1 / 5.0 mm | **1.2 / 4.7 mm** |
| falsche Treffer auf leeren Scheiben | 0 von 5 | **0 von 5** |

![Schlusstest: alle Treffer](bilder/schlusstest_treffer.png)

![Kontrollbild eines Wurfs](bilder/kontrollbild_schlusstest.jpg)

**Statistische Einordnung:** 40 von 40 heisst nicht «nie falsch». Mit 95 %
Sicherheit liegt der Anteil richtiger Felder über 91 % (Clopper-Pearson).
Weil mit dem Schlusstest auch zwischen v8 und v9 gewählt wurde, ist er für v9
nicht mehr ganz unabhängig. Der Messfehler (Median 1.2 mm) liegt in der
Grössenordnung meiner eigenen Annotationsgenauigkeit (ca. 1 mm) und des
Lochrasters der Softdart-Scheibe.

**Weitere Kennzahlen:**
- DeepDarts-Testbilder (fremde Scheiben): D1 94.4 %, D2 78.7 % Punktzahl im
  Bild richtig (DeepDarts-Paper: 94.7 / 84.0 %).
- Rechenzeit: ca. 0.1 s pro Bild auf der RTX 4090 (mit Mehrfachauswertung),
  ca. 0.8 s auf dem Prozessor.

## 8. Wichtige Entscheide und Begründungen

| Entscheid | Begründung | Datum |
|---|---|---|
| Deep Learning statt klassischer Bildverarbeitung | robuster gegen Licht und Perspektive; DeepDarts als erprobte Grundlage mit freiem Datensatz | 4.10. |
| Normierte Scheibenkoordinaten, Raster in jedem Bild neu | unabhängig von Kameraposition und Massstab; Kamera darf verrutschen | 4.10. |
| DeepDarts beim Nachtrainieren immer mittrainieren | sonst «vergisst» das Netz sein Grundwissen; Kontrolle mit DeepDarts-Testbildern | 5.10. |
| Beide Spitzenfarben aufnehmen | v3 kannte nur schwarz und fand weisse Spitzen kaum: Farbe überträgt sich schlecht | 5.10. |
| Fokus fest, Autofokus aus | Autofokus würde bei Bewegung und Vibration nachstellen; Fokus 0 war messbar am schärfsten | 6.10. |
| **LCD der Scheibe nie verwenden** | wäre «Schummeln»: die Kamera soll selbst messen | 6./7.10. |
| Farbprüfung nur als Zweitmeinung | Schatten der Stege und der Dartschaft können die Farbe täuschen; bei falschem Nachbarsegment nur ca. 40 % erkannt | 6.10. |
| Testbilder ohne KI-Vorschläge annotieren | sonst bestätigt die «richtige Lösung» die KI selbst | 6.10. |
| Rollender Test | jedes Modell an unbekannten Bildern messen und den Datensatz trotzdem wachsen lassen | 7.10. |
| Beim Weitertrainieren kein frühes Abbrechen, letzte Epoche nehmen | das Abbruchkriterium misst nur an DeepDarts-Bildern, nicht an meinem Board | 7.10. |
| Mehrfachauswertung einschalten | mehr Spitzen an schwierigen Positionen, keine falschen Treffer auf leeren Scheiben | 10./11.10. |
| Grösstes Modell (YOLO26x) | Spitze war der Engpass; 24 GB reichen; Rechenzeit unter 1 s auch ohne Grafikkarte | 10.10. |
| Feinanpassung ausschalten | mit v8 ohne sie genauer (132 statt 129 Felder in Runde 3) | 11.10. |
| **Weisse Spitzen** für die Maschine | Runde 3: 85 % gegen 70 % richtige Felder; für das Auge heller vor dem dunklen Lochraster; Runde 1 (altes Modell) zeigte das Gegenteil, war aber kleiner | 11.10. |
| Kameraposition: ca. 30° von links, leicht von unten, Doppelring 40–50 % der Bildhöhe | beste Positionen in Runde 3 (91 %); weit weg (25 %) oder sehr steil deutlich schlechter | 11.10. |
| Sicherheitsschwelle 0.05 für die Spitze | tiefere Schwelle brachte im Schlusstest nichts; leere Scheiben bleiben sauber | 11.10. |

## 9. Fehler, Irrwege und was ich daraus gelernt habe

- **Ein Modell, das DeepDarts perfekt kann, erkennt mein Board nicht** (v2).
  Lehre: Trainingsdaten müssen dem Einsatz ähnlich sein.
- **Handyfotos ≠ Webcam-Bilder** (v4 nur 3–4 von 10 Spitzen auf der Webcam).
- **Ideales Farbmodell für die Feinanpassung:** wollte das Raster um 7–8 mm
  verkleinern, weil das Toledo-301 breite schwarze Stege hat. Ersetzt durch
  eine aus meinen Bildern gelernte Durchschnittsscheibe.
- **Frühes Abbrechen beim Training** (v7): Das Kriterium mass an
  DeepDarts-Bildern und brach das Lernen meiner Bilder zu früh ab.
- **Lange Darts** (Runde 2, Position 4): Bei flacher Ansicht setzte das
  Modell die Spitze auf den Schaft oder den Flight. Erst Bilder aus solchen
  Ansichten (v7) lösten das.
- **Feinanpassung auf fremden Scheiben:** verfälschte die DeepDarts-Messung
  (2.1 statt 1.2 mm). Für fremde Scheiben ausschalten.
- **Eine Schwelle wirkte nicht** wie gedacht (interne Schwelle 0.05), beim
  Schlusstest entdeckt und behoben.
- **Windows Smart App Control** blockierte das Python-Startprogramm; gelöst
  durch Ausschalten (mein Entscheid).
- **Spitzenfarbe beim Aufnehmen vergessen umzuschalten** (Schlusstest):
  nachträglich in der Datei korrigiert, Original aufbewahrt.

## 10. Grenzen und Prüfbericht (Kurzfassung)

Ausführlich in `docs/Pruefbericht.md` und `docs/Grenzen.md`.

- **Unschärfe** ist die grösste Schwachstelle: ab ca. 10 Pixel
  Bewegungsunschärfe wird die Scheibe nicht mehr erkannt → Warnung «Bild
  unscharf», Kamera vibrationsarm montieren, nach dem Wurf kurz warten.
- **Kleine Scheibe** im Bild (unter ca. 30 % der Bildhöhe) und **neue
  Perspektiven** kosten Genauigkeit.
- **Mehrere Darts** gleichzeitig in der Scheibe: noch nicht mit echten Bildern
  geprüft; Option, alte Darts zu übergehen, ist eingebaut.
- Licht (50–150 %), Schatten und leichtes Verdrehen der Kamera sind
  unkritisch (Robustheitstest).
- Bei zu starken Störungen misst das Programm nicht, statt falsch zu messen:
  in allen Tests **kein einziger falscher Treffer auf leeren Scheiben**.

![Robustheitstest](bilder/robustheit.png)

## 11. Abbildungen im Repository (`Kamera/docs/bilder/`)

| Datei | Inhalt |
|---|---|
| `lernkurve.png` | Lernkurve aller Versionen v1–v9 mit eigenen Trainingsbildern und Modellgrösse |
| `schlusstest_treffer.png` | Draufsicht: alle 40 Würfe des Schlusstests, annotiert gegen gemessen |
| `kontrollbild_schlusstest.jpg` | Kontrollbild des Programms für einen Wurf: Kamerabild mit Raster, Draufsicht, Zahlen |
| `robustheit.png` | Robustheitstest mit künstlichen Störungen |
| `kamerapositionen_uebersicht.jpg` | alle 16 getesteten Kamerapositionen mit Ergebnis von v8 |
| `beste_kameraposition.jpg` | beste Position von links (Runde 3, Position 3) mit Raster und Treffer |
| `durchschnittsscheibe.png` | die aus meinen Bildern gelernte Durchschnittsscheibe (Feinanpassung) |
| `toledo-301-karton.jpg` | Verpackung des Toledo-301 |

## 12. Wo die Details stehen

| Datei (im Ordner `Kamera/`) | Inhalt |
|---|---|
| `docs/Modelle.md` | alle Modellversionen, Lernkurve, Runden, Schlusstest, Spitzenfarbe (ausführlich) |
| `docs/So-funktioniert-die-KI.md` | Erklärung der KI, Homographie, Ergänzungen |
| `docs/Verbesserungsplan.md` | die 10 Verbesserungsideen und was daraus wurde |
| `docs/Pruefbericht.md`, `docs/Grenzen.md` | Schwachstellen, Robustheitstest, Grenzen |
| `docs/Datenaufnahme.md`, `docs/Letzter-Test.md` | Anleitungen für Aufnahme und Annotation |
| `docs/Quellen.md` | Software, Lizenzen, Literatur |
| `docs/lernkurve.csv` | Messwerte der Lernkurve |
| `UEBERGABE.md` | Arbeitsstand für Claude (technisch, chronologisch) |
| GitHub Releases `modell-v1` … `modell-v9` | die trainierten Modelle mit Ergebnissen |

## 13. Quellen (IEEE-Stil)

[1] W. McNally, P. Walters, K. Vats, A. Wong, J. McPhee, "DeepDarts: Modeling
Keypoints as Objects for Automatic Scorekeeping in Darts using a Single
Camera," in *Proc. IEEE/CVF Conf. Computer Vision and Pattern Recognition
Workshops (CVSports)*, 2021, arXiv:2105.09880.

[2] W. McNally, "DeepDarts Dataset," IEEE Dataport, June 12, 2021,
doi:10.21227/05e7-xs69. Lizenz CC BY 4.0.

[3] G. Jocher et al., "Ultralytics YOLO" (YOLO26), Version 8.4.173,
https://github.com/ultralytics/ultralytics, Lizenz AGPL-3.0.

[4] R. Hartley, A. Zisserman, *Multiple View Geometry in Computer Vision*,
2. Aufl., Cambridge University Press, 2004.

[5] M. A. Fischler, R. C. Bolles, "Random Sample Consensus: A Paradigm for
Model Fitting with Applications to Image Analysis and Automated Cartography,"
*Communications of the ACM*, vol. 24, no. 6, pp. 381–395, 1981.

[6] G. D. Evangelidis, E. Z. Psarakis, "Parametric Image Alignment Using
Enhanced Correlation Coefficient Maximization," *IEEE Trans. Pattern Analysis
and Machine Intelligence*, vol. 30, no. 10, pp. 1858–1865, 2008 (ECC, für die
Feinanpassung).

[7] OpenCV, Version 5.0, https://opencv.org, Lizenz Apache-2.0.

[8] ONNX Runtime mit DirectML, Version 1.24, https://onnxruntime.ai, Lizenz
MIT.

[9] C. J. Clopper, E. S. Pearson, "The Use of Confidence or Fiducial Limits
Illustrated in the Case of the Binomial," *Biometrika*, vol. 26, no. 4,
pp. 404–413, 1934 (Vertrauensintervall für 40 von 40).

[10] Anthropic, Claude (Claude Code), verwendet für das Schreiben des
gesamten Codes und der Dokumentation («vibe coding»), Oktober 2026.

[11] Logitech, StreamCam, technische Daten, https://www.logitech.com.
