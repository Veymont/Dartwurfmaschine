# Korrekturrechnung: wie die Maschine aus ihren Würfen lernt

**Stand 11. Oktober 2026: Vorschlag, noch nicht entschieden.** Die Zahlen
sind gerechnet, nicht gemessen. Sobald ich die Streuung der Maschine kenne,
entscheide ich und trage hier ein, was gewählt wurde und warum.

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
  **41 mm** nach oben (40.8 mm bei 8° und 41.9 mm bei 16.5° über waagrecht,
  also im ganzen nötigen Bereich fast gleich).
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

## Quellen

- Methode der kleinsten Quadrate in NumPy:
  [numpy.linalg.lstsq](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html)
- Trichterexperiment: W. Edwards Deming, *The New Economics for Industry,
  Government, Education*, MIT Press 1993. Das Experiment stammt von Lloyd S.
  Nelson.
- Wurfparabel ohne Luftwiderstand: Physik-Grundlagen (schiefer Wurf).
