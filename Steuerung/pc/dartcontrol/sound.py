"""Ton und Ansage: Pieptöne im Countdown, das getroffene Feld wird angesagt.

Beides ist in Windows eingebaut, es muss nichts installiert werden:

- Pieptöne mit `winsound` (gehört unter Windows zu Python).
- Sprachausgabe mit der Windows-Sprachsynthese (System.Speech) und der
  deutschen Stimme «Microsoft Hedda». Ein PowerShell-Prozess läuft im
  Hintergrund und spricht jede Zeile, die das Programm ihm schickt. So muss
  das Programm nicht warten, bis der Satz fertig gesprochen ist.

Mit der Taste V (Voice) oder einem Klick auf das Lautsprecher-Symbol schalte
ich Ton und Ansage aus und wieder ein. Standard: an.
"""

from __future__ import annotations

import base64
import subprocess
import sys
import threading

NUMBERS = ["null", "eins", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun", "zehn",
           "elf", "zwölf", "dreizehn", "vierzehn", "fünfzehn", "sechzehn", "siebzehn", "achtzehn",
           "neunzehn", "zwanzig"]

# PowerShell-Programm für die Sprachausgabe: liest Zeilen und spricht sie (neue Zeile bricht die alte ab)
_SPEAKER = r"""
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
foreach ($v in $s.GetInstalledVoices()) {
  if ($v.Enabled -and $v.VoiceInfo.Culture.Name -eq 'de-DE') { $s.SelectVoice($v.VoiceInfo.Name); break }
}
while ($true) {
  $line = [Console]::In.ReadLine()
  if ($line -eq $null) { break }
  $s.SpeakAsyncCancelAll()
  [void]$s.SpeakAsync($line)
}
"""


def field_words(name: str | None) -> str:
    """Feldname zum Vorlesen: T20 -> «Triple zwanzig», DB -> «Bullseye»."""
    if not name:
        return ""
    if name == "DB":
        return "Bullseye"
    if name == "SB":
        return "Single Bull"
    if name == "MISS":
        return "Daneben"
    prefix = {"S": "", "D": "Doppel ", "T": "Triple "}.get(name[0])
    if prefix is None or not name[1:].isdigit() or not 0 < int(name[1:]) <= 20:
        return name
    return prefix + NUMBERS[int(name[1:])]


class Sound:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self.available = sys.platform == "win32"
        self._speaker: subprocess.Popen | None = None

    def toggle(self) -> bool:
        self.enabled = not self.enabled
        if not self.enabled and self._speaker is not None:
            self.say_now("")                   # laufende Ansage abbrechen
        return self.enabled

    def beep(self, frequency: int = 880, milliseconds: int = 120) -> None:
        if not (self.enabled and self.available):
            return
        import winsound

        threading.Thread(target=winsound.Beep, args=(frequency, milliseconds), daemon=True).start()

    def say(self, text: str) -> None:
        if self.enabled and text:
            self.say_now(text)

    def say_now(self, text: str) -> None:
        if not self.available:
            return
        try:
            if self._speaker is None or self._speaker.poll() is not None:
                script = base64.b64encode(_SPEAKER.encode("utf-16-le")).decode("ascii")
                self._speaker = subprocess.Popen(
                    ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", script],
                    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    encoding="utf-8", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self._speaker.stdin.write(text.replace("\n", " ") + "\n")
            self._speaker.stdin.flush()
        except OSError:
            self.available = False             # keine Sprachausgabe möglich, still weitermachen

    def close(self) -> None:
        if self._speaker is not None and self._speaker.poll() is None:
            try:
                self._speaker.stdin.close()
                self._speaker.wait(2)
            except (OSError, subprocess.TimeoutExpired):
                self._speaker.kill()
