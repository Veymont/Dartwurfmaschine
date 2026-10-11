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

## Protokoll der Installationen

| Datum | Was | Version | Warum | Lizenz | Wie |
|---|---|---|---|---|---|
| 11.10.2026 | pyserial | 3.5 (neueste Version) | Verbindung PC ↔ Arduino über USB, Standardbibliothek dafür in Python | BSD-3-Clause | `uv run --with pyserial==3.5`, ca. 90 kB, im uv-Zwischenspeicher |
| 11.10.2026 | Python-Umgebung `.venv` im Arbeitsordner der Steuerung | Python 3.12.15 | Tests und Programm der Steuerung laufen lassen | – | von uv beim ersten `uv run` angelegt, Pakete aus dem Zwischenspeicher, nichts Neues heruntergeladen |
