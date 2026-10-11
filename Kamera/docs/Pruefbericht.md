# Prüfbericht: Schwachstellen des Kamerateils (Stand 11. Oktober 2026)

Zum Abschluss habe ich den ganzen Kamerateil noch einmal auf Schwachstellen
prüfen lassen: den Code durchgesehen, Grenzfälle mit der virtuellen Kamera
getestet und die echten Bilder des Schlusstests künstlich gestört
(Robustheitstest). Gemessen wurde mit Modell v9 und den Standardeinstellungen,
gezählt wie an der Maschine (pro Bild die sicherste Spitze).

## Robustheitstest

Die 45 Bilder des Schlusstests (40 Würfe, 5 leere Scheiben) wurden mit dem
Computer verändert. Bei Drehung und Verkleinerung wurden die Annotationen
mitgerechnet.

![Robustheitstest](bilder/robustheit.png)

| Störung | Felder richtig (von 40) | Bemerkung |
|---|---|---|
| keine (Original) | 40 | Median 1.2 mm |
| 50 % Licht / 150 % Licht / Schatten über der halben Scheibe | 39 / 40 / 40 | Licht ist unkritisch |
| 30 % Licht | 35 | sehr dunkel: einzelne Würfe fehlen |
| wenig Kontrast | 38 | |
| starkes Bildrauschen | 31 | |
| starke JPEG-Kompression | 35 | |
| tiefe Auflösung (640×360 statt 1920×1080) | 37 | Median 1.8 statt 1.2 mm |
| Kamera 5° / 15° verdreht | 39 / 39 | unkritisch |
| Scheibe 60 % so gross im Bild | 39 | unkritisch |
| Scheibe 40 % so gross (Doppelring ca. 18 % der Bildhöhe) | 14 | Scheibe nur noch in 38 % der Bilder erkannt |
| Bewegungsunschärfe 3 / 5 / 8 / 11 Pixel | 40 / 39 / 34 / **0** | ab ca. 10 Pixel wird die Scheibe nicht mehr erkannt |
| unscharf (Gauss σ = 1 / 1.5 / 2 Pixel) | 39 / 36 / 32 | |

**Wichtigstes Ergebnis:** In **keinem** Fall gab es einen falschen Treffer
auf einer leeren Scheibe, und fast nie ein falsches Feld. Wenn die Störung zu
stark ist, misst das Programm einfach nicht (`ok = False`). Für die Maschine
ist das das gutmütige Verhalten: lieber keine Messung als eine falsche.

## Gefundene Schwachstellen und was ich dagegen gemacht habe

| Nr. | Schwachstelle | Gefunden durch | Massnahme | Stand |
|---|---|---|---|---|
| 1 | **Unscharfe Bilder** (Kamera wackelt noch, Fokus falsch): ab ca. 10 Pixel Bewegungsunschärfe keine Erkennung mehr | Robustheitstest | Neue Warnung «Bild unscharf» (Schärfe unter 150; scharfe Bilder haben 700–1500). Die Steuerung kann dann kurz warten und nochmals messen. An der Maschine: Kamera vibrationsarm montieren, nach dem Wurf warten (die Steuerung misst nach 1.5 s). | behoben (Warnung) |
| 2 | **Mehrere Darts in der Scheibe:** Das Programm misst die sicherste Spitze, das kann ein alter Dart sein | Code-Durchsicht | Neue Option `measure(..., known_tips=[...])`: Spitzen bei schon gemessenen, noch steckenden Darts werden übergangen. Mit echten Bildern mit mehreren Darts noch **nicht geprüft** (der Versuch, Darts künstlich ins Bild zu kopieren, war nicht brauchbar). Sicherste Lösung: den Dart nach jedem Wurf ziehen. | teilweise |
| 3 | Eine Sicherheitsschwelle für die Spitze unter 0.05 wirkte nicht, weil das Modell intern schon bei 0.05 abschnitt | Auswertung des Schlusstests | behoben (`from_config` nimmt die tiefere Schwelle) | behoben |
| 4 | Mit backend `torch` stürzte das Programm ohne Grafikkarte ab | Code-Durchsicht | automatischer Wechsel auf den Prozessor; neu `backend: auto` | behoben |
| 5 | Die Feinanpassung des Rasters verschlechterte mit v8 die Ergebnisse leicht und verfälschte Messungen auf DeepDarts-Bildern | Auswertung | ausgeschaltet | behoben |
| 6 | Kleine Scheibe im Bild (unter ca. 30 % der Bildhöhe) | Runde 3, Robustheitstest | Empfehlung: Doppelring 40–50 % der Bildhöhe; der Befehl `kamera` zeigt den Anteil an | Hinweis |
| 7 | Neue Kameraperspektiven brauchen eigene Trainingsbilder | Runde 2 | Kamera an der Maschine so montieren wie im Schlusstest; bei einer ganz neuen Position eine Runde Bilder aufnehmen und nachtrainieren | Hinweis |
| 8 | Die Warnung «Kamera verrutscht?» vergleicht mit dem ersten Raster der Sitzung. Ist ausgerechnet dieses falsch erkannt, warnt sie danach bei jedem Wurf | Code-Durchsicht | Nach bewusstem Umstellen oder bei Dauerwarnung `raster_watch.reset()` (in der Steuerung Taste C) | Hinweis |
| 9 | **Datensicherung:** Bilder und Annotationen (`Kamera/daten`) liegen nur auf meinem PC, nicht auf GitHub (zu gross, privat). Die Modelle sind als GitHub-Release gesichert. | Durchsicht | Ordner `Kamera/daten` regelmässig auf einen USB-Stick oder in eine Cloud kopieren | offen (ich) |
| 10 | Kleine Stichproben: Schlusstest 40 Würfe, Test von vorne 20 Würfe | Auswertung | In der Arbeit ehrlich angeben (40 von 40 → mit 95 % Sicherheit über 91 %) | Hinweis |
| 11 | Sehr wenig Licht und starkes Bildrauschen kosten einzelne Würfe | Robustheitstest | normales Raumlicht, kein Nachtbetrieb | Hinweis |

## Was ich zusätzlich geprüft habe, ohne Befund

- **Ringmasse:** Bei 358 von 359 selbst abgelesenen Punktzahlen (Runden 1–3
  und Schlusstest) passt das berechnete Feld. Das eine abweichende Bild liegt
  mitten im Doppelring, vermutlich ein Tippfehler.
- **Leere Scheiben:** In allen Tests (Runde 3: 39, Schlusstest: 5, alle
  Störungen) nie ein falscher Treffer.
- **Gerät:** Auf dem PC mit RTX 4090 ca. 0.1 s pro Bild, auf dem Prozessor
  ca. 0.8 s. Ohne Grafikkarte wechselt das Programm selbst.
- **Schnittstelle zur Steuerung:** 134 Tests der Steuerung laufen gegen den
  aktuellen Kamerateil; ein eigener Test prüft die benutzten Funktionen.
- **Automatische Tests:** 140 Tests, auf GitHub unter Windows grün.
- **Schärfewarnung auf echten Bildern:** Keine einzige falsche Warnung auf
  255 echten Bildern (kleinster Wert 704).
