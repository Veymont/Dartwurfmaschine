# Erster Schuss mit dem Referenzdart, Zeitlupe (29.11.2026)

> **ECHTE MESSUNG** an der Maschine. Keine Simulation.

- **Dart:** der Referenzdart (laut Nutzer 21 g). Ab jetzt wird nur noch mit ihm
  geschossen. Alle früheren Würfe (13.10.2026) und die eigenen Kamerabilder
  entstanden mit einem leichteren 11-g-Softdart.
- **Mechanik:** Stand nach dem Neuzusammenbau der Pan-Tilt-Einheit
  (Wellenflansch, Gleitbahn, Tilt-Kupplung eingeklebt), kein Gewicht vorne.
- **Einstellung:** Basis 0.820 m über dem Boden, Pan 12.0°, Tilt 12.0° ab Klick
  (von Hand in der Konsole), Abstand Dartspitze–Scheibe 2.37 m.
- **Treffer (von Hand gemessen):** 31 cm über und 7.5 cm rechts von der
  Bullmitte, an der Kartonwand über der Scheibe; der Dart prallte ab.
- **Video:** vom Nutzer, Zeitlupe, von hinten links, aus der Hand, über WhatsApp
  (848 × 478, 30 Bilder/s Wiedergabe). Nicht im Repository.

![Flugbahn und Kippen](flugbahn_und_kippen.jpg)

## Auswertung (Claude, OpenCV)

| Grösse | Wert | Wie |
|---|---|---|
| Zeitbasis | 240 Bilder/s angenommen | Schlitten braucht 4 Bilder bis vorne (= 17 ms; gerechnet 22 ms). Der Fall des Darts nach dem Abprall passt zu 240, nicht zu 120 Bildern/s |
| Flugzeit | ca. 71.5 Bilder ≈ **0.30 s** | Dart verlässt die Führung bei Bild 992–993, erreicht die Wand bei Bild 1064 |
| Geschwindigkeit | **ca. 9.3 m/s** (9.1–9.5) | aus Flugzeit, 2.37 m Weg und 0.99 m Anstieg (Wurfparabel) |
| Abflugwinkel | ca. 31° über waagrecht | ebenso; eingestellt waren 12.0 − 2.2 = 9.8° |
| «Ruck» (steiler als eingestellt) | **ca. 21°** | 31.0° − 9.8° |
| Kippen der Führung im Bild | ca. 7° nach oben, nach ca. 25 ms, danach Schwingung | Bilder 986 und 994; Kamera schräg von hinten, Winkel im Bild nicht der echte |

## Was das bedeutet

- Die gemessene Geschwindigkeit liegt etwas unter der Rechnung (9.9–10.2 m/s
  für 20 g): Ein Teil der Federenergie geht in Reibung und in das Kippen der
  Abschusseinheit.
- Der Dart fliegt mit dem schwereren Referenzdart deutlich steiler weg als
  eingestellt (21° statt 13° mit dem 11-g-Dart am 13.10.). Das Kippen der
  Führung erklärt nur einen Teil; dazu kommt, dass die kippende Führung den
  Dart nach oben schleudert (siehe Arbeit, Kapitel 10.1), und die Unsicherheit
  von «waagrecht» (2.2°, CAD-Schätzung).
- Für die Steuerung (steuerung.yaml): `launch_speed_m_s` 9.3,
  `tilt_kick_degrees` 21.2, `pan_center_degrees` 10.2 (75 mm rechts bei Pan 12
  → 12 − 75 / 41.4). Damit gibt die Physik genau diesen Schuss wieder, und der
  Referenzschuss sollte nahe am Bull landen: Tilt fürs Bull ca. 5.7° ab Klick.
  Bei 0.82 m Basis liegt die ganze Scheibe zwischen Tilt ca. 2° und 9°, also
  innerhalb der Grenzen 0.7–11°.
- Unsicherheit: Treffer von Hand gemessen (±1–2 cm), Zeitbasis angenommen,
  ein einzelner Schuss. Die Probeschüsse lernen den Rest.
