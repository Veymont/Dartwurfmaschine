# Dartwurfmaschine

> **Hinweis: Dieses Projekt ist vibe-coded.** Den gesamten Code und die
> Dokumentation in diesem Repository hat die KI Claude (Anthropic) für mich
> geschrieben. Ich habe kaum Programmiererfahrung. Mein Teil ist, die Ziele
> und Anforderungen vorzugeben, die vorgeschlagenen Entscheide zu prüfen und
> freizugeben, die Daten zu beschaffen und aufzunehmen und die Ergebnisse zu
> testen. Wo die Dokumentation «ich» schreibt, ist das aus meiner Sicht als
> Projektverantwortlicher formuliert.

Software für meine Dartwurfmaschine (Maturaarbeit). Sie besteht aus zwei
Teilen:

- **Kamera-Treffererkennung** (bisher im Hauptordner, wird nach `Kamera/`
  verschoben): erkennt die Dartscheibe im Kamerabild, bestimmt nach jedem
  Wurf, wo der Dart steckt, und gibt die Abweichung zum Ziel relativ zur
  Scheibe aus.
- **Steuerung** ([Steuerung/](Steuerung/README.md), im Aufbau): stellt die
  Maschine mit dieser Abweichung über einen Arduino neu ein.

## Schnellstart

Einrichtung siehe [docs/Einrichtung.md](docs/Einrichtung.md). Danach im
Projektordner:

```powershell
uv sync
uv run python -m pytest
uv run python -m dartvision demo --anzeigen
```

## Dokumentation

- [Plan](docs/Plan.md)
- [So funktioniert die KI](docs/So-funktioniert-die-KI.md)
- [Modellversionen: wie sich das KI-Modell entwickelt](docs/Modelle.md)
- [Verbesserungsplan: sicherere Punkte, Felder und Spitzen](docs/Verbesserungsplan.md)
- [Datenaufnahme: eigene Bilder aufnehmen und annotieren](docs/Datenaufnahme.md)
- [Einrichtung unter Windows](docs/Einrichtung.md)
- [Grenzen: was geprüft ist und was nicht](docs/Grenzen.md)
- [Quellen und Lizenzen](docs/Quellen.md)
- [Übergabe und Stand der Arbeit](UEBERGABE.md)
