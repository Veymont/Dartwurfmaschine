@echo off
rem Startet die Steuerung der Dartwurfmaschine. Beispiele (im Ordner Steuerung):
rem   .\steuerung.cmd maschine                    Fenster: zielen, ausloesen, messen
rem   .\steuerung.cmd maschine --streuungstest 10
rem   .\steuerung.cmd maschine --ohne-kamera      nur die Maschine (Trockentest)
rem   .\steuerung.cmd verbinden                   Arduino-Status, faehrt nichts
rem   .\steuerung.cmd auswertung                  Grafiken der neuesten Sitzung, oeffnet den Ordner
rem   .\steuerung.cmd simulation                  ganze Sitzung simulieren
rem   .\steuerung.cmd tests                       automatische Tests
rem Die Python-Umgebung ist die des Kamerateils (Ordner Kamera), dazu pyserial,
rem matplotlib und Pillow (von uv beim ersten Mal geladen, siehe docs\Einrichtung.md).
setlocal
cd /d "%~dp0pc"
if /I "%~1"=="tests" (
  uv run --project "%~dp0..\Kamera" --with pyserial==3.5 --with matplotlib==3.11.2 --with pillow==12.3.0 python -m pytest -q
) else (
  uv run --project "%~dp0..\Kamera" --with pyserial==3.5 --with matplotlib==3.11.2 --with pillow==12.3.0 python -m dartcontrol %*
)
