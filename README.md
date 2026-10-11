# Dartwurfmaschine

> **Hinweis: Dieses Projekt ist vibe-coded.** Den gesamten Code und die
> Dokumentation in diesem Repository hat die KI Claude (Anthropic) für mich
> geschrieben. Ich habe kaum Programmiererfahrung. Mein Teil ist, die Ziele
> und Anforderungen vorzugeben, die vorgeschlagenen Entscheide zu prüfen und
> freizugeben, die Daten zu beschaffen und aufzunehmen und die Ergebnisse zu
> testen. Wo die Dokumentation «ich» schreibt, ist das aus meiner Sicht als
> Projektverantwortlicher formuliert.

Software für meine Dartwurfmaschine (Maturaarbeit). Sie besteht aus zwei
Teilen, jeder in einem eigenen Ordner:

| Ordner | Was | Stand |
|---|---|---|
| [Kamera](Kamera/README.md) | **Kamera-Treffererkennung:** erkennt die Dartscheibe im Kamerabild, bestimmt nach jedem Wurf, wo der Dart steckt, und gibt die Abweichung zum Ziel relativ zur Scheibe aus | KI-Modell v9: im Schlusstest 40 von 40 Würfen im richtigen Feld, Median 1.2 mm |
| [Steuerung](Steuerung/README.md) | **Steuerung:** stellt die Maschine mit dieser Abweichung über einen Arduino neu ein | im Aufbau |

Die Kamera liefert pro Wurf die Abweichung zum Ziel in mm. Die Steuerung
macht daraus neue Einstellungen der Maschine. Wie das genau übergeben wird,
steht in [Steuerung/README.md](Steuerung/README.md).
