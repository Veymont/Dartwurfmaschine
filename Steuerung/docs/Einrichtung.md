# Einrichtung der Steuerung

## Was es braucht

- Die Python-Umgebung des Kamerateils im Ordner `Kamera` (Einrichtung siehe
  [Kamera/docs/Einrichtung.md](../../Kamera/docs/Einrichtung.md)). Die
  Steuerung benutzt sie mit, weil sie die Kamera-KI aufruft.
- Dazu **pyserial 3.5** (Verbindung zum Arduino) und **matplotlib 3.11.2**
  (Grafiken). Beides lädt uv beim ersten Start selbst und legt es in seinen
  Zwischenspeicher. Am Kamerateil ändert sich dadurch nichts.
- Arduino per USB am PC. **Der serielle Monitor der Arduino IDE muss
  geschlossen sein**, denn immer nur ein Programm kann den COM-Port benutzen.

## Starten

Alle Befehle starte ich in PowerShell im Ordner `Steuerung` mit der Datei
`steuerung.cmd`:

```powershell
cd C:\Users\mr_st\Dartwurfmaschine\.claude\worktrees\dartwurfmaschine-steuerung-ff77c6\Steuerung
.\steuerung.cmd maschine
```

Hinter `steuerung.cmd` steht dieser lange Befehl (falls ich ihn einmal von
Hand brauche, im Ordner `Steuerung\pc`):

```powershell
uv run --project ..\..\Kamera --with pyserial==3.5 --with matplotlib==3.11.2 python -m dartcontrol maschine
```

| Befehl | Was er macht |
|---|---|
| `.\steuerung.cmd maschine` | das Steuerungsfenster: zielt selbst, löst nach Countdown aus, misst, lernt |
| `.\steuerung.cmd maschine --streuungstest 10` | zuerst 10 Würfe mit gleicher Einstellung (misst die Streuung) |
| `.\steuerung.cmd maschine --ohne-kamera` | nur die Maschine, keine Messung (Trockentest) |
| `.\steuerung.cmd maschine --simulation` | alles simuliert, ohne Maschine und ohne Webcam |
| `.\steuerung.cmd verbinden` | Status des Arduino abfragen, **fährt nichts** |
| `.\steuerung.cmd konsole` | Befehle von Hand schicken wie im seriellen Monitor |
| `.\steuerung.cmd ports` | alle COM-Ports anzeigen, der Arduino ist markiert |
| `.\steuerung.cmd auswertung` | Grafiken und Kennzahlen der neuesten Sitzung nach `ergebnisse\` |
| `.\steuerung.cmd simulation` | eine ganze Sitzung automatisch simulieren, mit Auswertung |
| `.\steuerung.cmd trichter --wandern 1.5` | Trichterexperiment (Korrekturregeln im Vergleich) |
| `.\steuerung.cmd tests` | alle automatischen Tests |

Weitere Optionen: `--port COM5` (COM-Port von Hand), `--neu-kalibrieren`
(gespeicherte Kalibrierung nicht verwenden), `--sim-arduino` (Arduino
simuliert, Webcam echt), `--seed 1` (Simulation wiederholbar).

In der `konsole` tippe ich Befehle wie `s`, `home` oder `pa 5.5`. Bei `r` und
`w` fragt das Programm vorher nach, weil diese Befehle den Riegel bewegen.
`q` beendet die Konsole, Strg+C schickt den Not-Stopp `x`.

## Das Maschinenfenster

**Die Maschine macht alles selbst:**

1. Beim Start fährt sie die Referenzfahrt, falls sie noch nicht referenziert
   ist. **Achtung: Die Achsen bewegen sich gleich nach dem Start.**
2. Sie zielt selbst: zuerst der **Referenzschuss aufs Bull** (Startwerte aus
   der Physik), dann **vier Probeschüsse** rund ums Bull, danach aufs Ziel.
   Ziel ist das Bull oder der Punkt, den ich mit der Maus ins Kamerabild
   klicke. Mit einer gespeicherten Kalibrierung genügt der Referenzschuss.
3. Ich lade, spanne und drücke die **Leertaste**:
   - Die Kamera prüft, ob noch ein Dart in der Scheibe steckt. Wenn ja,
     erscheint eine Warnung, ausgelöst wird trotzdem.
   - Countdown 3 s mit Piepton, **jede Taste bricht ab**. Dann löst die
     Maschine aus.
   - Nach 1.5 s misst die Kamera den Treffer, die Stimme sagt das Feld an,
     die Maschine lernt daraus und fährt sofort auf die neue Position.
4. Ich ziehe den Dart und lade den nächsten.

Das Fenster füllt den Bildschirm (die Grösse wird beim Start gemessen). Links
das Kamerabild mit der **Projektion**: Fadenkreuz = Ziel, Punkt = wo der Dart
im Mittel landen wird, Kreis = Bereich, in dem etwa 86 % der Würfe landen.
Graue Punkte sind frühere Treffer, der grüne der letzte. Oben rechts im Bild
das Lautsprecher-Symbol. Rechts die Seitenleiste:

- Phase, Ziel, Stellung der Achsen, worauf die KI rechnet, erwarteter Treffer
- letzter Wurf mit Feld und Sicherheit (z. B. «T20 (62 % sicher)») und was die
  Maschine daraus gelernt hat; Warnungen der Kamera wie «Feld unsicher» oder
  «Kamera verrutscht?»
- **Statistik**: Würfe, Treffer im Zielfeld (beim Bull zählen inneres und
  äusseres Bull), mittlerer Abstand der letzten 10, beste Serie, Streuung
- **Flugbahn** von der Seite: Abschusswinkel, Geschwindigkeit (aus dem
  Modell zurückgerechnet), Flugzeit

**Kein Dart erkannt:** Findet die Kamera den Dart auch nach drei Bildern
nicht, erscheint ein grosser roter Hinweis. Leertaste = nochmals schiessen
mit der gleichen Einstellung, M = nochmals messen.

**Schrittverlust-Wächter:** Alle 10 Würfe fährt Pan kurz an den Endschalter
und misst, um wie viele Schritte der Zähler danebenlag. Nach einem Ausreisser
werden Pan und Tilt sofort so kontrolliert. Die Ergebnisse stehen in der
Seitenleiste und in `kontrollen.csv`. Das braucht den Sketch vom 11.10.2026
(siehe [arduino/README.md](../arduino/README.md)).

| Taste | Wirkung |
|---|---|
| Leertaste | Auslösen: Countdown 3 s, jede Taste bricht ab |
| Mausklick ins Bild | neues Ziel (gilt nach den Probeschüssen) |
| M | nochmals messen (nach «Kein Dart erkannt») |
| X oder Esc | Not-Stopp (danach Leertaste = weitermachen, die Maschine zielt neu) |
| V oder Klick auf das Lautsprecher-Symbol | Ton und Ansage aus/ein (rot durchgestrichen = aus) |
| C | Kamera bewusst umgestellt (Kamera-Wächter neu starten) |
| K | neu kalibrieren (Referenzschuss + Probeschüsse) |
| F | Vollbild ein/aus |
| Q | beenden |
| Notbehelf: Pfeile, A/D/W/S | Achsen von Hand (Pfeile fein, Buchstaben 1°) |
| Notbehelf: H | Referenzfahrt von Hand |

## Was gespeichert wird

Pro Sitzung in `Steuerung\sitzungen\<Datum>_maschine\` (nur auf dem PC):

- `wuerfe.csv`: ein Wurf pro Zeile mit Pan/Tilt (Grad und Schritte),
  Treffer, Feldsicherheit, Ziel, Abweichung, Phase, Vorhersage, Korrektur
- `modell.json`: das gelernte Modell (A, c, Streuung) und die Physik-Werte
- `sitzung.json`: Herkunft (Zeit, Modus echt/Simulation, Programmversion,
  Einstellungen)
- `streuung.json`, `kontrollen.csv`: Streuungstest und Schrittverlust-Wächter
- `kamera\`: CSV-Datei des Kamerateils, Kontrollbilder (`bilder\`) und
  Originalbilder (`roh\`)
- `seriell.log`: alles, was zwischen PC und Arduino hin und her ging

**Für die Arbeit** macht `.\steuerung.cmd auswertung` daraus Grafiken und
legt sie mit den Daten und einer `INFO.md` (woher die Zahlen stammen) in
`Steuerung\ergebnisse\<Sitzung>\` ab. Dieser Ordner kommt ins Repository.
Mit `--mit-bildern` kommen auch die Kontrollbilder der Kamera dazu. Siehe
[ergebnisse/README.md](../ergebnisse/README.md).

Die gelernte Kalibrierung steht in `Steuerung\pc\kalibrierung.json` (nur auf
diesem PC). Beim nächsten Start braucht es dann nur einen Referenzschuss.

## Kamera-KI

Die KI wählt selbst das schnellste Gerät (Grafikkarte über DirectML, sonst
Prozessor). Auf meinem PC mit der RTX 4090 dauert eine Messung etwa 0.13 s,
das Laden beim Start etwa 9 s. `config/prozessor.yaml` des Kamerateils
erzwingt den Prozessor (in `steuerung.yaml`: `camera.config`).

Wo die Modelle liegen: normalerweise in `Kamera\modelle`. Im Arbeitsordner
der Steuerung (Worktree) gibt es keine Modelle, deshalb steht in
`Steuerung\pc\lokal.yaml` (nur auf diesem PC):

```yaml
camera:
  model_dir: C:/Users/mr_st/Dartwurfmaschine/Kamera/modelle
```

## Protokoll der Installationen

| Datum | Was | Version | Warum | Lizenz | Wie |
|---|---|---|---|---|---|
| 11.10.2026 | pyserial | 3.5 (neueste Version) | Verbindung PC ↔ Arduino über USB, Standardbibliothek dafür in Python | BSD-3-Clause | `uv run --with pyserial==3.5`, ca. 90 kB, im uv-Zwischenspeicher |
| 11.10.2026 | Python-Umgebung `.venv` im Arbeitsordner | Python 3.12.15 | Tests und Programm der Steuerung laufen lassen | – | von uv beim ersten `uv run` angelegt, Pakete aus dem Zwischenspeicher. Seit dem Umzug des Kamerateils nicht mehr benutzt |
| 11.10.2026 | matplotlib (mit 11 Hilfspaketen) | 3.11.2 | Grafiken für die Arbeit (Trichterexperiment, Auswertung) | Matplotlib-Lizenz (PSF-basiert) | `uv run --with matplotlib==3.11.2`, aus dem uv-Zwischenspeicher |
| 11.10.2026 | Umgebung `Kamera\.venv` im Arbeitsordner (Pakete des Kamerateils, u. a. onnxruntime-directml) | laut `Kamera/uv.lock` | Kamera-KI für die Steuerung | siehe Kamera/docs/Quellen.md | `uv run --project ..\..\Kamera`, Pakete aus dem Zwischenspeicher |
