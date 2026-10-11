"""Ab welcher Unschärfe versagt die Erkennung? Dazu das Schärfemass (Laplace-Varianz im Bereich
der Scheibe), damit das Programm vor unscharfen Bildern warnen kann."""
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import robust  # noqa: E402  (baut Ordner und misst)

from dartvision.evaluate import evaluate  # noqa: E402
from dartvision.geometry import REFERENCE_POINTS, estimate_homography  # noqa: E402
from dartvision.images import read_image  # noqa: E402
from dartvision.live import sharpness  # noqa: E402


def motion(n):
    def f(img):
        if n <= 1:
            return img
        k = np.zeros((n, n), np.float32)
        k[n // 2, :] = 1 / n
        return cv.filter2D(img, -1, k)
    return f


cases = {f"gauss {s}": (lambda s: lambda i: cv.GaussianBlur(i, (0, 0), s) if s > 0 else i)(s) for s in (0.7, 1.0, 1.5, 2.0)}
cases.update({f"bewegung {n} px": motion(n) for n in (3, 5, 8, 11)})
ann = robust.ann
first = next(n for n, e in ann["bilder"].items() if e.get("spitze"))
img0 = read_image(robust.SRC / "bilder" / first)
refs = {k: tuple(v) for k, v in ann["bilder"][first]["punkte"].items() if k in REFERENCE_POINTS}
h = estimate_homography(refs, ransac_threshold=1.0)
print(f"RESULT Schärfe original: {sharpness(img0, h.board_to_image):.0f}")
for name, fn in cases.items():
    images = robust.build(name, robust.photometric(fn))
    res = evaluate(robust.det, images, robust.config)
    m = res.machine_summary()
    s = res.summary()
    print(f"RESULT {name:<14} Schärfe {sharpness(fn(img0), h.board_to_image):6.0f}  Scheibe {s['scheibe_erkannt_prozent']:3.0f} %  "
          f"Felder {m['feld_richtig']}/{m['wuerfe']}  Median {m['fehler_median_mm']:.1f} mm", flush=True)
