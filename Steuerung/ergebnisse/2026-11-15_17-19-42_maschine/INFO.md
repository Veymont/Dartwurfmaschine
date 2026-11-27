# Ergebnisse der Sitzung 2026-11-15_17-19-42_maschine

**Art:** Echte Würfe mit der Dartwurfmaschine und der Kamera

- **Aufgenommen:** 2026-11-15T17:20:01
- **Programmversion:** Commit `545b78a` (Branch `claude/dartwurfmaschine-steuerung-ff77c6`)
- **Befehl:** `python -m dartcontrol maschine`
- **Einstellungen:** Streuung angenommen 15.0 mm, Nachstellen mit g = max(1/n, 0.2), Probeziele [[80.0, 0.0], [0.0, 100.0], [-80.0, 0.0], [0.0, -100.0]], Startwerte aus der Physik mit 10.0 m/s und 2.37 m
- **Aufstellung (Standard):** Boden bis Unterseite Basis 82.0 cm, Dartspitze bis Scheibe 237.0 cm, Bullmitte 173.0 cm über Boden → Bull 68.5 cm über der Dartspitze (bei Tilt 11° ab Klick)
- **Kamera-KI:** Modell `dartvision.onnx`, Backend auto, Mehrfachauswertung 5x, Gerät: Grafikkarte 0 (DirectML)

## Kennzahlen

- Sitzung: 2026-11-15_17-19-42_maschine
- Würfe: 3, gemessen: 2, nicht erkannt: 1
- Pan seitlich: Physik +41.4, gelernt +36.6 mm/Grad
- Tilt Höhe: Physik +44.0, gelernt +52.9 mm/Grad
- Kopplungen gelernt: +1.9 und -22.3 mm/Grad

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

Die Rohdaten der Sitzung (auch alle Kamerabilder) liegen auf dem PC unter `Steuerung/sitzungen/2026-11-15_17-19-42_maschine/`. Die Grafiken entstehen neu mit

```powershell
.\steuerung.cmd auswertung sitzungen\2026-11-15_17-19-42_maschine
```

## Hinweis (nachgetragen 27.11.2026): Sitzung abgebrochen, Führung gerissen

Erste Sitzung nach dem Umbau mit dem Wellenflansch. Der **Referenzschuss**
(zweiter Versuch, der erste wurde nicht erkannt) traf mit den gerechneten
Startwerten (Pan 11.9°, Tilt 11.92° ab Klick) **S20, 3.6 cm über dem Bull und
3 mm links**: Die Rechnung mit Aufstellung und Ruck stimmte also gut.

Beim **ersten Probeschuss riss die gedruckte Führung** auseinander (PLA+ hält
die Kräfte der starken Schüsse auf Dauer nicht aus). Der Treffer dieses
Schusses (y −74.5 mm bei nur 0.8° weniger Tilt) passt deshalb nicht zum Rest.
Die Sitzung wurde abgebrochen, die angefangene Kalibrierung aussortiert
(`Steuerung/aussortiert/kalibrierung_2026-11-15_fuehrung_gerissen.json`).
Danach wurde die Mechanik weiter verbessert (Gleitbahn unter dem Tilt-Motor,
27.11.2026).
