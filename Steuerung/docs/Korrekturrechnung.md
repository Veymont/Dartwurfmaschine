# Korrekturrechnung: wie die Maschine aus ihren Würfen lernt

**Stand 11. Oktober 2026:** Umgesetzt ist der Vorschlag A2 + B3+ (Abschnitt
5). Die Untergrenze g = 0.2 überprüfe ich, sobald die Streuung der echten
Maschine gemessen ist. Die Zahlen in den Abschnitten 1 bis 4 sind gerechnet,
nicht gemessen.

## 1. Das Problem

Nach jedem Wurf misst die Kamera, wo der Dart steckt: x nach rechts, y nach
oben, in mm, die Bullmitte ist (0, 0). Die Maschine hat zwei
Stellgrössen, den **Pan-Winkel** (links/rechts) und den **Tilt-Winkel**
(Neigung). Gesucht ist: Welche Winkel braucht es, damit der Dart im Ziel
landet?

Jeder Wurf weicht aus zwei Gründen vom Ziel ab:

- **Systematischer Fehler:** jedes Mal gleich, z. B. steht die Maschine
  leicht schief und trifft immer 2 cm zu weit links. Diesen Fehler kann ich
  durch Nachstellen entfernen.
- **Zufällige Streuung:** jedes Mal anders, z. B. wegen kleiner Unterschiede
  in Feder, Reibung, Dart und Riegel. Diese Streuung kann kein Nachstellen
  entfernen, weil ich vor dem Wurf nicht weiss, wie sie diesmal ausfällt.

Die Kamera sieht nur die Summe aus beidem. Die Korrekturrechnung muss also den
systematischen Teil vom zufälligen trennen. Sie besteht aus zwei Teilen:

- **Teil A, das Modell:** Welcher Treffer gehört zu welchen Winkeln? Damit
  kann ich jedes Feld direkt anpeilen.
- **Teil B, das Nachstellen:** Wie reagiere ich nach jedem Wurf auf die
  gemessene Abweichung?

## 2. Teil A: das Modell

### Physik als Ausgangspunkt

- **Pan:** Der Dart fliegt 2.37 m weit. Dreht die Plattform um 1°, landet er
  2370 mm × tan(1°) ≈ **41 mm** weiter seitlich.
- **Tilt:** Für die Wurfparabel gilt
  y = x · tan θ − g · x² / (2 · v² · cos² θ).
  Bei v ≈ 10 m/s und x = 2.37 m verschiebt 1° mehr Neigung den Treffer um etwa
  **41 mm** nach oben (40.8 mm beim Bull mit 7.7° über waagrecht in der
  Aufstellung zuhause, 41.9 mm bei 16.5°, also im ganzen nötigen Bereich
  fast gleich).
- **Geschwindigkeit:** Fliegt der Dart 1 % schneller (0.1 m/s), trifft er etwa
  6 mm höher. Das ist vermutlich die Hauptursache der Streuung in der Höhe.

Der Treffer verschiebt sich also ungefähr **linear**: doppelte
Winkeländerung, doppelte Verschiebung.

### Das lineare Modell

```
x = a11 · Pan + a12 · Tilt + b1
y = a21 · Pan + a22 · Tilt + b2
```

kurz: **Treffer = A · Winkel + b**

- a11 (Pan seitlich) und a22 (Tilt nach oben) sind je etwa 41 mm pro Grad.
  Das Vorzeichen von a11 hängt davon ab, in welche Richtung Pan dreht.
- a12 und a21 beschreiben eine **Kopplung**, z. B. wenn die Pan-Achse nicht
  ganz senkrecht steht und Pan den Treffer auch etwas in der Höhe verschiebt.
  Sie sind vermutlich klein. Das Modell erfasst sie trotzdem automatisch.
- **b** ist eine Verschiebung. Darin steckt alles, was ich nicht genau kenne:
  die wahre Geschwindigkeit, die Abschusshöhe, wie die Maschine dasteht.

Das sind 6 unbekannte Zahlen.

### Probewürfe und Methode der kleinsten Quadrate

Jeder Probewurf liefert bekannte Winkel und einen gemessenen Treffer, also
zwei Gleichungen. Drei Würfe an verschiedenen Stellen würden rechnerisch
reichen (6 Gleichungen für 6 Unbekannte). Wegen der Streuung nehme ich mehr
(etwa 10) und suche die Zahlen, bei denen die **Summe der quadrierten
Abweichungen** zwischen Modell und Messung am kleinsten ist. Das ist dieselbe
Idee wie eine Ausgleichsgerade, nur mit zwei Eingängen und zwei Ausgängen.
Rechnen lasse ich das mit `numpy.linalg.lstsq`.

- **Probewürfe weit auseinander:** Ich nehme ein Kreuz um das Bull (Pan ±2°,
  Tilt ±3°, also ca. ±8 cm und ±12 cm). Bei 1 cm Streuung und 12 cm Abstand
  verfälscht die Streuung die Steigung nur wenig. Lägen die Probewürfe nur
  1 cm auseinander, wäre die Steigung reiner Zufall.
- **Kontrolle:** Die Restabweichungen nach dem Ausgleich sollten etwa so gross
  sein wie die Streuung. Sind sie deutlich grösser, ist das Modell zu einfach
  (z. B. weil der Tilt-Hebel nicht linear ist) oder die Maschine hat Schritte
  verloren.

### Zielen

Für ein Ziel löse ich das Gleichungssystem nach den Winkeln auf:
**Winkel = A⁻¹ · (Ziel − b)**. Liegt das Ergebnis ausserhalb der Grenzen,
meldet das Programm, dass das Ziel nicht erreichbar ist. Pan kann nur in
Schritten von 0.225° fahren, das sind etwa 9.3 mm auf der Scheibe.

### Varianten für Teil A

| Variante | Vorteile | Nachteile |
|---|---|---|
| A1: ohne Modell, nur nachstellen («zu weit links → 1 Schritt nach rechts») | ganz einfach, keine Probewürfe | langsam, weiss nicht, *wie viel* es braucht; kann ein neues Feld nicht direkt anpeilen |
| **A2: lineares Modell aus Probewürfen (Vorschlag)** | gut erklärbar (Ausgleichsrechnung), wenige Probewürfe, erfasst Kopplungen, jedes Feld direkt anpeilbar | stimmt nur, solange sich die Maschine linear verhält (Tilt-Hebel nicht ganz) |
| A3: physikalisches Modell (Wurfparabel, Hebelgeometrie, Geschwindigkeit als Unbekannte) | Zahlen mit physikalischer Bedeutung, z. B. die Abschussgeschwindigkeit | aufwendig, braucht genaue Geometrie; Luftwiderstand und Flug des Darts schwer zu erfassen |
| A4: Tabelle aus vielen Probewürfen, dazwischen interpolieren | erfasst jede Nichtlinearität | braucht sehr viele Würfe (jeder Punkt mehrmals wegen der Streuung), in meiner Zeit nicht machbar |

Mein Plan: **A2**. Die Physik (41 mm pro Grad) dient als Startwert vor dem
ersten Probewurf und zur Erklärung. Zeigen die Restabweichungen eine
Krümmung, erweitere ich A2 um ein quadratisches Glied für Tilt.

**Wie schlimm sind Fehler in A?** Ein Fehler in A wirkt vor allem beim
Wechsel auf ein weit entferntes Ziel. Bei 10 % Fehler in A und einem Sprung
von 10 cm landet der erste Wurf etwa 1 cm daneben. Danach korrigiert Teil B.

## 3. Teil B: Nachstellen nach jedem Wurf

Nach jedem Wurf vergleiche ich den Treffer mit der Vorhersage des Modells:

```
e = Treffer − (A · tatsächlich angefahrene Winkel + b)
b_neu = b + g · e
```

Danach zielt die Maschine mit dem neuen b. Die Zahl **g** zwischen 0 und 1
sagt, wie stark ich dem letzten Wurf glaube.

### Warum nicht einfach voll korrigieren? Das Trichterexperiment

Angenommen, die Maschine ist schon perfekt eingestellt. Dann ist jede
Abweichung reiner Zufall. Korrigiere ich trotzdem voll (g = 1), verschiebe
ich das Ziel um den Zufallsfehler des letzten Wurfs. Der nächste Wurf hat
seinen eigenen Zufallsfehler dazu. Zwei Zufallsfehler addieren sich, und die
Streuung wird um den Faktor √2 ≈ 1.41 grösser.

Genau das zeigt das **Trichterexperiment** (von Lloyd S. Nelson, bekannt
gemacht durch W. Edwards Deming): Eine Murmel fällt durch einen Trichter auf
ein Ziel. Wer den Trichter nach jedem Fall um die letzte Abweichung
verschiebt, macht das Ergebnis schlechter als jemand, der ihn einfach
stehen lässt.

Allgemein gilt für die Streuung mit Nachstellen, wenn σ die Streuung der
Maschine ist:

**σ_gesamt = σ · √(2 / (2 − g))**

Dafür verschwindet ein systematischer Fehler schneller, je grösser g ist.
Nach n Würfen ist noch der Anteil (1 − g)ⁿ übrig.

| g | Streuung | Rest des systematischen Fehlers |
|---|---|---|
| 1 | 1.41 σ | sofort weg |
| 0.5 | 1.15 σ | nach 3 Würfen 13 % |
| 0.3 | 1.09 σ | nach 5 Würfen 17 % |
| 0.2 | 1.05 σ | nach 10 Würfen 11 % |
| 0 | 1.00 σ | bleibt ganz |

Es ist also ein **Abwägen zwischen schnell und ruhig**.

### Varianten für Teil B

| Variante | Vorteile | Nachteile |
|---|---|---|
| B1: volle Korrektur (g = 1) | am einfachsten, folgt echten Änderungen sofort | Streuung +41 %, die Maschine jagt dem Zufall hinterher |
| B2: fester Anteil (z. B. g = 0.3) | einfach, ruhig | ein grosser systematischer Fehler am Anfang braucht viele Würfe |
| B3: Mittelwert (g = 1/n: erster Wurf ganz, zweiter halb, dritter ein Drittel …) | statistisch beste Schätzung eines gleichbleibenden Fehlers; am Anfang schnell, später ruhig | wird mit der Zeit träge und folgt einem langsamen Wandern (Feder ermüdet, Maschine rutscht) kaum noch |
| **B3+: Mittelwert mit Untergrenze, g = max(1/n, 0.2) (Vorschlag)** | schnell am Anfang, ruhig danach, folgt langsamem Wandern | die Untergrenze muss ich wählen |
| B4: nach der Kalibrierung gar nicht mehr nachstellen | keine zusätzliche Streuung | Wandern und Modellfehler bleiben |
| B5: Totzone, nur bei grossen Abweichungen korrigieren (z. B. > 2σ) | reagiert nicht auf kleinen Zufall | kleine systematische Fehler bleiben; Schwelle muss ich wählen |
| B6: Kalman-Filter | berechnet g bestmöglich aus Streuung und Wandern | schwerer zu erklären, braucht eine Schätzung, wie schnell die Maschine wandert. B3+ ist eine vereinfachte Form davon. |

### Sonderfälle

- **Kein Dart gefunden:** keine Korrektur, weil keine Information.
- **Ausreisser:** Eine Abweichung, die viel grösser ist als die Streuung
  (z. B. > 3σ), ist entweder ein Messfehler oder ein Schrittverlust. Das
  Programm korrigiert dann nicht blind, sondern meldet es und fragt:
  nochmals messen, Pan neu referenzieren oder trotzdem übernehmen.
- **Rundung bei Pan:** Die Vorhersage rechnet mit dem Winkel, den der
  Arduino *tatsächlich* angefahren hat. So landet der Rundungsfehler nicht
  fälschlich als Maschinenfehler in b.
- **Zielwechsel:** b gilt für die ganze Scheibe. Was die Maschine beim Bull
  lernt, hilft auch bei T20.
- **A nachlernen:** Möglich mit einer Ausgleichsrechnung über alle bisherigen
  Würfe. Mache ich aber erst, wenn es nötig ist.

### Was erreichbar ist

Die Korrektur entfernt nur den systematischen Fehler. Übrig bleiben:

- die Streuung der Maschine (die wichtigste Zahl, noch unbekannt)
- die Rundung bei Pan: bis ±4.7 mm, im Mittel etwa 2.7 mm
- der Messfehler der Kamera (Median etwa 1 mm), der über das Nachstellen
  mitwirkt
- die zusätzliche Streuung durch das Nachstellen (Tabelle oben)

## 4. Vorschlag und offene Entscheide

- Vorschlag: **A2 + B3+**, also ein lineares Modell aus Probewürfen und das
  Nachstellen mit dem Mittelwert, mindestens g = 0.2.
- Entscheiden werde ich, wenn ich die Streuung kenne (5 Würfe mit gleicher
  Einstellung, Montag). Vorher vergleiche ich die Varianten in einer
  Simulation mit erfundener Streuung. Die Grafik daraus kann in die Arbeit.

## 5. Umsetzung (11. Oktober 2026)

Mein Wunsch: Die Maschine soll alles selbst machen. Ich lade nur, spanne,
gebe den Schuss mit der Leertaste frei und ziehe den Dart wieder. So läuft
es jetzt (`dartcontrol/aiming.py`, `model.py`, `physics.py`):

1. **Startwerte aus der Physik:** In der Aufstellung zuhause (seit
   13.10.2026) liegt das Bull nur 0.04 m über dem Abschuss. Abschusswinkel
   fürs Bull 7.70° über waagrecht (bei 10 m/s), also Tilt ≈ 9.90° ab Klick,
   Pan 5.5° (Mitte). A aus der Physik: seitlich 41.4 mm pro Grad, Höhe
   40.8 mm pro Grad. (Vorher, mit Bull 0.23 m über dem Abschuss: 12.35°,
   Tilt 14.55°, Höhe 41.1 mm pro Grad.)
2. **Referenzschuss** immer aufs Bull. Danach kennt die Maschine b (wo der
   Dart bei den Startwinkeln landet).
3. **Vier Probeschüsse** auf Punkte rund ums Bull (80 mm rechts, 100 mm oben,
   80 mm links, 100 mm unten). Die Maschine zielt dabei schon mit dem
   jeweils besten Modell, deshalb bleiben die Probeschüsse auf der Scheibe.
   Nach jedem Schuss rechnet sie A und b neu (kleinste Quadrate).
4. **Physik als schwache Vorgabe:** Solange es wenige Würfe gibt, könnte die
   Ausgleichsrechnung A noch nicht bestimmen. Deshalb zieht eine schwache
   Vorgabe A zu den Physik-Werten hin (Ridge-Regression). Nach einem Wurf
   ist A also der Physikwert, nach fünf Würfen bestimmen die Messungen.
5. **Drehrichtung von Pan:** Die Physik weiss nicht, ob Pan nach rechts oder
   nach links dreht. Das Programm liest es aus den Würfen ab: Wandert der
   Treffer bei mehr Pan klar in die andere Richtung als angenommen, dreht
   es das Vorzeichen der Vorgabe um. Ohne das würde die Vorgabe die Schätzung
   auf die falsche Seite ziehen (in einem Test −33 statt −39 mm pro Grad).
6. **Zielen und Nachstellen (B3+):** Danach zielt die Maschine aufs Bull oder
   auf den Punkt, den ich ins Kamerabild klicke. Nach jedem Wurf gilt
   b ← b + g · Fehler mit g = max(1/n, 0.2). Die Probeschüsse zählen dabei
   mit, deshalb ist g nach der Kalibrierung gleich 0.2.
7. **Ausreisser** (mehr als 4 σ, mindestens 40 mm neben der Vorhersage):
   Beim ersten Mal wird nicht korrigiert, nur gewarnt. Kommt gleich danach
   wieder einer, hat sich wohl wirklich etwas verändert, und der Fehler wird
   ganz übernommen.
8. **Projektion («Aimbot»):** Das Fenster zeichnet ins Kamerabild, wo der
   Dart im Mittel landen wird, und einen Kreis mit Radius 2 σ. In einer
   zweidimensionalen Normalverteilung liegen etwa 86 % der Würfe in diesem
   Kreis. σ ist die Streuung plus die Unsicherheit des Modells: vor dem
   ersten Schuss gross (Physik geschätzt), danach immer kleiner.

**Beispiel aus der Simulation** (nicht die echte Maschine!): Die simulierte
Maschine dreht Pan absichtlich andersherum als angenommen, der erste Schuss
landet 6 cm zu hoch, Streuung 6 mm. Ergebnis: Probeschuss 1 sollte nach
rechts, flog nach links; ab Probeschuss 3 traf die Maschine ihre Ziele auf
wenige mm. Gelernt: A = [[−36.0, 1.1], [1.2, 43.4]] mm pro Grad (wahr:
[[−39.3, 1.5], [2.0, 44.4]]). Die 10 Würfe danach aufs Bull lagen im Mittel
weniger als 1 mm neben dem Bull, einzeln im Rahmen der Streuung.

## 6. Simulation: Trichterexperiment

Um die Regeln für das Nachstellen zu vergleichen, habe ich sie simuliert
(Befehl `trichter`, Datei `dartcontrol/funnel.py`): 4000 Sitzungen zu je 30
Würfen pro Regel. Der erste Wurf liegt 60 mm daneben, jeder Wurf streut mit
σ = 12 mm pro Richtung (geschätzt, die echte Streuung messe ich noch). Rechts
wandert die Maschine zusätzlich um 1.5 mm pro Wurf, z. B. weil die Feder
ermüdet.

![Trichterexperiment](../ergebnisse/trichterexperiment/trichterexperiment.png)

(Herkunft und Parameter: [ergebnisse/trichterexperiment/INFO.md](../ergebnisse/trichterexperiment/INFO.md))

Mittlerer Abstand zum Ziel ab Wurf 11:

| Regel | Maschine bleibt gleich | Maschine wandert |
|---|---|---|
| nie korrigieren (g = 0) | 61.2 mm | 65.0 mm |
| voll korrigieren (g = 1) | 21.2 mm | 21.3 mm |
| halb korrigieren (g = 0.5) | 17.3 mm | 17.5 mm |
| fest g = 0.2 | 16.0 mm | 17.3 mm |
| Mittelwert ohne Untergrenze (g = 1/n) | **15.4 mm** | 21.2 mm |
| **Mittelwert, mindestens 0.2 (unsere Regel)** | 15.8 mm | **17.1 mm** |
| Grenze: nur die Streuung (σ · √(π/2)) | 15.0 mm | 15.0 mm |

Was die Simulation zeigt:

- **Nie korrigieren** lässt den systematischen Fehler stehen.
- **Voll korrigieren** ist nach wenigen Würfen gut, bleibt dann aber bei
  21.2 mm, genau √2 = 1.41-mal so viel wie die reine Streuung (15.0 mm). Die
  Maschine jagt dem Zufall hinterher. Das ist die Aussage des
  Trichterexperiments.
- **Ein fester kleiner Anteil (g = 0.2)** ist ruhig, braucht aber am Anfang
  viele Würfe.
- **Der reine Mittelwert (1/n)** ist am besten, solange sich nichts
  verändert. Wandert die Maschine, wird er immer schlechter, weil er mit der
  Zeit kaum noch reagiert.
- **Unsere Regel** (Mittelwert, mindestens 0.2) ist in beiden Fällen unter
  den besten: am Anfang so schnell wie volle Korrektur, danach fast so gut
  wie die reine Streuung, und sie folgt einem Wandern.

Die Simulation bestätigt auch die Formel aus Abschnitt 3: Die automatischen
Tests (`tests/test_funnel.py`) prüfen, dass die simulierte Streuung bei
g = 1, 0.5 und 0.2 auf 3 % genau σ · √(2/(2 − g)) entspricht.

## Quellen

- Methode der kleinsten Quadrate in NumPy:
  [numpy.linalg.lstsq](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html)
- Trichterexperiment: W. Edwards Deming, *The New Economics for Industry,
  Government, Education*, MIT Press 1993. Das Experiment stammt von Lloyd S.
  Nelson.
- Wurfparabel ohne Luftwiderstand: Physik-Grundlagen (schiefer Wurf).
