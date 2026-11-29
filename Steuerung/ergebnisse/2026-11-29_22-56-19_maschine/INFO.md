# Ergebnisse der Sitzung 2026-11-29_22-56-19_maschine

**Art:** Echte Würfe mit der Dartwurfmaschine und der Kamera

- **Aufgenommen:** 2026-11-29T22:56:37
- **Programmversion:** Commit `18b7c29` (Branch `claude/dartwurfmaschine-steuerung-ff77c6`)
- **Befehl:** `python -m dartcontrol maschine --neu-kalibrieren`
- **Einstellungen:** Streuung angenommen 15.0 mm, Nachstellen mit g = max(1/n, 0.2), Probeziele [[80.0, 0.0], [0.0, 100.0], [-80.0, 0.0], [0.0, -100.0]], Startwerte aus der Physik mit 9.3 m/s und 2.37 m
- **Aufstellung (Standard):** Boden bis Unterseite Basis 82.0 cm, Dartspitze bis Scheibe 237.0 cm, Bullmitte 173.0 cm über Boden → Bull 68.5 cm über der Dartspitze (bei Tilt 11° ab Klick)
- **Kamera-KI:** Modell `dartvision.onnx`, Backend auto, Mehrfachauswertung 5x, Gerät: Grafikkarte 0 (DirectML)

## Kennzahlen

- Sitzung: 2026-11-29_22-56-19_maschine
- Würfe: 2, gemessen: 2, nicht erkannt: 0
- Pan seitlich: Physik +41.4, gelernt +25.6 mm/Grad
- Tilt Höhe: Physik +43.9, gelernt +59.9 mm/Grad
- Kopplungen gelernt: +8.7 und -28.8 mm/Grad

## Dateien

| Datei | Inhalt |
|---|---|
| `lernkurve.png` | Abstand zum Ziel für jeden Wurf, farbig nach Phase (rot hinterlegt: Dart nicht erkannt) |
| `trefferbild.png` | alle Treffer auf der Scheibe, + = Ziele, gestrichelt der Streukreis beim Zielen |
| `modell.png` | wie viele mm ein Grad bewirkt: Startwert aus der Physik gegen das, was die Maschine gelernt hat |
| `zusammenfassung.txt` | die wichtigsten Zahlen als Text |
| `wuerfe.csv` | alle Würfe: Winkel, Treffer, Ziel, Abweichung, Vorhersage, Korrektur (Semikolon, Excel) |
| `modell.json` | das gelernte Modell (A, c, Streuung) und die Physik-Startwerte |
| `sitzung.json` | Herkunft: Zeit, Modus, Programmversion, Einstellungen (bei Simulation: simulierte Maschine) |

## Wieder erzeugen

Die Rohdaten der Sitzung (auch alle Kamerabilder) liegen auf dem PC unter `Steuerung/sitzungen/2026-11-29_22-56-19_maschine/`. Die Grafiken entstehen neu mit

```powershell
.\steuerung.cmd auswertung sitzungen\2026-11-29_22-56-19_maschine
```

## Was geschah (Nutzer und Claude, 29.11.2026)

> **ECHTE MESSUNG** mit dem Referenzdart (21 g), neuer Sketch (Tilt-Grenze 11°),
> Startwerte aus dem ersten Schuss mit dem Referenzdart (9.3 m/s, Ruck 21.2°,
> Pan-Mitte 10.2°).

| Wurf | Ziel | Pan / Tilt (Grad ab Klick) | Treffer (mm vom Bull) | Feld |
|---|---|---|---|---|
| 1 Referenzschuss | Bull | 10.125 / 5.677 | +13.4 / +38.3 (4 cm daneben) | S1 |
| 2 Probeschuss 1 | +80 / 0 | 11.700 / 4.804 | +26.2 / −95.9 (11 cm daneben) | T17 (64 %) / S17 |

- **Referenzschuss:** 4 cm vom Bull. Mit den alten Startwerten lag der erste
  Schuss mit diesem Dart am selben Tag 31 cm zu hoch und 7.5 cm rechts. Die
  Startwerte aus der Zeitlupe stimmen also gut.
- **Probeschuss 1:** Von Wurf 1 zu Wurf 2 wurde Pan um +1.575° und Tilt um
  −0.873° verstellt. Die Physik erwartete dafür +65 mm zur Seite und −38 mm in
  der Höhe; gemessen wurden +13 mm und −134 mm. Aus einem einzelnen Schuss
  lässt sich nicht trennen, was Streuung (Höhe bisher ca. 45 mm) und was
  Mechanik war.
- **Mechanik beim Probeschuss 1 (Nutzer):** Der **Riegelhalter brach** bei
  diesem Schuss, in der Mitte beim Servo zwischen den oberen und unteren
  Schrauben. Die **Schrauben zwischen Wellenflansch und Pan-Plattform** lösen
  sich bei den Schüssen immer wieder. Treffer 2 deshalb mit Vorsicht lesen.
- **Modell nach 2 Würfen:** seitlich 41.4 → 25.6 mm/Grad, Höhe 43.9 → 59.9
  mm/Grad, Kopplungen +8.7 und −28.8 mm/Grad. Die Steuerung hat sich also
  angepasst; für Probeschuss 2 (0 / +100 mm) stellte sie Pan 9.68° und Tilt
  6.77° ein und erwartete +1 / +98 mm (±37). Siehe `programmfenster.png`
  (Bildschirmfoto des Nutzers, Abbildung 29 der Arbeit).
- **Abgebrochen:** Wegen des gebrochenen Riegelhalters keine weiteren Schüsse;
  Kalibrierung (4 Probeschüsse), Streuungstest und Würfe auf Felder fanden
  nicht statt.
- **Kamera-KI:** hat beide Würfe mit dem Referenzdart erkannt (Wurf 1 sicher,
  Wurf 2 «Feld unsicher» T17 64 % / S17 36 %, Treffer auf dem Triple-Ring).
  Kamera seit Wurf 1 um 0.07 mm verschoben.
