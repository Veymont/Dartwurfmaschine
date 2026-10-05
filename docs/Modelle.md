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
| v2 | 4.10.2026 | YOLO26n (COCO) | DeepDarts | stärkere Grössenänderung beim Training | **Standard** |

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

## Nächste Versionen (geplant)

- **v3:** Nachtraining mit eigenen Bildern des Toledo-301 (Etappe 4).

## Lizenz der Modelle

Die Modelle bauen auf den vortrainierten YOLO26-Gewichten von Ultralytics auf
und stehen deshalb wie diese unter **AGPL-3.0**. Trainiert wurden sie mit dem
DeepDarts-Datensatz (William McNally, "DeepDarts Dataset", IEEE Dataport,
June 12, 2021, doi:10.21227/05e7-xs69, CC BY 4.0).
