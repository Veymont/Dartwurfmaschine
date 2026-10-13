# Ergebnisse der Sitzung 2026-10-13_13-14-00_maschine

**Art:** Echte Würfe mit der Dartwurfmaschine und der Kamera

- **Aufgenommen:** 2026-10-13T13:14:14
- **Programmversion:** Commit `d8f183b` (Branch `claude/dartwurfmaschine-steuerung-ff77c6`)
- **Befehl:** `python -m dartcontrol maschine`
- **Einstellungen:** Streuung angenommen 15.0 mm, Nachstellen mit g = max(1/n, 0.2), Probeziele [[80.0, 0.0], [0.0, 100.0], [-80.0, 0.0], [0.0, -100.0]], Startwerte aus der Physik mit 10.0 m/s und 2.37 m
- **Kamera-KI:** Modell `dartvision.onnx`, Backend auto, Mehrfachauswertung 5x, Gerät: Grafikkarte 0 (DirectML)

## Kennzahlen

- Sitzung: 2026-10-13_13-14-00_maschine
- Würfe: 1, gemessen: 0, nicht erkannt: 1
- Pan seitlich: Physik +41.4, gelernt +41.4 mm/Grad
- Tilt Höhe: Physik +40.8, gelernt +40.8 mm/Grad
- Kopplungen gelernt: +0.0 und +0.0 mm/Grad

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

Die Rohdaten der Sitzung (auch alle Kamerabilder) liegen auf dem PC unter `Steuerung/sitzungen/2026-10-13_13-14-00_maschine/`. Die Grafiken entstehen neu mit

```powershell
.\steuerung.cmd auswertung sitzungen\2026-10-13_13-14-00_maschine
```
