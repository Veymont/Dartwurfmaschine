# Plan: Kamera-Teil der Dartwurfmaschine

Kurzfassung des Plans. Die ausführliche Fassung mit allen Begründungen steht
in [`UEBERGABE.md`](../UEBERGABE.md), Abschnitt 4. Ich habe den Plan am
4. Oktober 2026 freigegeben.

## Ziele

1. Das Programm erkennt die Dartscheibe im Kamerabild selbstständig.
2. Nach jedem Wurf bestimmt es, wo der Dart in der Scheibe steckt.
3. Es arbeitet relativ: Der erste Wurf ist die Referenz. Ausgegeben wird die
   Abweichung zwischen Treffer und Zielpunkt, relativ zur Scheibe.
4. Ohne absolute Masse. Mit dem einstellbaren Scheibenradius können die
   Ergebnisse zusätzlich in mm ausgegeben werden.

Später (Struktur vorbereitet, noch nicht gebaut): Umrechnung der Abweichung
in eine Pan/Tilt-Korrektur und Übertragung an den Arduino.

## Wie es funktioniert

1. **Erkennung (KI):** Ein YOLO26-Modell findet im Bild 9 feste Punkte der
   Scheibe (8 Punkte auf der Aussenkante des Doppelrings, auf Segmentgrenzen,
   und die Bullmitte) sowie den Eintrittspunkt des Darts. Jeder Punkt wird als
   winziges Objekt mit eigener Klasse erkannt («Keypoints als Objekte», nach
   DeepDarts).
2. **Homographie:** Aus den erkannten Punkten berechnet OpenCV, wie die
   Scheibe im Bild perspektivisch verzerrt ist, und rechnet die Verzerrung
   heraus. Falsch erkannte Punkte werden dabei verworfen (RANSAC).
3. **Scheibenkoordinaten:** Der Eintrittspunkt wird in normierte
   Scheibenkoordinaten umgerechnet. (0, 0) ist die Bullmitte, Radius 1 ist die
   Aussenkante des Doppelrings, die 20 liegt oben. Weil die Scheibe in jedem
   Bild neu erkannt wird, darf die Kamera verrutschen.
4. **Auswertung pro Wurf:** Feld (z. B. T20), Abweichung zum Ziel,
   Verschiebung zum ersten Wurf. Alles in einer CSV-Datei, dazu ein
   Kontrollbild mit dem berechneten Raster über dem Kamerabild.

## Etappen

Den Code schreibt die KI Claude (vibe coding, siehe README). Die Spalte
«Was ich selbst mache» zeigt meinen Teil.

| Nr. | Was | Was ich selbst mache | Stand |
|---|---|---|---|
| 1 | Grundgerüst, Geometrie, virtuelle Kamera, Sitzung, Kontrollbilder, Tests, Demo | Plan freigeben, Demo prüfen | erledigt |
| 2 | Einrichtung auf dem Entwicklungs-PC | Installationen freigeben | erledigt |
| 3 | KI-Teil: DeepDarts ins YOLO-Format umwandeln, Training, Export nach ONNX, Inferenz mit OpenCV, Aufnahme- und Annotationswerkzeug, Benchmark | DeepDarts herunterladen, Ergebnisse prüfen | erledigt |
| 4 | Eigene Bilder (Handy, Webcam), Nachtraining in Runden, Feinabstimmung | Würfe aufnehmen und annotieren | erledigt (Modelle v3–v9) |
| 5 | Testsatz: eine Genauigkeitszahl, Laufzeit auf dem Maschinen-PC | Testwürfe aufnehmen und annotieren | erledigt: Schlusstest 40 von 40 Feldern, ca. 0.1 s pro Bild |
| 6 | Korrektur und Arduino | Maschine, Probewürfe | eigener Teil im Ordner `../Steuerung` |

Gesamtüberblick mit Vorgehen, Entscheiden und Ergebnissen:
[Projektdokumentation](Projektdokumentation.md). Schwachstellen:
[Prüfbericht](Pruefbericht.md).

## Projektstruktur

```
pyproject.toml, uv.lock       Pakete und ihre genauen Versionen
config/standard.yaml          Einstellungen
src/dartvision/
  geometry.py                 Scheibenmodell, Referenzpunkte, Felder, Homographie
  config.py                   Konfiguration laden und prüfen
  camera.py                   Bildquellen (Webcam, Video, Bildordner, virtuell)
  detector.py                 Schnittstelle der Erkennung
  measure.py                  Bild -> Treffer in Scheibenkoordinaten
  session.py                  Referenz, Ziel, Abweichungen, CSV-Protokoll
  overlay.py                  Kontrollbilder
  synthetic.py                virtuelle Kamera und simulierte Erkennung
  images.py                   Bilddateien lesen und schreiben
  cli.py                      Befehle (uv run python -m dartvision ...)
  detect_dl.py                KI-Erkennung (Gerätewahl, Mehrfachauswertung)
  probability.py              Feldwahrscheinlichkeit
  color_check.py, refine.py   Farbprüfung, Feinanpassung des Rasters
  annotate.py, capture.py     eigene Bilder aufnehmen und annotieren
  evaluate.py, learning_curve.py   Genauigkeit messen, Lernkurve
tests/                        automatische Tests
docs/                         Dokumentation
aussortiert/                  nicht mehr gebrauchte Dateien (mit LIESMICH)
```

Die Korrekturrechnung und die Verbindung zum Arduino gehören zur Steuerung
(Ordner `../Steuerung`). Die Steuerung benutzt den Kamerateil über eine
feste Schnittstelle, siehe UEBERGABE.md, Abschnitt «Schnittstelle zur
Steuerung».
