# Modellversionen

Hier halte ich fest, wie sich das KI-Modell über die Zeit entwickelt: jede
Version mit Datum, Trainingseinstellungen und Ergebnissen. Die Modelldateien
selbst liegen nicht im Repository, sondern als **GitHub Release** (Tag
`modell-vN`). Der Tag zeigt auf den Stand des Codes, mit dem das Modell
trainiert wurde.

Dateinamen: `dartvision_vN_JJJJ-MM-TT.onnx` (für den Einsatz) und
`dartvision_vN_JJJJ-MM-TT.pt` (PyTorch, zum Weitertrainieren). Das aktuelle
Standardmodell liegt zusätzlich unter `modelle/dartvision.onnx`.

## Übersicht

| Version | Datum | Grundlage | Daten | Wichtigste Änderung | Status |
|---|---|---|---|---|---|
| v1 | 4.10.2026 | YOLO26n (COCO) | DeepDarts | erstes Modell | ersetzt |
| v2 | 4.10.2026 | YOLO26n (COCO) | DeepDarts | stärkere Grössenänderung beim Training | ersetzt |
| v3 | 5.10.2026 | v2 | DeepDarts + 17 eigene Handyfotos (schwarze Spitzen) | erstes Nachtraining mit dem Toledo-301 | ersetzt |
| v4 | 5.10.2026 | v3 | DeepDarts + 38 eigene Handyfotos (schwarze und weisse Spitzen) | beide Spitzenfarben | ersetzt |
| v5 | 6.10.2026 | v4 | DeepDarts + 38 Handyfotos + 66 Webcam-Bilder | erste Bilder von der Webcam | ersetzt |
| v6 | 7.10.2026 | v5 | + 55 Webcam-Bilder von links (4 Positionen) | linke Positionen | ersetzt |
| v7 | 7.10.2026 | v6 | + 99 Webcam-Bilder von links (Runde 2) | Ansicht mit «langen Darts» | ersetzt |
| v8 | 11.10.2026 | YOLO26x (COCO) | DeepDarts + alle eigenen Trainingsbilder (wie v7) | grösstes Modell, 59 statt 2.6 Mio. Parameter | ersetzt |
| v9 | 11.10.2026 | v8 | + 210 Webcam-Bilder der Runde 3 | 5 weitere Kamerapositionen | **Standard** (Schlusstest 40 von 40) |

## Ergebnisse auf meinem Board (Toledo-301)

Test mit 21 Handyfotos mit **weissen** Spitzen (16 mit Dart, 5 ohne), die
kein Modell beim Training gesehen hat. Annotiert ohne Vorschläge eines
Modells, damit die richtige Lösung unabhängig ist. Ausgewertet in voller
Auflösung, zwei Durchgänge, Mindestsicherheit 0.25.

| | v2 | v3 |
|---|---|---|
| Scheibe erkannt | 0 % | **100 %** |
| Fehler der Referenzpunkte | – | 3.2 Pixel (bei 12-MP-Fotos) |
| Dartspitzen gefunden | 0 % | 31 % (5 von 16) |
| Fehler gefundener Dartspitzen (Mittel) | – | 1.5 mm |
| Falsche Spitzen | 0 | 5 (davon 3 auf einem leeren Foto) |

Mit Mindestsicherheit 0.1 findet v3 37.5 % der Spitzen (6 von 16).
**Erkenntnis:** 17 eigene Fotos reichen, damit das Modell das Toledo-301
erkennt. Die weissen Spitzen findet es aber kaum, weil es beim Training nur
schwarze gesehen hat. Ein Modell überträgt die Spitzenfarbe also schlecht.
Darum braucht es Trainingsbilder mit beiden Farben.

## Ergebnisse im Vergleich

Alle Werte auf den DeepDarts-Testbildern, die die Modelle nie gesehen haben,
mit dem ONNX-Modell und OpenCV auf dem Prozessor (Intel i9-13900K).

| | v1 | v2 |
|---|---|---|
| D1: Punktzahl im Bild richtig (PCS) | 89.0 % | 88.8 % |
| D1: Dartspitzen gefunden | 94.7 % | 94.3 % |
| D1: Fehler der Dartspitzen (Mittel) | 1.1 mm | 1.1 mm |
| D2: Punktzahl im Bild richtig (PCS) | 69.3 % | 62.7 % |
| D2: Dartspitzen gefunden | 89.6 % | 87.4 % |
| D2: Fehler der Dartspitzen (Mittel) | 1.3 mm | 1.3 mm |
| Spitzen gefunden, Doppelring 50 % der Bildhöhe | 92.5 % | 93.0 % |
| Spitzen gefunden, Doppelring 40 % der Bildhöhe | 93.0 % | 93.0 % |
| Spitzen gefunden, Doppelring 30 % der Bildhöhe | 63.6 % | 92.0 % |
| Spitzen gefunden, Doppelring 25 % der Bildhöhe | 0 % | 91.2 % |
| Zeit pro Bild (Full HD, zwei Durchgänge) | 83–112 ms | 56 ms |

Zum Vergleich das DeepDarts-Paper: PCS 94.7 % (D1) und 84.0 % (D2).
Wie die Werte gemessen werden, steht in «So funktioniert die KI»,
Abschnitt 9.

## v1, 4. Oktober 2026

- **Grundlage:** YOLO26n, von Ultralytics auf COCO vortrainiert
- **Daten:** DeepDarts, 12'830 Trainings- und 1'070 Validierungsbilder
- **Einstellungen:** Bildgrösse 800, Batch 32, höchstens 60 Epochen,
  Grössenänderung ±30 % (`scale 0.3`), Drehung ±5°, kein Spiegeln
- **Training:** nach 57 Epochen abgebrochen, weil sich das Modell 20 Epochen
  lang nicht mehr verbessert hatte. Beste Epoche: 37. Dauer 55 min auf der
  RTX 4090.
- **Code:** Tag `modell-v1` (Commit f11c2a5)
- **Erkenntnis:** sehr genau auf den DeepDarts-Ausschnitten, aber die Scheibe
  wird nicht gefunden, wenn sie im Bild klein ist, wie bei einer Webcam.

## v2, 4. Oktober 2026

- **Grundlage:** YOLO26n, von Ultralytics auf COCO vortrainiert
- **Daten:** wie v1
- **Einstellungen:** wie v1, aber Grössenänderung 25 % bis 175 %
  (`scale 0.75`) und höchstens 80 Epochen
- **Training:** alle 80 Epochen, beste Epoche: 80 (hat sich bis zum Schluss
  noch verbessert, ein längeres Training könnte noch etwas bringen). Dauer
  1 h 22 min.
- **Code:** Tag `modell-v2` (Commit b5d5f91)
- **Erkenntnis:** findet die Scheibe auch bei kleiner Darstellung im Bild,
  bei sonst gleicher Genauigkeit. Seither das Standardmodell.

## v3, 5. Oktober 2026

- **Grundlage:** Modell v2 (weitertrainiert)
- **Daten:** DeepDarts (12'830 Trainingsbilder) und meine 17 Handyfotos mit
  schwarzen Spitzen (`daten\handy`). Pro Foto zwei Trainingsbilder
  (Ausschnitt um die Scheibe und ganzes Foto), 30-fach wiederholt, damit sie
  neben DeepDarts nicht untergehen. Validierung mit den DeepDarts-
  Validierungsbildern.
- **Einstellungen:** wie v2, 30 Epochen
- **Training:** 30 Epochen, 29 min
- **Code:** Tag `modell-v3` (Commit 73bcfab)
- **DeepDarts-Testbilder:** kein Vergessen (D1, 500 Bilder: PCS 89.4 %,
  v2 90.0 %; D2: PCS 62.0 %, v2 62.7 %; Fehler der Spitzen unverändert
  1.1 bzw. 1.3 mm)
- **Erkenntnis:** erkennt das Toledo-301 zuverlässig, weisse Spitzen noch
  kaum (siehe oben).

## v4, 5. Oktober 2026

- **Grundlage:** Modell v3 (weitertrainiert)
- **Daten:** DeepDarts und alle 38 Handyfotos (`daten\handy` schwarz,
  `daten\handy_weiss` weiss), je zwei Trainingsbilder pro Foto, 30-fach
  wiederholt
- **Training:** 30 Epochen, 31 min
- **Code:** Tag `modell-v4` (Commit 995a657, Trainingscode unverändert seit v3)
- **Auf den eigenen Fotos** (beim Training gesehen, also **kein
  unabhängiger Test**): Scheibe 100 %, Spitzen schwarz 100 %, weiss 87.5 %
  (14 von 16), Fehler 0.4–0.5 mm. Zeigt nur, dass das Lernen geklappt hat.
- **DeepDarts-Testbilder:** D1 (500 Bilder) PCS 88.4 %, Spitzen 94.5 %,
  1.1 mm; D2 PCS 61.3 %, Spitzen 87.9 %, 1.4 mm, aber 16 falsche Spitzen
  (v3: 7). Leicht schlechter als v3, für mein Board aber wichtiger.
- **Offen:** Für das Toledo-301 gibt es noch keinen unabhängigen Test mit
  v4. Den liefern die ersten Webcam-Würfe.

## Erster Test mit der Webcam (6. Oktober 2026)

Logitech StreamCam, Full HD, Fokus 0, ca. 1 m vor der Scheibe, fast
frontal, Doppelring ca. 40 % der Bildhöhe. 20 Würfe von Hand (10 mit
schwarzer, 10 mit weisser Spitze), annotiert ohne Modellvorschläge
(`daten\eigene\test_v4_schwarz` und `test_v4_weiss`). Diese 20 Bilder
bleiben ab jetzt mein fester **Webcam-Testsatz** und werden nie trainiert.

| | v3 schwarz | v3 weiss | v4 schwarz | v4 weiss |
|---|---|---|---|---|
| Scheibe erkannt | 100 % | 100 % | 100 % | 100 % |
| Fehler der Referenzpunkte | 1.2 px | 1.1 px | 1.6 px | 1.4 px |
| Dartspitzen gefunden | 3 von 10 | 3 von 10 | 4 von 10 | 3 von 10 |
| Fehler gefundener Spitzen (Mittel) | 5.0 mm | 3.1 mm | 4.3 mm | 3.1 mm |
| Falsche Spitzen | 1 | 0 | 3 | 0 |

**Erkenntnisse:**
- Die **Scheibe** wird auch auf Webcam-Bildern zuverlässig und genau
  erkannt (Referenzpunkte auf ca. 1.5 Pixel, das sind ca. 1 mm).
- Die **Dartspitze** findet das Modell nur in 3–4 von 10 Bildern. In den
  meisten anderen meldet es gar keinen Kandidaten. Die Darts sehen auf den
  Webcam-Bildern anders aus als auf den Handyfotos: kleiner (ca. 0.75 mm
  pro Pixel statt ca. 0.2 mm), seitlich gesehen und durch die Bildaufbereitung
  der Webcam weicher. Solche Bilder hat das Modell nie gesehen.
- Gefundene Spitzen liegen 3–5 mm daneben (Handyfotos: 0.5–1.5 mm), weil
  ein Pixel auf der Webcam deutlich mehr Millimetern entspricht.
- **Spitzenfarbe:** kein Unterschied erkennbar (4 gegen 3 von 10). Bei so
  wenigen Würfen sagt das nichts. Entscheid erst mit mehr Daten.
- **Folgerung:** Es braucht Trainingsbilder von der Webcam selbst (v5).

## v5, 6. Oktober 2026

- **Grundlage:** Modell v4 (weitertrainiert)
- **Daten:** DeepDarts, alle 38 Handyfotos und 66 Bilder der Webcam
  (`daten\eigene\training_webcam1`: 39 Würfe von links, 20 von vorne, je
  etwa zur Hälfte schwarze und weisse Spitzen, 7 leere Scheiben). Pro Bild
  zwei Trainingsbilder, eigene Bilder 26-fach wiederholt. Die Scheibenpunkte
  hat v4 beim Annotieren vorgeschlagen, die Spitzen habe ich meist selbst
  gesetzt.
- **Training:** 30 Epochen, 37 min
- **Code:** Tag `modell-v5` (Commit 385e120)

**Ergebnis auf dem festen Webcam-Testsatz** (nie trainiert):

| | v4 schwarz | **v5 schwarz** | v4 weiss | **v5 weiss** |
|---|---|---|---|---|
| Scheibe erkannt | 10 von 10 | 10 von 10 | 10 von 10 | 10 von 10 |
| Dartspitze gefunden | 4 von 10 | **10 von 10** | 3 von 10 | **10 von 10** |
| Fehler der Spitze, Median | 4.4 mm | **1.8 mm** | 2.7 mm | **1.6 mm** |
| Fehler der Spitze, Mittel | 4.3 mm | 2.7 mm | 3.1 mm | 2.1 mm |
| Feld richtig | 3 von 10 | **9 von 10** | 3 von 10 | **9 von 10** |
| Falsche Spitzen | 3 | **0** | 0 | **0** |

Werte für v5 mit der neuen Mindestsicherheit für die Spitze von 0.05 (siehe
unten). Mit der alten Schwelle 0.25 fand v5 bei Weiss 8 von 10.

**Erkenntnisse:**
- 66 Webcam-Bilder genügen, damit das Modell die Darts auf der Webcam
  findet: von 7 auf 20 von 20 Spitzen.
- Die meisten Spitzen liegen 1–3 mm daneben. Zwei Würfe mit schwarzer Spitze
  liegen 6–7 mm daneben: Das Modell setzt den Punkt dort etwas weiter hinten
  am Dart als ich beim Annotieren. Hier zeigt sich, dass auch meine
  Annotation nicht immer gleich ist.
- **Spitzenfarbe:** Schwarz und Weiss schneiden praktisch gleich ab. Weiss
  hat etwas kleinere Fehler, aber bei je 10 Würfen ist das kein gesicherter
  Unterschied.
- **Mindestsicherheit für die Spitze:** Die zwei weissen Spitzen, die bei
  0.25 fehlten, fand v5 an der richtigen Stelle mit 0.06 und 0.09
  Sicherheit. Auf leeren Scheiben meldete v5 selbst bei 0.01 keinen
  Kandidaten (diese Bilder waren allerdings im Training). Darum gilt für die
  Spitze neu eine eigene Schwelle von 0.05 (`min_tip_confidence`).
  **Einschränkung:** Diese Schwelle habe ich mit Blick auf den Testsatz
  gewählt. Der Testsatz ist für diese Einstellung also nicht mehr ganz
  unabhängig. Prüfen mit dem nächsten Testsatz (von links, mit leeren
  Scheiben).
- **DeepDarts-Testbilder:** D1 (500 Bilder) PCS 88.0 %, D2 64.0 %, Fehler
  1.1 / 1.4 mm. Kein Vergessen.

## Schlusstest (11. Oktober 2026): die Zahl für die Arbeit

Der letzte Testsatz `test_final` (Anleitung: `docs/Letzter-Test.md`) wurde nie
trainiert: eine Kameraposition so, wie die Kamera an der Maschine sitzen soll
(ca. 30° von links, leicht von unten, Doppelring knapp die Hälfte der
Bildhöhe), 20 Würfe mit weissen und 20 mit schwarzen Spitzen, 5 leere
Scheiben. Annotiert ohne Modellvorschläge. Meine beim Aufnehmen abgelesenen
Punktzahlen passen bei allen 40 Würfen zum annotierten Feld.

Gezählt wie an der Maschine (pro Bild die sicherste Spitze), mit den
Standardeinstellungen (Mehrfachauswertung 5×, Gerät automatisch):

| | v8 | **v9** |
|---|---|---|
| Würfe gemessen | 37 von 40 | **40 von 40** |
| **Feld richtig** | 36 von 40 (90 %) | **40 von 40 (100 %)** |
| davon weiss / schwarz | 20 / 16 von je 20 | **20 / 20** |
| Fehler der Spitze, Median | 1.1 mm | **1.2 mm** |
| grösster Fehler | 5.0 mm | **4.7 mm** |
| falsche Treffer auf leeren Scheiben | 0 von 5 | **0 von 5** |

**Ergebnis:** Mit Modell v9 an der vorgesehenen Kameraposition landet jeder
der 40 Würfe im richtigen Feld. Die Spitze liegt im Median 1.2 mm neben der
von mir annotierten Stelle, höchstens 4.7 mm. Das ist in der Grössenordnung
meiner eigenen Annotationsgenauigkeit (ca. 1 mm) und des Lochrasters.
**v9 ist seit dem 11. Oktober 2026 das Standardmodell.**

Weitere Erkenntnisse:
- v8 liess 3 Würfe mit schwarzer Spitze aus und setzte einen ins falsche
  Feld. v9 hat mit den 210 Bildern der Runde 3 genau das gelernt.
- Ohne Mehrfachauswertung ist v9 gleich gut (40 von 40, Median 1.2 mm). An
  dieser guten Position bringt sie nichts mehr, an schwierigen Positionen
  (Runde 3) half sie. Sie bleibt eingeschaltet.
- Eine tiefere Sicherheitsschwelle für die Spitze (0.01 statt 0.05) ändert
  nichts: v9 misst schon alle Würfe, und v8 fand bei den ausgelassenen Würfen
  gar keinen Kandidaten. Die Schwelle bleibt 0.05.
- **Einschränkungen:** 40 Würfe sind eine kleine Stichprobe. 40 von 40
  richtig heisst nicht, dass nie ein Feld falsch ist; mit 95 % Sicherheit
  liegt der Anteil richtiger Felder aber über 91 %. Und weil ich mit diesem
  Testsatz auch zwischen v8 und v9 gewählt habe, ist er für v9 nicht mehr
  ganz unabhängig.

## Lernkurve über alle Versionen

![Lernkurve](bilder/lernkurve.png)

Alle Versionen habe ich am 11. Oktober 2026 mit denselben Testbildern und
denselben Einstellungen neu gemessen (Befehl `lernkurve --messen`): ohne
Mehrfachauswertung, ohne Feinanpassung, pro Bild zählt die sicherste Spitze.
Die Zahlen sind deshalb untereinander vergleichbar, weichen aber leicht von
den Werten in den einzelnen Abschnitten ab (dort mit den damaligen
Einstellungen). Die Ergebnisse stehen in `docs/lernkurve.csv`.

| Version | Modell | eigene Trainingsbilder | Schlusstest: Felder richtig | Runde 3 von links: Felder richtig | Test von vorne: Felder richtig | DeepDarts D1: Punktzahl richtig |
|---|---|---|---|---|---|---|
| v1 | klein (n) | 0 | 0 % | 0 % | 0 % | 89.4 % |
| v2 | klein (n) | 0 | 0 % | 0 % | 0 % | 89.2 % |
| v3 | klein (n) | 17 Handyfotos | 18 % | 12 % | 30 % | 89.4 % |
| v4 | klein (n) | 38 Handyfotos | 25 % | 16 % | 30 % | 87.4 % |
| v5 | klein (n) | 38 + 66 Webcam | 48 % | 37 % | 90 % | 86.2 % |
| v6 | klein (n) | 38 + 121 Webcam | 65 % | 57 % | 85 % | 87.8 % |
| v7 | klein (n) | 38 + 220 Webcam | 72 % | 70 % | 75 % | 89.0 % |
| v8 | **gross (x)** | 38 + 220 Webcam | 90 % | **72 %** | **100 %** | 94.2 % |
| v9 | gross (x) | 38 + 430 Webcam | **100 %** | (100 %, Runde 3 trainiert) | **100 %** | **94.4 %** |

Was die Kurve zeigt:
- **Eigene Bilder sind entscheidend.** Ohne Bilder meines Boards (v1, v2)
  erkennt das Modell das Toledo-301 gar nicht, obwohl es DeepDarts sehr gut
  kann. Mit jeder Runde Webcam-Bilder steigt der Anteil richtiger Felder von
  links: 16 → 37 → 57 → 70 %.
- **Webcam-Bilder zählen mehr als Handyfotos.** Der grosse Sprung kam mit
  den ersten 66 Webcam-Bildern (v5), weil die Testbilder auch von der Webcam
  stammen.
- **Das grosse Modell lohnt sich.** v8 hat genau dieselben Trainingsbilder
  wie v7, ist aber auf allen drei Tests besser, am deutlichsten auf DeepDarts
  (+5 Prozentpunkte) und von vorne.
- **Der Test von vorne ist klein** (20 Würfe). Ein Wurf entspricht 5 %, die
  Schwankungen zwischen v5 und v7 sind deshalb Zufall.
- Für v9 ist Runde 3 kein Test mehr, weil es diese Bilder gelernt hat. Den
  unabhängigen Test für v9 liefert der letzte Testsatz (`test_final`).

## Spitzenfarbe: weiss für die Maschine

Ich verwende an der Maschine **weisse Spitzen**. Darauf beruht der Entscheid:

| Daten | Modell | schwarz: Felder richtig | weiss: Felder richtig |
|---|---|---|---|
| Runde 3 (5 Positionen von links, 86 schwarze und 85 weisse Würfe) | v8 mit Mehrfachauswertung | 60 von 86 (70 %) | **72 von 85 (85 %)** |
| Runde 1 (4 Positionen von links, 24 schwarze und 25 weisse Würfe) | v5 | 22 von 24 (92 %) | 20 von 25 (80 %) |
| Test von vorne (je 10 Würfe) | v8 | 10 von 10 | 10 von 10 |

- Die grösste und neueste Messung (Runde 3, über 170 Würfe, bestes Modell)
  spricht klar für weiss. In Runde 1 mit dem alten Modell v5 war schwarz
  etwas besser, bei nur je etwa 25 Würfen. Von vorne gibt es keinen
  Unterschied.
- Auch beim Annotieren sehe ich die weissen Spitzen leichter. Eine helle
  Spitze hebt sich vom dunklen Lochraster und von den schwarzen Feldern besser
  ab. Schwarze Spitzen verschwinden auf den schwarzen Feldern fast.
- Den endgültigen Vergleich liefert der letzte Testsatz `test_final` (je 20
  Würfe pro Farbe).

## Lernkurve: rollender Test von links

Ab jetzt wird jede neue Aufnahme zuerst als Test für das aktuelle Modell
verwendet (annotiert ohne Modellvorschläge) und erst danach trainiert. So
wird jedes Modell an Bildern gemessen, die es nie gesehen hat. Alle Werte
mit Feinanpassung des Rasters und Mindestsicherheit 0.05 für die Spitze.

| Runde | Testbilder | Modell (Webcam-Bilder im Training) | Spitze gefunden | Fehler Median / Mittel | Feld richtig | falsche Spitzen auf leeren Scheiben |
|---|---|---|---|---|---|---|
| 1 | 49 Würfe + 6 leer, 4 linke Positionen, 7.10.2026 | v5 (66) | 44 von 49 (90 %) | 2.4 / 2.9 mm | 86 % | 0 |
| 2 | 99 Würfe, 4 neue linke Positionen, 7.10.2026 | v6 (121) | 55 von 99 (56 %) | 3.6 / 4.5 mm | 49 % | – |
| 3 | 171 Würfe + 39 leer, 5 neue linke Positionen, 11.10.2026 | v8 (220), Mehrfachauswertung 5× | 133 von 171 (78 %) | 1.5 / 2.3 mm | 75 % | 0 von 39 |

Runde 1 im Detail: Schwarz 23 von 24 (Median 2.7 mm, Feld 92 %), Weiss 21
von 25 (Median 1.8 mm, Feld 80 %). Schwächste Position: die am stärksten
schräge (Position 3), dort fehlten 3 von 5 weissen Spitzen. Auf den leeren
Scheiben meldete v5 nie eine Spitze; die 8 «zusätzlichen» Spitzen sind
jeweils ein zweiter Kandidat neben dem richtigen. Danach kamen diese Bilder
ins Training (Ordner `training_links1`, vorher `test_links`).

**Runde 2 im Detail:** Der Einbruch kommt fast ganz von einer neuen
Kameraposition (Position 4, 40 Würfe). Von dort erscheinen die Darts im Bild
sehr lang, der Schaft liegt fast flach. Das Modell setzte die Spitze oft auf
den Schaft oder an den Flight (Fehler im Median 38 mm) oder fand nichts.
Raster und Farbprüfung waren dort einwandfrei (99–100 %), es lag also nur an
der Spitze. Die anderen drei Positionen:

| Position | v5: gemessen / davon unter 10 mm | v6: gemessen / davon unter 10 mm |
|---|---|---|
| 1 (sehr steil, Doppelring 52 % der Bildhöhe) | 13 / 11 von 20 | 19 / 17 von 20 |
| 2 (31 %) | 17 / 15 von 19 | 18 / 14 von 19 |
| 3 (32 %) | 17 / 16 von 20 | 16 / 14 von 20 |
| 4 (34 %, lange Darts) | 8 / 2 von 40 | 16 / 4 von 40 |

v6 war besser als v5 (Scheibe 100 % statt 96 %, vor allem bei der steilen
Position 1) und wurde Standard. Erkenntnis: Jede wirklich neue
Kameraperspektive braucht eigene Trainingsbilder. Persönliche Beobachtung
beim Annotieren: Die weissen Spitzen sind für mich leichter zu erkennen.

**Runde 3 im Detail (11.10.2026):** 210 Bilder aus 5 neuen linken
Positionen, je etwa zur Hälfte schwarze und weisse Spitzen, 39 leere
Scheiben. Getestet wurden v6, v7 und v8, jeweils ohne und mit
Mehrfachauswertung (5 Varianten). Gezählt wie an der Maschine: pro Bild nur
die sicherste Spitze, mit Feinanpassung des Rasters.

| Modell | gemessen | davon unter 10 mm | Fehler Median | Feld richtig | falsche Treffer auf leeren Scheiben |
|---|---|---|---|---|---|
| v6 | 120 von 171 | 96 | 3.0 mm | 96 (56 %) | 0 von 39 |
| v6, 5× | 137 | 106 | 3.5 mm | 105 (61 %) | 0 |
| v7 | 138 | 124 | 2.5 mm | 118 (69 %) | 0 |
| v7, 5× | 146 | 129 | 2.3 mm | 124 (73 %) | 0 |
| v8 | 129 | 125 | 1.5 mm | 122 (71 %) | 0 |
| **v8, 5×** | 136 | **132** | **1.6 mm** | **129 (75 %)** | **0** |

Nach Kameraposition (Anteil des Doppelrings an der Bildhöhe in Klammern),
Feld richtig:

| Position | v7, 5× | v8, 5× |
|---|---|---|
| 1 (25 %, weit weg, leicht von unten) | 21 von 31 | 16 von 31 |
| 2 (32 %, sehr steil von links) | 24 von 43 | 30 von 43 |
| 3 (47 %, nah) | 26 von 32 | **29 von 32** |
| 4 (35 %, von links unten) | 26 von 32 | **29 von 32** |
| 5 (36 %, von links unten) | 27 von 33 | 25 von 33 |

Nach Spitzenfarbe (v8, 5×): Schwarz 57 von 86 Feldern richtig (66 %),
Weiss 72 von 85 (85 %).

**Erkenntnisse aus Runde 3:**
- **v8 wird Standard, mit Mehrfachauswertung.** Wenn v8 misst, liegt es fast
  immer richtig: 132 von 136 Messungen unter 10 mm, bei v7 sind es 129 von
  146. Für die Maschine ist eine fehlende Messung weniger schlimm als eine
  falsche, denn eine falsche würde das Zielen in die falsche Richtung
  korrigieren.
- **Keine falschen Treffer auf leeren Scheiben**, bei keinem Modell, auch
  nicht mit Mehrfachauswertung. v8 meldet auf leeren Scheiben nicht einmal
  einen Kandidaten mit Sicherheit 0.001.
- **v8 lässt aber Würfe aus**, vor allem bei Position 1 und 5. Bei Position 1
  ist die Scheibe klein (25 %, unter den empfohlenen 30 %) und die Darts
  zeigen fast auf die Kamera: Der Flight verdeckt die Spitze. Bei 17 der 33
  ausgelassenen Würfe fand v8 eine Spitze unter der Schwelle von 0.05, meist
  an der richtigen Stelle. Eine tiefere Schwelle (z. B. 0.01) würde 6 Würfe
  mehr messen, 5 davon richtig. Weil ich das an Runde 3 abgelesen habe, prüfe
  ich es erst mit der nächsten Runde, bevor ich die Schwelle ändere.
- **Die Position der Kamera ist entscheidend:** nah (47 %) oder von links
  unten (35 %) sind 29 von 32 Feldern richtig, weit weg oder sehr steil nur
  etwa die Hälfte bis zwei Drittel.
- **Weisse Spitzen werden besser erkannt** als schwarze (85 % gegen 66 %
  richtige Felder). Das passt zu meiner Beobachtung beim Annotieren.

Ohne Feinanpassung des Rasters ist v8 noch etwas besser: 132 statt 129
richtige Felder, Median 1.5 mm. Die Feinanpassung ist deshalb seit v8
ausgeschaltet (siehe Verbesserungsplan, Nachtrag Idee 4).

Danach kamen die Bilder ins Training (Ordner `training_links3`, vorher
`test_runde3`).

## v6, 7. Oktober 2026

- **Grundlage:** Modell v5 (weitertrainiert)
- **Daten:** wie v5, zusätzlich `training_links1` (55 Bilder, 4 linke
  Positionen; vorher Testsatz der Runde 1)
- **Training:** 30 Epochen, 39 min
- **Fester Webcam-Testsatz von vorne:** Schwarz 10 von 10, Median 1.6 mm;
  Weiss 9 von 10, Median 1.5 mm (v5: 10 von 10, 1.3 mm). Kein echter
  Unterschied bei 10 Würfen.
- **Runde 2:** siehe Lernkurve.

## v7, 7. Oktober 2026

- **Grundlage:** Modell v6 (weitertrainiert)
- **Daten:** wie v6, zusätzlich `training_links2` (99 Bilder der Runde 2,
  4 linke Positionen, davon eine mit «langen Darts»)
- **Training:** 30 Epochen ohne frühen Abbruch (`--geduld 0`). Ein erster
  Versuch brach nach 21 Epochen ab, weil sich das Modell auf den
  DeepDarts-Validierungsbildern nicht mehr verbesserte. Beim Weitertrainieren
  mit eigenen Bildern ist dieser Abbruch falsch, deshalb gibt es seither die
  Option `--geduld`.
- **Fester Webcam-Testsatz von vorne:** Schwarz 10 von 10, Median 1.6 mm,
  Feld 9 von 10; Weiss 9 von 10, Median 1.5 mm, Feld 7 von 10. Praktisch wie
  v6.
- **Runde 3:** besser als v6, aber schlechter als v8 (siehe Lernkurve).

## v8, 11. Oktober 2026: das grösste Modell

Bisher habe ich das kleinste YOLO26-Modell (n, 2.6 Mio. Parameter)
verwendet. Für v8 habe ich das grösste genommen (x, 59 Mio. Parameter), das
noch gut in die 24 GB der Grafikkarte passt. Ein Modell anderer Grösse kann
nicht auf v7 aufbauen, weil sein Aufbau anders ist. Deshalb lernt es alles
in einem einzigen Lauf.

- **Grundlage:** YOLO26x, von Ultralytics auf COCO vortrainiert
- **Daten:** wie v7 (DeepDarts und alle eigenen Trainingsordner, ohne
  Testsätze), eigene Bilder 11-fach wiederholt, zusammen 18'506 Bilder pro
  Epoche
- **Einstellungen:** wie bisher, 100 Epochen ohne frühen Abbruch, 12 Bilder
  pro Rechenschritt (19 GB Grafikspeicher)
- **Training:** 12.7 Stunden auf der RTX 4090. Beste Epoche: die letzte.

Rechenzeit pro Durchgang (800×800 Pixel) der fünf Grössen, gemessen mit
zufälligen Gewichten:

| Grösse | Parameter | Prozessor (i9-13900K) | Grafikkarte (RTX 4090) |
|---|---|---|---|
| n | 2.6 Mio. | 22 ms | ca. 13 ms |
| s | 10 Mio. | 55 ms | ca. 12 ms |
| m | 22 Mio. | 143 ms | ca. 14 ms |
| l | 26 Mio. | 184 ms | ca. 23 ms |
| x | 59 Mio. | 380 ms | ca. 20 ms |

Mit v8 dauert ein ganzes Bild (zwei Durchgänge) auf der Grafikkarte 28 ms
(Backend `torch`), mit Mehrfachauswertung (5 Varianten) 91 ms. Auf dem
Prozessor sind es ca. 0.8 s, für eine Demo ohne Grafikkarte reicht das noch.

**Fester Webcam-Testsatz von vorne** (mit Feinanpassung):

| | v6 schwarz | **v8 schwarz** | v6 weiss | **v8 weiss** |
|---|---|---|---|---|
| Dartspitze gefunden | 10 von 10 | 10 von 10 | 9 von 10 | **10 von 10** |
| Fehler der Spitze, Median | 1.4 mm | **1.3 mm** | 1.3 mm | **1.0 mm** |
| Fehler der Spitze, Mittel | 2.5 mm | **1.6 mm** | 1.6 mm | **1.4 mm** |
| Feld richtig | 9 von 10 | **10 von 10** | 8 von 10 | **10 von 10** |

Zum ersten Mal sind alle 20 Würfe im richtigen Feld. Die Mehrfachauswertung
bringt hier nichts mehr.

**DeepDarts-Testbilder** (je 500, ohne Feinanpassung, siehe unten):

| | v6 | **v8** | DeepDarts-Paper |
|---|---|---|---|
| D1: Punktzahl im Bild richtig (PCS) | 87.8 % | **94.2 %** | 94.7 % |
| D1: Fehler der Spitzen, Mittel | 1.2 mm | **0.9 mm** | |
| D1: zusätzliche Fehlerkennungen | 55 | **11** | |
| D2: Punktzahl im Bild richtig (PCS) | 68.7 % | **79.3 %** | 84.0 % |
| D2: Fehler der Spitzen, Mittel | 1.5 mm | **1.1 mm** | |
| D2: zusätzliche Fehlerkennungen | 30 | **6** | |

v8 kommt damit nahe an die Werte des DeepDarts-Papers heran, obwohl es
zusätzlich mein eigenes Board gelernt hat.

**Achtung bei DeepDarts-Auswertungen:** Die Feinanpassung des Rasters
verwendet die Durchschnittsscheibe meines Toledo-301. Auf den Scheiben von
DeepDarts verschlechtert sie das Ergebnis (v6: Fehler 2.1 statt 1.2 mm).
Für DeepDarts-Bilder muss sie deshalb ausgeschaltet sein
(`detection.refine: false`).

**Runde 3:** v8 mit Mehrfachauswertung ist das beste Modell und seit
11.10.2026 Standard (siehe Lernkurve). Auf diesem PC rechnet es auf der
Grafikkarte (`backend: torch`). Ohne Grafikkarte gibt es die Einstellungen
`config/prozessor.yaml` (Prozessor, ohne Mehrfachauswertung).

## Nächste Versionen (geplant)

- Testsatz **von links** (die Sicht der Maschine) mit je 20 Würfen pro
  Farbe und einigen leeren Scheiben, für die endgültige Genauigkeitszahl
  (Etappe 5).
- **v9 (fertig 11.10.2026):** v8 weitertrainiert mit den Bildern der Runde 3
  (`training_links3`), 30 Epochen, `--geduld 0`, 3.8 Stunden. Von vorne
  20 von 20 Feldern richtig, Median 1.3 / 1.0 mm (wie v8). DeepDarts ohne
  Feinanpassung: D1 94.4 %, D2 78.7 % (v8: 94.2 / 79.3 %), also kein
  Vergessen. Im Schlusstest 40 von 40 Feldern richtig, **seit 11.10.2026
  Standard** (siehe «Schlusstest»).
- Weitere Versionen sind nicht geplant. Kommt die Kamera an der Maschine an
  eine wirklich neue Position, braucht es dafür eigene Trainingsbilder
  (siehe Runde 2).

## Lizenz der Modelle

Die Modelle bauen auf den vortrainierten YOLO26-Gewichten von Ultralytics auf
und stehen deshalb wie diese unter **AGPL-3.0**. Trainiert wurden sie mit dem
DeepDarts-Datensatz (William McNally, "DeepDarts Dataset", IEEE Dataport,
June 12, 2021, doi:10.21227/05e7-xs69, CC BY 4.0).
