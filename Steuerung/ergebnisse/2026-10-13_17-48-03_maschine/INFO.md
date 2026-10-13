# Ergebnisse der Sitzung 2026-10-13_17-48-03_maschine

**Art:** Echte Würfe mit der Dartwurfmaschine und der Kamera

- **Aufgenommen:** 2026-10-13T17:48:16
- **Programmversion:** Commit `8767a22` (Branch `claude/dartwurfmaschine-steuerung-ff77c6`)
- **Befehl:** `python -m dartcontrol maschine`
- **Einstellungen:** Streuung angenommen 15.0 mm, Nachstellen mit g = max(1/n, 0.2), Probeziele [[80.0, 0.0], [0.0, 100.0], [-80.0, 0.0], [0.0, -100.0]], Startwerte aus der Physik mit 10.0 m/s und 2.37 m
- **Kamera-KI:** Modell `dartvision.onnx`, Backend auto, Mehrfachauswertung 5x, Gerät: Grafikkarte 0 (DirectML)

## Kennzahlen

- Sitzung: 2026-10-13_17-48-03_maschine
- Würfe: 5, gemessen: 5, nicht erkannt: 0
- Pan seitlich: Physik +41.4, gelernt +35.0 mm/Grad
- Tilt Höhe: Physik +43.6, gelernt +46.5 mm/Grad
- Kopplungen gelernt: +4.5 und -2.5 mm/Grad
- Streuung: 49.5 mm pro Richtung
- Beim Zielen: 1 Würfe, mittlerer Abstand 60.3 mm, bester 60.3 mm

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

Die Rohdaten der Sitzung (auch alle Kamerabilder) liegen auf dem PC unter `Steuerung/sitzungen/2026-10-13_17-48-03_maschine/`. Die Grafiken entstehen neu mit

```powershell
.\steuerung.cmd auswertung sitzungen\2026-10-13_17-48-03_maschine
```

## Hinweis (nachgetragen 13.10.2026)

In dieser Sitzung hat Pan nicht zuverlässig gestimmt: Ich habe vor Wurf 1, 2
und 5 Pan von Hand nachgestellt, Pan hat beim Anfahren Schritte verloren
(100 g Gewicht vorne), und die ganze Maschine hat sich auf der Leiter
verdreht. Die gelernte Kalibrierung ist deshalb verfälscht und wurde
aussortiert. Die Daten zeigen das Problem, nicht die Genauigkeit der Maschine.
