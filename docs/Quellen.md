# Quellen und Lizenzen

## Software

Versionen wie in `uv.lock` festgehalten (Stand 4. Oktober 2026).

| Software | Version | Lizenz | Wozu | Quelle |
|---|---|---|---|---|
| Python | 3.12.15 | PSF License | Programmiersprache | <https://www.python.org> |
| uv (Astral) | 0.12.23 | MIT / Apache-2.0 | Python und Pakete installieren | <https://github.com/astral-sh/uv> |
| NumPy | 2.5.3 | BSD-3-Clause | Rechnen mit Zahlenfeldern | <https://numpy.org> |
| OpenCV (opencv-python) | 5.0.0.93 | Apache-2.0 | Bildverarbeitung, Homographie, Kamera | <https://opencv.org>, <https://github.com/opencv/opencv-python> |
| PyYAML | 6.0.3 | MIT | Konfigurationsdatei lesen | <https://pyyaml.org> |
| pytest | 9.1.1 | MIT | automatische Tests | <https://pytest.org> |
| GitHub CLI | 2.102.0 | MIT | Testergebnisse auf GitHub lesen | <https://cli.github.com> |
| GitHub Actions: actions/checkout, astral-sh/setup-uv | v7, v10.2.0 | MIT | Tests auf GitHub | <https://github.com/actions/checkout>, <https://github.com/astral-sh/setup-uv> |

Hinweis zu opencv-python: Das Windows-Paket enthält zusätzlich FFmpeg
(LGPL-2.1) zum Lesen von Videodateien. Für ein Schulprojekt hat das keine
Folgen.

Erst mit dem KI-Teil kommen dazu (Versionen werden dann eingetragen):
Ultralytics YOLO26 (AGPL-3.0), PyTorch (BSD-3-Clause), ONNX Runtime (MIT).

## Methoden

- **Homographie und RANSAC:** R. Hartley, A. Zisserman: *Multiple View
  Geometry in Computer Vision*, 2. Auflage, Cambridge University Press 2004.
  M. A. Fischler, R. C. Bolles: «Random Sample Consensus», *Communications of
  the ACM* 24(6), 1981. Umsetzung: `cv.findHomography` von OpenCV.
- **Keypoints als Objekte, Referenzpunkte cal_1 bis cal_4:** W. McNally,
  P. Walters, K. Vats, A. Wong, J. McPhee: «DeepDarts: Modeling Keypoints as
  Objects for Automatic Scorekeeping in Darts using a Single Camera»,
  CVSports 2021, [arXiv 2105.09880](https://arxiv.org/abs/2105.09880).
- **Lochkameramodell** der virtuellen Kamera: Hartley/Zisserman, Kapitel 6.

## Masse der Dartscheibe

Die Platzhalterwerte in `config/standard.yaml` sind die Masse einer
Steeldartscheibe nach den Regeln der World Darts Federation (WDF): Radius
der Doppelring-Aussenkante 170 mm, Triple-Ring aussen 107 mm, Ringbreite
8 mm, Bull 12.7 mm, Single-Bull 31.8 mm Durchmesser. Für das Toledo-301
werden sie durch eigene Messungen ersetzt.

## Datensätze

Noch keine verwendet. Geplant: DeepDarts-Datensatz,
[IEEE DataPort, DOI 10.21227/05e7-xs69](https://ieee-dataport.org/open-access/deepdarts-dataset).
Die Lizenz wird beim Download geprüft und hier eingetragen.
