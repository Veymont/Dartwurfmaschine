# Mechanik – Montageprotokoll Dartmaschine

Laufendes Protokoll zum mechanischen Zusammenbau: Datum, Schritt, was gemacht wurde, gemessene Werte, Probleme und Lösungen. Neueste Einträge unten anhängen. Grundlage: `claude/Kontext_Mechanik_Zusammenbau.md`. Zusammenfassung des Stands vom 03.10.2026, 16:17 Uhr: `claude/Uebergabebericht_Mechanik_2026-10-03.md`.

> ⚠️ **Pflicht-Erinnerungen:**
> 1. Vor jedem Neudruck von Pan_Platform2 oder Tilt_Cradle2 zuerst die offenen CAD-Korrekturen umsetzen (Liste: Kontextdokument, Abschnitt 11). **Stand 05.10.:** Die Korrekturen sind im CAD der Pan_Platform2 umgesetzt (Feature „Korrekturen_v36“, siehe Eintrag unten). Vor dem Druck: Dokument speichern, STL neu exportieren, **Tilt_Cradle2 und Tilt_Hebel mitdrucken**.
> 2. ~~Gewindestift M3×5 der Kupplung mit mittelfester Schraubensicherung sichern~~ → **erledigt (12.10.2026, Jonathan).** Die Spindel ist seit dem 03.10. mit Sekundenkleber in der Kupplung verklebt.

---

## Referenz: CAD-Stand (Fusion-Assembly „Dartmaschine“ v32, Stand 02.10.2026)
| Bauteil im Assembly | CAD-Version |
|---|---|
| PanTilt_Base2.v.1 | v19 |
| Pan_Platform2 | v35 |
| Tilt_Cradle2 | v20 |
| Tilt_Hebel | v10 |
| Kupplung_Tilt_gedruckt | v8 |
| Spindel_Mutterblock | v8 |
| Spindel M4 für Tilt | v5 |
| Grundplatte | v11 |
| FuehrungGrat | v33 |
| DerStab | v6 |
| SchlittenGrat | v6 |
| Anschlagpuffer_TPU (2×) | v2 |
| **Riegelhalter** | **v12** (02.10.: Servo-Platte 9 mm nach hinten, Servo von aussen) |
| Riegelbolzen | v7 |
| Riegel_Gestaenge | v4 |
| Servohebel_Riegel | v7 |
| **Endschalter_KW11-3Z_Rolle** | **v3** (02.10.: Lötfahnen korrigiert) |
Alle Referenzen im Assembly aktuell (geprüft 02.10.). Wichtig: Gedruckte Teile können älter sein als diese CAD-Versionen → vor jedem Einsatz/jeder Schraube das echte Loch prüfen.

---

## Status Druckteile (Stand 05.10.2026)
| Teil | gedruckt? | Bemerkung |
|---|---|---|
| PanTilt_Base2 | ✔ | M2-Löcher auf Ø3,0 aufgebohrt (V2) |
| Pan_Platform2, Kupplung_Tilt, Spindel_Mutterblock | ✔ | Pan_Platform2: Bodenschlitz Tilt-Endschalter von Hand aufgefeilt; Tilt-Lagerbohrung Ø15,3 leicht nachgefeilt |
| Tilt_Cradle2, Tilt_Hebel | ✔ | Tilt_Cradle2 passte ohne Nacharbeit; Hebel am 03.10. mit Epoxid auf die Welle geklebt, ausgehärtet |
| Grundplatte, FuehrungGrat (2 Teile), DerStab, SchlittenGrat | ✔ | Führung verklebt und ausgehärtet; seit 05.10. an der Grundplatte verschraubt, Stab gesichert |
| 2× Anschlagpuffer TPU | ✔ | 100 % Füllung → sehr hart; Neudruck mit 25 % Gyroid geplant (Einstellungen am 03.10. gegeben, Druck nicht bestätigt) |
| Riegelhalter | **v12 gedruckt und montiert** | v11 unbrauchbar (Servo nicht einbaubar) |
| Riegelbolzen, Riegel_Gestaenge, Servohebel_Riegel | ✔ | |

## Status Kaufteile / Werkzeug (Stand 03.10.2026)
| Teil | vorhanden? | Bemerkung |
|---|---|---|
| Gewindestange M4 | ✔ | ca. 50 mm, in die Kupplung geklebt (03.10.) |
| 2× „4,0×30“ Kreuzschlitz | ✔ | metrisch M4, als Gelenkbolzen verwendet |
| Stoppmutter M4 | ✔ | 5 Stück vorhanden (1 verbaut am Gelenkbolzen) |
| U-Scheibe DIN 125 4,3 | ✔ | ursprünglich 6, 1–2 verloren → 4–5; 2 am Tilt-Gelenk verbaut |
| Karosseriescheibe 4,3×15 | ✔ | 2 (1 für Zapfen Riegelbolzen) |
| Hauptfeder | ✔ | Blocklänge ≈ 52 mm → ok (siehe V1) |
| Endschalter KW11-3Z mit Rolle | ✔ | mehrere Reserve-Schalter vorhanden; Gehäuse 6,7 mm dick, Lötfahnen 3,0–3,05 mm breit (gemessen) |
| M2×10 / M2×8 | ✔ | M2×10 am 02.10. wiedergefunden → Pan-Endschalter verschraubt |
| **M3×8 Zylinderkopf DIN 912** (10) | geliefert, **Abholung Montag 05.10.2026** (nicht bestätigt) | Pan-Motor 4, Riegelhalter→Führung 2, Zapfen 1 (+3 Reserve) |
| **M3-Stoppmutter DIN 985** (3) | geliefert, Abholung Montag 05.10.2026 (nicht bestätigt) | Gelenk Gestänge↔Servohebel (+2 Reserve) |
| 2K-Epoxid, Reinigungsalkohol | ✔ da | |
| Sekundenkleber (90 s) | ✔ da | für die Spindel verwendet |
| Schraubensicherung mittelfest | ✘ **noch nicht da** | für den Gewindestift der Kupplung (Pflicht-Erinnerung 2) |
| Bohrer, Metallsäge, Feile, Lötkolben, Inbus 1,5–3, Gabelschlüssel 5,5/7, Schleifpapier 240/400, Schieblehre | ✔ | |
| Übrige Schrauben/Muttern/Scheiben | ✔ | siehe Einkaufsliste „Stand 29.09.2026 – gekauft“ |
| Elektronik-Kleinmaterial | geliefert, Abholung Montag 05.10.2026 (nicht bestätigt) | Liste in `claude/Kontext_Elektronik_Aufbau.md`, Abschnitt 3 |

---

## 01.10.2026 – Start
- Kontextdokument gelesen, Fusion verbunden (Assembly „Dartmaschine“ v30 offen).
- Protokoll angelegt. Bestandsaufnahme gemacht (oben).

## 01.10.2026 – Problem: Probeschuss reisst das hintere Stück der Führung ab
- Probeschuss nur mit Führung, Schlitten und Stab (ohne Grundplatte, TPU-Puffer eingesteckt) → hinteres Stück der Führung weggesprengt.
- **Korrektur:** Die Führung ist **nicht** mit Schwalbenschwanz geteilt, sondern im Slicer mit **gesteckten Zapfen** (4 Stifte am hinteren Stück, Löcher im langen Teil).
- Befund aus dem Foto: an der Teilung auseinandergezogen, kein PLA gebrochen; hinteres Stück trägt die **Rückwand** (Federauflage); die **4 Grundplatten-Löcher** sitzen **alle im langen Teil** → Grundplatte hält das hintere Stück nicht.
- Ursache: Steckzapfen halten in Zugrichtung nur durch Reibung; im Test war der lange Teil frei → Aufprall des Schlittens (≈ 4,4 J) reisst ihn nach vorne, hinteres Stück bleibt zurück. In der fertigen Maschine bleibt die statische Federkraft ≈ 73 N auf der Teilung.
- **Entscheid (Jonathan):** Teilung mit **2K-Epoxid** verkleben (Stirnflächen + Zapfen), Ausrichtung mit eingesetztem DerStab (Stab bringt Vierkantloch der Rückwand und vordere Stabhalterung auf eine Linie). Plan B: verschraubte Lasche (CAD).
- **Keine Probeschüsse**, bis die Führung verklebt und an der Grundplatte verschraubt ist.

## 01.10.2026 – V1: Blocklänge Hauptfeder ✔
- d ≈ 2,0 mm, 26 Windungen → Blocklänge ≈ **52 mm**; gespannt 79,4 mm → **27 mm Reserve**. ✔
- Optional offen: Aussendurchmesser (erwartet ≈ 26 mm).

## 01.10.2026 – Nachbestellung statt Schrauben kürzen
- Scheiben als Distanz reichen am Pan-Motor nicht (nur 0,1 mm Luft im 4,5-mm-Motorgewinde, zu wenig Scheiben).
- **Entscheid:** 10× M3×8 + 3× M3-Stoppmutter nachbestellt (01.10., geliefert 02.10.). → Schritt „7× M3×10 kürzen“ **entfällt**; Gelenk Gestänge↔Servohebel mit M3-Stoppmutter.

## 01.10.2026 – CAD-Prüfung V2/V3
- **PanTilt_Base2:** 2 M2-Einsatzlöcher (Pan-Endschalter) Ø3,0, **5,0 mm tief**. Motorplatte 4,0 mm (Löcher Ø3,4) → M3×8 greift 4,0 mm ins 4,5-mm-Motorgewinde ✔.
- **Tilt_Hebel:** Bolzenloch ist ein **Langloch** (Breite 4,0, Länge 7,7 mm, Mittenabstand 3,7 mm) → **nicht aufbohren**.
- **Spindel_Mutterblock:** Querloch Ø4,0, 14,2 mm, durchgehend. Längs: Einsatzloch Ø5,7 (7,3 mm), darunter Spindel-Freiloch Ø4,5.
- Erkenntnis (Jonathan): Schwenken/Gleiten passiert nur im Langloch des Hebels → der Bolzen **darf im Mutterblock stramm sitzen**.

## 01.10.2026 – V3: Tilt-Gelenk (Hebel ↔ Mutterblock) trocken zusammengebaut ✔
- Reihenfolge (laut CAD, Kopf auf der Mutterblock-Seite): Kopf – U-Scheibe 4,3 – Mutterblock – U-Scheibe 4,3 – Tilt-Hebel – U-Scheibe 4,3 – Stoppmutter M4 (Scheibe unter dem Kopf am 02.10. wieder entfernt, siehe unten).
- Mutter angezogen, bis kein seitliches Spiel, Hebel gleitet über das ganze Langloch. Jonathan: „perfekt, sitzt“. ✔
- Hebel ist noch **nicht** auf die Cradle-Welle geklebt.

## 01./02.10.2026 – V4 + Einsätze V5a–d ✔
- **V4:** Tilt-Welle (Ø15,0) in Lagerbohrung Pan_Platform2 (Ø15,30, 38,5 mm) – Bohrung musste leicht nachgefeilt werden, danach ok.
- **V5a Tilt_Cradle2:** 4× M3×6×5.0 (Loch Ø4,7, 6,3 mm tief) eingeschmolzen ✔.
- **V5b Kupplung:** M4×6×6.0 auf der Spindelseite (Ø5,7 – nicht die Motorseite Ø5,25/D-Bohrung!) mit eingedrehter Schraube als Ausrichthilfe; M3×5×4.2 im Querloch für den Gewindestift (sitzt auf Stufe, ≈ 0,7 mm versenkt) ✔.
- **V5c Mutterblock:** M4×6×6.0 als Spindelmutter, mit Gewindestange durch das Ø4,5-Loch ausgerichtet ✔. Ein Stangenende war vom Sägen beschädigt → durch mehrfaches Durchdrehen gangbar gemacht.
- **V5d Riegelhalter (v11):** 4× M3×5×4.2 von der Innenseite eingeschmolzen – **Fehler, siehe 02.10. (Riegelhalter v11 unbrauchbar)**.

## 02.10.2026 – Problem V5e: Tilt-Endschalter-Aufnahme in der Pan_Platform2 nicht montierbar
- Kein Zugang zu den M2-Einsatzlöchern; Endschalter passte nicht hinein.
- CAD-Befund (Pan_Platform2 v35): M2-Löcher öffnen in einen **Schlitz von nur 7,4 mm**; gegenüber **4,3 mm dicke Wand** auf der Lochachse → weder Lötkolben noch Schraubenköpfe haben Platz. **Konstruktionsfehler.** (Erste Einschätzung „26 mm Spalt“ war falsch.)
- Gemessen: Schalter 6,7 mm dick, Lötfahnen 3,0–3,05 mm breit; Bodenschlitz im CAD nur **2,7 mm**. Ursache: Fahnen im Schalter-CAD um 90° verdreht.
- **Endschalter-CAD korrigiert (02.10., v3 gespeichert):** Lötfahnen 0,5 × 3,05 × 4,3 mm in richtiger Lage. Basis-Aufnahme kollisionsfrei; Pan_Platform2 kollidiert mit 2,7-mm-Schlitz.
- **Entscheid (Jonathan):** Tilt-Endschalter **nicht verschraubt**: Kabel vorher anlöten, Bodenschlitz aufgefeilt (≈ 4 mm), Schalter einstecken und **festkleben** (Empfehlung 2K-Epoxid, nur Gehäuseseite zur Wand). Falls es nicht hält: Pan_Platform2 neu drucken. M2-Einsätze in der Pan_Platform2 entfallen.
- **Pflicht-Erinnerung 1 festgelegt** (vor Neudruck an CAD-Korrekturen erinnern).

## 02.10.2026 – Basis: M2-Einsätze, 608-Lager, Pan-Endschalter ✔
- V2: M2-Löcher der Basis auf Ø3,0, 5 mm tief aufgebohrt; 2× M2×4×3.2 eingeschmolzen ✔.
- M1a: 608 in die Ø22,1-Tasche (7 mm tief), bündig, Innenring dreht frei ✔.
- M1b: Pan-Endschalter mit **2× M2×10** (≈ 3,3 mm im Einsatz) ✔ – flach auf dem Sockel, Hebel/Rolle zur Mitte, Lötfahnen nach aussen (frei, später lötbar), Rolle vorne. Jonathan: „perfekt“.

## 02.10.2026 – M2a/M2b/M2c: Tilt-Motor, Kupplung, Spindel
- **M2a Tilt-Motor ✔:** 4× M3×10 durch die 6-mm-Motorplatte direkt ins Motorgewinde (4 mm Eingriff). Die Pan_Platform2 hat hier **keine** Einsätze (Durchgangslöcher Ø3,4). Werkzeuglöcher in der vorderen Platte laut Jonathan sehr praktisch, aber etwas klein; nur 3 nutzbar, die 4. Schraube mit kleinerem Inbus von der Seite angezogen. → CAD-Notiz (Abschnitt 11, niedrige Priorität). Offen: Kopf der 4. Schraube auf Ausrunden prüfen.
- **M2b Kupplung ✔:** Motor-Seite zum Motor, Querloch auf die D-Fläche, ≈ 1 mm Luft zum Motorbund; **Gewindestift M3×5** (nicht M3×10 – stünde ≈ 5 mm vor) festgezogen, **noch ohne Schraubensicherung**.
- **M2c Spindel:** trocken eingedreht (bis Anstoss an die Motorwelle, ½ Umdrehung zurück), schlechteres Ende in die Kupplung. **Schraubensicherung fehlt** → später.
- **Pflicht-Erinnerung 2 festgelegt (Jonathan):** Bevor der Tilt-Motor zum ersten Mal elektrisch dreht, Spindel und Gewindestift sichern. Eingetragen in Kontext Mechanik, Kontext Elektronik, Protokoll und Projektgedächtnis.

## 02.10.2026 – Trockenmontage Tilt, Reibung am Gelenkbolzen
- Jonathan hat Mutterblock (mit Hebel) auf die Spindel gedreht und das Tilt_Cradle2 in die Pan_Platform2 gesteckt (trocken, Hebel nicht geklebt).
- **Problem:** Der Kopf des Gelenkbolzens (Mutterblock-Seite) streift ständig an der Pan_Platform2. CAD: zwischen Mutterblock und Wand (x ≈ −17 mm) nur 5,0 mm; Kopf + Scheibe zu hoch (CAD-Kopf nur 2,2 mm hoch modelliert).
- **Lösung:** Scheibe unter dem Kopf weggelassen (keine Funktion, da Bolzen fest im Mutterblock). Neue Reihenfolge: **Kopf – Mutterblock – Scheibe – Hebel – Scheibe – Stoppmutter**. Danach noch nicht ausdrücklich bestätigt, dass der Kopf frei läuft → beim nächsten Durchdrehen prüfen; sonst Kopf ≈ 0,5 mm flacher feilen.
- Mutterblock zeigt leichtes seitliches Spiel – laut Jonathan vermutlich, weil der Hebel noch nicht geklebt ist und etwas Gewindespiel; vorerst akzeptiert.
- CAD-Notiz für später: mehr Abstand zwischen Mutterblock und Wand der Pan_Platform2 (Kontext Abschnitt 11, Punkt 4).

## 02.10.2026 – Grundplatte, Gleitflächen ✔
- Grundplatte mit 4× M3×10 auf das Tilt_Cradle2 geschraubt ✔.
- Gleitflächen von DerStab, Schlitten und Führung (ohne Klebeflächen) mit 240/400 geglättet ✔.

## 02.10.2026 – Problem: Servo lässt sich im Riegelhalter v11 nicht einbauen → CAD v12, Neudruck
- Befund: Im CAD v11 lagen die Servo-Laschen auf der **Innenseite** der Servo-Platte (z = 168,7 mm). Von innen ist der Servo aber nicht einbaubar: Vor der Platte liegt der Steg der Riegelbolzen-Führung, dazwischen nur ≈ 24 mm Platz für den 40 mm hohen Servo. Real geht der Servo nur **von aussen** in die Öffnung. **Konstruktionsfehler** (und falsche Anleitung bei V5d: Einsätze innen eingeschmolzen).
- Mit dem alten Teil und Servo von aussen läge der Servo 9 mm zu weit vorne → Servohebel 9 mm neben dem Gestänge → Riegel funktioniert nicht. Die innen eingeschmolzenen Einsätze würden die Schrauben von hinten zwar fassen (1 mm PLA + 5 mm Gewinde), das löst das Lageproblem aber nicht.
- **CAD-Änderung (Riegelhalter v12, gespeichert):** Servo-Platte um **9 mm nach hinten** versetzt (Platte z = 159,7–165,7 mm; 9 = 6 mm Platte + 3 mm Lasche). Servo von aussen, Laschen auf der **Aussenseite**; Servo sitzt dadurch **exakt an der gleichen Stelle wie vorher** → Servohebel, Gestänge, Riegelbolzen unverändert. Umsetzung mit Base-Features + Combine (alte Platte weg, neue Platte angefügt), ein Körper, alle Features gesund, Kollisionsprüfung im Assembly ohne Befund.
- Abstände neu (Servo-Platte innen zu …): Steg der Bolzenführung ≈ 14 mm, Riegelbolzen ≈ 10 mm, Gestänge ≈ 10,5 mm, Servohebel ≈ 4 mm.
- **Neudruck Riegelhalter v12** gestartet (02.10., ca. 2 h 15 min). Druckeinstellungen wie beim ersten Druck: auf dem Flansch liegend, 0,16 mm, 4 Wände, 6/5 Deck-/Bodenschichten, 40 % Gyroid, Baumstützen (auto, 30°), Brim auto.
- Danach: 4× M3×5×4.2 **von der Aussenseite** (Laschenseite) bündig einschmelzen; Servo von aussen mit 4× M3×10 montieren.

## 02./03.10.2026 – Riegelhalter v12: Einsätze, Servo montiert ✔
- Stützen entfernt, 4× M3×5×4.2 von der **Aussenseite** bündig eingeschmolzen, Servo **von aussen** eingesteckt und mit 4× M3×10 verschraubt (ohne Gummitüllen). Jonathan: „klappt alles“.
- Servowelle sitzt **oben**. Das Kabel kommt beim DS3218 auf der Seite der Welle heraus, also ebenfalls oben (frühere Angabe „Kabel unten“ war falsch). Kein Problem: Kabel später aussen nach unten führen und sichern.
- Servohebel noch nicht montiert (erst wenn der Servo elektrisch auf 90° steht).
- M3×8 und Elektronik-Päckchen können erst am **Montag, 05.10.2026** abgeholt werden.

## 03.10.2026 – Spindel in die Kupplung geklebt (Sekundenkleber)
- Jonathan hat die Spindel mit sehr starkem 90-s-**Sekundenkleber** in den M4-Einsatz der Kupplung geklebt (nicht Epoxid, keine Schraubensicherung).
- Spindel ging einige Millimeter weniger tief hinein: **Überstand 45,5 mm** (CAD ≈ 41 mm) → etwa 4–5 mm im Einsatz. Reicht für ≈ 20 N Axialkraft. CAD-Prüfung: Auch 10 mm mehr Überstand stösst nirgends an.
- Hinweise: Sekundenkleber ist spröde → Kontrollstrich über Kupplung und Spindel ziehen. **Nicht bestätigt:** Motor dreht nach dem Kleben noch frei; Rundlauf der Spindel.
- Pflicht-Erinnerung 2 angepasst: offen ist nur noch der **Gewindestift M3×5** (Schraubensicherung, nie Kleber).

## 03.10.2026 – Führung und Tilt-Hebel mit 2K-Epoxid verklebt
- **Führung:** Stirnflächen und Zapfen angeschliffen, mit Alkohol gereinigt, mit 2K-Epoxid verklebt, DerStab (umwickelt) als Ausrichthilfe.
- **Tilt-Hebel:** Epoxid in die D-Bohrung, Cradle-Welle eingeschoben, flach auf flach. Scheibe und Stoppmutter blieben montiert (Vorschlag Jonathan).
- Erkenntnis (Jonathan): Die Winkellage des Hebels ist durch die **D-Form** festgelegt; Spindelposition und Kippwinkel beim Kleben spielen keine Rolle. Die frühere Ausricht-Anleitung (9 mm, Wasserwaage) war unnötig. Rest-Spiel der D-Passung ≈ ±3° → flach auf flach aushärten lassen. Der Tilt-Endschalter misst das Cradle direkt, die Nullage kommt später aus der Kalibrierung.
- Beides mit einer Mischung geklebt. Genauer Zeitpunkt nicht protokolliert → Aushärtezeit laut Packung abwarten, bis dahin nicht bewegen und nicht belasten.

## 03.10.2026 – Riegelbolzen und Riegelfeder eingebaut
- Riegelbolzen und Riegelfeder (4,5 × 24 × 0,6) in den Riegelhalter v12 eingesetzt. Funktioniert laut Jonathan: Bolzen schnappt zurück.
- **Beobachtung:** Die Feder biegt sich im eingebauten Zustand **nach oben** aus (knickt aus, weil sie zwischen den Taschen ≈ 16 mm frei ist). Risiko: Sie kann bei Vibration aus den Taschen springen.
- Vorschlag zum Testen (noch nicht im CAD geprüft): M3×10-Gewindestift lose als Kern in die Feder legen (Feder innen ≈ 3,3 mm, Stift Ø3, 10 mm lang < kürzeste Federlänge ≈ 14,5 mm).

## 03.10.2026, 16:17 Uhr – Übergabebericht geschrieben
- `claude/Uebergabebericht_Mechanik_2026-10-03.md` für den Chat „KI-Dartmaschine Elektronik-Aufbau“.
- Die beiden Kontextdokumente (Mechanik, Elektronik) haben noch den Stand 02.10.; der Bericht ist neuer.

## 05.10.2026 – Epoxid ausgehärtet; CAD-Prüfung der Schrauben an der Führung
- Jonathan: Epoxid an Führung und Tilt-Hebel ist fest.
- **Stabsicherung (CAD):** Die M3×25 sitzt **senkrecht von unten**, nicht quer. Aufbau von unten nach oben: Kopf – Einsatz M3×5×5.0 im Boden der Führung (Loch Ø4,7, 6,3 mm tief, öffnet zur Unterseite, ≈ 14 mm vom vorderen Ende) – glattes Loch Ø3,4 – Loch Ø3,4 durch den Stab. Die Schraube wirkt als Stift; Spitze steht ≈ 3 mm über dem Stab. Nur leicht anziehen, sonst zieht der Kopf den Einsatz nach unten heraus.
- **Grundplatte → Führung (CAD):** 4× M3×10 **von unten** durch die Grundplatte (Löcher Ø3,3 bei x ≈ ±26 mm) in die Einsätze M3×6×5.0 der seitlichen **Laschen** der Führung. Laschen 6 mm dick, Löcher Ø4,7 **durchgehend** → Einsätze dürfen von oben eingeschmolzen werden (auf flacher Unterlage, unten bündig). Die Schraubenköpfe unter der Grundplatte liegen in 3 mm tiefen Aussparungen des Cradles.
- **Grundplatte → Cradle (CAD):** 4× M3×10 **von oben**, alle neben der Führung auf der Seite des Riegelhalters (x ≈ 36 und 46 mm); Werkzeugzugang von oben frei, auch mit montierter Führung.
- Schrauben von oben für Grundplatte → Führung gehen nicht: Kopf und Gewinde wären im selben Teil, die Grundplatte hat nur glatte Löcher.
- Schraubenübersicht für die ganze Maschine im Chat gegeben. Verbrauch: M3×10 16 von 32, M3×8 7 von 10.

## 05.10.2026 – Grundplatte ↔ Führung, Grundplatte ↔ Cradle, Stabsicherung ✔
- Einsätze in die Führung eingeschmolzen (4× Laschen, 1× Stabsicherung; die 2× M3×5×4.2 für den Riegelhalter sind nicht ausdrücklich bestätigt).
- Grundplatte vom Cradle gelöst, mit 4× M3×10 von unten an die Führung geschraubt, dann wieder mit 4× M3×10 von oben auf das Cradle geschraubt ✔.
- Stabsicherung mit M3×25 von unten montiert ✔.
- **Offen / nachfragen:** Sind Hauptfeder und Schlitten schon auf dem Stab (sonst Stabsicherung nochmals lösen)? Berührt der Schlitten die Schraubenspitze vorne nicht? Sind die 2 Riegelhalter-Einsätze drin? Wurden M3×8, Stoppmuttern und Elektronik-Päckchen abgeholt?
- **Antworten Jonathan (05.10.):** Hauptfeder und Schlitten sind auf dem Stab ✔; Schlitten berührt die Schraubenspitze nicht (CAD: Schlitten in Ruhe z = 151–286 mm, Stabsicherung z = 305–311 mm → ≈ 19 mm Abstand) ✔; die 2 Riegelhalter-Einsätze sind drin ✔; M3×8, M3-Stoppmuttern und Elektronik-Päckchen sind abgeholt ✔.
- **CAD Riegelhalter → Führung:** 2× M3×8 seitlich von aussen durch den 4-mm-Flansch in die Einsätze der Führungswand (Wand 5 mm dick, Löcher 6 und 15 mm über der Unterseite der Führung); Werkzeugzugang frei. M3×10 stünde 1 mm in den Kanal vor, der Schlitten hat dort nur ≈ 1 mm Luft. Riegelbolzen taucht durch das Ø8,3-Loch der Wand ≈ 5,5 mm in den Kanal.
- Riegelfeder biegt sich weiterhin nach oben. Vorschlag: M3×10 Zylinderkopf als Führungsdorn (Kopf in der Wandtasche Ø6,4, Feder über dem Schaft; ≈ 1,5 mm Luft beim Auslösen, gerechnet). Plan B: Dach zum Aufklipsen (CAD). Ergebnis offen.
- Dartscheibe (Aufstellung, aus der Winkelrechnung): Bull 1,730 m über Boden, Abschusspunkt 2,370 m vor der Scheibenfläche und 1,5045 m über Boden; Standfläche ≈ 1,33 m (Schätzung, an der fertigen Maschine nachmessen).

## 05.10.2026 – Schaden: Pan-Zapfen der Pan_Platform2 abgebrochen
- Jonathan: Der Fortsatz mit dem Wellenprofil für den Pan-Motor (Zapfen unten an der Pan_Platform2) ist abgebrochen. Hergang und genaue Bruchstelle noch offen (Foto angefragt).
- **CAD-Befund (v35):** Zapfen Ø8,0 × 6 mm (für den 608-Innenring) mit durchgehender D-Bohrung Ø5,2 → **Wandstärke nur 1,4 mm** (Ringfläche ≈ 29 mm²), darüber 1 mm Bund Ø11, dann die Nabe. Die D-Bohrung ist 17,3 mm lang, davon 6,5 mm im dünnen Zapfen. Der Zapfen ist die schwächste Stelle im Pan-Lastpfad; ohne eingesteckte Motorwelle trägt er Biegung allein.
- Lösung A (Jonathan): wieder ankleben. Empfehlung: 2K-Epoxid, Pan-Motorwelle (eingefettet) als Ausrichtlehre.
- **Pflicht-Erinnerung 1 ausgelöst** (möglicher Neudruck): offene CAD-Korrekturen aus Kontext Abschnitt 11 plus neue Punkte zum Zapfen besprochen (D-Passung nur in der Nabe, Zapfen innen mit Spiel; Ausrundung am Zapfenfuss; Druckeinstellungen; langfristig Metallhülse 8×5).
- **Wichtige Folge für einen Neudruck:** Der Tilt-Hebel ist auf die Cradle-Welle geklebt. Das Cradle ist dadurch in der Lagerbohrung der Pan_Platform2 **gefangen** (Hebel auf der einen, Cradle-Körper auf der anderen Seite) und lässt sich weder aus der alten noch in eine neue Pan_Platform2 mit geschlossener Bohrung stecken. Optionen: (i) Tilt_Cradle2 und Tilt_Hebel ebenfalls neu drucken, (ii) neue Pan_Platform2 mit geteiltem Tilt-Lager (verschraubter Lagerdeckel). Entscheid offen.
- **Hergang (Jonathan):** Die Pan_Platform2 steckte in der Basis, **ohne eingebauten Pan-Motor**, und wurde auf einer Seite leicht überlastet. Der Zapfen ist nicht ganz ab, er hängt noch an (Anriss).
- **Regel ab jetzt:** Die Pan_Platform2 nie ohne Motorwelle in die Basis setzen und nie seitlich hebeln. Reihenfolge: zuerst Pan-Motor an die Basis, dann die Plattform.
- **Reparaturvorschlag:** Pan-Motor montieren (4× M3×8), Welle und 608-Innenring dünn einfetten, 2K-Epoxid in den Riss arbeiten, Plattform in Einbaulage aufsetzen und so aushärten lassen (Welle innen und Lager aussen richten den Zapfen aus). Ergebnis offen.

## 05.10.2026 – CAD: Pan_Platform2 „Korrekturen_v36“ (für einen möglichen Neudruck)
- **Entscheide Jonathan:** Tilt-Endschalter in der neuen Version **verschraubt**. Falls die Pan_Platform2 neu gedruckt wird, werden **Tilt_Cradle2 und Tilt_Hebel ebenfalls neu gedruckt** (geschlossene Lagerbohrung bleibt, kein geteiltes Lager).
- Umgesetzt im Dokument Pan_Platform2 (Basis v35, ein Base-Feature mit 7 Werkzeugkörpern + ein Combine-Schnitt, Körper bleibt ein Stück, alle Features gesund, 945 mm³ entfernt). **Noch nicht gespeichert** – Jonathan speichert mit Ctrl+S und aktualisiert das Assembly.
  1. **Tilt-Lagerbohrung** Ø15,3 → **Ø15,5** (Welle Ø15,0).
  2. **Werkzeuglöcher** für die Tilt-Motorschrauben bei x = −45 mm (2 Stück) Ø3,4 → **Ø4,5**.
  3. **Tilt-Endschalter:** niedrige Lippe gegenüber der Einsatzwand entfernt (x −12,3…−8, bis y −13) → Schraubenköpfe, Inbus und Lötkolben kommen von der Seite an die 2 M2-Einsatzlöcher (Ø3,0 × 5 mm, unverändert). Schalter wird mit 2× M2×10 verschraubt.
  4. **Bodenschlitz** für die Lötfahnen 2,7 → **4,0 mm**.
  5. **Tasche für den Kopf des Gelenkbolzens** in der 3 mm dicken Seitenwand: 1,2 mm tief (Restwand 1,8 mm), 12 × 24 mm → Platz 5,0 → 6,2 mm.
  6. **Pan-Zapfen:** D-Profil nur noch in der Nabe (9,8 mm lang); im Zapfen ist die Bohrung rund Ø5,2, der dünne Zapfen überträgt kein Drehmoment mehr.
- Kollisionsprüfung der neuen Geometrie gegen alle Teile im Assembly: ohne Befund (auch die korrigierten Lötfahnen des Endschalters).
- **Bewusst nicht geändert:** (a) 4. Werkzeugloch bei x = −14, y = −22: Der Weg dahinter läuft durch die 3 mm dicke Seitenwand unter dem Tilt-Lager; eine Nut würde sie auf < 1 mm schwächen, und ein normaler Inbus reicht ohnehin nicht 76 mm weit. (b) Zapfen-Wandstärke 1,4 mm: durch Lager-Ø8 und Wellen-Ø5 vorgegeben. (c) Ausrundung am Zapfenfuss: Die Kantenrundung des 608 lässt höchstens ≈ 0,15 mm zu, das bringt nichts. Wirklich stärker wird die Stelle nur mit einer Metallhülse 8 × 5 mm statt des gedruckten Zapfens.
- Tilt_Cradle2 (v20) und Tilt_Hebel (v10) bleiben im CAD unverändert.

## 05.10.2026 – Stabilitätsprüfung Pan/Tilt im CAD (auf Wunsch von Jonathan), v36 NICHT drucken
- Jonathan hat Pan_Platform2 als **v36** gespeichert (Assembly v34 verwendet v36) und bemängelt den Tilt-Anschlag („komische Stelle, kaum Kontakt“).
- **Fehler in v36:** Beim Entfernen der Lippe am Endschalter wurde der **Fuss der Anschlagsäule** mit weggeschnitten (Säule x −12,3…−8, z 150…164, stand vorher auf Lippe/Boden). In v36 hängt sie nur noch an 3 mm der Motorplatte. → **v36 nicht drucken**, Korrektur in v37.
- **Tilt-Anschlag (Ist):** Säule 4,3 × 14 mm (60 mm²), ≈ 16 mm hoch, 40–54 mm vor der Tilt-Achse, trifft die Führungsunterseite aussermittig bei −3,5…−4°. Sie steht ausserdem der 2. Endschalter-Schraube im Weg.
- **Vorschlag Anschlag neu:** Säule entfernen; breite Auflage (≈ 38 × 10 mm) auf dem massiven Tilt-Lagerblock direkt unter der Grundplatte (z ≈ 124–134), Oberseite passend zu −3,5°. Optional zusätzlich Spindel-Anschlag (2 gekonterte M4-Stoppmuttern hinter dem Mutterblock), damit bei einem Motorfehler die Kraft (≈ 300–750 N an der Mutter bei Blockade, gerechnet) nicht über Hebel und Klebung läuft. Entscheid offen.
- **Pan-Abstützung (wichtigster Befund):** Drehende Masse laut CAD ≈ 1,1 kg (real leichter), Schwerpunkt ≈ (x −2, z 175), also ≈ 65 mm vor der Pan-Achse. Abstützung nur an zwei Stellen: 608-Lager (0/110) und Gleitstütze (−29,5/154, im CAD 0,2 mm Luft). Der Schwerpunkt liegt **vor und neben** der Gleitstütze → die Plattform will nach vorne/seitlich kippen; gehalten wird das nur vom dünnen Zapfen (≈ 5 N Zug, ≈ 0,2–0,4 Nm Biegung, gerechnet) und der Motorwelle. Das erklärt, warum der Zapfen so empfindlich ist.
- **Vorschlag:** zweite, breite Gleitstütze unter dem Tilt-Motor (Motorunterseite y −58,7, x −50,7…−8,4, z 167…207; Raum darunter bis zur Fussplatte y −120 ist frei) als separates Druckteil auf der Fussplatte, Höhe ≈ 61 mm, mit 2 verstellbaren Gleitpunkten (M3-Einsätze + M3×16). Funktioniert mit den vorhandenen Teilen. Entscheid offen.
- **Tilt-Lagerung:** Bohrung 38,5 mm lang, Tilt-Gruppe laut CAD 690 g mit Schwerpunkt x ≈ +11,5 mm, nahe am Cradle-Arm (x 22…52) → unkritisch.
- **Korrektur Pan-Motor:** Die 4× M3×8 kommen **von oben** (Köpfe auf der Turmplatte, y −45…−42, unter der Plattform), der Motor wird von unten angesetzt. Frühere Angabe „von unten“ war falsch. Die Schrauben müssen drin sein, bevor die Plattform aufgesetzt wird.

## 05.10.2026 – CAD umgesetzt (Freigabe Jonathan: „ja, setze alles um“)
- **Pan_Platform2, auf Basis v36, noch zu speichern (wird v37):**
  - Alte Anschlagsäule entfernt (Feature „Anschlagsaeule_alt_weg“, 918 mm³). Damit ist auch die 2. Endschalter-Schraube frei zugänglich.
  - **Neuer Tilt-Anschlag „Tilt_Anschlag_Lagerblock“:** Auflage 37,5 × 10 mm auf dem massiven Lagerblock (x −17…20,5, z ≈ 124,5…134,5), Oberseite parallel zur Grundplatten-Unterseite bei −3,5°. Simulation: bei 0°, −3,0°, −3,4° frei; bei −3,6° liegt die Grundplatte auf der ganzen Breite auf; bei +20° und +22° frei. Keine Kollision mit anderen Teilen. Ein Körper, alle Features gesund.
- **Neues Teil „Gleitstuetze_Tiltmotor“ (neues Dokument, noch „Unbenannt“, von Jonathan zu speichern):** steht auf der Fussplatte der Basis (y −120), 54 mm hoch (Oberkante y −66), Fuss 44 × 40 × 4 mm, Säule 28 × 28 → 18 × 18 mm. Oben mittig Einsatzloch Ø4,2 × 5,5 mm (M3×5×4.2), darunter Ø3,4 bis 18 mm Tiefe. Gleitpunkt = Kopf einer **M3×16**, mit M3-Mutter gekontert; Sollage des Kopfes unter dem hinteren Lagerschild des Tilt-Motors bei (x −25,5 / z 202), Motorunterseite y −58,65. Geprüft für Pan −8°…+8°: Motor bleibt über dem Gleitpunkt, keine Kollision. Volumen 32 cm³.
  - Wirkung (gerechnet, reale Massen geschätzt): kein Zug mehr am Zapfen, Biegemoment am Zapfen ≈ 0,25 → ≈ 0,10 Nm. Die rechte Seite bleibt ohne Stütze.
  - Offener Punkt: Gleitreibung am grossen Radius (≈ 95 mm) belastet den direkt angetriebenen Pan-Motor (gerechnet ≈ 0,1 Nm bei µ 0,2). Wiederholgenauigkeit von Pan beim Elektroniktest prüfen; Abhilfe PTFE-Spray am Kontakt oder später eine Rolle (608) statt Schraubenkopf.
- **Spindel-Anschlag:** 2 M4-Stoppmuttern gekontert hinter dem Mutterblock (freies Spindelende ≈ 17 mm). Einstellen nach dem Endschalter-Klick, noch nicht montiert.

### 05.10.2026 – Druckfreigabe Pan_Platform2 v37
- Pan_Platform2 **v37** gespeichert, 1 Körper, keine fehlerhaften Features, Assembly Dartmaschine v35 verweist auf v37. Anschlag simuliert (Kontakt bei −3,5°). → **druckbereit**.
- Achtung: In Fusion sind noch alte Tabs v35/v36 offen – STL nur aus v37 exportieren (Kontrolle: Feature «Tilt_Anschlag_Lagerblock» in der Timeline, keine Säule beim Endschalter).
- Unverändert: Zapfenwand 1,4 mm (bleibt Schwachstelle → nie ohne Pan-Motor in die Basis, nie seitlich hebeln).
- Druckeinstellungen an Jonathan gegeben (Pan_Platform2 0,16 mm / 4 Wände / 40 % Gyroid / Baumstützen mit Blockern in Lagerbohrung und D-Bohrung; Tilt_Cradle2 und Tilt_Hebel 100 % Infill ohne Stützen). Bei Neudruck Platform: Cradle + Hebel mitdrucken.

### 05.10.2026 – Bambu Studio: Stützen-Blocker Pan_Platform2 (von Claude am PC gesetzt)
- STL in Bambu Studio ist v37 (Teilgrösse 72,5 × 64,15 × 82 mm, Volumen passt).
- **Fund:** Pan_Platform2 lag 4,0° um die X-Achse gekippt auf der Platte (Höhe 69,05 statt 64,15 mm, per CAD-Netz nachgerechnet). Korrigiert → liegt jetzt plan (82 × 72,5 × 64,15 mm).
- Zwei Supportblocker (Würfel) am Objekt Pan_Platform2: (1) Tilt-Lagerbohrung 15,5 × 40,5 × 15,5 mm, (2) D-Bohrung im Zapfen 5,4 × 5,4 × 17,5 mm. Lage von unten/seitlich optisch kontrolliert.
- Nicht gemacht: geslict, gespeichert (Projekt heisst noch «Unbenannt»). Gleitstütze und alle Prozesseinstellungen unverändert.

### 06.10.2026 – CAD: Gleitstuetze_Tiltmotor im Assembly eingebaut
- Gleitstuetze_Tiltmotor v1 als verknüpfte Komponente in «Dartmaschine» eingefügt (Einbaulage = Konstruktionslage, fixiert, dreht nicht mit Pan).
- Geprüft: Fuss steht bündig auf dem Boden der PanTilt_Base2 (y −120), keine Durchdringung mit anderen Teilen; Säulenkopf y −66, Tilt-Motor-Unterseite y −58,66 → 7,34 mm für Kopf der M3×16 + Kontermutter; Säulenmitte (x −25,5 / z 202) liegt unter dem Motor.
- Assembly noch nicht gespeichert (Jonathan: Strg+S).
- 06.10.: Komponente «M3x16_Stellschraube_Gleitstuetze» im Assembly ergänzt (M3×16 Zylinderkopf + M3-Kontermutter, Achse x −25,5 / z 202). Kopf oben y −58,66 = Motorunterseite (Kontakt), Schaft bis y −77,66 (Bohrung reicht bis −84), Mutter y −66…−63,6, 1,9 mm Luft zwischen Mutter und Kopf. Keine Durchdringung. Kopfmasse angenommen (Ø5,5 × 3 mm).

## 11.10.2026 – CAD: Federdorn gegen das Hochbiegen der Riegelfeder
- Platz über der Feder geprüft: Das Gestänge läuft nur 0,35 mm über der Oberkante der Innenwand (z 146,2 vs 145,85), der Bolzen fährt beim Auslösen bis über die halbe Federlänge zurück → ein Dach hätte nur ≈1,2 mm Dicke und ~7 mm Länge. Verworfen.
- Neu: Dokument **Federdorn_Riegelfeder** (v1, in Assembly-Koordinaten) und im Assembly eingefügt. Scheibe Ø6,1 × 1,5 mm sitzt in der Wandtasche Ø6,4 des Riegelhalters, Dorn Ø2,6 × 10 mm (Spitze angefast) läuft innen in der Feder (Feder innen ≈3,3) bis x 82; Achse = Achse der beiden Federtaschen (y 41 / z 141,73).
- Kein Kleben, kein Bohren: Die Feder drückt die Scheibe in die Tasche.
- Geprüft: keine Durchdringung im Ruhezustand; Bolzen kann bis 9,3 mm zurückfahren, ohne den Dorn zu berühren (Dornspitze taucht in die Ø5,6-Tasche des Bolzens). Feder wird um 1,5 mm (Scheibe) stärker vorgespannt: Länge zwischen den Auflagen 19,45 mm in Ruhe.
- Druck: Scheibe aufs Bett, Dorn senkrecht, 0,12 mm, 2–3 Stück gleichzeitig.
- Assembly noch nicht gespeichert (Jonathan: Strg+S).

## 12.10.2026 – Riegel: Gestänge neu (Senkung), Gelenk, Servohebel, Servowinkel ✔
- **Problem Gelenk:** Mit dem Gestänge v4 stiess **jeder Schraubenkopf** unter dem Gestänge (Bolzen-Seite) beim Auslösen an den Block über dem Riegelbolzen (CAD: Gestänge z 146,2–149,2, Block z 142,6–145,8 ab x 57,5 → nur ≈ 0,4 mm Luft). **Entwurfsfehler.** M3×16 war ausserdem zu lang (Abstand Gestänge-Aussenseite bis Riegelhalter-Platte gemessen 13,5 mm; Spitze der Servo-Schraube ≈ 2 mm neben dem Gelenk).
- **CAD Riegel_Gestaenge (Freigabe Jonathan „neu drucken“):** Gelenkloch Ø3,2; auf der Bolzen-Seite **Senkung Ø6,2 × 1,8 mm** für einen Linsenkopf (Features «Senkung_Linsenkopf_Werkzeug», «Senkung_Linsenkopf_6.2x1.8»). Eine erste Variante (Ø2,6 + Trichter) wurde verworfen und gelöscht. Ein Körper. Nicht von Claude gespeichert. Gedruckt mit der Senkung nach oben.
- **Gelenk montiert** (von der Bolzen-Seite): **Linsenkopf M3×12** (Kopf ≈ 2 mm, steht laut CAD ≈ 0,2 mm vor) – Gestänge – Servohebel – M3-Scheibe – **M3-Stoppmutter**; Schraube **bündig mit der Mutter abgesägt**. M3×8 war zu kurz bzw. der Kopf zu gross. Mutter so angezogen, dass das Gestänge leicht, aber ohne seitliches Spiel dreht. Falls der Kopf am Block streift: Senkung von Hand mit 6-mm-Bohrer vertiefen.
- **Zapfen:** Gestänge-Langloch (70–76,5 mm) auf dem Zapfen Ø6 des Riegelbolzens, **M4-Scheibe Ø9** darüber, **M3×8** selbstschneidend in das Ø2,6-Loch. Kein Gewinde im Bolzen nötig. Jonathan: Gestänge bewegt sich „total frei“.
- **Servohebel** mit der **Hornschraube** (kleine schwarze Maschinenschraube aus dem Servo-Beutel) auf der Welle befestigt. Messinghülsen und Gummitüllen nicht verwendet.
- **Drehrichtung:** Der Servo zieht den Riegelbolzen bei **höheren** Winkeln zurück (anders als im CAD angenommen). **Unter ≈ 90° drückt der Hebel gegen die Wand → nie unter 90 fahren.**
- **Servowinkel (Jonathan):** Haltebereich 110–120 gemessen → **SERVO_HALTEN = 114** (≈ 4° Reserve im Langloch); **SERVO_AUSLOESEN = 160** („zu 100 % sicher“).
- Bolzen greift laut CAD 4,5 mm in den Schlitten; der Federdorn wird erst bei ≈ 9,3 mm Bolzenweg berührt. 160° ergibt möglicherweise ≈ 10 mm → **offen:** bei `w 160` prüfen, dass der Servo **nicht brummt** (sonst z. B. 150).
- Sketch angepasst (nur diese zwei Werte), siehe `claude/Elektronik_Testprotokoll.md` und `claude/Uebergabe_Elektronik_2026-10-12.md`. Stoppmutter am Gelenk nach den ersten Schüssen kontrollieren.

## 12.10.2026 – Servohebel rutscht auf der Welle; Gewindestift gesichert
- Gedruckter Servohebel_Riegel dreht trotz Hornschraube leicht durch → Servowinkel verschieben sich. CAD: Loch **rund Ø5,9 × 3,3 mm** (Servo-Welle nur als Zylinder modelliert), keine Verzahnung → hält nur über Reibung; gebraucht ≈ 0,3–0,4 Nm beim Auslösen unter Federlast (gerechnet). Konstruktionsfehler.
- Vorschlag A: Kunststoff-Hebel aus dem Servo-Beutel (25 Zähne), einen Arm absägen, Loch bei 14,0 mm auf Ø3,2; vorher Höhe auf der Welle (CAD-Platz 6,4 mm), Lochabstände und Armdicke messen → CAD-Prüfung. Vorschlag B: gedruckten Hebel mit 2K-Epoxid auf die Welle kleben. Entscheid offen.
- **Gewindestift M3×5 der Tilt-Kupplung mit Schraubensicherung gesichert (Jonathan) → Pflicht-Erinnerung 2 erledigt.**

## 12.10.2026, 22:11 Uhr – CAD: Servohebel_Riegel mit 25er-Verzahnung (Freigabe Jonathan), NICHT gespeichert
- Dokument Servohebel_Riegel (v7) mit Erlaubnis von Jonathan geöffnet. Neue Features am Ende der Zeitleiste: «Keilwelle_25Z_fuellen(_Werkzeug)» (runde Bohrung Ø5,9 aufgefüllt), «Ebene_Keilwelle_25Z», «Keilwelle_25Z_Profil», «Keilwelle_25Z» (Schnitt), «Keilwelle_25Z_Fase(_Werkzeug)».
- Ergebnis: Innenverzahnung 25 Zähne, Zahnlücken Ø5,9 (= bisher beste Passung laut Testplättchen v2), Zahnspitzen Ø5,3, Tiefe wie bisher z 152,2–155,5 (3,3 mm); Einführfase 45° (oben Ø6,3). Hornschraubenloch Ø3,4 und Senkung unverändert. 1 Körper, alle Features gesund, Volumen 796,4 → 804,2 mm³.
- Im Assembly schneidet der Hebel jetzt die Servo-Welle (dort nur als glatter Zylinder Ø5,9 modelliert) → erwartet, kein Fehler.
- Druck: flach, Zahnloch oben, ohne Stützen, 0,12 mm, 4 Wände, 100 %; 3 Stück mit X-Y-Lochkompensation 0 / +0,05 / +0,10 mm, den passenden auswählen.
- Empfehlung: Kit-Hebel (gespritzt, echte Zähne) als Dauerlösung, sofern Höhe/Loch passen; der gedruckte 25-Zahn-Hebel für die ersten Schüsse, Filzstift-Strich kontrollieren.
- Jonathan muss Servohebel_Riegel mit Strg+S speichern und das Assembly aktualisieren.

## 13.10.2026 – Erste Schüsse, Aufstellung, Pan-Plattform lose (aus dem Repo `main`, Commit ffc2299)
- Riegel: gedruckter Servohebel mit 25 Zähnen (X-Y-Lochkompensation +0,10 mm passt), Riegelfeder durch Kugelschreiber-Feder ersetzt, Servo halten 125 / auslösen 150. Ein Arm eines Kit-Hebels wurde als Reserve abgesägt.
- Schuss 1 (Basis 1473 mm) ≈ 60 cm zu hoch. Zeitlupe: Rohr kippt beim Abschuss ≈ 6° nach oben (Rückstoss greift über der Tilt-Achse an, Spiel/Elastizität Mutterblock–Langloch–Hebel), Schwingung ≈ 8/s.
- Danach: **Basis auf 823 mm** (Leiter, Basis festgeklemmt), **90 g Gewicht vorne**; Schuss 2 traf Einfach 20, 77 mm über dem Bull.
- **Pan-Plattform sitzt lose auf der Pan-Motorwelle** (D-Bohrung nur in der Nabe, keine Madenschraube): Pan 6,3–12,8° verstellt, Treffer nur x +32…+84 mm. Nächster Mechanik-Schritt: Plattform fest mit der Welle verbinden (früherer Entscheid «Gewindestift abgelehnt» ist damit hinfällig).
- Gesamtstand und Quellen: `claude/Projektstand_2026-10-13.md`.

## 14.11.2026 – Analyse Wellenflansch, Entscheid Weg C
- Jonathan hat einen Wellenflansch 5 mm gekauft (starre Flanschkupplung, 2 Madenschrauben M3, 4 Löcher Ø3). Masse von Jonathan gemessen, alle Varianten (A ohne Flansch, B Flansch in Buchse, C Flansch auf dem 608) und CAD-Assembly `Dartmaschine_Alternative_Flansch`: siehe `claude/Pan_Flansch_Analyse_2026-11-14.md`.
- Empfehlung und Bauanleitung (15 Schritte): **Weg C** – Flansch mit der Nabe nach unten auf einer gedruckten Hülse im 608, Plattform an den Flansch geschraubt, Plattform 11,62 mm höher.

## 15.11.2026 – Einbau Weg C (läuft)
- Jonathan baut Weg C ein. Stand 15.11.: bei Schritt 3 der Bilderanleitung (Flansch ausrichten); Hülse ist gedruckt, Zapfen weggebohrt. Ablauf:
  - Zapfen und Bund der Pan_Platform2 weggebohrt (Bohrer Ø10–12), Fläche flach.
  - Flansch als Bohrschablone, zum Zentrieren **Bohrer Ø4** durch die Flanschbohrung in die D-Bohrung (Korrektur 15.11.: ein runder 5-mm-Stift passt nicht in die D-Bohrung, Fläche 4,2 mm; ≈ 1 mm Mittigkeit reicht, die Schürze reicht nach dem Anheben nicht mehr um den Turm). 2 Löcher längs der Rippe: Ø3 vorgebohrt, Ø4,2 × 7 mm aufgebohrt, 2× Einsatz M3×5×4.2 bündig eingeschmolzen.
  - Flansch mit 2× M3×8 von unten angeschraubt, Nabe zeigt von der Plattform weg.
  - Gedruckte Hülse (innen Ø5,2, aussen Ø8,0 × 6,5, Bund Ø11,5 × 0,6) ins 608, Bund oben.
  - Plattform aufgesetzt, Nabe steht auf dem Bund; Madenschraube auf der Abflachung zuerst, dann die zweite, mit Schraubensicherung.
  - Gleitstütze Tilt-Motor: M3×16 durch M3×25 + Kontermutter ersetzt.
- Folge: ganze Plattform-Gruppe 11,62 mm höher → `bull_height_above_launch_m` 0,641 → **0,629**.
- **Korrektur zur Anleitung vom 14.11.:** Kontrollstrich nicht über Welle und Flansch (nach dem Einbau nicht sichtbar), sondern über Plattform und Basis nach `home`; dann Pan mehrmals hin und her und zurück an dieselbe Stelle → Striche müssen übereinander stehen. (Der Pan-Endschalter wird von der Plattform betätigt; nach `home` steht die Plattform deshalb immer gleich, auch wenn sie auf der Welle gerutscht wäre. Erst das Hin- und Herfahren ohne neues `home` zeigt ein Rutschen.)
- **Noch nicht bestätigt (nachfragen):** Strich-Test bestanden? Wert in `steuerung.yaml` geändert? Pan-Mitte neu gemessen, neu kalibriert, Streuungstest? In die Basis integrierte Gleitstütze (11,8 mm Luft) angepasst oder weggelassen?
- Dokumentation: Bilderanleitung im IKEA-Stil, 8 A4-Seiten (Design-Artefakt «Bauanleitung Pan-Flansch»); Bilder aus dem Fusion-Dokument `Anleitung_Pan_Flansch_Bilder` (Szenen S00–S11, Ordner «Matur»).
- CAD: `Dartmaschine_Alternative_Flansch` (v5) entspricht dem gebauten Stand; Original `Dartmaschine` v45 unverändert.

## 15.11.2026 abends – Plattform lose, hängt nach vorne → Gleitbahn unter dem Tilt-Motor
- Referenzfahrt lief falsch. Ursache sehr wahrscheinlich mechanisch: Madenschrauben ohne Schraubensicherung, die Plattform liess sich von der Welle abheben. Jonathan hat sie neu angezogen; Schraubensicherung (mittelfest) empfohlen. Der Software-Commit `545b78a` (Aufstellung getrennt, Startabfrage) ändert weder den Sketch noch die Achswerte; nur der Start-Tilt fürs Bull ist ≈ 11,9° statt 11,0°.
- Plattform hängt nach vorne, obwohl der Kopf der M3×25 der Gleitstütze den Motor berührt. Befund: Die runde Stütze in der Basis hat seit Weg C ca. 11,8 mm Luft (in der Bauanleitung vergessen). Der Schraubenkopf liegt laut CAD-Rechnung bei Pan 12° nur knapp unter der rechten Motorkante und läuft ab ca. 15° darüber hinaus.
- Ideen bewertet (Gleitkappe auf Stütze 1, Gleitplatte, Schraubenkopf, 608-Rolle, Kugelrolle, 2 Rollen, Gegengewicht). Jonathan will eine feste Gleitfläche, eventuell mit Öl.
- Gemessen (Jonathan, korrigiert): Oberseite Bodenplatte der Basis bis Unterseite Tilt-Motor überall **78 mm**. CAD: 73,0 mm → 5 mm Unterschied. Verdacht: Flanschnabe sitzt nicht auf dem Bund der Hülse (Plattform zu hoch festgeschraubt, Madenschrauben greifen dann nur die letzten 1–2 mm der Welle). Prüfen vor dem Druck. Sitzt die Nabe auf: STL 77,5 mm; war sie zu hoch und ist jetzt korrigiert: neu messen, dann STL 72,5 mm.
- CAD: neue Komponente «Gleitbahn_TiltMotor» im Assembly `Dartmaschine_Alternative_Flansch`: Block x −62…−6, z 177…217, y −120…−47,5 (72,5 mm hoch, 0,5 mm unter dem Motor), oben 4 Ölrillen 1,2 × 0,6 mm, Fase 1 mm. Alte Gleitstütze, Stellschraube und Platzhalter dort ausgeblendet. Pan-Drehung −18…+10° im CAD geprüft: keine Kollision. Der Block der Plattform hinter dem Motor hängt 3,4 mm tiefer als der Motor → Gleitbahn nur unter dem Motor (z ≥ 177). Assembly nicht gespeichert.
- STL: `C:\Users\…\Downloads\Gleitbahn_TiltMotor_72.5mm.stl` und `…_77.5mm.stl` (Fusion-Koordinaten → in Bambu Studio auf die Bodenfläche legen). Druck: stehend, 0,2 mm, 4 Wände, 5 obere Schichten, 15–20 % Gyroid, ohne Stützen, «Glätten» oben. Einbau: alte Gleitstütze raus, mit Papier unterlegen bis der Motor überall leicht aufliegt, dann festkleben; Nähmaschinenöl, Silikonfett oder PTFE-Spray. Danach Strich-Test und auf Schrittverluste achten.
- Nachtrag Jonathan: Die 78 mm waren mit der alten Gleitstütze gemessen (Schraube drückte den Motor hoch). Ohne Stütze hängt der Motor auf unter 75 mm durch, gerade wäre er nach Schätzung bei ca. 76 mm. → STL `Gleitbahn_TiltMotor_75mm.stl` (75,0 mm, bewusst etwas tief), mit Papier/Karton unterlegen, bis die Plattform gerade steht (Handy-Wasserwaage: gleicher Wert auf der Basis und oben auf dem Tilt-Motor). Die STL 72,5 und 77,5 mm sind überholt.

## 26./27.11.2026 – Vordere Flanschschraube nachgezogen (gedruckter Flach-Inbus)
- Madenschrauben mit Schraubensicherung eingeklebt. Danach: Die vordere der zwei Flanschschrauben (unter der Plattform, von unten in die Rippe) war nicht ganz angezogen. Unter dem Kopf nur ca. 7,6 mm Platz bis zum Turm (CAD) → kein normaler Inbus passt.
- Plattform lässt sich nicht mehr abnehmen: Eine Madenschraube am Flansch sitzt fest und lässt sich nicht herausdrehen (Jonathan).
- Die Flanschschraube braucht einen **2,0-mm-Inbus** (gemessen; nicht 2,5 wie bei M3 DIN 912 → vermutlich Kopf mit kleinerem Sechskant).
- Lösung: gedruckter **Flach-Inbus** (Blatt 3 mm, Sechskant 3,5 mm hoch, Griff 70 mm, Kerben am Griff = Grösse), PETG, 0,12 mm, 100 % Füllung, Präzise Wand, Aussenwand 35 mm/s. Gedruckt aber zu schwach/zu ungenau: 2,40/2,45/2,50 mm und 1,85/1,90/1,95 mm. **Geklappt hat Nr. 2 aus `C:\Users\…\Downloads\Flach_Inbus_2.0mm_groesser.stl` (2 Kerben = 2,05 mm konstruiert).** Anwendung: flach unter den Kopf schieben, mit Karton anheben, sanft drehen.
- Hinweis: Ein gedruckter 2-mm-Sechskant hält nur sehr wenig Drehmoment (gerechnet ≈ 0,04 Nm). Muss die Schraube stärker angezogen werden: 2-mm-Stahl-Inbus kürzen (Kerbe feilen, kurzes Ende bei ca. 3,5 mm abbrechen) oder den Flansch mit 2K-Epoxid an der Rippe festkleben.

## 27.11.2026 – Erkenntnis Jonathan: PLA+ kommt bei den starken Schüssen an seine Grenzen
- Jonathan (wörtlich): «Das ging sehr lang und man merkt halt, dass die Stabilität von dem PLA+ nachlässt bei den sehr starken Schüssen und Kräften.»
- Zusammenhang (aus diesem Protokoll): Führung riss beim ersten Probeschuss an der Teilung auseinander (01.10.); gedruckter Servohebel drehte auf der Servo-Welle durch (12.10.); Pan-Plattform verdrehte sich auf der Motorwelle, Treffer bis ≈ 8 cm seitlich daneben (13.10.); Madenschrauben des neuen Flanschs lösten sich ohne Sicherung (15.11.); vordere Flanschschraube nur noch mit gedrucktem Flach-Inbus nachziehbar (27.11.). Pro Schuss schlägt der Schlitten mit ≈ 4,4 J in die Puffer, die gespannte Feder drückt mit ≈ 73 N (beides gerechnet).
- Folgerung für die Arbeit: Wo Kraft übertragen wird (Welle, Schrauben, Klemmungen), braucht es Metallteile und Schraubensicherung statt nur gedruckter Passungen. Für Text (Diskussion) vorgesehen.
- Stand 27.11.: Madenschrauben eingeklebt, vordere Flanschschraube angezogen. Nächste Schritte: Aushärten abwarten, Gleitbahn (falls noch nicht eingebaut), Endschalter-/Referenzfahrt-Check, Strich-Test, Pan-Mitte neu messen, Abstand/Tilt waagrecht/Geschwindigkeit messen, neu kalibrieren, Streuungstest, Korrektur- und Felder-Versuche, Fotos.

## 28.11.2026 – Gewicht vorne
- Jonathan: Das Gewicht vorne war **90 g** (Schokolade). Inzwischen ist **kein Gewicht mehr** montiert.
- Zusammenfassung des Stands für die Arbeit: `claude/Projektstand_2026-11-28.md`.

## 30.11.2026 – Riegelhalter neu, Servo neu montiert
- Riegelhalter war beim Probeschuss 1 (29.11.) gebrochen, neu gedruckt. Servo neu montiert.
- Servowinkel mit `w` in der Konsole neu gesucht (Grenze dafür vorübergehend aufgehoben): **halten 35°, auslösen 65°** (vorher 125° / 150°). Zum Auslösen weiterhin nach oben.
- Im Repo geändert (Commit `c5a760a`): Sketch `SERVO_HALTEN` 35 / `SERVO_AUSLOESEN` 65, Konsole erlaubt `w` 30–180°. Wand nach dem Neumontieren nicht gemessen. Sketch muss hochgeladen werden.

## 30.11.2026 – Halterung der Basis und Pan-Plattform ausgerissen
- Mit dem neuen Riegelhalter weiter geschossen. Bei einem Schuss riss die Halterung der Basis aus der Grundplatte.
- Nach einer Notreparatur riss beim nächsten Schuss die Pan-Plattform heraus; unten blieben nur der Flansch und die Muttern übrig.
- Jonathan: Der Querbalken der Pan-Plattform war zu dünn, über ihn lief die ganze Kraft.
