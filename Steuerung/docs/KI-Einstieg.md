# Einstieg für eine KI: so findest du alles über die Steuerung

Diese Seite ist für eine KI (z. B. einen neuen Chat), die mir beim Schreiben
meiner Maturaarbeit «Dartwurfmaschine» hilft oder am Projekt weiterarbeitet.
Unten steht ein Prompt, den ich kopieren und einfügen kann.

## Prompt zum Kopieren

```text
Du hilfst mir bei meiner Maturaarbeit «Dartwurfmaschine» (Schweiz, Herbst 2026).
Die Maschine wirft Darts mit einem Federkatapult; eine Kamera mit KI misst jeden
Treffer, und eine Steuerung (PC + Arduino) stellt die Maschine danach selbst neu ein.
Alles liegt im GitHub-Repository Veymont/Dartwurfmaschine
(https://github.com/Veymont/Dartwurfmaschine), Branch main.
Das Projekt ist «vibe-coded»: Den Code und die Dokumentation hat die KI Claude
geschrieben, ich habe Ziele vorgegeben, entschieden, gebaut, getestet und gemessen.

Lies bitte in dieser Reihenfolge:
1. Steuerung/docs/Projektdokumentation.md  (Steuerung: Methode, Entscheide mit
   Begründung und wer sie angestossen hat, Chronologie, Ergebnisse, Fehler,
   Prüfbericht, offene Punkte, Quellen)
2. Kamera/docs/Projektdokumentation.md und Kamera/docs/Pruefbericht.md  (Kamerateil)
3. Steuerung/ergebnisse/README.md und die INFO.md in jedem Unterordner
   (jedes Ergebnis mit Herkunft: echt oder SIMULATION, Datum, Programmversion)
4. Steuerung/docs/Korrekturrechnung.md  (wie die Maschine lernt, alle Varianten)
5. Steuerung/UEBERGABE.md  (ausführlicher Arbeitsstand, alle Entscheide in
   zeitlicher Reihenfolge, für Details)
6. Bei Bedarf: Steuerung/docs/Einrichtung.md (Bedienung), Steuerung/docs/Quellen.md
   (Software, Lizenzen), Steuerung/arduino/ (Arduino-Programm), Steuerung/pc/dartcontrol/
   (Python-Programm), Steuerung/pc/tests/ (automatische Tests)

Regeln:
- Unterscheide immer klar zwischen echten Messungen und Simulationen/Rechnungen
  (steht in jeder INFO.md). Erfinde keine Zahlen; nenne bei jeder Zahl die Datei.
- Schreibe auf Deutsch in Schweizer Schreibweise (ss statt ß).
- Wenn etwas in den Dokumenten fehlt oder sich widerspricht, sag es mir, statt zu raten.

Falls du keinen Zugriff auf das Repository hast, sag es mir; dann lade ich dir
die Dateien aus Punkt 1 bis 5 hoch.
```

## Was wo liegt (Kurzfassung)

| Frage | Datei |
|---|---|
| Was wurde gemacht, warum, mit welchem Ergebnis? | `Steuerung/docs/Projektdokumentation.md` |
| Welche Zahlen sind echt, welche simuliert? | `Steuerung/ergebnisse/*/INFO.md` |
| Wie lernt die Maschine aus ihren Würfen? | `Steuerung/docs/Korrekturrechnung.md` |
| Wer hat was entschieden, in welcher Reihenfolge? | `Steuerung/docs/Projektdokumentation.md` (Abschnitte 5, 7, 8), Details in `Steuerung/UEBERGABE.md` |
| Wie bediene ich die Maschine? | `Steuerung/docs/Einrichtung.md` |
| Welche Software, welche Lizenzen? | `Steuerung/docs/Quellen.md` |
| Kamerateil | `Kamera/docs/Projektdokumentation.md`, `Kamera/docs/Pruefbericht.md` |
| Rohdaten (Kamerabilder, serielles Protokoll) | nur auf meinem PC unter `Steuerung/sitzungen/` (nicht im Repository) |
