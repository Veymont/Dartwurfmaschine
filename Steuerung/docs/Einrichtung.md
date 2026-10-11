# Einrichtung der Steuerung

## Was es braucht

- Die Python-Umgebung des Kamerateils (Einrichtung siehe
  [docs/Einrichtung.md im Hauptordner](../../docs/Einrichtung.md)). Die
  Steuerung benutzt sie mit, weil sie später die Kamera-KI aufruft.
- Zusätzlich **pyserial 3.5** für die Verbindung zum Arduino. Das lädt uv beim
  ersten Aufruf mit `--with pyserial==3.5` selbst herunter und legt es in
  seinen Zwischenspeicher. Am Kamerateil ändert sich dadurch nichts.
- Arduino per USB am PC. **Der serielle Monitor der Arduino IDE muss
  geschlossen sein**, denn immer nur ein Programm kann den COM-Port benutzen.

## Befehle

Alle Befehle starte ich in PowerShell im Ordner `Steuerung\pc`:

```powershell
cd Steuerung\pc
uv run --with pyserial==3.5 python -m dartcontrol ports
uv run --with pyserial==3.5 python -m dartcontrol verbinden
uv run --with pyserial==3.5 python -m dartcontrol konsole
uv run --with pyserial==3.5 python -m pytest -q
```

- `ports` zeigt alle COM-Ports und markiert den Arduino.
- `verbinden` findet den Arduino selbst, fragt den Status ab und **fährt
  nichts**.
- `konsole` funktioniert wie der serielle Monitor: Ich tippe Befehle wie `s`,
  `home` oder `pa 5.5`. Bei `r` und `w` fragt das Programm vorher nach, weil
  diese Befehle den Riegel bewegen. `q` beendet die Konsole, Strg+C schickt
  den Not-Stopp `x`.
- Mit `--simulation` antwortet ein Simulator statt des Arduino. Damit kann ich
  alles ohne Maschine ausprobieren.
- Mit `--port COM5` wähle ich den Port von Hand, falls die automatische Suche
  nicht klappt.

Jeder Aufruf schreibt ein Protokoll der Verbindung nach
`Steuerung\sitzungen\<Datum>_<Befehl>\seriell.log`.

## Das Maschinenfenster

```powershell
uv run --with pyserial==3.5 python -m dartcontrol maschine
```

Es öffnet ein Fenster mit dem Kamerabild. **Die Maschine macht alles selbst:**

1. Beim Start fährt sie die Referenzfahrt, falls sie noch nicht referenziert
   ist. **Achtung: Die Achsen bewegen sich gleich nach dem Start.**
2. Sie zielt selbst: zuerst der **Referenzschuss aufs Bull** (Startwerte aus
   der Physik), dann **vier Probeschüsse** rund ums Bull, danach aufs Ziel.
   Ziel ist das Bull oder der Punkt, den ich mit der Maus ins Kamerabild
   klicke.
3. Ich lade, spanne und drücke die **Leertaste**:
   - Die Kamera prüft, ob noch ein Dart in der Scheibe steckt. Wenn ja,
     erscheint eine Warnung, ausgelöst wird trotzdem.
   - Countdown 3 s, **jede Taste bricht ab**. Dann löst die Maschine aus.
   - Nach 1.5 s misst die Kamera den Treffer, die Maschine lernt daraus und
     fährt sofort auf die neue Position.
4. Ich ziehe den Dart und lade den nächsten.

Im Bild zeigt die **Projektion**: Fadenkreuz = Ziel, Punkt = wo der Dart im
Mittel landen wird, Kreis = Bereich, in dem etwa 86 % der Würfe landen.
Graue Punkte sind frühere Treffer, der grüne der letzte.

| Taste | Wirkung |
|---|---|
| Leertaste | Auslösen: Countdown 3 s, jede Taste bricht ab |
| Mausklick ins Bild | neues Ziel (gilt nach den Probeschüssen) |
| X oder Esc | Not-Stopp |
| Q | beenden |
| Notbehelf: Pfeile, A/D/W/S | Achsen von Hand (Pfeile fein, Buchstaben 1°) |
| Notbehelf: H | Referenzfahrt von Hand |

Pro Sitzung entsteht in `Steuerung\sitzungen\<Datum>_maschine\`:

- `wuerfe.csv`: ein Wurf pro Zeile mit Pan/Tilt (Grad und Schritte),
  Treffer, Ziel, Abweichung, Phase, Vorhersage und Korrektur
- `modell.json`: das gelernte Modell (A, b, Streuung) und die Physik-Werte
- `kamera\`: CSV-Datei des Kamerateils, Kontrollbilder (`bilder\`) und
  Originalbilder (`roh\`)
- `seriell.log`: alles, was zwischen PC und Arduino hin und her ging

Optionen:

- `--simulation`: **alles simuliert**, Arduino und Würfe auf einer
  gezeichneten Scheibe (ohne Maschine, ohne Webcam). Die simulierte
  Maschine ist absichtlich anders als die Physik-Schätzung, damit man sieht,
  wie die Steuerung lernt. `--seed 1` macht den Ablauf wiederholbar.
- `--sim-arduino`: nur der Arduino ist simuliert, die Webcam ist echt.
- `--ohne-kamera`: nur die Maschine, keine Messung.
- `--port COM5`: COM-Port von Hand.

Die KI läuft standardmässig auf dem Prozessor (`config/prozessor.yaml` des
Kamerateils, Modell v8, ca. 0.9 s pro Messung). Wo die Modelle liegen, steht
in `Steuerung\pc\lokal.yaml` (nur auf diesem PC, nicht im Repository):

```yaml
camera:
  model_dir: C:/Users/mr_st/Dartwurfmaschine/modelle
```

## Protokoll der Installationen

| Datum | Was | Version | Warum | Lizenz | Wie |
|---|---|---|---|---|---|
| 11.10.2026 | pyserial | 3.5 (neueste Version) | Verbindung PC ↔ Arduino über USB, Standardbibliothek dafür in Python | BSD-3-Clause | `uv run --with pyserial==3.5`, ca. 90 kB, im uv-Zwischenspeicher |
| 11.10.2026 | Python-Umgebung `.venv` im Arbeitsordner der Steuerung | Python 3.12.15 | Tests und Programm der Steuerung laufen lassen | – | von uv beim ersten `uv run` angelegt, Pakete aus dem Zwischenspeicher, nichts Neues heruntergeladen |
