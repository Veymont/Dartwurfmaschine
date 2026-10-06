# Grenzen: was geprüft ist und was nicht

## Was bisher geprüft ist

Mit der virtuellen Kamera und den automatischen Tests (`uv run pytest`):

- **Geometrie:** Segmentfolge, Lage der 9 Referenzpunkte, Felderzuordnung
  (S, D, T, Bull), Zielfelder, Abstand zur Feldgrenze.
- **Homographie:** exakte Rückrechnung bei fehlerfreien Punkten, Verwerfen
  von Fehlerkennungen (RANSAC), Verhalten bei zu wenigen Punkten.
- **Ganze Kette ohne KI:** gezeichnetes Bild → Punkte → Homographie →
  Treffer. Ohne Erkennungsfehler weicht das Ergebnis weniger als 0.01 mm
  von der richtigen Lösung ab, die Rechnung selbst ist also exakt.
- **Mit simulierten Erkennungsfehlern** (0.8 Pixel Rauschen, fehlende Punkte,
  gelegentliche Fehlerkennungen) liegt der Fehler im Mittel bei etwa 1 bis
  1.5 mm, wenn 1 Pixel etwa 1 mm auf der Scheibe entspricht. Er stammt fast
  ganz vom simulierten Rauschen der Dartspitze.
- **Sitzung:** Referenzwurf, Abweichung zum Ziel, Verschiebung zum
  Referenzwurf, Vergleich mit der Board-Anzeige, CSV-Datei.
- **Windows:** Die Tests laufen auf dem Entwicklungs-PC und auf GitHub
  (`windows-latest`).

Mit den KI-Modellen, auf den DeepDarts-Testbildern (Details in
«So funktioniert die KI», Abschnitt 9):

- Scheibe in 100 % der Bilder erkannt, Fehler der Dartspitzen im Mittel
  1.1 mm (D1) bzw. 1.3 mm (D2).
- Bei Bildern mit genau einem Dart wird die Spitze in 97–100 % gefunden
  (Modell 1).
- Die Punktzahl pro Bild (PCS) ist mit rund 89 % (D1) bzw. 63–69 % (D2)
  schlechter als im DeepDarts-Paper (94.7 % bzw. 84.0 %), vor allem wegen
  übersehener Spitzen bei 3 Darts im Bild.
- Die Scheibe muss im Bild gross genug sein. Mit Modell 2 werden bei einem
  Doppelring von 25 % der Bildhöhe noch 91 % der Spitzen gefunden (Fehler
  1.5 mm). Empfehlung: mindestens 30 %, besser 40 %.
- Das exportierte Modell läuft auf dem Entwicklungs-PC in 20–60 ms pro Bild
  (ohne Grafikkarte). Auf dem Maschinen-PC noch nicht gemessen.

Wichtig: Das alles gilt für **Steeldart**-Scheiben auf DeepDarts-Fotos.

**Erster Test mit dem Toledo-301 (5.10.2026):** 17 Handyfotos (12 MP, aus
verschiedenen Winkeln, Doppelring nur ca. 15–20 % der Bildhöhe). Modell v2
hat die Scheibe in **keinem** Foto brauchbar erkannt, auch nicht in stark
vergrösserten Ausschnitten. Grund: Das Toledo-301 sieht anders aus als eine
Steeldartscheibe (breite Doppel- und Triple-Ringe, Lochraster, dicke
schwarze Stege, Zahlen auf runden Plättchen, Gehäuse mit LCD). Das Modell
muss deshalb mit eigenen Bildern nachtrainiert werden (Etappe 4).

## Was die virtuelle Kamera nicht kann

- Die Bilder sind gezeichnet. Ein KI-Modell lässt sich damit **nicht**
  bewerten, dafür braucht es echte Fotos.
- Der «Musterlösungs-Detektor» kennt die richtige Antwort und verfälscht sie
  nur zufällig. Er ersetzt die KI nur zum Prüfen des übrigen Programms.
- Nicht simuliert: Linsenverzerrung, Autofokus, Bewegungsunschärfe,
  Schatten, Spiegelungen, die genaue Form des Toledo-301.

## Ohne echte Kamera nicht prüfbar

- wie gut das Modell auf dem Toledo-301 funktioniert
- Autofokus und automatische Belichtung der Webcam
- Linsenverzerrung
- Timing (wann der Dart wirklich ruhig steckt)
- Vibrationen der Maschine
- die Webcam-Anbindung selbst (`WebcamSource`)

## Grenzen der Genauigkeit (Schätzungen, noch nicht gemessen)

- Bei 1080p etwa 0.5 bis 0.8 mm pro Pixel auf der Scheibe. Punktfehler des
  Modells typisch 1 bis 3 Pixel, dazu der Fehler der Homographie.
  Realistisch **etwa 2 bis 5 mm**.
- Eine schräg stehende Kamera löst in einer Richtung schlechter auf.
- Die Linsenverzerrung billiger Webcams kann einige mm ausmachen. Falls
  nötig, wird eine Kamerakalibrierung mit ausgedrucktem Schachbrettmuster
  ergänzt (`cv.calibrateCamera`).
- Verdeckt der Dart seinen eigenen Eintrittspunkt, wird der Fehler grösser.
  Die Kameraposition ist deshalb wichtig.
- Softtip-Darts stecken in Löchern. Der Trefferort ist auf das Lochraster
  «gerundet» (einige mm). Feiner zu messen hat physikalisch keinen Sinn.
- Die mm-Werte sind nur so genau wie der gemessene Radius. Die normierten
  Werte betrifft das nicht.
- Gemessen wird der **Eintrittspunkt** des Darts in die Scheibe, nicht die
  Spitze im Loch. Nur Punkte auf der Scheibenebene lassen sich mit der
  Homographie richtig umrechnen.
- Die Streuung der Maschine ist vermutlich grösser als der Messfehler.
- Die Farbprüfung (Zweitmeinung) kann durch Schatten der Stege, den
  Dartschaft, Licht und Spiegelungen getäuscht werden. Sie gibt nur Hinweise
  und ändert nie das Ergebnis der KI. Ein «passt» ist kein Beweis, dass das
  Feld stimmt; ein «passt nicht» ist ein ernst zu nehmender Hinweis.
