# Elektronik – Testprotokoll Dartmaschine

Laufendes Protokoll: Datum, was gemacht wurde, gemessene Werte, Probleme und Lösungen. Neueste Einträge unten anhängen. Wichtige Änderungen werden zusätzlich ins Kontextdokument `claude/Kontext_Elektronik_Aufbau.md` übernommen. Mechanik-Stand: siehe `claude/Uebergabebericht_Mechanik_2026-10-03.md` (gilt vor den Kontextdokumenten).

---

## Übersicht der festgelegten Werte (wird laufend ergänzt)
| Grösse | Pan (X) | Tilt (Y) | Bemerkung |
|---|---|---|---|
| Treiber | MKS TMC2209 V2.0, eingesteckt 04.10. | MKS TMC2209 V2.0, eingesteckt 04.10. | 3. Stück = Reserve |
| Mikroschritt (Jumper) | 1/8 (keine Jumper) | 1/8 (keine Jumper) | M2 nie stecken |
| Vref [V] | **1,237** (Werkseinstellung, 06.10.) | **1,286** (Werkseinstellung, 06.10.) | nicht verstellt; Obergrenze für diesen Motor ≈ 1,7 V |
| Motorstrom I_rms [A] | ≈ 0,87 | ≈ 0,91 | = 0,707 × Vref (R_sense 0,11 Ω, «R110»); Motor-Nennstrom 1,7 A/Phase |
| Spulenwiderstand [Ω] | nicht gemessen | nicht gemessen | Soll ≈ 1,5 Ω + Kabel; Messung übersprungen (siehe 30.09.) |
| Richtung umkehren? | – | – | negativ = Richtung Endschalter |
| Endschalter-Eingang | X− → D9, mit echtem Schalter geprüft ✔ (07.10.) | Y− → D10, mit echtem Schalter geprüft ✔ (07.10.) | Kabel: schwarz an COM, rot an NO, NC frei |
| Endschalter-Punkt | – | – | Tilt Soll ≈ −2,2° |
| Servo halten / auslösen [°] | – | – | Start 90 / 63 |
| UBEC-Ausgang gemessen [V] | – | – | Soll 6,0 V |
| Netzteil-Ausgang gemessen [V] | 12,09 (an der Schraubklemme des Shields, 06.10.) | – | Rot = Plus, Schwarz = Minus (am Adapter gemessen) |

## Software-Stand
| Was | Version / Wert |
|---|---|
| Rechner | PC mit Windows 11 (Laptop später gleich einrichten) |
| Arduino IDE | 2.3.10 |
| Board-Paket | Arduino UNO R4 Boards 1.6.0 |
| Bibliothek | AccelStepper 1.64.0 (Mike McCauley) |
| Port am PC | COM3 |
| Sketch auf dem Arduino | `Dartmaschine_Test` (Stand 27.09.2026), hochgeladen 04.10.2026; gespeichert unter Dokumente › Arduino › Dartmaschine_Test |
| Serieller Monitor | „New Line“, 115200 Baud (die Baud-Zahl ist beim R4 Minima ohne Wirkung, da USB direkt) |

## ⚠️ Pflicht-Erinnerung
Bevor der **Tilt-Motor** zum ersten Mal elektrisch dreht: **Gewindestift M3×5 der Kupplung** mit mittelfester Schraubensicherung sichern und aushärten lassen. Stand 03.10.2026: Sekundenkleber ist **nur an der Spindel**, der Gewindestift ist ungesichert, Schraubensicherung noch nicht vorhanden. Jonathan will, dass diese Erinnerung bestehen bleibt.

---

## 30.09.2026 – Inventur

### Vorhanden (bestätigt)
| Teil | Genaue Bezeichnung | Bemerkung |
|---|---|---|
| Arduino | UNO R4 Minima | sitzt auf einer durchsichtigen Kunststoff-Grundplatte |
| Shield | CNC Shield V3 (Aufdruck „VER 3.00“) aus Kit **Joy-IT ARD-CNC-Kit1** | Kit enthält zusätzlich 4× A4988 → nicht verwendet, Reserve |
| Motortreiber | **3× MKS TMC2209 V2.0** (Hersteller Shenzhen Yiqi 3D, laut Verpackung „2,5 A UART ultra silent“) | ausgepackt 03.10., 3 blaue Kühlkörper dabei |
| Schrittmotoren | 2× **ACT 17HS4417P1-X4** | 1,7 A, 1,5 Ω, 2,8 mH, 40 Ncm; Kabel ~1 m, Ende 4-polige Dupont-Buchse, Adern schwarz/grün/rot/blau |
| Netzteil | **Mean Well GST60A12-P1J** | geschlossenes Tischnetzteil, 12 V / 5,0 A / 60 W, Eingang 100–240 V, Hohlstecker (5,5 × 2,1 mm, Mitte = Plus laut Symbol); Netzkabel vorhanden |
| Servo-Versorgung | **Henge UBEC 8 A, max 12 A** | Eingang 7–25,5 V; Ausgang 5,0 / 6,0 / 7,4 V per Steckbrücke → 6,0 V; 7,4 V verboten |
| Servo | DS3218 (DSSERVO, 20 kg, 4,8–6,8 V) | inkl. Beutel mit Schrauben/Tüllen und 4 Hörnern |
| Endschalter | 2× KW11-3Z mit Rolle | Lötfahnen C/NO/NC |
| USB-C-Kabel | vorhanden, datenfähig (Upload funktioniert) | |
| Multimeter | vorhanden | |
| Kleiner Kunststoff-/Keramikschraubenzieher | vorhanden (bestätigt 03.10.) | für Vref |
| Lötzinn | vorhanden (bestätigt 03.10.) | |
| Isolierband | Elektriker-Isolierband, weiss, vermutlich PVC | |
| Rechner | PC und Laptop, beide Windows 11 | |

### Kleinmaterial (bestellt 01.10.2026)
Stand 06.10.2026: am 03./04.10. **teilweise erhalten**, Rest sollte am Montag, 05.10.2026 abgeholt werden. Was jetzt wirklich da ist, ist **noch nicht einzeln bestätigt**.
- Dupont-Kabel-Set (Buchse–Buchse, Stecker–Buchse, Stecker–Stecker)
- 2× Hohlbuchse 5,5 × 2,1 mm auf Schraubklemme (1 + 1 Reserve)
- Hebelklemmen Wago 221 (3-fach)
- Litzenkabel zweiadrig 0,5 mm², einige Meter
- Abisolierzange, Seitenschneider (soweit nicht vorhanden)
- Schrumpfschlauch PE/Polyolefin 2:1 ohne Kleber, Kabelbinder
- 2× Servo-Verlängerung 30–50 cm (1 + 1 Reserve, erst für den Einbau)
- Mechanik: M3×8, M3-Stoppmuttern; zusätzlich nötig: mittelfeste Schraubensicherung

### Erkenntnisse
- Das Netzteil ist geschlossen und hat ein eigenes Netzkabel → **kein Arbeiten an 230 V nötig**. Der Sicherheitspunkt „230 V nicht an offene Klemmen“ ist damit gelöst.
- Das 12-V-Kabel endet in einem Hohlstecker → Adapter auf Schraubklemme nötig (Stecker **nicht** abschneiden).
- Der UBEC ist kein Turnigy, sondern ein Henge; wichtigste Gefahr: Einstellung 7,4 V würde den Servo überlasten.
- Leistungsreserve des Netzteils (60 W) reicht deutlich.

---

## 30.09.2026 – Software eingerichtet, erster Upload (Blink-Test) ✔
- Arduino IDE 2.3.10 auf dem PC (Windows 11) installiert.
- Board-Paket „Arduino UNO R4 Boards“ 1.6.0 installiert.
- Arduino per USB-C angeschlossen: LED „ON“ leuchtet, Board erkannt als **Arduino UNO R4 Minima an COM3**.
- Beobachtung: LED „L“ blinkte schon **vor** dem ersten Upload (ab Werk vorinstalliertes Programm). Deshalb Blink-Beispiel mit **150 ms** statt 1000 ms hochgeladen, damit der eigene Upload eindeutig erkennbar ist.
- Upload ohne Fehler (39 008 Bytes, Meldung „Done!“). **Bestätigt: LED „L“ blinkt schnell.** → Kette PC – USB – Arduino funktioniert.
- Bibliothek **AccelStepper 1.64.0** installiert (nötig für den Testsketch).
- Hinweis: Die IDE muss auf dem Laptop später separat installiert werden (inkl. Board-Paket und AccelStepper); Sketch-Dateien am besten in einem Cloud-Ordner ablegen.

## 30.09.2026 – Wicklungsmessung Motoren: übersprungen
- Widerstandsmessung im Dupont-Stecker praktisch kaum machbar (Messspitzen treffen die Kontakte schlecht).
- Entscheid: Messung auslassen. Begründung: Falsch zugeordnete Wicklungen beschädigen nichts, der Motor würde nur brummen/zittern. Kontrolle erfolgt stattdessen über den ersten Motortest (dreht ruhig in beide Richtungen = Belegung korrekt; sonst Strom aus, zwei mittlere Adern tauschen).
- Ersatzkontrolle: Foto der Aderreihenfolge im Stecker, Vergleich mit Datenblatt (schwarz–grün = Wicklung A, rot–blau = Wicklung B). → **weiterhin ausstehend**.

## 01.10.2026 – Kleinmaterial bestellt
- Bestellt (zusammen mit Mechanik-Nachbestellung M3×8 und M3-Stoppmuttern): Dupont-Set, 2× DC-Hohlbuchse 5,5×2,1 auf Schraubklemme, Wago 221-413, Litze 2×0,5 mm², Schrumpfschlauch PE 2:1 ohne Kleber, Kabelbinder, 2× Servo-Verlängerung 30–50 cm; Werkzeug/Zubehör soweit nicht vorhanden.
- Beim Auspacken Stückzahlen prüfen; Hohlbuchse muss eine **Buchse** (female) sein.

## 03.10.2026, 17:10 Uhr – Stand übernommen, Treiber und Shield geprüft (stromlos)
**Stand aus dem Übergabebericht Mechanik (03.10., 16:17 Uhr):** Tilt-Motor in Pan_Platform2 eingebaut (Kupplung, verklebte Spindel, Mutterblock, Hebel, Cradle), Tilt-Endschalter fehlt noch; Pan-Motor liegt frei; Pan-Endschalter an der Basis montiert, Kabel noch nicht angelötet; Servo im Riegelhalter, Servohebel nicht montiert. Epoxid an Führung und Tilt-Hebel härtet noch aus → Tilt-Achse bis mindestens 04.10. nicht bewegen. Seit dem 01.10. wurde an der Elektronik nichts verändert.

**Geplante Reihenfolge:** (1) Treiber prüfen, Shield stromlos bestücken → (2) 12 V ans Shield, Vref, UBEC 6,0 V → (3) Endschalter löten und testen, Tilt-Endschalter einkleben → (4) erster Motortest mit freiem Pan-Motor → (5) Servo auf 90°, Servohebel aufsetzen → (6) zuletzt Tilt-Motor in kleinen Schritten.

**Befund aus den Fotos (4 Stück):**
- **TMC2209:** 3 Treiber, Aufdruck „TMC2209 V2.0 MKS“, dazu 3 blaue Kühlkörper. Beschriftung auf der Seite mit dem Potentiometer (= Oberseite, Stifte zeigen nach unten):
  - Reihe 1: (VM, unbeschriftet, beim Poti) – GND – 2B – 2A – 1A – 1B – VDD – GND
  - Reihe 2: EN – MS1 – MS2 – UART – (UART/R8) – NC – STEP – DIR
  - In der Mitte der Oberseite: Feld mit Durchkontaktierungen (Wärmeableitung) → dort kommt der Kühlkörper hin.
  - Runder Lötpunkt neben dem Poti: vermutlich Vref-Messpunkt (zu bestätigen).
- **CNC Shield „VER 3.00“:** Steckplätze X, Y, Z (gelb) und A (rot); bei jedem Steckplatz ist die Ecke „EN“ oben links aufgedruckt. Jumperfelder M0/M1/M2 unter jedem Steckplatz: **keine Jumper gesteckt** (= 1/8 Mikroschritt beim TMC2209). 4-polige Motor-Stiftleiste rechts neben jedem Steckplatz. Blaue Schraubklemme „12–36 V“: **links −, rechts +**. Endschalter-Leiste rechts (Z+ … X−, darunter SpnEn, SpnDir, CoolEn, Abort, Hold, Resume, E-STOP), je eine weisse und eine schwarze Stiftreihe.
- **Kit:** 4× A4988 (schwarz, auf Schaumstoff), Beutel mit silbernen Kühlkörpern und Jumpern → bleiben Reserve, getrennt von den TMC2209 aufbewahren.

**Festgelegt:**
- Einsteckrichtung: Poti-Ende des Treibers zeigt zur Shield-Kante mit dem Reset-Taster, EN-Stift des Treibers auf die mit „EN“ markierte Ecke.
- Jumper: M0/M1 leer lassen (1/8). **M2 nie stecken** – an dieser Position liegt beim TMC2209 der UART-Stift.
- Kühlkörper: blaue verwenden, mittig auf die Oberseite; dürfen weder Stiftlötstellen noch Poti berühren (Kurzschlussgefahr).

## 04.10.2026, 11:38 Uhr – Shield aufgesteckt, beide Treiber eingesetzt (stromlos) ✔
- **Shield auf dem Arduino:** sitzt richtig. Leer bleiben wie erwartet SCL, SDA, IOREF und die unbeschriftete Buchse daneben (alle auf der USB-Seite) sowie der SPI-Block. Das CNC Shield V3 hat die ältere, kürzere UNO-Stiftanordnung.
- **Treiber-Unterseite (Foto):** Chip „TMC2209-LA“, zwei Messwiderstände **„R110“ = 0,11 Ω** → Umrechnung bestätigt: **I_rms ≈ 0,71 × Vref**.
- **Problem – zwei freie Zusatzstifte:** Jeder Treiber hat neben dem EN-Stift zwei zusätzliche, nach unten zeigende Stifte (vermutlich DIAG und INDEX), für die das Shield keinen Steckplatz hat. Sie hängen genau über den blanken Drahtbeinen des liegenden Kondensators (C1 bzw. C2, dort liegen später 12 V und GND); seitlicher Abstand nur etwa 1 mm, Höhe über der Platine rechnerisch 2–3 mm → Kurzschlussgefahr.
- **Lösung:** Beide Zusatzstifte je Treiber mit zwei Lagen Elektriker-Isolierband (weiss, PVC) umwickelt, Spitzen überdeckt; EN-Stift blank gelassen. Seitenfoto Steckplatz X: kein blankes Metall an den Zusatzstiften sichtbar, Treiber sitzt waagrecht auf beiden Leisten.
- **Treiber X (Pan) und Y (Tilt) eingesteckt**, beide gleich gedreht: Poti zur Reset-Taster-Kante, Reihe EN…DIR aussen/links, Reihe GND–2B–2A–1A–1B–VDD–GND neben der jeweiligen 4er-Motorstiftleiste. Per Foto von oben geprüft. Jumperfelder M0/M1/M2 leer.
- Dritter Treiber bleibt als Reserve im Schaumstoff. Kühlkörper noch nicht aufgeklebt (erst nach Vref).
- **Merken für später:** Falls ein Treiber je getauscht wird, die zwei Zusatzstifte zuerst isolieren. Beim Bandwickel darauf achten, dass er nicht mit der Zeit von einer Stiftspitze durchstochen wird (Sichtkontrolle bei jedem Umbau).

## 04.10.2026, 13:29 Uhr – Testsketch hochgeladen, Befehlsverbindung geprüft (nur USB) ✔
- **Entscheid:** Die Messung direkt am Hohlstecker des Netzteils entfällt (Markengerät, Typenschild eindeutig, Messung im Steckerloch fummelig). **Pflicht bleibt** die Messung an den zwei Schrauben des Hohlbuchsen-Adapters, bevor ein Kabel zum Shield geht: Sie zeigt 12 V und die Polung des Adapters. Vertauschte Polung würde beide Treiber zerstören.
- Sketch `Dartmaschine_Test` (unverändert aus dem Kontextdokument) in die IDE eingefügt, unter Dokumente › Arduino › Dartmaschine_Test gespeichert und hochgeladen: **55 864 Bytes, „Done!“, keine Fehler**. Shield und beide Treiber waren aufgesteckt, kein Netzteil, keine Motoren.
- Serieller Monitor, Befehl `s` → Antwort: `Pan-Schalter: frei | Tilt-Schalter: frei`, beide Positionen 0.00 Grad. → Sketch läuft auf dem R4 Minima, Befehle kommen an.
- Beobachtung: Der Monitor antwortete auch bei versehentlich eingestellten 74880 Baud korrekt → Baud-Zahl ist beim R4 Minima ohne Wirkung. Auf 115200 gestellt.
- **Einschränkung:** Damit ist nur belegt, dass der Sketch mit AccelStepper übersetzt wird und startet. Ob die Motoren sauber laufen, zeigt erst der Motortest.

## 04.–06.10.2026 – Endschalter-Eingänge mit Jumper geprüft (nur USB) ✔
- Eingetragen am 06.10.2026, 10:18 Uhr. Test von Jonathan durchgeführt und als «hat geklappt» gemeldet (Einzelzeilen aus dem Monitor nicht übermittelt).
- Vorgehen: Jumper aus dem Kit auf das Stiftpaar **X−** der Leiste „END STOPS“ → `s` → Pan-Schalter GEDRUECKT. Jumper auf **Y−** → Tilt-Schalter GEDRUECKT. Ohne Jumper → beide frei.
- Ergebnis: X− führt zum Pan-Eingang (D9), Y− zum Tilt-Eingang (D10); der Sketch erkennt gedrückt/frei richtig. Bei späteren Problemen mit den echten Schaltern liegt der Fehler damit im Kabel oder in der Lötstelle.
- **Achtung:** Jumper nie auf das Paar **„Abort“** stecken. Dort gibt der Sketch das Servo-Signal aus (A0); ein Jumper würde den Ausgang gegen Masse kurzschliessen.
- Üblich bei diesem Shield: X+ und X− (bzw. Y+ und Y−) hängen am selben Eingang. Am Exemplar nicht ausdrücklich bestätigt.

## 06.10.2026, 13:29 Uhr – Kleinmaterial geprüft, 12 V am Shield, erstes Einschalten ✔
- **Kleinmaterial vorhanden (Foto):** Litze Electraline 2 × 0,5 mm² rot/schwarz 10 m; Elegoo Jumper Wires (Dupont, Sorten noch nicht geprüft); Schrumpfschlauch-Sortiment; Servo-Verlängerungen (Beutel «vuniversum»); Wago-Klemmen **nur 2 Stück** (1× 3-fach, 1× 2-fach); M3-Stoppmuttern (50 Stück); M3-Schraubensortiment 469 Stück; 6 Klemmzwingen.
- **Noch nicht bestätigt:** Abisolierzange, Seitenschneider, Kabelbinder, mittelfeste Schraubensicherung.
- **Hohlbuchsen-Adapter:** andere Bauform als bestellt – Einbaubuchse aus Metall mit Gewinde, Mutter, Scheibe und Gummikappe, hinten zwei angelötete Kabel (rot/schwarz, ca. 10 cm, Enden verzinnt). Der Netzteil-Stecker passt. Die Einbauform eignet sich später für die Elektronik-Halterung.
- **Polung gemessen:** rote Messspitze am roten Kabel, schwarze am schwarzen → positiver Wert (von Jonathan nach Rückfrage bestätigt) → **Rot = Plus, Schwarz = Minus**. Erster Messwert direkt an den blanken Kabelenden: 11,5 V (vermutlich Kontakt der Messspitzen; siehe nächster Punkt).
- **Angeschlossen:** Rot an «+» (rechts), Schwarz an «−» (links) der blauen Schraubklemme «12–36 V». Arduino per USB am PC. Keine Motoren, kein Servo, kein UBEC.
- **Erstes Einschalten:** kein Geruch. Spannung an den Schraubenköpfen der Klemme: **12,09 V**. Die Lampe am Netzteil leuchtet **blau** (nicht grün, wie zuvor angenommen).
- Hinweis zum Aufbau: Der runde Anschluss am Arduino bleibt leer. Motorstrom kommt nur über die blaue Klemme, der Arduino wird über USB versorgt.

## 06.10.2026, 13:34 Uhr – Vref gemessen ✔
- Treiber nach dem ersten Einschalten: **kälter als die Hand** (kein Motor angeschlossen).
- Vref gemessen bei 12 V und USB, schwarze Messspitze auf «−» der blauen Klemme, rote Messspitze auf dem Metall des Potis:
  - **X (Pan): 1,237 V** → I_rms ≈ 0,707 × 1,237 = **0,87 A**
  - **Y (Tilt): 1,286 V** → I_rms ≈ 0,707 × 1,286 = **0,91 A**
- **Entscheid: Werkseinstellung bleibt.** Geplant waren 1,0 V (0,7 A) als vorsichtiger Startwert. Die gemessenen Werte liegen nur wenig darüber und deutlich unter dem Nennstrom des Motors (1,7 A pro Phase; vorsichtige Obergrenze I_rms ≈ 1,2 A ↔ Vref ≈ 1,7 V). Ein Verstellen des winzigen Potis bringt hier mehr Risiko (Abrutschen auf die 12-V-Lötstelle daneben) als Nutzen. Etwas mehr Strom heisst etwas mehr Haltekraft und etwas mehr Wärme → Kühlkörper aufkleben, Temperatur beim Motortest prüfen; wird etwas heiss, Vref senken.

## 06.10.2026, 20:09 Uhr – Kühlkörper aufgeklebt, Kurzschluss-Messung ✔ (mit Vorbehalt)
- **Blaue Kühlkörper auf beide Treiber geklebt.** Befund aus den Fotos: Die blauen Kühlkörper sind fast so breit wie die Treiberplatine (geschätzt 14 mm bei 15 mm) und liegen über den Lötpunkten beider Stiftreihen; beim Treiber Y sitzt der Kühlkörper zusätzlich seitlich versetzt und ragt über den Platinenrand. Ein Spalt zu den Lötpunkten ist auf den Fotos nicht erkennbar.
- **Fehler in der Anleitung:** Empfohlen waren die blauen statt der kleinen silbernen Kühlkörper, ohne die Grösse zu prüfen (Annahme 9 mm). Für diesen Aufbau wären die kleinen silbernen aus dem Kit vermutlich passender.
- **Entscheid Jonathan:** Die Kühlkörper bleiben drauf (liessen sich nicht gut entfernen; er geht davon aus, dass sie nicht berühren). Die blaue Eloxalschicht isoliert, kann von den spitzen Lötpunkten aber durchgekratzt werden → **Restrisiko**.
- **Ersatzkontrolle, stromlos, Durchgangsprüfung:** A) «+» ↔ «−» der blauen Klemme: kein Dauerton. B) «+» ↔ Stift «5V»: kurzer Ton ganz am Anfang, bei Wiederholung keiner (Kondensatoren laden sich). C) «+» ↔ Stifte EN/GND, X.STEP/DIR, Y.STEP/DIR: kein Ton. → Im Moment der Messung kein Kurzschluss zwischen 12 V und Masse bzw. 12 V und der 5-V-/Signalseite.
- **Merken:** Nicht auf die Kühlkörper drücken. Diese Messung nach jedem Umbau und nach dem Einbau in die Maschine wiederholen. Falls ein Treiber unerklärlich ausfällt oder Vref springt: zuerst die Kühlkörper verdächtigen.

## 06.10.2026, 21:06 Uhr – Erster Motortest Pan-Motor am Treiber X ✔
- **Problem:** Erster Versuch ohne jede Reaktion: Welle frei drehbar, kein Geräusch, obwohl 12,08 V an der Klemme lagen und der Sketch die Befehle quittierte («Motoren bestromt», «Pan Schritte»).
- **Fehlersuche der Reihe nach:**
  1. Versorgung geprüft: blaues Licht an, 12,08 V an der blauen Klemme → in Ordnung.
  2. Befehl `on` gesendet → keine Änderung.
  3. Code nochmals durchgesehen (Pins, Enable, Schritterzeugung) → kein Fehler; der TMC2209 braucht im Standalone-Betrieb keine zusätzliche Aktivierung.
  4. Wicklungen im Motorstecker geprüft (stromlos, zwei Löcher mit einem Dupont-Kabel brücken, Welle von Hand drehen): **schwer bei Loch 1+2 und bei 3+4** → Wicklungspaare liegen nebeneinander, beide Wicklungen und das Kabel sind in Ordnung. (Die Vermutung «verschränkte Wicklungen» war damit widerlegt.)
- **Ursache:** Der Motorstecker sass auf dem **blau-gelben Jumperblock (X/Y/Z/D12)** statt auf der schwarzen 4er-Motorstiftleiste neben dem Treiber. Der Block ist das Einstellfeld für die vierte Achse (Steckplatz A). Der Stecker sass in der Spalte «X» über blau-blau-gelb-gelb und wirkte wie zwei Jumper zum leeren Steckplatz A → kein Stromfluss, kein Schaden.
- **Lösung:** Motorstecker auf die schwarze 4er-Leiste direkt neben dem Treiber X (Aufdruck «X» im weissen Kästchen). Bild mit Markierung: «Motorstecker_richtige_Stiftleiste.png».
- **Ergebnis (von Jonathan gemeldet):** Alles klappt – Welle hält, `ps 400` / `ps -400` / `ps 1600` laufen wie erwartet, nichts wird warm. → Treiber X, Motor, Kabel und die Arduino-Ausgänge D2/D5/D8 funktionieren. Die Steckerbelegung des Motors (schwarz/grün/rot/blau) passt ohne Umbau zum Shield.
- **Korrektur einer früheren Aussage:** «Falsch zugeordnete Wicklungen → Motor brummt/zittert» stimmt bei 4 Adern so nicht. Liegen die Paare nicht nebeneinander, hat keine der beiden Treiber-Ausgangsstufen einen geschlossenen Stromkreis → Motor bleibt stumm und frei drehbar.
- **Merken:** Motoren gehören nur auf die schwarzen 4er-Leisten neben den Treibern. Die Stecker-Drehrichtung (0° oder 180°) ändert nur die Drehrichtung. Der Arduino meldet nur gesendete Schritte, nie die echte Bewegung.
- Noch nicht festgelegt: Drehrichtung Pan (erst an der Mechanik: negativ = Richtung Endschalter). Treiber Y noch nicht mit Motor getestet.

## 07.10.2026, 14:18 Uhr – Meldung: Pan-Motor montiert, beide Motoren an der Mechanik angesteuert
- Von Jonathan ausserhalb der Schritt-für-Schritt-Anleitung gemacht und gemeldet: Mechanik zusammengesteckt, Pan-Motor angeschraubt, **beide Motoren (Pan und Tilt) über den Testsketch angesteuert**. Damit hat auch der Treiber Y mit dem Tilt-Motor gearbeitet. Details (Befehle, Wege, Richtungen, Temperatur) sind noch nicht übermittelt.
- ⚠️ **Pflicht-Erinnerung kam dadurch zu spät:** Der Tilt-Motor ist elektrisch gelaufen, bevor bestätigt wurde, dass der Gewindestift M3×5 der Kupplung mit Schraubensicherung gesichert ist. → Stand nachfragen; vor weiteren Tilt-Fahrten Gewindestift auf festen Sitz prüfen und sichern.
- Der Tilt-Endschalter ist noch nicht eingebaut → Tilt hat keinen automatischen Stopp (Hartanschlag −3,5°, Mutter trifft Kupplung bei ≈ +22°).
- UBEC-Fotos noch ausstehend; Servo noch nicht getestet.

## 07.10.2026, 16:57 Uhr – Endschalter-Kabel gebaut und getestet ✔
- **Aufbau je Kabel:** Litze Electraline 2 × 0,5 mm² (ca. 50 cm), **schwarz an COM, rot an NO, NC bleibt frei**; am Shield-Ende zwei halbierte Dupont-Kabel (Buchse) angesetzt; Lötstellen mit Schrumpfschlauch. Übersichtsbild: «Endschalter_Kabel_Uebersicht.png».
- **Anschluss am Shield:** Pan-Kabel auf das Stiftpaar **X−**, Tilt-Kabel auf **Y−** (je weisser + schwarzer Stift; Abmachung: schwarze Ader auf den schwarzen Stift, rote auf den weissen – elektrisch egal).
- **Test (von Jonathan gemeldet): klappt.** Einzelergebnisse nicht übermittelt; erwartet war `s` → frei / Pan GEDRUECKT / Tilt GEDRUECKT.
- **Einbaulage laut CAD (Assembly «Dartmaschine» v37, nachgemessen am 07.10.), Bild «Endschalter_Einbaulage.png»:**
  - Pan: Gehäuse flach auf dem Sockel der Basis, auf der Servo-Seite der Mittellinie (x +7…+19 mm); Hebel/Rolle zur Mitte (Rolle bei x ≈ 0, z ≈ 187, vorderes Ende); Lötfahnen nach aussen. Betätigung vermutlich durch die Seitenfläche des Tilt-Motors (Abstand ≈ 6 mm bei Pan 0° → Auslösung bei ≈ 5°; aus Massen abgeleitet, nicht simuliert).
  - Tilt: Gehäuse hochkant in der Pan_Platform2 (x −19,7…−12,8); Lötfahnen nach unten durch den Bodenschlitz; Hebel/Rolle nach oben, Rolle am vorderen Ende (z ≈ 159); Oberkante Rolle 0,2 mm unter der Führungsunterseite bei Tilt 0°.
  - Hinweis: Trockenprobe am echten Teil vor dem Kleben verlangt; Ergebnis nicht gemeldet. Ob beide Schalter schon endgültig montiert/geklebt sind, ist offen.

## 07.10.2026, 17:04 Uhr – Drehrichtungen geprüft, neues Programm mit Referenzfahrt geschrieben
- **Vorfall:** Jonathan meldet, dass beim Anstecken Kabel **unter Strom** gesteckt wurden (welche – Endschalter oder Motor – nicht geklärt). Danach funktionierte alles weiter. Regel bleibt: Motorstecker nie unter Spannung stecken/ziehen (Treiber kann zerstört werden); Endschalter-Stecker sind unkritisch.
- **Drehrichtung (an der Mechanik, von Jonathan gemeldet):** Tilt stimmt («−» fährt nach unten zum Endschalter). Pan war verkehrt («−» fuhr vom Endschalter weg).
- **Neuer Sketch `Dartmaschine_Homing` (Stand 07.10.2026), baut auf `Dartmaschine_Test` auf:**
  - `PAN_UMKEHREN = true` (Tilt unverändert `false`).
  - Referenzfahrt: `home` (Pan, dann Tilt), `hp`, `ht`. Ablauf: in Minus-Richtung bis der Schalter klickt → kurz zurück → langsam neu anfahren → Position = bekannter Schalterwinkel → auf 0° fahren. Abbruch mit `x`; Fehlermeldung, wenn der Schalter nach Pan 18° / Tilt 25° nicht gefunden wird.
  - Schalterwinkel: `PAN_SCHALTER_GRAD = −5,5` (**vorläufig, CAD-Schätzung – nachmessen**), `TILT_SCHALTER_GRAD = −2,2` (CAD).
  - Absolute Winkel `pa` / `ta` (nur nach Referenzfahrt); Software-Grenzen Pan −4,5…+6,5°, Tilt −1,5…+20° (nur wenn referenziert); `off` löscht die Referenz.
  - Geschwindigkeit Referenzfahrt: Pan 20 / 5, Tilt 1500 / 300 Mikroschritte pro Sekunde.
- **Prüfstand des Sketches:** nur Schreibfehler-Prüfung mit Ersatz-Bibliotheken (g++), **noch nicht** in der Arduino-IDE kompiliert, **noch nicht** an der Maschine gefahren.
- Hinweis Auflösung Pan: 1 Mikroschritt = 0,225° (Direktantrieb, 1/8-Schritt). Ob das fürs Zielen reicht, ist offen (feinere Mikroschritt-Einstellung später prüfen).

## 07.10.2026, 17:11 Uhr – Referenzfahrt an der Maschine getestet ✔
- Sketch `Dartmaschine_Homing` hochgeladen (durch Jonathan). **`hp` und `ht` haben laut Jonathan «perfekt geklappt»** (Einzelbeobachtungen nicht übermittelt).
- Klarstellung: Die Meldung «Schalter gefunden bei −5.50 / −2.20 Grad» zeigt immer die fest eingetragenen Werte, keinen Messwert. Die Referenzfahrt ist damit wiederholbar; ob 0° wirklich die Mitte bzw. waagrecht ist, hängt von diesen beiden CAD-Werten ab und muss nachgemessen werden.
- Angeboten: Anzeige des tatsächlich gefahrenen Wegs bis zum Schalter (Kontrolle auf Schrittverluste) – Antwort offen.

## 07.10.2026, 17:13 Uhr – Nullpunkt auf den Klick gelegt (Wunsch Jonathan)
- **Entscheid Jonathan:** 0° ist dort, wo der Endschalter klickt («Nullniveau»); alle Winkel zählen von dort nach oben.
- Sketch `Dartmaschine_Homing` angepasst: `PAN_SCHALTER_GRAD = 0`, `TILT_SCHALTER_GRAD = 0`. Neu `PAN_START_GRAD = 5,5` (≈ Mitte, CAD-Schätzung) und `TILT_START_GRAD = 2,2` (≈ waagrecht, CAD): dorthin fährt die Achse nach der Referenzfahrt, damit sie nicht auf dem Schalter stehen bleibt.
- Software-Grenzen um denselben Betrag verschoben (mechanisch unverändert): Pan 1,0…12,0°, Tilt 0,7…22,2° ab Klick.
- Prüfstand: nur Schreibfehler-Prüfung (g++ mit Ersatz-Bibliotheken); diese Version noch nicht hochgeladen/gefahren.

## 08.10.2026, 10:09 Uhr – Grenzen für alle Fahrbefehle, Positionsmeldung nach jeder Fahrt
- **Wunsch Jonathan:** Software-Grenzen sollen auch für `ps`/`ts` gelten; nach einer Fahrt soll angezeigt werden, wo die Achse steht und wie weit sie noch kann.
- Sketch `Dartmaschine_Homing` (Stand 08.10.2026) angepasst: alle Fahrbefehle (`p`, `t`, `pa`, `ta`, `ps`, `ts`) laufen über eine gemeinsame Funktion, die das Ziel nach der Referenzfahrt auf die Grenzen beschränkt (untere Grenze aufgerundet, obere abgerundet, damit sie nie überschritten wird). Ohne Referenz: Warnung «keine Grenzen».
- Nach jeder Fahrt (auch nach Referenzfahrt und Endschalter-Stopp) Meldung: Position in Grad und Schritten, verbleibender Weg in Minus- und Plus-Richtung.
- Erwartete Meldung nach `home` (gerechnet): Pan 5,40° (24 Schritte), minus 4,27° (19 Schritte), plus 6,52° (29 Schritte); Tilt 2,20° (2001 Schritte), minus 1,50° (1364 Schritte), plus 20,00° (18 194 Schritte).
- Prüfstand: nur Schreibfehler-Prüfung (g++ mit Ersatz-Bibliotheken); noch nicht hochgeladen/gefahren.

## 08.10.2026, 10:14 Uhr – Programm direkt auf dem PC geändert, Antwort Gewindestift
- **Gewindestift M3×5 (Tilt-Kupplung):** laut Jonathan **nicht** mit Schraubensicherung gesichert («sollte halten»). Pflicht-Erinnerung bleibt bestehen; Risiko erklärt: lockert sich der Stift, dreht der Motor durch, ohne dass das Programm es merkt (falscher Tilt-Winkel).
- **Speicherort des Sketches auf dem PC:** `C:\Users\…\Downloads\Dartmaschine_Homing\Dartmaschine_Homing.ino` (dort hat die IDE den Ordner beim Öffnen angelegt). Version auf dem PC war Stand 07.10. (0 = Klick).
- Zugriff auf diesen Ordner von Jonathan freigegeben; neueste Version (Stand 08.10., Grenzen für alle Befehle + Positionsmeldung) **direkt in die bestehende Datei geschrieben** (kein neues Fenster). Hochladen auf den Arduino macht weiterhin die Arduino-IDE.
- Plugins gesucht: es gibt Arduino-MCP-Server (z. B. niradler/arduino-mcp, braucht Arduino CLI + uv), mit denen Claude kompilieren/hochladen/den seriellen Monitor bedienen könnte. Noch nicht installiert – Entscheid offen.

## 08.10.2026, 10:50 Uhr – Tilt-Obergrenze auf 21° ab Klick gesenkt
- **Entscheid Jonathan:** `TILT_MAX_GRAD = 21,0` (vorher 22,2), weil der Abstand Spindelmutter – Kupplung oben knapp wird.
- Bedarf (aus PanTilt_Winkelrechnung, v ≈ 10 m/s): oberer Double-Rand 16,5° über waagrecht = 18,7° ab Klick (mit vorläufig 2,2° für «waagrecht»); bei 9,5 m/s 19,3° ab Klick → mit 21° noch Reserve ≈ 1,7…2,3°.
- Direkt in die Datei auf dem PC geschrieben (Downloads › Dartmaschine_Homing). Erwartete Meldung nach `home`: Tilt «plus 18.80 Grad (17103 Schritte)».

## 08.10.2026, 10:55 Uhr – Problem: Änderung kam nicht auf den Arduino; behoben
- **Beobachtung Jonathan:** `t 80` fuhr trotzdem bis 22,2°. Im Monitor stand das alte Meldungsformat («Tilt: auf obere Grenze begrenzt / Tilt -> 22.20 Grad») → auf dem Arduino lief noch die Version vom 07.10.
- **Ursache:** Die Arduino-IDE hatte die Datei offen und speicherte beim Hochladen (10:50) ihren eigenen Stand zurück; dabei wurde meine direkt geschriebene Änderung (21°) überschrieben. **Lehre:** Datei nicht von aussen ändern, solange sie in der IDE offen ist – Änderungen im offenen Editor machen.
- **Behebung (Agenten-Modus, nur im bereits offenen Fenster):** Zeile 66 im Editor auf `TILT_MAX_GRAD = 21.0` geändert, gespeichert, Datei auf dem PC kontrolliert (identisch mit Stand 08.10. ausser Kommentar), hochgeladen. Arduino startete neu («=== Dartmaschine Test mit Referenzfahrt ===», beide Achsen NICHT referenziert). Motoren nicht bewegt.

## 08.10.2026, 11:15 Uhr – Spalt Mutterblock–Kupplung zu klein; Tilt-Max auf 20° ab Klick; Verdacht auf Schrittverlust
- **Foto Jonathan bei `ta 20`:** Spalt zwischen Mutterblock und Kupplungsende geschätzt ≈ 0,5 mm (≈ 1,2° Reserve). Kupplung ragt ≈ 1–1,5 mm aus der Motor-Halterung. Messing-Einsatz des Mutterblocks sitzt vermutlich bündig auf der Kupplungsseite → dort nicht abfeilen. Im CAD wäre der Anstoss erst bei ≈ 24° ab Klick.
- **Entscheid Jonathan:** `TILT_MAX_GRAD = 20,0`. Im offenen IDE-Fenster geändert, gespeichert, hochgeladen (Neustart ok, Motoren bestromt, nicht bewegt).
- **Auffälligkeit im Monitor (vor der Änderung):** Nach `home` → `t 80` (bis 21,00°) → Fahrt zur unteren Grenze meldete das Programm «Tilt-Endschalter erreicht -> gestoppt» bei **3,35° (3043 Schritte)** statt bei ≈ 0°. → Rund 3,35° (≈ 3000 Mikroschritte) Schritte gezählt, die die Achse nicht gefahren ist. Mögliche Ursachen (nicht geklärt): (a) Mutterblock bei 21° an der Kupplung angestanden → Motor hat Schritte verloren; (b) Kupplung auf der Motorwelle durchgerutscht (Gewindestift ohne Schraubensicherung). Falls (a): echter Anstoss schon bei ≈ 18° ab Klick, also unter dem Bedarf von 18,7–19,3°. Das Foto «bei ta 20» entstand nach dem Fehler → echte Lage vermutlich ≈ 16,7° ab Klick.
- Danach `off` → Referenz verloren.

## 08.10.2026, 11:59 Uhr – Mechanik: Tilt-Motor 6 mm nach hinten (Distanzplatte gezeichnet)
- **Idee Jonathan:** Tilt-Motor mit Unterlage weiter nach hinten setzen → mehr Abstand Mutterblock–Kupplung bei gleichem Winkel (2,5° pro mm).
- **CAD-Fakten (Assembly v37):** Motorplatte 6 mm (z 161–167), Motorgewinde 4,5 mm tief, heute M3×10 mit 4 mm Eingriff. Motorbund Ø22 sitzt mit Spiel im Ø25-Loch → zentriert nichts. Mit M3×16 braucht es **6 mm** Unterlage (16 − 6 − 4). Kollisionsprüfung Motor +0/+2/+6 mm bei Pan 0°/±8°: keine neuen Berührungen (bei +8° berührt der Motor Basis/Pan-Endschalter schon heute gleich). Freies Spindelende danach ≈ 12 mm. Gewinn ≈ 15°.
- **Korrektur:** M3×12 Linsenkopf ist laut Einkaufsliste nicht gekauft (ersetzt durch 35× M3×16 Kreuzschlitz, Linsenkopf – von Jonathan bestätigt). Bedenken: Kreuzschlitz im 20-mm-Fenster vor der Motorplatte vermutlich nicht erreichbar → Empfehlung 4× M3×16 mit Inbus (DIN 912 oder ISO 7380) kaufen.
- **Neues Teil gezeichnet (neues Fusion-Dokument, noch «Unbenannt», Jonathan speichert):** «Distanzplatte_TiltMotor_6mm» 42 × 42 × 6 mm, Ecken 3 mm gefast, 4 Löcher Ø3,4 im Raster 31 mm, Mittelloch Ø25; Volumen 7,31 cm³. Noch nicht im Assembly eingebaut.

## 08.10.2026, 12:09 Uhr – CAD: Distanzplatte im Assembly «Dartmaschine» eingebaut (noch nicht gespeichert)
- «Distanzplatte_TiltMotor» v1 (von Jonathan gespeichert) als verknüpfte Komponente eingefügt: z 167–173, zwischen Motorplatte und Motor.
- Tilt-Motor, Kupplung und Spindel um **+6 mm** (nach hinten) verschoben. Starre Gruppen neu: Motor + Pan_Platform2 + Distanzplatte; Kupplung + Pan_Platform2; Spindel + Pan_Platform2. Schiebe-Verbindung «Mutterblock_Spindel» neu erstellt (musste gelöscht werden, sonst zog sie die Spindel zurück). Tilt und Pan stehen weiter auf 0°, Mutterblock unverändert.
- Schrauben-Komponente zu «M3x16_TiltMotor_4x» verlängert (Feature «Verlaengerung_auf_M3x16», gesund): Eingriff im Motorgewinde 173–177 von 173–177,5 → 4 mm.
- Prüfung: keine Überschneidung von Motor, Kupplung, Spindel, Distanzplatte oder Schrauben mit anderen Teilen (einzige Berührung 0,03 mm³ Schraubenkopf ↔ Tilt-Endschalter, Kopf unverändert, bestand schon vorher). Spalt Mutterblock–Kupplung bei Tilt 0° jetzt **14,98 mm** (vorher 8,98 mm). Keine fehlerhaften Features.
- Unterwegs ein Zwischenfehler (Spindel war kurz 12 statt 6 mm verschoben) – korrigiert und nachgemessen (Spindel z 97,76–148,24).
- **Assembly ist geändert, aber nicht gespeichert** → Jonathan speichert mit Strg+S.

## 08.10.2026, 15:28 Uhr – Umbau Distanzplatte gemacht (laut Jonathan); Tilt langsamer, Obergrenze für Test aufgehoben
- Jonathan: Umbau mit Distanzplatte erledigt (Details zu Schrauben/Gewindestift nicht gemeldet).
- Sketch geändert (im offenen IDE-Fenster, Datei kontrolliert, hochgeladen, Neustart ok): `TILT_MAX_SPEED` 3000 → **2000** Mikroschritte/s (≈ 2,2°/s), `TILT_BESCHL` 6000 → **4000**; `TILT_MAX_GRAD` 20 → **40 (TEST – Grenze praktisch aus)**. Referenzfahrt-Geschwindigkeiten unverändert.
- Zweck: Jonathan fährt Tilt hoch und meldet, wo der echte mechanische Anschlag liegt. Danach Grenze wieder setzen.

## 08.10.2026, 15:34 Uhr – Test ohne Obergrenze; neue Werte: Tilt-Max 27°, beide Achsen langsamer
- Test Jonathan (aus dem Monitor): Tilt nach dem Umbau bis **29,00° ab Klick** gefahren, danach zurück auf 27°. Laut Jonathan geht theoretisch mehr; 27° reicht sicher (Bedarf ≈ 18,7–19,3°).
- **Entscheid Jonathan:** `TILT_MAX_GRAD = 27,0`. Geschwindigkeit unwichtig: Pan 50 % langsamer, Tilt 30 % langsamer, gerundet.
- Sketch geändert (offenes IDE-Fenster, Datei kontrolliert, hochgeladen, Neustart ok): `PAN_MAX_SPEED` 800 → **400**, `PAN_BESCHL` 1500 → **750**, `TILT_MAX_SPEED` 2000 → **1400**, `TILT_BESCHL` 4000 → **2800** (Beschleunigung im gleichen Verhältnis gesenkt). Referenzfahrt-Geschwindigkeiten unverändert.

## 08.10.2026, 15:45 Uhr – Beschleunigung weiter gesenkt (Tilt «springt leicht»)
- Beobachtung Jonathan: Tilt springt beim Fahren leicht. Wunsch: Beschleunigung bei beiden senken, bei Tilt in % und absolut mehr.
- `PAN_BESCHL` 750 → **500** (−33 %, −250); `TILT_BESCHL` 2800 → **1400** (−50 %, −1400). Geschwindigkeiten unverändert (Pan 400, Tilt 1400). Im offenen IDE-Fenster geändert, Datei kontrolliert, hochgeladen, Neustart ok.
- Hinweis: Die Referenzfahrt startet ohne Rampe (Tilt sofort 1500 Schritte/s) – falls das Springen nur dort auftritt, `TILT_REF_SCHNELL` senken. Mechanisches Spiel (Spindelmutter, D-Passung Hebel ≈ ±3°) kann ebenfalls ein «Springen» bei Lastwechsel erklären. Noch nicht geklärt, wann genau es springt.

## 11.10.2026, 15:10 Uhr – Sketch liegt jetzt im Git-Repository; Regeln mit dem Steuerungs-Chat
- Massgebend ist ab jetzt `Steuerung/arduino/Dartmaschine_Homing/Dartmaschine_Homing.ino` im Repo Veymont/Dartwurfmaschine (Branch claude/dartwurfmaschine-steuerung-ff77c6, später main). Downloads-Kopie veraltet.
- Repo-Fassung mit dem letzten hochgeladenen Stand verglichen: **identisch**.
- Befehle, Baudrate, Zeilenende und Meldungstexte nur nach Absprache mit dem Steuerungs-Chat ändern (Python liest sie aus). Mechanik-Werte frei; danach ganze Datei an Jonathan.
- Neues Dokument `claude/Uebergabe_Elektronik_2026-10-11.md` (aktueller Stand, gilt vor dem Kontextdokument vom 02.10.).

## 11.10.2026, 17:15 Uhr – Ergänzung im Sketch durch den Steuerungs-Chat (geprüft)
- Repo-Fassung (Branch claude/dartwurfmaschine-steuerung-ff77c6, Commit f154969) mit meinem letzten Stand verglichen: einzige Änderung = neue Meldung bei der Referenzfahrt einer **schon referenzierten** Achse: «<Achse>: Abweichung beim Klick: N Schritte (X.XX Grad)» (Zählerstand beim Klick minus Sollwert 0). Zeigt verlorene Schritte, z. B. durch den Rückstoss.
- Logik geprüft (gleiche langsame Anfahrrichtung wie bei der ersten Referenzfahrt → vergleichbar; nach `off` keine Meldung, weil Referenz gelöscht). Schreibfehler-Prüfung mit Ersatz-Bibliotheken ok. Mechanik-Werte unverändert.
- Erwartung: wenige Schritte Abweichung sind normal (Schaltpunkt-Streuung des Endschalters; bei Pan 1 Schritt = 0,225°).

## 12.10.2026, 11:28 Uhr – Tilt-Endschalter nach Neuaufbau getestet ✔; UBEC identifiziert
- Tilt-Endschalter in der neuen Pan_Platform2 (v37) auf **Y−** gesteckt, Test mit `s` laut Jonathan erfolgreich.
- **UBEC = Henge 8A (max 12 A), Eingang 7–25,5 V**, Aufdruck auf der Unterseite (Fotos IMG_7295/7296):
  - **INPUT**-Seite: rot/schwarz mit rotem 2-poligem Stecker (JST/BEC); dort auch die 4-polige Stiftleiste «7.4V / 6.0V / 5.0V» mit Steckbrücke – steht nach Foto vermutlich auf **5,0 V** (Abschätzung aus der Lage, nicht gemessen).
  - **OUTPUT**-Seite: rot/schwarz, blanke verzinnte Enden; daneben 3-polige Stiftleiste **«EN»** (Ein/Aus) – die beiliegende schwarze Kabelschlaufe (äussere Kontakte verbunden) gehört vermutlich dorthin.
  - Nächster Schritt: Durchgang Eingang− ↔ Ausgang− prüfen; Brücke auf 6,0 V; Eingang an 12 V; Ausgang messen (mit/ohne EN-Schlaufe), erst dann Servo.

## 12.10.2026, 11:50 Uhr – Plakat «Servo und UBEC in 20 Schritten» erstellt und geprüft
- Plakat (PDF/PNG) mit Fotos von Jonathan; danach unabhängige Prüfung durch einen zweiten Prüfdurchgang.
- **Korrekturen gegenüber meinen früheren Bildern:** (1) Die Netzteil-Kabel in der blauen Klemme haben **Aderendhülsen** → keine zweite Ader in dieselbe Schraube; 12 V über Wago verteilen, dafür braucht es **zwei Wago 3-fach** (vorhanden nur 1×3 + 1×2 → eine 3-fach kaufen; Notlösung: verdrillt in die Klemme). (2) Litze für Schraubklemme nicht verzinnen.
- **Ergänzte Schritte:** Sketch aus dem Repo vorher hochladen; 12-V-Polarität an der Klemme messen, bevor der UBEC dran ist; UBEC-Ausgangsenden beim Messen isoliert fixieren; EN-Logik messen (mit/ohne Schlaufe); Aderzuordnung der Verlängerung prüfen; Spannung am Stecker vor dem Servo messen; Servohebel-Montage ohne Verdrehen, kein Brummen in Endstellungen; Auslösewinkel mit Reserve, Drehrichtung prüfen; Spann- und Haltetest ohne Servostrom; Leerschüsse vor dem ersten Dart.
- Regel neu: Bei gespannter Feder nie Sketch hochladen, USB abziehen oder Netzteil ausschalten.

**Offen:** Servo/UBEC nach Plakat in Betrieb nehmen (Schritte 1–20); zweite Wago 3-fach besorgen; Signal-Stift von «Abort» bestimmen; Pan-Mitte und Tilt-waagrecht messen.

## 12.10.2026, 13:00 Uhr – Plakat Schritt 2 bestanden: UBEC-Masse durchgehend ✔
- Durchgang UBEC Eingang− (schwarz, roter Stecker) ↔ Ausgang− (schwarz, blankes Ende): **piept**. Erster Versuch piepte nicht, weil das Multimeter falsch eingestellt war; nach Umstellen auf Durchgang ok.
- Folge: Eingang− und Ausgang− sind verbunden → gemeinsame Masse von 12 V, UBEC und Servo ist gegeben (Servo-Minus nicht zusätzlich an Arduino-GND nötig).
- Weiter mit Schritt 3: Signal-Stift von «Abort» (A0) per Durchgang gegen «−» der blauen Klemme bestimmen.

## 12.10.2026, 13:10 Uhr – Plakat Schritt 3 bestanden: Signal-Stift «Abort» bestimmt ✔
- Durchgang gegen «−» der blauen Klemme: Stift in der **schwarzen** Reihe (aussen, am Board-Rand) **piept** = GND → bleibt frei. Stift in der **weissen** Reihe (innen, bei der Schrift) **piept nicht** = **Signal A0** → markiert; dort kommt später das orange Servokabel hin.
- Weiter mit Schritt 4: Steckbrücke UBEC auf 6,0 V. Hersteller-Anleitung zur Stiftleiste nicht gefunden; Annahme aus dem Foto: 4 Stifte, Brücke jetzt auf Stift 3+4 (Beschriftung 5.0V) → für 6,0 V auf Stift 2+3. **Wird in Schritt 9 gemessen, bevor der Servo drankommt.**

## 12.10.2026, 13:25 Uhr – Korrektur zu Schritt 4: Brücken-Belegung unsicher → wird gemessen
- Jonathan fragt zu Recht: Stift 4 der Leiste ist unbeschriftet und könnte ein **gemeinsamer Stift** sein (dann 6,0 V = Stift 2 ↔ Stift 4 per Kabel), statt meiner Annahme «Paar 2+3».
- Beide Deutungen passen zum Foto (Brücke heute auf 3+4 bei «5.0V»); keine Anleitung gefunden. **Entscheid: Brücke vorerst auf 3+4 (5,0 V) lassen.** In Schritt 9 nacheinander messen (Servo nicht dran, nur bei Netzteil aus umstecken): a) 3+4 → ≈5,0 V erwartet; b) 2+3; c) Kabel 2↔4. Servo erst bei sicher 5,8–6,2 V. Über 7 V → sofort aus.
- Mitgelieferte Schlaufe: 3-poliges Gehäuse, äussere Kontakte verbunden, Mitte leer → vermutlich für die 3-polige «EN»-Leiste; würde mechanisch aber auch auf Stift 2-3-4 passen. EN-Verhalten wird mit/ohne Schlaufe gemessen.

## 12.10.2026, 13:40 Uhr – Schritt 5 verschoben; Material für Schritt 6/8 geklärt
- Schritt 5 (Repo-Sketch hochladen) macht Jonathan später. Unkritisch: aktueller Sketch auf dem Arduino steuert den Servo ebenfalls auf A0 und setzt beim Start 90°. Spätestens vor dem Python-Programm und am besten vor der Servohebel-Montage hochladen; nie bei gespannter Feder.
- Jonathan hat **genug Wago 3-fach** → Schritt 6 normal (Plus über Wago A, Minus über Wago B, je Platz 3 frei für den UBEC).
- **Erlaubnis erteilt:** roten JST-Stecker am UBEC-Eingang abschneiden (Schritt 8).

## 12.10.2026, 13:55 Uhr – UBEC-Anleitung (Foto IMG_7297) ausgewertet: EN-Schlaufe = AUS
- Anleitung Henge 8A UBEC: «Output voltage enable port: output **off** when enable jumper plug **in**, output **on** when enable jumper plug **out**.» und «Must plug off the sub-jumper …, otherwise voltage output disabled.»
- **Korrektur meiner Annahme:** Die mitgelieferte Schlaufe auf «EN» schaltet den Ausgang **aus**. Für Betrieb Schlaufe **weglassen**. Kann später als Not-Aus für die Servo-Spannung dienen.
- Spannungswahl: nur «Output 5.0V/6.0V/7.4V (changeable with a jumper)», keine Angabe der Stifte; Zeichnung zeigt Brücke am «5.0V»-Ende (wie Lieferzustand). → Plan bleibt: in Schritt 9 messen (a 3+4, b 2+3, c 2↔4), ohne EN-Schlaufe; Servo erst bei 5,8–6,2 V.
- Weitere Angaben: Eingang 7–25,5 V, 8 A Dauer / 12 A ≤ 15 s, LED leuchtet, wenn der Ausgang normal ist; UBEC möglichst weit weg von Empfängern (Störungen).

## 12.10.2026, 14:30 Uhr – Plakat Schritt 6 und 7 bestanden: 12 V über Wagos, Polarität ✔
- Schritt 6: 12 V nach Bild «Schritt6_Wago_12V» umgebaut (Netzteil → Wago A Plus / Wago B Minus Platz 1, Litze ~10 cm Platz 2 → blaue Klemme, Platz 3 frei für UBEC). Jonathan verwendet Aderendhülsen. (Foto steht noch aus.)
- Schritt 7: Multimeter V= an der blauen Klemme, schwarz «−», rot «+»: **+12,09 V** (ohne Minus) → Polarität stimmt.
- UBEC-Eingangsstecker (rot, JST) wird abgeschnitten; Ausgangsenden bleiben verzinnt. Weiter mit Schritt 8: UBEC-Eingang in Wago-Platz 3.

## 12.10.2026, 15:00 Uhr – Foto nach Schritt 6+8 geprüft ✔ (vor erstem Strom auf UBEC)
- Blaue Klemme: neue rote + schwarze Litze mit weissen Aderendhülsen, je eine pro Schraube.
- Zwei Wago 221 (3-fach): eine nur mit roten Adern (Netzteil, Litze Shield, UBEC-Eingang), eine nur mit schwarzen – kein Rot/Schwarz gemischt. Netzteil über DC-Buchse.
- UBEC: Eingangsseite (mit Spannungs-Brücke) zu den Wagos; «EN» ohne Schlaufe; Ausgangs-Enden mit roter/schwarzer Kunststoffkappe isoliert, liegen weit weg vom Shield.
- Nicht sicher aus dem Foto: ob jede Ader ganz in der Wago steckt → Jonathan prüft durchs durchsichtige Gehäuse.
- Weiter: Schritt 9 (Ausgang messen a/b/c nach Bild «Schritt9_UBEC_messen»).

## 12.10.2026, 15:20 Uhr – Plakat Schritt 9 bestanden: UBEC-Ausgang gemessen ✔ – Brücken-Belegung geklärt
- Ohne Last, EN ohne Schlaufe, Netzteil 12 V. Jonathan: «1+2: 5,17 V, 2+3: 6,17 V».
  - Brücke im Lieferzustand (Paar am Ende bei «5.0V», Jonathan zählt es als 1+2 von der anderen Seite) → **5,17 V**.
  - Brücke auf dem **mittleren Paar** (Stift 2+3) → **6,17 V**.
- **Ergebnis:** Die Beschriftung bezeichnet Paare nebeneinander liegender Stifte; 6,0 V = mittleres Paar. Variante c) (Kabel 2↔4) nicht nötig.
- 6,17 V liegt im Servo-Bereich (DS3218: 4,8–6,8 V) und im vereinbarten Fenster 5,8–6,2 V; unter Last sinkt die Spannung eher leicht. **Brücke bleibt auf 2+3.**
- Weiter mit Schritt 10: Servo-Verlängerung vorbereiten (Aderzuordnung per Durchgang, Buchsenseite ab, Schrumpfschläuche).

## 12.10.2026, 17:30 Uhr – Schritt 10–14: Servo verkabelt und erster Lauf ✔
- Servo-Verlängerung: Farben rot (+) / braun (−) / gelb (Signal). Gelötet: rot ↔ UBEC-Ausgang rot, braun ↔ UBEC-Ausgang schwarz, gelb ↔ halbes Dupont-Kabel (Buchse auf weissen «Abort»-Stift = A0). Schrumpfschläuche + dicker Schlauch als Zugentlastung.
- Tests 12/13 mit dem Multimeter an den Stecker-Stiften waren praktisch nicht machbar (Stifte zu eng). Ersatz-Beurteilung: Netzteil ein → nichts warm, kein Geruch, **UBEC-LED leuchtet** (laut Anleitung = Ausgang normal; bei Kurzschluss wäre sie aus). 6,17 V vor dem Löten gemessen.
- Servo angeschlossen (Hebel nicht montiert), USB + Netzteil ein: **Servo dreht** auf Befehl. (Details zu w 80/100/90, Brummen noch zu melden.)
- Sketch auf dem Arduino = alte Downloads-Kopie; unterscheidet sich von der Repo-Fassung nur durch die Meldung «Abweichung beim Klick» (geprüft per diff). Servo-Teil identisch. Lokales Repo C:\Users\…\Dartwurfmaschine hat (nach Ordnernamen) keinen Ordner Steuerung\arduino → nicht aktuell. Entscheid offen: Repo-Fassung in Downloads schreiben (IDE vorher zu) oder lokales Repo aktualisieren.
- Regel präzisiert (Hinweis Jonathan): Hochladen nur bei ausgeschaltetem Netzteil – dann zuckt der Servo nicht, Zeitpunkt egal.

## 12.10.2026, 18:00 Uhr – Servo: leises Ticken normal; Anleitung Servohebel aus CAD
- Jonathan: Servo dreht, ab und zu ganz leises Geräusch wie kleines Nachdrehen → normal beim Digitalservo (Positionskorrektur). Dauerbrummen/Zittern/Wärme wären nicht normal.
- CAD (Assembly «Dartmaschine», read-only abgefragt), Haltestellung 90°: Servowelle (53,2 / 27,0), Hebelloch (50,0 / 40,6) → Hebel 14,0 mm, quer zum Bolzen, ≈ 13° Richtung «einrasten». Gestänge parallel zum Bolzen, Langloch 70,0–76,5 mm; Zapfen am hebelseitigen Ende (x = 70). Feder (Federdorn x 82–93) drückt den Bolzen Richtung −x (einrasten).
- Auslösen 63° (−27°): Hebelloch +6,5 mm → zieht den Bolzen 6,5 mm zurück. Langloch erlaubt beim Spannen Rückweg des Bolzens ohne Servobewegung. 25 Zähne = 14,4° pro Zahn ≈ 3,5 mm am Hebelloch; Feinabgleich über SERVO_HALTEN.
- Bild «Schritt16_Servohebel» an Jonathan.

## 12.10.2026, 18:40 Uhr – Riegel-Gestänge montiert ✔, Servohebel als Nächstes
- Gestänge auf dem Zapfen (M4-Scheibe, M3×8 selbstschneidend ins PLA, ganz eingedreht) – Gestänge gleitet frei im Langloch. M3×16 von aussen (Kopf Bolzenseite) durch das obere Gestänge-Loch gesteckt.
- Foto IMG_7301 mit CAD-Ansicht (gleiche Blickrichtung, Kamera danach zurückgestellt, Modell nicht verändert) verglichen: Gestänge-Lage und Schraubenrichtung stimmen. Es fehlt nur der Servohebel: Nabe auf die Welle, Arm-Loch auf die M3×16 (aus Jonathans Blickwinkel zeigt der Arm nach oben). Scheibe + Stoppmutter zwischen Hebel und Servo.
- M3×10 statt M3×16 geht nicht: Stapel ≈ 11 mm (2 Scheiben, 2×3 mm PLA, Stoppmutter 4 mm) → Schraube erreicht den Klemmring der Stoppmutter nicht. CAD-Abstände: Kopf ↔ Riegelbolzen 3,7 mm Platz, Schraubenende ↔ Servolasche ≈ 4 mm.
- Mein Schema in «Schritt16_Servohebel» war eine Seitenansicht und hat verwirrt → neues Bild «Servohebel_einbauen» mit Foto + CAD.

## 12.10.2026, 19:00 Uhr – Korrektur: Gelenkschraube M3×12 statt M3×16 (Jonathan hatte recht)
- Jonathan misst im CAD: Gestänge-Aussenfläche ↔ Riegelhalter-Platte = **13,5 mm**. Nachgeprüft (pointContainment im Assembly): Platte innen bei z = 159,7 mm; auf der Gelenkachse liegt die Platte teilweise im Weg, und die Spitze der Servo-Befestigungsschraube (steht ≈ 1 mm über, ≈ 2 mm neben dem Gelenk) reicht bis ≈ 158,7 mm.
- **Mein Fehler:** Die frühere Angabe «M3×16, 3,9 mm Luft zum Servo» stammt aus der Zeit vor Riegelhalter v12 (Platte 9 mm versetzt) und galt nicht mehr. M3×16 endet bei ≈ 161,7 mm → stösst an.
- Stapel: Scheibe 0,5 + Gestänge 3 + Luft 0,1 + Hebel 3 + Scheibe 0,5 + Stoppmutter 4 ≈ 11,1 mm. M3×10 endet ≈ bündig in der Mutter (Klemmring greift kaum) → nur Notlösung.
- **Entscheid: M3×12** (Jonathan hat sie). Linsenkopf: beide Scheiben (Ende ≈ 157,7 mm, ≈ 1 mm Luft zur Servo-Schraube, ≈ 0,9 mm aus der Mutter). Zylinderkopf (3 mm): untere Scheibe weglassen (Kopf sonst nur 0,2 mm über dem Riegelbolzen; ohne Scheibe 0,7 mm; Ende ≈ 158,2 mm).

## 12.10.2026, 19:30 Uhr – Problem: Schraubenkopf des Gelenks stösst beim Auslösen an den Block über dem Bolzen
- Jonathan: Kopf der Gelenkschraube (M3×12 Zylinderkopf, Kopf auf Gestänge-Seite) passt nicht am «Abprallblock» vorbei.
- CAD (read-only): Riegelhalter-Block über dem Bolzen z 142,6–145,8, beginnt in Auslöserichtung bei x = 57,5 mm; Gestänge-Unterseite 146,2 → nur 0,4 mm Luft. Jeder Kopf unter dem Gestänge (Zylinder- oder Linsenkopf) stösst an, sobald das Gelenk x > 57,5 − Kopfradius erreicht → bei Kopf Ø5,5 nach ≈ 4,7 mm Bolzenweg.
- Bolzen greift laut CAD **4,5 mm** in den Schlitten (Bolzenspitze x = 21,4, Schlittenkante x = 25,9) → 4,7 mm Weg reicht nicht. **Entwurfsfehler** (Montageanleitung «Schraube von unten» war so nicht baubar; nicht vorher geprüft).
- Vorschlag: Gestänge neu drucken mit Gelenkloch Ø2,6 (statt 3,2); M3×8 Zylinderkopf + Scheibe von der Servo-Seite durch den Hebel, selbstschneidend ins Gestänge, ohne Mutter. Ende 1,4 mm unter dem Gestänge → frei bis ≈ 6 mm Weg; Auslösen auf ≈ 5,5 mm (≈ w 67), Feinabgleich Schritt 17. Mit M3×6 stünde nichts über. Entscheid und CAD-Änderung durch Jonathan offen.

## 12.10.2026, 19:50 Uhr – CAD: Riegel_Gestaenge geändert (auf Wunsch von Jonathan), noch NICHT gespeichert
- Dokument «Riegel_Gestaenge» (v4, geprüft) per Skript geändert, 6 neue Features am Ende der Zeitleiste: Gelenkloch_fuellen(_Werkzeug), Gelenkloch_2.6(_Werkzeug), Trichter(_Werkzeug)_0.4. Ergebnis: Gelenkloch Ø3,2 → **Ø2,6** (M3 schneidet selbst), oben (Hebel-Seite) 0,4-mm-Einführtrichter. Ein Körper, Dicke 146,2–149,2 unverändert, Langloch unverändert.
- Neue Montage: M3×8 Zylinderkopf von der Servo-Seite: Kopf – 2× M4-Scheibe (0,8) – M3-Scheibe (0,5) – Hebel (dreht frei) – Gewinde im Gestänge. Schraubenende ≈ 146,4 (0,2 mm vor der Unterseite) → nichts unter dem Gestänge, volle 6,5 mm Bolzenweg. Kopf ≈ 154,4–157,4 → 1,3 mm vor der Spitze der Servo-Schraube, 2,3 mm vor der Platte. Alternative M3×6 mit nur einer M3-Scheibe. Keine Mutter; optional Tropfen Sekundenkleber unten am Gewinde.
- Druck: flach, Trichter oben, PLA 0,16 mm, 4 Wände, 100 %, ohne Stützen. Jonathan muss speichern und im Assembly aktualisieren.
- Erste Ausführung des Skripts hatte 0,2 mm Überstand des Füllzylinders + Splitterkörper → Features gelöscht und sauber neu erstellt (Prüfung: 1 Körper, z 146,2–149,2, Loch r 1,30).

## 12.10.2026, 20:10 Uhr – CAD Gestänge umgestellt: Linsenkopf versenkt + Stoppmutter (noch NICHT gespeichert)
- Wunsch Jonathan: Schraube mit Scheibe + Stoppmutter, er hat Linsenkopf. Ø2,6-Variante (6 Features) wieder gelöscht; neu: «Senkung_Linsenkopf_Werkzeug» + «Senkung_Linsenkopf_6.2x1.8» = zylindrische Senkung Ø6,2 × 1,8 mm von unten, Loch bleibt Ø3,2. Geprüft: 1 Körper, z 146,2–149,2, Senkung z 146,2–148,0.
- Montage: Linsenkopf von unten in die Senkung – Gestänge – Hebel – M3-Scheibe – Stoppmutter (Servo-Seite). Kopf darf höchstens 1,8 mm hoch / 6 mm breit sein (ISO 7380: 1,65 / 5,7 passt; Kreuzschlitz DIN 7985 wäre 2,4 hoch → zu hoch). Länge unter Kopf **10 mm** (Ende 158,0: 1,2 mm aus der Mutter, 0,7 mm vor der Spitze der Servo-Schraube); 12 mm zu lang, ggf. kürzen.
- Druck: Senkung nach oben, 0,16 mm, 4 Wände, 100 %, ohne Stützen. Kopfhöhe von Jonathan noch zu messen.

## 12.10.2026, 20:25 Uhr – Neues Gestänge (Senkung 1,8 mm) im Druck; Gesamtanleitung Riegel
- Jonathan hat das Gestänge mit Senkung Ø6,2 × 1,8 gedruckt (vor meiner Rückfrage); sein Linsenkopf ist ≈ 2 mm hoch → steht ≈ 0,2 mm vor, Luft zum Block ≈ 0,2 mm. Vorgehen: montieren und testen; falls es streift: Senkung von Hand mit 6-mm-Bohrer ≈ 0,3 mm vertiefen oder Kopf abfeilen. CAD-Tiefe 2,1 mm nur auf Wunsch.
- Gesamtanleitung «Riegel_Montage_komplett» (Bild): Gelenk vormontieren (Linsenkopf M3×10 von der Bolzen-Seite in die Senkung – Gestänge – Hebel, Nabe zum Servo – M3-Scheibe – Stoppmutter), Gestänge auf Zapfen (M4-Scheibe + M3×8), Servo w 90 → Netzteil aus, Hebel in passender Zahnstellung auf die Welle + Hornschraube, Prüfen von Hand und mit w 90/80/75/70/65.

## 12.10.2026, 21:00 Uhr – Servohebel montiert, Servowinkel festgelegt; Sketch angepasst
- Gelenk mit M3×12 Linsenkopf (in der Senkung), Scheibe, Stoppmutter; Schraube bündig mit der Mutter abgesägt. Hornschraube (kleine schwarze Schraube aus dem Servo-Beutel) eingesetzt; danach Hebel neu aufgesteckt (andere Zahnstellung).
- Messung Jonathan: unter ≈ 90° drückt der Hebel gegen die Wand; Bolzen ganz vorne + Finger-Test ok zwischen 110 und 120 → **SERVO_HALTEN = 114** (≈ 4° Reserve, Zapfen im Langloch). Auslösen in Richtung **höherer** Winkel (anders als im CAD angenommen); Jonathan wählt **SERVO_AUSLOESEN = 160** (Bolzen sicher gezogen). Bedingung: bei w 160 kein Brummen/kein Anschlag.
- Sketch: auf Basis der Repo-Fassung (Branch claude/dartwurfmaschine-steuerung-ff77c6) nur die zwei Werte + Kopfkommentar geändert; Syntaxprüfung mit Ersatz-Bibliotheken ok. Befehle/Meldungen unverändert. Ganze Datei an Jonathan (für den Steuerungs-Chat). Nicht committet.

## 12.10.2026, 21:40 Uhr – Problem: Servohebel rutscht auf der Welle
- Jonathan: Der gedruckte Servohebel dreht auf der Welle leicht durch, obwohl die Hornschraube drin ist; die Winkelzahlen verschieben sich dadurch.
- **Ursache (CAD geprüft):** Servohebel_Riegel hat ein **rundes** Loch Ø5,9 × 3,3 mm (Servo-Welle im CAD nur als Zylinder r 2,95 modelliert) → keine Verzahnung, Drehmoment nur über die Klemmkraft der Hornschraube. Gebraucht beim Auslösen unter Federlast ≈ 0,3–0,4 Nm (gerechnet, Hebelradius 14,0 mm). Konstruktionsfehler.
- **Folge:** Servowinkel 114/160 gelten nur bis zum nächsten Rutschen → vor jedem Test mit Feder erst beheben, danach Winkel neu messen.
- **Vorschlag A (empfohlen):** Kunststoff-Hebel aus dem Servo-Beutel (25 Zähne) verwenden, unnötigen Arm absägen, Loch bei 14,0 mm auf Ø3,2. Vorher messen: Höhe auf der Welle (Kit vs. gedruckt, CAD 6,4 mm), Lochabstände, Armdicke → CAD-Prüfung.
- **Vorschlag B (Notlösung):** gedruckten Hebel mit 2K-Epoxid auf die Welle kleben (kaum lösbar; Epoxid darf nicht zwischen Welle und Gehäuse).
- Frage 0,4 s beantwortet: Servo ≈ 0,12 s für 46° ohne Last (Datenblatt ≈ 0,15 s/60°) → ≈ 3-fache Reserve; erst ändern, wenn Leerschüsse es zeigen.
- Bild: Servohebel_rutscht_Loesung.jpg.

## 12.10.2026, 21:50 Uhr – Pflicht-Erinnerung erledigt
- Jonathan: Gewindestift M3×5 der Tilt-Kupplung ist mit Schraubensicherung gesichert. Erinnerung entfällt.

## 12.10.2026, 22:11 Uhr – Servohebel neu mit 25 Zähnen (CAD), Bullseye-Winkel
- Servohebel_Riegel im CAD mit Innenverzahnung 25 Z (Lücken Ø5,9, Spitzen Ø5,3, Einführfase) – Details im Mechanik-Montageprotokoll. Nicht gespeichert. Bild Servohebel_25Z_Druck_Montage.jpg.
- Nach dem Wechsel des Hebels: Winkel neu suchen (halten, auslösen, Wand-Grenze), dann Sketch Zeile 54/55 anpassen und hochladen. Die Werte 114/160 gelten nicht mehr.
- Bullseye-Schätzung (Basis-Unterseite 147,3 cm laut Jonathan, Dartspitze aus CAD 19,0 cm darüber bei Tilt 0°, Abstand 2,37 m angenommen): Abschuss ≈ 1,69 m, Tilt ≈ 7,4° über waagrecht → nach home: pa 5.5, ta 9.6 (Bereich 9,3–10,6 je nach v). 1° ≈ 4 cm an der Scheibe.
- Erste Schüsse geplant für 13.10.2026.

## 13.10.2026, 11:49 Uhr – Servohebel 25 Z: grösstes Loch passt; Riegelfeder zu stark
- Jonathan: Von den 3 gedruckten Servohebeln passt der mit dem grössten Loch = **X-Y-Lochkompensation +0,10 mm** (0,12 mm Fine, 4 Wände, 100 %, Aussenwand 30 mm/s, ohne Stützen).
- Riegelfeder laut Jonathan zu stark → Hebel wird neu gedruckt (gleiche Einstellungen), Feder wird gekürzt. Empfehlung: frei 24 → ≈ 21–22 mm, in ½-Windung-Schritten, frei bleiben muss > 19,45 mm (Einbaulänge). Test: Bolzen schnappt von selbst ganz nach vorne und rastet beim Spannen ein.
- Notfallplan: Kit-Teile werden fotografiert (Kit-Hebel als Ersatz).

## 13.10.2026, 12:41 Uhr – Neue Servowinkel nach Hebel- und Federwechsel
- Riegelfeder durch eine Kugelschreiber-Feder ersetzt (Jonathan). Kit-Hebel: ein Arm abgesägt (Masse/Foto noch offen).
- Jonathan hat im Sketch eingetragen: **SERVO_HALTEN = 125**, **SERVO_AUSLOESEN = 150** (Weg 25°). Welcher Hebel montiert ist (gedruckt 25 Z oder Kit), noch nicht bestätigt.
- Hinweis: 25° bei Hebelradius ≈ 14 mm ergeben grob 5–6 mm Bolzenweg, abzüglich Reserve im Langloch; Bolzen greift 4,5 mm in den Schlitten → bei w 150 prüfen, dass die Bolzenspitze ganz aus dem Kanal ist (bündig mit der Wand oder dahinter), sonst Auslösewinkel erhöhen.
- Werte noch nicht im Repo; Prompt an den Steuerungs-Chat mit 125/150 statt 114/160.

## 13.10.2026, 19:09 Uhr – Abgleich mit dem Repo (main, Commit ffc2299)
- Steuerungs-Chat hat umgesetzt: Servo 125/150 im Sketch (Simulator liest die Werte aus dem Sketch), Konsole sperrt w < 100, Hochladen mit `.\steuerung.cmd hochladen`, Pan 200/200, Pan-Mitte 12°, Bereich 1–18°, Motoren stromlos nach dem Schuss, Ruck 13,3°.
- Echte Schüsse am 13.10. (Basis 1473 → 823 mm, 90 g vorne), Pan-Plattform lose → siehe `claude/Projektstand_2026-10-13.md`.
- Widerspruch: Basis «dauerhaft 1473 mm» (Jonathan im Elektronik-Chat) vs. 823 mm im Repo → 823 mm gilt.
