# Abschuss in Zeitlupe: Bewegung des Rohrs (13.10.2026)

> **ECHTE MESSUNG** an der Maschine, aus einem Handyvideo. Keine Simulation.

- **Aufnahme:** von mir mit einem Samsung-Handy in Zeitlupe (120 Bilder pro
  Sekunde, Wiedergabe mit 30 Bildern pro Sekunde), von der Seite, aus der
  Hand. Erster gefilmter Abschuss mit der Aufstellung zuhause (Basis 1473 mm),
  Tilt 9.9° ab Klick. Der Dart flog etwa 60 cm über das Bull an die Wand.
- **Originalvideo:** auf meinem PC, `Documents\videos Dartwurf\20261013_131818~2.mp4`
  (107 Bilder, 3840 × 2160, zusammengeschnitten). Nicht im Repository (zu gross).
- **Auswertung:** Claude, mit OpenCV. In jedem Bild wird das orange Rohr
  über seine Farbe gefunden und eine Gerade hindurchgelegt (`cv.fitLine`).
  Gemessen wird der Winkel **im Bild**, relativ zum Mittel der 8 Bilder vor dem
  Auslösen.
- **Grenzen der Messung:** Die Kamera steht schräg zur Schussrichtung, der
  Winkel im Bild ist deshalb nicht genau der echte Winkel (Perspektive), die
  Grössenordnung und der zeitliche Verlauf stimmen aber. Die Zeitachse setzt
  120 Bilder pro Sekunde voraus. Das Handy war nicht fest montiert.

## Ergebnis

![Winkel des Rohrs](rohrwinkel.png)

| Zeitpunkt | Neigung gegenüber vorher (im Bild) |
|---|---|
| vor dem Auslösen | 0° (ruhig) |
| 17–25 ms nach dem Auslösen (Dart verlässt gerade das Rohr) | **+5.9°** (nach oben) |
| ca. 100 ms | −5.6° (nach unten durchgeschwungen) |
| danach | gedämpfte Schwingung, etwa 8 pro Sekunde (Periode ca. 125–150 ms) |
| nach 0.8 s | −1.8° (Schlitten vorne, Feder entspannt) |

![Bilder](bilder.jpg)

## Was das bedeutet

1. Das Rohr kippt **während der Dart noch darin ist** um etwa 6° nach oben.
   Damit fliegt der Dart steiler weg als eingestellt. Bei etwa 41 mm pro Grad
   erklärt das allein etwa 20–25 cm der 60 cm. Den Rest erklären vermutlich
   eine höhere Geschwindigkeit als die angenommenen 10 m/s (ein schnellerer
   Dart fällt weniger) und die Perspektive der Messung.
2. Die Bewegung ist eine **Schwingung**, kein einmaliges Springen: Die Kette
   von der Gewindestange über Mutterblock, Langloch und Hebel bis zum Rohr
   wirkt wie eine Feder (Spiel und Elastizität der gedruckten Teile).
3. Ursache des Kippens: Die Feder drückt den Schlitten nach vorne und das Rohr
   gleich stark nach hinten. Diese Kraft greift **oberhalb der Tilt-Achse** an
   und dreht die Front deshalb nach oben. Wenn der Schlitten vorne in den
   Puffer schlägt, dreht ein Stoss nach vorne die Front wieder nach unten.
4. Vor dem Schuss (Schlitten hinten, Feder gespannt) steht das Rohr etwa 1.8°
   höher als danach (Schlitten vorne). Auch das zeigt Spiel oder Elastizität.

Werte pro Bild: `winkel.csv` (Semikolon, Excel).

## Video 2: Schuss 2 (Basis 82.3 cm, 100 g Gewicht vorne)

- **Aufnahme:** `Documents\videos Dartwurf\20261013_163048~2.mp4` (103 Bilder,
  1920 × 1080), von **hinten links**, die Leiter verdeckt einen kleinen Teil.
  Treffer: Einfach 20, 77 mm über dem Bull.
- **Auswertung:** rote Pixel der Führung (alle Teilstücke zusammen, robuste
  Gerade `cv.DIST_HUBER`). Die Drehung des Handys wurde aus dem ruhigen
  Hintergrund bestimmt (optischer Fluss) und abgezogen; sie war kleiner als
  0.1°. Werte: `winkel_video2.csv`.

![Video 2](rohrwinkel_video2.png)

- Zeitlupe mit **240 Bildern pro Sekunde** (Angabe von mir; Video 1 hatte
  120), also ca. 4.2 ms pro Bild.
- Beim Abschuss kippt die Führung innert ca. 12 ms **nach oben** (+2.1° im
  Bild), danach schwingt sie stärker **nach unten** (−5.7° nach ca. 115 ms)
  und schwingt **langsamer** nach: eine Schwingung dauert ca. 200 ms (etwa 5
  pro Sekunde, Video 1: etwa 8 pro Sekunde). Das passt dazu, dass vorne jetzt
  100 g mehr Masse sitzen (mehr Masse = langsamere Schwingung); auch die neue
  Unterlage (Leiter statt Tisch) kann mitspielen.
- **Die Winkel sind nicht direkt mit Video 1 vergleichbar:** Von hinten
  gesehen zeigt die Führung fast vom Handy weg, der Winkel im Bild ist stark
  verzerrt (und hängt auch von Pan ab). Dass +2.1° kleiner ist als +5.9° in
  Video 1, heisst also nicht sicher, dass das Gewicht den Ruck verkleinert
  hat; Schuss 2 landete sogar ca. 8 cm höher als gerechnet. Für einen
  sauberen Vergleich: von der Seite filmen wie Video 1.
