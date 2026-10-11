# Werkzeuge der Abschlussprüfung (11.10.2026)

Skripte, mit denen ich die Zahlen im Prüfbericht und die Abbildungen für die
Arbeit erzeugt habe. Sie verwenden die Bilder in `daten/eigene/test_final`
(nicht im Repository) und das Standardmodell. Start im Ordner `Kamera`:

    uv run python werkzeuge/robust.py        # Robustheitstest (Bilder künstlich stören)
    uv run python werkzeuge/blur_sweep.py    # ab welcher Unschärfe die Erkennung versagt
    uv run python werkzeuge/figures.py       # Abbildungen nach docs/bilder
    uv run python werkzeuge/two_darts.py     # Versuch mit zwei Darts (nicht aussagekräftig, siehe Prüfbericht)

Die erzeugten Bilder landen in `werkzeuge/ausgabe/` (nicht im Repository).
