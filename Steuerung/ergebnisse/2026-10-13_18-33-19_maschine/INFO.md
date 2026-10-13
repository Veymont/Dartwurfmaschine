# Ergebnisse der Sitzung 2026-10-13_18-33-19_maschine

**Art:** Echte Würfe mit der Dartwurfmaschine und der Kamera

- **Aufgenommen:** 2026-10-13T18:33:32
- **Programmversion:** Commit `311ab0d` (Branch `claude/dartwurfmaschine-steuerung-ff77c6`)
- **Befehl:** `python -m dartcontrol maschine`
- **Einstellungen:** Streuung angenommen 15.0 mm, Nachstellen mit g = max(1/n, 0.2), Probeziele [[80.0, 0.0], [0.0, 100.0], [-80.0, 0.0], [0.0, -100.0]], Startwerte aus der Physik mit 10.0 m/s und 2.37 m
- **Kamera-KI:** Modell `dartvision.onnx`, Backend auto, Mehrfachauswertung 5x, Gerät: Grafikkarte 0 (DirectML)

## Kennzahlen

- Sitzung: 2026-10-13_18-33-19_maschine
- Würfe: 6, gemessen: 4, nicht erkannt: 2
- Pan seitlich: Physik +41.4, gelernt +8.4 mm/Grad
- Tilt Höhe: Physik +43.6, gelernt +78.3 mm/Grad
- Kopplungen gelernt: +2.3 und +20.6 mm/Grad
- Streuung: 28.8 mm pro Richtung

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

Die Rohdaten der Sitzung (auch alle Kamerabilder) liegen auf dem PC unter `Steuerung/sitzungen/2026-10-13_18-33-19_maschine/`. Die Grafiken entstehen neu mit

```powershell
.\steuerung.cmd auswertung sitzungen\2026-10-13_18-33-19_maschine
```

## Hinweis (nachgetragen 13.10.2026): Pan-Plattform rutscht

In dieser Sitzung zeigt sich, dass die **Pan-Plattform lose auf der
Motorwelle sitzt** (es gibt keine Madenschraube). Pan wurde von 6.3° bis
12.8° verstellt (6.5°, das wären etwa 27 cm seitlich), die Treffer lagen
aber alle zwischen x = +32 und +84 mm:

| Pan laut Arduino | Treffer x |
|---|---|
| 6.30° | +43 mm |
| 10.13° | +32 mm |
| 11.93° | +84 mm |
| 12.83° | +80 mm |

Der Motor dreht richtig (der Arduino zählt die Schritte), aber die
Plattform dreht nicht mit. Die Kalibrierung dieser Sitzung ist deshalb
unbrauchbar und wurde aussortiert. Lösung: Plattform fest mit der Welle
verbinden (Schraube seitlich auf die flache Seite der Welle oder kleben).
