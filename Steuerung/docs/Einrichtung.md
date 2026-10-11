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

Das Fenster füllt den Bildschirm (Grösse wird beim Start gemessen). Links das
Kamerabild mit der **Projektion**: Fadenkreuz = Ziel, Punkt = wo der Dart im
Mittel landen wird, Kreis = Bereich, in dem etwa 86 % der Würfe landen.
Graue Punkte sind frühere Treffer, der grüne der letzte. Rechts:

- Phase, Ziel, Stellung der Achsen, erwarteter Treffer
- letzter Wurf und was die Maschine daraus gelernt hat
- **Statistik**: Würfe, Treffer im Zielfeld (beim Bull zählen inneres und
  äusseres Bull), mittlerer Abstand der letzten 10, beste Serie, Streuung
- **Flugbahn** von der Seite: Abschusswinkel, Geschwindigkeit (aus dem
  Modell zurückgerechnet), Flugzeit

**Kein Dart erkannt:** Findet die Kamera den Dart auch nach drei Bildern
nicht, erscheint ein grosser roter Hinweis. Leertaste = nochmals schiessen
mit der gleichen Einstellung, M = nochmals messen.

**Schrittverlust-Wächter:** Alle 10 Würfe fährt Pan kurz an den
Endschalter und misst, um wie viele Schritte der Zähler danebenlag. Nach einem
Ausreisser werden Pan und Tilt sofort so kontrolliert. Die Ergebnisse stehen
in der Seitenleiste und in `kontrollen.csv`. Das braucht den Sketch vom
11.10.2026 (siehe `Steuerung/arduino/README.md`).

| Taste | Wirkung |
|---|---|
| Leertaste | Auslösen: Countdown 3 s, jede Taste bricht ab |
| Mausklick ins Bild | neues Ziel (gilt nach den Probeschüssen) |
| M | nochmals messen (nach «Kein Dart erkannt») |
| X oder Esc | Not-Stopp (danach Leertaste = weitermachen) |
| V oder Klick auf das Lautsprecher-Symbol | Ton und Ansage aus/ein (rot durchgestrichen = aus) |
| F | Vollbild ein/aus |
| K | neu kalibrieren (Referenzschuss + Probeschüsse) |
| Q | beenden |
| Notbehelf: Pfeile, A/D/W/S | Achsen von Hand (Pfeile fein, Buchstaben 1°) |
| Notbehelf: H | Referenzfahrt von Hand |

Pro Sitzung entsteht in `Steuerung\sitzungen\<Datum>_maschine\`:

- `wuerfe.csv`: ein Wurf pro Zeile mit Pan/Tilt (Grad und Schritte),
  Treffer, Ziel, Abweichung, Phase, Vorhersage und Korrektur
- `modell.json`: das gelernte Modell (A, b, Streuung) und die Physik-Werte
- `kontrollen.csv`: Ergebnisse des Schrittverlust-Wächters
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

## Streuungstest und gemerkte Kalibrierung

```powershell
uv run --with pyserial==3.5 python -m dartcontrol maschine --streuungstest 10
```

- `--streuungstest 10`: Zuerst schiesst die Maschine 10 Mal mit genau
  derselben Einstellung, ohne zu korrigieren. Daraus berechnet sie die
  Streuung (σx, σy), gespeichert in `streuung.json`. Die Würfe zählen danach
  als Referenzschuss, dann geht es normal weiter. Die Streuung ist eine
  Eigenschaft der Maschine (Feder, Riegel, Dart): einmal messen, wieder nach
  Änderungen an der Mechanik.
- Nach der Kalibrierung speichert das Programm das Gelernte in
  `Steuerung\pc\kalibrierung.json`. Beim nächsten Start braucht es nur einen
  Referenzschuss, keine Probeschüsse. Mit Taste K oder `--neu-kalibrieren`
  fange ich von vorne an (nach Umbauten an der Mechanik).

## Grafiken für die Arbeit

```powershell
uv run --with pyserial==3.5 --with matplotlib==3.11.2 python -m dartcontrol auswertung
```

Wertet die neueste Sitzung aus (oder einen Ordner, den ich angebe) und
speichert in `<Sitzung>\auswertung\`: `lernkurve.png` (Abstand zum Ziel pro
Wurf), `trefferbild.png` (alle Treffer auf der Scheibe), `modell.png`
(Physik gegen gelernt), `streuung.png` (nach einem Streuungstest) und
`zusammenfassung.txt`.

```powershell
uv run --with pyserial==3.5 --with matplotlib==3.11.2 python -m dartcontrol trichter --wandern 1.5
```

Simuliert das Trichterexperiment und speichert die Grafik in
`Steuerung\docs\bilder\trichterexperiment.png` (Erklärung in
[Korrekturrechnung.md](Korrekturrechnung.md), Abschnitt 6). Mit
`--streuung 9` setze ich die gemessene Streuung meiner Maschine ein.

## Protokoll der Installationen

| Datum | Was | Version | Warum | Lizenz | Wie |
|---|---|---|---|---|---|
| 11.10.2026 | pyserial | 3.5 (neueste Version) | Verbindung PC ↔ Arduino über USB, Standardbibliothek dafür in Python | BSD-3-Clause | `uv run --with pyserial==3.5`, ca. 90 kB, im uv-Zwischenspeicher |
| 11.10.2026 | Python-Umgebung `.venv` im Arbeitsordner der Steuerung | Python 3.12.15 | Tests und Programm der Steuerung laufen lassen | – | von uv beim ersten `uv run` angelegt, Pakete aus dem Zwischenspeicher, nichts Neues heruntergeladen |
| 11.10.2026 | matplotlib (mit 11 Hilfspaketen) | 3.11.2 | Grafiken für die Arbeit (Trichterexperiment, Auswertung) | Matplotlib-Lizenz (PSF-basiert) | `uv run --with matplotlib==3.11.2`, aus dem uv-Zwischenspeicher, nur für die Grafik-Befehle nötig |
