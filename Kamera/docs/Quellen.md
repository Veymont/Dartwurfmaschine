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

| ONNX Runtime mit DirectML (onnxruntime-directml) | 1.24.4 | MIT | Modell auf jeder Grafikkarte unter Windows oder auf dem Prozessor ausführen (seit 11.10.2026) | <https://onnxruntime.ai> |

Für das Training und, seit Modell v8, für das Rechnen auf der Grafikkarte
(Abhängigkeitsgruppe `train`, `uv sync --all-groups`; ohne diese Pakete läuft
das Modell auf dem Prozessor):

| Software | Version | Lizenz | Wozu | Quelle |
|---|---|---|---|---|
| Ultralytics | 8.4.173 | AGPL-3.0 | Training von YOLO26 | <https://github.com/ultralytics/ultralytics> |
| YOLO26n und YOLO26x, vortrainierte Gewichte (COCO) | 8.4.x | AGPL-3.0 | Startpunkt des Trainings (n bis Modell v7, x ab Modell v8) | <https://github.com/ultralytics/assets> |
| PyTorch (CUDA 13.0) | 2.14.1 | BSD-3-Clause | Rechnen auf der Grafikkarte | <https://pytorch.org> |
| torchvision | 0.29.1 | BSD-3-Clause | Bildfunktionen für PyTorch | <https://pytorch.org/vision> |
| ONNX | 1.23.1 | Apache-2.0 | Export des Modells | <https://onnx.ai> |
| pandas | 3.0.6 | BSD-3-Clause | DeepDarts-Labels lesen | <https://pandas.pydata.org> |

AGPL-3.0 von Ultralytics: Das trainierte Modell gilt als abgeleitetes Werk.
Für ein Schulprojekt ist das unproblematisch. Die Lizenz verlangt das
Offenlegen des Quellcodes nur, wenn das Programm weitergegeben oder als
Dienst angeboten wird.

Ultralytics ist so eingestellt, dass es keine Nutzungsstatistik verschickt
(`sync: False`) und keine Pakete selbst nachinstalliert
(`YOLO_AUTOINSTALL=false`), siehe `training.py`.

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

Die Werte in `config/standard.yaml` sind die Masse einer Steeldartscheibe
nach den Regeln der World Darts Federation (WDF): Radius der
Doppelring-Aussenkante 170 mm, Triple-Ring aussen 107 mm, Ringbreite 8 mm,
Bull 12.7 mm, Single-Bull 31.8 mm Durchmesser. Am Toledo-301 habe ich die
Doppelring-Aussenkante nachgemessen: genau 340 mm. Die Verhältnisse der
übrigen Ringe passen: Bei 358 von 359 selbst abgelesenen Punktzahlen stimmt
das berechnete Feld.

## Literatur für Statistik und Feinanpassung

- **ECC-Verfahren** (Feinanpassung des Rasters): G. D. Evangelidis,
  E. Z. Psarakis: «Parametric Image Alignment Using Enhanced Correlation
  Coefficient Maximization», *IEEE TPAMI* 30(10), 2008. Umsetzung:
  `cv.findTransformECC` von OpenCV.
- **Vertrauensintervall** für «40 von 40»: C. J. Clopper, E. S. Pearson,
  *Biometrika* 26(4), 1934.


## Datensätze

**DeepDarts-Datensatz:** William McNally, "DeepDarts Dataset", IEEE
Dataport, June 12, 2021, doi:10.21227/05e7-xs69,
<https://ieee-dataport.org/open-access/deepdarts-dataset>.
Der Datensatz ist auf der Seite als **Open Access** gekennzeichnet, mit
Angabe, wie er zu zitieren ist (von mir beim Download geprüft). Open-Access-
Datensätze auf IEEE DataPort stehen unter der Lizenz **CC BY 4.0**, so auch
in den Metadaten der Seite: Nutzung erlaubt, wenn die Quelle genannt wird.
Zitierweise (IEEE, wie auf der Seite angegeben):
William McNally, "DeepDarts Dataset", IEEE Dataport, June 12, 2021,
doi:10.21227/05e7-xs69. Verwendet: `cropped_images.zip` (16'050
Bilder, 800×800) und `labels_pkl.zip`. Aufteilung in Training, Validierung
und Test nach den Ordnern aus `dataloader.py` des DeepDarts-Codes.

Der DeepDarts-Code ([github.com/wmcnally/deep-darts](https://github.com/wmcnally/deep-darts))
hat keine Lizenzdatei. Er wurde nur gelesen, um das Labelformat zu verstehen
(Reihenfolge der Referenzpunkte in `dataset/annotate.py`, Funktion
`transform`). Es wurde kein Code übernommen.
