# Kamera-Treffererkennung (dartvision)

> **Hinweis: Dieses Projekt ist vibe-coded.** Den gesamten Code und die
> Dokumentation in diesem Repository hat die KI Claude (Anthropic) für mich
> geschrieben. Ich habe kaum Programmiererfahrung. Mein Teil ist, die Ziele
> und Anforderungen vorzugeben, die vorgeschlagenen Entscheide zu prüfen und
> freizugeben, die Daten zu beschaffen und aufzunehmen und die Ergebnisse zu
> testen. Wo die Dokumentation «ich» schreibt, ist das aus meiner Sicht als
> Projektverantwortlicher formuliert.

Teil meiner Dartwurfmaschine (Maturaarbeit). Das Programm erkennt die
Dartscheibe im Kamerabild, bestimmt nach jedem Wurf, wo der Dart steckt, und
gibt die Abweichung zum Ziel relativ zur Scheibe aus. Die Steuerung der
Maschine liegt im Ordner [../Steuerung](../Steuerung/README.md).

## Schnellstart

Einrichtung siehe [docs/Einrichtung.md](docs/Einrichtung.md). Alle Befehle
laufen im Ordner `Kamera`:

```powershell
cd C:\Users\mr_st\Dartwurfmaschine\Kamera
uv sync
uv run python -m pytest
uv run python -m dartvision demo --anzeigen
```

## Dokumentation

- **[Projektdokumentation: Vorgehen, Entscheide, Daten, Ergebnisse, Quellen](docs/Projektdokumentation.md)** (Gesamtüberblick für die Maturaarbeit)
- [Prüfbericht: Schwachstellen und Robustheitstest](docs/Pruefbericht.md)
- [Plan](docs/Plan.md)
- [So funktioniert die KI](docs/So-funktioniert-die-KI.md)
- [Modellversionen: wie sich das KI-Modell entwickelt](docs/Modelle.md)
- [Verbesserungsplan: sicherere Punkte, Felder und Spitzen](docs/Verbesserungsplan.md)
- [Datenaufnahme: eigene Bilder aufnehmen und annotieren](docs/Datenaufnahme.md)
- [Letzter Test: Anleitung für die Schlusszahl](docs/Letzter-Test.md)
- [Einrichtung unter Windows](docs/Einrichtung.md)
- [Grenzen: was geprüft ist und was nicht](docs/Grenzen.md)
- [Quellen und Lizenzen](docs/Quellen.md)
- [Übergabe und Stand der Arbeit](UEBERGABE.md)
