# Ergebnisse der Sitzung 2026-10-11_19-09-09_simulation

> **SIMULATION, keine echten Würfe.** Arduino und Würfe hat der Computer simuliert. Die
> simulierte Maschine ist absichtlich anders eingestellt als die Physik-Schätzung der
> Steuerung (siehe unten), damit man sieht, wie die Steuerung lernt. Die Zahlen zeigen
> also, ob die Rechnung funktioniert, nicht wie genau die echte Maschine ist.

- **Aufgenommen:** 2026-10-11T19:09:09
- **Programmversion:** Commit `7fbd11d` (Branch `claude/dartwurfmaschine-steuerung-ff77c6`)
- **Befehl:** `python -m dartcontrol simulation --nicht-oeffnen`
- **Einstellungen:** Streuung angenommen 15.0 mm, Nachstellen mit g = max(1/n, 0.2), Probeziele [[80.0, 0.0], [0.0, 100.0], [-80.0, 0.0], [0.0, -100.0]], Startwerte aus der Physik mit 10.0 m/s und 2.37 m
- **Simulierte Maschine:** A = [[-39.3, 1.5], [2.0, 44.43]] mm/Grad, erster Schuss [25.0, 55.0] mm neben dem Bull, Streuung σ = 10.0 mm pro Richtung, Tilt-Krümmung 0.6 mm/Grad², 8% der Würfe «nicht erkannt», Zufallszahl (Seed) 7

## Kennzahlen

- Sitzung: 2026-10-11_19-09-09_simulation
- Würfe: 30, gemessen: 28, nicht erkannt: 2
- Pan seitlich: Physik -41.4, gelernt -43.5 mm/Grad
- Tilt Höhe: Physik +41.1, gelernt +42.6 mm/Grad
- Kopplungen gelernt: -0.1 und -1.2 mm/Grad
- Streuung: 7.6 mm pro Richtung
- Beim Zielen: 16 Würfe, mittlerer Abstand 10.3 mm, bester 0.7 mm
- Streuungstest: 8 Würfe, σx = 7.2 mm, σy = 8.0 mm
- Schrittverlust-Wächter: 1 Kontrollen, grösste Abweichung 0 Schritte (Pan)

## Dateien

| Datei | Inhalt |
|---|---|
| `lernkurve.png` | Abstand zum Ziel für jeden Wurf, farbig nach Phase (rot hinterlegt: Dart nicht erkannt) |
| `trefferbild.png` | alle Treffer auf der Scheibe, + = Ziele, gestrichelt der Streukreis beim Zielen |
| `modell.png` | wie viele mm ein Grad bewirkt: Startwert aus der Physik gegen das, was die Maschine gelernt hat |
| `streuung.png` | Streuungstest: Treffer bei immer gleicher Einstellung mit Streuellipse (1 σ und 2 σ) |
| `fenster.png` | Bildschirmfoto des Steuerungsfensters am Ende der Sitzung |
| `zusammenfassung.txt` | die wichtigsten Zahlen als Text |
| `wuerfe.csv` | alle Würfe: Winkel, Treffer, Ziel, Abweichung, Vorhersage, Korrektur (Semikolon, Excel) |
| `modell.json` | das gelernte Modell (A, c, Streuung) und die Physik-Startwerte |
| `streuung.json` | Ergebnis des Streuungstests |
| `kontrollen.csv` | Schrittverlust-Wächter: um wie viele Schritte der Zähler danebenlag |
| `sitzung.json` | Herkunft: Zeit, Modus, Programmversion, Einstellungen (bei Simulation: simulierte Maschine) |

## Wieder erzeugen

Die Rohdaten der Sitzung (auch alle Kamerabilder) liegen auf dem PC unter `Steuerung/sitzungen/2026-10-11_19-09-09_simulation/`. Die Grafiken entstehen neu mit

```powershell
.\steuerung.cmd auswertung sitzungen\2026-10-11_19-09-09_simulation
```
