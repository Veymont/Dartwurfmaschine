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
