# Quellen und Lizenzen der Steuerung

Lizenzen am 11.10.2026 direkt in den Repositories bzw. Lizenzdateien geprüft.

## Software auf dem PC

| Paket | Version | Lizenz | Wozu | Link |
|---|---|---|---|---|
| pyserial | 3.5 | BSD-3-Clause | serielle Verbindung (USB) zum Arduino | [GitHub](https://github.com/pyserial/pyserial), [Doku](https://pyserial.readthedocs.io), [PyPI](https://pypi.org/project/pyserial/) |
| PyYAML | aus dem Kamerateil | MIT | Einstellungsdatei `steuerung.yaml` | [GitHub](https://github.com/yaml/pyyaml) |
| matplotlib | 3.11.2 | Matplotlib-Lizenz (PSF-basiert, frei verwendbar) | Grafiken für die Arbeit (Trichterexperiment, Auswertung) | [matplotlib.org](https://matplotlib.org), [Lizenz](https://matplotlib.org/stable/project/license.html) |
| Pillow | 12.3.0 | MIT-CMU (HPND, frei verwendbar) | Text im Steuerungsfenster mit der Windows-Schrift Segoe UI | [python-pillow.github.io](https://python-pillow.github.io), [Lizenz](https://github.com/python-pillow/Pillow/blob/main/LICENSE) |
| Schrift Segoe UI | in Windows enthalten | Teil der Windows-Lizenz (nur benutzt, nicht weitergegeben) | Schrift im Steuerungsfenster | [Microsoft Learn](https://learn.microsoft.com/typography/font-list/segoe-ui) |
| Windows-Sprachausgabe (System.Speech), winsound | in Windows bzw. Python enthalten | – | Ansage des Feldes, Pieptöne | [Microsoft Learn](https://learn.microsoft.com/dotnet/api/system.speech.synthesis.speechsynthesizer) |
| NumPy | aus dem Kamerateil | BSD-3-Clause | Rechnen (Ausgleichsrechnung, ab Schritt S4) | [numpy.org](https://numpy.org) |
| pytest | aus dem Kamerateil | MIT | automatische Tests | [pytest.org](https://docs.pytest.org) |
| uv | 0.12.23 | MIT / Apache-2.0 | Python und Pakete | [astral.sh/uv](https://docs.astral.sh/uv/) |

## Software auf dem Arduino

| Teil | Version | Lizenz | Link |
|---|---|---|---|
| arduino-cli (in der Arduino-IDE enthalten) | 1.5.1 | GPL-3.0 | [GitHub](https://github.com/arduino/arduino-cli), [Doku](https://arduino.github.io/arduino-cli/) |
| Arduino IDE | 2.3.10 | AGPL-3.0 | [GitHub](https://github.com/arduino/arduino-ide) |
| Board-Paket «Arduino UNO R4 Boards» | 1.6.0 | MIT (laut GitHub) | [ArduinoCore-renesas](https://github.com/arduino/ArduinoCore-renesas) |
| AccelStepper (Mike McCauley) | 1.64.0 | GPL-3.0 oder kommerziell | [airspayce.com](https://www.airspayce.com/mikem/arduino/AccelStepper/) |
| Servo | mit der IDE | LGPL-2.1 | [GitHub](https://github.com/arduino-libraries/Servo) |

AccelStepper steht unter GPL-3.0. Für ein Schulprojekt ist das kein Problem.
Gibt man das Programm weiter, muss der Quellcode dabei sein. Das ist hier
ohnehin der Fall, weil der Sketch im Repository liegt.

## Hardware (Angaben aus meinen Unterlagen)

- Arduino UNO R4 Minima: [docs.arduino.cc](https://docs.arduino.cc/hardware/uno-r4-minima/)
- CNC Shield V3 (Joy-IT ARD-CNC-Kit1), Treiber TMC2209 (MKS V2.0), Motoren
  NEMA17 ACT 17HS4417P1-X4, Servo DS3218, Netzteil Mean Well GST60A12

## Methoden

- Methode der kleinsten Quadrate:
  [numpy.linalg.lstsq](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html)
- Trichterexperiment: W. Edwards Deming, *The New Economics for Industry,
  Government, Education*, MIT Press 1993 (Experiment von Lloyd S. Nelson).
  Erklärung in [Korrekturrechnung.md](Korrekturrechnung.md).
