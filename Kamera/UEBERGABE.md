# Übergabe: Kamera-Teil der Dartwurfmaschine

Stand: 4. Oktober 2026, nach der ersten lokalen Sitzung auf dem Windows-PC.
Dieses Dokument fasst Plan, Entscheide und Stand zusammen, damit eine neue
Sitzung ohne den Gesprächsverlauf weiterarbeiten kann.

> **Wichtigster Punkt zuerst:** Der Nutzer hat den Plan am 4.10.2026
> bestätigt («im Grossen und Ganzen ja») und ebenso die Ausgabe pro Wurf
> («sollte passen, sonst später ändern»). **Etappen 1 und 2 sind erledigt**
> (Grundgerüst, Tests, Demo, Einrichtung). Weiter geht es mit **Etappe 3,
> dem KI-Teil** (Abschnitt 7). Vor neuen Sitzungen unbedingt Abschnitt 11
> (Arbeitsumgebung) lesen.

---

## 1. Projekt und Nutzer

- **Maturaarbeit:** KI-gestützte Dartwurfmaschine mit Federkatapult,
  Pan-Tilt-Zielplattform mit Schrittmotoren und Arduino. Claude programmiert
  den **Kamera-Teil**.
- **Schwerpunkt der Arbeit** (Aussage des Nutzers): «mehr der Bau der Maschine
  und wie die KI dazu funktioniert». Ein Methodenvergleich oder eine
  ausführliche Messreihe ist **nicht erwünscht**. Erwünscht ist eine
  verständliche Erklärung, wie die KI funktioniert.
- **Der Nutzer hat kaum Programmiererfahrung.** Claude schreibt den ganzen
  Code und trifft die technischen Entscheide, begründet sie aber kurz, damit
  der Nutzer sie in der Arbeit erklären kann.
- **Perspektive der Dokumentation (Wunsch des Nutzers, 4.10.2026):** README
  und alles unter `docs/` aus der Sicht des Nutzers schreiben («ich», «mein
  Board»), nie «der Nutzer». Claude erscheint dort nur als Werkzeug («das
  lasse ich Claude erledigen»). Ganz oben in der README steht der Hinweis,
  dass das Projekt vibe-coded ist (Code und Doku von Claude). Diesen Hinweis
  nie entfernen oder abschwächen. Diese Übergabedatei bleibt eine Übergabe an
  Claude-Sitzungen und spricht deshalb weiterhin vom «Nutzer».
- **Sprache:** Deutsch mit Schweizer Schreibweise (immer «ss», nie «ß»).
  Code-Kommentare, Docstrings, Programmausgaben und Dokumentation auf Deutsch.
  Bezeichner im Code englisch, weil alle Bibliotheken englisch sind.
- **Arbeitsweise, die der Nutzer verlangt:**
  - zuerst Plan zeigen, auf OK warten, dann Code schreiben
  - jeden Schritt erklären, den der Nutzer selbst ausführen muss
  - alles nachvollziehbar und dokumentierbar (fliesst in die Arbeit ein)
  - ehrlich sagen, was ohne echte Kamera nicht geprüft ist und wo die
    Genauigkeit an Grenzen stösst
  - zu allen Bibliotheken, Datensätzen und Modellen Quelle und Lizenz nennen
  - der Code muss sich ohne Hardware prüfen lassen
  - es braucht eine Möglichkeit zu sehen, ob die Erkennung stimmt
- **Repository:** `Veymont/Dartwurfmaschine`, zurzeit **privat**. Kann am Ende
  öffentlich werden (Claude empfiehlt das wegen Nachvollziehbarkeit und
  AGPL-Lizenz von YOLO, Pflicht ist es nicht).

## 2. Ausgangslage

| Thema | Stand |
|---|---|
| Entwicklungs-PC | Windows, RTX 4090, 64 GB DDR5, Intel i9-13900K. Hier wird entwickelt und trainiert. |
| Maschinen-PC | später eventuell ein schwächerer Windows-Rechner **ohne** starke Grafikkarte. Die Erkennung muss dort schnell genug laufen. |
| Software | Nichts ist vorinstalliert. Claude wählt Sprache, Werkzeuge und Bibliotheken und führt Schritt für Schritt durch die Einrichtung. |
| Hardware | Maschine und Kamera sind noch nicht bereit. Getestet wird an der echten Hardware erst später. |
| Kamera | **Logitech StreamCam** (vom Nutzer am 4.10.2026 genannt): 1080p60, 78° diagonal, Autofokus 10 cm–unendlich, USB-C, Stativhalterung. Empfohlener Abstand 0.7–1.0 m. Code trotzdem nicht auf das Modell zuschneiden. Die Kamera kann **zwischen Sitzungen umgestellt** werden (z. B. Vorführung in der Schule) und **zwischen Würfen leicht verrutschen**. |
| Dartscheibe | Elektronisches Softdart-Board **«Toledo-301» von Toy Place** (Kunststoffsegmente mit Löchern, keine Drahtspinne). Foto der Verpackung: [`docs/bilder/toledo-301-karton.jpg`](docs/bilder/toledo-301-karton.jpg). Masse noch unbekannt, der Nutzer misst später nach. |
| Board-Elektronik | LCD-Anzeige, 3 AA-Batterien, laut Karton **kein Bluetooth, keine PC-Verbindung**. |
| Darts | Softtip. Referenzdart der Maschine 21 g, 157 mm lang (Nutzer, 29.11.2026; vorher «20 g»). Die eigenen Kamerabilder entstanden mit einem 11-g-Softdart. |
| Im Board | Es steckt **immer nur ein Dart** im Board. |

## 3. Ziele (vom Nutzer vorgegeben)

1. Das Programm erkennt die Dartscheibe im Kamerabild selbstständig.
2. Nach jedem Wurf bestimmt es, wo die Dartspitze steckt.
3. Es arbeitet relativ: Der erste Wurf ist die Referenz. Ausgegeben wird die
   Abweichung zwischen Treffer und Zielpunkt relativ zur Scheibe, in einer
   Form, aus der später die Korrektur für den nächsten Wurf berechnet werden
   kann. Der Zusammenhang zwischen Motorschritten und Verschiebung des
   Treffers wird später durch Probewürfe ermittelt.
4. Ohne absolute Masse: Abweichungen relativ zur erkannten Scheibe,
   unabhängig von Kameraposition und Bildgrösse. Der Scheibendurchmesser ist
   ein einstellbarer Wert, damit die Ergebnisse auch in mm ausgegeben werden
   können.

**Etappen:**
- **Jetzt:** Einrichtung, Erkennung von Scheibe und Treffer, relative
  Abweichung.
- **Später (noch nicht bauen, aber die Struktur darauf auslegen):**
  Umrechnung der Abweichung in eine Pan/Tilt-Korrektur und Übertragung an den
  Arduino.

## 4. Getroffene Entscheide und Begründungen

### 4.1 Methode: nur Deep Learning

- **Entscheid des Nutzers:** nur eine Methode, nämlich Deep Learning
  («all in auf Methode A»). Eine klassische Methode (SIFT-Merkmalsabgleich für
  die Scheibe, Differenzbild vorher/nachher für die Spitze) war vorgeschlagen,
  wird aber **nicht gebaut**. Auf sie wird nur zurückgegriffen, wenn Deep
  Learning nicht ausreicht.
- **Folge für den Code:** Die Erkennung bekommt eine klare Schnittstelle
  (z. B. eine Klasse `Detector`), damit eine andere Methode später ergänzt
  werden kann, ohne den Rest umzubauen.
- Claudes Einschätzung, dem Nutzer mitgeteilt: Für genau ein Board und einen
  Dart wäre ein klassischer Weg ähnlich gut, aber **nicht klar besser**. Deep
  Learning ist robuster gegen Licht- und Kamerawechsel und braucht kein Bild
  der leeren Scheibe vor dem Wurf.

### 4.2 Grundidee: alles in Scheibenkoordinaten

Das ist der zentrale Entscheid. Er löst die Ziele 3 und 4 gleichzeitig.

1. In **jedem** Bild erkennt das Modell **9 Referenzpunkte** der Scheibe.
2. Aus diesen Punkten berechnet OpenCV eine **Homographie** (Umrechnung
   Bildpixel → Scheibenebene, die Perspektive wird herausgerechnet). Mit
   `cv.findHomography` und RANSAC, damit ein falsch erkannter oder verdeckter
   Punkt nicht stört. Es braucht mindestens 4 sichtbare Punkte.
3. Die Dartspitze wird in **normierte Scheibenkoordinaten** umgerechnet:
   - Ursprung (0, 0) = Bullmitte
   - **Radius 1 = Aussenkante des Doppelrings**
   - x nach rechts, y nach oben, die 20 liegt oben (Sicht von vorne auf die
     Scheibe)
4. Umrechnung in mm: `mm = normierter Wert × Radius der Doppelring-Aussenkante
   in mm`. Dieser Radius ist ein Wert in der Konfigurationsdatei, den der
   Nutzer später nachmisst.

**Begründung:**
- *Ohne absolute Masse:* Die 8 Randpunkte liegen per Definition auf Radius 1
  und sind nur über ihre Winkel festgelegt (Segmentgrenzen alle 18°). Für die
  Hauptrechnung muss nichts gemessen werden.
- *Kamera darf sich bewegen:* Die Scheibe wird bei jedem Wurf neu erkannt.
  Verrutscht die Kamera, ändert sich nur die Homographie, die
  Scheibenkoordinaten bleiben gleich.
- *Wichtig:* Die Homographie gilt nur für Punkte **auf der Scheibenebene**.
  Gemessen und annotiert wird deshalb der **Eintrittspunkt des Darts in die
  Scheibe**, nicht die eigentliche Spitze (die steckt unsichtbar im Loch).

### 4.3 Die 9 Referenzpunkte

Winkel mathematisch (0° = rechts bei der 6, gegen den Uhrzeigersinn positiv),
Scheibe von vorne gesehen. Reihenfolge der Segmente im Uhrzeigersinn ab oben:
20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5.
Die Segmentmitte der 20 liegt bei 90°, jedes Segment ist 18° breit.

| Nr. | Punkt | Winkel | Radius (normiert) | Herkunft |
|---|---|---|---|---|
| 1 | Grenze 5/20 auf Doppelring-Aussenkante | 99° | 1 | DeepDarts |
| 2 | Grenze 17/3 | −81° | 1 | DeepDarts |
| 3 | Grenze 8/11 | −171° (= 189°) | 1 | DeepDarts |
| 4 | Grenze 13/6 | 9° | 1 | DeepDarts |
| 5 | Grenze 18/4 | 45° | 1 | zusätzlich |
| 6 | Grenze 15/2 | −45° | 1 | zusätzlich |
| 7 | Grenze 7/16 | −135° | 1 | zusätzlich |
| 8 | Grenze 9/12 | 135° | 1 | zusätzlich |
| 9 | Bullmitte | – | 0 | zusätzlich |

**Begründung:** Die Punkte 1–4 entsprechen der DeepDarts-Konvention, damit
dessen Labels direkt nutzbar sind. Die Punkte 5–9 machen die Homographie
robuster, wenn der Dart einen Punkt verdeckt. Für DeepDarts-Bilder lassen
sich die Punkte 5–9 **exakt** aus den 4 gelabelten Punkten berechnen
(Homographie aus Punkten 1–4, dann die übrigen Punkte projizieren), weil sie
nur über Winkel definiert sind. Annotationsaufwand dafür: null.

*Geprüft am 4.10.2026:* Im DeepDarts-Code (`dataset/annotate.py`, Funktion
`transform`) und an der mittleren Lage der Punkte in allen 16'050 Labels:
Die Reihenfolge in `labels.pkl` ist 5/20, 17/3, 8/11, 13/6 (oben, unten,
links, rechts). Die Tabelle oben ist entsprechend korrigiert (ursprünglich
vermutet: 5/20, 13/6, 17/3, 8/11). Format: `labels.pkl` ist eine
pandas-Tabelle mit den Spalten `img_folder`, `img_name`, `bbox` (Ausschnitt im
Originalbild, y0 y1 x0 x1) und `xy` (4 Referenzpunkte, dann 0 bis 3
Dartspitzen, relativ zum 800×800-Ausschnitt, Werte 0 bis 1).

### 4.4 Modell: YOLO26, «Keypoints als Objekte»

- **Methode** aus dem DeepDarts-Paper (McNally et al., CVSports 2021): Jeder
  Referenzpunkt und jede Dartspitze wird als winziges Objekt (kleine Box,
  DeepDarts nutzt etwa 2,5 % der Bildgrösse) mit eigener Klasse erkannt.
  Der Mittelpunkt der Box ist der Punkt.
- **Klassen (10):** `cal_1` … `cal_8` (Randpunkte), `bull` (Bullmitte), `tip`
  (Dart-Eintrittspunkt).
- **Modell:** Ultralytics **YOLO26**, Detektionsvariante, Grösse n oder s.
- **Begründung:** Methode wissenschaftlich publiziert und erprobt (DeepDarts:
  94,7 % korrekte Punktzahl bei Frontalbildern, 84,0 % bei verschiedenen
  Winkeln). 16'000 öffentlich gelabelte Bilder vorhanden. YOLO26 ist für
  Einsteiger am einfachsten zu trainieren und lässt sich nach ONNX
  exportieren.
- **Verworfene Alternative:** Pose-Modell (Box um den ganzen Dart + Spitze als
  Keypoint). Würde verdeckte Spitzen evtl. besser erschliessen, aber
  DeepDarts-Labels enthalten keine Dart-Boxen. Mögliche Erweiterung, falls
  die Spitzen ein Problem werden.
- **Bildausschnitt:** Wie DeepDarts arbeitet das Modell auf einem
  quadratischen Ausschnitt um die Scheibe, skaliert auf **800×800**. Den
  Ausschnitt liefert die Scheibenerkennung des vorherigen Bildes oder ein
  grober erster Durchgang auf dem verkleinerten Gesamtbild.
- **Trainingshinweis:** Horizontales Spiegeln als Datenaugmentation
  **ausschalten** (`fliplr=0`). Eine gespiegelte Dartscheibe ist keine echte
  Dartscheibe, und die Punktklassen würden vertauscht.
- **Training:** zuerst Vortraining auf DeepDarts, dann Nachtraining mit
  eigenen Bildern. Auf der RTX 4090 geschätzt 0,5–2 h pro Training.

### 4.5 Inferenz auf dem Maschinen-PC

- Modell als **ONNX**-Datei exportieren und mit dem **DNN-Modul von OpenCV 5**
  ausführen. **ONNX Runtime** als Reserve, falls OpenCV-DNN das Modell nicht
  korrekt lädt. Im Code als austauschbares Backend.
- **Begründung:** Auf dem Maschinen-PC braucht es dann weder PyTorch noch eine
  Grafikkarte. Laut LearnOpenCV läuft YOLO26 (NMS-frei, ONNX-Ausgabe
  `[1, 300, 6]`) im neuen DNN-Modul von OpenCV 5.
- **Echtzeit ist nicht nötig:** Gerechnet wird einmal pro Wurf, wenn der Dart
  ruhig steckt. Ziel: unter 0,5 s pro Auswertung auf einem gewöhnlichen
  Prozessor. Ein Messskript (`benchmark`) gehört dazu.

### 4.6 Software

| Werkzeug | Version (geprüft am 4.10.2026) | Lizenz | Wozu |
|---|---|---|---|
| Python | **3.12** | PSF | Alle nötigen Pakete laufen damit stabil. |
| uv (Astral) | aktuell | MIT / Apache-2.0 | Installiert Python und Pakete in festgehaltenen Versionen (`pyproject.toml` + `uv.lock`). Ein Befehl (`uv sync`) genügt, einfach für Einsteiger und reproduzierbar. |
| opencv-python | **5.0.0.93** | Apache-2.0 | Kamera, Bildverarbeitung, Homographie, Inferenz. Wunsch des Nutzers. Wheel `cp37-abi3-win_amd64` vorhanden. |
| numpy | aktuell | BSD-3 | Rechnen |
| onnxruntime | **1.30.0** | MIT | Reserve für die Inferenz (Wheels cp311–cp314 für Windows) |
| PyYAML | aktuell | MIT | Konfigurationsdatei |
| matplotlib | aktuell | PSF-basiert | Diagramme |
| pytest | aktuell | MIT | automatische Tests |
| *nur Training:* ultralytics | **8.4.172** | **AGPL-3.0** | Training YOLO26. Abhängigkeit `opencv-python>=4.7.0`, also mit OpenCV 5 verträglich. |
| *nur Training:* torch (CUDA) | **2.14.1** | BSD-3 | Training auf der RTX 4090. Mit uv über den PyTorch-CUDA-Index installieren (`[tool.uv.sources]`). |
| Git for Windows | aktuell | GPL-2.0 | Versionsverwaltung |
| VS Code + Python-Erweiterung | aktuell | MIT / Microsoft | Editor |

- **Laufzeit- und Trainingspakete trennen** (z. B. optionale Abhängigkeitsgruppe
  `train`). Der Maschinen-PC installiert nur den schlanken Laufzeitteil.
- **AGPL-3.0 von Ultralytics:** Für ein Schulprojekt unproblematisch. Die Lizenz
  verlangt das Offenlegen des Quellcodes nur bei Weitergabe des Programms.

### 4.7 Ausgabe pro Wurf (Antwort auf die Frage des Nutzers «wie würdest du es machen?»)

Pro Wurf *n*:

1. **Treffer** *pₙ*: Position in Scheibenkoordinaten, normiert und in mm, dazu
   Radius/Winkel und das Feld (z. B. `T20`).
2. **Abweichung zum Ziel** *dₙ = pₙ − Ziel*. Der Zielpunkt ist einstellbar
   (Standard Bullmitte, auch per Feldname wie `T20` angebbar). Daraus wird
   später die **Korrektur** berechnet («wohin»).
3. **Verschiebung zum Referenzwurf** *pₙ − p₁* (der erste Wurf ist die
   Referenz). Daraus wird später mit Probewürfen bestimmt, **wie viele mm ein
   Motorschritt ausmacht** («wie stark»). Beispiel: Wurf 1, dann 100 Schritte
   Pan, Wurf 2, die Verschiebung ergibt mm pro Schritt.

- Alle Werte in einer **CSV-Datei pro Sitzung**, dazu pro Wurf ein
  **Kontrollbild**.
- Diese Ausgabe ist dem Nutzer so vorgeschlagen, eine ausdrückliche
  Bestätigung fehlt noch (Teil des ausstehenden OK).

### 4.8 Vorbereitung für später (nur Schnittstellen, nicht bauen)

- `correction.py`: geplante Rechnung *Schrittänderung = A⁻¹ · Abweichung*. A ist
  eine 2×2-Matrix, die aus den Probewürfen mit der Methode der kleinsten
  Quadrate geschätzt wird.
- `arduino.py`: serielle Verbindung mit pyserial (BSD-3).

### 4.9 Prüfen ohne Hardware und Sichtkontrolle

1. **Virtuelle Kamera** (`synthetic.py`): zeichnet eine Softdart-Scheibe mit
   Lochraster im Stil des Toledo-301 und einen 3D-Dart mit bekannter
   Spitzenposition. Projektion über ein Lochkameramodell aus zufälligen
   Kamerapositionen, mit Rauschen, Unschärfe, Lichtänderungen und leichtem
   Verrutschen. Die richtige Lösung ist bekannt, der Fehler lässt sich exakt
   messen. Testet Geometrie, Homographie, Koordinaten und Ausgabe. Ein
   echtes Modell lässt sich damit **nicht** sinnvoll bewerten.
2. **Automatische Tests (pytest)** für Geometrie, Felderzuordnung,
   Abweichungsrechnung, Sitzungslogik und Konfiguration. Zusätzlich
   **GitHub Actions auf `windows-latest`**, damit sicher ist, dass alles unter
   Windows läuft. Das Gratis-Kontingent für private Repositories reicht dafür.
3. **Echte Fotos:** den Deep-Learning-Teil mit dem Testteil von DeepDarts
   prüfen (echte Kamerabilder mit richtigen Labels, aber Steeldart).
4. **Sichtkontrolle:** Das Programm zeichnet das **berechnete Scheibenraster
   (Ringe und Segmentlinien) zurück ins Kamerabild**. Liegen die Linien auf der
   echten Scheibe, stimmt die Scheibenerkennung. Daneben eine entzerrte
   Draufsicht mit Treffer, Ziel, Referenz und Abweichungspfeil. Alles wird als
   Bild gespeichert und ist direkt für die Arbeit verwendbar.
5. **Bildquellen umschaltbar:** Webcam, Videodatei, Bildordner, synthetisch.
   Das übrige Programm merkt keinen Unterschied.

### 4.10 Trefferanzeige des Boards als Kontrolle

- Nutzbar als **Plausibilitätsprüfung**, aber nur durch **Abtippen**, weil das
  Toledo-301 keine PC-Verbindung hat.
- Das LCD zeigt vermutlich die **Punktzahl** (z. B. «18»), nicht das Feld.
  «18» kann S18, D9 oder T6 sein. Das Programm prüft deshalb, ob die getippte
  Punktzahl zum erkannten Feld passt.
- Nahe an Segmentgrenzen ist ein Unterschied nicht unbedingt ein Fehler. Darum
  den Abstand zur nächsten Grenze mitprotokollieren.
- Für die Felderzuordnung braucht es die Ringradien des Boards (Triple,
  Single-Bull usw.) als einstellbare Verhältnisse. Bis zur Messung
  Standardwerte verwenden.

## 5. Datensätze und eigene Bilder

### 5.1 DeepDarts-Datensatz

- [IEEE DataPort, DOI 10.21227/05e7-xs69](https://ieee-dataport.org/open-access/deepdarts-dataset):
  16'050 Bilder, 2 Teile. D1: 15'000 Smartphone-Bilder frontal. D2: ca. 830
  bis 1050 Bilder aus verschiedenen Winkeln (DSLR). Dateien `images.zip` oder
  bereits zugeschnitten `cropped_images.zip` (800×800), dazu `models.zip`.
- **Lizenz:** Der Datensatz ist als Open Access markiert, Datensätze auf IEEE
  DataPort stehen laut IEEE unter **CC BY 4.0**. Die Seite konnte aus der
  Cloud-Sitzung nicht geöffnet werden. **Der Nutzer soll die Lizenz beim
  Download bestätigen.** Vermutlich ist ein kostenloses IEEE-Konto nötig.
- **Code von DeepDarts** ([wmcnally/deep-darts](https://github.com/wmcnally/deep-darts)):
  **keine Lizenzdatei**, TensorFlow mit Python 3.7. Nicht übernehmen, nur die
  Methode verwenden und das Paper zitieren. Den Code nur lesen, um das
  Labelformat zu verstehen.

### 5.2 Übertragbarkeit auf das Toledo-301 (aus dem Verpackungsfoto)

| Merkmal | Toledo-301 | Steeldart (DeepDarts) | Folge |
|---|---|---|---|
| Farben | schwarz/creme, Doppel/Triple rot/grün, Bull grün/rot | gleich | gut übertragbar |
| Zahlenfolge | Standard, 20 oben | gleich | Referenzpunkte vorhanden |
| Aussenkante Doppelring | klar sichtbar | klar sichtbar | gute Referenzpunkte |
| Oberfläche | Lochraster, breite schwarze Stege | glatt, dünner Draht | Unterschied |
| Darts | Softtip, Kunststoffspitze | Stahlspitze | Unterschied, vor allem bei der Spitze |

**Erwartung (dem Nutzer so gesagt):** Die Scheibe wird vermutlich schon ohne
eigene Bilder einigermassen erkannt. Bei der Dartspitze ist es unsicherer.
Eigene Bilder sind trotzdem nötig, ganz ohne würde Claude nicht starten.

**Auffälligkeit:** Auf dem Verpackungsfoto sieht der untere Bereich bei 19, 3
und 17 verzerrt aus (andere Fluchtlinien, wie ein eingesetzter Keil).
Vermutlich nur die Grafik der Verpackung. Mit Fotos des echten Boards
überprüfen.

### 5.3 Eigene Bilder (reduzierter Plan, vom Nutzer gewünscht)

Der Nutzer hat keine Zeit für ca. 700 Würfe. Vereinbart ist ein gestuftes
Vorgehen: zuerst messen, dann entscheiden.

| Stufe | Würfe | Zeit (geschätzt) | Zweck |
|---|---|---|---|
| 0. Schnelltest | ca. 20 | 15 min | DeepDarts-Modell ohne Nachtraining auf dem Toledo-301 testen. Entscheidet, wie viel nachtrainiert werden muss. |
| 1. Nachtrainieren | 50–150 (in 3–5 Kamerapositionen) | ca. 1 h werfen + 20 min annotieren | Normalfall. Bei gutem Schnelltest eher 50–100. |
| 2. Testsatz | ca. 40, eigene Sitzung | 20 min | Wie genau misst die Kamera? Nur eine Zahl, z. B. «± 4 mm». Bei diesen Würfen die Board-Anzeige abtippen. |
| später | Würfe der Maschine | – | Fallen bei den Probewürfen ohnehin an, werden automatisch zu Trainingsdaten. |

**Aufwand klein halten:**
- Die Scheibenpunkte werden **nur einmal pro Kameraposition** angeklickt.
  Solange die Kamera steht, gelten sie für alle Würfe der Sitzung.
- Die **Dartspitze schlägt das Modell vor**, der Nutzer bestätigt mit Enter
  oder korrigiert mit einem Klick.
- Eigenes, kleines **Annotationswerkzeug** mit OpenCV-Fenster (kein Konto,
  Daten bleiben lokal).
- **Aufnahmeprogramm:** Live-Bild, nach jedem Wurf eine Taste drücken, Bild wird
  gespeichert. Optional die Anzeige des Boards eintippen.

**Abwechslung bei der Aufnahme:** Kamerapositionen links, rechts, hoch, tief,
nah, fern, bis ca. 45° schräg. Verschiedenes Licht (Tageslicht, Lampe,
dunkel). Treffer über die ganze Scheibe verteilt. Testsatz nie zum
Trainieren verwenden.

**Webcam-Kriterien** (ohne bestimmtes Modell): mindestens 1080p, Fokus und
Belichtung möglichst manuell einstellbar, kein Fischauge (Blickwinkel
höchstens ca. 80°). Empfohlene Position für den Anfang: seitlich, leicht
erhöht, 30–45° schräg.

**Schon jetzt möglich:** Handyfotos des echten Boards (frontal und schräg, je
mit steckendem Dart) helfen für den Schnelltest und um die Auffälligkeit aus
5.2 zu klären.

## 6. Geplante Projektstruktur

```
pyproject.toml, uv.lock
config/standard.yaml          Einstellungen (Radius in mm, Ringverhältnisse,
                              Ziel, Kamera, Modellpfad, Backend …)
src/dartvision/
  geometry.py                 Scheibenmodell, Referenzpunkte, Koordinaten,
                              Felder, Homographie
  camera.py                   Bildquellen (Webcam, Datei, Ordner, synthetisch)
  detector.py                 Schnittstelle der Erkennung
  detect_dl.py                YOLO26-Inferenz (OpenCV-DNN / ONNX Runtime)
  measure.py                  Bild → Treffer in Scheibenkoordinaten
  session.py                  Referenz, Ziel, Abweichungen, CSV-Protokoll
  overlay.py                  Kontrollbilder (Raster im Kamerabild, Draufsicht)
  synthetic.py                virtuelle Kamera
  correction.py, arduino.py   nur Platzhalter für später
Befehle (`uv run python -m dartvision …`): live | aufnehmen | annotieren | datensatz |
                              trainieren | exportieren | auswerten | benchmark
tests/
docs/
  Einrichtung.md              Schritt für Schritt für Windows, inkl. NVIDIA-Treiber
  So-funktioniert-die-KI.md   verständliche Erklärung für die Arbeit
  Datenaufnahme.md            Anleitung Aufnahme und Annotation
  Grenzen.md                  was ungeprüft ist, Genauigkeitsgrenzen
  Quellen.md                  Quellen und Lizenzen
  Plan.md                     der Plan (aus diesem Dokument)
  bilder/toledo-301-karton.jpg
```

## 7. Erledigt und nächste Schritte

### Erledigt

- Recherche: OpenCV 5, YOLO26, DeepDarts, weitere Projekte, Lizenzen,
  Paketversionen.
- Plan erstellt und zweimal nach Rückmeldung angepasst (nur Deep Learning,
  weniger eigene Bilder, kein Methodenvergleich). **Vom Nutzer bestätigt.**
- Board identifiziert (Toledo-301), Verpackungsfoto liegt im Repository.
- **Etappe 1 (4.10.2026):** `pyproject.toml` + `uv.lock`,
  `config/standard.yaml`, Paket `src/dartvision/` mit `geometry.py`,
  `config.py`, `camera.py`, `detector.py`, `measure.py`, `session.py`,
  `overlay.py`, `synthetic.py`, `images.py`, `cli.py` (Befehle `info`,
  `demo`), Platzhalter `correction.py` und `arduino.py`. 95 Tests (pytest)
  laufen durch. GitHub-Actions-Workflow `.github/workflows/tests.yml`
  (windows-latest). Dokumentation `docs/Plan.md`, `docs/Einrichtung.md`,
  `docs/Grenzen.md`, `docs/Quellen.md`.
- **Etappe 2 (4.10.2026):** uv 0.12.23 und Python 3.12.15 installiert,
  `uv sync` ausgeführt. NVIDIA-Treiber 616.56 war schon vorhanden. VS Code
  ist nicht installiert (freiwillig, Nutzer noch nicht gefragt).

### Nächste Schritte

1. ~~Grundgerüst~~ erledigt.
2. ~~Einrichtung~~ erledigt. **Nutzer:** Demo einmal selbst laufen lassen
   (`uv run python -m dartvision demo --anzeigen`, siehe
   `docs/Einrichtung.md`).
3. **Claude:** Deep-Learning-Teil: Umwandlung DeepDarts → YOLO-Format (mit den
   berechneten Punkten 5–9), Trainings- und Exportskript, `detect_dl.py`,
   Aufnahme- und Annotationswerkzeug, Benchmark. **Nutzer:** DeepDarts
   herunterladen (Lizenz prüfen), erstes Training auf der RTX 4090.
4. **Nutzer:** Schnelltest mit ca. 20 Würfen, danach je nach Ergebnis 50–150
   eigene Würfe aufnehmen und annotieren. **Claude:** Nachtrainieren
   begleiten.
5. Testsatz (ca. 40 Würfe), eine Genauigkeitszahl, Messung der Laufzeit auf dem
   schwächeren PC.
6. Später: Korrektur und Arduino.

## 8. Offene Fragen an den Nutzer

1. ~~OK zum Plan?~~ Ja (4.10.2026).
2. ~~Ausgabe pro Wurf~~ Ja, Standardziel Bullmitte (4.10.2026). Änderungen
   später möglich.
3. **Fotos des echten Boards** (frontal und schräg, mit steckendem Dart),
   sobald es ausgepackt ist und hängt.
4. **Masse des Boards** nachmessen: Durchmesser der Doppelring-Aussenkante,
   wenn möglich auch Triple-Ring, Single-Bull, Bull (für mm-Ausgabe und
   Felderzuordnung).
5. **Was zeigt das LCD nach einem Wurf?** Nur die Punktzahl oder auch das Feld
   (Single/Double/Triple)?
6. ~~DeepDarts-Lizenz~~ Erledigt 5.10.2026: Seite zeigt «Open Access» mit Zitierangabe (IEEE: CC BY 4.0), eingetragen in docs/Quellen.md.
7. **Repository** am Ende öffentlich machen? (Empfehlung ja, Entscheid beim
   Nutzer, nicht dringend.)
8. **VS Code** installieren? Freiwillig, nur zum Anschauen von Code und
   Bildern. Noch nicht entschieden.
9. **uv im eigenen PowerShell-Fenster:** Hat das Neuladen des Suchpfads
   geholfen oder musste uv neu installiert werden? (Antwort ausstehend)
10. **Alte fehlgeschlagene Testläufe** auf GitHub (Actions): Sie verweisen
    noch auf die alten Commits mit der E-Mail-Adresse. Der Nutzer löscht sie
    selbst (Claude löscht keine Daten endgültig).

## 9. Ehrliche Grenzen (dem Nutzer so mitgeteilt)

**Ohne echte Kamera nicht prüfbar:**
- wie gut das Modell auf dem Toledo-301 funktioniert
- Autofokus und automatische Belichtung der Webcam
- Linsenverzerrung
- Timing (wann der Dart wirklich ruhig steckt)
- Vibrationen der Maschine

**Grenzen der Genauigkeit (Schätzungen, nicht gemessen):**
- Bei 1080p etwa 0,5–0,8 mm pro Pixel auf der Scheibe. Punktfehler des Modells
  typisch 1–3 Pixel, dazu Homographiefehler. Realistisch **etwa 2–5 mm**.
- Schräge Kameras verschlechtern die Auflösung in einer Richtung.
- Linsenverzerrung billiger Webcams kann einige mm ausmachen. Falls nötig, eine
  Kamerakalibrierung mit ausgedrucktem Schachbrettmuster ergänzen
  (`cv.calibrateCamera`).
- Wenn der Dart seinen eigenen Eintrittspunkt verdeckt, wird der Fehler
  grösser. Kameraposition wichtig.
- Softtip-Darts stecken in Löchern. Der Trefferort ist auf das Lochraster
  «gerundet» (einige mm). Feiner zu messen hat physikalisch keinen Sinn.
- Die mm-Werte sind nur so genau wie der gemessene Radius. Die normierten
  Werte betrifft das nicht.
- Die Streuung der Maschine ist vermutlich grösser als der Messfehler.

## 10. Quellen

- OpenCV 5.0.0: [Release](https://github.com/opencv/opencv/releases/tag/5.0.0),
  [Übersicht](https://opencv.org/opencv-5/),
  [YOLO in OpenCV 5 (Doku)](https://docs.opencv.org/5.0/tutorials/dnn/dnn_yolo/dnn_yolo.html),
  [OpenCV 5 + YOLO26 (LearnOpenCV)](https://learnopencv.com/opencv-5-cpp-object-detection-yolo26/).
  Lizenz Apache-2.0.
- Ultralytics YOLO26: [GitHub](https://github.com/ultralytics/yolo26),
  [ultralytics](https://github.com/ultralytics/ultralytics). Lizenz AGPL-3.0.
- DeepDarts: McNally, Walters, Vats, Wong, McPhee: «DeepDarts: Modeling
  Keypoints as Objects for Automatic Scorekeeping in Darts using a Single
  Camera», CVSports 2021, [arXiv 2105.09880](https://arxiv.org/abs/2105.09880).
  [Datensatz](https://ieee-dataport.org/open-access/deepdarts-dataset)
  (DOI 10.21227/05e7-xs69), [Code](https://github.com/wmcnally/deep-darts)
  (ohne Lizenz), [IEEE DataPort zu Lizenzen](https://ieee-dataport.org/node/736).
- Weitere Projekte, nur als Referenz, nicht verwendet:
  [dart-sense](https://github.com/bnww/dart-sense) (CC BY-NC 4.0,
  «non-distributable», YOLOv8 mit denselben 4 Referenzpunkten),
  [Scored](https://github.com/Der-Penz/Scored) (unfertig),
  [SmartDart](https://github.com/Nick-Hageman/SmartDart).
- Board: Verpackungsfoto im Repository. Online als «Carromco Toledo-301»
  gelistet, z. B. [billiger.de](https://www.billiger.de/pricelist/4564987740-carromco-toledo-301-elektronische-dartscheibe-inkl-6-softdarts).
- Quellen und Lizenzen der installierten Pakete: `docs/Quellen.md`.

## 11. Arbeitsumgebung und Arbeitsweise (für neue Sitzungen wichtig)

### Installationen nur nach Rückfrage

Der Nutzer erlaubt Installationen **mit kurzer Rückfrage und Begründung**,
sofern alles dokumentiert wird (Protokoll in `docs/Einrichtung.md`). Nächste
Installation: Trainingspakete (PyTorch mit CUDA, Ultralytics, ONNX Runtime)
für Etappe 3, ca. 3 GB. Vorher fragen.

### Git, GitHub und E-Mail-Adresse

- Commits laufen unter `Veymont <337701506+Veymont@users.noreply.github.com>`
  (lokale Git-Einstellung dieses Repositories). **Die echte E-Mail-Adresse
  des Nutzers darf nirgends erscheinen**, weder in Commits noch in Dateien.
  Am 4.10.2026 wurde dafür die Geschichte von `main` und des Branches neu
  geschrieben (der «Initial commit» enthielt die Adresse).
- Nach Commits auf den Branch pushen ist erlaubt.
- **Übernahme nach `main`: seit 11.10.2026 darf Claude das ohne Rückfrage
  tun, wann immer es sinnvoll ist** (Entscheid des Nutzers), nur mit grünen
  Tests (lokal und GitHub), und muss den Nutzer danach informieren. Üblich:
  Fast-Forward vom Kamera-Branch (`git push origin HEAD:main`, vorher prüfen,
  dass origin/main ein Vorfahre ist). Branches nie löschen. (Früher: PR #1
  am 5.10.2026, danach Rückfrage vor jeder Übernahme.)
- GitHub CLI `gh` ist installiert und als Veymont angemeldet
  (`C:\Program Files\GitHub CLI\gh.exe`, in der Bash-Shell ggf.
  `export PATH="$PATH:/c/Program Files/GitHub CLI"`). Damit Testläufe
  lesen: `gh run list`, `gh run view <id> --log-failed`.
- GitHub Actions läuft grün (seit Commit «setup-uv mit vollständiger
  Versionsnummer»). Bei Actions immer exakte Versions-Tags prüfen
  (`gh api repos/<owner>/<repo>/git/matching-refs/tags/v`), die Kurzform
  gibt es nicht bei jedem Projekt.

### uv-Befehle in Claude-Sitzungen

Die Claude-Desktop-App leitet Schreibzugriffe auf `%APPDATA%` und
`%LOCALAPPDATA%` in einen versteckten Ordner um
(`%LOCALAPPDATA%\Packages\Claude_…\LocalCache`). Python wurde deshalb nach
`C:\Users\mr_st\.uv\python` installiert. Die `.venv` des Projekts verweist
dorthin. **Vor jedem uv-Befehl in einer Claude-Sitzung setzen (PowerShell):**

```powershell
$env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")
$env:UV_PYTHON_INSTALL_DIR = "C:\Users\mr_st\.uv\python"
$env:UV_CACHE_DIR = "C:\Users\mr_st\.uv\cache"
```

Die erste Zeile lädt PATH neu, damit `uv` gefunden wird. uv liegt unter
`%LOCALAPPDATA%\Microsoft\WinGet\Packages\astral-sh.uv_Microsoft.Winget.Source_8wekyb3d8bbwe`.
Im normalen Terminal des Nutzers braucht es das alles nicht.

**Seit 11.10.2026 liegt der Kamerateil im Ordner `Kamera/`** (pyproject,
uv.lock, `.venv`, daten, modelle, datensaetze, sitzungen). Die
Claude-Sitzung startet im Repo-Hauptordner; Befehle deshalb mit
`uv run --directory C:\Users\mr_st\Dartwurfmaschine\Kamera python -m ...`
(passt zur Erlaubnisregel `PowerShell(uv run *)` in
`.claude/settings.local.json`, die auch die uv-Umgebungsvariablen setzt).
Der Nutzer arbeitet mit `cd C:\Users\mr_st\Dartwurfmaschine\Kamera`.

### Smart App Control

Windows 11 Smart App Control ist aktiv und blockiert neu erzeugte, nicht
signierte .exe-Dateien, z. B. eine von uv erzeugte Startdatei `dart.exe`.
**Sicherheitseinstellungen nicht ändern.** Deshalb gibt es in
`pyproject.toml` keinen `[project.scripts]`-Eintrag. Das Programm startet
immer mit `uv run python -m dartvision <befehl>`. Tests seit 10.10.2026 mit
`uv run python -m pytest -q` (die Startdatei `pytest.exe` ist auch blockiert).

Am 10.10.2026 blockierte SAC auch uvs Startprogramm `.venv\Scripts\python.exe`.
Kurz ersetzt durch das offizielle Startprogramm von Python; danach hat der
Nutzer **SAC selbst ausgeschaltet** (10.10.2026). Das uv-Startprogramm ist
wieder eingesetzt. Für Claude gilt eine Erlaubnisregel für `uv run`
in `.claude/settings.local.json` (PowerShell-Tool verwenden, dort ist uv im
PATH und die uv-Umgebungsvariablen kommen aus den Einstellungen).
Ausführen neuer Arten von Aktionen beim ersten Mal kurz nachfragen.

### Entscheide bei der Umsetzung von Etappe 1

- **Koordinaten und Klassen** wie in 4.2 bis 4.4. `CLASS_NAMES` in
  `geometry.py` legt die YOLO-Klassennummern fest (cal_1 … cal_8 = 0 … 7,
  bull = 8, tip = 9) und darf nicht mehr geändert werden.
- **Ringmasse** werden in der Konfiguration als **Durchmesser in mm**
  eingetragen (einfacher zu messen). Die normierten Radien werden daraus
  berechnet. Bis zur Messung gelten die WDF-Steeldartmasse (Radius 170 mm).
- **Äusseres Bull** zählt einstellbar 25 oder 50 Punkte (`bull_outer_score`),
  weil manche Softdart-Boards 50 zählen.
- **Zielangabe:** Feldname (`BULL`, `SB`, `S20`, `D16`, `T20`) oder `[x, y]`
  in mm. Bei `S20` wird das grosse äussere Single-Feld verwendet.
- **CSV:** Semikolon als Trennzeichen, Punkt als Dezimalzeichen, UTF-8 mit
  BOM. So öffnet Excel mit Schweizer Einstellung die Datei direkt. Spalten
  siehe `CSV_COLUMNS` in `session.py`. Fehlgeschlagene Messungen bekommen
  eine Zeile mit dem Fehlertext in `status`. Der erste **gültige** Wurf ist
  die Referenz.
- **Musterlösungs-Detektor** (`GroundTruthDetector` in `synthetic.py`):
  nimmt die richtige Lösung der virtuellen Kamera und verfälscht sie mit
  Pixelrauschen, fehlenden Punkten und Fehlerkennungen. Damit lässt sich
  alles ausser der KI prüfen. Ohne Rauschen ist der Fehler kleiner als
  0.01 mm.
- **Detector-Schnittstelle:** `detect(frame: Frame) -> Detection`. Ein
  KI-Detektor (Etappe 3) gibt Punkte in Pixeln des **ganzen** Bildes zurück.
  Den 800×800-Ausschnitt erledigt er intern.
- **Webcam** über DirectShow (`cv.CAP_DSHOW`), ungeprüft.
- **Bilddateien** werden über `images.py` gelesen und geschrieben, weil
  `cv.imread` und `cv.imwrite` unter Windows an Umlauten im Pfad scheitern.
- **Text in Bildern** nur ASCII (ae, oe, ue), weil OpenCV nichts anderes
  zeichnen kann.

### Etappe 3: Stand und Entscheide (4.10.2026)

- **Trainingspakete** in der Gruppe `train` (PyTorch 2.14.1 mit CUDA 13.0
  über den Index `pytorch-cu130`, torchvision 0.29.1, Ultralytics 8.4.173,
  onnx, pandas). Installieren mit `uv sync --all-groups`. `uv sync` allein
  entfernt sie wieder. `[tool.uv] environments` ist auf Windows beschränkt.
  Die RTX 4090 wird erkannt (Treiber unterstützt CUDA bis 13.4).
- **Geschrieben:** `deepdarts.py` (Umwandlung, Befehl `datensatz`),
  `training.py` (Befehle `trainieren`, `exportieren`), `detect_dl.py`
  (`OnnxDetector`, zwei Durchgänge, OpenCV-DNN oder ONNX Runtime),
  `evaluate.py` (Befehl `auswerten`, misst u. a. PCS wie im DeepDarts-Paper),
  Befehl `benchmark`. Konfiguration hat neu den Abschnitt `model`.
- **Rauchtest erfolgreich:** synthetischer Mini-Datensatz -> 1 Epoche
  Training -> ONNX -> OpenCV-DNN und ONNX Runtime liefern identische
  Ausgaben `[1, 300, 6]`.
- **Wichtig beim Export:** `nms=False` angeben, sonst exportiert Ultralytics
  8.4 die Rohausgabe `[1, 14, N]` statt des NMS-freien Kopfs.
- **Ultralytics-Einstellungen:** keine Nutzungsstatistik (`sync: False`),
  kein automatisches Nachinstallieren (`YOLO_AUTOINSTALL=false`),
  vortrainierte Gewichte in `modelle/basis/`.
- **Augmentation:** kein Spiegeln (`fliplr=0`, `flipud=0`), kleine Drehung
  (5°), leichte Perspektive, Mosaik, Farbe/Helligkeit. DeepDarts selbst
  spiegelt und dreht nur die Darts in einer entzerrten Ansicht und lässt die
  Referenzpunkte stehen. Das ist eine mögliche spätere Verbesserung.
- **Ausschnitt für Durchgang 2:** halbe Breite = 1.33 × Radius der
  Doppelring-Aussenkante, so gross wie in den DeepDarts-Bildern.
- **DeepDarts** liegt in `daten/deepdarts` (vom Nutzer entpackt, 16'050
  Bilder + labels.pkl). `datensatz` hat daraus `datensaetze/deepdarts`
  gemacht (Aufteilung D1 12000/1000/2000, D2 830/70/150, harte Links statt
  Kopien). Stichprobe mit eingezeichnetem Raster: alle Labels korrekt.
  Lizenz vom Nutzer geprüft: Open Access mit Zitierangabe (CC BY 4.0).
- **Erstes Modell** `deepdarts_n` (yolo26n, scale 0.3): Abbruch nach 57
  Epochen (55 min). Exportiert nach `modelle/dartvision_v1_skalierung03.onnx`
  (aktuell auch noch `modelle/dartvision.onnx`). Testergebnisse (ein
  Durchgang): D1 PCS 89.0 %, Spitzen gefunden 94.7 %, Fehler 1.1 mm;
  D2 PCS 69.3 %, 89.6 %, 1.3 mm. Bei genau einem Dart: 97.3 % (D1) bzw.
  100 % (D2) gefunden. Mit `min_confidence` 0.1 bei D1 99.1 % gefunden, aber
  ca. 1.6 % Bilder mit zusätzlicher Fehlerkennung; Entscheid mit echten
  Toledo-Bildern treffen. Benchmark i9: 20–30 ms pro Bild.
- **Problem entdeckt: kleine Scheiben.** Auf Webcam-Bildern ist die Scheibe
  kleiner als in den DeepDarts-Ausschnitten. Modell 1 fand sie nur, wenn der
  Doppelring mind. ~70 % der Bildhöhe einnahm. Gegenmassnahmen:
  (1) **Suchfenster** in `detect_dl.py` (ganzes Bild, dann quadratische
  Ausschnitte Mitte/links/rechts): damit 97–100 % Scheibe erkannt bis 30 %
  Bildhöhe, Spitzen bei 40 % noch 93 %, bei 30 % nur 64 %.
  (2) **Zweites Modell** `deepdarts_n_s075` mit `scale=0.75` (25–175 %),
  80 Epochen in 1 h 22 min, exportiert nach
  `modelle/dartvision_v2_skalierung075.onnx` und **als Standard nach
  `modelle/dartvision.onnx` kopiert**. Mit verkleinerten Testbildern
  (300 D1, zwei Durchgänge): Spitzen gefunden bei 50/40/30/25 % Bildhöhe
  93.0/93.0/92.0/91.2 % (Modell 1: 92.5/93.0/63.6/0 %), Fehler 1.1–1.5 mm,
  56 ms pro Bild. Normale Testsätze: D1 PCS 88.8 %, D2 PCS 62.7 %
  (Modell 1: 89.0 / 69.3 %; D2 nur 150 Bilder).
  Empfehlung: Doppelring ≥ 30 %, besser ≥ 40 % der Bildhöhe;
  `MIN_BOARD_FRACTION` im Befehl `kamera` = 0.30.
- **Erster Toledo-Test (5.10.2026):** 17 Handyfotos in `daten/handy`
  (12 MP, 5 hochkant, eines ohne Dart, Doppelring nur ca. 15–20 % der
  Bildhöhe, Board vor grosser Pinnwand). Modell v2 erkennt das Toledo-301
  nicht, auch nicht in vergrösserten Ausschnitten (max. 1–2 Referenzpunkte
  im Scheibenausschnitt). Ursache: anderes Aussehen (breite D/T-Ringe,
  Lochraster, Zahlen auf Plättchen, Gehäuse). **Nächster Schritt:** Nutzer
  annotiert die Handyfotos (`annotieren daten/handy`, jetzt mit Zoom per
  Mausrad), dann v3 nachtrainieren. Beobachtung zum LCD: Beschriftung
  «SCORE», «CRICKET», «DOUBLE 20 19 18 17 16 15 B». Was nach einem Wurf
  angezeigt wird, ist noch offen.
- **Ringverhältnisse des Toledo-301** aus einer fast frontalen Nahaufnahme
  gemessen (Median über 137 Strahlen, relativ zur Doppelring-Aussenkante):
  Doppel innen 0.951, Triple aussen 0.617, Triple innen 0.577, Single-Bull
  0.092. Steeldart: 0.953 / 0.629 / 0.582 / 0.094. Also kaum Unterschied;
  Nachmessen in mm bleibt trotzdem nötig (für die mm-Werte). Beim Annotieren
  klickte der Nutzer zuerst zu weit aussen (schwarzer Lochring ausserhalb
  des Doppelrings), Hinweis im Fenster und in Datenaufnahme.md ergänzt.
- **Modell v3 (5.10.2026, Standard):** v2 weitertrainiert mit DeepDarts +
  17 Handyfotos schwarz (`datensaetze/v3_handy_schwarz`, eigene Bilder
  30-fach, Validierung DeepDarts). Test auf 21 Fotos weiss
  (`daten/handy_weiss`, ohne Modellvorschläge annotiert): Scheibe 100 %
  (v2: 0 %), Spitzen 31 % (5/16), Fehler 1.5 mm, 5 Fehlerkennungen. Kein
  Vergessen auf DeepDarts. Release `modell-v3`, Tag auf 73bcfab.
  `auswerten --bilder daten/handy_weiss` liest die Annotationen direkt.
- **Modell v4 (Standard, Release modell-v4):** v3 weitertrainiert
  mit allen 38 Handyfotos (`datensaetze/v4_handy_alle`), 30 Epochen, fertig.
  Ergebnisse in `docs/Modelle.md`.
  Kein unabhängiger Toledo-Test mehr übrig: der nächste ehrliche Test sind
  die ersten Webcam-Würfe.
- **Webcam-Test (6.10.2026):** StreamCam, Fokus 0 in der Konfiguration, ca.
  1 m, fast frontal, Doppelring ca. 40 % der Bildhöhe. 20 Würfe von Hand in
  `daten/eigene/test_v4_schwarz` und `test_v4_weiss`, ohne Modell annotiert.
  **Fester Webcam-Testsatz, nie trainieren.** Ergebnis v4: Scheibe 100 %,
  Spitzen nur 4/10 (schwarz) und 3/10 (weiss), Fehler 3–4 mm; meist gar
  kein Kandidat. Ursache: Darts auf der Webcam klein (ca. 0.75 mm/px),
  seitlich, weich. Nächster Schritt: Webcam-Trainingsbilder (Farben
  gemischt, mehrere Kamerapositionen mit Taste k), annotieren mit
  v4-Vorschlägen, dann v5.
- **Modell v5 (6.10.2026, Standard, Release modell-v5):** v4 weitertrainiert
  mit DeepDarts + Handyfotos + `daten/eigene/training_webcam1` (66 Bilder,
  Duplikate nach `aussortiert/` verschoben, Protokoll korrigiert). Webcam-
  Testsatz: Spitzen 20/20, Median 1.6–1.8 mm, Feld 18/20, keine falschen
  Spitzen. Neu: `detection.min_tip_confidence` 0.05 (Referenzpunkte 0.25),
  gewählt mit Blick auf den Testsatz, deshalb mit neuem Testsatz prüfen.
  Nächster Schritt: Testsatz von links (je 20 pro Farbe + leere), dann
  Etappe 5 (Genauigkeitszahl, Laufzeit Maschinen-PC).
- **Farbprüfung (6.10.2026, Wunsch des Nutzers):** `color_check.py`,
  Rasterprüfung (80 Farbstichproben) und Feldprüfung (Farbe neben dem
  Treffer). **Nur Zusatz, ändert nie das Ergebnis der KI** (ausdrücklicher
  Wunsch: Schatten der Stege können täuschen). Auf 179 annotierten Bildern:
  Raster 99 %, Feld 0 Fehlalarme / 13 unsicher von 117; falsches
  Nachbarsegment nur ca. 40 % erkannt. Abschaltbar mit
  `detection.color_check: false`.
- **Vorgehen ab jetzt (vom Nutzer vorgeschlagen, 6.10.2026):** Runden mit
  je ca. 40 Trainingswürfen von links, Training, Messung an einem festen
  Testsatz von links (NEU: eine Sitzung `test_links` mit 4 verschiedenen linken
  Kamerapositionen, je 5 schwarz + 5 weiss + 1 leer, Farbe per Taste f; ohne
  Modell annotiert, mit `--anzeige`), Lernkurve führen. Aufhören, wenn die
  Zeit ausgeht oder zwei Runden kaum noch etwas bringen; danach andere Winkel.
  Noch zu bauen: Befehl für die Lernkurve über alle Modellversionen.
- **Verbesserungsplan (6.10.2026, Wunsch des Nutzers):** `docs/Verbesserungsplan.md`
  mit 10 Ideen und Reihenfolge A–F. Der Nutzer hat beim Annotieren von
  training_webcam1 leicht verschobene Raster übernommen (Idee 10). Ausgangswerte: Raster KI gegen Annotation
  1.0–1.1 mm (max 1.4 mm), Spitze Median 1.7 mm. PR #2 (Etappe 4) am
  6.10.2026 nach main übernommen.
- **Entscheide zum Verbesserungsplan (6.10.2026):** Idee 6 (LCD) gestrichen
  («Schummeln»), Idee 2 (leeres Bild vor dem Wurf) vorerst gestrichen.
  Schwerpunkte: mehr Trainingsdaten, Idee 3 (41 Punkte), Ideen 4/10.
- **Feinanpassung (Idee 4) umgesetzt:** `refine.py`, gelernte
  Durchschnittsscheibe `modelle/scheibenvorlage.npy` (Befehl `vorlage`, aus
  allen `daten/eigene/*` ausser `test*`), ECC-Verfahren, Sicherung max.
  5 mm. Raster gegen Annotation 1.0–1.15 → 0.75–0.83 mm. In `measure()` und
  `auswerten` aktiv (`detection.refine`), in der Demo aus. Ein ideales
  Farbmodell funktionierte NICHT (breite Stege des Toledo-301).
- **Runde 1 rollender Test (7.10.2026):** test_links annotiert (neu, ohne Modell,
  mit Hilfe der beim Aufnehmen getippten Punktzahl im Annotationsfenster),
  v5 getestet: 44/49 Spitzen, Median 2.4 mm, Feld 86 %, keine falschen
  Spitzen auf leeren Scheiben (Details docs/Modelle.md, Lernkurve). Danach
  Ordner umbenannt in **training_links1** und mittrainiert: Modell v6
  (datensaetze/v6, Start v5 last.pt, 30 Epochen), Vorlage neu aus 121 Bildern.
  Erste Annotation liegt als annotationen_erster_versuch.json daneben.
- **Runde 2 (7.10.2026):** test_runde2 (99 Würfe, 4 linke Positionen, kein leeres
  Bild; Bild 0023 aussortiert) ohne Modell annotiert. v6 besser als v5
  (55 gegen 48 von 99), Einbruch durch Position 4 (lange Darts im Bild).
  **v6 ist Standard** (Release modell-v6). Ordner umbenannt in
  training_links2. Vorlage aus 220 Bildern. **v7**: erster Lauf brach nach
  21 Epochen ab (Early Stopping auf DeepDarts-Validierung, beim
  Weitertrainieren falsch) -> modelle/training/v7_abgebrochen_21. Neu: Option
  `trainieren --geduld 0` (kein Abbruch); beim Weitertrainieren mit eigenen
  Bildern IMMER --geduld 0 verwenden. v7 neu trainiert mit 30 Epochen. Nutzer: weisse Spitzen beim Annotieren
  leichter zu erkennen. v7 (modelle/dartvision_v7_2026-10-07.onnx) auf
  test_v4: schwarz 10/10 Median 1.6 mm, weiss 9/10 1.5 mm, praktisch wie v6;
  noch kein Release, Entscheid mit Runde 3.
- **10.10.2026, Neuer Schwerpunkt:** Engpass ist die Spitze, nicht das Raster.
  Ideen 3/10 nach hinten; Idee 2 (leeres Bild automatisch beim Aufnehmen)
  vom Nutzer für später vorgemerkt.
  - **Mehrfachauswertung (Idee 1) umgesetzt:** `model.tta` / `auswerten --tta N`
    (Standard 1 = aus). v6 auf Runde 2: 55 -> 61/99 Spitzen, Feld 48.5 -> 52.5 %,
    Test von vorne unverändert. Mit Runde 3 (leere Bilder!) auf falsche
    Spitzen prüfen, dann evtl. einschalten.
  - **Grösstes Modell YOLO26x** (Wunsch des Nutzers: das grösste, das in die
    24 GB passt). Gemessen pro Durchgang 800×800: n 22 ms, s 55, m 143,
    l 184, x 380 ms auf dem Prozessor (i9-13900K); x auf der 4090 ca. 20 ms.
    Mit zwei Durchgängen ist x auf dem Prozessor bei ca. 0.85 s pro Bild
    (Nutzer: läuft fast immer auf der 4090, für Demos kurz ohne). Grundgewichte
    `modelle/basis/yolo26x.pt` (113 MB, mit OK geladen). Training
    **v8x** gestartet: datensaetze/v7/data.yaml (DeepDarts + alle eigenen
    Trainingsordner), Start bei den COCO-Gewichten, 100 Epochen, Batch 12
    (19 GB), `--geduld 0`. **Fertig 11.10.2026** nach 12.7 h, beste Epoche
    100. Dateien `modelle/dartvision_v8_2026-10-11.onnx` und `.pt`. Test von
    vorne: 20/20 Spitzen, 20/20 Felder, Median 1.3/1.0 mm. DeepDarts (OHNE
    Feinanpassung messen, die Toledo-Vorlage verfälscht fremde Scheiben):
    D1 PCS 94.2 % (v6 87.8), D2 79.3 % (v6 68.7). Noch kein Release, nicht
    Standard: Entscheid mit Runde 3 (v6/v7/v8, je mit und ohne `--tta 5`).
  - **Backend `torch`** (Grafikkarte): lädt die .pt-Datei mit gleichem Namen
    wie die ONNX-Datei über Ultralytics, `auswerten --backend torch`.
    v8: 28 ms pro Bild, mit tta 5 91 ms. Achtung: Zeitmessung von OpenCV im
    selben Prozess wie PyTorch ist stark verfälscht (Threads), getrennt messen.
  - **Runde 3 (11.10.2026):** 210 Bilder, 5 Positionen, 171 Würfe + 39 leer
    (Bild 95: Eingabe auf Wunsch des Nutzers von 13 auf 26 korrigiert).
    Auswertung wie an der Maschine (sicherste Spitze, Skript
    scratchpad/r3_analyse.py): v8 5× Feld 75 %, 132/136 Messungen < 10 mm,
    v7 5× 73 %, v6 61 %; 0 falsche Treffer auf leeren Scheiben bei allen.
    v8 lässt Würfe aus (Pos 1: 25 %, Darts zeigen zur Kamera; Pos 5).
    Schwelle 0.01 statt 0.05 brächte +6 Messungen (5 richtig), an Runde 3
    abgelesen, deshalb erst mit Runde 4 prüfen. Details docs/Modelle.md.
  - **Projektaufteilung (11.10.2026, Entscheid des Nutzers):** zwei Ordner im
    selben Repo, gross geschrieben: `Kamera/` (alles Bisherige) und
    `Steuerung/` (Maschinensteuerung mit Arduino, eigener Chat, eigener Branch
    in einem Worktree, arbeitet nur in `Steuerung/`). `Steuerung/README.md`
    mit Schnittstelle angelegt. **main = 304fc19** (Fast-Forward mit OK des
    Nutzers). **Umbau erledigt (11.10.2026, nach v9):** src, tests, config,
    docs, pyproject.toml, uv.lock, .python-version, UEBERGABE.md mit git mv
    nach `Kamera/`; lokale Ordner daten, datensaetze, modelle, sitzungen,
    weights mitverschoben; absolute Pfade in datensaetze/*/data.yaml und
    *.txt umgeschrieben (Ultralytics-Caches als *.cache.alt beiseite);
    `.venv` in Kamera neu (uv sync --all-groups); alte `.venv` als
    `.venv_alt` im Hauptordner (kann weg). CI mit working-directory Kamera.
    README im Hauptordner = Projektüberblick, `Kamera/README.md` = Kamerateil.
    Die Steuerung (eigener Chat) arbeitet nur in `Steuerung/`.
  - **v9 (11.10.2026):** v8 weitertrainiert mit training_links3, 30 Epochen,
    3.8 h, exportiert aus last.pt (`modelle/dartvision_v9_2026-10-11.onnx`
    und `.pt`). Von vorne 20/20 Felder, Median 1.3/1.0 mm (wie v8);
    DeepDarts ohne Feinanpassung D1 94.4 %, D2 78.7 % (v8 94.2/79.3), kein
    Vergessen. Noch nicht Standard und kein Release: unabhängiger Test von
    links erst mit Runde 4.
  - **Durchsicht 11.10.2026:** Backend torch fällt ohne Grafikkarte/PyTorch
    automatisch auf opencv (tta 1) zurück; `auswerten` zeigt zusätzlich
    «wie an der Maschine» (sicherste Spitze, nach Position/Farbe, leere
    Scheiben; Spalten in der CSV); `trainieren` empfiehlt bei `--geduld 0`
    last.pt; Texte «Board-Anzeige» -> «selbst abgelesene Punktzahl» (LCD-Regel);
    Ringverhältnisse geprüft: 318/319 abgelesene Punktzahlen passen zur
    Geometrie, Bull aussen 25 richtig, nur der absolute Durchmesser (340 mm)
    ist nicht nachgemessen; Grenzen.md neu geschrieben.
  - **Features 11.10.2026 (Wunsch des Nutzers):**
    - `backend: auto` (Standard): misst DirectML auf allen Grafikkarten,
      ONNX Runtime CPU und OpenCV und nimmt das Schnellste; tta wird 1, wenn
      ein Bild sonst > 1 s braucht. `onnxruntime` ersetzt durch
      `onnxruntime-directml` 1.24.4 (Windows, enthält auch CPU). Auf diesem PC:
      4090/DML 13 ms, CPU 308 ms, Intel UHD 770 714 ms pro Durchgang. DML auf
      Runde 3: 129/171 Felder (torch fp16: 132), D1 94.2 %, vorne 20/20.
      `backend: torch` bleibt als Option.
    - Feldwahrscheinlichkeit (`probability.py`, `detection.position_sigma_mm:
      1.3`, aus Runde 3 v8 bestimmt, kalibriert), Hinweis «Feld unsicher» < 80 %.
    - `RasterWatch` in session.py: Warnung «Kamera verrutscht?» ab 2 mm
      Verschiebung zum ersten Raster der Sitzung (`reset()` nach bewusstem
      Umstellen). Neue CSV-Spalten feld_sicherheit_prozent,
      feld_wahrscheinlich, kamera_verschiebung_mm.
    - Befehl `lernkurve [--messen]`: alle Versionen aus
      config/modellversionen.yaml, gleiche Einstellungen (tta 1, ohne
      Feinanpassung), Ergebnisse docs/lernkurve.csv, Diagramm
      docs/bilder/lernkurve.png. Neue Versionen dort eintragen.
    - Doppelring-Aussenkante vom Nutzer gemessen: genau 340 mm.
    - Spitzenfarbe weiss (Begründung docs/Modelle.md).
    - Nicht gemacht (Nutzer: im Steuerungs-Chat gelöst oder unnötig):
      automatische Wurferkennung (Steuerung löst nach 1.5 s aus), Streubild,
      Spielmodus, Sitzungsbericht; Differenzbild (Idee 2) «vielleicht».
  - **Schnittstelle zur Steuerung (11.10.2026, Antwort des Steuerungs-Chats):**
    Die Steuerung startet mit `uv run --project ..\..\Kamera --with
    pyserial==3.5 --with matplotlib==3.11.2` (Steuerung\steuerung.cmd), läuft
    mit v8/DirectML (ca. 0.13 s pro Messung). Sie benutzt NUR (in
    Steuerung/pc/dartcontrol/camera.py): config.load_config(path, overrides),
    config.PROJECT_ROOT, camera.create_source, session.Session(config,
    directory) und .add() (dazu .throws, .reference, .directory,
    .raster_watch.reset()), measure.measure, Measurement-Felder (ok, message,
    warnings, tip_board, field, homography, field_probabilities,
    field_confidence), ThrowRecord (.number, .image, .position,
    .camera_shift_mm), detect_dl.OnnxDetector.from_config (.label),
    overlay.control_image, images.write_image, geometry.apply_homography und
    score_field, synthetic.render_board_texture. **Stabil halten oder dem
    Nutzer Bescheid geben** (Test tests/test_schnittstelle.py prüft das).
    correction.py/arduino.py nach Kamera/aussortiert (Steuerung braucht sie
    nicht). CI hat einen zweiten Job «Steuerung» (läuft nur, wenn
    Steuerung/pc existiert).
  - **Schlusstest test_final (11.10.2026, erledigt):** 1 Position (~30° links,
    leicht von unten), 20 weiss + 20 schwarz + 5 leer (Farbe bei 0025–0045
    nachträglich auf schwarz korrigiert, Original aufnahmen_vor_farbkorrektur.csv).
    v9 5×: 40/40 Felder, Median 1.2 mm, max 4.7 mm, leer 0/5; v8: 36/40.
    Schwelle 0.01 ändert nichts -> bleibt 0.05. **v9 ist Standard**
    (modelle/dartvision.onnx/.pt = v9), Release modell-v9. Abgelesene
    Punktzahlen 40/40 passend. test_final NIE trainieren. Lernkurve enthält
    jetzt den Schlusstest.
  - **Abschlussprüfung 11.10.2026:** Robustheitstest (scratchpad/robust.py,
    blur_sweep.py): Unschärfe ist die Schwachstelle (Bewegung 11 px -> Scheibe
    nicht erkannt). Neu: `Measurement.sharpness` + Warnung «Bild unscharf»
    unter 150 (echte Bilder 700–1500). Neu: `measure(..., known_tips=[...])`
    übergeht alte, noch steckende Darts (8 mm Radius); mit echten
    Mehrdart-Bildern NICHT geprüft. Prüfbericht docs/Pruefbericht.md,
    Gesamtdoku für die Arbeit docs/Projektdokumentation.md (für Claude-Projekt
    als Kontext), Abbildungen in docs/bilder. Der Kamera-Chat ist damit
    abgeschlossen (Nutzer, 11.10.2026).
  - **Bugfix:** OnnxDetector.from_config nimmt jetzt min(min_confidence,
    min_tip_confidence) als interne Schwelle (vorher wirkte eine
    Spitzen-Schwelle unter 0.05 nicht).
  - **Feinanpassung seit v8 aus** (`detection.refine: false`): Runde 3 ohne
    132 statt 129 Felder, Test vorne weiss ohne 10/10 statt 9/10. Achtung:
    `modelle/scheibenvorlage.npy` enthält seit 11.10. auch training_links3
    (430 Bilder), die alte Vorlage (220 Bilder) ist überschrieben.
  - Releases **modell-v7** (Tag auf b94ec3a) und **modell-v8** (Tag auf
    74942dc, «Latest») erstellt; ältere Releases als «ersetzt» markiert.
  - **v8 ist Standard** (modelle/dartvision.onnx und .pt = v8), Standard-
    konfiguration `backend: torch`, `tta: 5`. `config/prozessor.yaml` für
    ohne Grafikkarte bzw. während eines Trainings (opencv, tta 1).
    ACHTUNG: Während eines Trainings von x (22 von 24 GB belegt) keine
    Erkennung auf der Grafikkarte starten, sonst droht Speichermangel.
  - test_runde3 umbenannt in **training_links3**, Vorlage aus 430 Bildern,
    Datensatz datensaetze/v9 (alle eigenen Ordner, 6-fach, + DeepDarts).
    **Training v9x** gestartet 11.10.2026 (Start v8x best.pt, 30 Epochen,
    Batch 12, `--geduld 0`), Log scratchpad/train_v9x.log, ca. 4.5 h.
- **LCD des Boards (7.10.2026, ausdrücklicher Entscheid des Nutzers):** Das
  LCD bleibt aus und wird NIE verwendet, weder ausgelesen noch abgetippt.
  Nicht mehr `--anzeige` vorschlagen. Frage 5 in Abschnitt 8 ist damit
  hinfällig.
- **Testsatz test_links (7.10.2026):** 55 Bilder, 4 linke Kamerapositionen
  (Kamera pro Position stabil), 24 schwarz, 25 weiss, 6 leer, Farbe in
  aufnahmen.csv. Vorgehen jetzt («rollender Test»): Jede neue Aufnahme wird
  zuerst ohne Modell annotiert und als Test für das aktuelle Modell
  ausgewertet, danach ins Training aufgenommen. test_v4_schwarz/weiss bleiben
  als fester Vergleich und werden nie trainiert.
- **Spitzenfarbe (5.10.2026):** Der Nutzer hat schwarze und weisse
  Softtip-Spitzen; beide sind für die Maschine möglich. Entscheid: Bilder
  etwa halb-halb mit beiden Farben, getrennt nach Ordner/Sitzung
  (`daten/handy` = **schwarz**, 17 Fotos; neue z. B. `daten/handy_weiss`,
  Webcam `sitzung1_schwarz`/`sitzung1_weiss`). In Etappe 5 pro Farbe
  auswerten und die besser erkannte Farbe für die Maschine wählen.
- **Kamerazoom:** Der Nutzer hat gefragt, ob der digitale Zoom der
  Logitech-Software hilft. Antwort: Er bringt keine zusätzlichen Details
  (Sensor hat nur Full HD) und ist nicht in der Konfiguration festgehalten.
  Lieber die Kamera näher stellen.
- **Modellversionen (Wunsch des Nutzers, 5.10.2026):** Jede Version wird
  festgehalten, damit die Entwicklung über die Zeit sichtbar ist. Benennung
  «Modell vN (TT.MM.JJJJ)», Dateien `dartvision_vN_JJJJ-MM-TT.onnx/.pt`,
  Git-Tag `modell-vN` auf dem Commit des Trainingscodes, GitHub Release mit
  beiden Dateien und Ergebnissen, Eintrag in `docs/Modelle.md`. Vorhanden:
  v1 und v2 (beide 4.10.2026, v2 = Standard und «Latest»). Nächste: v3
  (Nachtraining mit Toledo-Bildern). Releases mit `gh release create
  modell-vN --verify-tag` nach `git tag -a` + Push (die Kurzform der
  Commit-Kennung als `--target` lehnt GitHub ab).
- **Kamera Logitech StreamCam:** `WebcamSource` mit MJPG, Autofokus aus
  (Konfiguration `camera.autofocus/focus/exposure`), Befehl `kamera` zum
  Aufstellen (Raster live, Anteil Doppelring, Fokus mit +/-, Dialog mit e).
  Alles ungeprüft ohne Kamera. Abstand ideal 0.7–1.0 m, höchstens ca. 1.4 m.
- Modell erkennt die gezeichnete Scheibe der virtuellen Kamera nicht (zu
  unecht). Auch schräge Ansichten bis 60° kein Problem.
- **Werkzeuge für Etappe 4 geschrieben** (ungeprüft mit echter Webcam):
  `messen` (`live.py`, Bildordner oder Webcam), `aufnehmen` (`capture.py`,
  Kameraposition mit Taste k, `aufnahmen.csv`), `annotieren` (`annotate.py`,
  Scheibenpunkte pro Position, Spitze vom Modell vorgeschlagen, Lupe,
  `annotationen.json`), `datensatz --eigene ... [--mit-deepdarts]`
  (Ausschnitt + ganzes Bild pro Bild; eigene Bilder werden wiederholt, bis
  sie ca. 30 % des Trainings ausmachen, höchstens 10-fach). Anleitung:
  `docs/Datenaufnahme.md`.
- **Dokumentation:** `docs/So-funktioniert-die-KI.md` (Erklärung für die
  Arbeit, Abschnitt 9 «Ergebnisse» noch leer), `docs/Datenaufnahme.md`.
- **Kamerawahl (29.11.2026, Wunsch des Nutzers für den Laptop):**
  `camera.webcam_index: auto` (neuer Standard). `camera_choice.py` probiert
  die Nummern 0, 1, 2 … durch (DirectShow, Abbruch nach 2 fehlenden). Eine
  Kamera: ohne Rückfrage, nichts gespeichert. Mehrere: Fenster «Kamera
  wählen» mit Vorschaubildern, Zahlentaste, Wahl in `config/lokal.yaml`
  (gitignored, wird von `load_config` nach `standard.yaml` und vor
  `--config` gelesen). Befehl `kamera`: Taste W wählt neu. Gespeicherte
  Kamera fehlt → automatisch neu suchen. Tests isolieren `lokal.yaml` über
  `tests/conftest.py`. Installation auf dem Laptop: `docs/Einrichtung.md`.
