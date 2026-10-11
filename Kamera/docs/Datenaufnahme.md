# Datenaufnahme: eigene Bilder aufnehmen, annotieren, nachtrainieren

Diese Anleitung gilt für Etappe 4. Dafür braucht es das Toledo-301 an der
Wand, eine Webcam und ein trainiertes Modell (`modelle/dartvision.onnx`).

Alle Befehle werden in PowerShell im Ordner `Kamera` eingegeben:

```powershell
cd C:\Users\mr_st\Dartwurfmaschine\Kamera
```

## 0. Vorher: schon mit Handyfotos testen

Auch ohne Webcam lässt sich prüfen, wie gut das Modell das Toledo-301
erkennt:

1. Mit dem Handy 10–20 Fotos der Scheibe machen, je mit einem steckenden
   Dart. Mal frontal, mal schräg (bis ca. 45°), aus 1–2 m Abstand.
2. Die Fotos in einen Ordner kopieren, z. B. `daten\handy`.
3. Auswerten:
   ```powershell
   uv run python -m dartvision messen --bilder daten\handy
   ```
4. Im Kontrollbild prüfen: Liegt das gelbe Raster auf der Scheibe? Sitzt das
   violette Kreuz auf der Eintrittsstelle des Darts?

## 1. Kamera aufstellen

Meine Kamera ist eine **Logitech StreamCam**: Full HD (1920×1080) mit bis zu
60 Bildern pro Sekunde, Blickwinkel 78° diagonal (etwa 70° horizontal und
43° vertikal), Autofokus von 10 cm bis unendlich, Stativhalterung im
Lieferumfang. Daraus ergibt sich ein **Abstand von etwa 0.7 bis 1.0 m**
zwischen Kamera und Scheibe: näher passt der Zahlenring nicht mehr ganz ins
Bild, weiter weg wird die Scheibe zu klein. (Gerechnet mit 34 cm
Doppelring-Durchmesser; nach dem Nachmessen des Toledo-301 prüfen.)

Beim Aufstellen hilft der Befehl:

```powershell
uv run python -m dartvision kamera
```

Er zeigt das Live-Bild mit dem erkannten Raster und meldet, wie viel der
Bildhöhe der Doppelring einnimmt. Mit `+` und `-` lässt sich der Fokus von
Hand einstellen. Dabei hilft die angezeigte **Schärfe**: eine Zahl, die
misst, wie stark die Kanten im Bereich der Scheibe sind. Je höher, desto
schärfer. Ich verstelle den Fokus in beide Richtungen, bis die Zahl am
grössten ist. Das Programm merkt sich, bei welchem Fokuswert das Bild am
schärfsten war, und nennt ihn beim Beenden. `e` öffnet den
Einstellungsdialog des Kameratreibers. Beim Beenden mit `q` zeigt das
Programm die aktuellen Werte. Den Fokuswert trage ich in
`config/standard.yaml` unter `camera: focus:` ein, damit die Kamera immer
gleich scharfstellt. Der Autofokus ist dort ausgeschaltet, weil er bei
Bewegungen und Vibrationen der Maschine ständig nachstellen würde.

- Webcam stabil befestigen (Stativ, Klemme).
- Für den Anfang seitlich und leicht erhöht, 30–45° schräg zur Scheibe.
- Die ganze Scheibe samt Zahlenring muss im Bild sein, möglichst gross.
  **Der Doppelring sollte mindestens 30 %, besser 40 % der Bildhöhe
  einnehmen.** Bei der StreamCam heisst das höchstens etwa 1.4 m Abstand,
  besser 1 m oder weniger. Je kleiner die Scheibe im Bild, desto ungenauer
  wird die Dartspitze (siehe «So funktioniert die KI», Abschnitt 9).
- Wenn möglich Autofokus und automatische Belichtung ausschalten.
- **Kein digitaler Zoom** in der Logitech-Software. Er schneidet nur einen
  Ausschnitt aus dem Bild und vergrössert ihn, ohne zusätzliche Details
  (der Sensor hat selbst nur Full HD). Das kann das Programm genauso gut
  selbst. Besser ist es, die Kamera näher an die Scheibe zu stellen: Dann
  hat die Scheibe wirklich mehr Bildpunkte. Ausserdem ist eine Einstellung
  in der Logitech-Software nicht in meiner Konfiguration festgehalten und
  fehlt auf einem anderen PC.

## 2. Aufnehmen

```powershell
uv run python -m dartvision aufnehmen sitzung1
```

Ein Fenster zeigt das Live-Bild. Bedienung:

| Taste | Wirkung |
|---|---|
| Leertaste | Bild speichern. Nach jedem Wurf drücken, wenn der Dart ruhig steckt. |
| `l` | Bild der leeren Scheibe speichern (ohne Dart). Ein paar davon pro Position sind nützlich. |
| `k` | **Neue Kameraposition.** Immer drücken, nachdem die Kamera umgestellt wurde. |
| `f` | **Spitzenfarbe umschalten** (schwarz/weiss). Die Farbe wird zu jedem Bild gespeichert, so lassen sich die Farben später getrennt auswerten. |
| `q` | beenden |

Innerhalb einer Sekunde speichert das Programm nur ein Bild, eine gedrückt
gehaltene Taste erzeugt also keine Doppel.

Es steckt immer nur **ein** Dart in der Scheibe: Nach dem Foto den Dart
herausziehen, dann der nächste Wurf.


Die Bilder landen in `daten\eigene\sitzung1\bilder`. Eine unterbrochene
Sitzung lässt sich mit demselben Namen fortsetzen.

### Spitzenfarbe

Ich habe schwarze und weisse Softtip-Spitzen. Beide kommen für die Maschine
in Frage. Deshalb nehme ich etwa die Hälfte der Bilder mit jeder Farbe auf
und trenne sie nach Sitzung, z. B. `sitzung1_schwarz` und `sitzung1_weiss`.
So lässt sich beim Testsatz vergleichen, bei welcher Farbe die KI die
Dartspitze besser findet. Diese Farbe nehme ich dann für die Maschine.
Die ersten 17 Handyfotos (`daten\handy`) sind mit **schwarzen** Spitzen.

### Wie viele Bilder?

| Stufe | Würfe | Hinweis |
|---|---|---|
| Schnelltest | ca. 20 | eine Kameraposition |
| Nachtrainieren | 50–150 | 3–5 Kamerapositionen (links, rechts, hoch, tief, nah, fern), verschiedenes Licht, Treffer über die ganze Scheibe verteilt |
| Testsatz | ca. 40 | **eigene Sitzung** (z. B. `testsatz`), nie zum Trainieren verwenden |

## 3. Annotieren

```powershell
uv run python -m dartvision annotieren daten\eigene\sitzung1
```

**Pro Kameraposition einmal:** die Scheibenpunkte. Das Modell schlägt sie vor,
das gelbe Raster zeigt das Ergebnis.

- Liegt das Raster genau auf der Scheibe: weiter mit der Dartspitze.
- Liegt es daneben: `r` drücken und die 4 Punkte anklicken. Unten links zeigt
  eine Skizze, welcher Punkt gerade gesucht ist:
  1. `cal_1`: Grenze 5/20 (oben)
  2. `cal_2`: Grenze 17/3 (unten)
  3. `cal_3`: Grenze 8/11 (links)
  4. `cal_4`: Grenze 13/6 (rechts)

  Jeweils auf die **Aussenkante des Doppelrings**, genau auf der
  Segmentgrenze: dort, wo der rote bzw. grüne Ring aufhört und das Schwarze
  beginnt. Der schwarze Ring mit Löchern ausserhalb gehört nicht mehr dazu.
  Lieber einen Hauch zu weit innen als aussen. Ein Rechtsklick nimmt den
  letzten Punkt zurück.

**Pro Bild:** die Dartspitze. Gemeint ist die Stelle, wo der Dart in die
Scheibe eintritt.

| Taste | Wirkung |
|---|---|
| Enter | Vorschlag (violettes Kreuz) ist richtig: speichern, nächstes Bild |
| Linksklick | Spitze neu setzen, danach Enter |
| `n` | kein Dart im Bild (leere Scheibe) |
| `r` | Scheibenpunkte neu anklicken (z. B. wenn die Kamera verrutscht ist) |
| `x` | beim Anklicken der Scheibe: Punkt nicht sichtbar, überspringen. Das Programm fragt dann nach einem Ersatzpunkt (Grenzen 18/4, 15/2, 7/16, 9/12 oder Bullmitte). Es braucht immer 4 Punkte. |
| `s` | überspringen |
| `b` | zurück |
| `z` oder `+` | hineinzoomen, an der Stelle des Mauszeigers (auch Mausrad) |
| `-` | herauszoomen |
| `0` | wieder das ganze Bild zeigen |
| `q` | beenden, der Fortschritt bleibt gespeichert |

Oben rechts zeigt eine Lupe den Bereich um den Mauszeiger fünffach
vergrössert.

Meldet das Programm «Kamera verrutscht?», ist die Scheibe im aktuellen Bild an
einer anderen Stelle als bei den vorherigen Bildern dieser Position. Dann `r`
drücken und die Punkte neu anklicken.

## 4. Eigenen Datensatz erstellen und nachtrainieren

Das lasse ich Claude erledigen. Zur Nachvollziehbarkeit die Befehle:

```powershell
uv run python -m dartvision datensatz --eigene daten\eigene\sitzung1 daten\eigene\sitzung2 --mit-deepdarts --val-anteil 0 --ziel datensaetze\v10
uv run python -m dartvision trainieren --daten datensaetze\v10\data.yaml --modell modelle\dartvision.pt --epochen 30 --batch 12 --geduld 0 --name v10x
uv run python -m dartvision exportieren --gewichte modelle\training\v10x\weights\last.pt
```

Beim Weitertrainieren nehme ich die **letzte Epoche** (`last.pt`), nicht
`best.pt`: `best.pt` ist das beste Modell auf den DeepDarts-Prüfbildern, und
das sagt wenig über mein Board aus.

Ausgewertet wird mit `auswerten`. Am Schluss zeigt es die Zahlen «wie an der
Maschine»: pro Bild nur die sicherste Spitze, aufgeteilt nach
Kameraposition und Spitzenfarbe, dazu falsche Treffer auf leeren Scheiben:

```powershell
uv run python -m dartvision auswerten --bilder daten\eigene\test_runde4\bilder
```

Neue Modellversionen trage ich in `config/modellversionen.yaml` ein. Danach
zeichnet dieser Befehl die Lernkurve über alle Versionen neu
(`docs/bilder/lernkurve.png`):

```powershell
uv run python -m dartvision lernkurve --messen
```

Nach neuen Annotationen wird auch die Durchschnittsscheibe für die
Feinanpassung des Rasters neu erzeugt (Testsätze sind absichtlich nicht
enthalten):

```powershell
uv run python -m dartvision vorlage
```

Pro annotiertem Bild entstehen zwei Trainingsbilder: ein Ausschnitt um die
Scheibe (wie die DeepDarts-Bilder) und das ganze Bild (für den ersten
Durchgang der Erkennung). Mit `--mit-deepdarts` lernt das Modell zusätzlich
weiter mit den DeepDarts-Bildern, damit es nicht vergisst, was es schon kann.
