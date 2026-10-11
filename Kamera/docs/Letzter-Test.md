# Letzter Test: die Schlusszahl für die Arbeit

Mit diesem Testsatz messe ich, wie genau die Kamera an der Maschine wirklich
ist. Er wird **nie trainiert**. Nur so ist die Zahl ehrlich. Ausserdem
entscheidet er:

- ob Modell v8 oder v9 an die Maschine kommt,
- ob eine tiefere Sicherheitsschwelle für die Spitze mehr Würfe misst, ohne
  falsche Treffer,
- ob weisse Spitzen wirklich besser erkannt werden als schwarze.

Ordnername: `test_final`. Zeitbedarf: ca. 30–40 Minuten Aufnehmen, ca. 30
Minuten Annotieren.

## Was ich aufnehme

| Was | Anzahl |
|---|---|
| Würfe mit **weisser** Spitze | 20 |
| Würfe mit **schwarzer** Spitze | 20 |
| **Leere Scheibe** (ohne Dart) | 5, verteilt über die Aufnahme |
| Kamerapositionen | **eine**, die beste: so, wie die Kamera an der Maschine sitzen soll |

## 1. Vorbereiten

1. **Licht** wie später an der Maschine: normales Raumlicht, keine direkte
   Sonne auf der Scheibe, keine Spiegelungen.
2. **Kamera aufstellen** (Stativ oder Halterung, sie darf sich während der
   ganzen Aufnahme nicht bewegen):
   - **seitlich:** etwa 30° von links. Praktisch: ca. 80 cm vor der Scheibe
     und ca. 45 cm nach links (das gibt ca. 90 cm Abstand).
   - **Höhe:** Kamera 10–20 cm **unter** der Bullmitte, leicht nach oben
     geneigt.
   - **Abstand:** so, dass der Doppelring **45–50 % der Bildhöhe** füllt (das
     prüft der nächste Schritt).
   - Kein digitaler Zoom in der Logitech-Software.
3. **PowerShell öffnen** und in den Ordner `Kamera` wechseln:
   ```powershell
   cd C:\Users\mr_st\Dartwurfmaschine\Kamera
   ```
4. **Kamera prüfen:**
   ```powershell
   uv run python -m dartvision kamera
   ```
   Das Laden des Modells dauert ca. 10 Sekunden, dann erscheint das Fenster
   «Dartvision messen» (manchmal hinter anderen Fenstern, dann in der
   Taskleiste anklicken). Funktioniert `cd` nicht, geht es auch von überall
   mit dem ganzen Pfad:
   `uv run --directory C:\Users\mr_st\Dartwurfmaschine\Kamera python -m dartvision kamera`
   - Oben steht «Doppelring: …% der Bildhöhe». Ziel: **45–50 %**. Zu klein:
     Kamera näher stellen; zu gross: weiter weg.
   - Das gelbe Raster muss genau auf der Scheibe liegen.
   - Die Schärfe-Zahl sollte hoch sein. Der Fokus ist fest auf 0 eingestellt,
     das war bisher am schärfsten.
   - Mit `q` beenden.

## 2. Aufnehmen

```powershell
uv run python -m dartvision aufnehmen test_final --anzeige --farbe weiss
```

Es öffnet sich ein Fenster mit dem Live-Bild. Oben steht die Kameraposition
(1), die Spitzenfarbe und die Anzahl Bilder.

**Ablauf pro Wurf:**

1. Werfen. Es steckt immer nur **ein** Dart in der Scheibe.
2. Warten, bis der Dart ruhig steckt, und mich selbst aus dem Bild nehmen.
3. **Leertaste** drücken: Das Bild wird gespeichert.
4. Die getroffene Punktzahl eintippen, wie ich sie **selbst auf der Scheibe
   ablese** (nicht vom LCD, das bleibt aus), dann **Enter**. Beispiele: T20 =
   60, D16 = 32, Single-Bull = 25, Bull = 50. Weiss ich es nicht genau: **Esc**
   (ohne Angabe).
5. Dart herausziehen, nächster Wurf.

**Reihenfolge:**

1. 20 Würfe mit **weissen** Spitzen. Zwischendurch, z. B. nach jedem 8.
   Wurf, einmal die leere Scheibe aufnehmen: Dart ziehen, aus dem Bild gehen,
   Taste **`l`**.
2. Taste **`f`** drücken: Oben steht jetzt «Spitze: schwarz».
3. 20 Würfe mit **schwarzen** Spitzen, wieder mit ein paar leeren Bildern
   dazwischen. Am Schluss sollen es zusammen **5 leere Bilder** sein.
4. Mit **`q`** beenden.

**Hinweise:**

- Die Würfe dürfen über die ganze Scheibe verteilt sein, auch Doppel,
  Triple und Bull. Ein Dart, der nicht in der Scheibe stecken bleibt, wird
  nicht gespeichert.
- **Nicht `k` drücken**, es gibt nur eine Position. Hat sich die Kamera aus
  Versehen bewegt: `k` drücken und es mir sagen.
- Ein Fehler bei der Punktzahl ist kein Problem: Bildnummer und richtige
  Zahl notieren, ich korrigiere das.
- Unterbrechen geht jederzeit mit `q`. Derselbe Befehl macht später weiter
  (für Schwarz dann mit `--farbe schwarz`).

## 3. Annotieren (ohne Modell)

```powershell
uv run python -m dartvision annotieren daten\eigene\test_final --ohne-modell
```

**Beim ersten Bild: die 4 Scheibenpunkte anklicken.** Unten links zeigt eine
Skizze, welcher Punkt gesucht ist:

1. Grenze 5/20 (oben)
2. Grenze 17/3 (unten)
3. Grenze 8/11 (links)
4. Grenze 13/6 (rechts)

Jeweils auf die **Aussenkante des Doppelrings**, genau auf der
Segmentgrenze, also dort, wo der rote bzw. grüne Ring aufhört. Lieber einen
Hauch zu weit innen als aussen. Ist ein Punkt verdeckt: `x` (dann fragt das
Programm nach einem Ersatzpunkt). Rechtsklick nimmt den letzten Punkt zurück.
Das gelbe Raster muss danach genau auf der Scheibe liegen. Sonst `r` und
neu klicken. Die Punkte gelten für alle Bilder, weil die Kamera fest stand.

**Pro Bild: die Dartspitze anklicken**, also die Stelle, wo der Dart in die
Scheibe eintritt, und mit **Enter** speichern.

| Taste | Wirkung |
|---|---|
| Linksklick | Spitze setzen (nochmals klicken zum Verschieben) |
| Enter | speichern, nächstes Bild |
| `n` | leere Scheibe (kein Dart) |
| `z` oder `+` / `-` / `0` | hineinzoomen an der Maus / heraus / ganzes Bild |
| `b` | zurück zum vorherigen Bild |
| `s` | Bild überspringen |
| `r` | Scheibenpunkte neu anklicken |
| `q` | beenden (der Fortschritt bleibt gespeichert) |

Oben rechts vergrössert eine Lupe die Stelle unter der Maus. Die beim
Aufnehmen eingetippte Punktzahl wird als Hilfe angezeigt: Ein grüner Kreis
heisst, mein Klick passt zur Punktzahl, ein roter, dass er nicht passt (dann
genau hinschauen, oder die Eingabe war falsch).

## 4. Danach

Claude Bescheid geben, dass `test_final` fertig annotiert ist. Claude wertet
dann aus:

- v8 gegen v9, jeweils wie an der Maschine (sicherste Spitze pro Bild)
- weiss gegen schwarz
- falsche Treffer auf den leeren Bildern
- tiefere Sicherheitsschwelle (0.01 statt 0.05)

Das Ergebnis kommt in `docs/Modelle.md` als Schlusszahl für die Arbeit. Der
Ordner `test_final` bleibt ein Testsatz und wird nie trainiert.
