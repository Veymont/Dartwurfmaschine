# Dartwurfmaschine

Kamera-Treffererkennung für meine Dartwurfmaschine (Maturaarbeit).

Das Programm erkennt die Dartscheibe im Kamerabild, bestimmt nach jedem Wurf,
wo der Dart steckt, und gibt die Abweichung zum Ziel relativ zur Scheibe aus.

## Schnellstart

Einrichtung siehe [docs/Einrichtung.md](docs/Einrichtung.md). Danach im
Projektordner:

```powershell
uv sync
uv run pytest
uv run python -m dartvision demo --anzeigen
```

## Dokumentation

- [Plan](docs/Plan.md)
- [So funktioniert die KI](docs/So-funktioniert-die-KI.md)
- [Datenaufnahme: eigene Bilder aufnehmen und annotieren](docs/Datenaufnahme.md)
- [Einrichtung unter Windows](docs/Einrichtung.md)
- [Grenzen: was geprüft ist und was nicht](docs/Grenzen.md)
- [Quellen und Lizenzen](docs/Quellen.md)
- [Übergabe und Stand der Arbeit](UEBERGABE.md)
